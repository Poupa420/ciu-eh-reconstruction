# V4 exterior validation

Files: `scripts/v4/exterior.py` -> `data/processed/v4/exterior.json` (1,156 elements, about 50,400 triangles, 1.7 MB).
Inputs, all read at build time: `levels.json` version 2, `footprint.json` version 4 (`v4_adopted`), `scan_metrology.json` (windows), `tour_registration.json` version 2 (stair SE1), `interior.json` (roof openings).

**Result.** The model reproduces the composition seen in CIU photo 1: SW end wall, stepped windows, ledges, shelves, open sashes, porch and first kink.
With the adopted plan held fixed, the photo residual is 3.7 px rms (median 2.5 px, image 900 x 600). With the plan allowed to move it is 2.3 px.
The version 3 kink explains the improvement: the same code on the withdrawn version 2 kink gives 11.3 px, and on the OSM kink 7.4 px.

## Photo 1 camera match

Run `python scripts/v4/exterior.py --photo`. One pinhole camera is solved for 39 picked points; the principal point is free because the photo is upright-corrected.
The points are the model's own 3-D points. The same photo also supplied most facade heights, so this is a consistency test, not an independent accuracy test.

| Point group | Adopted plan, rms px | Plan free, rms px |
|---|---|---|
| SW end, left corner (8) | 3.8 | 2.4 |
| SW end, right corner (4) | 2.2 | 2.7 |
| SW windows (7) | 5.4 | 2.4 |
| Ledge ends at the SW/SE corner (4) | 1.9 | 2.4 |
| SE edge 1 mullions (4) | 2.9 | 1.4 |
| SE kink v2, ledges and glazing heads (7) | 2.6 | 1.8 |
| SE corner v3, ledges and glazing heads (5) | 4.2 | 2.6 |
| **All (39)** | **3.7** (max 9.3) | **2.3** (max 5.0) |

| Plan item | Adopted | Photo, heights fixed to levels.json | Photo, heights and plan free (31 points, 1.3 px) |
|---|---|---|---|
| SW end length | 28.49 m | 26.5 m | 28.49 m (held, sets the scale) |
| SE kink v2 | (-19.7, -29.8) +-1.0 m, INFERRED | (-19.5, -29.6) | (-18.0, -28.7) |
| SE corner v3 | (-0.5, -20.3) | (-1.4, -20.5) | (1.6, -19.3) |

- **Kink v2:** the photo agrees with version 3, but it cannot fix the point alone. The solve starts from the outline as a weak prior, so its answer follows the input: (-18.2, -30.9) from the withdrawn version 2, (-20.3, -28.2) from OSM. Allow +-2.5 m along the view ray. The evidence for the adopted point is listed in `footprint.json`.
- **SW end length: 28.49 m kept.** The registered tour plan gives 27.8 m, which supports the outline and not the 24.8 m reported earlier from the photo. That photo value depended on the withdrawn kink: the same solve gives 26.5 m with version 3 and 27.5 m with OSM. The plan was registered partly on this wall, but as a rigid fit at its own scale. A taped width is still the best check.

## Scale test for the storey height

| Quantity | Scale A: SW end 28.49 m | Scale B: SE chord v1-v3 43.2 m (x0.94) | Scan |
|---|---|---|---|
| Upper storey, mean of two | 4.13-4.23 m | 3.90-3.97 m | 3.855 m void rise (equals a storey only if both ceilings hang equally) |
| L0 floor to L1 ledge soffit | 4.02 m | 3.78 m | classroom clear height 3.44 / 3.48 m |
| L0 storey | 4.3 m | 4.03 m | - |
| Coping above SW grade | 13.95 m | 13.1 m | - |

- **Scale-free:** L0 storey / upper storey = 1.02 +-0.05. The V3 ratio (3.45 / 4.20 = 0.82) is excluded at any scale.
- **Sensitivity:** +-8 % scale moves a storey by +-0.33 m and the coping by +-1.1 m. Rotating the SW wall by +-6 degrees changes the scale-B factor by only 0.002.
- **Total height, 13.95 m here against 13.2 m in V3:** scale explains most of it (13.95 -> 13.1). The ground also rises: the wall foot is about 0.5 m higher 38 m along the SE facade. The V3 value is above NE grade with its own scale (NE width 14.93 m).
- **Object check, inconclusive:** the porch door opening reads 2.4 m at scale A and 2.3 m at scale B; its true height is unknown.
- Adopted by the lead: FFL 0.50 / 4.36 / 8.22, roof slab 12.08, parapet 13.00.

Heights read in the photo (SW end, fascias, eave) are mapped piecewise-linearly onto these levels. The mapping is tied so that each ledge soffit falls 0.11 m above the scanned glazing head.

## Windows

Values are the mean of scanned classrooms A and B, read from `scan_metrology.json`, in metres above FFL. The photo column was read before the scan values were used, so it is an independent comparison, subject to its own scale (+-8 %).

| Item | Model (scan mean) | Photo 1, L0 / L1 / L2 |
|---|---|---|
| Sill | 1.01 | 1.00 / 1.15 / 1.08 |
| Transom shelf | 2.00-2.19 | 2.13-2.26 / 2.05-2.19 / 2.12-2.27 |
| Glazing head | 3.35 | 3.55-3.61 is the ledge soffit; the head itself is hidden |
| Lower panes, side / middle / side | 1.57 / 1.95 / 1.57 | about 1.3-1.5 and 2.0-2.2 |
| Upper panes | 2.54, two per room | about 2.55, some split in half at L0 and L1 |

- The measured rooms are on the ground storey. The same values on L1 and L2 are INFERRED; the photo allows them.
- The sill depth (0.32 A, 0.38 B) is at least the wall thickness of 0.32 m, so the frame starts at the outer wall face.
- Pane widths are fitted to each facade run, so they differ slightly from the table. The scan classes most widths ESTIMATED.

## Uncertainty
`uncertainty_m` is absolute: the outline vertices of the edge (1.0-2.3 m) combined with the local reading. The local value, relative to the outline, is in the `method` text.

## Photo camera
`meta.photo1_camera` holds the solved camera. Renders compared with photo 1 must use it; the first published front view used another camera (15 px instead of 3.7 px).

## Per facade

| Facade | Seen in | Evidenced | Estimated or inferred | Not visible |
|---|---|---|---|---|
| **SE, edges 1-2** | photo 1, SDG7, 2008 aerial | Two tiers per storey, transom shelf, sill ledge, slab-edge ledge, spandrel, mullion rhythm, top-hung sashes, solid porch walls | Which sashes are open; stay-arm detail | Behind people at L0 |
| **SE, edges 3-8** | both drone views, 2008 aerial, tour view | Same bands round the kinks; recessed L0 bay ending at stair SE1, two white posts, tall frames only in its SW third; open L0 at the NE end | Bay depth 2.5 m, pane count, door position; terrace depth and its two steps | Bay door design |
| **SW end** | photo 1, SDG7, 2008 aerial, tour views | Grey bands, 9 horizontal joints in the left zone, 5 faint vertical joints, 0.5 m reveal depth, white fields, undivided panes, lettering; four separate L0 openings behind one dark strip | Stations of the L0 openings (+-0.7 m); joint width | - |
| **NW** | SDG7 (2), Arena drone | Two-tier ribbon, thin transom and sill lines, deep roof fascia, a solid L0 stretch | Ledge depths 0.10-0.15 m; position and length of the solid stretch (7 m + 16 m about vertex 11) | L0 behind trees in the drone view |
| **NE end** | Arena drone, tour view, tour plan | Solid wall, two stacked loggias with a door each, balustrade boxes, undercroft, piers, lettering strip; V-shaped glazed corridor tip with door and overlight | Undercroft wall beside the tip (6.0 m deep NW, 7.7 m SE, from the tour plan), loggia depth 3 m, pane count | The lettering text, so none is modelled |
| **Roof** | both drone views | Brown-beige membrane, low parapet, two equipment clusters, small SE parapet items, three riser lines across the roof; light strips are owned by the interior file as skylights | Riser positions +-4 m, step height 0.30 m, and the fall of each plane back to the base level: all ESTIMATED | Unit types; true roof levels |

Drone cameras were solved from roof corners. Worst residuals: 16 px (Arena, image 2000 px wide) and 32 px (start12, enlarged image 1800 px wide). They support position, not dimension.

## Findings that differ from the brief or from V3
- **Eave:** the photo gives projections of 0.78 m (roof), 0.91 m (L2) and 0.95 m (L1), +-0.15 m. It does not support "the roof eave projects most", nor V3's outward stepping of 0.6 / 0.8 / 1.0 m.
- **Porch:** it is about 7.8 m wide behind a 3.8 m opening in the SW wall. Its side is a white-framed folding glazed screen of about 6 leaves, 2.73 m high, seen from inside in the tour. Only its last leaf shows in photo 1, as a dark strip at 334-341 px; the model puts that pane at 333-343 px. The earlier solid wall with one opaque leaf was wrong. `interior.json` will report about 2 m2 of traced corridor outside this screen, near (-40.7, -38.7).
- **SE bay:** its NE side follows the SW wall of stair SE1 in `tour_registration.json` version 2, extended to the facade at 3.13 m along edge 5. No ground-storey exterior solid overlaps the registered stair. `interior.py` builds its own SE1 strip at a slightly different angle, so its landing `INT-L0-STAIR-SE1-LAND` still enters the bay by 1.2 m2. **Open: fix on the interior side.**
- **Roof:** slab and membrane are cut at the three openings in `interior.json`. The former `EX-ROOF-STRIP-*` are gone.
- **Red sign:** it was modelled outside the photo view. It now matches the photo board corners within 1 px. Its depth (+-2 m along the ray) assumes a person-high eye level.
- **CIU photo 3** is an indoor laboratory picture and was not used.

## Known mismatches
- The sign post foot is 30 px too high in photo 1, because the model site is flat and the real ground is lower there.
- The wall after corner v3 (edge E3) was 3-4 degrees off in footprint version 3. Photo 1 gives 46.6-47.2 degrees; version 4 moved v4 to (3.3, -16.15) to fit that reading, so the present agreement is not independent evidence.
- Movement joints in the SE fascia are not modelled. The low capped walls at the porch are INFERRED: stations come from photo 1, heights are compressed because the site is flat.
- **Roof levels:** the six dark lines in the Arena view fall on three riser lines within the +-4 m placement error, so no fourth riser is modelled. start12 shows a raised plane with a pale upstand, but its position is uncertain: one camera solve puts it partly outside the outline, the independent reviewer's rough solve puts it inside within about 1 m. It exists and is **not modelled**.
- The NE skylight strip is about 1.3 times longer in the Arena view (about 22 m instead of 17 m), mainly towards the NE. The opening belongs to `interior.json`.
- The steps at the undercroft and the SE entrance follow from the flat site; the tour shows nearly level ground there.
- The site is flat in the model; the real ground rises towards the NE.
- Glass reflections, internal blinds and the dark reveal lines are not modelled.

## Self-check (asserts, run on every build)
- Ids are unique. Every mesh is closed (each edge used once per direction) with positive volume.
- `glass_clear` occurs only with role `glazing`, and glazing uses nothing else. Every `IfcShadingDevice` is opaque.
- No glazing vertex or triangle centre lies inside a shading body.
- Every hosted element names an existing wall. No glass vertex is embedded in its host. Closed units lie within the host's plan strip and height range.

- Mesh and prism bounding boxes agree within 1 cm, and walls do not overlap at corners (limit 50 cm2). The earlier version failed both: the far-end mitre was skipped on 12 of 13 edges.
- Every source id exists in `source_register.json`.
- Ground slabs and paving reach grade, and upper slabs touch a wall.
- Roof items lie inside the parapet and clear of the skylight openings.

Not checked here: a full clash test with the interior model, and IFC export.

`meta.facades` holds, per edge: azimuth, length, wall area, glazed opening and glass area per storey, ribbon stations, and shading projections with heights.
