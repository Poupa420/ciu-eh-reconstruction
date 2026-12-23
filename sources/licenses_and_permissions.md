# Licences and permissions — CIU EH reconstruction

Every external source used, its licence, what was done with it, and the attribution that must travel with derived outputs. Machine-readable list: `source_inventory.csv`.

## Sources used in the model

| Source | Licence | What we did | Required attribution |
|---|---|---|---|
| OpenStreetMap way 690488226 + 400 m extract (Overpass) | ODbL 1.0 | Primary building footprint, context footprints | "© OpenStreetMap contributors, ODbL" |
| Microsoft Global ML Building Footprints (Cyprus, quadkey 122103131) | ODbL 1.0 | Independent footprint cross-check (`FP-MS` layer) | "Building footprints © Microsoft, ODbL" |
| Sentinel-2 L2A scene S2B_36SWD_20260820 (via Element84 Earth Search) | Copernicus Sentinel data, free and open licence | 600 m crop used as ground texture and for a coarse position check | "Contains modified Copernicus Sentinel data 2026" |
| Copernicus DEM GLO-30 | Copernicus DEM licence (free; attribution) | Ground elevation estimate for the site | "Produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA" |
| OneBuilding TMYx 2011-2025 Lefkosa (175150), Ercan (176074) | CC BY 4.0 | EnergyPlus weather and design days | "Weather data: climate.onebuilding.org (TMYx), CC BY 4.0" |
| Akhgar, Soyer, Abbasoglu (2023), J. Sustainability Perspectives, doi:10.14710/jsp.2023.20714 | CC BY-SA 4.0 (per the article PDF; the journal site footer shows BY-NC-SA) | Facts cited: year built, floor area, roof U-values, lamp count, HVAC capacity/COP, end-use split. PDF kept locally; not redistributed | Cite the paper. **NC-SA:** if any part of the paper's text or figures is copied into deliverables, those deliverables must stay non-commercial and be shared under CC BY-NC-SA. Facts and numbers alone are not copyrightable, so the model data itself is not bound. |
| FIBAA accreditation report (decision 2024-06-14) | © FIBAA, publicly published report | Room numbers, net areas and capacities transcribed as facts into `data/processed/room_program_fibaa.csv` | Cite "FIBAA Assessment Report, CIU, pp. 102-103" |
| CIU campus map (polygon `build-20`, building names) | © Cyprus International University, no licence stated | Used for building identity and a shape comparison only. Polygon kept as a discrepancy layer | Cite as "CIU campus map, ciu.edu.tr/map". Do not republish the CIU map data |
| CIU campus-map photos (3 × 900×600) | © CIU, all rights reserved | Viewed as visual evidence (storeys, glazing, roof, corridor). Not modified, not used as textures, not redistributed | Keep out of any public release of this project |
| Yandex Maps organisation 102156342898 | Yandex Maps terms | One coordinate (35.221797, 33.418025) recorded as metadata for an identity check | Cite as Yandex Maps |
| Wikimedia Commons, Category:Cyprus International University | Per file (CC BY-SA 4.0, CC BY 2.0, GFDL) | Viewed for context only. Nothing derived from them in the model | If reused: per-file author and licence (see `data/raw/web/commons/imageinfo.json`) |

## Google Maps panoramas (reference metadata only)

- `CIABIhB4f8Tl2c4HiZP1_VoJEvqM` @ 35.2217997, 33.417745
- `CIABIhAonOy38N3HNsDLrHYsC-mL` @ 35.2216754, 33.4181235

Only the panorama IDs and camera coordinates are stored, as markers in the Blender file and in `eh_model.json`. No imagery was downloaded, scraped or processed. The Google Maps Platform Terms prohibit using Street View or Maps content to create 3D models or derived datasets, and an API key does not grant that right. **No independent licence or written permission was found.** If CIU (the uploader) grants written permission for its own 2025 360° content, record it here (who, date, scope) before processing.

## Obligations on derived outputs

`ifc/CIU_EH_Building.ifc`, `blender/CIU_EH_Building.blend`, `meshes/*`, `data/processed/eh_model.json` and `data/processed/eh_footprint_candidates.geojson` contain geometry derived from the OSM and Microsoft footprints (ODbL). If these files are **publicly** distributed as a database:

- attribute OpenStreetMap contributors and Microsoft;
- offer the derived database under ODbL (share-alike);
- keep it open, or provide an unrestricted version alongside.

Separately, any public release must exclude the CIU photos and CIU map data unless CIU gives permission.

## Not used / no access

- TRNC cadastral data: no open service found.
- Mapillary: needs a user API token. None was available, and none was invented.
- KartaView: the API did not respond.
- OpenAerialMap: 0 scenes over the campus.
