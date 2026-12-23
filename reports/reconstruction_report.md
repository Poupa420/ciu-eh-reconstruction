# Reconstruction Report — CIU Education and Humanities Building (EH)

**Summary.** The exterior envelope is reconstructed on a footprint verified by independent sources, with **image-derived heights (single-view photo metrology, V3)** and image-derived facades from your two corner photos, CIU photos and CIU-tour drone panoramas. All 3 storeys exist as levels and slabs. The interior is an **ESTIMATED arrangement**: the 46 real FIBAA rooms with their real net areas are packed along an assumed double-loaded corridor, with stairs, toilets, light well, partitions and doors. No floor plan is public, so the **positions are assumptions**, not survey data.
Nothing in this model was surveyed on site.

![exterior](../renders/exterior_front.png)

## 1. Coordinate reference

| Item | Value |
|---|---|
| Projected CRS | EPSG:32636 (WGS 84 / UTM 36N) |
| Local origin (model 0,0) | E 538041, N 3897717 = 35.221770 N, 33.418010 E (footprint centroid, rounded to 1 m) |
| Local axes | X = grid east, Y = grid north, Z up; Z = 0 = assumed finished grade |
| True north | 0.241° anticlockwise of local +Y (grid convergence). Stored in IFC `TrueNorth` and EnergyPlus `North Axis` |
| Vertical datum | Grade ≈ 129.3 m (Copernicus GLO-30 DSM median, EGM2008) — estimate |
| Units | metres everywhere (validated) |

## 2. Building identification and footprint

Four sources were compared (see `renders/03_plan_sources_overlay_annotated.png`):

| Source | Result |
|---|---|
| **OSM way 690488226** (untagged building) | Primary footprint: 13 edges, **2,793.9 m²**, perimeter 284.2 m |
| **Microsoft ML footprint** (independent) | 2,816.9 m²; IoU 0.641 with OSM, Hausdorff 6.85 m, centroid offset 6.17 m |
| **Yandex** "CIU, Education and Humanities center" point | Falls **inside** the OSM footprint |
| **Sentinel-2** 10 m (2026-08-20) | Mean brightness 254 inside the OSM footprint vs 180 in a 10–40 m ring. The bright roof is where OSM/MS place it |
| **CIU official campus map** `build-20` "Education and Humanities Center (EH)" | Same name and a similar shape (IoU 0.57 after shifting), but **76 m north** of the building. Other CIU-map polygons are offset by 17–76 m in varying directions, so the campus map is schematic. Its position is rejected; its identity label is used |
| Google pano camera positions (metadata only) | 6.0 m outside the NW facade and 2.4 m outside the SE facade. Both pano references bracket this building |

The user's reference coordinate (35.222038, 33.417558) is 36 m from the footprint. It coincides with the first vertex of the offset CIU-map polygon, so it most likely came from that map.

**Footprint geometry** (verified plan, not surveyed):
- Length along the principal axis 119.3 m. Long-axis bearing 50.0° true (NE–SW).
- Width varies from 15 m (NE end) to 28.5 m (SW end). The bounding-rectangle width is 30.7 m.
- The SE facade is faceted (8 segments, outward normals 128–155°). The NW facade has 3 segments (312–335°).
- Positional uncertainty: ±7 m worst case (OSM–MS disagreement). Shape detail ±1–2 m.

## 3. Vertical structure (image-derived, V3 — `reports/height_metrology.md`)

| Level | FFL (m above grade) | Range | Basis |
|---|---|---|---|
| L0 Ground | 0.45 | 0.15–0.75 | Entrance steps in CIU photo 1 (estimated) |
| L1 First | 3.90 | 3.6–4.2 | Terrace soffit 3.4 m + slab. Ground storey 3.45 m |
| L2 Second | 8.10 | 7.7–8.4 | Upper floor-to-floor 4.2 m (3.95–4.4) |
| Roof (slab top) | 12.30 | 11.9–12.6 | 3.9 + 2 × 4.2 |
| Parapet top | 13.20 | 12.9–14.0 | Parapet 0.9 m (0.8–1.1) |

Method: single-view metrology on your photos (corner 1 = ENE, NE end near-frontal). The scale comes from the OSM NE end width (14.93 m, ±~3 %); 2,000 Monte Carlo runs give the ranges. **Not a survey.**

**Storey count = 3** (ground + 2). Evidence:
- CIU photo 1 shows 3 glazed bands.
- FIBAA room numbers run EH1xx/2xx/3xx.
- Per-storey enclosed areas (terrace, porch and bay cut out of L0; loggias out of L1/L2) total 2,665 + 2,778 + 2,778 = **8,221 m²**, −0.8 % vs the 8,286 m² in the JSP 2023 audit.

JSP 2023 calls the building "2-story". This is logged as discrepancy D2; it most likely means 2 upper floors.

## 4. What was built (V3)

| Element | Count | Confidence class |
|---|---|---|
| Exterior walls (per storey, incl. cut-out walls at terrace/porch/bay/loggias) | 49 | estimated thickness, plan verified |
| Windows | 40 — 1,980 m² glazed, WWR 56.7 % (SE ribbons, NW continuous ribbons (opaque infill rejected: user photo 2), SW, loggias, terrace, porch, SE bay) | image-derived (sizes from metrology / estimated) |
| SE trays (cladding) + glass louvers + brackets | 21 + 16 + 16 | image-derived (depths estimated) — SE facade only |
| Window frames / columns | 40 / 7 | image-derived |
| Signage (NE Turkish, SW English lettering) | 2 | image-derived |
| Roof volumes (raised central volume + 2 rooftop boxes) | 3 | image-derived (positions of boxes estimated) |
| Floor slabs L0–L2 | 3 | estimated |
| Flat roof | 1 | image-derived |
| Parapets + copings | 13 + 13 | image-derived (0.9 m) |
| Provisional corridor spine (3 m, on mid-line), per storey | 3 | **provisional** — corridor existence seen in photo 2, position unknown |
| Estimated rooms (all 46 FIBAA rooms, cell = net area × 1.05) | 46 | **estimated position** |
| Partitions / doors (46 room doors + 2 corridor-end entrances) / stairs (2 per floor) / toilets / light well / unallocated zones | 49 / 48 / 6 / 3 / 3 / 11 | **estimated** |
| Gross storey zones | 3 | provisional |
| Footprint source layers (OSM, MS, CIU map) | 3 | verified / discrepancy |
| Neighbouring building footprints (height unknown → 0.3 m markers) | 15 | verified plan only |

**Room programme (FIBAA 2024):**
- 46 teaching rooms: 3,203 m² net, 1,428 seats (L0 17 rooms / 898 m²; L1 16 / 884 m²; L2 12 + AMFI4 / 1,422 m²).
- In the IFC they are `IfcSpace` objects with geometry and pset `CIU_RoomProgram.Located = "ESTIMATED position"`.
- Offices, toilets, stairs, canteen and the light well are known to exist (CIU map text, photo 2) but have no location data.

**Not modelled (no evidence):** lifts, and the real positions of every interior element. Offices, canteen and services are not in FIBAA's list, so they are shown only as "unallocated" zones (~1,200 m² on each of L0 and L1).
- Each is listed in `measurements/uncertainty_register.csv`.

![interior](../renders/interior_view.png)

## 5. Methods considered and why they were or weren't used

| Method | Used? | Reason |
|---|---|---|
| Parametric reconstruction from verified footprint + photo evidence | **Yes** | Only defensible route with the available public data |
| COLMAP / Meshroom photogrammetry | Pipeline installed + tested (see `reports/photogrammetry_test.md`) | No legitimately usable overlapping photo set exists yet. 3 CIU photos are uncalibrated and non-overlapping |
| Google Street View / Maps 360 | **No** | Google ToS. Camera positions kept as metadata only |
| Single-view photo metrology (vanishing points + known OSM width, Monte Carlo) | **Yes (V3)** | Your corner photos have known plan geometry (OSM NE end 14.93 m, 97.4° corner). Ranges reported, not a survey |
| CIU 3DVista virtual tour (4 drone panoramas) | **Yes**, under CIU permission as you stated (document to be filed) | Roof volumes, SE bay, NW infill. No EH interior panoramas exist in it (`ciu_tour_evidence.md`) |
| Luma AI capture "Ciu" (Gaussian splat, 2025-07-10, embedded in the tour) | **No** | Third-party (cdn-luma.com), not CIU-hosted, so outside the stated permission. Could be a strong 3D source if the creator and CIU give explicit permission |
| Single-panorama depth / shadow-length heights | **No** | Not defensible without calibration, as the brief requires |
| Sentinel-2 / DEM for dimensions | Position check only | 10 m / 30 m resolution cannot resolve heights, windows or roof detail |
| Standard architectural dimensions | Yes, **labelled as estimates** with ranges | `measurements/uncertainty_register.csv` |

## 6. Outputs

| Output | Path |
|---|---|
| Blender digital twin / exterior | `models/EH_DigitalTwin.blend`, `models/EH_Exterior.blend` (`blender/CIU_EH_Building.blend` is a symlink) |
| IFC4 (georeferenced, storeys, walls with openings, windows, doors, slabs, roof, stairs, shading, spaces, provenance psets) | `models/EH_DigitalTwin.ifc` (`ifc/CIU_EH_Building.ifc` is a symlink) |
| Model spec (single source of truth) | `data/processed/eh_model.json` |
| Footprint candidates GeoJSON (WGS84) | `data/processed/eh_footprint_candidates.geojson` |
| Meshes | `models/EH_DigitalTwin.glb`, `models/EH_Exterior.{glb,obj}` |
| Renders | `renders/exterior_*.png`, `*_v2.png`, `roof_view.png`, `three_floor_exploded.png`, `interior_view.png` |
| Dimensions / uncertainty | `measurements/building_dimensions.csv`, `measurements/uncertainty_register.csv` |

## 7. Highest-value next measurements (on site)

1. Laser-measure storey heights and the parapet, to confirm the metrology (current ranges ±0.3–0.8 m).
2. Window sill/head heights and the glazing pattern on **both** long facades and both end walls.
3. SE tray and louver depths per floor (photos fix the SE facade; depths are estimates).
4. Entrance and door positions. Stair, toilet and light-well locations (a sketch plan per floor is enough to replace the provisional framework).
5. Wall thickness at an opening, and the glazing type (for U-values).
6. 4–6 tape-measured reference distances plus an overlapping photo ring for COLMAP (protocol in `pointcloud/README.md`).
