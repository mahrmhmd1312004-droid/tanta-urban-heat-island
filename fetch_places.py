"""Fetch nearby towns/villages from OpenStreetMap (Overpass) for place labels.

Keeps settlements within RADIUS_M of Tanta city centre that carry an Arabic
name, and writes them to data/derived/places.json with UTM coordinates.
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

from pyproj import Transformer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "derived" / "places.json"
CENTER = (30.7885, 31.0019)          # Tanta city centre, WGS84
RADIUS_M = 14000
OVERPASS = "https://overpass-api.de/api/interpreter"

QUERY = f"""
[out:json][timeout:90];
(
  node(around:{RADIUS_M},{CENTER[0]},{CENTER[1]})["place"~"^(city|town|village)$"];
);
out body;
"""


def main() -> None:
    req = urllib.request.Request(
        OVERPASS,
        data=urllib.parse.urlencode({"data": QUERY}).encode(),
        headers={"User-Agent": "tanta-uhi/1.0 (portfolio map)"},
    )
    with urllib.request.urlopen(req, timeout=120) as fh:
        payload = json.load(fh)

    tr = Transformer.from_crs(4326, 32636, always_xy=True)
    places = []
    for el in payload.get("elements", []):
        tags = el.get("tags", {})
        name_ar = tags.get("name:ar") or tags.get("name")
        if not name_ar or not any("\u0600" <= ch <= "\u06ff" for ch in name_ar):
            continue
        x, y = tr.transform(el["lon"], el["lat"])
        places.append(
            {
                "osm_id": el["id"],
                "name_ar": name_ar,
                "name_en": tags.get("name:en"),
                "place": tags.get("place"),
                "population": tags.get("population"),
                "lat": el["lat"],
                "lon": el["lon"],
                "x": round(x, 1),
                "y": round(y, 1),
            }
        )
    places.sort(key=lambda p: (p["place"] != "city", p["name_ar"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(places, ensure_ascii=False, indent=1))
    print(f"{len(places)} places -> {OUT}")


if __name__ == "__main__":
    main()
