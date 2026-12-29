#!/usr/bin/env python3
"""
analyse.py - turn the Landsat Level-2 inputs into land surface temperature,
land-cover fractions, a 500 m grid of heat statistics and the city/rural
comparison that defines the urban heat island.

Method (short form)
  LST        = DN * 0.00341802 + 149.0 (kelvin), from the USGS ST_B10 surface
               temperature product. Emissivity is already handled inside the
               product, so no NDVI-based emissivity model is invented here.
  Composite  the map uses the mean of three cloud-free summer scenes
               (see data/raw/metadata.json) to damp single-date noise;
               each date is also reported on its own.
  NDVI       = (B5 - B4) / (B5 + B4)   surface reflectance, 0.0000275 x DN - 0.2
  NDBI       = (B6 - B5) / (B6 + B5)
  NDWI       = (B3 - B5) / (B3 + B5)
  Masking    QA_PIXEL bits 0-5 (fill, dilated cloud, cirrus, cloud, shadow, snow)
  Classes    water: NDWI > 0.10
             vegetation: NDVI >= 0.30
             built-up: NDVI < 0.30 and NDBI >= 0
             bare / other: NDVI < 0.30 and NDBI < 0
  City       OSM administrative boundary of Tanta (relation 3603506)
  Rural ring land 0.5-3.0 km outside the city boundary, water excluded
  UHI        mean LST(city) - mean LST(rural ring)

Output (data/derived/)
  stats.json, grid.csv, rings.csv, arrays.npz

Run:  python scripts/analyse.py
"""

from __future__ import annotations

import csv
import json
import os

import numpy as np
import rasterio
from rasterio.features import rasterize
from scipy import stats as sps
from shapely.geometry import shape
from shapely.ops import transform as shp_transform
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # flat repository: every file sits next to the scripts
RAW = ROOT  # flat repository
OUT = ROOT  # flat repository
os.makedirs(OUT, exist_ok=True)

LST_SCALE, LST_OFFSET = 0.00341802, 149.0
SR_SCALE, SR_OFFSET = 2.75e-05, -0.2
CELL = 500.0          # metres, analysis grid
RING_INNER, RING_OUTER = 500.0, 3000.0
TO_UTM = Transformer.from_crs("EPSG:4326", "EPSG:32636", always_xy=True)
TO_LL = Transformer.from_crs("EPSG:32636", "EPSG:4326", always_xy=True)


def read(name: str):
    with rasterio.open(os.path.join(RAW, name)) as ds:
        return ds.read(1).astype("float64"), ds.transform


def lst_celsius(dn: np.ndarray, clear: np.ndarray) -> np.ndarray:
    v = dn * LST_SCALE + LST_OFFSET - 273.15
    v[dn == 0] = np.nan
    v[~clear] = np.nan
    return v


def main() -> int:
    lst_dn, T = read("primary_lst.tif")
    red_dn, _ = read("primary_red.tif")
    nir_dn, _ = read("primary_nir.tif")
    swir_dn, _ = read("primary_swir1.tif")
    green_dn, _ = read("primary_green.tif")
    qa, _ = read("primary_qa.tif")

    meta = json.load(open(os.path.join(RAW, "metadata.json")))
    scene = meta["scenes"][0]
    extra_scenes = meta["scenes"][1:]

    h, w = lst_dn.shape
    res = T.a
    extent = (T.c, T.c + w * res, T.f + h * T.e, T.f)      # xmin, xmax, ymin, ymax

    # ---- masks -----------------------------------------------------------
    qa = qa.astype("int64")
    bad_bits = 1 | 2 | 4 | 8 | 16 | 32                      # fill, cloud, cirrus, shadow, snow
    clear = ((qa & bad_bits) == 0) & (lst_dn > 0)
    for a in (red_dn, nir_dn, swir_dn, green_dn):
        clear &= a > 0

    # ---- temperature: primary date + summer composite --------------------
    lst_primary = lst_celsius(lst_dn, clear)
    dates = [{"role": "primary", "id": scene["scene_id"],
              "date_utc": scene["datetime_utc"], "lst": lst_primary}]
    for sc in extra_scenes:
        dn, _ = read(f"{sc['role']}_lst.tif")
        dates.append({"role": sc["role"], "id": sc["scene_id"],
                      "date_utc": sc["datetime_utc"], "lst": lst_celsius(dn, np.ones_like(clear))})

    stack = np.stack([d["lst"] for d in dates])
    lst_c = np.nanmean(stack, axis=0)
    lst_c[~clear] = np.nan

    # ---- indices ---------------------------------------------------------
    def sr(dn):
        v = dn * SR_SCALE + SR_OFFSET
        v[dn == 0] = np.nan
        return v

    r, n, s1, g = sr(red_dn), sr(nir_dn), sr(swir_dn), sr(green_dn)
    with np.errstate(invalid="ignore", divide="ignore"):
        ndvi = (n - r) / (n + r)
        ndbi = (s1 - n) / (s1 + n)
        ndwi = (g - n) / (g + n)
    for a in (ndvi, ndbi, ndwi):
        a[~clear] = np.nan

    water = clear & (ndwi > 0.10) & (ndvi < 0.15)
    veg = clear & (ndvi >= 0.30) & ~water
    built = clear & (ndvi < 0.30) & (ndbi >= 0) & ~water
    bare = clear & (ndvi < 0.30) & (ndbi < 0) & ~water

    # ---- zones -----------------------------------------------------------
    gj = json.load(open(os.path.join(RAW, "tanta_boundary.geojson")))
    city_ll = shape(gj["features"][0]["geometry"])
    city = shp_transform(TO_UTM.transform, city_ll)
    city_area_km2 = city.area / 1e6

    city_mask = rasterize([(city, 1)], out_shape=(h, w), transform=T,
                          fill=0, dtype="uint8").astype(bool)
    ring = city.buffer(RING_OUTER).difference(city.buffer(RING_INNER))
    ring_mask = rasterize([(ring, 1)], out_shape=(h, w), transform=T,
                          fill=0, dtype="uint8").astype(bool)

    rural = ring_mask & clear & ~water
    urban = city_mask & clear & ~water

    def mean(a):
        a = a[np.isfinite(a)]
        return float(a.mean()) if a.size else float("nan")

    rural_mean = mean(lst_c[rural])
    uhi = mean(lst_c[urban]) - rural_mean

    stats = {
        "scene": {
            "id": scene["scene_id"],
            "platform": scene["platform"],
            "date_utc": scene["datetime_utc"],
            "path_row": scene["path_row"],
            "cloud_cover_pct": scene["cloud_cover_pct"],
            "sun_elevation_deg": scene["sun_elevation_deg"],
            "crs": "EPSG:32636",
            "pixel_m": abs(res),
            "local_solar_time": "11:23 (UTC+2, Egypt standard time)",
        },
        "composite": {
            "n_dates": len(dates),
            "dates": [d["date_utc"][:10] for d in dates],
            "scene_ids": [d["id"] for d in dates],
        },
        "city": {
            "name": "Tanta",
            "name_ar": "طنطا",
            "osm_relation": gj["features"][0]["properties"]["osm_relation"],
            "area_km2": round(city_area_km2, 2),
            "population_osm": gj["features"][0]["properties"]["population"],
        },
        "study_area_km2": round((extent[1] - extent[0]) * (extent[3] - extent[2]) / 1e6, 2),
        "valid_pixels_pct": round(100 * clear.mean(), 2),
        "lst_c": {
            "study_mean": round(mean(lst_c), 2),
            "study_min": round(float(np.nanmin(lst_c)), 2),
            "study_max": round(float(np.nanmax(lst_c)), 2),
            "city_mean": round(mean(lst_c[urban]), 2),
            "city_min": round(float(np.nanmin(lst_c[urban])), 2),
            "city_max": round(float(np.nanmax(lst_c[urban])), 2),
            "rural_mean": round(rural_mean, 2),
            "rural_min": round(float(np.nanmin(lst_c[rural])), 2),
            "rural_max": round(float(np.nanmax(lst_c[rural])), 2),
            "uhi_intensity": round(uhi, 2),
        },
        "per_date": [],
        "classes": {},
        "cover_pct_city": {},
    }

    for d in dates:
        arr = d["lst"]
        stats["per_date"].append({
            "date_utc": d["date_utc"],
            "scene_id": d["id"],
            "city_mean": round(mean(arr[urban]), 2),
            "rural_mean": round(mean(arr[rural]), 2),
            "uhi": round(mean(arr[urban]) - mean(arr[rural]), 2),
        })

    names = {"built": built, "veg": veg, "bare": bare, "water": water}
    for k, m in names.items():
        inside = m & city_mask
        stats["classes"][k] = {
            "mean_lst": round(mean(lst_c[inside]), 2),
            "n_pixels": int(inside.sum()),
            "area_km2": round(inside.sum() * res * res / 1e6, 2),
        }
        stats["cover_pct_city"][k] = round(100 * inside.sum() / city_mask.sum(), 1)

    stats["cooling_built_minus_veg"] = round(
        stats["classes"]["built"]["mean_lst"] - stats["classes"]["veg"]["mean_lst"], 2)

    anom = lst_c - rural_mean
    hot_px = urban & (anom > 3.0)
    stats["city_area_above_3k_pct"] = round(100 * hot_px.sum() / urban.sum(), 1)
    stats["city_area_above_3k_km2"] = round(float(hot_px.sum() * res * res / 1e6), 2)

    # ---- 500 m grid ------------------------------------------------------
    x0, x1, y0, y1 = extent
    nx = int(np.floor((x1 - x0) / CELL))
    ny = int(np.floor((y1 - y0) / CELL))
    rows, cols = np.mgrid[0:h, 0:w]
    xs = x0 + (cols + 0.5) * res
    ys = y0 + (h - rows - 0.5) * res
    gi = np.clip(((xs - x0) // CELL).astype(int), 0, nx - 1)
    gj_ = np.clip(((y1 - ys) // CELL).astype(int), 0, ny - 1)
    cell_id = gj_ * nx + gi
    ncell = nx * ny

    bld = np.loadtxt(os.path.join(RAW, "buildings.csv"), delimiter=",", skiprows=1)
    bux, buy = TO_UTM.transform(bld[:, 1], bld[:, 2])
    bgi = np.clip(((bux - x0) // CELL).astype(int), 0, nx - 1)
    bgj = np.clip(((y1 - buy) // CELL).astype(int), 0, ny - 1)
    bld_count = np.bincount(bgj * nx + bgi, minlength=ncell).astype(float)

    valid_px = np.isfinite(lst_c)
    n_all = np.bincount(cell_id.ravel(), minlength=ncell).astype(float)
    n_clear = np.bincount(cell_id[valid_px], minlength=ncell).astype(float)
    s_lst = np.bincount(cell_id[valid_px], weights=lst_c[valid_px], minlength=ncell)
    s_ndvi = np.bincount(cell_id[valid_px], weights=ndvi[valid_px], minlength=ncell)
    n_veg = np.bincount(cell_id[veg], minlength=ncell).astype(float)
    n_built = np.bincount(cell_id[built], minlength=ncell).astype(float)
    n_water = np.bincount(cell_id[water], minlength=ncell).astype(float)
    n_city = np.bincount(cell_id[city_mask], minlength=ncell).astype(float)

    with np.errstate(invalid="ignore", divide="ignore"):
        g_lst = s_lst / n_clear
        g_ndvi = s_ndvi / n_clear
        g_veg = n_veg / n_all
        g_built = n_built / n_all
        g_water = n_water / n_all
        g_city = n_city / n_all
    g_density = bld_count / (CELL * CELL / 1e6)

    cxc, cyc = city.centroid.x, city.centroid.y
    gx = x0 + (np.arange(nx) + 0.5) * CELL
    gy = y1 - (np.arange(ny) + 0.5) * CELL
    GX, GY = np.meshgrid(gx, gy)
    g_dist = np.hypot(GX - cxc, GY - cyc).ravel() / 1000.0
    p_dist = np.hypot(xs - cxc, ys - cyc) / 1000.0

    ok = (n_clear / n_all > 0.8) & (g_water < 0.05)

    def corr(a, b, label, subset=None):
        m = ok & np.isfinite(a) & np.isfinite(b)
        if subset is not None:
            m &= subset
        x, y = a[m], b[m]
        r_, p_ = sps.pearsonr(x, y)
        rho, _ = sps.spearmanr(x, y)
        slope = float(np.polyfit(x, y, 1)[0])
        return {"pair": label, "n": int(m.sum()), "r": round(float(r_), 3),
                "r2": round(float(r_ ** 2), 3), "p": float(f"{p_:.3g}"),
                "spearman": round(float(rho), 3), "slope": slope}

    in_city = g_city >= 0.5
    stats["relationships"] = [
        corr(g_ndvi, g_lst, "LST vs NDVI"),
        corr(g_veg, g_lst, "LST vs green fraction"),
        corr(g_built, g_lst, "LST vs built-up fraction"),
        corr(g_density, g_lst, "LST vs building density", subset=in_city),
        corr(g_dist, g_lst, "LST vs distance from centre"),
    ]

    sens = []
    for thr in (0.25, 0.30, 0.35):
        v = clear & (ndvi >= thr) & ~water
        nv = np.bincount(cell_id[v], minlength=ncell).astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            gv = nv / n_all
        c = corr(gv, g_lst, f"NDVI>={thr}")
        sens.append({"threshold": thr, "r": c["r"], "n": c["n"]})
    stats["green_threshold_sensitivity"] = sens

    # ---- distance rings --------------------------------------------------
    rings = []
    for r0 in np.arange(0, 8.0, 0.5):
        m = valid_px & ~water & (p_dist >= r0) & (p_dist < r0 + 0.5)
        if m.sum() < 50:
            continue
        rings.append({
            "ring_km": float(r0 + 0.25),
            "lst": round(mean(lst_c[m]), 2),
            "ndvi": round(mean(ndvi[m]), 3),
            "veg_pct": round(100 * (veg & m).sum() / m.sum(), 1),
            "built_pct": round(100 * (built & m).sum() / m.sum(), 1),
            "n": int(m.sum()),
        })
    stats["rings"] = rings

    # ---- hotspots --------------------------------------------------------
    lms = json.load(open(os.path.join(RAW, "landmarks.json")))
    lm_xy = [(l, *TO_UTM.transform(l["lon"], l["lat"])) for l in lms]

    cand = np.where(ok & in_city)[0]
    order = cand[np.argsort(-g_lst[cand])][:6]
    hotspots = []
    for rank, i in enumerate(order, start=1):
        x, y = GX.ravel()[i], GY.ravel()[i]
        lon, lat = TO_LL.transform(x, y)
        best, bd = None, 1e9
        for l, lx, ly in lm_xy:
            d = float(np.hypot(lx - x, ly - y))
            if d < bd:
                best, bd = l, d
        hotspots.append({
            "rank": rank, "x": float(x), "y": float(y),
            "lon": round(lon, 5), "lat": round(lat, 5),
            "lst": round(float(g_lst[i]), 2),
            "anomaly": round(float(g_lst[i]) - rural_mean, 2),
            "ndvi": round(float(g_ndvi[i]), 3),
            "veg_pct": round(100 * float(g_veg[i]), 1),
            "built_pct": round(100 * float(g_built[i]), 1),
            "density": round(float(g_density[i]), 0),
            "nearest_landmark": (best["name_en"] or best["name"]) if best else None,
            "nearest_landmark_ar": best["name"] if best else None,
            "landmark_kind": best["kind"] if best else None,
            "distance_m": round(bd, 0),
        })
    stats["hotspots"] = hotspots

    # ---- write -----------------------------------------------------------
    with open(os.path.join(OUT, "stats.json"), "w") as fh:
        json.dump(stats, fh, indent=2, ensure_ascii=False)

    with open(os.path.join(OUT, "grid.csv"), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["x_utm36n", "y_utm36n", "dist_km", "lst_c", "ndvi",
                     "green_frac", "built_frac", "water_frac", "city_frac",
                     "buildings_per_km2"])
        for i in range(ncell):
            if not ok[i]:
                continue
            wr.writerow([f"{GX.ravel()[i]:.1f}", f"{GY.ravel()[i]:.1f}",
                         f"{g_dist[i]:.3f}", f"{g_lst[i]:.3f}", f"{g_ndvi[i]:.3f}",
                         f"{g_veg[i]:.4f}", f"{g_built[i]:.4f}", f"{g_water[i]:.4f}",
                         f"{g_city[i]:.4f}", f"{g_density[i]:.0f}"])

    with open(os.path.join(OUT, "rings.csv"), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["ring_km", "lst_c", "ndvi", "green_pct", "built_pct", "pixels"])
        for r_ in rings:
            wr.writerow([r_["ring_km"], r_["lst"], r_["ndvi"], r_["veg_pct"],
                         r_["built_pct"], r_["n"]])

    np.savez_compressed(
        os.path.join(OUT, "arrays.npz"),
        lst_c=lst_c.astype("float32"),
        lst_primary=lst_primary.astype("float32"),
        ndvi=ndvi.astype("float32"),
        ndbi=ndbi.astype("float32"),
        clear=clear, city=city_mask, ring=ring_mask,
        water=water, veg=veg, built=built, bare=bare,
        extent=np.array(extent), res=np.array([res]),
        grid_shape=np.array([ny, nx]),
        grid_lst=g_lst.reshape(ny, nx),
        grid_valid=ok.reshape(ny, nx),
        grid_city=g_city.reshape(ny, nx),
        grid_veg=g_veg.reshape(ny, nx),
        grid_built=g_built.reshape(ny, nx),
    )

    s = stats
    print(f"scenes     {s['composite']['dates']}")
    print(f"city       {s['city']['area_km2']} km2   valid {s['valid_pixels_pct']}%")
    print(f"LST city   {s['lst_c']['city_mean']} C   rural {s['lst_c']['rural_mean']} C   UHI {s['lst_c']['uhi_intensity']} K")
    print(f"max LST    study {s['lst_c']['study_max']} C   city {s['lst_c']['city_max']} C")
    print(f"cover      {s['cover_pct_city']}")
    print(f"above +3K  {s['city_area_above_3k_pct']}%  ({s['city_area_above_3k_km2']} km2)")
    for c in s["relationships"]:
        print(f"  {c['pair']:30s} r={c['r']:+.3f} r2={c['r2']:.3f} n={c['n']} p={c['p']}")
    print("classes", {k: v["mean_lst"] for k, v in s["classes"].items()})
    for d in s["per_date"]:
        print("  date", d["date_utc"][:10], "city", d["city_mean"], "rural", d["rural_mean"], "UHI", d["uhi"])
    for hp in hotspots:
        print(f"  hot {hp['rank']}: {hp['lst']}C  ndvi {hp['ndvi']}  near {hp['nearest_landmark']} ({hp['distance_m']} m)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
