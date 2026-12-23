# Data sources — CIU EH building (consolidated)

Reproduce: `python scripts/discover_sources.py` (idempotent). Machine-readable list: `sources/source_inventory.csv`. Narrative and earlier search detail: `reports/data_discovery_report.md`. Licences: `sources/licenses_and_permissions.md`. Checked 2026-12-21.

| ID | Source | Coverage at EH (verified result) | Licence | Used for |
|---|---|---|---|---|
| S01 | OSM way 690488226 | Footprint 2,793.9 m², 14 vertices, untagged (no height, levels or roof) | ODbL 1.0 | **Primary footprint** |
| S02 | OSM Overpass 400 m extract (main endpoint returned 502; mirror maps.mail.ru) | 37 features | ODbL 1.0 | Context footprints |
| S03 | Microsoft GlobalMLBuildingFootprints 2026-02-03 | 2,816.9 m²; IoU 0.641 and Hausdorff 6.85 m vs OSM; height −1 (none) | ODbL 1.0 | Independent footprint check |
| S20 | **Overture Maps buildings 2026-12-16.0** | Matching feature `bb076c34-951e-4d4f-a861-05b076f750a7`:<br>• source OSM `w690488226@2`, update 2019-05-22<br>• IoU 1.000 / Hausdorff 0.00 m vs OSM; IoU 0.641 / Hausdorff 6.85 m vs MS<br>• no height, num_floors or roof_shape; `has_parts=false`, `is_underground=false`<br>• building_part: 0 features in bbox | ODbL 1.0 | Nothing new; it duplicates OSM |
| S04 | CIU campus map `build-20` | Schematic polygon 76.1 m off; IoU 0.569 after shift | © CIU | Building identity only |
| S05 | CIU campus-map photos (3) | Exterior + corridor + lab | © CIU | Qualitative evidence (storeys, roof, glazing) |
| S06 | FIBAA report 2024, pp. 102-103 | 46 rooms, net areas and capacities; no positions | © FIBAA (public) | Room programme |
| S07 | Akhgar et al. 2023, JSP | Built 2008; 8,286 m²; roof U; lamp count; HVAC data | CC BY-SA 4.0 (per the article PDF; the journal site footer shows BY-NC-SA) | Energy inputs |
| S08 | Yandex org 102156342898 | Point falls inside the OSM footprint | Yandex terms | Identity check |
| S09 | Sentinel-2 L2A 2026-08-20 (10 m) | Roof brightness 254 (OSM) vs 179 (CIU map) vs 180 (surroundings) | Copernicus open | Position check, ground texture |
| S10 | Copernicus DEM GLO-30 | Ground ≈ 129.3 m | Copernicus DEM | Site elevation |
| S11 | OpenAerialMap | **0 scenes** | CC BY 4.0 | — |
| S12 | Wikimedia Commons | 2006 photos predate the building; 2019 aerial unusable | per file | Context only |
| S13/S14 | OneBuilding TMYx Lefkosa / Ercan | 6.6 km / 10.9 km from site | CC BY 4.0 | Weather |
| S15/S16 | Google panoramas (2) | Positions 6.0 m / 2.4 m outside the facades | Google ToS | **Metadata only; imagery not used** |
| S17 | TRNC cadastre | No open service found | — | — |
| S18 | Mapillary | **Needs user API token**; none available | CC BY-SA 4.0 | Not accessed |
| S18b | KartaView API 2.0 | `api.openstreetcam.org` refused connection; `api.kartaview.org` answered: **0 photos within 200 m** | CC BY-SA 4.0 | — |
| S21 | **Cyprus DLS INSPIRE OI_Orthoimagery WMS** | Declared extent north bound **35.208234** (site is at 35.2220). GetMap at site: **fully transparent, 0/65,536 px**. Control tile in south Nicosia: 65,525 px opaque. **No orthophoto coverage** | RoC DLS INSPIRE | — |
| S22 | **Cyprus DLS INSPIRE BU_Buildings / CP_CadastralParcels (ArcGIS REST)** | Has vector data north of the Green Line, from **legacy (pre-1974) RoC cadastral plans**:<br>• EH itself is absent (built 2008)<br>• `Building_dcdb`: 1 building, 243 m², plan 18/42, DLO file 1/Α/1216/2006, 3.1 m NE of EH (no overlap)<br>• `All_Footprints` layer: 0 at site (73 at control)<br>• 3 parcels intersect EH: 1131-21/24E1-0-5-24, -25, -26 (12,123 / 12,054 / 10,862 m²) | RoC DLS INSPIRE | Not used for geometry. These are legacy RoC records, not the current TRNC cadastre, and are politically sensitive |
| S23 | CIU official 360° tour (`ciu.edu.tr/virtualtour/`, 3DVista) | Campus tour exists; no licence, download or API terms published | © CIU | **Not downloaded.** Processing needs written permission from CIU (via ciu.edu.tr contact / Marketing & PR office) |
| S24 | 360Gez (360gez.com, Istanbul, AI-based 3D scanning) | No CIU or North Cyprus tour found on their site or the web | Commercial, no public licence | — (contact: hello@360Gez.com, +90 532 608 28 60) |
| S19 | Local disk | Nothing relevant | — | — |

**Overture attribution:** "© OpenStreetMap contributors, Overture Maps Foundation" (the EH feature is OSM-sourced, ODbL 1.0).

**Bottom line:** no open source gives EH height, storey count or roof shape. Storeys come from photos plus FIBAA; heights remain estimates until measured on site.
