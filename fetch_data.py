#!/usr/bin/env python3
"""
fetch_data.py - download every input used by the Tanta urban heat island study.

Sources
  Landsat 8-9 Collection 2 Level-2 (USGS / NASA), surface reflectance and
  surface temperature products, served by the Microsoft Planetary Computer
  STAC API. Public, no account required.
  OpenStreetMap (ODbL) for the Tanta city boundary, building footprints and
  named landmarks, through the Overpass API.

Output (data/raw/)
  primary_*.tif      30 m GeoTIFFs, UTM zone 36N (EPSG:32636), study window
  crosscheck_lst.tif second date, surface temperature only
  metadata.json      scene ids, dates, cloud cover, grid definition
  tanta_boundary.geojson, buildings.csv, landmarks.json

Run:  python scripts/fetch_data.py
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time
from datetime import datetime

import requests
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds
from shapely.geometry import LineString, mapping
from shapely.ops import linemerge, polygonize, unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # flat repository: every file sits next to the scripts
RAW = ROOT  # flat repository
os.makedirs(RAW, exist_ok=True)

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
PC_ROOT = "https://planetarycomputer.microsoft.com/api"
COLLECTION = "landsat-c2-l2"
OVERPASS = "https://overpass-api.de/api/interpreter"
UA = {"User-Agent": "tanta-uhi-study/1.0 (GIS portfolio project)"}

# Study area: Tanta city (Gharbia, Egypt) plus a rural margin on every side.
# WGS 84 bounding box: lon_min, lat_min, lon_max, lat_max.
STUDY_BBOX = (30.915, 30.725, 31.075, 30.855)
# City bounding box used for the OSM building / landmark queries
CITY_BBOX = (30.755, 30.943, 30.825, 31.034)
DATE_RANGE = "2026-06-01T00:00:00Z/2026-09-30T23:59:59Z"

BANDS = {
    "lst": "lwir11",    # ST_B10 surface temperature, 30 m
    "red": "red",       # SR_B4
    "nir": "nir08",     # SR_B5
    "swir1": "swir16",  # SR_B6
    "blue": "blue",     # SR_B2
    "green": "green",   # SR_B3
    "qa": "qa_pixel",   # QA_PIXEL cloud / shadow flags
}


# --------------------------------------------------------------------------
# Landsat
# --------------------------------------------------------------------------
def sas_token() -> str:
    r = requests.get(f"{PC_ROOT}/sas/v1/token/{COLLECTION}", timeout=60)
    r.raise_for_status()
    return r.json()["token"]


def search(limit: int = 40) -> list[dict]:
    body = {
        "collections": [COLLECTION],
        "bbox": list(STUDY_BBOX),
        "datetime": DATE_RANGE,
        "limit": limit,
        "query": {"platform": {"in": ["landsat-8", "landsat-9"]}},
        "sortby": [{"field": "properties.eo:cloud_cover", "direction": "asc"}],
    }
    r = requests.post(f"{STAC}/search", json=body, timeout=90)
    r.raise_for_status()
    return r.json()["features"]


def clip(item: dict, key: str, token: str, out_path: str) -> dict:
    """Read only the study window out of the cloud-optimised GeoTIFF."""
    href = item["assets"][key]["href"]
    with rasterio.open("/vsicurl/" + href + "?" + token) as src:
        bounds = transform_bounds("EPSG:4326", src.crs, *STUDY_BBOX)
        win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
        data = src.read(1, window=win)
        profile = src.profile.copy()
        profile.update(
            driver="GTiff",
            height=data.shape[0],
            width=data.shape[1],
            transform=src.window_transform(win),
            compress="deflate",
            tiled=False,
        )
        profile.pop("blockxsize", None)
        profile.pop("blockysize", None)
        with rasterio.open(out_path, "w", **profile) as dst:
            dst.write(data, 1)
    return {
        "asset": key,
        "file": os.path.basename(out_path),
        "crs": str(profile["crs"]),
        "width": int(profile["width"]),
        "height": int(profile["height"]),
        "res_m": [abs(profile["transform"].a), abs(profile["transform"].e)],
        "bounds_utm36n": [
            profile["transform"].c,
            profile["transform"].f + profile["height"] * profile["transform"].e,
            profile["transform"].c + profile["width"] * profile["transform"].a,
            profile["transform"].f,
        ],
    }


def coverage_pct(item: dict, token: str) -> float:
    """Share of the study window with real data (QA_PIXEL fill bit clear).

    A scene can intersect the study bbox and still have half of it outside
    the imaged swath, so cloud cover alone is not enough to pick a scene.
    """
    href = item["assets"]["qa_pixel"]["href"]
    with rasterio.open("/vsicurl/" + href + "?" + token) as src:
        bounds = transform_bounds("EPSG:4326", src.crs, *STUDY_BBOX)
        win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
        a = src.read(1, window=win)
    return float(100.0 * ((a & 1) == 0).mean())


def pick_scenes(token: str) -> list[dict]:
    feats = search()
    chosen, dates = [], []
    for f in feats:
        p = f["properties"]
        if (p.get("eo:cloud_cover") or 0) > 2.0:
            continue
        d = datetime.fromisoformat(p["datetime"].replace("Z", "+00:00"))
        if any(abs((d - x).days) < 10 for x in dates):
            continue
        try:
            if coverage_pct(f, token) < 99.0:
                continue
        except Exception:
            continue
        chosen.append(f)
        dates.append(d)
        if len(chosen) == 3:
            break
    if not chosen:
        raise SystemExit("no fully covered, cloud-free Landsat scene found")
    return chosen


def fetch_landsat() -> None:
    token = sas_token()
    scenes = pick_scenes(token)

    meta = {
        "generated_utc": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "source": "USGS Landsat 8-9 Collection 2 Level-2 via Microsoft Planetary Computer STAC",
        "collection": COLLECTION,
        "study_bbox_wgs84": list(STUDY_BBOX),
        "target_crs": "EPSG:32636 (WGS 84 / UTM zone 36N)",
        "scenes": [],
    }
    for i, item in enumerate(scenes):
        role = "primary" if i == 0 else f"extra{i}"
        p = item["properties"]
        entry = {
            "role": role,
            "scene_id": item["id"],
            "platform": p.get("platform"),
            "datetime_utc": p["datetime"],
            "path_row": f"{p.get('landsat:wrs_path')}/{p.get('landsat:wrs_row')}",
            "cloud_cover_pct": p.get("eo:cloud_cover"),
            "sun_elevation_deg": p.get("view:sun_elevation"),
            "collection_category": p.get("landsat:collection_category"),
            "files": [],
        }
        # optical bands only for the primary date; the other dates contribute
        # surface temperature to the summer composite
        keys = list(BANDS.items()) if i == 0 else [("lst", BANDS["lst"])]
        for name, key in keys:
            out = os.path.join(RAW, f"{role}_{name}.tif")
            entry["files"].append(clip(item, key, token, out))
            print(f"  landsat {role:8s} {name:6s} -> {os.path.basename(out)}")
        meta["scenes"].append(entry)

    with open(os.path.join(RAW, "metadata.json"), "w") as fh:
        json.dump(meta, fh, indent=2)


# --------------------------------------------------------------------------
# OpenStreetMap
# --------------------------------------------------------------------------
def overpass(query: str) -> dict:
    for attempt in range(3):
        r = requests.post(OVERPASS, data={"data": query}, headers=UA, timeout=240)
        if r.status_code == 200:
            return r.json()
        time.sleep(5 * (attempt + 1))
    r.raise_for_status()
    return {}


def fetch_boundary() -> None:
    q = (
        "[out:json][timeout:120];"
        'relation["boundary"="administrative"]["admin_level"="8"]'
        '["name"="طنطا"](30.70,30.90,30.88,31.10);'
        "out ids;"
    )
    els = overpass(q)["elements"]
    if not els:
        raise SystemExit("Tanta boundary not found in OSM")
    rid = els[0]["id"]
    rel = overpass(f"[out:json][timeout:120];rel({rid});out geom;")["elements"][0]

    lines = []
    for m in rel["members"]:
        if m["type"] == "way" and m.get("role") in ("outer", ""):
            lines.append(LineString([(g["lon"], g["lat"]) for g in m["geometry"]]))
    poly = max(polygonize(linemerge(unary_union(lines))), key=lambda p: p.area)

    gj = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {
                "name": "Tanta",
                "name_ar": "طنطا",
                "osm_relation": rid,
                "admin_level": rel["tags"].get("admin_level"),
                "population": rel["tags"].get("population"),
                "source": "OpenStreetMap contributors, ODbL 1.0",
            },
            "geometry": mapping(poly),
        }],
    }
    with open(os.path.join(RAW, "tanta_boundary.geojson"), "w") as fh:
        json.dump(gj, fh, ensure_ascii=False, indent=1)
    print(f"  osm boundary relation {rid}, area {poly.area:.4f} deg2")


def fetch_buildings() -> int:
    s, w, n, e = CITY_BBOX
    q = f'[out:json][timeout:200];way["building"]({s},{w},{n},{e});out center;'
    els = overpass(q)["elements"]
    path = os.path.join(RAW, "buildings.csv")
    with open(path, "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["osm_id", "lon", "lat"])
        for el in els:
            c = el.get("center")
            if c:
                wr.writerow([el["id"], f"{c['lon']:.7f}", f"{c['lat']:.7f}"])
    print(f"  osm buildings: {len(els)} centroids -> buildings.csv")
    return len(els)


def fetch_landmarks() -> None:
    s, w, n, e = CITY_BBOX
    bb = f"({s},{w},{n},{e})"
    q = (
        "[out:json][timeout:200];("
        f'nwr["railway"="station"]{bb};'
        f'nwr["amenity"~"^(university|hospital|stadium|marketplace|bus_station|place_of_worship)$"]{bb};'
        f'nwr["leisure"~"^(park|sports_centre)$"]{bb};'
        f'nwr["landuse"~"^(industrial|cemetery)$"]{bb};'
        f'nwr["place"="square"]{bb};'
        ");out tags center;"
    )
    els = overpass(q)["elements"]
    out = []
    for el in els:
        t = el.get("tags", {})
        c = el.get("center") or {"lat": el.get("lat"), "lon": el.get("lon")}
        if not t.get("name") or not c.get("lat"):
            continue
        kind = (t.get("railway") or t.get("amenity") or t.get("leisure")
                or t.get("landuse") or t.get("place"))
        out.append({
            "osm_id": el["id"],
            "kind": kind,
            "name": t["name"],
            "name_en": t.get("name:en"),
            "lat": round(c["lat"], 6),
            "lon": round(c["lon"], 6),
            "wikidata": t.get("wikidata"),
        })
    out.sort(key=lambda d: (d["kind"], d["name"]))
    with open(os.path.join(RAW, "landmarks.json"), "w") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(f"  osm landmarks: {len(out)} named features -> landmarks.json")


# --------------------------------------------------------------------------
# Locator geometry: Egypt outline (Natural Earth) and Gharbia governorate (OSM)
# --------------------------------------------------------------------------
NE_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
          "master/geojson/ne_50m_admin_0_countries.geojson")


def fetch_context() -> None:
    r = requests.get(NE_URL, timeout=240, headers=UA)
    r.raise_for_status()
    for f in r.json()["features"]:
        if f["properties"].get("ADM0_A3") == "EGY":
            with open(os.path.join(RAW, "egypt.geojson"), "w") as fh:
                json.dump({"type": "FeatureCollection", "features": [f]}, fh, ensure_ascii=False)
            print("  natural earth Egypt outline -> egypt.geojson")
            break

    rel = overpass("[out:json][timeout:120];rel(3584607);out geom;")["elements"][0]
    lines = []
    for m in rel["members"]:
        if m["type"] == "way" and m.get("role") in ("outer", ""):
            lines.append(LineString([(g["lon"], g["lat"]) for g in m["geometry"]]))
    polys = sorted(polygonize(linemerge(unary_union(lines))), key=lambda p: p.area, reverse=True)
    gj = {"type": "FeatureCollection", "features": [{
        "type": "Feature",
        "properties": {"name": "Gharbia", "name_ar": "الغربية", "osm_relation": 3584607},
        "geometry": mapping(polys[0]),
    }]}
    with open(os.path.join(RAW, "gharbia.geojson"), "w") as fh:
        json.dump(gj, fh, ensure_ascii=False)
    print(f"  osm Gharbia boundary ({len(polys[0].exterior.coords)} pts) -> gharbia.geojson")


def main(argv: list[str]) -> int:
    if "--context" in argv:
        fetch_context()
        return 0
    print("Landsat 8-9 Collection 2 Level-2 (Planetary Computer)")
    fetch_landsat()
    print("OpenStreetMap (Overpass API)")
    fetch_boundary()
    fetch_buildings()
    fetch_landmarks()
    fetch_context()
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
