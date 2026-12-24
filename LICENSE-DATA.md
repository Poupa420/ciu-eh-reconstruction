# Data licences and attribution

**Derived geometry is released under the Open Database License (ODbL) 1.0.** This covers `data/processed/eh_model.json`, `data/processed/*.geojson`, `data/processed/v4/*`, `models/*`, `ifc/*`, `blender/*`, `meshes/*` and `pointcloud/*`. The footprint comes from ODbL sources, so derived databases must stay ODbL (share-alike) when published.

Required attribution:
> © OpenStreetMap contributors (ODbL 1.0) · Microsoft Global ML Building Footprints (ODbL 1.0) · Overture Maps Foundation (ODbL 1.0 / CDLA-Permissive-2.0, per theme and source)

| Source | Licence | Attribution / note |
|---|---|---|
| Sentinel-2 L2A crop, Copernicus DEM GLO-30 | Copernicus open licence | "Contains modified Copernicus Sentinel data 2026" / "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA" |
| OneBuilding TMYx weather (`energy/weather/`) | CC BY 4.0 | climate.onebuilding.org |
| Akhgar, Soyer, Abbasoglu (2023), J. Sustainability Perspectives, doi:10.14710/jsp.2023.20714 | CC BY-SA 4.0 (per the article PDF; the journal site footer shows BY-NC-SA) | Cited facts only. The PDF is **not** redistributed |
| FIBAA accreditation report (2024), EH room table | © FIBAA | Facts transcribed with citation (`data/processed/room_program_fibaa.csv`). The PDF is **not** redistributed |
| CIU campus-map photos, map bundle | © Cyprus International University | **Not** redistributed. Re-fetch with `scripts/discover_sources.py` for private reference |
| CIU 360 tour, campus 3D tour, SDG 7 report and web photos (V4) | © Cyprus International University and the tour provider | Images are **not** redistributed. Only derived geometry, observations and measurements are published |
| Site scans and team material (V4) | Project team, private | Raw files are **not** published. Only measured values and neutral source ids are |
| three.js 0.188 (`viewer/v4/three/`) | MIT | Copyright three.js authors; licence text in the folder |
| Google Maps panoramas | Google ToS | IDs and camera coordinates only. No imagery downloaded or processed |

**Scripts:** no code licence has been chosen yet. All rights are reserved by the repository owner.

## Weather (actual years)
Open-Meteo Historical Weather API (ERA5/ERA5-Land, Copernicus): data CC BY 4.0, free API for non-commercial use. Derived EPWs in energy/weather/amy/.
