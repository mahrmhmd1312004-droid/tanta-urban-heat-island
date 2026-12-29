"""Fetch OpenStreetMap roads and building footprints for the Tanta map sheet.

Source: Overpass API (OpenStreetMap contributors, ODbL 1.0).
Output:
  data/raw/osm_roads.json        raw Overpass response (roads)
  data/raw/osm_buildings.json    raw Overpass response (buildings)
  data/derived/osm_utm.json      compact geometry in EPSG:32636 for rendering

Run: python3 scripts/fetch_osm.py
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DER = ROOT / "data" / "derived"
ENDPOINT = "https://overpass-api.de/api/interpreter"
UA = "tanta-uhi/1.0 (urban heat island study, contact via OSM)"
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)

ROAD_CLASSES = (
    "motorway|trunk|primary|secondary|tertiary|"
    "unclassified|residential|living_street"
)


def overpass(query: str, cache: Path) -> dict:
    if cache.exists():
        print(f"cached {cache.name} ({cache.stat().st_size/1e6:.2f} MB)")
        return json.loads(cache.read_text())
    data = urllib.parse.urlencode({"data": query}).encode()
    req = urllib.request.Request(ENDPOINT, data=data, headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                body = r.read()
            break
        except Exception as exc:  # noqa: BLE001
            print(f"  attempt {attempt + 1} failed: {exc}")
            time.sleep(8)
    else:
        raise SystemExit(f"overpass failed for {cache.name}")
    cache.write_bytes(body)
    print(f"wrote {cache.name} ({len(body)/1e6:.2f} MB)")
    return json.loads(body)


def ways_to_utm(payload: dict, keep_class: str | None = None):
    """Project way geometry to UTM; keep the class tag when asked for."""
    out = []
    for el in payload.get("elements", []):
        if el.get("type") != "way" or "geometry" not in el:
            continue
        ring = []
        for pt in el["geometry"]:
            x, y = TO_UTM.transform(pt["lon"], pt["lat"])
            ring.append([round(x, 1), round(y, 1)])
        if len(ring) < 2:
            continue
        if keep_class:
            out.append([el.get("tags", {}).get(keep_class, "other"), ring])
        else:
            out.append(ring)
    return out


def main() -> int:
    meta = json.loads((RAW / "metadata.json").read_text())
    # metadata stores the bbox as [lon_min, lat_min, lon_max, lat_max]
    w, s, e, n = meta["study_bbox_wgs84"]
    bbox = f"{s},{w},{n},{e}"

    boundary = json.loads((RAW / "tanta_boundary.geojson").read_text())
    coords = boundary["features"][0]["geometry"]["coordinates"]
    flat = coords[0] if boundary["features"][0]["geometry"]["type"] == "Polygon" else coords[0][0]
    lons = [c[0] for c in flat]
    lats = [c[1] for c in flat]
    pad = 0.006
    city_bbox = f"{min(lats)-pad},{min(lons)-pad},{max(lats)+pad},{max(lons)+pad}"

    roads_q = (
        f"[out:json][timeout:180];"
        f'way["highway"~"^({ROAD_CLASSES})$"]({bbox});'
        "out geom;"
    )
    bld_q = (
        f"[out:json][timeout:180];"
        f'way["building"]({city_bbox});'
        "out geom;"
    )

    roads = overpass(roads_q, RAW / "osm_roads.json")
    time.sleep(4)
    blds = overpass(bld_q, RAW / "osm_buildings.json")

    roads_utm = ways_to_utm(roads, keep_class="highway")
    blds_utm = ways_to_utm(blds)
    compact = {
        "crs": "EPSG:32636",
        "source": "OpenStreetMap contributors, ODbL 1.0, via Overpass API",
        "roads": roads_utm,
        "buildings": blds_utm,
    }
    DER.mkdir(parents=True, exist_ok=True)
    (DER / "osm_utm.json").write_text(json.dumps(compact, separators=(",", ":")))
    print(
        f"roads {len(roads_utm)} lines, buildings {len(blds_utm)} footprints, "
        f"{(DER / 'osm_utm.json').stat().st_size/1e6:.2f} MB"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
