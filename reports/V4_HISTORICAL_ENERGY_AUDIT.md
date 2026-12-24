# EH building: energy audit, V4

Three kinds of information are kept apart here: what **documents** say, what the **team saw**, and what a **model calculates**.
None of them is a measurement of the building's energy use.

> **Not calibrated.** No metered electricity or fuel consumption for EH is public. Every kWh in part 3 is a calculated load under stated
> assumptions. It is not the building's consumption and must not be quoted as such.

## 1. Historical documents
Full review: `reports/EH_HISTORICAL_AUDIT_REVIEW.md`. Claim by claim: `reports/EH_ENERGY_EVIDENCE_MATRIX.csv`.

| Topic | What is documented | Status |
|---|---|---|
| Roof U | 1.867 W/m2K "current", 0.335 "recommended" (Akhgar et al. 2023, p. 309) | As audited (about 2020) against proposed. Today's roof is unknown |
| Lamps | 1,148 compact fluorescent, no wattage | As audited. LED conversion contradictory |
| Plant | 500 kW chiller, COP 2; "replaced" by 600 kW gas VRF, COP above 4 | CIU's 2026 plans still list EH to study for VRF |
| Wall and window U | Not printed. Derived from the audit's load table: about 1.41 and 3.34 | Derived |
| Consumption | Nothing for EH alone | Missing |

States from different years are never merged: run A uses the audited state only; run B is the state *claimed* after the measures.

## 2. Field observations (team, December 2026)
- External walls: 32 cm brick and cement, no insulation. Aluminium windows, 5 cm section. Glass type not recorded.
- Ground-floor corridors are not conditioned.
- One-day look at 16 upper-floor rooms: lights on in 4, AC on in 7, windows open in 12; in 4 of the 7 rooms with AC on, a window was open
  too. Damp or holes at the frames in 3. This is a snapshot, not a schedule, and it is not used as a model input.
- Not inspected: roof build-up, plant nameplates, lamp types.

## 3. Simulation (EnergyPlus 26.2.0)
Rerun everything, including the tables below: `.venv/bin/python scripts/v4/energy.py`. Results: `data/processed/v4/energy_results.json`. Models and error files: `energy/model/v4/`.

### 3.1 Geometry and zones
Input is the V4 geometry; the SHA-256 hashes of the four input files are stored in the results. If they differ from the files on disk, rerun. Storeys are 3.86 m high (`levels.json`, version 2).
Each storey has one main unconditioned zone (corridor, voids, lobby, seating, lift, stairs) and separate conditioned zones around it. L1 and L2 have a second small one of about 9 m2.

<!-- auto:areas -->
| Storey | Conditioned, stairs excluded (run A), m2 | Conditioned, stairs included, m2 | Unconditioned in run A, m2 |
| --- | --- | --- | --- |
| L0 | 1,526 | 1,741 | 1,104 |
| L1 | 1,710 | 1,926 | 1,091 |
| L2 | 1,850 | 2,067 | 951 |
| **Total** | **5,086** | **5,734** | **3,147** |

Voids inside the unconditioned zones: 232 m2 at L1, 67 m2 at L2. Facade openings: 1,640 m2. Skylights: 74 m2. L2 outline (roof): 2,801 m2.
<!-- /auto -->

- Areas are gross zone areas to the outer wall face and partition centre lines, so they exceed the net room areas in `interior.json`.
  The unconditioned total counts a void on every storey it passes through.
- Only the ground-floor corridor is confirmed as unconditioned. The upper corridors are assumed to be the same; one run tests this.
- The seating area is double height, so its L1 part belongs to the unconditioned zone (area approximate).
- The audit's load table has 1,292 m2 of windows and 2,762 m2 of roof. The V4 roof is close to that; the V4 openings are clearly larger.
  The reason is not known: the audit's window definition is not published.
- Shelves, slab edges, eaves and parapets are **opaque**. Window sills are left out because they cannot shade the glass above them.
  Neighbouring buildings and trees are not modelled.

### 3.2 Assumptions
| Input | Base (run A) | Range tested | Basis |
|---|---|---|---|
| Roof U | 1.867 | 0.335 | Printed in the audit paper |
| Wall U | 1.41 | 1.2 to 2.0 | Derived; brick conductivity solved for it |
| Window U / SHGC | 3.34 / 0.60 | 2.7 / 0.40 to 5.7 / 0.75 | U derived, SHGC **assumed** |
| Air change (infiltration and opened windows) | 0.5 per hour | 0.3 to 1.5 | **Assumed**; no test. No separate ventilation |
| Cooling / heating set-point | 24 / 22 C | 22.5 to 26 / 20 C | Cooling assumed; heating derived from the audit's table |
| Hours | weekdays 07:00-20:00; 20 % use from 16 June to 14 September | not varied | **Assumed** |
| Lamps | 1,148 x 18 W | 9 and 36 W | Count printed, wattage **assumed** |
| Equipment | 200 x 150 W | not varied | Count printed, wattage **assumed** |
| Cooling COP | 2 | 3, 4 | 2 printed; 4 claimed for the VRF |
| Soil temperature under the slab | Monthly values from the weather file's ground data, 11.7 to 28.8 C | Constant 20 C: cooling about -3 %, heating about -9 % (one check by the reviewer) | **Assumed**; not measured. EnergyPlus warns that these values are outside its usual range |
| Weather | TMYx 2011-2025, Lefkosa 175150: a **typical** year | Actual 2023, 2024, 2025 (ERA5 via Open-Meteo) | `energy/weather`. TMYx radiation may be about 1 h late |

Heating and cooling are ideal loads: heat the rooms need, before plant, pump, fan or pipe losses.

### 3.3 Results
<!-- auto:base -->
| Run A, as audited, typical year | Value |
| --- | --- |
| Cooling load | 452,108 kWh/yr (89 kWh per m2 conditioned) |
| Heating load | 62,990 kWh/yr (12 kWh per m2 conditioned) |
| Peak cooling / heating | 431 / 346 kW |
| May peak cooling | 347 kW |
| Electricity for that cooling at COP 2 / 3 / 4 | 226,054 / 150,703 / 113,027 kWh/yr |
| Lighting / equipment (follow from the assumptions) | 37,453 / 72,282 kWh/yr |
| Air in the unconditioned zones, min / mean / max | L0 14 / 24 / 34 C; L1 13 / 24 / 34 C; L1 15 / 24 / 32 C; L2 13 / 24 / 35 C; L2 14 / 24 / 32 C |
<!-- /auto -->

<!-- auto:range -->
Changing one input at a time gives **354,764 to 536,249 kWh/yr of cooling load** and **26,862 to 162,015 kWh/yr of heating load**.

Insulating the roof to U 0.335 lowers the calculated load by 24,824 kWh of cooling and 21,157 kWh of heating a year.
<!-- /auto -->

This range leaves out the weather. The runs with the actual years 2023-2025 (table below) give clearly more cooling and less heating than the
typical year, so quote the highest and lowest values of the whole table, not only this line. Several inputs can also be wrong together, so the
true uncertainty is wider still.

<!-- auto:runs -->
| Run | Cooling load, kWh/yr | Heating load, kWh/yr | Peak cooling, kW |
| --- | --- | --- | --- |
| **A. As audited** | 452,108 (+0 %) | 62,990 (+0 %) | 431 |
| A, stairs conditioned | 471,460 (+4 %) | 67,769 (+8 %) | 448 |
| A, upper corridors conditioned | 477,847 (+6 %) | 76,208 (+21 %) | 490 |
| **B. Claimed after measures** (roof 0.335, 9 W lamps) | 419,877 (-7 %) | 44,229 (-30 %) | 406 |
| Roof U 0.335 only | 427,284 (-5 %) | 41,834 (-34 %) | 407 |
| Wall U 1.2 | 453,130 (+0 %) | 60,439 (-4 %) | 430 |
| Wall U 2.0 | 450,156 (-0 %) | 69,886 (+11 %) | 431 |
| Glass U 2.7, SHGC 0.40 | 386,437 (-15 %) | 75,696 (+20 %) | 395 |
| Glass U 5.7, SHGC 0.75 | 501,351 (+11 %) | 69,141 (+10 %) | 464 |
| Air change 0.3 per hour | 444,626 (-2 %) | 45,488 (-28 %) | 408 |
| Air change 1.5 per hour | 519,191 (+15 %) | 162,015 (+157 %) | 631 |
| Cooling to 22.5 C | 536,249 (+19 %) | 65,744 (+4 %) | 472 |
| Cooling to 26 C | 354,764 (-22 %) | 62,260 (-1 %) | 355 |
| Heating to 20 C | 450,644 (-0 %) | 26,862 (-57 %) | 431 |
| 36 W lamps | 465,020 (+3 %) | 57,457 (-9 %) | 432 |
| Weather of 2023 | 547,822 (+21 %) | 33,264 (-47 %) | 548 |
| Weather of 2024 | 605,128 (+34 %) | 26,071 (-59 %) | 530 |
| Weather of 2025 | 567,349 (+25 %) | 35,499 (-44 %) | 497 |
<!-- /auto -->

How to read this:
- **Set-point, glass and air change** move the cooling load most. All three are assumed, so they matter more than any documented value.
- **Roof insulation** cuts heating strongly and cooling only a little. The reduction is smaller than both savings published for the insulation
  package (172,814 kWh/yr in 2021, 60,000 kWh/yr in 2023). They are not like for like: those figures include pipe insulation and do not say
  whether they are load, fuel or electricity.
- **Wall U** hardly matters for cooling within the range tested.
- **Actual years** give clearly more cooling and less heating than the typical year. Part of this comes from the different weather source
  (reanalysis, not a station), so it should not be read as a trend.
- **COP** does not change the load. It divides the electricity: going from COP 2 to COP 4 halves it, more than any envelope measure tested.


### 3.4 Why this differs from V3
The change was split by running one step at a time, on V3 geometry until step 6.

<!-- auto:ladder -->
| Step (each adds to the one before) | Conditioned, m2 | Cooling, kWh/yr | Change | Heating, kWh/yr | Change |
| --- | --- | --- | --- | --- | --- |
| V3 as published | all | 625,509 |  | 23,544 |  |
| 1. V3 inputs and heights, rebuilt in the V4 code | 8,144 | 611,497 | -14,013 | 25,648 | +2,104 |
| 2. Wall U 1.41 (was 1.5), window U 3.34 (was 3.0), heating 22 C (was 20 C) | 8,144 | 609,323 | -2,174 | 67,794 | +42,146 |
| 3. Slab-edge shelves opaque (were 50 % transparent) | 8,144 | 608,703 | -620 | 68,119 | +326 |
| 4. Corridor and stairs unconditioned (were conditioned) | 6,669 | 600,620 | -8,082 | 67,643 | -476 |
| 5. Storeys 3.86 m each (were 3.45, 4.20, 4.20 m) | 6,669 | 589,520 | -11,101 | 65,228 | -2,416 |
| 6. V4 geometry = run A | 5,086 | 452,108 | -137,411 | 62,990 | -2,237 |
<!-- /auto -->

What explains the difference:
- **The V4 geometry (step 6) is by far the largest step for cooling.** The unconditioned core is about twice as large as the V3 corridor (traced corridor,
  six stairs, lobby, seating, lift), so much less floor area is cooled, and the glazed openings are smaller. Cooling per m2 of conditioned area
  hardly changes, so the lower total comes mostly from the smaller conditioned area.
- **The heating set-point and derived U-values (step 2)** explain almost all of the higher heating load. This is an input change, not geometry.
- **Corridor and stairs unconditioned (step 4)** has a small effect in V3's plan, because that core has little outside wall.
- **Storey heights (step 5)** have a small effect: the total height barely changes.
- **Opaque shelves (step 3)** have almost no effect: V3 already had opaque slab-edge trays, and only its 16 inclined louvres (about 1 m deep) changed from
  glass to opaque. V4's own shelves (up to 0.87 m), slab edges and eaves are a different layout and are part of step 6.
- Step 1 does not reproduce V3 exactly, because the V4 code splits storeys into zones and models the light well as an open shaft.


The size of each step depends on the order in which the steps are taken.

### 3.5 Heat flow by element
`data/processed/v4/energy_surface_flux.json` holds annual and peak values for run A, by element id of the V4 model.

<!-- auto:flux -->
103 of 103 surface ids are element ids in exterior.json or interior.json. Glazing: 440 of 440 exterior glazing elements; without a value: [].

| Element | Area, m2 | Annual, kWh per m2 | Annual, MWh |
| --- | --- | --- | --- |
| window | 1,640 | +307.4 | +504.2 |
| roof | 2,731 | -11.1 | -30.3 |
| exposed_floor | 171 | -74.6 | -12.7 |
| wall | 1,661 | -35.1 | -58.4 |
| ground_floor | 2,630 | -48.2 | -126.8 |
| skylight | 70 | +885.7 | +62.1 |
<!-- /auto -->

Opaque elements: net conduction at the inside face, plus = into the building. Glass: transmitted sunlight only; its net heat flow is a separate field.
The model is solved per zone, so one facade wall or window band has one value.

### 3.6 Checks
<!-- auto:checks -->
23 runs: **0 severe, 0 fatal errors**. Warnings in the V4 runs: CalculateZoneVolume: # zones are not fully enclosed# For more details use:; Entered Zone Volumes differ from calculated zone volume(s); Site:GroundTemperature:BuildingSurface: Some values fall outside the range.
<!-- /auto -->

- An earlier V4 test had one severe error (four sliver triangles) and used geometry that was still changing. It was discarded, and the
  triangles are now filtered.
- The zone-enclosure and volume warnings come from shared edges that are split at different points. Volumes are entered explicitly, and the
  self-check confirms that floor, ceiling and wall areas match each zone's plan.
- Self-check, asserted on every run of the script: zone areas add up to the storey outline; every storey has an unconditioned zone that matches
  corridor, voids, open areas and stairs; glazing area is preserved; no severe or fatal errors.
- Plausibility only, **not calibration**: the May chart in the 2021 report shows about 475 kW sensible and 540-565 kW conditioning load. Run A's
  May peak is lower, which is expected: it has no ventilation air, and corridor and stairs are unconditioned.

## 4. What is needed to calibrate
1. EH electricity and LPG meter data, or the ERTEK monitoring export (EH has been connected since 2024), for at least 12 months.
2. The EH audit report and its HAP file.
3. A look at the roof build-up, plant nameplates, lamp types and glass.
4. Set-points, operating hours, and whether the upper corridors and stairs are conditioned.
5. An air-tightness or tracer-gas test: air change is one of the least known inputs.
