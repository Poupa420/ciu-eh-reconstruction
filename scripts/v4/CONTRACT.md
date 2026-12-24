# V4 build contract (one coordinate system, one evidence vocabulary)

**Frame.** EPSG:32636 minus (538041, 3897717), metres, Z up, ground = 0.00. Same as V3. The OSM outline (way 690488226) stays
the georeference; nothing is moved to make sources agree. Tour plan -> frame: `data/processed/v4/tour_registration.json`.

**Evidence classes** (`confidence` on every element): `VERIFIED` (measured on site or by scan, with source) / `IMAGE-DERIVED` /
`INFERRED` (follows from evidence by reasoning) / `ESTIMATED` (typical value) / `ILLUSTRATIVE` (context only) / `MISSING`.
Never upgrade a class because a number looks plausible.

**Element JSON.** `data/processed/v4/<discipline>.json` = `{"meta": {...}, "elements": [...]}`. Each element:
`id` (unique, discipline prefix), `ifc` (IfcWall, IfcWindow, IfcDoor, IfcShadingDevice, IfcSlab, IfcRoof, IfcSpace, IfcStairFlight,
IfcRailing, IfcColumn, IfcBeam, IfcCovering, IfcCurtainWall, IfcBuildingElementProxy, IfcFurniture), `predefined`, `level` (L0/L1/L2/RF/EXT),
`role` (glazing / shading / structure / envelope / partition / opening / space / roof / finish / equipment / context), `material` (key below),
`confidence`, `sources` (list of ids), `method`, `uncertainty_m`, and geometry: `mesh` `{"v": [[x,y,z]..], "f": [[a,b,c]..]}` (closed,
outward normals) and, when it is an extrusion, `prism` `{"poly": [[x,y]..], "z0": , "z1": }`. Openings carry `host` (wall id).

**Material keys.** white_render, grey_metal_panel, white_shelf_concrete, grey_shelf_metal, glass_clear, alu_frame, terrazzo_grey, wall_white,
dado_beige, skirting_dark, door_white, door_timber, ceiling_white, shadow_gap_black, stair_stone, balustrade_white, roof_membrane, granite_sill, paving, grass,
equipment_grey, sign_red, lettering_black.

**Hard rules.** Only `glazing` may use glass_clear. Everything with role `shading` is opaque. Open window sashes are glazing (IfcWindow), not shading.
Estimated layouts are labelled ESTIMATED. No invented architecture. No people.

**Levels.** Read them from `data/processed/v4/levels.json` (owner: lead), never hard-code them. Exterior wall 0.32 (team, VERIFIED).

**File ownership.** One owner per file; read anything, write only your own.
| Discipline | Script | Data | Reports |
|---|---|---|---|
| evidence | `scripts/v4/evidence.py` | `source_register.json`, `dimension_register.csv`, `footprint.json` | V4_SOURCE_REGISTER.md, V4_DIMENSION_REGISTER.csv, V4_UNCERTAINTY_REGISTER.csv |
| scan | `scripts/v4/scan_metrology.py` | `scan_metrology.json` | V4_SCAN_METROLOGY.md |
| exterior | `scripts/v4/exterior.py` | `exterior.json` | V4_EXTERIOR_VALIDATION.md, V4_MATERIAL_AUDIT.md |
| interior | `scripts/v4/interior.py` | `interior.json` | V4_INTERIOR_VALIDATION.md |
| energy | `scripts/v4/energy.py` | `energy_*.json` | EH_HISTORICAL_AUDIT_REVIEW.md, EH_ENERGY_EVIDENCE_MATRIX.csv, V4_HISTORICAL_ENERGY_AUDIT.md |
| architect | `scripts/v4/assemble_ifc.py`, `scripts/v4/blender_v4.py`, `viewer/v4/` | `models/*V4*`, `renders/V4_*` | V4_BLENDER_ENVIRONMENT.md |
| QA | `scripts/v4/validate_v4.py` | `validation_v4.json` | V4_FINAL_QA.md |

**Privacy.** The repo is public. `inputs/private/` stays ignored. No people, names, chat text, quoted prompts, private notes, or tour/scan/panorama pixels in any
tracked file. Derived measurements with a neutral source id are fine. Agents do not commit or push.
