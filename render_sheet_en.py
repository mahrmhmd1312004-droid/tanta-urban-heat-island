#!/usr/bin/env python3
"""render_sheet.py - report sheet for Tanta (A4 landscape).

Large map panel on the left with real margins, and a narrow rail on the right
holding the headline numbers, the temperature legend with the area each class
covers inside the city, and a small locator of Egypt. The map itself carries the
saturated classified surface, the road network, the canals, the buildings, the
place labels and the municipal boundary as a thin dark line.

Run:  python scripts/render_sheet.py  ->  outputs/tanta_uhi_sheet_en.png/.pdf
"""
from __future__ import annotations

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import BoundaryNorm, ListedColormap, to_rgba
from matplotlib.patches import Circle, Polygon as MplPolygon, Rectangle
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform as shp_transform
import arabic_reshaper
from bidi.algorithm import get_display

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # flat repository: every file sits next to the scripts
RAW = DER = ROOT  # flat repository: inputs and derived files sit next to the scripts
FONTS = OUTD = ROOT  # flat repository: fonts and outputs sit at the root
for f in os.listdir(FONTS):
    if f.lower().endswith((".ttf", ".otf")):
        fm.fontManager.addfont(os.path.join(FONTS, f))

AR = LAT = "IBM Plex Sans Arabic"
PAPER = "#FBFAF6"
INK = "#1E1A16"
MUTED = "#5A5349"
RULE = "#D5CCBD"
ACCENT = "#8E2318"

plt.rcParams.update({"font.family": [AR], "font.size": 7.0,
                     "savefig.facecolor": PAPER, "pdf.fonttype": 42})

HEAT = ["#1B5B52", "#4E9463", "#D9A93C", "#DC6A26", "#B92C1C", "#6E0C11"]
TBOUND = [0, 37.0, 39.0, 40.5, 42.0, 44.0, 99.0]
TRANGE = ["< 37", "37–39", "39–40.5", "40.5–42", "42–44", "> 44"]

PW, PH = 11.69, 8.27
M = 0.55
MAP_X, MAP_Y = M, M
MAP_W = 7.55
EXT = [300345.0, 315915.0, 3400695.0, 3415395.0]
MAP_H = MAP_W * (EXT[3] - EXT[2]) / (EXT[1] - EXT[0])
RX, RR = 8.35, 11.14                     # rail left / right
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)


def ar(t: str) -> str:
    """English sheet: no reshaping, no bidi, the text goes in as written."""
    return t


def load():
    a = np.load(os.path.join(DER, "arrays.npz"))
    osm = json.load(open(os.path.join(DER, "osm_utm.json")))
    lab = json.load(open(os.path.join(DER, "labels.json")))
    gj = json.load(open(os.path.join(RAW, "tanta_boundary.geojson")))
    bnd = shp_transform(TO_UTM.transform, shape(gj["features"][0]["geometry"]))
    lst = np.where(a["clear"], a["lst_c"].astype(float), np.nan)
    return a, osm, lab, bnd, lst


def class_areas(a, lst):
    city = a["city"] > 0.5
    cls = np.digitize(lst, TBOUND[1:-1])
    tot = city.sum()
    out = []
    for k in range(len(HEAT)):
        n = int((city & (cls == k) & np.isfinite(lst)).sum())
        out.append((n * 900.0 / 1e6, 100.0 * n / tot))
    return out, tot * 900.0 / 1e6


# ---------------------------------------------------------------- map
def draw_map(fig, osm, lab, bnd, lst):
    ax = fig.add_axes([MAP_X / PW, MAP_Y / PH, MAP_W / PW, MAP_H / PH])
    ax.set_xlim(EXT[0], EXT[1])
    ax.set_ylim(EXT[2], EXT[3])
    ax.set_aspect("equal")
    ax.set_axis_off()

    cmap = ListedColormap(HEAT)
    norm = BoundaryNorm(TBOUND, cmap.N)
    ax.imshow(np.ma.masked_invalid(lst), extent=EXT, origin="upper", cmap=cmap,
              norm=norm, interpolation="nearest", zorder=1)

    ax.add_collection(PolyCollection(
        [np.asarray(b) for b in osm["buildings"]],
        facecolors=[to_rgba("#241A12", 0.20)], edgecolors="none", lw=0,
        zorder=3))

    W = {"motorway": 0.95, "trunk": 0.85, "primary": 0.62, "secondary": 0.40,
         "tertiary": 0.24, "unclassified": 0.11, "residential": 0.10,
         "living_street": 0.10}
    by_cls = {}
    for cls, coords in osm["roads"]:
        by_cls.setdefault(cls, []).append(np.asarray(coords))
    for cls, segs in by_cls.items():
        w = W.get(cls, 0.22)
        ax.add_collection(LineCollection(
            segs, colors=[to_rgba("#241C15", 0.42)], linewidths=w + 0.30,
            zorder=4, capstyle="round"))
        ax.add_collection(LineCollection(
            segs, colors=[(1, 1, 1, 0.72)], linewidths=w, zorder=4.1,
            capstyle="round"))

    canal = [np.asarray(c["pts"]) for c in lab["canals"]]
    ax.add_collection(LineCollection(
        canal, colors=[to_rgba("#E8F2F5", 0.80)], linewidths=1.6, zorder=5,
        capstyle="round"))
    ax.add_collection(LineCollection(
        canal, colors=["#1F6478"], linewidths=0.75, zorder=5.1,
        capstyle="round"))

    ax.add_patch(MplPolygon(np.asarray(bnd.exterior.coords), closed=True,
                            facecolor="none", edgecolor="#2A2118", lw=0.9,
                            zorder=6,
                            path_effects=[pe.Stroke(linewidth=1.8,
                                                    foreground=(1, 1, 1, 0.55)),
                                          pe.Normal()]))
    return ax


def place_labels(ax, lab):
    px_per_in = MAP_W / (EXT[1] - EXT[0])
    items = []
    for it in lab["items"]:
        if not (EXT[0] + 250 < it["x"] < EXT[1] - 250):
            continue
        if not (EXT[2] + 250 < it["y"] < EXT[3] - 250):
            continue
        kind = it["kind"]
        if kind == "city":
            items.append((0, it["name_en"], it["x"], it["y"], 12.6, "bold",
                          [(0, 0.14), (0, -0.26), (0.4, 0.05)]))
        elif kind in ("station", "mosque"):
            continue
        elif kind == "suburb":
            items.append((1, it["name_en"], it["x"], it["y"], 6.9, "normal",
                          [(0, 0.12), (0, -0.20)]))
        elif kind == "university":
            items.append((3, "Tanta University", it["x"], it["y"], 6.7, "normal",
                          [(0, 0.26), (0.40, 0.22), (-0.40, 0.22),
                           (0, -0.30)]))
        elif kind == "town":
            items.append((1, it["name_en"], it["x"], it["y"], 7.5, "bold",
                          [(0, 0.12), (0, -0.20)]))
        else:
            items.append((2, it["name_en"], it["x"], it["y"], 6.7, "normal",
                          [(0, 0.12), (0, -0.20), (0.35, 0.12), (-0.35, 0.12)]))
    seen, keep = set(), []
    for it in sorted(items, key=lambda r: r[0]):
        if it[1] in seen:
            continue
        seen.add(it[1])
        keep.append(it)

    placed = []
    for pri, name, x, y, size, weight, prefs in keep:
        txt = ar(name)
        w_in = len(name) * size / 72.0 * 0.52
        h_in = size / 72.0 * 1.35
        cands = prefs + [(0, 0.30), (0, -0.34), (0.60, 0.02), (-0.60, 0.02),
                         (0, 0.46), (0, -0.50), (0.85, 0.10), (-0.85, 0.10)]
        best = None
        for dx, dy in cands:
            cx = x + dx / px_per_in
            cy = y + dy / px_per_in
            bx0 = MAP_X + (cx - EXT[0]) * px_per_in - w_in / 2
            by0 = MAP_Y + (cy - EXT[2]) * px_per_in
            bx1, by1 = bx0 + w_in, by0 + h_in
            if bx0 < MAP_X + 0.10 or bx1 > MAP_X + MAP_W - 0.10:
                continue
            if by0 < MAP_Y + 0.10 or by1 > MAP_Y + MAP_H - 0.10:
                continue
            clash = any(not (bx1 < q[0] or bx0 > q[2] or by1 < q[1] or by0 > q[3])
                        for q in placed)
            if not clash:
                best = (cx, cy, (bx0, by0, bx1, by1))
                break
        if best is None:
            continue
        cx, cy, box = best
        placed.append(box)
        if pri <= 3 and name != "Tanta":
            ax.plot([x], [y], marker="o", ms=2.2, mfc=INK, mec=(1, 1, 1, 0.9),
                    mew=0.5, zorder=8.1)
        ax.text(cx, cy, txt, fontsize=size, color=INK, ha="center", va="bottom",
                fontweight=weight, zorder=8,
                path_effects=[pe.withStroke(linewidth=1.1 if size > 8 else 0.9,
                                            foreground=(1, 1, 1, 0.92))])


# ---------------------------------------------------------------- rail
def card(ov, y0, y1):
    ov.add_patch(Rectangle((RX, y0), RR - RX, y1 - y0, facecolor="none",
                           edgecolor=RULE, lw=0.55, zorder=12))


def rail(fig, ov, areas, city_km2):
    px, pr = RX + 0.20, RR - 0.20

    # --- card 1: title and numbers
    card(ov, 6.24, 7.68)
    ov.text(px, 7.57, ar("Surface urban heat island of Tanta"), fontsize=10.4,
            color=INK, ha="left", va="top", fontweight=600, zorder=13)
    ov.text(px, 7.35, ar("Gharbia Governorate, Egypt · mean of 3 summer 2026 scenes"),
            fontsize=5.1, color=MUTED, ha="left", va="top", zorder=13)
    ov.text(px, 7.25, "SURFACE UHI · LST MEAN OF 3 SCENES · 30.79°N 31.00°E",
            fontsize=4.5, color=MUTED, ha="left", va="top", family=LAT,
            zorder=13)
    nums = [("40.5 °C", "Land surface temperature, city mean (LST)"),
            ("37.7 °C", "Surface temperature, rural ring (0.5 to 3 km)"),
            ("+2.75 K", "Surface urban heat island intensity (SUHI)"),
            ("55.6%", "Area more than 3 K above the rural mean")]
    y = 6.95
    for val, lab in nums:
        ov.text(px, y, val, fontsize=9.0, color=ACCENT, ha="left", va="top",
                family=LAT, zorder=13)
        ov.text(pr, y - 0.008, ar(lab), fontsize=5.1, color=MUTED, ha="right",
                va="top", zorder=13)
        y -= 0.172

    # --- card 2: temperature legend with class areas
    card(ov, 3.95, 5.82)
    # two single-script lines: Arabic variable + unit, then the Latin
    # abbreviation and sensor set left-to-right on its own line
    ov.text(px, 5.71, ar("Land surface temperature"),
            fontsize=6.2, color=INK, ha="left", va="top", fontweight=600,
            zorder=13)
    ov.text(px, 5.545, "LST (°C) · Landsat 8 TIRS Band 10", fontsize=5.0,
            color=MUTED, ha="left", va="top", family=LAT, zorder=13)
    ov.text(pr, 5.72, "km² · %", fontsize=4.6, color=MUTED, ha="right",
            va="top", family=LAT, zorder=13)
    y = 5.40
    for k in range(len(HEAT) - 1, -1, -1):
        ov.add_patch(Rectangle((px, y - 0.105), 0.30, 0.115, facecolor=HEAT[k],
                               edgecolor="none", zorder=13))
        ov.text(px + 0.38, y - 0.048, TRANGE[k], fontsize=5.4, color=INK,
                ha="left", va="center", family=LAT, zorder=13)
        ov.text(pr, y - 0.048, f"{areas[k][0]:.1f} · {areas[k][1]:.0f}",
                fontsize=5.1, color=MUTED, ha="right", va="center",
                family=LAT, zorder=13)
        y -= 0.205
    ov.plot([px, pr], [y + 0.04, y + 0.04], color=RULE, lw=0.5, zorder=13)
    ov.text(px, y - 0.05,
            ar(f"City area inside the administrative boundary: {city_km2:.2f} km²"),
            fontsize=4.7, color=MUTED, ha="left", va="top", zorder=13)

    # --- card 3: locator
    card(ov, 1.95, 3.53)
    ov.text(px, 3.40, ar("Study area in Egypt"), fontsize=5.8,
            color=MUTED, ha="left", va="top", zorder=13)
    axl = fig.add_axes([(9.07) / PW, (2.06) / PH, 1.36 / PW, 1.20 / PH],
                       zorder=13)
    axl.set_axis_off()
    gj = json.load(open(os.path.join(RAW, "egypt_outline.geojson")))
    feats = gj["features"] if gj.get("type") == "FeatureCollection" else [gj]
    for f in feats:
        g = shape(f["geometry"])
        polys = list(g.geoms) if hasattr(g, "geoms") else [g]
        for p in polys:
            axl.add_patch(MplPolygon(np.asarray(p.exterior.coords), closed=True,
                                     facecolor="#E7E0D1", edgecolor="#A99E8B",
                                     lw=0.55, zorder=13))
    axl.set_xlim(24.4, 36.4)
    axl.set_ylim(21.6, 32.1)
    axl.set_aspect("equal")
    axl.plot([31.0], [30.79], marker="o", ms=3.2, mfc=ACCENT, mec="white",
             mew=0.6, zorder=14)
    axl.text(30.74, 30.28, ar("Tanta"), fontsize=5.0, color=INK, ha="right",
             va="top", zorder=14)

    # --- footnote: sources
    y = 1.30
    for line in ["Source: Landsat 8 Collection 2 Level-2, TIRS Band 10 · USGS/NASA",
                 "Roads, buildings and canals © OpenStreetMap contributors · ODbL",
                 "Projection: EPSG:32636 · UTM zone 36N · © Maher Mohamed"]:
        ov.text(RR - 0.20, y, ar(line), fontsize=5.0, color=MUTED, ha="right",
                va="top", zorder=13)
        y -= 0.19


def marks(fig, ov):
    """Neatline, scale bar and north arrow in the margins under the map."""
    ov.add_patch(Rectangle((MAP_X, MAP_Y), MAP_W, MAP_H, facecolor="none",
                           edgecolor=RULE, lw=0.7, zorder=12))
    km_per_in = (EXT[1] - EXT[0]) / 1000.0 / MAP_W
    seg = 1.0 / km_per_in
    bx, by = MAP_X, 0.26
    ov.add_patch(Rectangle((bx, by), seg * 2, 0.045, facecolor=to_rgba(PAPER, 0.9),
                           edgecolor=INK, lw=0.5, zorder=13))
    ov.add_patch(Rectangle((bx, by), seg, 0.045, facecolor=INK, edgecolor=INK,
                           lw=0.5, zorder=13.1))
    for i, lab in enumerate(["0", "1", "2"]):
        ov.text(bx + i * seg, by - 0.03, lab, fontsize=4.6, color=MUTED,
                ha="center", va="top", family=LAT, zorder=13)
    ov.text(bx + 2 * seg + 0.08, by - 0.03, "km", fontsize=4.6, color=MUTED,
            ha="left", va="top", family=LAT, zorder=13)

    nx, ny, r = MAP_X + MAP_W - 0.20, 0.255, 0.108
    ov.add_patch(Circle((nx, ny), r, facecolor="none", edgecolor=INK, lw=0.5,
                        zorder=13))
    ov.add_patch(MplPolygon([[nx, ny + r * 0.84], [nx - r * 0.42, ny - r * 0.56],
                             [nx + r * 0.42, ny - r * 0.56]], closed=True,
                            facecolor=INK, edgecolor="none", zorder=13))
    ov.text(nx, ny + r + 0.03, "N", fontsize=4.8, color=INK, ha="center",
            va="bottom", family=LAT, fontweight="bold", zorder=13)


def main():
    a, osm, lab, bnd, lst = load()
    areas, city_km2 = class_areas(a, lst)
    fig = plt.figure(figsize=(PW, PH), dpi=300)
    fig.patch.set_facecolor(PAPER)
    ax = draw_map(fig, osm, lab, bnd, lst)
    place_labels(ax, lab)
    ov = fig.add_axes([0, 0, 1, 1], zorder=12)
    ov.set_xlim(0, PW); ov.set_ylim(0, PH); ov.set_axis_off()
    ov.patch.set_alpha(0)
    rail(fig, ov, areas, city_km2)
    marks(fig, ov)
    png = os.path.join(OUTD, "tanta_uhi_sheet_en.png")
    fig.savefig(png, dpi=300, facecolor=PAPER)
    fig.savefig(png.replace(".png", ".pdf"), facecolor=PAPER)
    print("wrote", png, "map", round(MAP_W, 2), "x", round(MAP_H, 2))


if __name__ == "__main__":
    main()
