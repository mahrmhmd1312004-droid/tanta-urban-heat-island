# Data licences

| Input | Source | Licence | Terms |
|---|---|---|---|
| Landsat 8 OLI/TIRS Collection 2 Level-2 (ST_B10, SR_B2–SR_B6, QA_PIXEL) | USGS Earth Resources Observation and Science Center, distributed through the Microsoft Planetary Computer STAC API | Public domain | No restrictions; credit USGS/NASA |
| Tanta administrative boundary (OSM relation 3603506) | OpenStreetMap contributors | ODbL 1.0 | Attribution and share-alike on derived databases |
| Building footprints, road network, canals, place nodes | OpenStreetMap contributors | ODbL 1.0 | Attribution and share-alike on derived databases |
| Gharbia governorate boundary (OSM relation 3584607) | OpenStreetMap contributors | ODbL 1.0 | Attribution and share-alike on derived databases |
| Egypt national outline | Natural Earth 1:50m admin-0 | Public domain | No restrictions |
| IBM Plex Sans Arabic (Regular, Medium, SemiBold, Bold) | IBM | SIL Open Font License 1.1 | Full text in `fonts/OFL.txt`; the fonts are redistributed unmodified |

## What the share-alike means here

The maps and the sheet are a Produced Work under ODbL: they carry the attribution
"© OpenStreetMap contributors · ODbL" on the sheet, and that is what the licence asks
of a rendered map. `data/derived/osm_utm.json` is a derivative database of OSM
geometry; anyone redistributing that file, or a modified version of it, must keep it
under ODbL 1.0 and credit OpenStreetMap contributors.

The Landsat imagery and the derived temperature arrays are not subject to ODbL: the
USGS product is public domain, and `data/derived/arrays.npz` is computed from it.

## Attribution as printed on the sheet

- المصدر: Landsat 8 Collection 2 Level-2، TIRS Band 10 · USGS/NASA
- الطرق والمباني والترع: © مساهمو OpenStreetMap · ODbL
- إسقاط: EPSG:32636 · UTM zone 36N · © ماهر محمد
