# CIU Education & Humanities Building (EH) — Digital Twin

> ⚠️ **AUDIT WARNING — NOT surveyed, NOT calibrated.** Do not use estimated values as audit measurements. Each element is tagged `verified` / `image-derived` / `estimated` / `provisional` / `missing` (Blender custom properties, IFC pset `CIU_Provenance`).

## V3 digital twin (2026-12-23)
One connected 3-storey model: an image-derived exterior plus an interior with partitions, door and stair openings, 4 dog-leg flights linking L0–L1–L2, plus the central hall, light-well void and skylight from CIU photo 2. Also: finishes, ceilings, luminaires and illustrative furniture. **Interior positions are estimated** (no floor plans exist publicly). Report: [V3_RECONSTRUCTION_REPORT](reports/V3_RECONSTRUCTION_REPORT.md) · validation [39/39](reports/V3_VALIDATION.md) · [independent QA](reports/V3_QA_INDEPENDENT.md) · [image register](reports/IMAGE_SOURCE_REGISTER.md).

| | |
|---|---|
| ![SW end (photo-1 viewpoint)](renders/V3_exterior_left.png) | ![corridor (photo-2 viewpoint)](renders/V3_interior_corridors.png) |
| ![first floor](renders/V3_first_floor.png) | ![exploded](renders/V3_exploded_building.png) |

Files: `models/EH_DigitalTwin_V3.{blend,glb,ifc}`, `models/EH_Exterior_V3.{blend,glb}`, `models/EH_Interior_V3.blend`, `renders/V3_*.png` (4K).
Viewer: `python3 -m http.server`, then open http://localhost:8000/viewer/ (orbit, walk with WASD, storey toggles, colour by confidence, click for provenance).
Rebuild: `python scripts/v3_detail.py && blender -b --factory-startup --python scripts/blender_v3.py && python scripts/validate_v3.py`.

## TL;DR (V3 exterior + energy)
- ✅ **Real:** the footprint (OSM way 690488226, 2,794 m²; confirmed by Microsoft, Yandex and Sentinel-2), orientation (50° true), 3 storeys, and floor area (per-storey enclosures 8,221 m² vs 8,286 m² reported, −0.8 %).
- ✅ **Real:** 46 FIBAA teaching rooms (areas, seats). Energy facts from Akhgar et al. 2023: roof U 1.867→0.335, 1,148 lamps, chiller COP 2 → VRF COP 4.
- 🟡 **Image-derived (± range):** levels 0.45 / 3.90 / 8.10 m, roof 12.30 m, parapet top 13.20 m (photo metrology). Facades: SE trays + louvers; NW flush, continuous ribbon glazing (drone "panels" = internal blinds); NE solid with a terrace and loggias; SW porch cut-out. Roof volume and boxes. Glazing 1,558 m² (WWR 46.3 %).
- 🟠 **Estimated arrangement:** where the rooms, corridors, stairs, toilets and doors sit. No floor plans are public, and the CIU tour has no interior panoramas.
- ❌ **Missing / not used:** site survey, floor plans, wall and glazing specs, metered energy. Google imagery (ToS). The Luma AI capture (third-party; needs creator + CIU permission).
- ⚡ **EnergyPlus (uncalibrated):** S0 cooling load 626 MWh_th → 53.5 kWh/m² electricity; S1 post-ECM 30.4 kWh/m². These figures move with unsurveyed window sizes, so measure before quoting.

| | |
|---|---|
| ![front](renders/exterior_front.png) | ![rear](renders/exterior_rear.png) |
| ![corner 1 ENE](renders/corner1_ene_v3.png) | ![corner 2 WSW](renders/corner2_wsw_v3.png) |
| ![NE end](renders/exterior_right_v2.png) | ![roof](renders/roof_view.png) |
| ![floors](renders/three_floor_exploded.png) | ![interior](renders/interior_view.png) |
| ![footprint evidence](renders/03_plan_sources_overlay_annotated.png) | |

## Files
| What | Path |
|---|---|
| Blender digital twin | `models/EH_DigitalTwin.blend` |
| Exterior only | `models/EH_Exterior.blend` / `.glb` / `.obj` |
| Web 3D | `models/EH_DigitalTwin.glb` (open at https://gltf-viewer.donmccurdy.com) |
| IFC4 BIM | `models/EH_DigitalTwin.ifc` |
| EnergyPlus | `energy/scenarios/*.idf`, results in `energy/model/` |
| Model data (single source of truth) | `data/processed/eh_model.json` |
| Reports | [status](reports/RECONSTRUCTION_STATUS.md) · [assumptions](reports/ASSUMPTIONS.md) · [geometry](reports/GEOMETRY_REPORT.md) · [heights](reports/height_metrology.md) · [exterior V3](reports/EXTERIOR_V2_REPORT.md) · [sources](reports/DATA_SOURCES.md) · [energy](reports/energy_readiness_report.md) |

## Rebuild (headless)
```bash
./scripts/install.sh && . scripts/env.sh
python scripts/discover_sources.py          # re-fetch sources (incl. the non-redistributable ones excluded from git)
python scripts/reconstruct.py --simulate    # model, IFC, IDFs, EnergyPlus, Blender (headless), renders
python scripts/validate_model.py            # independent checks
```

## Not in this repo (licence)
CIU photos and campus-map bundle (© CIU), the FIBAA and JSP PDFs (linked and cited instead), Wikimedia photos, the raw 32 MB Microsoft tile, and **any Google imagery**: Google's ToS forbid building 3D models from it, so only panorama IDs and camera coordinates are kept.
Data licences: [LICENSE-DATA.md](LICENSE-DATA.md).
