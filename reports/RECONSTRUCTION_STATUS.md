# Reconstruction status (V3)

> **TL;DR**
> 1. **Done:** exterior on a multi-source footprint, with per-facade detail from your two corner photos, CIU photos and CIU-tour drone panoramas. Levels come from photo metrology. IFC4, Blender, GLB/OBJ, EnergyPlus (4 scenarios run).
> 2. **Image-derived (±):** storey heights (0.45 / 3.90 / 8.10 / 12.30 m), facade features, terrace, loggias, porch, roof volumes.
> 3. **Estimated:** interior arrangement (real FIBAA rooms, positions guessed), stairs, toilets, doors, wall build-up, depths of trays and louvers.
> 4. **Missing:** site survey, floor plans, metered energy data, wall/glazing specs.
> 5. Not surveyed. Not calibrated. Google imagery not used; the Luma AI capture was not used (see below).

| Requirement | Status | Notes |
|---|---|---|
| Correct building | ✅ | OSM = Microsoft (IoU 0.64) = Yandex = Sentinel-2; CIU map 76 m off (schematic) |
| Footprint | ✅ verified, not surveyed | 2,793.9 m², ±6.85 m worst case |
| Three floor levels | 🟡 image-derived | FFL 0.45 / 3.90 / 8.10, roof 12.30, parapet top 13.20 m (single-view metrology, ranges in `height_metrology.md`) |
| Floor area | ✅ consistent | Per-storey enclosures total 8,221 m² vs 8,286 reported (−0.8 %) |
| Exterior walls / facades | 🟡 image-derived | SE trays + louvers; NW flush, continuous glazing; NE solid + lettering; SW bands + lettering |
| Windows | 🟡 image-derived | 40 windows, 1,980 m² glazed, WWR 56.7 % |
| Doors | 🟠 estimated | 48 doors; positions not evidenced |
| Roof | 🟡 image-derived | Flat + 0.9 m parapet + raised central volume + 2 rooftop boxes (positions estimated) |
| Projections | 🟡 image-derived | NE terrace 5.0 m deep, loggias 5 × 3 m, SW porch cut-out, SE recessed bay |
| Interior | 🟠 estimated arrangement | 46 FIBAA rooms placed; no plans exist publicly. The CIU tour has no interior panoramas |
| IFC | ✅ | IFC4, georeferenced, reopens in IfcOpenShell and FreeCAD |
| Energy model | ✅ runs, ❌ not calibrated | 3 storey zones with exposed floors (terrace/porch/bay) and ceilings (loggias); 0 severe errors, 2 warnings |
| Google 360 → model | ❌ by design | Google ToS |
| Luma AI capture "Ciu" (Gaussian splat, 2025-07-10) | ❌ not used | Third-party (cdn-luma.com), not CIU-hosted. Could help only with explicit permission from the creator and CIU |

## Next (site visit)
1. Laser-measure storey heights, parapet, tray and louver depths.
2. Sketch the floor plan for each storey (rooms, stairs, toilets, doors, light well).
3. Photo ring + 4–6 taped distances → `scripts/photogrammetry_pipeline.sh`.
4. Monthly electricity and LPG data.
