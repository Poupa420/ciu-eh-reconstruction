# Exterior Geometry QA

## Pre-V2 issues

TL;DR — no geometry was misplaced. The GLB "discrepancy" was 15 context footprints inside the scene, and a weak check let that through unexplained; it is now strict. The door "contradiction" was a stale check message; all sources say 48 IfcDoor. Blender's startup errors came from missing Python packages; they are now installed under the user config, and Blender's glTF exporter works.

### 1. Full-GLB bounding box (check #81)

| | Value |
|---|---|
| Symptom | `EH_DigitalTwin.glb` bbox −316.9…54.6 × −181.5…276.7 m, far larger than the building |
| Root cause | `scripts/export_meshes.py:43` exports every element except footprints, which includes the 15 `CTX-*` OSM neighbour markers up to 300 m away. Their extent is 371.5 × 458.2 m. No building geometry was misplaced |
| Check defect | `scripts/validate_model.py` only tested that the scene *contains* the envelope, which passes for any oversized scene |
| Fix (done) | The check now compares the bbox of all non-`CTX-*` nodes against the model's building elements (envelope + interior) at a 1 cm tolerance. Result: **PASS, max deviation 0.0 mm** |
| Envelope dims along the 50.0° true axis | **119.52 × 32.70 × 13.45 m**: identical in `EH_Exterior.glb`, `EH_Exterior.obj` and `EH_DigitalTwin.glb` (`scripts/verify_outputs.py`). The width is 32.70 m, not the footprint's 30.72 m, because the 1.0 m estimated overhangs project from both long facades |
| Optional (lead's call) | If viewers should frame the building, not the campus: at `scripts/export_meshes.py:43` change the filter to `e["type"] not in ("footprint", "space_gross", "context")` and export the context to a separate `EH_Context.glb` |

### 2. IFC door count

| Source | IfcDoor |
|---|---|
| `models/EH_DigitalTwin.ifc` via ifcopenshell (`validate_model.py` §7 class census, §9 count check) | 48 |
| ifc MCP server (`ifc_load` + `ifc_select "IfcDoor"`) | 48 |
| Model JSON (`type == "door"`: 46 room doors + 2 corridor-end entrances, all ESTIMATED) | 48 |

The contradiction was check #62 ("IFC doors present"). It passed, but printed a hard-coded detail, "0 IfcDoor - door positions are a documented data gap", left over from before the interior existed. Its detail now reports the real count: "48 IfcDoor (all ESTIMATED positions)". `verify_outputs.py` makes no door claim beyond its class census, so it was unaffected.

Validation after the fixes: **70 PASS / 16 WARN / 0 FAIL**.

### 3. Blender startup errors (`cattrs`, `numpy`)

| Item | Finding |
|---|---|
| Blender | Kali `blender` 5.2.3 runs Python 3.14 (stdlib resolved from `~/miniforge3/lib/python3.14`), with **no site-packages directory** on `sys.path` |
| `cattrs` | Required by the core add-on `bl_pkg` (`_bpy_internal/http/downloader.py`, remote asset library). The Debian/Kali package does not ship it; `requests` is missing too |
| `numpy` | Required by the user extension `mpfb` (`~/.config/blender/5.2/extensions/user_default/mpfb`) and by Blender's own glTF exporter |
| Fix (done) | Backed up `~/.config/blender/5.2/config/userpref.blend` → `userpref.blend.bak-<date>`. Created Blender's user modules folder `~/.config/blender/5.2/scripts/modules`, which Blender adds to `sys.path` automatically when it exists. Installed cp314 wheels there with `uv pip install --python 3.14 --target …`: numpy 2.5.5, cattrs 26.2.1, attrs, requests (+ deps). **System Python and `/usr` untouched** |
| Verified | `blender -b models/EH_DigitalTwin.blend` → 320 objects, 0 tracebacks. Normal startup with user prefs → 0 tracebacks. `bpy.ops.export_scene.gltf` works (test GLB written) |
| Caveat | `--factory-startup` ignores user script folders, so numpy is absent in that mode. For a clean factory scene **with** numpy use: `PYTHONPATH=~/.config/blender/5.2/scripts/modules blender -b --factory-startup --python-use-system-env --python …` (verified: glTF export works). `scripts/reconstruct.py` and the build commands currently use `--factory-startup` alone |

## Exterior V2

TL;DR — The V2 exterior geometry (417 elements) passes every relational check: frames align with their windows, louvers sit on their trays, trays are flush with the end walls, coping sits on the parapet, and IFC positions match the model within 1 cm. Four geometry defects found in QA were fixed in `scripts/reconstruct.py` and re-verified. One item is still open: the CadQuery STEP predates the last tray fix and must be regenerated.

### Results (`scripts/validate_model.py`, `scripts/verify_outputs.py`, run on JSON/IFC regenerated at 17:55, models at 17:56)

| Area | Result |
|---|---|
| validate_model | **81 PASS / 18 WARN / 2 FAIL**. Both FAILs are the stale STEP (below) |
| verify_outputs | **26 PASS / 0 FAIL**: .blend ×2, GLB ×2, OBJ, IFC (IfcOpenShell + FreeCAD NativeIFC: 402 objects, 328 solids), 7 V1 + 7 V2 renders non-blank |
| Envelope (JSON = .blend = GLB = OBJ) | **119.65 × 32.80 × 13.50 m** along the 50.0° true axis. Larger than pre-V2 (119.52 × 32.70 × 13.45) because the RF slab-edge tray projects 1.0 m and the coping adds 0.05 m. All ESTIMATED |
| EnergyPlus | 4/4 scenarios complete, 0 severe / 0 fatal |
| ifc MCP `ifc_validate` | valid |

### V2 relational checks (section 11)

| Check | Result |
|---|---|
| Frames (39) match their window s0/s1/sill/head | PASS ≤ 1 cm |
| Louvers (22): on tray top, within tray depth, below window head, within edge span | PASS |
| Louvers never reach behind the facade into the frames | PASS (lean capped at tray lip − 0.10 m) |
| Brackets (22) inside tray depth | PASS |
| Cladding bands (CL-*) project 0…0.10 m | PASS |
| Window-surround boxes (BX-*) | WARN: they project 0.35 m. This is an image-derived feature with ESTIMATED depth, and exceeds the 0.10 m cladding limit by design |
| Coping (13) on parapet top | PASS (13.45 m) |
| Trays (6): long facades only, no footprint overlap, ends flush with end-wall planes | PASS: overlap 0.0 m², 12/12 ends flush ≤ 1 cm |
| Porch opening inside host wall; IfcOpeningElement present (unfilled by design) | PASS |
| Every meshed V2 element present in IFC with geometry that builds; IFC bbox = JSON ≤ 1 cm | PASS (frames/brackets as IfcMember MULLION/BRACE) |
| Site paving in IFC | WARN: not exported (site context) |
| IfcDoor = 48 interior/corridor + 1 entrance = 49 | PASS |

### Defects found in QA and fixed (by the lead, in `scripts/reconstruct.py`)

| # | Defect | Cause | Fix |
|---|---|---|---|
| 1 | All 44 louver/bracket meshes had inconsistent winding; some had negative volume (e.g. −0.29 m³) | `section_prism` used constrained-Delaunay cap triangles unoriented | Orient each cap triangle CCW before use |
| 2 | IFC louvers 2.2–2.7 cm off the JSON bbox | IFC extruded one louver over s0…s1; the JSON panels start and end 3 cm in from s0 and s1 | IFC extrusion inset 3 cm at each end |
| 3 | Trays overlapped the footprint by 0.015–0.021 m² | `set_precision(band, 0.001)` left a 1 mm grid on the geometry; the clip ran on that grid, so the overlap only disappeared while the grid was attached | Snap, drop the grid (`set_precision(…, 0)`), then `.difference(fp)` |
| 4 | Frames/brackets missing from IFC | Not exported | IfcMember MULLION / BRACE with mesh representations |

### Fixes in the QA scripts themselves

- Envelope type list now imported from `export_meshes.ENVELOPE`, so validation can't drift from the export. GLB nodes are matched by JSON id → type instead of id prefixes. Expected size and height are derived from the JSON envelope; height tolerance is 1 cm.
- IfcDoor count includes the entrance door. Porch openings may stay unfilled; the IFC names them `OP-OP-L0-ENTR`.
- CadQuery check: the STEP is now an assembly, so "volume = footprint × height" no longer applies. It is replaced by STEP part names = JSON ids, plus cadquery MCP bbox = JSON part bbox ≤ 1 cm.

### Open

- **FAIL — `models/EH_Massing_cadquery.step` is stale.** It was written at 17:47, before the tray fix: it contains `TR-RF-0/1`, the JSON now has `TR-RF-2/3`, and the bbox is off by 160 mm. Regenerate it through the cadquery MCP with `scripts/cadquery_exterior.py` (export STEP).
- `models/EH_DigitalTwin.blend` (17:47) also predates the 17:55 JSON. Its dims still match, but rebuild it (`EH_NO_RENDER=1` blender_build.py) so the louver/bracket meshes carry the winding fix.
- The V2 renders were made from pre-fix JSON. The visual difference is negligible (≤3 cm), but they show render noise from low sample counts.

## Exterior V3 (user photos + photo metrology)

TL;DR — **0 FAIL.** `validate_model.py` 96 PASS / 21 WARN / 0 FAIL; `verify_outputs.py` 26 PASS / 0 FAIL. Every delivered file (2 × .blend, 2 × GLB, OBJ, IFC via IfcOpenShell + FreeCAD, CadQuery STEP via MCP) matches the model JSON. QA found four defects in this round (three storey polygons, one column, plus a broken STEP script); all were fixed and re-verified.

| Area | Result |
|---|---|
| Levels | FFL 0.45 / 3.90 / 8.10, roof 12.30, parapet top 13.20 m. JSON = IFC storeys = IDF zones (storey heights 3.45 / 4.2 / 4.2 m, metrology-based, still estimates) |
| Storey enclosures | L0 2,665.1 m² (NE terrace, SW porch and SE bay cut out), L1/L2 2,777.9 m² (NW loggias). Outline sum **8,221 m² = −0.79 %** vs the reported 8,286 m² |
| Wall segments | 49 segments lie on their storey polygon (≤ 1 cm) and close each perimeter (0.0 m difference) |
| Envelope (JSON = .blend = GLB = OBJ) | **119.95 × 31.84 × 14.70 m** along the 50° axis. The 14.70 m top is the roof overrun `RF-OVERRUN-0/1`; the parapet top is 13.20 m |
| Facade detail | 40 frames align with their windows; 16 louvers + 16 brackets SE only, on the tray, inside tray depth, never behind the facade; 3 trays SE only, 6/6 ends flush; cladding bands ≤ 0.10 m; coping on the parapet |
| V3 elements | 7 columns in the undercroft/porch, outside the L0 enclosure; 2 loggia railings outside their storey enclosure; 3 roof volumes on the roof inside the L2 outline; 9 NW infill panels in their wall plane; `glazed_fraction` 0.53–0.58 |
| IFC | 409 meshed elements build; 452 shapes within 9 mm of the JSON; `ifc_validate` valid; IfcColumn 7, IfcRailing 2, IfcMember 56, IfcPlate 9, IfcBuildingElementProxy 3 all equal the model counts |
| CadQuery STEP | 69 parts = JSON ids; MCP bbox = JSON parts bbox (0.0 mm) |
| EnergyPlus | 4/4 scenarios: 0 severe / 0 fatal; zones fully enclosed |

### Defects found and fixed this round (by the lead, re-verified)

| Defect | Fix |
|---|---|
| L0/L1/L2 storey polygons 0.018–0.022 m² outside the footprint (1 mm precision grid) | Drop the grid, then clip to the footprint |
| `COL-NE-3` 61 % inside the L0 enclosure (sat on the terrace back line) | Moved 0.35 m toward the NE end |
| `scripts/cadquery_exterior.py` crashed: `OP-L0-ENTR` no longer exists, and louvers looked up their wall by `edge` | Envelope = union of per-storey prisms from `level_polys`; louvers use their `host` wall |

### QA script changes

Both scripts now work generically by element type, host wall and storey polygon, with no hard-coded element ids. Expected levels, heights and envelope come from the JSON. The interior containment check now uses each storey's own inner enclosure; the V2 version compared every storey with the L0 slab, which raised false FAILs over the terrace. New checks cover storey polygons, wall-segment closure, columns, railings, roof volumes, infill panels, glazed fraction, and IFC class counts per new type.

### Remaining WARNs (none hide a failure)

- Footprint-source disagreements (OSM vs Microsoft 6.85 m, the CIU campus map 76 m off, the user reference coordinate).
- Light-well area double-counted in the space schedule; AMFI4 level unconfirmed.
- BX window boxes project 0.35 m by design (depth estimated); site paving is not in the IFC.
- `meshes/CIU_EH_building.*` are legacy V1 exports. They no longer match the V3 envelope: regenerate or delete them (the `models/` files are the deliverables).
