# V4 interior: what is measured, what is assumed

Built by `scripts/v4/interior.py`, output `data/processed/v4/interior.json`. Inputs of this run: levels version 2 (floors 0.50 / 4.36 / 8.22 m, roof slab top 12.08 m), tour registration version 2, footprint version 4, and the exterior built on it.

**Short version:** the ground-floor corridor, five of six stair bays, EH111 and EH114 are traced from the virtual tour plan. The order of the ground-floor rooms was seen; most of their side walls are solved. **The layout of the first and second floors is an estimate.**

## Correction round

- The earlier tour alignment was turned by about 1.7 degrees. With version 2 the corridor/porch overlap falls from 14.1 to **2.2 m2**, near (-40.7, -38.7) (1.3 m2 before the west wall was made thicker). The corridor follows its traced end up to the exterior walls.
- Stair SE1 now uses the traced side walls of the tour polygon, the same line on which the exterior bay ends.
- Published area is now only a weak hint. Room width comes mainly from two scanned classrooms.

## Visual and technical QA round

| Finding | Change | Class |
|---|---|---|
| Grey slab edges at voids, seating and stairs | void walls run white from the ceiling below to the balustrade top; other hole edges have a white facing | L1 voids IMAGE-DERIVED, L1 other edges INFERRED, L2 ESTIMATED |
| Stone undersides of stairs | smooth white soffits under flights and landings | as the stair |
| Open space under the mid landings | closed wall with a small door (views 06c, 09c, 13b, 13d) | SE1, SE2, SE3, NW1 IMAGE-DERIVED; NW2, W1 INFERRED |
| Dado and skirting missing on the west wall and beside SE3 | added, stone-grey skirting; the dado follows the lower flight at SE2, SE3, NW1, NW2 | IMAGE-DERIVED |
| North-east end | floor, ceiling and space run into the glazed tip of the exterior model | tip shape from the exterior |
| Seating | deep white band, white counter at the south-west end (view 06); loose tables and chairs are left out | INFERRED, counter place about 1.5 m |
| Skylight ribs | close cross ribs (0.30 m, estimated) up to the pointed ends | INFERRED |
| Bare door leaves | closer and lever or push plate on the 27 ground-floor room doors seen, number plate where one was seen | INFERRED, hinge side assumed |
| Lift doors on a closed wall | wall opening cut on each storey, brushed steel leaf | L0 IMAGE-DERIVED, above ESTIMATED |
| Classes too strong | stair W1 space, seating and recess are INFERRED (limits set here, not traced); stairs NW2 and W1 INFERRED; doors with a solved position INFERRED; all stairs above L0 and the lift above L0 ESTIMATED | |
| Sources, outlines | every source id must be in the register; spikes removed; mesh and prism boxes agree within 1 cm | asserted at each run |
| Balustrade along the west wall | removed on both storeys; the L2 void now reaches the wall, which is plain, as in the tour | L1 IMAGE-DERIVED, L2 ESTIMATED |
| Bare floor edge at the loggias | white face up to the exterior loggia floor, L1 and L2 | ESTIMATED |
| North-east skylight too short | roof opening, shaft and skylight lengthened to 21.9 m, tip at (34.0, 25.8). The L2 floor void stays 15.5 m, so the voids still get smaller upward | ESTIMATED, about 4 m |
| West-end rooms upstairs reached through another room | L1-U10 and L2-U10 now have a door to the corridor. EH122 not: see Conflicts | ESTIMATED |

Not modelled: notice boards, camera and projector boxes, bins, signs other than number plates.

## Areas

| m2 | L0 | L1 | L2 |
|---|---|---|---|
| Corridor (voids and their balustrades taken out) | 708.2 | 561.2 | 629.6 |
| Stairs | 191.6 | 191.4 | 191.4 |
| Lobby, seating, recess, lift, ledge | 145.2 | 44.5 | 8.1 |
| **Unconditioned, with stairs** | **1045.0** | **797.1** | **829.1** |
| **Unconditioned, without stairs** | **853.4** | **605.7** | **637.7** |
| Conditioned (rooms, WCs) | 1413.7 | 1581.8 | 1719.1 |
| Listed rooms, model / published | 831.8 / 897.6 (17 rooms) | 809.1 / 883.6 (16) | 1089.3 / 1068.4 (12) |
| Conditioned space without a published number | 581.9 | 772.7 | 629.8 |
| Void openings, SW to NE | - | 36.5, 50.4, 44.3 | 21.3, 24.9, 20.9 |

- Corridor trace in the tour plan: 689.8 m2. The model cuts 2.2 m2 of it at the porch and west walls and adds 21.0 m2 between the trace and the west facade and in the north-east tip.
- "Corridor unconditioned, everything else conditioned" is the team survey. That stairs, lobby and seating are also unconditioned is INFERRED: they are open to the corridor, with no doors seen. WCs are counted as conditioned.
- Upstairs figures depend on an estimated layout and estimated void sizes. Do not use them as measured inputs.

## Room size: scan, model and published list

| Standard classroom | Width (m) | Depth (m) | Side wall to window wall | Net area (m2) |
|---|---|---|---|---|
| Two scanned classrooms (ESTIMATED) | 4.96 | 7.35 | about 80 deg | about 37 |
| Model, 26 rooms, mean (range) | 5.35 (4.81-6.43) | 7.91 (6.53-9.15) | 79.7 (77.9-84.9) | 42.9 (33.4-51.7) |
| Published list | - | - | - | 49.1 |

- **Supporting evidence, not used to set the plan:** the side-wall direction is traced in the tour and gives about 80 degrees, the same as the scan.
- Between stair SE2 and the seating area four doors were seen. Four equal rooms there come out 5.1 m wide, close to the scanned width. Three rooms of 49.1 m2 would leave only about 3.4 m of width for the fourth.
- **The published 49.1 m2 is not reproduced by the scan or by the plan.** The reason is unknown. It is not known which rooms were scanned.

How the solver weighs evidence: scanned width +-0.35 m for standard rooms and for rooms whose door was seen, published area +-1.3 m of width. Spare width is shared in the same proportion. Depth is not solved: it is the distance from the traced corridor to the facade.

## Model minus published area (m2)

| Storey | Rooms |
|---|---|
| L0 | EH101 -15.7, 102 -10.7, 103 -10.0, 104 -6.5, 105 -5.3, 106 -4.1, **107 +24.6**, 110 -4.9, 111 -7.1, 114 -1.9, 116 -12.7, 117 -4.2, 118 -5.8, 119 -5.2, 120 -10.6, 121 +9.8, 122 +4.5 |
| L1 | EH201 -6.4, 202 +1.5, 203 +2.6, 204 -7.6, 205 -6.5, 206 -5.3, 207 -9.5, 208 -9.5, 210 +1.7, 211 -7.1, 220 -3.0, 221 -5.8, 222 -5.2, 223 -5.8, 224 -4.9, 225 -3.7 |
| L2 | EH301 +9.4, 308 -0.2, 309 +1.8, 310 -7.1, 311 +6.1, 312 -1.6, **313 +18.0**, **314 +13.0**, 316 +1.2, 317 -10.9, 325 -10.1, 326 +1.3 |

- All 45 listed rooms: 2730.2 m2 in the model, 2849.6 m2 published (-4 %).
- EH107 takes the spare width between stair SE1 and EH108. A further room may exist there; no door for it was seen.
- EH111 and EH114 are the only listed rooms with traced positions.

**Not placed:** AMFI4 (353.7 m2, storey unconfirmed). No single upper-floor zone holds it along with the listed rooms.

**Without a published area:** EH108, EH109 and EH115 (door signs seen), Amphi 3 (275 m2, position from the team sketch), two WC areas, and spaces named `L0-U..`, `L1-U..`, `L2-U..`. The U names are ours, not room numbers.

## Evidence by storey

**Ground floor**

| Item | Class |
|---|---|
| Corridor outline, five stair bays, lobby, EH111, EH114 | IMAGE-DERIVED, about 0.3 m |
| Stair W1 (seen in view 10b), seating, recess: seen, limits set here | INFERRED |
| Order of doors along both corridor walls; signs read: 104, 106, 108, 109, 111, 114, 115 (101 and 102 partly) | order IMAGE-DERIVED; exact place only for seven traced doors, otherwise INFERRED |
| Solid white band at the first-floor ledge over the seating glazing (view 06), read as the upstand at the slab edge | INFERRED |
| Side walls between other rooms | INFERRED, about 1.5-2 m |
| EH105, 107, 110, 103, 116-122 numbers | INFERRED from number order; signs missing or unreadable |
| Corridor ceiling 2.72 m, classroom ceiling 3.44 m | scan, plus or minus about 0.05 m |
| Three voids, shadow gap, nesting of the openings | IMAGE-DERIVED, offsets plus or minus 0.4 m |
| Seating area is double height | IMAGE-DERIVED from height ratios in the tour |
| Door 0.98 x 2.15 m over the frame, dado 1.00 m | scan |
| Partition thickness 0.15 m, slab 0.30 m, light count | ESTIMATED |

**First and second floors**

- Photo 2 and the upward tour views show: solid white balustrades, voids that get smaller upward, a skylight with cross ribs, the dropped ceiling with a dark gap.
- Assumed: the corridor keeps its ground-floor outline, all six stairs reach the second floor, room order follows the numbers in the same ring as below, every door position, the size of the second-floor voids, and the plan size of the skylights.
- V3's straight 3.6 m corridor with one light well is replaced.

## Stairs

Six stairs were seen on the ground floor. The team survey says four. Both are recorded; the model has six.

| Stair | Lower flight | Seen in view |
|---|---|---|
| SE1 | 10 risers | 06c |
| SE2 | 10 | 09c |
| SE3 (narrow, beside EH111) | 10 | 13b |
| NW1 | 11 | 13c, 13d |
| W1 | 10, read at a distance | 10b |
| NW2 | 10 assumed | seen, not counted |

The model uses 22 risers of 0.1755 m per storey, going 0.30 m. **The return flights were not visible**, so 22 is a fit to the adopted storey height, not a count. No view shows a flight above the first floor: those are ESTIMATED. The last riser of each flight is the edge of the landing or slab.

## Conflicts still open

1. **Porch.** 2.2 m2 of the traced corridor falls in the porch side wall and the west wall. It is cut there, so nothing overlaps. This is within the tolerance of the trace.
2. **EH122 (L0)** is reached only through EH121. Its only wall on the corridor is about 1 m beside stair W1. A door there, or a wider front, would contradict tour view 10b, which shows a plain wall with notice boards next to the stair; a door into the stair bay would open into the flight. The real west end is probably divided differently.
3. **Skylights.** Now built here, with openings cut in the roof slab. Kerb height 0.35 m and white finish come from the exterior evidence. The strips seen from the air are 1.6 m wide with centres 5.4-6.4 m from the voids (stated uncertainty 4 m); the model puts lozenge-shaped skylights over the voids. The length of the north-east strip was read twice from the air, 15 m and about 22 m; the model uses the later reading. **The pointed, closely ribbed ends are seen from below (views 04c, 04d, 14b); the size is not known.**
4. **EH118.** The door placed there carries a staff-room sign, while the room list gives 49.1 m2 under EH118. The number may belong to another door.
5. **Stair SE3 (L0), closed.** It now ends at the moved undercroft wall: 22 m2 against 21 m2 for the traced bay.

## Tour viewpoints

Ground floor only. Screenshots stay in the private input folder.

| View | Where, direction | Shows |
|---|---|---|
| 01 | in EH114 | door to corridor, second closed door on the EH115 side, split AC, louvre light |
| 04 | EH114 door, SE and SW | EH111 door and sign, nested voids, ribbed skylight |
| 05 | SW end of the upper lozenge | signs EH108 and EH109, framed door near SE1, NW lobby with column |
| 06 | at SE1 | stair, seating, square columns, tall glazing with clerestory |
| 07 | lower lozenge, SW | sign EH106, WC door, lift door, recess, drinking fountain |
| 08 | near SE2 | sign EH104, staff-room sign on the NW side |
| 09 | at SE2 | stair, NW wall doors |
| 10 | entrance wedge | signs near EH101 and EH102, glazed doors, void to the west wall, stair W1 |
| 11 | outside, west | exterior only |
| 12 | NE corridor | three office doors on the NW wall |
| 13 | NE tip and upper NW | glazed exit, narrow stair SE3, stair NW1, sign EH115 |
| 14 | lobby | framed door, passage to the NW, column, door at the back |

Views 02 and 03 only returned the plan. No first- or second-floor viewpoint was visited.

## Checks run

- Built-in assertions, all passing: unique ids; every mesh closed with outward normals; no overlapping spaces; spaces inside the footprint and the exterior walls; every room has a door and a route to the corridor; every stair joins L0-L1-L2; voids nest; floor slabs are open at voids and stairs.
- The tour affine and the traced polygons must agree within 1 cm at a common corner, or the script stops.
- Rerun with a taller test storey (4.30 / 4.15 m), written to a scratch file: passes, stairs become 25 and 24 risers.
- Plans of all storeys and four vertical sections checked by eye.
- **Solid clash test against `exterior.json`:** 3D overlap volume for all 864,688 element pairs, by horizontal slicing. Threshold 0.02 m3.

| Pair found | Volume (m3) | Verdict |
|---|---|---|
| L0 floor slab and porch side wall | 0.117 | defect, fixed: corridor cut at the wall |
| L0 floor slab and west wall E00 | 0.115 | defect, fixed: same cut |
| L0 corridor ceiling and porch side wall | 0.023 | defect, fixed: same cut |
| Longer NE skylight shaft and kerb with the roof slab and membrane | 0.787, 0.105 | not a design clash: the roof hole is cut from `interior.json` when the exterior is rebuilt |
| **After that rebuild (tested on a scratch copy)** | **none above 0.02, none above 0.002** | |

- Interior against itself: three overlaps of 0.04-0.06 m3, all intended contact (columns into the slab edge or beam).
- Stair SE1 against the bay: no overlap left.
- Door swing: a full leaf swing to either side of every hinged door is clear of voids, stair holes, flights, columns and balustrades. EH122 failed at first and was moved.
- Upper-floor edges: every edge of a void, stair hole or the seating opening has a balustrade, wall, facade or flight. The first-floor ledge over the seating glazing had none; one was added. With that balustrade removed the check fails, as it should.
- Open fronts of stairs, lobby, seating and recess: no wall, dado or skirting crosses them. Dado strips across stairs NW2 and W1 were found in a test render and fixed; the check fails on the old version.
- Without the tip polygon in `exterior.json` the script falls back to a straight corridor end and still passes.
- Test renders of voids, skylight, stairs, seating, both corridor ends, doors and lift compared by eye with the tour views.
- **Not run here:** IFC export, final renders, and any check on site.

`interior.py` reads the indoor outline from `exterior.json`. A plain rerun needs no manual change; if the exterior is older than the footprint it says so in `meta.warnings`.
