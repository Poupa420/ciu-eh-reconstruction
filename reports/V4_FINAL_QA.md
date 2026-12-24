# V4 final QA

Status of the published files, 2026-12-24. Geometry freeze: `data/processed/v4/geometry_freeze.sha256`.

Two reviewers who built none of the model checked it: one compared renders with the photographs ([visual](V4_QA_VISUAL.md)), one recomputed data, BIM, energy inputs and source claims ([technical](V4_QA_TECHNICAL.md)). This page summarises them. Both agree to publish, with the open points below.

**What this is:** a reconstruction from images, scans and published figures. It is not a survey, and the energy model is not calibrated. No element is VERIFIED.

## The twelve questions

| # | Question | Verdict | Evidence |
|---|---|---|---|
| 1 | Recognisably the EH building? | **Pass** | The published front view overlays the main photo at 3.7 px rms, 9.3 px max (39 points, 900 x 600 image). Many points also supplied heights, so this is consistency, not independent accuracy |
| 2 | Do the facades match the photos? | **Pass where visible** | SE, SW and NE pass. NW passes for what the images show; the length of its solid ground-floor stretch cannot be checked |
| 3 | Shading opaque or transparent? | **Pass** | Every shading device is opaque in the IFC, both GLB and both .blend files. The tilted panes are opened window sashes, not glass louvres as in V3 |
| 4 | Is the roof right? | **Partial** | Colour, three steps and skylight strips are supported. One raised plane is missing. Step heights are estimated |
| 5 | Are the levels coherent? | **Pass** | Floors at 0.50 / 4.36 / 8.22 m, roof slab 12.08 m; every stair joins consecutive floors. The storey height, 3.86 m, is inferred (+-0.15 m) |
| 6 | Do the interior spaces match the evidence? | **Partial** | The ground-floor corridor and voids follow the tour. Room positions on both upper floors are ESTIMATED |
| 7 | Are doors and stairs supported? | **Partial** | Six ground-floor stairs are seen in the tour; the team survey counted four. Their continuation to the second floor, and most door positions, are not observed |
| 8 | Are the materials right? | **Pass, small differences** | SE glass is greyer and the SW panes are lighter than in the photo |
| 9 | Are dimensions traceable? | **Pass** | Every element carries class, sources, method and uncertainty, and every source id resolves |
| 10 | Does the IFC match the Blender model? | **Pass** | Same elements and geometry in IFC, GLB and .blend. 0 schema and 0 EXPRESS-rule failures |
| 11 | Does the energy model use the right envelope classes? | **Pass** | Opaque shading, unconditioned corridor zones, element ids match the BIM, 23 runs without severe errors |
| 12 | Are the earlier audits read correctly? | **Pass** | Roof U 1.867 is "current" and 0.335 "recommended" in the same table. Two states, not two measurements |

## Discrepancy register

### Open
| Item | Size | What would close it |
|---|---|---|
| Upper-floor room positions unknown | High | A walk through both floors with the plan in hand |
| Outline corners +-1.0-2.3 m, absolute position +-6 m (OSM and Microsoft differ by 5.9 m) | High | Tape both end walls; one GNSS point |
| Storey height not measured directly | High | One laser reading floor to floor in a stair |
| Roof, wall and glass build-up; whether the roof is insulated today (CIU documents disagree) | High for energy | Inspection, or the audit file |
| No metered consumption for EH alone | High for energy | 12 months of meter or monitoring data |
| Raised roof plane not modelled: it exists, its position is uncertain | Medium | A roof photo from above |
| Flat model site: porch side walls too low, steps at the SE and NE ends that no image shows | Medium | Ground levels around the building |
| Stair count: six in the tour, four in the team survey | Medium | Count on site |
| Two scanned classrooms not identified; about 24 % smaller than the usual published room size | Medium | Read the two room numbers |
| One large lecture hall (AMFI4, 353.7 m2) not placed | Medium | Its floor and position |
| EH122 is reached only through EH121 | Low | Look at the door |
| Wall elements do not cite the team survey for their 0.32 m thickness | Low | Next geometry change |
| Glazed corridor-tip frames (6.2 m2) count as opaque wall in the energy model | Low | Next energy run |
| No furniture, notice boards or room signs; NE sign drawn as a blank strip | Low | Not planned: decoration, not evidence |

### Closed in V4
| Item | Was | Now |
|---|---|---|
| Inclined "glass louvres" (V3) | Shading made of glass | Window sashes; shading is opaque ledges and shelves |
| Storey heights (V3) | 3.45 / 4.20 m | 3.86 m, inferred |
| Corridor (V3) | Straight | Chain of lozenges traced from the tour plan |
| Tour registration | Rotated by about 1.6 deg, so a corner was moved 4.1 m | Redone; that corner is now 2.5 m from OSM, another 0.33 m |
| SW entrance and NE corridor end | Solid walls | Glazed, as in the tour |
| Roof | Flat, grey | Stepped, brown-beige |
| Façade corners | Mesh and IFC up to 0.20 m apart | Same within 1 cm |
| Interior sources | 545 elements cited unregistered sources | All resolve |
| NE paving | Floated 0.36 m above the lawn | Solid to the ground; a check now guards this |

## Repeat the checks
`python scripts/v4/validate_v4.py` (exit code 1 on failure). The comparison with photographs needs private images and cannot be rerun from this repository.
