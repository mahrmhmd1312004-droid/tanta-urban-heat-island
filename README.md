# Urban heat island of Tanta, Egypt — Landsat summer 2026

How much hotter the ground inside Tanta is than the farmland around it, where inside
the city the heat concentrates, and how that heat relates to green cover and building
density. Built from Landsat 8 Collection 2 Level-2 thermal imagery.

![Surface urban heat island of Tanta](tanta_uhi_sheet_en.png)

The same sheet in Arabic: [tanta_uhi_sheet_ar.png](tanta_uhi_sheet_ar.png) — identical
figure, raster and numbers, with every label in Arabic.

## The question

Tanta is the capital of Gharbia, in the middle of the Delta, and the second largest
city in the governorate. Air temperature is measured at stations, but the surface
temperature that a person actually stands on — asphalt, roofs, soil, crops — is not
measured anywhere for the city. Satellite thermal imagery measures it directly.

This project asks three things: how much hotter the city surface is than its rural
surroundings, which parts of the city carry that heat, and whether green cover and
building density explain the pattern.

## Result

| Measure | Value |
|---|---|
| City area (OSM boundary) | 36.97 km² |
| Mean land surface temperature, city | **40.5 °C** |
| Mean land surface temperature, rural ring (0.5–3 km outside) | **37.7 °C** |
| Urban heat island intensity (SUHI) | **+2.75 K** |
| City area more than 3 K above the rural mean | **55.6 %** (20.6 km²) |
| Hottest 500 m cell inside the city | **45.4 °C** |
| Built-up vs vegetated surface | **42.3 °C vs 37.8 °C** (4.6 K apart) |
| Correlation LST ↔ NDVI (500 m cells) | **r = −0.78** (r² = 0.61, n = 899) |
| Correlation LST ↔ green fraction | **r = −0.78**, slope −0.63 °C per 10 % green |
| Correlation LST ↔ building density (city cells) | **r = +0.46** (n = 147) |

Per-date UHI intensity: +3.28 K (13 Jul 2026), +3.75 K (29 Jul 2026), +1.24 K
(15 Sep 2026). The map uses the mean of the three dates. The three scenes agree on the
sign and the order of magnitude, and their spread shows how far a single date can move
the number.

The six temperature classes, counted inside the boundary, add up to the city area:

| Class (°C) | Area inside the city | Share |
|---|---|---|
| below 37 | 5.50 km² | 14.9 % |
| 37 to 39 | 5.37 km² | 14.5 % |
| 39 to 40.5 | 4.22 km² | 11.4 % |
| 40.5 to 42 | 10.01 km² | 27.1 % |
| 42 to 44 | 8.20 km² | 22.2 % |
| above 44 | 3.66 km² | 9.9 % |
| **total** | **36.97 km²** | 100 % |

## The map

One map owns the left of the page and a narrow rail of three cards holds the reading
matter on the right, everything on one grid with the same margins all round.

The whole study window is drawn, farmland included, not a cut-out city shape. The
boundary is a thin dark line laid over the surface, so the city sits in its
surroundings instead of floating on the paper. The surface is classified into six
temperature bands, each a flat colour, so a patch of colour reads back to the legend
and the legend can be counted as area.

Over the bands sit the real map contents from OpenStreetMap: 23,676 building footprints
as a dark whisper, the road network weighted by class so the arterial skeleton reads
first, and the canals as thin blue lines. Place names are Arabic names from OSM nodes
(طنطا، محلة مرحوم، سبرباي، الجهرية، منيل الهويشات، كفر أبو داوود، كفر شيخ سليم، عزبة
الإصلاح، دفرة، جامعة طنطا), each drawn with a thin white halo so it holds over the dark
farmland and over the hot core alike. The labels are placed by a collision test, so
none of them sits on another.

The rail carries, in order: the title with the four headline numbers (40.5 °C city
mean, 37.7 °C rural ring, +2.75 K difference, 55.6 % of the city more than 3 K above
the rural mean); the temperature legend with the area each class covers inside the
city; and a small locator of Egypt with Tanta marked. The scale bar sits bottom left
and the north arrow bottom right, in the white margin under the map, never on the
data. The sources and the credit close the rail.

The sheet exists in two languages: `tanta_uhi_sheet_en` is the English one and is the
figure published above, `tanta_uhi_sheet_ar` is the same figure with the labels in
Arabic, which is the version Maher uses himself. Same raster, same margins, same
composition; only the words change, and the English title is set smaller because the
Latin line is longer than the Arabic one at the same size.

The whole sheet is set in one type family, IBM Plex Sans Arabic, with hierarchy from
weight rather than size. Every label names the quantity it measures rather than
describing it, and no line on the sheet mixes scripts: where an abbreviation belongs
beside an Arabic term it is a short parenthetical run at the end of the line (LST,
SUHI), and the legend header splits into an Arabic line carrying the unit and a Latin
line carrying the abbreviation and the sensor.

The cross-sections (transects A-A1, B-B1, C-C1) are computed by `transects.py`
and saved in `transects.json`, but they are not on this sheet. The sheet
is the map and the numbers; the profiles live in the data.

## Data

| Input | Source | Licence |
|---|---|---|
| Landsat 8 OLI/TIRS, Collection 2 Level-2 (ST_B10 surface temperature, SR_B2–SR_B6 reflectance, QA_PIXEL) | USGS / NASA, via the Microsoft Planetary Computer STAC API | Public domain (USGS) |
| Tanta administrative boundary (OSM relation 3603506) | OpenStreetMap contributors | ODbL 1.0 |
| Building footprints (23,676 polygons) and the road network, drawn as map context | OpenStreetMap contributors | ODbL 1.0 |
| Egypt outline and Gharbia governorate (locator inset) | Natural Earth 1:50m; OpenStreetMap (relation 3584607) | Public domain; ODbL 1.0 |
| Typeface: IBM Plex Sans Arabic | IBM, SIL Open Font License 1.1 | OFL 1.1 (`OFL.txt`) |

Scenes used (all Landsat 8, path/row 177/039, 0 % cloud). The land cover and NDVI come
from the 13 July scene; the temperature map is the mean of all three.

| Role | Scene | Date (UTC) | Cloud |
|---|---|---|---|
| primary (reflectance + LST) | LC08_L2SP_177039_20260713_02_T1 | 2026-07-13 | 0.0 % |
| LST | LC08_L2SP_177039_20260729_02_T1 | 2026-07-29 | 0.0 % |
| LST | LC08_L2SP_177039_20260915_02_T1 | 2026-09-15 | 0.0 % |

Scene selection checks both cloud cover and how much of the study window actually has
data: two candidate scenes that looked clean in the metadata covered only half the
study area (the rest was fill), so they were rejected.

## Method

1. **Surface temperature.** `LST = DN × 0.00341802 + 149.0` K from the USGS ST_B10
   product, then −273.15 for °C. The Level-2 product already carries the emissivity
   and atmospheric correction, so no NDVI-based emissivity model was invented on top.
2. **Masking.** QA_PIXEL bits 0–5 (fill, dilated cloud, cirrus, cloud, shadow, snow)
   are cleared before any statistics are computed.
3. **Indices.** NDVI = (B5−B4)/(B5+B4), NDBI = (B6−B5)/(B6+B5), NDWI = (B3−B5)/(B3+B5)
   on surface reflectance (`0.0000275 × DN − 0.2`).
4. **Land cover.** water: NDWI > 0.10 · vegetation: NDVI ≥ 0.30 · built-up:
   NDVI < 0.30 and NDBI ≥ 0 · bare: NDVI < 0.30 and NDBI < 0.
5. **Zones.** City = OSM boundary. Rural ring = land 0.5–3.0 km outside the boundary,
   water excluded, so the ring is farmland and villages rather than the city edge.
6. **UHI intensity** = mean LST(city) − mean LST(rural ring).
7. **Grid.** 500 m cells; per cell: mean LST, mean NDVI, green / built-up / water
   fraction, OSM building count, distance from the city centroid. Cells with under
   80 % valid pixels or over 5 % water are dropped from the correlations.
8. **Statistics.** Pearson r with p-value, Spearman rho, ordinary least squares slope.
   The green-cover threshold (NDVI 0.25 / 0.30 / 0.35) was varied to check that the
   correlation is not an artefact of one cut-off (r stays between −0.76 and −0.79).

Projection: **EPSG:32636** (WGS 84 / UTM zone 36N) for all analysis and the map. The
map carries its scale bar and north arrow in that projection.

## Limits

- **Daytime snapshot, not air temperature.** Landsat crosses at about 11:23 local
  time; LST is the temperature of the surface, which runs much hotter than the air in
  the shade. Night-time UHI is usually weaker and differently shaped.
- **Thermal resolution.** TIRS is 100 m, resampled to the 30 m grid; streets and small
  courtyards are smoothed out.
- **Three dates in one summer.** Enough for a stable mean, not a trend. Nothing here
  says how the city has warmed over the years.
- **Density is OSM buildings, not census population.** OSM completeness varies across
  the city, and the OSM population tag (658,798) is community-entered, not CAPMAS. Real
  shiakha population from CAPMAS would make the density result stronger.
- **No neighbourhood polygons.** OSM has no shiakha boundaries for Tanta, so hotspots
  are reported as 500 m cells with the nearest named landmark, not by district name.
- **Water is effectively absent** in the 30 m classification (canals are sub-pixel), so
  any water figure rests on a small number of pixels.
- **The rural ring is a definition.** 0.5–3 km is chosen to stay outside the built
  edge while remaining farmland; a different ring width moves the intensity by a few
  tenths of a kelvin, not the conclusion.

## Files

| file | what it is |
|---|---|
| `fetch_data.py` | scene search, band download, boundary and governorate outlines |
| `fetch_osm.py` | buildings and roads from OpenStreetMap, projected to UTM 36N |
| `fetch_places.py` | the named places used as map labels |
| `fetch_labels.py` | Arabic place names and the canal geometries |
| `analyse.py` | LST, indices, land cover, zones, 500 m grid, statistics |
| `transects.py` | the three cross-sections, saved but not drawn on the sheet |
| `render_sheet.py` | the Arabic sheet, PNG at 300 dpi and PDF |
| `render_sheet_en.py` | the English sheet, same figure and geometry |
| `stats.json` | every number quoted above |
| `grid.csv` | the 500 m cells: LST, NDVI, fractions, building count |
| `rings.csv` | LST by distance ring from the boundary |
| `places.json` | the label points |
| `labels.json` | Arabic names and canal geometries for the map |
| `osm_utm.json` | buildings and roads as drawn |
| `arrays.npz` | the classified arrays the sheet is drawn from |
| `transects.json` | the cross-section profiles |
| `metadata.json` | the scenes used, their ids and the STAC query |
| `tanta_boundary.geojson` | the city boundary |
| `egypt_outline.geojson` | the locator outline |
| `tanta_uhi_sheet_en.png` / `.pdf` | the sheet in English, the figure published above |
| `tanta_uhi_sheet_ar.png` / `.pdf` | the same sheet in Arabic |
| the four IBM Plex Sans Arabic weights and `OFL.txt` | |
| `DATA_LICENCE.md` | licences of every input |

## Re-running

```bash
pip install -r requirements.txt
python fetch_data.py     # scene search and band download
python fetch_osm.py      # buildings, roads, canals
python fetch_places.py   # label points
python fetch_labels.py   # Arabic names, canal lines
python analyse.py        # LST, indices, zones, grid, statistics
python transects.py      # cross-sections
python render_sheet.py      # writes the Arabic PNG and PDF
python render_sheet_en.py   # writes the English PNG and PDF
```

Everything is plain Python: rasterio for the imagery, geopandas and shapely for the
vectors, numpy and scipy for the analysis, matplotlib for the sheet, arabic-reshaper
and python-bidi for the Arabic text.

The rasters themselves are not committed: `fetch_data.py` downloads them into a `data/`
folder (about 60 MB). The repository is flat, the way the Cairo projects are: the scripts,
the derived files and the sheet sit next to each other at the root, and each script reads
and writes there. The derived files the numbers and the map come from are committed, so the
sheet can be re-rendered and every figure checked without downloading a scene.

## Licence

Code: MIT (`LICENSE`). Data: see `DATA_LICENCE.md` — Landsat is public domain,
OpenStreetMap is ODbL 1.0, Natural Earth is public domain, IBM Plex Sans Arabic is
OFL 1.1.

---

## بالعربي: نفس المشروع بكلامي

أنا ماهر، خريج مساحة. المشروع ده عن **الجزيرة الحرارية في طنطا**، مدينتي.

الفكرة بسيطة: الأقمار الصناعية لاندسات بتبص على الأرض من فوق، وبتقيس **حرارة السطح
نفسه** مش حرارة الهوا. فأنا سحبت تلات صور صافية لطنطا في الصيف (يوليو وسبتمبر ٢٠٢٦)،
وحسبت حرارة كل نقطة فيها بمساحة ٣٠ متر، وطلعت خريطة بتوريك فين الحر بيلتزم في المدينة.

**النتيجة:** وسط طنطا أدفأ من الريف اللي حوالينها بـ **٢.٧٥ درجة**. وأكتر من نص مساحة
المدينة (٥٥٪) سخن أكتر من الريف بأكتر من ٣ درجات. أحر بقعة داخل المدينة وصلت **٤٥.٤
درجة** على السطح.

**وليه؟** الغطاء النباتي هو الفرق. المناطق اللي فيها زرع أو أشجار أبرد من المناطق
المبنية بـ **٤.٦ درجة**. وكل ما الخضرة تزيد في أي منطقة الحرارة تقل: كل ١٠٪ خضرة زيادة
تعمل حوالي **نص درجة** تبريد. ده الرقم اللي أنا اعتمدت عليه.

الشيت دلوقتي: الخريطة الكبيرة على شمال الصفحة وحواليها هامش أبيض حقيقي، وعلى اليمين
عمود رفيع فيه تلات كروت. الخريطة بترسم منطقة الدراسة كلها مش المدينة مقطوعة: الزرع
حوالين المدينة باين، وحدود المدينة خط غامق رفيع فوق الألوان. السطح مقسوم ست فئات حرارة،
كل فئة لون ثابت. وعلى الفئات دي الشوارع والمباني من OpenStreetMap بخطوط ومساحات باهتة،
والترع بخطوط زرقا رفيعة، وأسماء الأماكن بالعربي بخط أبيض رفيع حوالين الحروف عشان تبان
على الغامق والفاتح.

والعمود اليمين فيه: العنوان والأربع أرقام الكبيرة، وبعدها المفتاح ومعاه مساحة كل فئة
جوه حدود المدينة (المجموع ٣٦.٩٧ كم²، يعني المفتاح بيغطي المدينة كلها مش جزء منها)،
وتحته خريطة مصر الصغيرة وعليها نقطة طنطا. مقياس الرسم تحت شمال وبوصلة تحت يمين، في
الهامش الأبيض تحت الخريطة مش فوقها، والمصادر واسمي في آخر العمود.

الخط على الشيت كله خط واحد، IBM Plex Sans Arabic، والتفرقة بين العنوان واللابل بالميل
مش بالحجم. واللابل مكتوبة بمصطلحات دقيقة ومعاها الاختصار الإنجليزي اللي بيستخدمها
الناس: حرارة السطح (LST)، شدة الجزيرة الحرارية السطحية (SUHI)، وراس المفتاح اتقسم
سطرين: سطر عربي فيه اسم المتغير والوحدة، وتحته سطر لاتيني لوحده فيه الاختصار والحسّاس.

**اللي اتعلمته:** الصورة مش بتديك الحرارة على طول، لازم تحول الأرقام بقانون، وتشيل
السحاب والظل قبل أي حساب، وتقارن المدينة بالريف بنفس الطريقة في كل مرة.

**اللي مش موجود:** مفيش بيانات تعداد رسمية لكل حي، فاستخدمت عدد المباني من
OpenStreetMap كتقدير للكثافة. ولو جبت تعداد CAPMAS بالشياخات، النتيجة تبقى أقوى.
وكمان الصورة لحظة واحدة وقت الظهر، مش حرارة الليل.

الأرقام اللي على الشيت كلها محسوبة من البكسلات الأصلية، مش من الصورة الممهدة. وكل
الأرقام والخريطة في الريبو، والكود كله مفتوح وممكن يتشغل تاني.

---

Data: Landsat 8 Collection 2 Level-2, USGS/NASA, public domain. Boundary, buildings and
roads © OpenStreetMap contributors, ODbL 1.0. Locator outline: Natural Earth, public
domain. See `DATA_LICENCE.md`.
