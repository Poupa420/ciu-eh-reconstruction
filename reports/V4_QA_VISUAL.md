# V4 visual QA: renders against the evidence images

Independent review; the reviewer built none of V4. First round 2026-12-23, recheck 2026-12-24. No project file other than this one was changed.

**Overall, published renders (rebuild of 2026-12-24, 01:52-01:59): PASS for recognisability, all four facades, shading and materials; PARTIAL for the roof and for ground-floor detail.** The 17 FAIL findings of the first round are fixed or reduced to the open items listed here. Nothing visual blocks publishing.

## Recheck of the final renders

This section describes the published state (`exterior.json` 1940af2f, `interior.json` 5fed46ce) and replaces every verdict below. History: the first round found 17 FAILs; the first recheck closed 13 and found a floating slab at the NE end; this last recheck covers the open items and the new parts.

**How.** All 13 renders were viewed, with crops at full resolution where an item was open. 30 low-resolution views were rendered from the rebuilt `EH_VisualTwin_V4.blend` (not saved) and compared with photo 1, the two drone views and the tour. Heights and gaps were read from the JSON files. Items closed in the first recheck were not all measured again.

### Front camera
The .blend holds the solved camera, and my own render through it registers on the published front view with 0 px offset. Residual on the 39 points: **3.7 px rms, 2.5 median, 9.3 max** (first round: 15.0 and 34.9). Many of these points also supplied model heights, so this shows consistency, not independent accuracy.

### Verdicts

| Question | Verdict | Remark |
|---|---|---|
| 1. Recognisable | **PASS** | Close overlay with photo 1 |
| 2. SE | **PASS** | Wall after v3 points to x = 916, photo edges about 904-917. Movement joint and roof-edge step not modelled (stated) |
| 2. SW | **PASS** | Courses, reveals, panes, lettering and foot of the cladding match |
| 2. NW | **PASS** for what is visible | Length of the solid ground-floor stretch is not verifiable |
| 2. NE | **PASS** | Glazed tip as in tour 13a; paving now has a base |
| 3. Shading, glass, sashes | **PASS** | Opaque ledges, real window sashes, two separate west slots |
| 4. Roof | **PARTIAL** | Colour, three risers and skylights supported; one raised plane missing |
| 6-7. Ground-floor interior | **PARTIAL** | Geometry follows the tour; no furniture, boards or signs; door positions solved, not observed |
| 8. Materials | **PASS**, low items open | See below |

### Items of this recheck

| Item | Status | What is seen now |
|---|---|---|
| NE paving `EX-PAVE-NE` | FIXED | Solid from z = 0.00 to 0.50, no gap |
| NE steps `EX-STEP-NE-0..2` | Acceptable | Three risers to the lawn, no path leads to them. No image shows steps here; label ESTIMATED says so |
| Porch cheek walls `EX-STEP-SW-CHEEK-0..2` | IMPROVED | Three low capped walls stepping down, the form seen in photo 1. Much lower than in the photo, because the model site is flat; label INFERRED says so |
| Loggia floors and edges | FIXED | White soffit and edge. A small olive smudge remains below the L2 loggia in `V4_exterior_right` (L) |
| Lettering | FIXED | Within about 0.1 m of the photo at both ends; strokes still slightly heavy |
| Notch at the cladding foot | FIXED | Continuous lower edge |
| NE skylight length | FIXED | 21.9 m long; its NE tip falls on the end of the white strip in the Arena view |
| Balustrade along the west wall | FIXED | No run left along the wall at L1 or L2; view 10b shows a plain wall |
| Saw-toothed shadows | FIXED | Soft, straight edges at 4K |
| Line across the lawn | FIXED | Gone in the rear and left views |
| Cladding colour | FIXED | (127,145,162), photo (130,144,157) on the same band |
| SE glass | IMPROVED, L | (163,168,169), photo (183,198,207): still greyer. Open sashes read blue |
| SW panes | OPEN, L | (96,108,116), photo (71,89,112): lighter than the photo |
| SE frames | IMPROVED, L | Softer grey, still a little heavier than in photo 1 |
| Floor speckle | FIXED | Fine grain; contrast close to the tour (6.1 against 5.1 grey levels) |

### Roof: the three-riser claim
- **Three risers: confirmed.** The Arena view shows six dark segments. They pair into three straight lines, each interrupted by equipment. My first-round "at least four riser lines" counted segments and was wrong.
- **Raised plane in start12: the reason for leaving it out is weak.** My own rough camera puts four of its five corners inside the outline and one about 1 m outside, near the bulge at vertex 11 on the NW half. That is less than the stated +-4 m. The camera solution is poorly constrained, so it cannot place the plane well either. The plane exists in the image, with a pale upstand. Leaving it out is acceptable because it is listed as not modelled, but "its position is uncertain" is the better reason.

### Open items, ranked
1. Raised roof plane with pale upstand on the NW half, not modelled. **M**
2. Flat site: porch walls too low, steps at the SE and NE ends that the tour does not show. **M**, stated
3. No furniture, notice boards or signs inside. **L**
4. Glass greyer than the photo on the SE, SW panes too light. **L**
5. Movement joint and roof-edge step on the SE; NE sign drawn as a black bar; roof equipment a few metres off (within the stated 4 m); olive smudge. **L**

**Publishing: yes, from the visual side**, as long as the "not a survey" stamp and the evidence labels stay. The web viewer and the exported IFC and GLB files were not visually checked. A limited text search of the rebuilt IFC, GLB, data, script and report files found no personal name or private path.

---

# First-round review (2026-12-23, superseded renders)

**Overall in the first round: PARTIAL.** The building is recognisable and the main massing is right. Several clearly visible things contradict the evidence, and some of them carry an evidence label or report claim that hides it.

**How it was checked.** The 13 final renders were compared with CIU photos 1 and 2, the SDG7 crops, the Arena and start12 drone views, the 2008 aerial, the tour views and plan, and the corridor walk photos. Seventeen extra low-resolution views were rendered from `EH_VisualTwin_V4.blend`: photo 1 with the reported camera, the Arena drone camera (solved here from 8 roof and ground corners, about 5-45 px residual in a 2000 px image), four exterior views and eleven tour-like interior views. Interior cameras were placed by eye, so those comparisons support content, not dimensions. Colour values are medians of image patches; they depend on exposure and white balance.

Severity: **H** changes how the building reads, **M** visible in a normal view, **L** detail.

## 1. Is it recognisably the EH building?

**PASS.** With the correct photo-1 camera the bands, stepped windows, lettering zone, porch, first kink and ledge lines of model and photo overlay closely. The kinked plan, the three-storey ribbon, the NE loggias and the undercroft match the drone views.

**But the published front render does not use the reported camera (H, render only).** `blender_v4.py` has a default `EH_PHOTO1` camera that differs from what `exterior.py --photo` returns today.

| Camera | Eye height | RMS on the 39 points | Max |
|---|---|---|---|
| Reported (`exterior.py --photo`, rerun) | 0.76 m | 3.7 px | 9.2 px |
| Used for `V4_exterior_front.png` and stored in the .blend | 0.29 m | **15.0 px** | **34.9 px** |

In the published image the red sign is about 38 px off its place in the 900 px photo. With the reported camera it lands on the photo board.

## 2. Facades

### SE
| Item | Evidence | Model | Verdict |
|---|---|---|---|
| Tiers per storey | 2: tall fixed panes over low sashes (photo 1, SDG7) | 2 | PASS |
| Ledges per storey | Slab-edge ledge, transom shelf, sill ledge, plus roof eave | Same | PASS |
| Porch corner, lintel, solid back wall, wall device | Photo 1 | Same; device is blue-grey, photo shows black | PASS (L) |
| Kink v2 | Photo 1 | Overlays within a few px | PASS |
| **Corner v3 and the wall after it** | Photo 1: beyond the last pane the eave and ledge edges run down to the **right** | They turn back to the **left**, with dark undersides and the far wing showing behind. Vanishing point of E03 is x = 866; the photo edges point to about 904-917, i.e. E03 is turned roughly 2-4 degrees too far | **FAIL, M** |
| Movement joint in fascia and spandrels of E02; step in the roof edge near v3 | Photo 1 | Missing | PARTIAL, L |
| Entrance bay | start12 and 2008 aerial: dark recess, white posts, tall narrow frames at its SW part only | Recess, 2 posts, evenly divided screen over the whole width | PARTIAL, M |
| Bay posts | Read as flat white posts; tour columns are square | Slender **round** columns (`EX-COL-SE-0/1`): section not supported | PARTIAL, L |
| Bay threshold | Tour 06 looks out over a nearly level terrace | Landing 0.5 m above the lawn, **no step, ramp or path to the main door** | **FAIL, M** |
| Porch steps | Low capped cheek walls and terraces stepping with falling ground | Plain tiled block with 2 steps on flat ground | PARTIAL, M |

### SW end
| Item | Evidence (photo 1) | Model | Verdict |
|---|---|---|---|
| Bands, white fields, window positions, projecting L0 frame | 3 grey bands, 3 white fields, L2 slot, L1 wide and low, L0 step | Same | PASS |
| **Panel joints** | Long horizontal courses, about 9 in the left zone; only a few faint vertical joints | 4 horizontal lines in the left zone; about 10 vertical joints in **every** band. The pattern reads as tall panels instead of long courses | **FAIL, H** |
| **Mullions** | The L1 wide pane and the L0 pane read as undivided dark glass | 3 to 7 light divisions | **FAIL, M** |
| Grey return reveals at the left end of the white fields | Deep, clearly visible at L0, L1 and L2 | Shallow at L1 and L2, absent at L0, where glass meets render directly | FAIL, M |
| Lettering | Light, thin sans | Heavy bold, slightly low | PARTIAL, L |
| Small dark notch at the foot of the cladding, about station 9.9 m | Not in the photo | Gap between `EX-CLAD-SW-LEFT-L0` and `EX-CLAD-SW-FRAME-L0` | Artefact, L |

### NW
- Two tiers per storey, light spandrels, deep roof fascia, concave and convex kinks: **PASS** (SDG7, Arena).
- Solid ground-floor stretch: glazing, then solid wall that continues around the kink: **PASS for existence and start**. Its end is outside the SDG7 frame and behind trees in the Arena view, so the 23 m length is **not verifiable**.
- A thin projecting line at the foot of the first-floor spandrel, running over the solid wall (SDG7): missing. **L**
- Glass: photos show pale panes, many with blinds; the model shows a continuous dark teal strip. **FAIL, M**

### NE end
- Solid wall, two stacked loggias with one door each, projecting boxes, piers and lettering strip: **PASS** against the Arena view.
- **Ground floor behind the undercroft: FAIL, H.** Tour view 13a shows the corridor ending in a **V-shaped, full-height glazed tip**, glazed on both sides, with a glazed door and overlight. The model has a flat solid wall with one double door. `EX-WALL-L0-UNDERCROFT` and the door are labelled ESTIMATED, "existence assumed", although the tour shows what is there.

## 3. Shading, glass and sashes

- **Opaque shading: PASS.** Ledges, shelves, sills and eaves are opaque in every render, as in photo 1 and SDG7. No shading element is glass.
- **Tilted panes are window sashes: PASS.** Photo 1 and SDG7 show frames hinged at the top, side stays, and dark gaps at the open edge. V3's "louvers" were wrong.
- Which sashes are open is random and labelled ILLUSTRATIVE. In photo 1 nearly the whole first run at L1 is open; the model opens fewer.
- **Glass that should not be see-through:** from inside (tour 10a, 10b) the long L0 slot in the SW wall is **two separate openings with solid wall between them**, then a separate large window by the stair. The model has one continuous clear ribbon. **FAIL, M.** The dark strip seen outside must therefore partly cover wall.
- **Solid that should be glass:** the SW entrance (section 6-7) and the NE tip.

## 4. Roof

| Item | Evidence | Model | Verdict |
|---|---|---|---|
| Colour | Arena patches (221,207,191) and (188,172,153); start12 raised plane (185,169,166), while white edges in that image are bluish. Brown-beige in both | `roof_membrane` 9A9B9C, renders (175,181,188): blue-grey | **FAIL, H** (suspicion confirmed) |
| **Levels** | Arena: at least four dark riser lines across the roof. start12: a large raised plane with a pale upstand | One flat plane | **FAIL, H** |
| Parapet | Low, white, with regular small dark items on the SE side | Low, white; items present, grey and a little sparser | PASS |
| Equipment | Two clusters on the spine | Two clusters, a few metres off, within the stated 4 m; plain boxes | PARTIAL, L |
| Raised strips / skylights | White kerbed strips, about 1.4 times longer than modelled in the Arena view. Tour views show V-shaped, closely ribbed skylight ends above the voids | Three lozenges with sparse bars | PARTIAL, M |

The report calls the roof a "flat brownish membrane". The model is not brown and the evidence is not flat.

## 6-7. Ground-floor interior

| Item | Tour evidence | Model | Verdict |
|---|---|---|---|
| Corridor shape | Chain of lozenges with narrow throats | Same | PASS |
| Voids | Nested lozenges, smaller upward, continuous white face | Shape right. **A grey terrazzo band runs along every void face, the seating edge and stair walls**: the bare edge of `INT-L1-SLAB-0` and `INT-L2-SLAB-0` | **FAIL, H** |
| Shadow gap | Black line set back from the void edge | Same | PASS |
| Dado height | About half the door height, near 1.0 m | 1.0 m | PASS |
| Dado and skirting extent | Also along the west wall and on both sides of SE3 | Missing there | FAIL, M |
| Doors: colour | White leaf and frame, closers, plates or levers, signs | White, plain | PASS; hardware missing (L) |
| Doors: position | Order visible | Order plausible; positions solved, not observed | PARTIAL |
| Balustrades | Solid white, timber cap | Same | PASS |
| **SW entrance** | View 10a: a **glazed multi-leaf screen** several metres wide beside the west wall | Solid wall with **one opaque leaf** | **FAIL, H** |
| Seating | Double height, square columns, very large panes, deep white band, clerestory; tables, chairs, servery | Double height and square columns present; small divided panes, thin band with terrazzo edge, no furniture | PARTIAL, M |
| Lift | Brushed steel, beyond the WC door | Right place and order; flat blue-grey panel | PARTIAL, L |
| WC, recess, fountain | View 07b | Present, right order | PASS |

**Stairs.** Six ground-floor stairs are **supported**. I saw each one: SE1 (06c), SE2 (09c), SE3 (13b), NW1 (13c, 13d), W1 (10b) and NW2 (walk photo 07 and the plan). W1 shows 10 risers, which agrees with the assumed count. The survey's four is not explained by any image; it may count only some stairs. That all six reach the second floor is **not** supported by any view.

**Under the stairs: FAIL, M.** Tour views 06c, 09c, 13b and 13d show a smooth white soffit and, below the landing, a closed wall with a small door. The model shows a dark stone soffit and an open space with a window and lawn behind it.

## 8. Materials

| Material | Evidence | Model | Verdict |
|---|---|---|---|
| White render, ledges | Warm white; soffits stay light | Bluish in shade, soffits near black | PARTIAL, H (lighting) |
| Grey-blue cladding | (126,144,166) | (141,157,175) | PASS for colour |
| Glass | Pale, reflective, blinds; photo L0 patch (183,198,207) | Darker blue-teal (129,150,161), room lights visible through it | FAIL, H |
| SE window frames | Dark and slender | Light steel-blue and thicker | FAIL, M |
| Floor | Mid-grey speckled terrazzo, warm | Pale blue-grey | PARTIAL, M |
| Dado | Barely darker than the wall, warm | Clearly darker block | PARTIAL, M |
| Skirting | Stone, close to the floor tone | Near black | PARTIAL, M |
| Stair treads, timber cap | Grey stone, honey timber | Similar | PASS |
| Stair soffit | White plaster | Stone | FAIL, M |
| Doors | White in the tour | White | PASS. Photo 2 shows timber doors, probably an earlier state |
| Lift door | Stainless steel | Blue-grey paint look | PARTIAL, L |
| Red sign | Dark red with white text | Brighter, blank | PASS (L) |
| Roof | Brown-beige | Blue-grey | FAIL, H |

## In the model, in no evidence
- Vertical cladding joints about every 2.75 m in every SW band.
- Mullions in the SW windows; regular 1.45 m division of the whole SE bay screen, with a transom.
- Single opaque leaf at the SW entrance; solid wall and double door at the NE tip.
- Round SE bay columns.
- Terrazzo band on the void faces; windows open below the stair landings.
- Lit ceiling panels visible through all upper windows.
- Upper-floor rooms, doors and stairs (correctly labelled ESTIMATED).

## In the evidence, not in the model
- Stepped roof levels with pale upstands; close skylight ribs.
- Glazed SW entrance screen; glazed NE corridor tip.
- Closets with small doors under the stairs; white stair soffits.
- Solid wall between the two west slots; dado and skirting on the west wall.
- Deep grey reveals on the SW end; horizontal cladding courses.
- Low cheek walls and terraces at the porch; sloping ground.
- Movement joints; NW spandrel line; blinds.
- Seating furniture and servery; notice boards, door hardware, signs, emergency lights, cameras, bins.

## Ten fixes, ranked by visual effect

| # | Fix | Elements |
|---|---|---|
| 1 | Neutral white balance, lighter soffits; paler reflective glass with some blinds; dark slim SE frames; room lights off | `EX-GLZ-*`, `EX-SASH-*`, `EX-FRAME-*`, `INT-*-LIGHT-*` |
| 2 | Brown-beige membrane, stepped roof planes with pale upstands, longer ribbed skylights | `EX-ROOF-MEMBRANE`, `EX-ROOF-SLAB`, `INT-RF-SKYKERB-0..2`, `INT-RF-SKYFRAME-0..2` |
| 3 | SW cladding: about 9 horizontal courses, remove most vertical joints; undivided dark panes; deep grey reveals; close the notch | `EX-CLAD-SW-BAND-L1/L2/RF`, `EX-CLAD-SW-LEFT-L0/L1/L2`, `EX-CLAD-SW-FRAME-L0`, `EX-SWFR-*`, `EX-SWGL-*` |
| 4 | Replace the porch side wall and leaf with the glazed multi-leaf screen | `EX-WALL-L0-PORCH-SIDE`, `EX-DOOR-SW-PORCH-FRAME/-LEAF`, `EX-DADO-PORCH-SIDE` |
| 5 | Cover the exposed slab edges with a white face | `INT-L1-SLAB-0`, `INT-L2-SLAB-0`; extend `INT-L0-FASCIA-0..2`, `INT-L1-BAL-0..2`, `INT-L1-BAL-Seating`, `INT-L1-BAL-Ledge` |
| 6 | Render the front view with the camera that `exterior.py --photo` returns | none: default `EH_PHOTO1` in `blender_v4.py` |
| 7 | Glazed V-shaped corridor tip | `EX-WALL-L0-UNDERCROFT`, `EX-DOOR-NE-FRAME/-GLASS/-LEAF`, `EX-PAVE-NE`, `INT-L0-SPACE-Corridor` |
| 8 | White stair soffits, closed wall and small door under each landing seen | `INT-L0-STAIR-{SE1,SE2,SE3,NW1,NW2}-F2`, `-LAND` |
| 9 | SE entrance: level access or steps, large panes, deep white band, square posts; add seating furniture | `EX-LANDING-SE`, `EX-BAY-FRAME-A/B`, `EX-BAY-GLASS-A/B`, `EX-COL-SE-0/1`, `INT-L0-SPACE-Seating` |
| 10 | West wall: two slots with solid wall between; dado and skirting; warmer floor, softer dado, grey skirting. Recheck the direction of edge E03 | `EX-SWGL-L0-STEP`, `EX-WALL-L0-E00`, `INT-L0-DADO-Corridor`, `INT-L0-SKIRT-Corridor`, `INT-L0-SLAB-0`; `EX-*-E03*` |

## Where the V4 reports overclaim

1. **Front render.** The code comment says the render uses the camera solved by `exterior.py --photo`. It does not: 15.0 px instead of 3.7 px. The reported 3.7 px, and "matches the photo board corners within 1 px", describe a view that was not published. The 3.7 px is also a consistency test on points that supplied many of the heights, as the report itself says.
2. **"Reproduces the composition ... kink".** True for v2. The wall after v3 visibly runs the wrong way in the same photo.
3. **Cladding: "horizontal joints read in photo 1".** Fewer than half of the visible courses are modelled, and the dominant vertical pattern is estimated, yet the elements are IMAGE-DERIVED.
4. **Roof: "flat brownish membrane", IMAGE-DERIVED.** Neither flat in the evidence nor brown in the model.
5. **`alu_frame` for "dark slender frames".** The audit names the evidence correctly, then assigns a light material.
6. **SW porch door, IMAGE-DERIVED, "confirmed by the registered tour-plan door".** The tour confirms an opening there, not a single opaque leaf in a solid wall.
7. **NE exit.** The interior report lists view 13 as "glazed exit"; the model still has a solid wall marked "existence assumed".
8. **Stairs.** Balustrade, cap and landing are IMAGE-DERIVED, but the closed space under the landing, seen in the same views, is not modelled or listed as a mismatch.
9. **Doors.** 27 ground-floor doors are IMAGE-DERIVED with one shared sentence. Their positions are solved, and the report itself says several room numbers are inferred.
10. **"Known mismatches"** in the exterior report omits items 2, 3, 4 and 6.

The interior report under-claims once: it says the skylights' plan shape is not supported. Tour views 04c, 04d and 14b show the V-shaped, ribbed end of the skylight, so the lozenge form has direct support; only its size is open.

## Limits of this review
- Drone images are heavily enlarged. Roof steps are certain in number of visible lines, not in height or exact position.
- The E03 angle comes from two short edges near the photo border.
- Not checked: dimensions on site, the IFC and GLB exports, the web viewer, and anything on the first and second floors beyond what photo 2 and the upward tour views show.
