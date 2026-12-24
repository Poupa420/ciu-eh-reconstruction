# V4 scan metrology

Dimensions measured in two phone LiDAR walk-throughs. Data: `data/processed/v4/scan_metrology.json` (frame numbers per row). Code: `scripts/v4/scan_metrology.py`.

- **Scan A** (`scan_A_115440`, 148 key frames): one classroom.
- **Scan B** (`scan_B_114526`, 226 key frames): entrance hall, corridor, a second classroom.
- **Room numbers are unidentified in both scans.** Nothing in this report assigns a room number.

## Results

Value = median over frames. `sd` = spread between frames. `u` = spread plus systematic part (focal length 0.7 %, assumed LiDAR range scale 1 %).

| id | quantity | value (m) | sd | n | u | class |
|---|---|---|---|---|---|---|
| `ceil_room_A` | classroom clear height floor to ceiling | 3.480 | 0.031 | 3 | 0.052 | VERIFIED |
| `ceil_room_B` | classroom clear height floor to ceiling | 3.441 | 0.026 | 7 | 0.049 | VERIFIED |
| `ceil_hall_B` | entrance hall clear height under the lower ceiling | 2.731 | 0.008 | 8 | 0.034 | VERIFIED |
| `ceil_corridor_B` | corridor clear height | 2.716 | 0.010 | 25 | 0.034 | VERIFIED |
| `void_rise_B` | void ceiling above the lower hall ceiling | 3.855 | 0.014 | 4 | 0.048 | VERIFIED |
| `void_top_B` | void ceiling above the hall floor | 6.586 | 0.014 | 4 | 0.080 | INFERRED |
| `win_sill_A` | window sill: top of parapet / underside of sill slab edge above floor | 1.039 | 0.022 | 16 | 0.026 | VERIFIED |
| `win_transom_bottom_A` | thick transom, bottom above floor | 1.981 | 0.033 | 10 | 0.040 | VERIFIED |
| `win_transom_top_A` | thick transom, top above floor | 2.237 | 0.029 | 8 | 0.040 | VERIFIED |
| `win_head_A` | top of upper glazing above floor | 3.421 | 0.014 | 3 | 0.044 | VERIFIED |
| `win_depth_A` | sill depth, parapet face to window frame face | 0.323 | 0.024 | 7 | 0.025 | VERIFIED |
| `win_sill_B` | window sill: top of parapet / underside of sill slab edge above floor | 0.974 | 0.030 | 12 | 0.032 | VERIFIED |
| `win_transom_bottom_B` | thick transom, bottom above floor | 2.015 | 0.027 | 11 | 0.036 | VERIFIED |
| `win_transom_top_B` | thick transom, top above floor | 2.149 | 0.032 | 11 | 0.041 | VERIFIED |
| `win_head_B` | top of upper glazing above floor | 3.283 | 0.045 | 8 | 0.060 | VERIFIED |
| `win_depth_B` | sill depth, parapet face to window frame face | 0.380 | 0.056 | 11 | 0.056 | ESTIMATED |
| `pane_lower_side_B` | lower tier, side pane, room wall to mullion centre | 1.505 | 0.077 | 3 | 0.079 | ESTIMATED |
| `pane_lower_middle_B` | lower tier, middle pane, mullion centre to centre | 1.980 | 0.021 | 3 | 0.032 | VERIFIED |
| `door_height_B` | corridor/classroom door, top of frame above floor | 2.150 | 0.014 | 7 | 0.029 | VERIFIED |
| `door_frame_width_B` | corridor door, over the frame | 0.975 | 0.022 | 4 | 0.025 | VERIFIED |
| `door_leaf_width_B` | corridor door, between frame faces | 0.836 | 0.027 | 4 | 0.028 | ESTIMATED |
| `dado_height_B` | corridor painted dado, top above floor | 1.000 | 0.000 | 3 | 0.012 | VERIFIED |
| `pane_lower_side_A` | lower tier, side pane, room wall to mullion centre (two of these) | 1.633 | 0.063 | 8 | 0.066 | ESTIMATED |
| `pane_lower_middle_A` | lower tier, middle pane, mullion centre to centre | 1.920 | 0.039 | 3 | 0.045 | ESTIMATED |
| `pane_upper_A` | upper tier, pane, room wall to mullion centre (two equal panes, mullion centred) | 2.595 | 0.118 | 4 | 0.122 | ESTIMATED |
| `mullion_width_A` | mullion face width | 0.092 | 0.003 | 4 | 0.003 | ESTIMATED |
| `room_depth_A_chain` | classroom depth, parapet face to door wall, perpendicular | 7.358 | - | 1 | 0.150 | ESTIMATED |
| `room_depth_A_optical` | classroom depth, same | 7.236 | 0.123 | 4 | 0.151 | ESTIMATED |
| `room_depth_B_chain` | classroom depth, parapet face to door wall, perpendicular | 7.401 | - | 1 | 0.300 | ESTIMATED |
| `room_width_A` | classroom width between side walls, perpendicular | 5.022 | 0.153 | 3 | 0.165 | ESTIMATED |
| `room_width_B` | classroom width between side walls, perpendicular | 4.893 | 0.030 | 2 | 0.066 | ESTIMATED |

## What decides the storey height

- Both classrooms are about 3.45 m clear, so a 3.45 m floor-to-floor height is impossible in these rooms.
- The hall void ceiling is 3.855 m above the lower hall ceiling (4 frames). This equals the storey height **only if** both ceilings hang the same distance below their slabs. The rise is VERIFIED; reading it as the storey height is INFERRED.
- No frame shows two floors, so floor-to-floor was not measured directly.
- The upper ceiling was seen at 4.3-4.6 m range, close to the 5 m sensor limit.

## Which storey

- **Scan B: ground storey.** It starts inside the glazed entrance doors, and no stair or level change appears in the frames up to the classroom. The pose chain breaks in weak frames on the way, so this rests on looking at the frames, not on a continuous height track.
- **Scan A: ground storey, INFERRED.** Through the window, tree and road bases lie only about 1.5-4.5 deg below the camera horizon. From one storey up, that would put them roughly 75-220 m away, too far for the size at which the trees appear. This assumes level ground outside.

## Rooms are not rectangular

Side walls meet the window wall at about 80 deg, not 90 deg, in both classrooms and at the hall void. Angles come from two wall planes in one frame:

| chain | median (deg) | sd | corners | frames |
|---|---|---|---|---|
| A1 | 80.2 | 1.2 | 4 | 4 |
| A2 | 79.5 | 2.4 | 4 | 3 |
| A3 | 79.8 | 1.3 | 11 | 7 |
| A4 | 79.1 | 1.3 | 5 | 5 |
| B1 | 80.0 | 0.4 | 4 | 4 |
| B3 | 87.8 | 0.1 | 5 | 5 |
| B4 | 81.3 | 0.3 | 3 | 3 |
| B5 | 79.9 | 2.9 | 15 | 11 |
| B6 | 73.5 | 1.3 | 2 | 2 |

Chain names are defined in `CHAINS` in the script. B3 is a corridor recess and is close to square. B6 has only two frames and is not reliable.
Window frames only come out level and straight when this angle is used, which is an independent confirmation.

## Room area against the published list

- Room A: 37.5 m2. Room B: 36.8 m2 (depth x length along the facade, parapet face to door wall).
- Published ground-storey classrooms are 49.1, 72.3 or 98.1 m2. **Neither room matches**; both are about 24 % below 49.1 m2.
- The scale looks plausible: door frame 2.15 m, chair tablets 0.73 m and seats 0.42 m above floor. The cause of the mismatch is unknown. No dimension was adjusted to fit the list.

## Method

1. **Intrinsics.** f = 440 px, centre (321, 241) for 640x480 depth. Found by forcing 301 wall/floor and wall/ceiling plane pairs to 90 deg: 439.3 +- 1.5 px. Scan A alone gives 443, scan B alone 436, so +-3 px is used. Heights scale one to one with f. Wall/wall pairs were left out because the rooms are skewed.
2. **Clear heights.** Floor and ceiling fitted as parallel planes in the same frame. No odometry.
3. **Window levels.** Colour frame resampled onto the window plane, then the strongest horizontal edge is located, with height taken from the floor (or ceiling) plane of the same frame. The search bands were set after looking at each room, because the two windows differ.
4. **Pane, door and dado sizes.** Read by eye on the same rectified frames; reading error 1-2 cm.
5. **Room size.** Frame-to-frame ICP, wall directions held to two families 80 deg apart, then a joint adjustment. Room A depth was checked by optical range to the far wall (7.24 m against 7.36 m).

## Limits

- **Loop closure failed in room A's longest chain (frames 82-147).** The window wall is seen again 0.75 m off along the room depth, because floor-only frames let the match slide. That chain is not used for depth.
- The depth chains that are used have no loop closure. The optical check in room B is weak (7.0-7.6 m).
- Side pane widths depend on viewing angle: near-frontal views give 1.56 m, oblique ones up to 1.71 m.
- `win_head` is the top edge of the glazing. In room A it lies about 6 cm below the ceiling, and its true depth plane is uncertain.
- The 1 % range scale is an assumption; no object of known size was available to test it.
- **Not measured:** stair riser and tread (the stair is only seen beyond the 5 m depth limit), corridor and hall width (no frame shows both side walls), glazed entrance doors, hall window.

## Reproduce

`test`, then `track A DIR`, `track B DIR`, `solve DIR`, `measure DIR`. `test` checks plane and distance recovery on a synthetic room corner. The scans are private and are not in the repository.
