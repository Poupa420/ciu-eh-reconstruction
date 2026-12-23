# CIU campus energy and sustainability data (official and semi-official sources)

Compiled 2026-12-21. Scope: Cyprus International University (CIU), Haspolat campus, with a focus on the Education and Humanities building (EH / "EHB" / "Education and Humanities Center").
Every number below is quoted from a public CIU document or the UI GreenMetric site. Rows marked **derived** are arithmetic on quoted numbers. Rows marked **chart-read** are estimates read off a bar chart, about ±50 MWh. Nothing is invented. Where a value was not found, the cell says so.

Raw copies are in `data/raw/web/ciu_sustainability/`: PDFs, HTML, `txt/` (pdftotext output), `img/` (page renders of tables that exist only as images), and `greenmetric/` (official ranking tables).

Abbreviations: **GM** = UI GreenMetric. **THE** = Times Higher Education Impact Rankings. **SERC** = Sustainable Energy Research Center. **ERTEK** = the building-monitoring equipment vendor named by CIU.

---

## 1. Headline findings for the EH model

1. **EH is the audited reference building.** CIU audits one building a year. The audits documented so far are EH and the Soli accommodation block. The EH audit (in the 2021 SDG 7 report) gives:
   - a sun-path model;
   - thermal images;
   - an hourly May load profile;
   - a costed ECM table (§6).
2. **EH has been metered by ERTEK since 2024.** THE 13.2.1 fact file (2026) says: "ERTEK equipment supports smart monitoring and control; CIU states that the EH Building was added in 2024 and the new dormitories in 2025." Measured EH data therefore exists inside CIU. It is not public, so it has to be requested from SERC or Campus Management.
3. **EH's HVAC status is contradicted (C1).**
   - Akhgar et al. 2023 says the 500 kW water-cooled chiller in EH "was replaced by" a 600 kW gas VRF.
   - CIU's 2025–2030 plans (THE 7.2.2 and 7.2.4, 2026) still list EH as a building where VRF is to be studied in 2027–2029.
   - No GM report (2019–2025) includes EH in its list of VRF buildings.
4. **There is campus energy data for only four years:**
   - 2013: 7.30 GWh;
   - 2019: 26,025 GJ (7.23 GWh, derived);
   - 2022: 9.12 GWh, of which 7.08 GWh is electricity;
   - 2025: projection only.
   No year-by-year electricity series is published. GreenMetric raw indicator values (kWh per year, kWh per person) are not public; only the category scores are.

---

## 2. Campus energy by year

| Year | Metric | Value | Unit | Scope | Source / quote |
|---|---|---|---|---|---|
| 2013 | Electricity, all grid ("Conventional") | 4,485,574.00 | kWh | campus | Climate Action Plan 2024 p.6 table, reproduced as Evidence B in THE 13.4.1 FactFile p.13. https://ciu.edu.tr/sites/default/files/2026-11/THE_13.4.1_Carbon_Neutral_Commitment_FactFile.pdf (render: `img/the1341_evidenceB_table-13.png`) |
| 2013 | LPG | 2,814,613.50 | kWh | campus | same table |
| 2013 | Total energy | 7,300,187.50 | kWh | campus | same table. 13.4.1 text: "Baseline year of CIU's energy table: 7.30 million kWh of energy, 0.71 tonnes net CO₂ per person." |
| 2013 | Energy per area | 73.16 | kWh/m² | campus | same table |
| 2013 | Net energy per capita / net CO₂ per capita | 1,178.40 / 0.71 | kWh / t | campus | same table |
| 2013 | Implied floor area / implied population | 99,784 / 6,195 | m² / persons | campus | **derived** (total ÷ per-m²; total ÷ per-capita) |
| 2019 | Total energy | 26,025 | GJ | campus | SDG 7 report 2021 p.4: "The total energy usage of CIU Campus for the academic year 2019 was 26025 Gj for total campus building area of 141,260 m2." https://www.ciu.edu.tr/sites/default/files/2022-06/SDG%207%20Clean%20and%20Affordable%20Energy%20Report.pdf |
| 2019 | Total energy / intensity | 7,229,167 / 51.2 | kWh / kWh/m² | campus | **derived** (26,025 GJ ÷ 3.6; ÷ 141,260 m²) |
| 2022 | Electricity, grid | 5,148,520.00 | kWh | campus | Evidence B table (as for 2013) |
| 2022 | Electricity, renewable (PV) | 1,929,789.00 | kWh | campus | same table |
| 2022 | Total electricity | 7,078,309.00 | kWh | campus | same table |
| 2022 | LPG | 2,040,882.00 | kWh | campus | same table |
| 2022 | Total energy | 9,119,191.00 | kWh | campus | same table |
| 2022 | Energy per area | 59.48 | kWh/m² | campus | same table |
| 2022 | Net energy per capita / net CO₂ per capita | 639.94 / 0.44 | kWh / t | campus | same table |
| 2022 | PV share of electricity / of total energy | 27.3 % / 21.2 % | – | campus | **derived**. 13.4.1 text: "CIU's table shows 1.93 million kWh of PV as 27% of electricity in 2022" |
| 2022 | Implied floor area / implied population | 153,315 / 14,250 | m² / persons | campus | **derived** |
| 2025 (projection) | Total electricity / RE electricity / LPG / total | 6,370,478.10 / 6,521,789.00 / 1,836,793.80 / 8,207,271.90 | kWh | campus | same table, row "After Biogas Plant (600 kW) Commissioning (2025)". **This is a projection, not a measurement.** |
| 2025 (projection) | Energy per area / net CO₂ per capita | 53.53 / 0.03 | kWh/m² / t | campus | same table |
| ~2013–2022 | Energy mix | LPG 24 %, electricity 76 % | – | campus | Akhgar, Soyer & Abbasoglu 2023 (J. Sustain. Perspect.): "The share of LPG and Electricity over the past 10 years is 24% and 76%" (`data/raw/web/jsp2023/`) |
| 2030 target | Energy use intensity | −20 % vs the 2025 baseline | – | campus | THE 7.2.4 Energy Efficiency Plan 2026–2030: "sets a 20% reduction in energy use intensity by 2030 against a 2025 baseline". https://ciu.edu.tr/sites/default/files/2026-11/THE_7.2.4-Energy-Efficiency-Plan.pdf |
| 2030 target | Energy per area | ≤ 50 | kWh/m² | campus | THE 13.3.2: "Hold at or below 50 kWh per square metre once the biogas plant runs." https://ciu.edu.tr/sites/default/files/2026-11/THE_13.3.2_Climate_Action_Plan_FactFile.pdf |

Campus building area as stated by each source:
- 141,260 m² (2019, SDG 7 report);
- "around 120,000 m² of closed building area" (Akhgar 2023);
- 149,480 m² (THE 13.3.2: "smart-building floor area stated as 119,620 of 149,480 m² (80%)");
- about 153,300 m² implied by the Evidence B table for 2022 and 2025 (derived).

---

## 3. Renewable generation

### 3.1 PV, 1.3 MWp (SERC project, started 2015)

| Period | Value | Unit | Type | Source / quote |
|---|---|---|---|---|
| Capacity | 1.3 | MWp | stated | Carbon reduction 2024 (GreenMetric evidence 7.2.3): "With a total installed capacity of 1.3 MWp". https://ciu.edu.tr/sites/default/files/2025-11/ciu-carbon-reduction-2024.pdf |
| Capacity by array, newer documents | Arena carport 100, Roof 100, ST carport 135, Land 750, Stonite 200, Façade 21 (sum 1,306) | kW | stated | same PDF p.2–3, and 13.4.1 Evidence J |
| Capacity by array, GM reports 2019–2021 | 298.64 / 746.48 / 235.29 (sum 1,280.41) | kWp | stated | GM report 2019 p.~5. https://www.ciu.edu.tr/sites/default/files/2022-06/ciu-sustainability-greenmetric-report-2019.pdf |
| Land (Arazi) array, lifetime | 746.48 kWp, commissioned 19 Feb 2016, 10.993 GWh total generated | – | stated (SunnyPortal screenshot) | THE 13.2.1 p.5. https://ciu.edu.tr/sites/default/files/2026-11/THE_13.2.1_Low-carbon_energy_measurement_FactFile.pdf |
| 2017–18 | ≈1.91 | GWh | chart-read | PV Production (kWh) chart: carbon reduction 2024 p.3, and 13.4.1 p.11 (`img/the1341_pv_chart-11.png`) |
| 2018–19 | ≈1.72 | GWh | chart-read | same chart |
| 2019–20 | ≈1.86 | GWh | chart-read | same chart |
| 2020–21 | ≈1.71 | GWh | chart-read | same chart |
| 2021–22 | ≈1.93 | GWh | chart-read | same chart |
| Calendar 2022 | 1,929,789 | kWh | stated | Evidence B table |
| 2022–23 | 1,940,000 | kWh | stated | THE 7.2.2: "1,940,000 kWh generated in the 2022–2023" (also in the Climate Action Plan 2024, per 13.4.1) |
| 2023–24 | ≈1.93 | GWh | chart-read | same chart |
| 2024–25 | 1,876,143 | kWh | stated | carbon reduction 2024: "During the 2024–2025 academic year alone, the system generated approximately 1,876,143 kWh of clean electricity" |
| Share of campus energy | "around 30 %" | – | stated | SDG 7 page: "Currently, the University generates around 30 % of its energy through renewable energy resources and plans to increase It to 100% after the biogas project is completed … by the end of 2025." https://ciu.edu.tr/en/about-us/impact/sustainability/sustainable-development-goals/affordable-and-clean-energy |
| Share, 2021 report | "around 40%" | – | stated | SDG 7 report 2021 p.7 |

THE 13.2.1 sums up the chart this way: "roughly 1.7 to 1.9 million kWh a year across the eight years".
No PV expansion beyond 1.3 MWp was found. THE 7.2.2 sets the target "On-site solar PV capacity: To be set after audits, 2030".

### 3.2 Other renewables and the CHP

| Item | Value | Year | Source / quote |
|---|---|---|---|
| Solar thermal, residential zones | >300 panels; "almost equal to 2268 MWh in a year". Other documents write it as "2.268 MWh". | 2021–2025 | low-carbon energy use 2024: https://ciu.edu.tr/sites/default/files/2025-11/ciu-low-carbon-energy-use-2024.pdf ; SDG 7 report 2021 |
| Wind turbine, 2 kW, storage building | ~1,352 kWh in the reporting period | 2025–26 | THE 13.2.1 / 13.4.1 |
| CHP, 800 kW (biogas-ready) | Test run: 15,289 kWh in 22 h, fed to the grid. Also "about 233,500 kWh in a two-week test". "Potential of more than 7 million kWh a year if run continuously; this is a potential figure, not a measured one." | 2024–26 | carbon reduction 2024; THE 13.2.1 |
| Biogas plant | 411 m³/h. 1,169 kW electrical (older documents) or "600 kW electrical capacity" (GM 2025 report), plus ~500–700 kW heat. 615 t CO₂/yr (2024–25 reports) or 3,000 t (2023 report). Completion "pushed to 2026" (carbon reduction 2024), "now due 2027" (THE 13.3.2). Not yet operating. | – | as cited |

---

## 4. Efficiency programme status (campus share, as stated)

All values are self-reported percentages from GreenMetric or THE evidence. The percentages are of "buildings" or of "building area" as worded in each source.

| Measure | 2019 (GM rpt 2019) | 2020/21 (GM rpt 2020, SR 2021) | 2022–23 (SR 2023, both versions) | 2024 (SR 2024) | 2024–25 (low-carbon 2024 / SR 2025) | 2026 (THE plans) |
|---|---|---|---|---|---|---|
| LED lighting | 22,508 m² (ST, SSC, Restaurant, Rectorate, Medical) | "All buildings … smart lighting … LED" 100 % | 100 % smart lighting; Akhgar: "LED has reached almost 45% across the whole campus in 2022" | 100 % | "100 % of total building area is lit by LED lighting and lamps. INCLUDING EXTERIOR LIGHTS" | T3: LED 100 % by 2027 ("Complete the transition to LED", A6, planned) |
| VRF / efficient HVAC | 60,000 m² (ST, Çevik Uraz, Arena, SSC, Soli, Rectorate, Int. Center, Student Union) | 68 % (same 60,000 m²) | 70 % (60,000 m², or 70,000 m² in one version); Akhgar: VRF "around 35% in 2022" | 70 % | 85 % "conditioned by VRF, Solar Chimney … Air Handling Units"; SR 2025: 100 % (same 60,000 m² list) | A11: "study Arts and Social Sciences, Education and Humanities, the Rectorate and the Library next", 2027–2029, planned |
| Roof thermal insulation | ">90% of the total buildings (Academic Zone)" | 52 % | 52 % (target 75 % by end-2025) | 52 % | 95 % ("all new buildings … more than 60% of old"); "insulation to all the roofs … except the Teachers Accommodation" in 2024–25 | 7.2.4: "52% now; all buildings 2029" |
| Automation / sensors | – | 50 % | 50 % (labelled "75% Automation" in one version) | 50 % | 75 % of area sensor-controlled; SR 2025: 60 % automation | 60 % now, 100 % by 2029 (T5) |
| Energy monitoring / metering | "meters for all the campus buildings" (water) | 75 % | 75 %; "100% energy monitoring" | 75 % / 100 % | SR 2025: 85 % monitoring and management; "All the buildings … equipped with energy (Electricity & LPG) meters" | T2: smart / sub-meters on central monitoring 100 % by 2027. ERTEK covers 17 building groups (13.4.1). EH added 2024. |
| Double glazing | – | 100 % | 100 % | 100 % | 100 % | 100 % |
| High-efficiency (Energy Star / A+) equipment | – | 80 % | 80 % | 80 % | 85 % (low-carbon 2024), 80 % (SR 2025) | – |
| Natural daylighting | – | 60 % | 60 % | 60 % | 68 % / 60 % | – |
| Shading | – | 55 % | – | – | 70 % | – |
| Campus average EE score | – | – | – | – | "84.75 % for whole campus" | – |

Source URLs:
- GM rpt 2019: https://www.ciu.edu.tr/sites/default/files/2022-06/ciu-sustainability-greenmetric-report-2019.pdf
- GM rpt 2020: https://www.ciu.edu.tr/sites/default/files/2022-06/CIU-GreenMetric-Sustainability%20Report-20.pdf
- SR 2021: https://ciu.edu.tr/sites/default/files/2022-10/ciu_sustainability-report-2021.pdf
- SR 2023: https://ciu.edu.tr/sites/default/files/2023-10/CIU-Sustainability-Report-2023-.pdf and https://www.ciu.edu.tr/sites/default/files/2024-10/ciu-sustainability-report-2023_0.pdf
- SR 2024: https://ciu.edu.tr/sites/default/files/2025-10/ciu-sustainability-report-2024.pdf
- SR 2025: https://ciu.edu.tr/sites/default/files/2026-07/sustainability-report-2025.pdf
- low-carbon 2024 (THE 13.2.2 evidence): https://ciu.edu.tr/sites/default/files/2025-11/ciu-low-carbon-energy-use-2024.pdf
- THE 7.2.2: https://ciu.edu.tr/sites/default/files/2026-11/THE_7.2.2_Building_upgrade_plan_FactFile.pdf
- THE 7.2.4: https://ciu.edu.tr/sites/default/files/2026-11/THE_7.2.4-Energy-Efficiency-Plan.pdf

---

## 5. UI GreenMetric scores (official tables, uigreenmetric.com)

| GM edition | World rank | Total | SI (/1500) | **EC (/2100)** | WS (/1800) | WR (/1000) | TR (/1800) | ED (/1800) |
|---|---|---|---|---|---|---|---|---|
| 2019 | 220 | 5975 | 850 | **1400** | 975 | 575 | 1200 | 975 |
| 2020 | 148 | 7150 | 975 | **1400** | 1125 | 825 | 1475 | 1350 |
| 2021 | 112 | 7700 | 1125 | **1350** | 1350 | 900 | 1550 | 1425 |
| 2022 | 71 | 8350 | 1250 | **1575** | 1425 | 1000 | 1450 | 1650 |
| 2023 | 69 | 8575 | 1350 | **1550** | 1500 | 1000 | 1525 | 1650 |
| 2024 | 64 | 8700 | 1325 | **1575** | 1500 | 1000 | 1625 | 1675 |
| 2025 | 55 (TR 3, Europe 22) | 8825 | 1300 | **1725** | 1575 | 1000 | 1612.5 | 1612.5 |

- Source: `https://uigreenmetric.com/rankings/university/overall-rankings-YYYY`, saved as `greenmetric/overall_YYYY.html`.
- The SR 2025 report gives the Energy and Climate category rank as "162nd, Türkiye: 14th, Cyprus: 1st — Energy and Climate Score: 1725 out of 2100".
- **GM submission values are not published**: electricity kWh per year, kWh per person, renewable production, GHG footprint. The CIU reports list only the indicator names, e.g. "The total electricity usage divided by total campus population".
- THE Impact Rankings 2025: overall 301–400; SDG 7 (Affordable and Clean Energy) 101–200. Source: https://ciu.edu.tr/en/news/ciu-continues-its-rise-impact-rankings (20 June 2025). An older CIU news item states SDG 7 rank 45th in an earlier edition: https://chinese.ciu.edu.tr/en/news/ciu-ranked-world-university-rankings

---

## 6. Building-level data for EH

| Item | Value | Year | Source / quote |
|---|---|---|---|
| Audit | "Annually, we conduct an audit of one of the university's buildings. This year we inspected the EH building" | 2021 report (audit year ~2019–21) | SDG 7 report 2021 p.2 (`img/sdg7_2021_p-03.png`) |
| ECM: roof insulation | 167,760 kWh/yr; $18,516/yr; cost $33,144; NPV $82,581; payback 1.52 yr | same | `img/sdg7_2021_eh_audit_table-03.png`; reprinted in THE 7.2.5 |
| ECM: pipe insulation | 5,054 kWh/yr; $812; $1,950; NPV $2,110; 2.4 yr | same | same |
| ECM: LED replacement | 11,625 kWh/yr; $2,548; $8,155; NPV $4,159; 3.2 yr | same | same |
| ECM: PV installation | 480,000 kWh/yr; $76,800; $300,000; NPV $176,160; 3.9 yr | same | same |
| ECM: window replacement | 52,344 kWh/yr; $5,536; $120,000; NPV −$86,935; 22.4 yr | same | same. THE 7.2.5: "negative net present value … not" recommended |
| Simulated hourly load, May (HAP) | Zone conditioning ≈540–565 kW from 10:00 to 17:00 and 0 outside that window. Zone sensible ≈65 kW (04:00) to ≈475 kW (16:00). | same | chart-read, same figure. **Implies an HVAC operating window of about 09/10:00–17/18:00.** |
| Ongoing monitoring | ERTEK monitoring of EH from 2024 | 2024– | THE 13.2.1 p.5 (quoted in §1) |
| Audit report | "starting with the Education and Humanities Center, where a report is already prepared" (A3, 2025–2026) | 2026 | THE 7.2.2; THE 7.2.4 E1 "In progress" |
| Planned HVAC change | "Replace HVAC with VRF and smart systems: Arts and Social Sciences, Education and Humanities, Rectorate and Library studied first", 2027–2029, planned | 2026 | THE 7.2.4 E6; THE 7.2.2 A11 |
| Floor area, occupancy, HVAC (paper) | 8,286 m²; ~2,500 users; roof U 1.867 → 0.335 W/m²K; 1,148 CFL → LED; 500 kW chiller (COP 2) → 600 kW gas VRF (COP > 4); end use 65 % AC / 8 % lighting / 24 % appliances / 3 % other | 2023 | Akhgar et al. 2023 (already in S07). Its ECM table differs from CIU's 2021 table: envelope 60,000, appliances 26,600, LED 33,000, VRF 385,440 kWh |
| Not EH | The appliance inventory "Total Consumption 47,593 kWh in Year" (54 % cooling + heating, 5 % lighting) belongs to the **Soli accommodation building**. THE 7.2.5 says: "47,593 kWh — Annual use of audited Soli Building equipment". It sits on p.3 of the 2021 SDG 7 report right after the EH page. **Do not use it for EH.** | – | THE 7.2.5: https://ciu.edu.tr/sites/default/files/2026-11/THE_7.2.5_Energy_wastage_identification_FactFile.pdf |
| Not found | EH metered kWh, EH floor area in CIU documents, room timetable, setpoints, BMS trend logs | – | – |

---

## 7. Calendar and schedules

### 7.1 Academic calendar (undergraduate, main campus; excludes the Medicine phases)

| Item | 2024–25 | 2025–26 | 2026–27 (current page) |
|---|---|---|---|
| Fall: first day of classes | 23 Sep 2024 | 22 Sep 2025 | 21 Sep 2026 |
| Fall: midterms | 9–20 Nov 2024 | 10–21 Nov 2025 | 9–20 Nov 2026 |
| Fall: last day of classes | 31 Dec 2024 | 31 Dec 2025 | (not shown in excerpt) |
| Fall: finals | 4–14 Jan 2025 | 5–16 Jan 2026 | – |
| Fall: re-sits | 23–25 Jan 2025 | 26–28 Jan 2026 | 25–27 Jan 2027 |
| Spring: first day | 3 Feb 2025 | 9 Feb 2026 | 8 Feb 2027 |
| Spring: midterms | 5–15 Apr 2025 | 30 Mar–10 Apr 2026 | 29 Mar–9 Apr 2027 |
| Spring: last day of classes | 16 May 2025 | 22 May 2026 | – |
| Spring: finals | 20–30 May 2025 | 1–12 Jun 2026 | – |
| Spring: re-sits | 16–18 Jun 2025 | 22–24 Jun 2026 | 21–23 Jun 2027 |
| Summer school | 23 Jun – 8 Aug 2025 (finals 11–13 Aug) | 29 Jun – 14 Aug 2026 (finals 17–19 Aug) | starts 28 Jun 2027 |
| Holidays | 14 Sep (religious), 29 Oct, 15 Nov, 1 Jan, 30 Mar–1 Apr (religious), 23 Apr, 1 May, 19 May, 6–9 Jun (religious), 20 Jul, 1 Aug, 30 Aug | 4 Sep (religious), 29 Oct, 15 Nov, 1 Jan, 20–22 Mar (religious), 23 Apr, 1 May, … | 25 Aug, 29 Oct, 15 Nov, 1 Jan, 9–11 Mar, 1 May, 19 May, 20 Jul, 14 Aug, 30 Aug |

Sources:
- 2024–25 and 2025–26 are Wayback captures of https://ciu.edu.tr/en/study/academic-calendar (20241104231553 and 20251215050530), saved as `academic-calendar_wayback_*.html`.
- 2026–27 is the live page, saved as `en_study_academic-calendar.html`.

### 7.2 Daily hours

| Item | Value | Source |
|---|---|---|
| Library, semester | 08:30–24:00 on weekdays, 10:00–22:00 at weekends | FIBAA 2024 report (`data/raw/web/fibaa/`): "The library is open between 08:30 to 24:00 (during weekdays), 10:00 to 22:00 (weekends) during the semester, and between 09:00 to 17:00 (weekdays) and it is closed in the weekends during the summer semester." |
| Shuttle, campus to city | 07:00–19:45 daily (SR 2025). 08:00–22:00 (FIBAA 2024). 07:00–00:30 (GM 2019). | as cited |
| EH HVAC window (simulated) | ~10:00–17:00 conditioning in the May HAP run | §6 |
| Class period grid (e.g. 08:30 start, 50-min slots), EH room timetable | **Not found publicly**. The SIS timetable needs a login. | – |

---

## 8. Contradictions and gaps

**C1. HVAC in EH.**
- Akhgar 2023 says the chiller "was replaced by" a 600 kW gas VRF, and calls its ECM table measures "implemented in EHB".
- CIU's 2026 THE plans (7.2.2 A11, 7.2.4 E6) still list EH among the buildings to *study* for VRF in 2027–2029.
- The GM VRF building list for 2019–2025 never names EH.
- Treat EH's current plant as **unconfirmed**. The model should carry both variants (chiller COP 2 and VRF COP 4) until a site check.

**C2. EH ECM tables disagree.**
- CIU 2021 report: roof 167,760, LED 11,625, PV 480,000 kWh.
- Akhgar 2023: envelope + pipe 60,000, LED 33,000, VRF 385,440 kWh.
- Both put $300,000 and a 3.9-yr payback on their largest item: PV in one, VRF in the other.

**C3. LED coverage.**
- GM reports say 100 % from 2020.
- Akhgar says "almost 45% across the whole campus in 2022".
- THE 7.2.2 sets "Share of lighting converted to LED 100%" as a *2027 target*, and A6 "Complete the transition to LED" is "Planned".

**C4. VRF coverage.**
- 2021: 68 %; 2023–24: 70 %; low-carbon 2024: 85 %; SR 2025: 100 %. All of these sit on the same unchanged 60,000 m² list. One 2023 version says 70,000 m².
- Akhgar gives 35 % of building area in 2022.
- 60,000 m² against a 141,000–153,000 m² campus is about 40 %, not 100 % (derived).

**C5. Roof insulation.**
- GM 2019: >90 %.
- 2021–2025: 52 %.
- Low-carbon 2024: 95 %.

**C6. Campus building area.**
- 120,000 m² (Akhgar); 141,260 m² (2019); 149,480 m² (THE 13.3.2).
- Implied by the Evidence B table: about 99,800 m² for 2013 and about 153,300 m² for 2022.

**C7. PV capacity and scope.**
- The "1.3 MWp" total (1,306 kW) includes **Stonite 200 kW, a rooftop system on a local factory** that CIU installed as an industry service (SDG 7 report: "For Stonite … 200kW solar PV system is installed to the roof of the factory").
- On-campus capacity is therefore about 1,106 kW (derived).
- The PV production chart includes a STONITE series. Annual "campus" PV kWh therefore probably includes off-site generation.
- THE 13.4.1 also notes that the 2021 array list (100 + 100 + 135 + 750) sums to 1,085 kW.

**C8. Renewable share.**
- "around 40%" (2021 report); "around 30 %" (SDG 7 page, Climate Action Plan); 27 % of electricity in 2022 (table).
- Measured on total energy including LPG, the 2022 share is 21 % (derived).

**C9. Projection labelled as a year.**
- The 2025 row (RE 6.52 GWh, CO₂ 0.03 t per person) is a projection that assumed the biogas plant would be running.
- The plant was not commissioned. Completion moved to 2026 and then "now due 2027".
- **Do not use the 2025 row as measured data.**

**C10. Solar thermal yield.** Written as both "2.268 MWh" and "2268 MWh" per year. These differ by 1,000×.

**C11. GM 2025 total.** The official table gives 8,825. CIU news (10 Mar 2026) says "a score of 8,925 points" and calls the edition "2026".

**C12. Biogas electrical size.** Given as 1,169 kW, 1,560 kW peak (2023), or 600 kW (SR 2025, Akhgar). CO₂ savings given as 615, 2,500 or 3,000 t/yr.

**Gaps (not public, request from CIU SERC or Campus Management):**
- annual campus electricity and LPG for 2014–2021 and 2023–2025;
- EH metered electricity and LPG (ERTEK from 2024) and monthly bills;
- EH HVAC as-built (chiller or VRF, capacities, setpoints) and operating hours;
- EH room timetable and occupancy counts;
- the 2025 baseline report (THE 7.2.2 A2);
- the full "Education and Humanities Center" audit report referenced in 7.2.2;
- GreenMetric submission values (kWh per year, kWh per person, CO₂ footprint);
- the class period grid.
