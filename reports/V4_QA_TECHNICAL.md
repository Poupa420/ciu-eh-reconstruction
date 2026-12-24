# V4 independent technical QA

The reviewer built none of V4. Everything below was recomputed from the published files; no builder code was imported and the other V4 validation reports were not relied on.

**State checked:** 24 Dec 2026, exterior `1940af2f`, interior `5fed46ce` (first 8 characters of the SHA-256), with the IFC, .blend, GLB, renders, viewer and energy results built from them.

**Result:** 116 checks, 1 medium failure: `README.md` links `reports/V4_FINAL_QA.md`, which did not exist at the time of the run. Models, geometry, energy and privacy have no high or medium failure.

Rerun: `.venv/bin/python -B scripts/v4/validate_v4.py` (`--json` for element files and registers only). Exit code 1 means a high or medium check failed. Details: `data/processed/v4/validation_v4.json`.

## Verdict per question

| Question | Verdict | Numbers |
|---|---|---|
| Q3 shading | Pass | 94 shading devices, opaque in the IFC, both GLB and both .blend. Glass only on the 443 glazing elements |
| Q5 levels | Pass | FFL 0.50 / 4.36 / 8.22, roof slab 12.08; 6 stairs join L0-L1-L2, riser 0.1755 m; nothing floating, buried or outside without a reason |
| Q6 spaces | Pass | 117 spaces, no overlap, all inside the outline; every room reaches the corridor, EH122 only through EH121 |
| Q7 voids, stairs | Pass | 3 voids nest and align. 6 stairs modelled; the team survey counted 4, and the register records the conflict |
| Q9 traceability | Pass | Every source id is in the register. No element is VERIFIED: 931 IMAGE-DERIVED, 312 INFERRED, 558 ESTIMATED, 220 ILLUSTRATIVE |
| Q10 IFC = Blender = GLB | Pass | 2,021 elements (1,904 in the visual twin, which leaves out the 117 rooms); boxes within 1 cm, volumes within 1 % |
| Q10 IFC validity | Pass | Schema and EXPRESS rules: 0 issues. See "IFC rules" |
| Q10 position | Pass | EPSG:32636, 538041 / 3897717. Corners match OSM way 690488226 within 2 cm, except the declared moved kink |
| Q11 energy model | Pass | Section "Energy model" |
| Q12 earlier audits | Pass, one omission | Section "Earlier audits" |
| Registers | Pass | Values equal the model |
| Privacy | Pass | Section "Privacy" |

## Open

| Severity | Point |
|---|---|
| Closed | `README.md` linked `reports/V4_FINAL_QA.md` before it existed; the file is there now and the full run gives 0 high or medium failures |
| Closed | Energy report 3.1 now names the second small unconditioned zone on L1 and L2 |
| Low | Energy report 3.3: the bold cooling range leaves out the real weather years. The text below it says so |
| Low | `EX-WALL-*` state a 0.32 m wall but do not cite TEAM-SURVEY, the source of that figure |
| Closed | The audit review now also cites THE 13.2.1 for the claim that nearly all campus roofs were insulated in 2024-2025 |
| Low | EH122 is reached only through EH121. The room layout there is not documented |
| Low | The two glazed corridor tips: their frames (6.2 m2) count as opaque wall in the energy model. No visible effect on the totals |

## Defects of the first set, checked again in the final files

| Severity | Defect | Now |
|---|---|---|
| High | Source ids `TOUR-WALK` and `CIU-PHOTO-2` not in the register | Fixed |
| High | Energy report had 7 empty tables and raw markers | Fixed |
| Medium | Corner mitres skipped; 72 bounding boxes differed by up to 0.204 m between files | Fixed: all within 1 cm |
| Medium | 433 frame parts see-through in the engineering GLB and .blend | Fixed |
| Medium | Local home folder path in both .blend files | Fixed |
| Medium | Porch screen was one dark opaque leaf | Fixed: `EX-DOOR-SW-PORCH-*` is a white frame with glass panes and leaves in a real wall opening |
| Medium | Class too strong for stairs W1 and NW2 and the seating | Fixed: INFERRED |
| Medium | 63 walls, eaves and parapets stated 0.2-0.3 m on an outline known to 1.0-2.3 m | Fixed |
| Medium | Stale register values | Fixed |
| Low | NE skylight: parts sharing one length stated different uncertainties and sources | Fixed: +-4 m on kerb, frame, glass and shaft, with the aerial source |
| Low | Lift doors on an unopened wall; spikes in stair ceilings; overlapping wall corners | Fixed |
| Low | Soil temperature missing from the assumptions | Fixed |

The final run first reported 5 further failures. All were limits of the validator, corrected there with a comment:
- `EX-SW-DARK-PANEL-L0`: its material holds a transparent node that is switched off, so the panel is opaque.
- `Ground_bounce`: a lamp for the renders, not an element.
- Glazed corridor tips: free-standing frames have no wall, so no wall opening. The panes are now checked against their frame.
- First-floor west corner: the corner is closed by the cladding `EX-CLAD-SW-LEFT-L1`, in front of a recessed wall.
- Heat flow on the tip frames: see "Open".

## IFC rules
pytest is not installed, and the ifcopenshell rule runner imports it. The builder used a stand-in, so the rules were run again here:
- Own loop with plain asserts over all entity and file rules: 67,973 rule calls, 0 failures. This is part of the validator.
- The ifcopenshell runner with the pytest step replaced by nothing, which adds the value-type rules: 0 issues. Run once by hand.
- Control: a copy with two deliberate errors was reported by the first method, and a copy with one error stopped the second.

## Energy model (Q11)
Read from the EnergyPlus input files, not from the script.

- **Geometry.** The hashes stored in the results equal the published files.
- **Constructions, runs A and B.** U recomputed from the layers: roof 1.867 (A) and 0.335 (B), wall 1.41, window 3.34. Every outdoor surface uses the matching construction.
- **Zones.** Unconditioned: 1,104 / 1,091 / 951 m2, without a system or people. Zones add up to the storey outline.
- **Stairs, lobby and seating** are unconditioned by inference (open to the corridor). The team note says the rest of the building is conditioned. Conditioned stairs give +4 % cooling and +8 % heating.
- **Shading.** All 86 shading surfaces are opaque; every shelf, ledge, eave and parapet is present.
- **Runs.** 23 runs, 0 severe or fatal errors.
- **Numbers.** Run A: 452,108 kWh cooling, 62,990 kWh heating. All 18 rows of the run table match the results file. Cooling spans 354,764 to 605,128 kWh with the real years 2023-2025 (+21 to +34 %), as the README says.
- **Heat flow.** All 103 ids exist in the model and sit on the right class; the sums match the table in the report.
- **Text.** The explanations hold for the new numbers: less glass than V3 (1,640 against 1,979 m2), an unconditioned core about twice as large, and cooling per m2 almost unchanged (88 and 89 kWh).
- **Soil.** The model uses soil temperatures at 0.5 m depth, 11.7 to 28.8 C; EnergyPlus warns outside 15-25 C. A test on the first set with a constant 20 C gave cooling -3 % and heating -9 %.

The result stays a calculated load. Nothing here is calibrated against consumption.

## Earlier audits (Q12)
Opened at the source: Akhgar et al. 2023 (text, and the load table as an image), the 2021 SDG 7 report (image), and THE 7.2.2, 7.2.4, 7.2.5, 13.2.1 and the 2024 low-carbon file (text search).

| Claim | Finding |
|---|---|
| Roof U 1.867 / 0.335 | Correct: "current" and "recommended", Table 1, p. 309. Two states, not two measurements |
| Wall 1.41, window 3.34 | Correctly derived from the load table; not printed in the paper |
| COP 2 / above 4 | Correct: 500 kW chiller, "replaced" by a 600 kW gas VRF. CIU's 2026 plans still list EH to be studied for VRF, so today's plant is unconfirmed |
| Lighting | Correct: 1,148 CFLs, "decided to switch" to LED. No wattage is published; 18 W is an assumption and is labelled so |
| Roof insulated today? | "Unknown" is the right conclusion: CIU documents contradict each other |

## Hand sample
54 elements, compared with the photo, tour view, scan value or table they cite. Private images were viewed locally only.
The sample was taken on the first V4 set. Rows marked "fixed" were read again in the final IFC; the other rows were not repeated.

| Elements | Evidence opened | Verdict |
|---|---|---|
| `EX-SIGN-SW-LETTERS`, `EX-SIGN-BOARD`, `EX-SWFR-L0-STEP`, `EX-GLZ-L1-E02-0`, `EX-SHELF-L2-E02-0`, `EX-LEDGE-L1-E02`, `EX-LEDGE-L2-E02`, `EX-FRAME-L0-E01-6`, `EX-EAVE-E02` | CIU photo 1, SDG 7 image | Supported |
| `EX-DOOR-L1-LOGGIA-LEAF`, `EX-DOOR-L2-LOGGIA-LEAF`, `EX-LOGGIA-BOX-L1-NE`, `EX-LOGGIA-BOX-L2-NE`, `EX-WALL-L1-LOGGIA-SIDE`, `EX-SIGN-NE-STRIP`, `EX-PARAPET-ITEM-05`, `EX-SILL-L1-E11-0` | 360 tour, arena view | Supported |
| `EX-GLZ-L2-E04-0`, `EX-GLZ-L1-E06-0`, `EX-WALL-L1-E06`, `EX-SHELF-L2-E07-0`, `EX-LEDGE-L2-E05`, `EX-EAVE-E04` | 360 tour, start view | Existence supported; the image is too coarse to show 0.15-0.25 m |
| `EX-BAY-FRAME-A` (INFERRED), `EX-DOOR-NE-LEAF` (ESTIMATED) | 2008 aerial; none | Class right |
| `EX-DOOR-SW-PORCH-LEAF` | Photo 1, tour view 10 | Contradicted; fixed |
| `INT-L0-STAIR-SE1-F1`, `-SE2-F1`, `-SE3-F1`, `-NW1-F1`; `-SE1-F2` (INFERRED) | Tour views 06, 09, 13 | Class right |
| `INT-L0-STAIR-W1-F1`, `INT-L0-STAIR-NW2-F1`, `INT-L0-SPACE-Stair_W1`, `INT-L0-SPACE-Seating` | Tour view 10, tour plan | Stairs and seating exist; class too strong; fixed |
| `INT-L0-SPACE-Stair_NW2`, `INT-L0-SPACE-Lobby`, `INT-L0-SPACE-EH111`, `INT-L0-SPACE-EH114` | Tour plan | Supported |
| `INT-L0-COL-LOBBY`, `INT-L0-COL-SEAT-2`, `INT-L0-DOOR-EH104`, `INT-L0-DOOR-EH120`, `INT-L0-LIFTDOOR`, `INT-L1-BAL-1`, `INT-L1-SPACE-Void_1` | Tour views | Supported |
| `INT-L0-CEIL-EH111`, `INT-L0-CEIL-Recess` (INFERRED) | Scan B clear height 3.441 m | Supported |
| `INT-L0-SPACE-EH104`, `INT-L0-SPACE-EH115`, `INT-L0-SPACE-EH120` (INFERRED) | FIBAA areas, tour | Class right. EH104 is 6.5 m2 and EH120 10.5 m2 below the published area |
| `INT-L1-SPACE-EH203`, `INT-L1-SPACE-EH220`, `INT-L2-SPACE-EH301` (ESTIMATED) | FIBAA areas | Class right |

## Privacy
Checked: the 93 files git would add or change, including `README.md`, `LICENSE-DATA.md`, `.gitignore`, the viewer and the unpacked .blend files. The three.js library and the three files of this review are left out of the automatic scan.
- No e-mail address, token, phone number, local folder path or name from a private word list (`inputs/private/qa_names.txt`, not published).
- Nothing from `inputs/` or `data/raw/`, no raw EnergyPlus output, no author in the IFC header.
- The 13 renders were viewed: generated scenes only, no people. The models embed only generated `tex_*` images.

The viewer was opened in a headless browser: it loads and uses only local files. Its buttons were not tested here.

## Limits
- "Floating" and "buried" are contact and sampling tests, not a structural check.
- Only runs A and B were checked input by input; the other runs only for errors, totals and the report table.
- The private word list finds only the names it contains.
