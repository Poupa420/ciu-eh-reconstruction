# Data discovery report — CIU Education & Humanities Building (EH)

Search date 2026-12-21. Re-run with `python scripts/discover_sources.py` (idempotent; keeps existing raw files). Full table: `sources/source_inventory.csv`. Licences: `sources/licenses_and_permissions.md`.

## 1. Key findings

1. **Building identity is confirmed by 3 independent sources, all pointing to OSM way 690488226** (untagged building):
   - **OSM:** footprint area 2,793.9 m² (14 vertices; human-traced).
   - **Microsoft ML footprint:** 2,816.9 m². Against OSM: IoU 0.641, Hausdorff 6.85 m, centroid offset 6.17 m.
   - **Yandex** point "CIU, Education and Humanities center" (35.221797, 33.418025) lies **inside** the footprint.
   - **Google panoramas** (positions only): pano 1 is 6.0 m outside the NW facade and pano 2 is 2.4 m outside the SE facade. They bracket the building.
2. **The CIU campus map is schematic, not geodetic.** Its `build-20` "Education and Humanities Center (EH)" polygon (4,309.9 m²) is offset **76.1 m** from the OSM footprint and has raw IoU 0.0. After shifting it onto the OSM centroid, the shapes agree with IoU 0.569 (similar length and orientation). Other CIU-map buildings are offset 17-76 m in inconsistent directions, and 5 of 6 tested polygons contain no real footprint. Used for **identity only**.
   - The user's reference coordinate (35.222038, 33.417558) equals the first vertex of this CIU-map polygon. It lies 36.4 m outside the true footprint.
3. **Sentinel-2 confirms the position.** The 10 m true-colour scene of 2026-08-20 (cloud 0.0008 %) shows mean brightness:
   - 254.0 inside the OSM footprint (28 px)
   - 245.2 inside the MS footprint
   - 179.4 inside the CIU-map polygon
   - 180.0 in the 10-40 m ring around the building

   The bright (white) roof sits on the OSM/MS footprint, not on the CIU-map polygon.
4. **FIBAA accreditation report (2024), pp. 102-103:** room schedule for EH ground, first and second floors.
   - 46 rows: EH101-EH122, EH201-EH225, EH301-EH326, plus AMFI4.
   - Gives net areas (typical classroom 49.1 m²) and seat capacities.
   - No plan positions. Transcribed to `data/processed/room_program_fibaa.csv`.
   - AMFI4 (353.7 m², 210 seats) is listed in the EH table, but whether it is inside EH is unconfirmed.
5. **Akhgar, Soyer & Abbasoglu 2023 (J. Sustain. Perspect., CC BY-NC-SA)**, an EH energy audit:
   - built 2008; 8,286 m² floor area; ~2,500 students and staff;
   - roof U 1.867 → 0.335 W/m²K (RSI 2.6 insulation);
   - 1,148 CFL lamps replaced by LED;
   - 500 kW water-cooled chiller (COP 2) replaced by 600 kW gas VRF (COP > 4);
   - end use: 65 % air conditioning, 8 % lighting, 24 % appliances, 3 % other;
   - ~200 appliances;
   - ECM savings table.
6. **Storey discrepancy (D2).** JSP says "2-story", but the CIU photo shows ground + 2 upper floors and FIBAA numbers rooms EH1xx/2xx/3xx. 3 × 2,793.9 m² = 8,381.7 m² is within 1.2 % of the reported 8,286 m², while two floors would imply a 4,143 m² footprint (contradicted by OSM and MS). Model uses **3 storeys**; "2-story" is most likely "2 floors above ground".
7. **Photos (CIU map, © CIU)** show:
   - a flat roof with parapet;
   - continuous ribbon glazing on a long facade, with upper floors cantilevered and sloped louvers;
   - a recessed entrance near an end wall;
   - inside, a double-loaded corridor with a multi-storey skylit light well.

   Qualitative only: no calibration, so no dimensions were derived.
8. **Weather:** OneBuilding TMYx 2011-2025 **Lefkosa WMO 175150** (6.6 km from site) is primary; **Ercan Intl AP 176074** (10.9 km) is the alternate.

## 2. All sources searched

| # | Source | URL | Licence | Resolution | Date | Result / usefulness |
|---|---|---|---|---|---|---|
| 1 | OSM Overpass, main endpoint | overpass-api.de | ODbL | vector | — | **HTTP 502 (server at capacity)**; fell back to mirror |
| 2 | OSM Overpass, mirror | maps.mail.ru/osm/tools/overpass | ODbL | vector | base 2026-12-21T19:34Z | 37 features in 400 m; EH = way 690488226; no height, levels or roof tags. HIGH |
| 3 | Microsoft GlobalMLBuildingFootprints | github.com/microsoft/GlobalMLBuildingFootprints | ODbL | ML from sub-metre imagery | release 2026-02-03 | 75 buildings in ~400 m; EH match (height = −1, none). HIGH |
| 4 | CIU campus map JS bundle | ciu.edu.tr/map | © CIU | schematic | accessed 2026-12-21 | 43 building polygons + names; EH = build-20. Identity only |
| 5 | CIU campus-map photos (3) | ciu.edu.tr/map/campus/20-… | © CIU | 900×600 | unknown | Storeys, roof, glazing, corridor. HIGH (qualitative) |
| 6 | FIBAA report | static.fibaa.org/…/B_CIU_Zypern_3695_KB.pdf | © FIBAA (public) | tabular | 2024-06-14 | EH room schedule. HIGH |
| 7 | JSP 2023 audit paper | doi.org/10.14710/jsp.2023.20714 | CC BY-SA 4.0 (per the article PDF; the journal site footer shows BY-NC-SA) | report values | 2023-11-15 | Energy facts. HIGH (energy) |
| 8 | Yandex Maps org | yandex.com/maps/org/102156342898 | Yandex terms | point | accessed 2026-12-21 | Point inside footprint. MEDIUM |
| 9 | OpenAerialMap | api.openaerialmap.org/meta (bbox 33.40-33.43 E, 35.21-35.23 N) | CC BY 4.0 | — | — | **0 scenes**. NONE |
| 10 | Sentinel-2 L2A (Earth Search STAC) | earth-search.aws.element84.com/v1 | Copernicus open | **10 m** | 2026-08-20 | Coarse position check, ground texture. LOW-MEDIUM |
| 11 | Copernicus DEM GLO-30 | copernicus-dem-30m (AWS) | Copernicus DEM | 30 m | 2021 | Ground median 129.3 m (p10-p90 124.1-134.6); DSM over footprint 133.8 m (5 px). Not a height measurement. LOW |
| 12 | Wikimedia Commons | commons.wikimedia.org/wiki/Category:Cyprus_International_University | per file | photos | 2006-2019 | 2006 photos **predate the 2008 building**; 2019 aerial too oblique and distant. LOW |
| 13 | TRNC cadastre / land registry | web search | — | — | — | **No open service found**; RoC DLS geoportal does not cover TRNC parcels. NONE |
| 14 | Mapillary | mapillary.com/developer | CC BY-SA 4.0 | — | — | **Needs user token**; not available, not invented. NOT ACCESSED |
| 15 | KartaView | api.openstreetcam.org | CC BY-SA 4.0 | — | — | **No response** from API. NOT ACCESSED |
| 16 | Google Maps panoramas (2) | maps.app.goo.gl/… | Google ToS | 360° | 2025 | **Position metadata only**; imagery not used. REFERENCE |
| 17 | OneBuilding climate (Lefkosa, Ercan) | climate.onebuilding.org | CC BY 4.0 | hourly | 2011-2025 | Weather and design days. HIGH |
| 18 | Local computer | ~/Pictures, Downloads, Desktop, Documents | — | — | 2026-12-21 | No EH photos, scans, CAD, IFC, point clouds or GPS-tagged photos near site. NONE |
| 19 | Web search: EH plans / CAD / BIM / procurement | general web | — | — | 2026-12-21 | No architectural drawings, CAD, BIM or tender documents found publicly. NONE |

## 3. Resolution and method caveats

- **Sentinel-2 at 10 m** puts ~28 pixels on the roof. It can confirm the position of a bright roof, but **cannot resolve windows, parapets, roof equipment or facade steps**. It was not used for dimensions.
- **GLO-30 is a 30 m DSM.** Roof and ground mix within pixels, so the 4.5 m bump over the footprint is **not** a building height.
- **Footprints are not surveyed.** OSM and MS outlines disagree by up to 6.85 m (Hausdorff). The OSM outline is probably the roof edge, which would include the upper-floor cantilevers; the ground-floor line is unknown.
- **Photos are uncalibrated.** They give presence and arrangement only. No shadow- or perspective-based measurement was attempted.
- **No interior plans exist in any accessible source.** FIBAA gives rooms and areas without positions.

## 4. Data still needed (on site)

- Tape or laser measurements of 2-3 facade lengths (to validate the footprint).
- Storey heights and sill/head heights (laser distance meter).
- Wall build-up and glazing type.
- Evacuation-plan photos per floor; these usually show the room layout.
- Overlapping photo sets per facade for COLMAP.
