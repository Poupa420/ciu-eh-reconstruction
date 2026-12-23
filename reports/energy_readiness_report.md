# Energy Readiness Report — CIU EH Building

**Status (V3): EnergyPlus 26.2.0 model built and running (4 scenarios, 0 severe / 0 fatal errors, 2 warnings). NOT calibrated. NOT an ASHRAE Level II audit.**
It is a geometry-correct, assumption-labelled starting model that is ready to be calibrated with metered data and surveyed envelope details.

## 1. Files

| File | Purpose |
|---|---|
| `energy/model/CIU_EH_base.idf` | Base model (copy of S0) |
| `energy/scenarios/CIU_EH_S*.idf` | 4 scenarios (table §4) |
| `energy/model/runs/<scenario>/` | EnergyPlus outputs (`eplusout.err`, `eplustbl.htm`, `eplusout.sql`, DXF of surfaces) |
| `energy/model/scenario_results.json` | Annual meters per scenario |
| `energy/weather/CYP_NI_Lefkosa.175150_TMYx.2011-2025/` | Primary weather (EPW, DDY, STAT) |
| `energy/weather/CYP_NI_Ercan.Intl.AP.176074_TMYx.2011-2025/` | Alternate weather |

To regenerate and re-run: `. scripts/env.sh && python scripts/reconstruct.py --simulate`

## 2. What each model input is based on

| Topic | Value used | Basis | Class |
|---|---|---|---|
| Geometry | 3 zones (one per storey, per-storey enclosures 2,665 / 2,778 / 2,778 m², total 8,221 m² vs 8,286 reported). Exposed floors over the NE terrace, SW porch and SE bay; exposed ceilings under the loggias | Verified footprint (OSM + Microsoft + Sentinel-2 check). Levels 0.45 / 3.90 / 8.10 / roof 12.30 m from photo metrology (`height_metrology.md`) | verified plan / image-derived heights |
| Orientation | Long facades face 128–155° (SE) and 312–335° (NW) true. North Axis 0.241° (UTM grid convergence) | Footprint + pyproj | verified |
| Windows | 40 windows, 1,980 m² glazed, **WWR 56.7 %** of 3,490 m² gross wall (model count). Upper glazing sill 1.0 m / height 2.8 m. NW opaque infill panels (~45 %) excluded from glass | SE: CIU photo 1 + your corner photo 1 (ENE). NW: your corner photo 2 (WSW) + CIU-tour drone panoramas. Sizes from metrology / estimated | image-derived |
| Shading | SE facade **only**: slab-edge trays 0.6 / 0.8 / 1.0 m deep at L1 / L2 / roof + inclined glass louvers (50 % transmittance, ASSUMED). NW facade is flush (no trays). Parapet 0.9 m. Loggia frames, terrace slab | Photos show trays and louvers on the SE face only; depths and louver glass estimated | image-derived / estimated |
| Roof U | S0 **1.867** W/m²K → S1 **0.335** W/m²K | Akhgar et al. 2023, Table 1 | reported |
| Wall U | 1.5 (S0/S1), 0.6 (S2), 2.2 (S3) W/m²K | **No source** — scenario bracket | assumption |
| Glazing U / SHGC | 3.0/0.60 (S0/S1), 1.8/0.40 (S2), 5.7/0.80 (S3) | **No source** — scenario bracket | assumption |
| Occupancy | 1,428 people peak = FIBAA seat totals per floor (L0 366, L1 336, L2 726 incl. AMFI4 210) | FIBAA 2024 room table. JSP 2023 quotes ~2,500 students + staff "capacity" | reported (seats) |
| Schedules | Academic calendar: term 15 Sep–15 Jun, weekday 08–20 profile, summer 20 % | **Assumption** — replace with the CIU timetable / BMS logs | assumption |
| Lighting | 1,148 lamps × 18 W (CFL, S0) / × 9 W (LED, S1–S3) → 2.54 / 1.27 W/m² | Lamp count from JSP 2023; wattage **assumed** | reported count / assumed W |
| Equipment | 200 appliances × 150 W → 3.69 W/m², 15 % standby floor | Count from JSP 2023 (which also notes standby losses); wattage **assumed** | reported count / assumed W |
| Infiltration | 0.5 ACH constant | **Assumption** — blower-door or tracer test needed | assumption |
| Setpoints | Heating 20 °C / cooling 24 °C, 07–20 weekdays; setback 15/30 °C | **Assumption** | assumption |
| HVAC | Ideal loads (`HVACTemplate:Zone:IdealLoadsAirSystem`). Electricity post-processed with COP 2 (old 500 kW water-cooled chiller) or COP 4 (600 kW gas-operated VRF) | COPs and capacities from JSP 2023. Gas-VRF fuel use is **not** modelled | reported / simplified |
| Ground | `Site:GroundTemperature:BuildingSurface` = EPW 0.5 m undisturbed monthly temperatures | Approximation. Causes EnergyPlus warning 1 of 2 (values outside 15–25 °C). Warning 2: Z_L1 "not fully enclosed" (T-junctions at the terrace/loggia cut-outs); EnergyPlus falls back to the floor-area × height volume, which is exact for these prismatic zones | assumption |
| Weather | Lefkosa TMYx 2011–2025 (WMO 175150, 6.6 km from site). Ercan available (10.9 km) | OneBuilding, CC BY 4.0 | reported |
| Site | 35.22177 N, 33.41801 E, elevation 129.3 m | Copernicus GLO-30 DSM median | estimated |

## 3. Readiness checklist

| Item requested | Status |
|---|---|
| Wall heat transmission | ✅ modelled. Wall U-value unknown → 3-value bracket |
| Roof heat transmission | ✅ modelled with **reported** U-values (pre/post ECM) |
| Window heat transmission | ✅ modelled. U/SHGC unknown → bracket |
| Solar gains | ✅ FullExterior solar distribution, real orientation |
| Orientation and shading | ✅ true orientation, SE trays + louvers, parapet, loggia frames. Neighbouring buildings omitted (heights unknown; nearest is >50 m away) |
| Thermal zoning | ⚠️ 1 zone per storey (exposed floors/ceilings at the terrace, porch, bay and loggias). The estimated room layout is **not** used for zoning. Perimeter/core or room-level zoning needs real floor plans |
| Occupancy schedules | ⚠️ assumed academic profile |
| Lighting and equipment | ⚠️ counts reported, wattages assumed |
| HVAC systems | ⚠️ ideal loads + COP post-processing. Explicit VRF / gas-engine model needs equipment data sheets |
| Weather data | ✅ nearest free TMYx (2011–2025) + design days |

## 4. Scenario results (annual, uncalibrated)

> **V3 (2026-12-21):** levels corrected by photo metrology. Trays and louvers are on the SE facade only; the NW facade has continuous ribbon glazing (user photo 2). WWR is now 46.3 %. S0 cooling: 474 (V1) → 620 (V2) → **575 MWh_th (V3)**. That swing comes from unsurveyed facade dimensions alone. **Measure window sizes and louver geometry on site before quoting any energy figure.**

| Scenario | Cooling load MWh_th | Heating load MWh_th | Lights MWh | Equipment MWh | Cooling elec. MWh | Elec. excl. heating MWh | kWh/m² (elec.) |
|---|---|---|---|---|---|---|---|
| S0 baseline as audited | 626 | 24 | 38.7 | 74.6 | 313 (COP 2) | 426 | 53.5 |
| S1 post-ECM | 593 | 10 | 19.3 | 74.6 | 148 (COP 4) | 242 | 30.4 |
| S2 envelope low (sensitivity) | 483 | 9 | 19.3 | 74.6 | 121 (COP 4) | 215 | 26.9 |
| S3 envelope high (sensitivity) | 697 | 16 | 19.3 | 74.6 | 174 (COP 4) | 268 | 33.7 |

kWh/m² uses the model GFA of 7,967 m² (`gross_floor_area_model_m2` in `eh_model.json`: per-storey enclosures inset by the wall thickness). Source: `energy/model/scenario_results.json`, cooling electricity = load / COP.

### Plausibility against the published audit (not calibration)

- **End-use split.** In S0, electricity divides into cooling 72 %, lighting 10 % and appliances 19 %. The JSP 2023 audit reports AC 65 %, lighting 8 %, appliances 24 %, other 3 %. The shapes are similar. This partly reflects the assumed wattages, so it is **not** evidence of calibration.
- **VRF saving.** S0→S1 cooling electricity falls by ≈154 MWh/yr. JSP 2023 reports **385 MWh/yr** for the VRF measure.
  - The model is ~2.5× lower. Likely reasons: heating (gas boilers → VRF) is excluded, assumed loads and schedules, and unmodelled chiller part-load and auxiliaries.
  - Logged as discrepancy E1. Monthly metered data is needed.
- **LED saving.** The model gives 19.3 MWh/yr (assumed 18 W → 9 W). JSP 2023 reports 33 MWh/yr. The real lamp wattages or operating hours are higher than assumed (discrepancy E2).
- **Roof retrofit + LED (combined).** S0→S1 cooling load falls by 38 MWh_th and heating by 14 MWh_th. This includes both the roof U change and the lower LED internal gains, so it is not a roof-only figure. JSP 2023 reports 60 MWh for "envelope & pipe insulation". To isolate the roof effect, run a roof-only variant.

## 5. Data needed to move toward a calibrated model / Level II audit

1. Monthly (ideally 15-min) electricity and LPG data for the EH building (CIU energy management office / Sustainable Energy Research Centre).
2. Wall build-up and glazing specification: drawings, or core sample + glazing ID. U-values for both facades.
3. VRF / gas-engine heat pump model numbers, zone map, BMS setpoints and operating hours.
4. Lamp inventory with wattages. Plug-load inventory (the ~200 appliances).
5. Floor plans → room-level or perimeter/core zoning. Actual timetable occupancy.
6. Surveyed storey heights, window sizes and cantilever depths (see `measurements/uncertainty_register.csv`).

Calibration target once data exists: ASHRAE Guideline 14 (CV(RMSE) ≤ 15 %, NMBE ≤ ±5 % monthly).
