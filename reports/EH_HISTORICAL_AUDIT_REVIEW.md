# EH building: review of the historical energy audits

Scope: every public document found that states an energy fact about CIU's Education and Humanities (EH) building, read at the source
(text and table images), plus the team's site notes. One row per claim, with page and confidence, is in
`reports/EH_ENERGY_EVIDENCE_MATRIX.csv` (ids E01 onward are used below).

## 1. Short answers

| Question | Answer |
|---|---|
| What is roof U = 1.867? | The roof **as audited** ("Current Roof U-Value"), Akhgar et al. 2023, p. 309, Table 1. The audit is dated 2020 in CIU's own timelines. It is a stated model input: the paper describes no in-situ U-value measurement. |
| What is roof U = 0.335? | The **proposed** roof ("Recommended Roof U-Value"), same table, after adding RSI 2.6 insulation. It is a design target, not a second measurement. |
| Which is true today? | **Unknown.** The paper says measures were implemented; CIU's later plans still schedule insulation. No completion date, photo or measurement of the EH roof was found, and the team has not inspected it. |
| Does the 2021 report give a roof U? | No. It gives only a costed "Roof insulation" proposal (167,760 kWh/yr). |
| Lighting inventory | 1,148 compact fluorescent lamps, no automation (2023 paper). No wattage or fixture list is published. LED conversion status is contradictory. |
| Chiller or VRF? | Audited plant: 500 kW water-cooled chiller, COP 2. The 2023 paper says it "was replaced" by a 600 kW gas-operated VRF, COP above 4. CIU's 2026 plans still list EH among buildings to *study* for VRF. **Current plant unconfirmed.** |
| Wall insulation | None: 32 cm brick and cement, seen by the team. |
| Wall and window U | Never published. Back-calculated from the audit's HAP table: wall about 1.41, window about 3.34 W/m2K. |
| Metered consumption for EH alone | **None published.** Not annual, monthly or hourly; not electricity, not LPG. |

## 2. Documents read

| Id | Document | Date | What it holds on EH |
|---|---|---|---|
| D1 | CIU, *Affordable and Clean Energy Report* (SDG 7) | PDF created 12 Nov 2021 | p. 2: audit summary as one image (sun path, ECM table, May load chart, thermograms). p. 3: a second building (section 5) |
| D2 | Akhgar, Soyer, Abbasoglu, *J. Sustainability Perspectives*, special issue, 305-313, doi:10.14710/jsp.2023.20714 | received 23 May, published 15 Nov 2023 | The only source for U-values, lamp count, plant size and COP, end-use split |
| D3 | FIBAA assessment report | decision 14 Jun 2024 | p. 102-103: room list, areas, seats. **No energy audit, U-value or consumption** |
| D4 | CIU, *SDG 7.2.5 Energy Wastage Identification* | Nov 2022 | Reuses the two D1 images; says audits covered EH and Soli |
| D5 | THE 7.2.5 fact file | Nov 2026 | Retypes the 2021 EH table; labels the second audit as Soli |
| D6 | THE 7.2.2 upgrade plan 2025-2030 | Nov 2026 | EH audit report "already prepared"; insulation and VRF planned 2027-2029 |
| D7 | THE 7.2.4 efficiency plan 2026-2030 | Nov 2026 | Same actions, with owners and status |
| D8 | THE 13.2.1 fact file | Nov 2026 | EH added to ERTEK monitoring in 2024 |
| D9 | CIU climate action plan | 2024 | Campus energy table; map marking EH "Resource Management Study Done" |
| D10 | CIU GreenMetric / sustainability reports | 2019-2025 | Campus percentages; timeline dates the EH audit to 2020 |
| D11 | CIU low-carbon energy use | 2024-25 | Campus statement that all roofs but one group are insulated |
| TEAM-SURVEY | Audit team site notes | Dec 2026 | Wall build-up, window type, unconditioned corridor, one-day room snapshot |

"Akhgar et al. 2023" and "the 2023 JSP paper" are **the same document**; the two local PDFs are byte-identical. They must not be counted
as two sources.

## 3. States by year. These must not be merged

| State | Roof | Lighting | Plant | Evidence |
|---|---|---|---|---|
| **A. As audited** (about 2020; published 2021 and 2023) | U 1.867 | 1,148 CFL | 500 kW chiller, COP 2 | D1, D2 |
| **B. Proposed or claimed after the measures** (2023 paper) | U 0.335 | LED | 600 kW gas VRF, COP above 4 | D2 only; no verification |
| **C. As planned by CIU in 2026** | insulation 2027-2029 | LED complete by 2027 | VRF to be studied 2027-2029 | D6, D7 |
| **D. As seen by the team** (Dec 2026) | not inspected | lights present, type not recorded | AC in use, type not recorded | TEAM-SURVEY |

State B is a scenario until someone checks the roof, the lamps and the plant. State D confirms none of B.

## 4. Findings in detail

### 4.1 Roof U-value
- Table 1 of D2 has three columns: recommended insulation RSI 2.6, current U 1.867, recommended U 0.335.
- The HAP load table (D2, Fig. 2) uses both numbers. Heating loss through 2,762 m2 of roof is 104,838 W before and 18,835 W after.
  Dividing by U x area gives 20.33 K and 20.36 K: the same design temperature difference. So 1.867 and 0.335 are the *before* and
  *after* inputs of one simulation.
- Small inconsistency: 1/1.867 + 2.6 gives U = 0.319, not 0.335. The printed target corresponds to about RSI 2.45.
- Wall and window heating losses are identical before and after, so the simulated "envelope insulation" was **roof only**.
- Whether it was built: D2 says the material "was selected to apply", that measures "are being implemented", and that Table 2 lists ECMs
  "that were implemented in EHB". D11 (2024-25) and D8 (2026) claim all campus roofs except the Teachers' Accommodation. D7 (2026) says 52 % of
  academic-zone roofs, and D6 plans insulation for all buildings in 2027-2029. None but D2 names EH as done.

### 4.2 Lighting
- 1,148 CFLs, no automatic control (D2). Wattage is missing, so any lighting kWh for EH is an assumption.
- LED saving: 11,625 kWh/yr (D1, 2021) against 33,000 kWh/yr (D2, 2023); cost $8,155 against $3,000.
- LED share of the campus: about 45 % in 2022 (D2), 100 % (D11), and a target still open for 2026-2027 (D6).

### 4.3 Cooling and heating plant
- The simulated May zone conditioning load is about 540-565 kW (D1), above the 500 kW chiller. No measured load is given.
- "COP more than 4" for a *gas-operated* VRF has no stated basis. Gas-engine units are normally far lower on a fuel basis, so the figure
  may not be comparable with the chiller's COP 2. The LPG the unit would burn is not reported.
- VRF building lists from 2019 to 2025 never name EH (D10).
- Heating: one flue-gas test shows about 90-92 % steady efficiency (read from the chart). Fuel, size and number of boilers are not stated.

### 4.4 Envelope
| Element | Area in HAP | U | Origin |
|---|---|---|---|
| Roof | 2,762 m2 | 1.867 | printed |
| Wall | 1,357 m2 | about 1.41 | derived: 38,868 W / (1,357 x 20.33 K) |
| Window | 1,292 m2 | about 3.34 | derived: 87,718 W / (1,292 x 20.33 K) |

Uninsulated 32 cm brickwork is consistent with a U near 1.4. A window U near 3.3 fits plain aluminium frames with double glazing, which CIU
claims for the whole campus; the glass at EH has not been identified on site.

### 4.5 The savings tables disagree
| Measure | D1 (2021), kWh/yr | D2 (2023), kWh/yr |
|---|---|---|
| Roof + pipe insulation | 167,760 + 5,054 = 172,814 | 60,000 |
| LED | 11,625 | 33,000 |
| Windows | 52,344 (negative NPV) | not listed |
| Appliances | not listed | 26,600 |
| VRF | not listed | 385,440 |
| PV | 480,000 (generation, not a saving) | not listed |

All are calculated. No post-retrofit measurement was found. D2 prices every row at $0.20/kWh; its LED payback (1.9 yr) does not follow
from its own cost and saving (0.45 yr). The 716,783 kWh total in D5 adds PV generation to savings and should not be quoted as a saving.

### 4.6 The equipment table on p. 3 of the SDG 7 report is not EH
Checked on the original image. It is the **Soli building**:
- D5 (p. 6 and 9) names it as the Soli inventory, 47,593 kWh a year.
- It lists 252 lamps on four floors, a kitchen, a washing machine, an aquarium and 11 PCs. EH has 1,148 lamps and three storeys.
- The slide is headed "commercial buildings"; the EH slide is headed "educational buildings".
- The rows sum to 49,197 kWh, not 47,593 (3 % apart). The end-use shares (54/26/15/5) follow from the rows.

Its 18 W and 10 W lamps, LG VRF units and end-use shares must not be used for EH. EH's own split (D2, Fig. 6) is 65 % air conditioning,
8 % lighting, 24 % appliances, 3 % other, with no kWh total and no statement of whether it covers electricity or all energy.

### 4.7 Consumption
No EH kWh is printed anywhere. D2 says trends "for previous years were calculated" but shows none. D1's 26,025 GJ for 141,260 m2 (2019)
and D9's 73.16 (2013) and 59.48 kWh/m2 (2022) are **campus** figures and are not a stand-in for EH. EH has been in the ERTEK
monitoring system since 2024 (D8), so measured data should exist inside CIU.

## 5. Conflicts that matter most
1. VRF installed (D2) or still to be studied (D6, D7).
2. Roof insulated (D2, D8, D11) or planned (D6, D7).
3. Insulation saving 172,814 or 60,000 kWh/yr.
4. LED complete (D11) or under way (D6).
5. "2-story" (D2) against three listed floors (D3, team). Probably floors above ground.

## 6. Missing
- The EH audit report itself, and its HAP file.
- EH electricity, LPG and ERTEK data; bills; peak demand.
- Roof build-up and any proof of insulation; glass type; air-tightness test.
- Lamp types and wattage; appliance list; measured lux and air-quality values.
- Plant nameplates, commissioning records, set-points, schedules, ventilation rates.
- Post-retrofit measurement of any measure.

Web search (Dec 2026, English and Turkish) for further EH or CIU building audits, theses or VRF news found only D2 and the CIU documents
above. Nothing behind a paywall was accessed.
