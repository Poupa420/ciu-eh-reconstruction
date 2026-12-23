# EH Energy Audit — What We Have and What We Need from CIU

**TL;DR**
1. EH has been **metered on CIU's ERTEK monitoring system since 2024**, and CIU says an EH audit report "already exists". Those two items alone turn this from an estimate into a real ASHRAE Level II audit.
2. We already have the geometry, weather, tariffs and published audit facts. What's missing is CIU's **bills/meter data, equipment nameplates and timetable**, which can't be found publicly.
3. One question decides the baseline: **is EH actually on the 600 kW gas VRF, or still on the old chiller + boilers?** The 2023 paper says VRF; CIU's 2019–2023 VRF lists omit EH, and its 2026 plans list EH as "to study for VRF".

Sources behind this list: `reports/energy_literature_review.md`, `reports/ciu_campus_energy_data.md`, `reports/audit_requirements_and_economics.md` (full 35-item ASHRAE 211 checklist), `reports/weather_amy_report.md`.

## 1. Already in hand (no need to ask)

| Item | Value / status | Source |
|---|---|---|
| Geometry, orientation, storeys, glazing per facade | 3-D model + IFC + EnergyPlus model, per-storey zones | this repo (V3) |
| Floor area | model 8,221 m² outline vs 8,286 m² reported | OSM + Akhgar 2023 |
| Construction year, occupancy | 2008; ~2,500 students + staff; 1,428 seats (FIBAA) | Akhgar 2023; FIBAA 2024 |
| Envelope (as audited by CIU, back-calculated from the paper's HAP table) | windows 1,292 m², walls 1,357 m², roof 2,762 m²; wall U ≈ 1.41, window U ≈ 3.34 W/m²K; roof U 1.867 → 0.335 after insulation | Akhgar 2023, Fig. 2, p.308 |
| HVAC (as published) | 500 kW water-cooled chiller COP 2 → 600 kW gas VRF COP > 4; LPG boilers ≈ 90–92 % efficient | Akhgar 2023 (VRF status disputed, see §3) |
| Lighting / appliances (counts) | 1,148 CFL → LED; ~200 appliances | Akhgar 2023 |
| End-use split (CIU audit) | 65 % AC / 8 % lighting / 24 % appliances / 3 % other | Akhgar 2023 |
| CIU's EH ECM tables | two different tables (paper vs 2021 SDG7 report) | see literature review |
| Campus energy (for benchmarking) | 2013: 7.30 GWh, 73.16 kWh/m²; 2022: 9.12 GWh, 59.48 kWh/m² (PV 1.93 GWh) | CIU Climate Action Plan 2024 |
| Weather | TMYx 2011–2025 (Lefkosa, Ercan) + actual-year hourly 2023–2025 (Open-Meteo ERA5) | `energy/weather/` |
| Electricity tariff | KIB-TEK tariff 16 "Universities": 12.0920 TL/kWh + 33.40 TL/kVA (from 1 Jun 2026); TOU 16.73 / 12.09 / 7.97 TL/kWh; summer peak 09–18 h | KIB-TEK tariff PDFs |
| Solar yield | 1,655 kWh/kWp/yr (optimum tilt), 1,495 at 10° | PVGIS |
| Academic calendar | 2024–25 and 2025–26 term dates | CIU calendar (archived) |
| Calibration criteria | monthly CV(RMSE) ≤ 15 %, NMBE ≤ ±5 % (ASHRAE Guideline 14) | ASHRAE G14 |

## 2. What only CIU can provide — ask in this order

| # | Item | Why it matters | Minimum acceptable form |
|---|---|---|---|
| 1 | **ERTEK meter export for EH, 2024 → today** | Calibration (G14) and the real baseline; peak-demand analysis | CSV of 15-min or hourly kWh (and kW), per meter |
| 2 | **36 months of electricity bills** for the meter(s) feeding EH | Annual baseline, demand (kVA) charges, cost analysis | Bill copies or a spreadsheet: kWh, kVA, TL per month |
| 3 | **LPG deliveries/invoices** attributable to EH (boilers, gas-engine VRF) | The second fuel; ~20 % of campus energy | Litres or kg per delivery + price |
| 4 | **CIU's existing EH audit report + HAP/SketchUp model** (Akhgar et al., SERC) | Avoids redoing work; resolves the two conflicting ECM tables | PDF + model files |
| 5 | **HVAC nameplates: chiller and/or VRF outdoor units, boilers, AHUs/FCUs, pumps** + photos | Settles the VRF question; efficiencies for every ECM | Nameplate photos or an equipment list |
| 6 | **Room timetable (EH, one full semester) + building opening hours** | Occupancy, lighting and HVAC schedules (biggest model uncertainty after HVAC) | Timetable export or PDF |
| 7 | **Thermostat / BMS setpoints and HVAC operating hours** | Directly drives cooling/heating energy | Screenshot or written list |
| 8 | **Floor plans (any scale) or a room list with areas** | Replaces the estimated interior layout; zoning | PDF/DWG, or a hand sketch per floor |
| 9 | **Lighting inventory with wattages + plug-load list** (the ~200 appliances) | Internal gains; LED / plug-load ECMs | Spreadsheet |
| 10 | **Retrofit dates and scope**: roof insulation, LED, VRF, pipe insulation, window works | Which years of bills are "before" vs "after" | List with month/year |
| 11 | **Wall and window construction** (drawings, or a site check: wall thickness at an opening, glass type, frame type) | U-values (currently back-calculated only) | Drawing detail or photos + tape measurements |
| 12 | **CIU's bulk LPG price and CIU's discount rate / investment criteria** | Financial analysis (NPV, payback) | Two numbers |
| 13 | **Water/DHW use** (if any in EH) | Completeness of the end-use split | Monthly m³ or "none" |

On site (one walk-through, ~2 h): photograph every plant nameplate, the BMS screens and the thermostat setpoints, measure 3–4 window sill/head heights and the storey heights at the stair, and note the glass type. That closes items 5, 7 and 11 without waiting for paperwork.

## 3. Contradictions to resolve (ask CIU directly)

1. **VRF installed in EH or not?** (paper vs CIU's VRF lists and 2026 plans). Until answered, both baselines are modelled (S0 chiller COP 2, S1 VRF COP 4).
2. **Which ECM table is right?** The paper's table vs the 2021 SDG7 table differ (e.g. roof insulation 60,000 vs 167,760 kWh/yr).
3. **Glazing area:** CIU's HAP model has 1,292 m² of windows; our photo-based model has 1,980 m². Floor plans or a facade measurement settle it. Until then the energy results carry this as the largest geometric uncertainty.
4. **Grid CO₂ factor:** CIU's own claims imply 0.24–0.25 kg/kWh, its PV portal 0.78 kg/kWh; no official North Cyprus value is published. Ask KIB-TEK for 2024 fuel use per power plant, or CIU for the factor it reports to GreenMetric.
5. **PV capacity:** "1.3 MWp" includes about 200 kWp off campus (Stonite factory); on campus is ~1.08 MWp.

## 4. What happens once the data arrives

1. Calibrate the EnergyPlus model to the ERTEK/bill data using the matching actual-year weather file (G14 monthly, hourly if interval data allows).
2. Produce the Level II report: benchmarking (EUI vs campus 59–73 kWh/m²), end-use breakdown, ECM list with savings, cost, simple payback and NPV at KIB-TEK tariffs, O&M measures and an M&V plan.
