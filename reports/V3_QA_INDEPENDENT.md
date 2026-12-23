# V3 independent QA review (evidence vs model)

**Reviewer:** independent QA pass, 2026-12-23. Read-only: no model, script or render was changed.
**Inputs checked:** CIU photos 1 and 2; CIU-tour drone crops (`persp_arena_EH_NE_end_NW_facade.jpg`, `start12_EH_x4.jpg`); SDG7 2021 RGB crops (4); the evidence reports; all 11 `renders/V3_*.png` (downscaled, with full-res crops of key areas); `eh_model_v3.json`; `EH_DigitalTwin_V3.ifc`; both V3 GLBs; `blender_v3.py`; `v3_detail.py`; `reconstruct.py`.
**Limitation:** the "user photos 1/11/111/1111" and "user photo 2", which several V3 decisions rest on, are not in the repo, so those decisions could not be verified.

## Verdict summary

| # | Check | Verdict |
|---|---|---|
| 1 | Proportions, storeys, parapet | **OK** |
| 2 | Facade-by-facade match | **MAJOR** (NW facade evidence handling), several MINOR |
| 3 | Roof vs drone views | **MINOR** |
| 4 | Interior vs photo 2 | **MAJOR**: a 4.8 m corridor is not plausible under the light well |
| 5 | Floor arrangement | **MINOR** (borderline MAJOR on the unallocated area) |
| 6 | Camera alignment vs photos 1 and 2 | **MAJOR** for photo 2, MINOR for photo 1 |
| 7 | Mesh / export integrity | **OK**, with one MINOR wording issue |
| 8 | Provenance honesty | **MINOR**: mostly well labelled; some wrong source strings and overclaims |

## 1. Proportions and storeys: OK
- **Storeys and levels:** 3 storeys, FFL 0.45 / 3.90 / 8.10 m, roof 12.30 m, parapet coping top 13.20–13.25 m (`CP-*` z 13.20–13.25). These match `height_metrology.md` (13.2 m, range 12.9–14.0). IFC storey elevations are identical.
- **NE end ratio:** width / height is 14.93 / 13.2 = 1.13 in the model. In the Arena drone the NE end measures about 470 px by 395–410 px, a ratio of 1.15–1.19. Consistent.
- **NE terrace and loggias:** the terrace depth along the SE face is 5.04 m (metrology 5.0). Each loggia is 5.0 m wide (metrology 4.96). Consistent.
- **SE trays and louvers:** the tray-plus-louver tops are at about 4.9 m (L1) and 9.1 m (L2). Metrology gives 5.07 and 9.02 m for the "tray top". Consistent if the photo's "tray" includes the louver zone. `exterior_evidence.md` describes the louvers differently; see section 2.
- **Plan:** taken from OSM. The bent, faceted bar agrees with both drone views. The far end bends are sharp corners in the model, whereas the Arena view suggests a softer curve on the NW side. This is cosmetic.

## 2. Facades: MAJOR overall

### SE facade (trays and inclined louvers): OK
- **Matches photo 1, `sdg7_p3_rgb_SE_facade_low_oblique` and start12:** white slab-edge trays at L1, L2 and the roof, stepping outward with height. Inclined glass louvers rise from the tray lip on V-brackets, at the mullion rhythm. There is a recessed mid-SE bay with columns. Glazing is continuous.
- **Documentation conflict:** `exterior_evidence.md` says the louvers are "hung from the slab edge above, in front of the upper glazing, tilting out-and-down". V3 places them at sill level, leaning inward toward the top (`LV-L1-S04` section: x 0.52 m at z 4.05, x 0.10 m at z 4.90). The photos agree better with V3. The evidence report should be corrected so the two do not contradict each other.

### SW end: MINOR
- **What matches:** 3 grey bands, lettering on the L1 panel at centre-right, and the porch at the corner (`left_zoom`).
- **Window pattern oversimplified:** photo 1 shows:
  - L2: a short deep slot, about 25 % of the width.
  - L1: a taller window plus a second, smaller window box stepped below-right.
  - L0: a long low window in a proud grey frame.

  The model has three near-identical 1.2 m-tall strips (`G-L1-S03` and `G-L2-S03` are both 9.1 × 1.2 m). The L1 second window is missing, and so are the grey vertical cladding zone and the narrow vertical recess at the far-left corner.
- **Porch back wall:** in photo 1 the porch back is **solid white render with a grey dado, an intercom and a dark door on the inner side wall**. The model glazes it full height: `G-L0-S01` is 4.36 × 3.2 m of glass. That glazing has no evidence.

### NW facade: MAJOR (evidence handling)
- **Model:** continuous ribbon glazing on all three storeys, including a 47.4 m continuous L0 ribbon (`G-L0-S15`).
- **Drone evidence:** the Arena view shows a staggered pattern of white panels and glass. V3 reinterprets the panels as internal blinds, based on "user photo 2", which is not in the repo. The SDG7 crop `SE_facade_frontal` does show white blinds and open hopper windows, so the reinterpretation is plausible.
- **Two SDG7 crops look mislabelled:** `sdg7_p3_rgb_SE_facade_from_S` and `…_SE_facade_frontal` show a **flush facade with no trays and no inclined louvers**. That cannot be the SE facade as modelled, so they are very likely the **NW** facade.
- **Consequence:** `V3_RECONSTRUCTION_REPORT.md` says "the RGB images corroborate the trays, louvers" (false for 2 of the 4 crops). If the crops are NW, `from_S` also shows a **long solid L0 wall stretch with no glazing**, which is not modelled.
- **Assumptions contradict the model:** `ASSUMPTIONS.md` still lists "NW opaque infill share 45 % (image-derived)", while the model and `GEOMETRY_REPORT.md` say continuous glazing. The NW window/wall ratio, and therefore the energy WWR, is currently not traceable.

### NE end: MINOR
- **What matches the Arena view:** a solid end wall, lettering near L0/L1, an open terrace on columns, and stacked loggias at the NW corner.
- **Differences:**
  - In the render, the loggia slabs cantilever about 1 m past the NW facade line (`right_zoom`). The drone shows recessed loggias inside the volume, with only slightly protruding frames.
  - The model has a 16.2 m full-height glazed wall behind the terrace (`G-L0-S14`). The drone only shows a dark undercroft, so the glazing is an assumption, but it is tagged image-derived.
  - The NE lettering text "EĞİTİM VE İNSANİ BİLİMLER MERKEZİ" cannot be read in any repo image. It rests on the unseen user photos.

## 3. Roof: MINOR
- **What matches:** a flat membrane, a 0.9 m parapet, a raised central volume (`RF-VOLUME`, 1.4 m high, centred at chainage 72 of 146 m) and 2 boxes.
- **Overrun positions:** the two overruns sit at chainage 29 and 117 m, about 29 m from each end. In both drone views (`arena_roof`, `start12_roof`) the boxy structures cluster **around the raised central zone**, not near the ends. They also don't sit over the modelled stairs (chainage 19 and 125), so they can't be read as stair overruns either.
- **Missing detail:** the evenly spaced small items along the NW parapet in the Arena view are not modelled. The raised zone in the Arena view looks broader than a 6 m strip.
- **Skylight:** the 3.4 × 3.8 m skylight is an inference (labelled estimated). No skylight can be resolved in the drone images.

## 4. Interior vs photo 2: MAJOR
- **The space under the light well is a wide hall, not a 4.8 m corridor.** Single-view check on photo 2:
  - **Horizon and camera height:** solved from 2 door leaves (2.1–2.15 m) and 4 standing people. The horizon is at y ≈ 392 px and the camera height ≈ 0.95 m. The people give a consistent 0.92–0.99 m.
  - **Wall lines:** both skirtings are visible (left wall from the near door to x ≈ 340 px; right wall at x 750–895 px).
  - **Result:** wall-to-wall width is about **10 m** where the two left-hand women stand (both walls in or just outside the frame), rising to about 11–13 m nearer the camera.
  - **Ceiling-plane check:** the width exceeds 9 m at the void's near corners.
  - **Uncertainty:** even ±30 % gives at least 7 m. The hall also narrows with depth into a corridor at the back, which suggests a funnel or bent plan.
- **Model claim:** "hall width … scaled in CIU photo 2: wall-to-wall ~4.5–5.5 m" (`reconstruct.py` `corridor_w` = 4.80, applied uniformly along the whole 146 m spine). This is **not supported**. The class "image-derived" in `reconstruct.py` should be at most provisional; the JSON space already says provisional.
- **Void size:** the photo shows a void spanning at least about 5.5 m across at its near corners, with sloped bulkhead faces. The model's actual void is only **3.6 × 4.1 m** (`meta.v3_lightwell_rhombus`, used by the upstand, shaft and skylight). Meanwhile the `LW-L0/L1/L2` "lightwell" elements describe a different, larger 4.85 × 6.06 m rectangle (29 m²) with the same centre. That is two inconsistent definitions of one feature.
- **Void form:** in the photo the void's lower edges and the skylight form a V toward the far side. That fits a rotated or elongated void, or a void at a plan bend. The model has an axis-aligned rectangle mid-segment; the nearest spine bends are at chainage 58 and 82.
- **Finishes:**

  | Item | Photo 2 | Model | Verdict |
  |---|---|---|---|
  | Dado | Beige dado with dark skirting | Same | OK |
  | Ceiling | Plain white | White | OK |
  | Upstands | Solid white with a dark shadow gap | Same | OK |
  | Shaft | Splayed | Splayed | OK |
  | Floor | Mid-grey polished stone | Near-white tiles | Too light |
  | Doors | Flush mid-brown veneer with matching frames | Pale leaves whose grain texture reads as **louvres** (`door_zoom`) and that look surface-mounted | Wrong |
  | Lighting | No luminaires visible in the hall | Linear LED strip on the corridor centreline (labelled estimated) | Unsupported in the hall |

- **Ceiling height:** the photo gives about 2.75–2.9 m (door-to-ceiling ratio 1.31). The model's 3.0 m clear is plausible.

## 5. Floor arrangement: MINOR
- **FIBAA match:** all 46 FIBAA rooms are placed, each 1.05 × the FIBAA net area, on the FIBAA level. Levels L0 and L1 are near-identical copies.
- **Stairs:**
  - 2 dog-leg stairs at chainage 19 and 125 m. Flights reach 3.90 and 8.10 m (re-checked), and the slab holes exist.
  - Mid-length travel to the nearest stair is about 53 m, which is long.
  - **There is no lift**, which is implausible for a 3-storey university building, and no assumption records it.
- **Toilets:** one 87 m² WC block per floor (`WC-L*`, 3 `IfcSanitaryTerminal` in total) for 1,428 seats across a 146 m building. That is thin; 2 cores are more typical.
- **Unallocated area:**
  - About **2,370 m² is "unallocated"** (L0 921, L1 1,008, L2 443 m²). It includes single 477 m² and 444 m² cells on the NW side.
  - These cells are furnished as open-plan "Office (unallocated)". Their source string says capacity 4, but `FU-L0-UA-L0-17--58` holds 174 boxes and the plan renders show dozens of desks.
  - Nothing supports giant open offices. The FIBAA list covers teaching rooms only; staff offices, admin and stores are missing.
  - Rooms EH113, EH213 and EH323, which CIU web pages confirm, are absent from the model.
- **AMFI4:** the 353.7 m², 210-seat amphitheatre is placed on L2 as a flat-floored room, yet `ASSUMPTIONS.md` says its level, and even whether it is inside EH, are unconfirmed. The element does not carry that caveat.

## 6. Camera alignment: MAJOR (photo 2), MINOR (photo 1)
- **`V3_exterior_left` vs photo 1:** same corner and a similar bearing (end-wall top slope 0.29 vs 0.30 in the photo), but not the same viewpoint.
  - In the photo the building fills the full frame height, with the camera about 15–20 m from the corner. In the render it fills about 44 % of the height (27 m distance, 17 mm lens), and the SE facade is more foreshortened.
  - The two can't be overlaid. The script comment "CIU photo 1 viewpoint" overstates it.
- **`V3_interior_corridors` vs photo 2:** not a reproduction.

  | Parameter | Photo 2 | Render (`corridor_cam`) |
  |---|---|---|
  | Camera height | ≈ 0.95 m | 1.6 m |
  | Pitch | ≈ 0° (verticals parallel) | ≈ 19° up (doors visibly lean) |
  | Lens | Moderate | 13 mm |
  | Position | In a ≈ 10 m hall | 7 m before the void in a 4.8 m corridor |

  The render's caption "compare CIU photo 2" invites a comparison that the geometry can't support.

## 7. Mesh and export integrity: OK
- **IFC:** opens with ifcopenshell as IFC4 (137,851 entities, unit metre). The 4 storeys sit at 0.45 / 3.90 / 8.10 / 12.30 m. A random 40 of 40 products tessellate, and the z ranges are sane. `CIU_Provenance` (ConfidenceClass, Source, ModelElementId) is present on the sampled classes.
- **GLB:** both files have valid glTF 2.0 binary headers, declared lengths equal the file sizes, and the first chunk is JSON. Twin: 901 nodes, 762 meshes. Exterior: 386 nodes, 247 meshes. Trees (140), context massing (8) and furniture (104) carry `confidence: estimated` and "ILLUSTRATIVE" extras.
- **JSON meshes:** 842 meshes, all finite, with **no open boundary edges**. However, **195 meshes are multi-shell, with edges shared by 4 faces** (touching boxes): all 62 door frames, 52 furniture items, 40 walls, 40 frames and the shaft.
  - `V3_VALIDATION.md`'s "closed & consistently oriented (index-welded)" is true per shell, but these meshes are non-manifold.
  - That matters for booleans, 3D printing and volume calculations. Reword the check, or split the shells.
- **Floor area:** 7,967 m² (inset) vs 8,221 m² (outline) vs 8,286 m² (reported). These figures are reconciled in the geometry reports. OK.

## 8. Provenance honesty: MINOR
- **What is done well:**
  - Interior rooms, partitions, doors, stairs, WCs, furniture, lights, ceilings and context massing are all `estimated`, with explicit "ESTIMATED LAYOUT" or "ILLUSTRATIVE" text in the JSON, IFC and GLB.
  - The plan-render captions say "layout ESTIMATED".
- **Wrong source strings:** the SW porch glazing `G-L0-S01` and the SE-bay glazing `G-L0-S07` carry the text "NE end: user photos 1/11/111/1111…".
- **Copy-paste text:** `RF-VOLUME`'s source has stair-well/skylight text appended.
- **Naming collision:** "user photo 2" (an unseen NW exterior shot) vs "CIU photo 2" (the interior photo in the repo). This makes the NW-glazing provenance ambiguous.
- **Overclaims:**
  - The common caption footer says "exterior image-derived", but every exterior render also shows 140 randomly placed trees, a flat lawn and 9 m context boxes, none of which the caption mentions.
  - The corridor width is called image-derived/"scaled in photo 2" although it contradicts that photo (section 4).
  - The NE terrace glazing and the porch back glazing are tagged image-derived without evidence.
  - The footprint is "verified", although OSM vs Microsoft gives IoU 0.64 and Hausdorff 6.85 m. The ±6.85 m tolerance is stated in `ASSUMPTIONS.md`, but not on the element.
  - The SDG7 crops are claimed to corroborate the trays and louvers (section 2).

## Top fixes (prioritised)
1. **Hall and corridor width:** re-measure photo 2 properly (fSpy, or `photo_metrology.py` with the 2 doors and 4 people). Model the space under the light well as a wide hall, about 10 m (range 7–13), narrowing to the corridor. Reclassify `corridor_w` as provisional until surveyed.
2. **One light-well geometry:** enlarge the void to what photo 2 supports (at least about 5.5 m across, with sloped bulkheads) and reconsider its orientation or bend position. Remove the conflicting `LW-L*` vs `v3_lightwell_rhombus` definitions.
3. **SDG7 crops:** re-identify `SE_facade_from_S` and `SE_facade_frontal` (flush, no trays, so very likely NW). Fix the "corroborates trays/louvers" claim. If they are NW, add the solid L0 stretch, and reconcile the NW opaque share in `ASSUMPTIONS.md` with the model.
4. **Re-shoot `V3_interior_corridors` to match photo 2:** camera about 0.95 m, zero pitch, about 24–28 mm equivalent, placed just short of the void. Re-shoot `V3_exterior_left` from photo 1's position (about 15–20 m from the corner, 1.5 m height, building filling the frame). Add a photo/render side-by-side.
5. **Fix provenance strings and labelling:** correct the wrong source strings (`G-L0-S01`, `G-L0-S07`, `RF-VOLUME`). Downgrade the porch-back and NE-terrace glazing to estimated. Rename "user photo 2" so it can't be confused with CIU photo 2. Add "trees/lawn/context illustrative" to the exterior captions.
6. **Rooftop boxes:** move the overruns toward the raised central zone, as both drone views show. Add the parapet-edge items if wanted.
7. **Interior plausibility:** add a lift and a second WC core. Stop furnishing the 2,370 m² unallocated area as dense open offices: show it as unfurnished or "unknown use", and fix the capacity-4 vs 174-box mismatch. Flag AMFI4 as "location unconfirmed". Consider placing EH113, EH213 and EH323.
8. **SW end and porch:** model the L1 two-window composition, the left grey vertical cladding zone and corner recess, and a solid porch back wall with a side door. Make the door leaves flush, darker veneer without louvre-like grain, and darken the corridor floor to mid-grey stone.
