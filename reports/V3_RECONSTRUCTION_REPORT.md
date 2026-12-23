# EH Visual Reconstruction V3 — report (2026-12-23)

> **TL;DR**
> 1. **Delivered:** one connected 3-storey digital twin. It covers the exterior from the V3 facade evidence, plus interior partitions with real door and stair openings, door leaves, 4 dog-leg stair flights linking L0–L1–L2 through slab wells, and the light-well void, shaft and skylight from CIU photo 2. It also has ceilings, finishes, luminaires, and furniture/WC fixtures per FIBAA room type. Exports: Blender, GLB and IFC4, plus a local three.js viewer.
> 2. **New evidence:** CIU photo 2 shows a **≈ 7–10 m central hall** under a large diamond light well, narrowing to a corridor behind. It also gives the interior finishes and a camera height of ~0.95 m. The SDG 7 report (2021) gives 4 RGB/thermal facade pairs (2 SE/SW, **2 NW**, re-identified by QA) and the audit team's SketchUp massing. Thermal and RGB images are kept apart.
> 3. **Not possible honestly:** photogrammetry, a Gaussian splat or a metric point cloud of EH. No set of lawful images has ≥ 4 overlapping views of any surface. No WhatsApp exports, notes or site photos were present (`inputs/` empty, no chat archive in Downloads).
> 4. **Validation:** `scripts/validate_v3.py` passes **39 / 39**: meshes closed, provenance on every element, stairs reach each floor ±2 cm, IFC4 schema-valid, every element contained, GLB integrity, `.blend` files reopen, 11 renders at 3840 × 2160. An independent QA agent compared the renders with the source photos (see the QA section below).
> 5. **Still estimated:** room *positions* (the FIBAA list is real), stair/toilet locations, furniture, luminaires, trees, and context building heights (9 m placeholder). All are tagged in data, IFC and render captions.

## Outputs

| File | What |
|---|---|
| `models/EH_DigitalTwin_V3.blend` | Everything. Collections: `EH_Exterior`, `EH_Roof`, `EH_Interior_L0/L1/L2`, `Environment_illustrative`, `IfcSpace_volumes` (hidden). Every object carries `id/type/level/confidence/source` custom properties. |
| `models/EH_Exterior_V3.blend` / `.glb` | Envelope, roof and environment |
| `models/EH_Interior_V3.blend` | Interior plus the storey shell (walls, windows, slabs) for context |
| `models/EH_DigitalTwin_V3.glb` | Full model for the web (8.5 MB). glTF `extras` hold provenance on every node. |
| `models/EH_DigitalTwin_V3.ifc` | IFC4, georeferenced (EPSG:32636). Classes: IfcStairFlight, IfcSlab LANDING, IfcRailing, IfcDoor, IfcCovering (ceiling, flooring, molding, cladding), IfcWindow SKYLIGHT, IfcLightFixture, IfcFurniture, IfcSanitaryTerminal, IfcSpace. Pset `CIU_Provenance` on every physical element. |
| `renders/V3_*.png` | 11 views at 3840 × 2160 (EEVEE). Each caption states the evidence basis. |
| `viewer/index.html` | Local viewer: orbit, walk mode (WASD, Q/E to change storey), storey toggles, colour-by-confidence, click for provenance. |
| `data/processed/eh_model_v3.json` | V3 single source of truth (847 elements) |
| `data/processed/v3_element_provenance.csv` | id, type, level, confidence, material, source for every element |
| `data/imagery/image_inventory.csv`, `scene_index.json`, `reports/IMAGE_SOURCE_REGISTER.md` | Media inventory (metadata only) |

Run the viewer: `python3 -m http.server` in the repo root, then open http://localhost:8000/viewer/.

## A. First-party CIU sources (re-checked 2026-12-23)

- **Virtual tour:** the live `script.js` is byte-identical (md5) to the 2026-12-21 copy. It still has **4 panoramas, all aerial**, and **no EH interior or ground-level nodes**. No hotspots or adjacency (`adjacent: []`), and no camera poses beyond hfov. The "3D Aerial" entry is a Luma AI capture on `cdn-luma.com` (creator AytacKorkusuz, 2025-07-10). It is not CIU-hosted, so it was **not downloaded**. See `reports/ciu_tour_evidence.md`.
- **Campus-map photos 1–3:** 900 × 600, no EXIF. Photo 1 is the SW end and SE facade. Photo 2 is the L0 corridor hall under the light well. Photo 3 is a lab interior (equipment only).
- **SDG 7 report (2021) p.3:** 4 thermogram and RGB pairs (SE facade × 3, SW corner × 1) plus 2 SketchUp sun-path massing views of EH. They were cropped into `data/raw/imagery/sdg7/crops/`, which is local only. The RGB images corroborate the trays, louvers and SW bands. Thermal images are classed `energy-audit (THERMAL)` and never used for geometry. Page 4's equipment thermograms list a "Third Floor", so the building there is unconfirmed; they were not attributed to EH.
- **Other CIU pages:** the 2026-11 THE fact files 7.2.1 and 7.2.2 contain no EH photos. A faculty-page corridor photo (`ciu-arts-and-sciences-faculty.jpg`) matches photo 2's floor, door and wall finishes. It is corroborating only. CIU web pages also confirm room numbers EH113, EH114, EH213 and EH323.

## B. Media inventory
`scripts/image_inventory.py` extracts chat archives with path-traversal protection, then runs sha256 and 64-bit dHash duplicate detection, reads EXIF, and builds contact sheets (local only). It classifies each image from a curated register; anything new is flagged `UNREVIEWED`. It also separates architectural, energy-audit RGB, thermal and context images. Current run: 68 images, 0 archives, 0 unreviewed. **Drop the WhatsApp exports into `inputs/whatsapp/chat_*` and re-run.**

## C. Photogrammetry: verdict
COLMAP, OpenMVG, Nerfstudio and splatting were **not run on EH**, and no `.ply` or splat is shipped. Each facade appears in only 1–2 lawful images, taken years apart from different heights. That is below the SfM minimum, so any splat would invent detail. The two equirect panoramas that show EH come from opposite sides. A real capture would need either a ring of 60–150 overlapping phone photos per facade with 4–6 taped distances (`scripts/photogrammetry_pipeline.sh` is ready; COLMAP sits in conda env `ciu-colmap`), or permission to use the Luma capture.

## D–E. What V3 adds (and the evidence)

| Element | Basis | Confidence |
|---|---|---|
| Central hall 9.5 × 11 m under the light well; corridor 3.6 m elsewhere | Hall: CIU photo 2 (~7–10 m, perspective analysis by the QA agent). Corridor width: not measurable → provisional (3.0–4.8) | hall image-derived (size estimated); corridor provisional |
| Light well: rhombus void 8.0 × 6.5 m (diagonals) through L1+L2 slabs, single definition shared by the IfcSpace and the slab holes, 1.1 m solid upstands, dark shadow-gap edge, narrowing shaft to a skylight inside the raised roof volume | Photo 2 (form) + tour drone (raised roof volume) | image-derived form; size/position estimated |
| Finishes: polished grey stone corridor floor, white walls with beige dado + dark skirting, timber-veneer doors in timber frames, white ceilings | Photo 2 + faculty-page photo | image-derived |
| Partitions on every cell boundary with door openings, lintels, 2.2 m stair openings | V1 layout (FIBAA rooms, positions assumed) | estimated |
| 62 doors (48 room + 12 new WC/office + 2 corridor-end glazed) | layout | estimated |
| Dog-leg stairs at both ends, risers ~170 mm, fitted per storey into the stair cells; slab wells; guards | layout + code-typical dimensions | estimated |
| Ceilings at 3.0 m clear, 600 × 600 LED panels in rooms, linear LEDs on the corridor line | typical; the audit reports an LED retrofit | estimated |
| Furniture: desks and chairs up to FIBAA capacity, whiteboards, PC desks (computer labs), big tables (labs, drawing, music, meeting); unallocated cells left **empty** (use unknown); WC cubicles, pans, basins | FIBAA type + capacity | estimated (illustrative) |
| Trees, lawn, 9 m context massing | illustrative only | estimated |
| Exterior envelope (trays, louvers, frames, cladding, porch, terrace, loggias, roof volumes, lettering) | unchanged from V3 exterior (photos 1/2, user photos, tour) | image-derived |

The interior is reference-guided modelling, **not** a measured reconstruction. Photo 2 fixes the form and the finishes, but not the plan position.

## F. Pipeline (headless, unified local frame = EPSG:32636 − (538041, 3897717), Z up)
```bash
.venv/bin/python scripts/reconstruct.py --no-blender   # base model (V1-V3 exterior, rooms)
.venv/bin/python scripts/v3_detail.py                  # V3 detail -> eh_model_v3.json + EH_DigitalTwin_V3.ifc
blender -b --factory-startup --python scripts/blender_v3.py   # .blend x3, .glb x2, 11 renders (EH_RES, EH_ONLY, EH_ENGINE)
.venv/bin/python scripts/validate_v3.py                # 39 checks -> reports/V3_VALIDATION.md
.venv/bin/python scripts/image_inventory.py            # media inventory
```
The full Blender pass takes ~2.5 min on the GTX 1650 Ti (EEVEE, ~10 s per 4K frame). EEVEE was used because this Blender build ships no Cycles denoiser.

## H. QA
- **Automated:** `reports/V3_VALIDATION.md` (39/39).
- **Independent agent review:** `reports/V3_QA_INDEPENDENT.md`, a first pass on the pre-fix build.
  - Verdicts: proportions OK; facades MAJOR; roof MINOR; interior MAJOR; floor arrangement MINOR; camera alignment MAJOR; integrity OK; provenance MINOR.
- **Fixed after the review (this commit):**
  1. Interior: the corridor no longer claims to be 4.8 m image-derived. It is now a 9.5 m hall under the light well, and the corridor elsewhere is a provisional 3.6 m.
  2. Light well: enlarged to an 8 × 6.5 m void with one definition.
  3. SDG 7 photos: 2 of the 4 re-identified as NW, and `ASSUMPTIONS.md` corrected (NW glazing continuous; a solid L0 wall stretch is noted as open).
  4. Renders: the photo-1 and photo-2 viewpoints re-shot (closer SW view; corridor camera at 0.95 m, near level, inside the hall).
  5. Source text: wrong "NE end" text on porch/bay glazing fixed, and that glazing downgraded to estimated.
  6. Captions now say trees, lawn and context blocks are illustrative.
  7. Roof: rooftop boxes moved to flank the central volume.
  8. Rooms: unallocated cells unfurnished; AMFI4 marked provisional (location unconfirmed).
  9. Validator: wording on manifoldness clarified.
- **Still open from the QA:**
  - No lift and only one WC core per floor (no evidence either way).
  - SW end windows simplified to 3 identical strips, and the porch back wall is glazed where photo 1 shows render with a door.
  - NE loggia slabs project past the facade.
  - Small parapet items not modelled.
  - NW solid L0 wall stretch (segment unknown).
  - The footprint is labelled "verified" although its sources differ by up to 6.85 m (worst-case Hausdorff), kept from V1.

## Open items (in priority order)
1. **Site visit:** measure the corridor/hall width, light-well size and position, stair positions, and the room order on each floor. This turns 🟠 estimated into 🟡 or ✅.
2. **WhatsApp exports and paper notes** into `inputs/`, then re-run `image_inventory.py`.
3. **Photo ring for SfM** (60–150 photos per facade plus taped distances).
4. **Luma capture:** ask CIU and the creator for written permission.
