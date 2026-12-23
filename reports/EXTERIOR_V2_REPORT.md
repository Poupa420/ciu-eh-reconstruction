# Exterior V2 Report — CIU EH Building

## V3 — corrections from user photos, metrology and CIU tour

> **TL;DR:** V2 copied the SE/SW design onto the NE end and NW facade. **That was wrong.** V3 rebuilds those sides from new evidence, and corrects the storey heights by photo metrology.

**New evidence (reference only, not in repo):**
- Your corner photo 1 (ENE: SE facade + NE end).
- Your corner photo 2 (WSW: NW facade).
- 4 CIU 3DVista tour drone panoramas, used under CIU permission as you stated; the document is still to be filed (`ciu_tour_evidence.md`).

| What V2 had (wrong or unevidenced) | V3 (evidenced) | Class |
|---|---|---|
| NE end = copy of the SW end (grey bands, boxed windows) | **Solid white wall** with Turkish lettering "EĞİTİM VE İNSANİ BİLİMLER MERKEZİ"; open **terrace 5.0 m deep** (4.5–6.1) on columns with an intermediate pier 9.6 m from the SE corner; stacked **loggias 5 × 3 m** at the NW corner (L1, L2) with 1 m solid parapets + protruding white frames | image-derived (depths estimated) |
| NW facade = mirror of the SE trays + louvers | **Flush** ribbon glazing with panelled spandrels and **continuous glazing (the drone-view 'opaque panels' are internal blinds; rejected after user photo 2)**; no trays or louvers | image-derived |
| SE facade trays + louvers | Kept (SE only). Upper glazing sill 1.0 m, height 2.8 m (V2: 0.6 / 2.6). **Recessed mid-facade bay with 3 columns** at the central bend | image-derived |
| SW porch recessed with a 0.4 m corner pier, opening on the SW face only | **Open corner cut-out** to both the SW and SE faces, no pier; width ~5.2 m (estimated) | image-derived shape / estimated width |
| Roof: flat, nothing on it | Flat + **raised central volume** (function unknown, ~6 × 1.4 m section) + **2 rooftop boxes** (positions estimated) from drone panoramas | image-derived / estimated |
| Levels 0.45 / 4.45 / 8.45, roof 12.45, parapet 1.0 (top 13.45) | **0.45 / 3.90 / 8.10, roof 12.30, parapet 0.9 (top 13.20)**. Storeys 3.45 / 4.2 / 4.2 m, by single-view metrology (`height_metrology.md`) | image-derived (±0.3–0.8 m) |
| Floor area 3 × outline 8,382 m² | Per-storey enclosures (terrace/porch/bay/loggias cut out) **8,221 m²**, −0.8 % vs 8,286 reported | verified plan / image-derived cuts |

- **Not used:** the Luma AI 3D capture "Ciu" (Gaussian splat by the tour creator, 2025-07-10) embedded in the tour. It is hosted by a third party (cdn-luma.com), not by CIU, so it falls outside the stated permission. It could be the best 3D source available if the creator and CIU both give explicit permission.
- **Still missing:** survey-grade dimensions, tray/louver depths, door positions, the function of the roof volume.

Renders: `renders/corner1_ene_v3.png`, `renders/corner2_wsw_v3.png`, `renders/exterior_right_v2.png`.

---

*The V2 report below is kept for history. Its NE/NW descriptions and levels are superseded by V3.*

**TL;DR**
1. The exterior went from a box with rectangle windows to the facade system shown in the photographs: stepped white slab-edge trays, inclined glass louvers on steel brackets, mullioned ribbon glazing, grey-clad end walls with projecting window boxes, 3-D lettering, a corner entrance porch with steps, parapet coping, PBR materials and Cycles renders.
2. **Evidence:** 2 lawful images of the same corner, the **SW end wall + SE long facade**: CIU campus-map photo 1 (reference only) and a 2008 CC BY-SA 3.0 aerial on Wikimedia Commons. The **NW facade, NE end wall and roof appear in no lawful image**; their articulation is copied from the photographed sides and tagged `estimated`.
3. **All dimensions are estimates.** No survey, no drawings, no metric photogrammetry: 2 images 15 years apart cannot be triangulated.
4. Footprint (verified), orientation, storey count and floor area are unchanged from V1. Overall envelope along the 50° axis is now **119.65 × 32.80 × 13.50 m** (V1: 119.52 × 32.70 × 13.45): the 1.0 m roof tray and 50 mm coping add to it. The thermal envelope stays on the footprint line, so the reported 8,286 m² still matches.

![front](../renders/exterior_front_v2.png)

## 1. Feature → evidence → model

| Feature | Evidence | Modelled as | Dimensions (all estimated) | Class |
|---|---|---|---|---|
| Slab-edge trays stepping out with height | Photo 1 zoom (upper facade), 2008 aerial | `TR-L1/L2/RF-*` (`shading`, kind `tray`); trays on long facades only, cut flush with the end-wall planes | projection 0.6 / 0.8 / 1.0 m at L1 / L2 / roof; 0.6 m thick (0.7 m at roof) | image-derived (SE), estimated (NW) |
| Inclined glass louvers on brackets | Photo 1 zoom | `LV-*` 22 rows of ~2.5 m panels, `BR-*` steel brackets at every panel joint | rise 0.85 m, lean ≤0.55 m (capped so the top stays ≥10 cm off the wall face), 25 mm glass | image-derived (SE), estimated (NW) |
| Ribbon glazing with mullions | Photo 1 zoom | `G-*` glass + `FR-*` aluminium frames | long facades: sill 0.6 m, height 2.6 m; mullions every ~1.3 m (panel width ≈ half its height in photo); ground-floor transom at 1.9 m | image-derived (SE), estimated (NW) |
| End-wall grey cladding bands | Photo 1, 2008 aerial | `CL-*` aluminium-composite bands at the L1, L2 and roof levels | 1.5 m bands, 80 mm proud of the render | image-derived (SW), estimated (NE) |
| Asymmetric end-wall windows in projecting grey boxes | Photo 1 (same composition in the aerial) | windows placed toward the NW corner; `BX-*` box surrounds | box 0.35 m deep, 0.12 m frame; L0 window 42 % of wall width, L1/L2 32 % | image-derived (SW only) |
| "EDUCATION AND HUMANITIES CENTER" lettering | Photo 1 | `SIGN-SW` 3-D text (Blender) | 0.32 m letters | image-derived |
| Recessed entrance porch at the SW/SE corner | Photo 1 (entrance zoom), 2008 aerial | `OP-L0-ENTR` opening + `EN-*` back/side walls, soffit, landing, 2 steps, glazed doors | 5.2 m wide × 4.0 m deep × 3.9 m high; 0.15 m risers | image-derived position, estimated dims |
| Flat roof, parapet | Photo 1 (roof edge only) | `RF-SLAB`, `PP-*`, `CP-*` coping | parapet 1.0 m, coping 50 mm aluminium | image-derived / estimated |
| Roof equipment | none visible in any lawful image | **not modelled** | — | missing |
| Paved apron | Photo 1 (SE facade) | `GR-PAVING-*` | 4 m wide all round | estimated |

## 2. What is still unknown (measure on site)

1. Storey heights and parapet height (every elevation is still estimated).
2. Tray projections and thicknesses, louver geometry, glass type.
3. NW facade, NE end wall and roof: whether they match the SE/SW design.
4. Mullion spacing and frame profiles.
5. Entrance porch size, and any second entrance. The 2008 aerial hints at a second glazed bay with slender pilotis mid-facade (low confidence, not modelled).

## 3. Consistency with the other deliverables

| Deliverable | V2 content |
|---|---|
| `models/EH_Exterior.blend` / `.glb` / `.obj` | All V2 exterior elements (Blender adds the lettering; GLB/OBJ do not carry text) |
| `models/EH_DigitalTwin.blend` / `.glb` / `.ifc` | Same exterior + estimated interior |
| IFC | trays → `IfcShadingDevice` SHADING; louvers → `IfcShadingDevice` LOUVER; cladding/coping/soffit → `IfcCovering`; porch walls → `IfcWall`; landing → `IfcSlab` LANDING; steps → `IfcStairFlight`; entrance door → `IfcDoor`; porch → `IfcOpeningElement` in the SW wall. Frames/mullions/brackets are not in the IFC (windows stay `IfcWindow`). |
| `models/EH_Massing_cadquery.step` | 63 named solids via the cadquery MCP server: envelope with porch recess, trays, parapets, cladding, landing/steps, louvers |
| EnergyPlus | V2 glazing (WWR 37 % → 53 %), trays as opaque shading, louvers at an ASSUMED 50 % transmittance; see `reports/energy_readiness_report.md` |

## 4. Rendering

- Cycles on the GTX 1650 Ti (CUDA), physical sky, sun from the SE at 55° elevation, AgX view transform, adaptive sampling (this Blender build has no denoiser).
- Materials are generic PBR presets (white render, aluminium, glass, grey cladding, concrete, paving), **not measured finishes**.
- A dark render-only interior backdrop sits 1.5 m behind the glass so the hollow shell doesn't read as see-through. It is not part of any model or export.

## 5. Image sources

See `reports/IMAGE_SOURCE_LICENSES.md` (licences, what is allowed) and `reports/exterior_evidence.md` (feature-by-feature observations). Google Street View / Maps / Earth were not used.

## 6. Verification (headless)

- `validate_model.py`: **83 PASS / 18 WARN / 0 FAIL**. The V2 checks pass:
  - frames match their windows within 1 cm
  - louvers sit on the tray top, inside the tray depth and ≥8.8 cm off the wall face
  - trays only on long facades, flush with the end walls, 0.0 m² overlap with the footprint
  - porch opening inside its host wall
  - IFC bbox ≤1 cm on every shape; `ifc_validate` (IFC MCP) valid
  - STEP parts = JSON ids
  - EnergyPlus 4/4 scenarios with 0 severe errors
- `verify_outputs.py`: **26 PASS / 0 FAIL**: both .blend files, both GLBs, OBJ, IFC via IfcOpenShell **and** FreeCAD (independent importer), and all 14 renders non-blank.
- QA found 5 real defects during V2, all fixed and re-verified: louver/bracket face winding, IFC louver end inset, tray–footprint overlap from precision snapping, frames/brackets missing from IFC, and L1 louvers clipping 3 cm into the wall.
- Known cosmetic render artefact: a dark strip on the porch floor, where the landing and the ground-floor slab overlap (both estimated).

## 7. Renders

| View | File |
|---|---|
| SE facade (photographed) | `renders/exterior_front_v2.png` |
| NW facade (estimated) | `renders/exterior_rear_v2.png` |
| SW end wall (photographed) | `renders/exterior_left_v2.png` |
| NE end wall (estimated) | `renders/exterior_right_v2.png` |
| Roof (estimated) | `renders/roof_v2.png` |
| Facade detail | `renders/facade_detail_v2.png` |
| Entrance | `renders/entrance_detail_v2.png` |

Compared visually against CIU photo 1 and the 2008 aerial (the only lawful references). They match on tray stepping, louvers on the tray lips, mullioned ribbons, the end-wall bands, window boxes, lettering position and the corner porch with steps. They differ where we have no data: exact proportions, the louver count per bay, and cladding tone.
