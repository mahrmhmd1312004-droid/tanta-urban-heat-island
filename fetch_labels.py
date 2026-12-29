#!/usr/bin/env python3
"""fetch_labels.py - settlements, landmarks and canals for the night sheet.

One Overpass pass over the Tanta window: settlements (city to hamlet) plus
neighbourhoods, then the landmarks a local would name (railway station,
university, stadium, the main square, the Sayyid al-Badawi mosque), and the
canals that give the city its structure.

Run:  python scripts/fetch_labels.py  ->  data/derived/labels.json
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path

from pyproj import Transformer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "derived" / "labels.json"
CENTER = (30.7885, 31.0019)
BBOX = (30.735, 30.925, 30.845, 31.075)          # south, west, north, east
OVERPASS = "https://overpass-api.de/api/interpreter"

PLACES_Q = f"""
[out:json][timeout:120];
(
  node(around:22000,{CENTER[0]},{CENTER[1]})["place"~"^(city|town|village|hamlet)$"];
  node({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]})["place"~"^(neighbourhood|suburb|quarter)$"];
  nwr({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]})["railway"="station"]["name"];
  nwr({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]})["amenity"~"^(university|college)$"]["name"];
  nwr({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]})["leisure"~"^(stadium|sports_centre)$"]["name"];
  nwr({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]})["name"~"استاد|ستاد"]["name"];
  nwr({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]})["place"="square"]["name"];
  nwr({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]})["amenity"="place_of_worship"]["name"~"البدوي"];
);
out center tags;
"""

CANAL_Q = f"""
[out:json][timeout:120];
way({BBOX[0] - 0.02},{BBOX[1] - 0.02},{BBOX[2] + 0.02},{BBOX[3] + 0.02})
  ["waterway"~"^(canal|river)$"];
out geom;
"""


def query(q):
    req = urllib.request.Request(
        OVERPASS, data=urllib.parse.urlencode({"data": q}).encode(),
        headers={"User-Agent": "tanta-uhi/1.0 (portfolio map)"})
    with urllib.request.urlopen(req, timeout=180) as fh:
        return json.load(fh)


def arabic(*names):
    for n in names:
        if n and any("\u0600" <= ch <= "\u06ff" for ch in n):
            return n
    return None


def main() -> None:
    tr = Transformer.from_crs(4326, 32636, always_xy=True)
    payload = query(PLACES_Q)
    items = []
    for el in payload.get("elements", []):
        t = el.get("tags", {})
        name = arabic(t.get("name:ar"), t.get("name"))
        if not name:
            continue
        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        if lat is None:
            continue
        x, y = tr.transform(lon, lat)
        kind = ("station" if t.get("railway") == "station" else
                "university" if t.get("amenity") in ("university", "college") else
                "stadium" if t.get("leisure") in ("stadium", "sports_centre")
                or "استاد" in name or "ستاد" in name else
                "square" if t.get("place") == "square" else
                "mosque" if t.get("amenity") == "place_of_worship" else
                t.get("place", "other"))
        items.append({"name_ar": name, "kind": kind, "lat": lat, "lon": lon,
                      "x": round(x, 1), "y": round(y, 1),
                      "name_en": t.get("name:en")})

    canals = []
    for el in query(CANAL_Q).get("elements", []):
        pts = [(round(tr.transform(p["lon"], p["lat"])[0], 1),
                round(tr.transform(p["lon"], p["lat"])[1], 1))
               for p in el.get("geometry", [])]
        if len(pts) > 1:
            canals.append({"kind": el.get("tags", {}).get("waterway"), "pts": pts})

    OUT.write_text(json.dumps({"items": items, "canals": canals},
                              ensure_ascii=False, indent=1))
    kinds = {}
    for i in items:
        kinds[i["kind"]] = kinds.get(i["kind"], 0) + 1
    print(len(items), "labels", kinds, len(canals), "waterways ->", OUT)


if __name__ == "__main__":
    main()
