#!/usr/bin/env python3
"""transects.py - cut land-surface-temperature profiles across Tanta.

Three straight transects are drawn across the city (UTM 36N) and sampled from
the same smoothed LST raster the map draws, so the profiles and the picture are
the same numbers. Each profile keeps the distance along the line, the
temperature at each 30 m step, and the stretches that fall inside the city
boundary (shaded in the profile box).

Run:  python scripts/transects.py   ->  data/derived/transects.json
"""
from __future__ import annotations

import json
import os

import numpy as np
from scipy.ndimage import gaussian_filter
from shapely.geometry import LineString, Point, shape
from shapely.ops import transform as shp_transform
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # flat repository: every file sits next to the scripts
RAW = ROOT  # flat repository
DER = ROOT  # flat repository

TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)
SMOOTH_SIGMA = 0.8
STEP = 30.0

# start (A) -> end (A1), UTM 36N metres
LINES = {
    "A": ((302000.0, 3407800.0), (313000.0, 3407900.0)),   # west to east
    "B": ((303000.0, 3413000.0), (312500.0, 3404200.0)),   # north-west to south-east
    "C": ((308200.0, 3413200.0), (308600.0, 3403000.0)),   # north to south
}


def smoothed_lst(a):
    """The heat surface the sheet draws: clear-sky LST, lightly smoothed."""
    lst = a["lst_c"].astype(float)
    lst = np.where(a["clear"], lst, np.nan)
    fill = gaussian_filter(np.nan_to_num(lst, nan=float(np.nanmean(lst))),
                           SMOOTH_SIGMA)
    return np.where(np.isfinite(lst), fill, np.nan)


def sample(field, extent, x, y):
    col = (np.asarray(x) - extent[0]) / STEP
    row = (extent[3] - np.asarray(y)) / STEP
    r0 = np.clip(np.floor(row).astype(int), 0, field.shape[0] - 2)
    c0 = np.clip(np.floor(col).astype(int), 0, field.shape[1] - 2)
    fr, fc = row - r0, col - c0
    z = (field[r0, c0] * (1 - fr) * (1 - fc) + field[r0 + 1, c0] * fr * (1 - fc)
         + field[r0, c0 + 1] * (1 - fr) * fc + field[r0 + 1, c0 + 1] * fr * fc)
    return z


def main() -> int:
    a = np.load(os.path.join(DER, "arrays.npz"))
    ext = a["extent"]
    field = smoothed_lst(a)
    gj = json.load(open(os.path.join(RAW, "tanta_boundary.geojson")))
    bnd = shp_transform(TO_UTM.transform, shape(gj["features"][0]["geometry"]))

    out = []
    for tid, (p0, p1) in LINES.items():
        line = LineString([p0, p1])
        n = int(line.length // STEP) + 1
        d = np.linspace(0.0, line.length, n)
        pts = [line.interpolate(v) for v in d]
        x = np.array([p.x for p in pts])
        y = np.array([p.y for p in pts])
        z = sample(field, ext, x, y)
        inside = np.array([bnd.contains(Point(px, py)) for px, py in zip(x, y)])
        spans, start = [], None
        for i, ok in enumerate(inside):
            if ok and start is None:
                start = i
            elif not ok and start is not None:
                spans.append([round(d[start] / 1000, 3), round(d[i - 1] / 1000, 3)])
                start = None
        if start is not None:
            spans.append([round(d[start] / 1000, 3), round(d[-1] / 1000, 3)])
        zc = z[inside]
        out.append({
            "id": tid,
            "p0": [round(v, 1) for v in p0],
            "p1": [round(v, 1) for v in p1],
            "length_km": round(line.length / 1000, 3),
            "step_m": STEP,
            "dist_km": [round(v / 1000, 3) for v in d],
            "lst_c": [None if not np.isfinite(v) else round(float(v), 2) for v in z],
            "city_spans_km": spans,
            "city_mean": round(float(np.nanmean(zc)), 2),
            "city_max": round(float(np.nanmax(zc)), 2),
            "city_min": round(float(np.nanmin(zc)), 2),
        })
        print(f"{tid}: {line.length/1000:.2f} km, city mean {out[-1]['city_mean']} °C, "
              f"max {out[-1]['city_max']} °C, spans {spans}")

    path = os.path.join(DER, "transects.json")
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
