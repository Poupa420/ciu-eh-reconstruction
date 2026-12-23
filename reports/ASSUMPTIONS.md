# Assumptions

> **TL;DR**
> 1. The footprint plan is real (OSM, cross-checked with Microsoft, Yandex and Sentinel-2).
> 2. Heights are **image-derived from single-view photo metrology** (scale = OSM NE end 14.93 m, ±~3 %): roof 12.30 m, parapet top 13.20 m (12.9–14.0). They are not surveyed.
> 3. Facade features come from your corner photos, CIU photos and CIU-tour drone panoramas. **Their depths and thicknesses are estimates.**
> 4. Interior: FIBAA rooms and areas are real; **where they sit, plus stairs, toilets and doors, is an ESTIMATED arrangement**.
> 5. Energy: roof U, lamp and appliance counts, and chiller/VRF COP are reported (Akhgar 2023). **Wall U, glazing, wattages, schedules, infiltration and setpoints are assumptions.**

**Do not use any value marked `estimated`, `provisional` or `assumption` as an audit measurement. Treat `image-derived` values as ± their metrology range.**

## Geometry (from `measurements/uncertainty_register.csv`)

| Parameter | Used | Range | Class | Basis |
|---|---|---|---|---|
| FFL L0 / L1 / L2 | 0.45 / 3.90 / 8.10 m | 0.15–0.75 / 3.6–4.2 / 7.8–8.5 | image-derived (L0 estimated) | Photo metrology (`height_metrology.md`); L0 from entrance steps |
| Roof slab top | 12.30 m | 12.0–12.8 | image-derived | Photo metrology |
| Upper floor-to-floor | 4.2 m | 3.95–4.4 | image-derived | Loggia repeat + tray spacing |
| Parapet | 0.9 m (top 13.20) | 0.6–1.2 | image-derived | Photo metrology |
| Upper glazing sill / height | 1.0 / 2.8 m | 0.8–1.2 / 2.6–3.0 | image-derived | ~1.1 m solid upstand; 2.7–2.95 m measured |
| Ground-floor ribbon sill / head | 0.5 / 2.5 m | 0.3–0.7 / 2.2–2.8 | estimated | Proportions from user photos |
| SE trays (L1 / L2 / roof) | 0.6 / 0.8 / 1.0 m deep, 0.6 m thick | 0.4–1.5 | image-derived / estimated | Photo 1, 2008 aerial |
| SE glass louvers (lean, rise) | 0.55, 0.85 m | 0.4–1.1 | image-derived | Photo 1 zoom |
| NE terrace depth | 5.0 m | 4.5–6.1 | image-derived | Metrology; pier at 9.6 m from the SE corner |
| Loggias (w × d) | 5.0 × 3.0 m | 4–6 × 2–4 | image-derived (depth estimated) | User photos |
| SE recessed bay depth | 3.0 m | 2.0–4.5 | image-derived | CIU-tour drone panos + 2008 aerial |
| NW opaque infill share | 0 % (continuous glazing on L1/L2) | 0–45 % | image-derived | User photo 2 + SDG 7 audit RGB (NW, 2021): flush ribbon glazing; the drone-view "panels" are internal blinds. **Open:** SDG 7 oblique shows a long SOLID L0 wall stretch on the NW side; not yet modelled (segment unknown) |
| Raised roof volume (w, h) | 6.0, 1.4 m | 4–8, 1–2 | image-derived | CIU-tour drone panos; function unknown |
| Rooftop boxes | 2, positions estimated | — | estimated | CIU-tour drone panos |
| SW porch | open corner cut-out, ~5.2 m wide | 4–7 | image-derived shape / estimated width | Photo metrology: no corner pier |
| Slab / wall thickness | 0.30 / 0.30 m | 0.2–0.4 | estimated | Typical RC |
| Clear ceiling | 3.0 m | 2.7–3.5 | estimated | Typical |
| Footprint position | — | ±6.85 m | verified | OSM vs Microsoft |
| Site ground elevation | 129.3 m | — | estimated | Copernicus 30 m DSM |

## Interior (estimated arrangement)
- Room **names, net areas, capacities**: FIBAA 2024. Real.
- Room **positions**, corridor position, stair cores, toilet blocks, light well, interior doors, partitions: **estimated**. No floor plans are publicly available.
- AMFI4 (353.7 m², 210 seats): listed in the EH table, but its level, and whether it is inside EH at all, is unconfirmed.

## Energy model assumptions
| Item | Value | Status |
|---|---|---|
| Roof U | 1.867 → 0.335 W/m²K | Reported |
| Wall U | 1.5 (bracket 0.6–2.2) | Assumption |
| Glazing U / SHGC | 3.0 / 0.60 (bracket 1.8/0.40 – 5.7/0.80) | Assumption |
| Lamps | 1,148 × 18 W CFL → 9 W LED | Count reported, wattage assumed |
| Appliances | 200 × 150 W, 15 % standby | Count reported, wattage assumed |
| Occupancy | 1,428 seats (FIBAA) on an academic schedule | Seats reported, schedule assumed |
| Infiltration | 0.5 ACH | Assumption |
| Setpoints | 20 / 24 °C occupied; 15 / 30 °C setback | Assumption |
| HVAC | Ideal loads + COP 2 (chiller) / COP 4 (VRF) | COP reported, system simplified |
| Zoning | 3 storey zones with exposed floors over the terrace/porch/bay and exposed ceilings under the loggias | Simplification |
| Ground temperatures | EPW 0.5 m values | Approximation (EnergyPlus warning 1 of 2) |
| Glass louvers | 50 % transmittance shading | Assumption |
| Zone volume | Z_L1 not fully enclosed (T-junctions at the terrace/loggia cut-outs); EnergyPlus volume fallback is exact | EnergyPlus warning 2 of 2 |
