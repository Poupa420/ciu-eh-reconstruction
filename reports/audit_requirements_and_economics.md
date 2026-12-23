# CIU EH Building: Level II Audit Data Requirements and TRNC Economic Inputs

Prepared 2026-12-21. Scope: ASHRAE Standard 211-2018 Level 2 audit of the Education & Humanities (EH) building, Cyprus International University, plus a calibrated EnergyPlus model to ASHRAE Guideline 14.

**Status of the current model.** It is built only from public data and is **not** calibrated (see `energy_readiness_report.md`). The checklist in §A is what we must get from CIU before we can call the work a Level 2 audit.

Conventions:
- **Verified** = read from the primary source linked.
- **Secondary** = press or social-media report of an official decision; the official text was not read.
- **Derived** = our own arithmetic on verified inputs (formula shown).
- **UNVERIFIED** = no source found; the value must come from CIU or the agency.

---

## A. Level II data request checklist (send to CIU)

### A.0 Sources for the requirements

| Ref | Source | Used for |
|---|---|---|
| R1 | ANSI/ASHRAE/ACCA Std 211-2018. Clause-by-clause Level 2 requirements as reproduced in NYSERDA, *FlexTech Report and ASHRAE Energy Audit Requirement Comparison*: https://www.nyserda.ny.gov/-/media/Project/Nyserda/Files/Programs/FlexTech/FlexTech-Report-and-ASHRAE-Energy-Audit-Requirement-Comparison.pdf | Clauses 6.2.1–6.2.7, Appendix D outline |
| R2 | ASHRAE 211-2018 mandatory reporting forms (Normative Annex C): https://xp20.ashrae.org/211-2018/ (xlsx download) | Report forms we must fill in |
| R3 | ASHRAE Std 211 product page / preview: https://www.ashrae.org/technical-resources/bookstore/standards-180-and-211 | Scope of Levels 1–3 |
| R4 | prEN 16247-2:2020 (buildings) §5.3 "Collecting data", public sample: https://cdn.standards.iteh.ai/samples/69586/ce2c56a12ca14c68886969303be553c4/oSIST-prEN-16247-2-2020.pdf. EN 16247-2:2022 is the published edition; we read only the 2020 draft sample. | Data list, 3-year change history |
| R5 | US DOE FEMP *M&V Guidelines* 4.0 (https://www.energy.gov/documents/mvguide40pdf) and 5.0 (https://www.energy.gov/sites/default/files/2024-10/mv_guide_5_0.pdf), §4.5 Option D | Calibration criteria, M&V plan |
| R6 | ISO 50002 (energy audits). Not read; no public text obtained. Treated only as consistent with R4. | — |
| R7 | Akhgar, Soyer & Abbasoglu 2023, *J. Sustain. Perspect.* 3(3):305–313, doi:10.14710/jsp.2023.20714 | What CIU already holds (HAP model, audit, ECM costs) |

Key Std 211 Level 2 rules (R1) that drive the list:
- **Utility data:** at least **12 consecutive months**, whole building, by service class (6.2.2). Monthly kWh by rate period, billed peak kW (on/mid/off-peak), cost, load factor, delivered bulk fuels, on-site generation, and EUI/ECI (6.2.2.1). We ask for 36 months (2023-11 to 2026-11) because the 2024–2026 tariff changes and the VRF retrofit need a clean baseline year.
- **Rates:** use the actual tariff structure (blocks, demand, TOU, taxes). "Average energy costs shall not be used unless the underlying rate is indeed constant" (6.2.2.2).
- **End uses:** estimate every end use above ~5 % of total and reconcile the sum with metered use. The 5 % threshold is quoted from Washington's Std 100 adoption (https://www.commerce.wa.gov/wp-content/uploads/2021/07/WSCBPS_20210701.pdf §8.5.5.2), not read from 211 itself.
- **HVAC inventory:** must cover ≥ 80 % of HVAC + SHW energy (6.2.1.3).
- **Lighting:** a representative sample is acceptable; a room-by-room count is not required (6.2.1.5).

### A.1 Checklist

Priority: **H** = an audit or calibration blocker, **M** = needed for ECM accuracy, **L** = improves quality.

| # | Item to request | Why needed | Minimum acceptable form | Pri |
|---|---|---|---|---|
| **Utility and metering** | | | | |
| 1 | KIB-TEK electricity bills for every meter serving EH (or the campus meter plus any EH submeter): account no., tariff code (expected **16 Üniversiteler**), contracted kVA | Baseline, tariff modelling, Std 211 6.2.2.1 | PDF/scan or KIB-TEK online export, **36 months** (min 12 consecutive) | H |
| 2 | Monthly kWh split by TOU period (puant / normal / puant dışı) if on the 3-zone tariff; billed max demand (MDI kW or kVA); power factor / reactive charges | Demand and TOU savings; Guideline 14 monthly calibration | Bill line items or KIB-TEK MDI readings | H |
| 3 | Meter read dates and days per period | Weather normalisation, calibration | Bill header | H |
| 4 | **Interval data**: 15-min or hourly kWh/kW for EH (KIB-TEK smart meter, campus SCADA, BMS energy meters) | Hourly calibration (30 %/10 %), load shape, schedules, peak analysis | CSV, ≥ 1 full year (ideally the same 12 months as the bills) | H |
| 5 | LPG deliveries for EH (gas-engine VRF/GHP, boilers, kitchen/café, DHW): date, kg or litres, invoice TL, supplier, tank size; tank-gauge logs if any | LPG is 24 % of campus energy (R7) and drives the GHP; bulk price ≠ retail cylinder price | Invoices or delivery notes, 36 months | H |
| 6 | Submetering map: which loads each meter or submeter covers (EH vs other buildings, PV feed-in point) | Std 211 6.2.2.1(d); allocating campus data to EH | Single-line diagram or written list | H |
| 7 | Campus PV (1.3 MWp) monthly generation and the share credited to EH or the campus meter; net-metering settlement | On-site generation must be reported; avoids under-counting EH load | Inverter export or KIB-TEK net-metering statements | H |
| 8 | Water: monthly m³ (EH or campus) and tariff | Std 211 lists water/sewer; DHW and cooling-tower history (old chiller) | Bills, 12–36 months | L |
| 9 | Any on-site generator fuel (diesel) and run hours | Must be included in total site energy | Log | L |
| **Building and operations** | | | | |
| 10 | As-built architectural drawings: plans, sections, elevations; area schedule (GFA, conditioned area) | Geometry is currently estimated from public imagery; Std 211 floor-area basis for EUI | PDF/DWG; at minimum a measured floor plan per storey | H |
| 11 | Room timetable / booking data for EH101–EH326 + AMFI4, academic calendar 2023–2026, exam and summer-school periods, building opening hours (weekday/weekend) | Occupancy and HVAC schedules are the largest calibration unknowns | Export from the timetable system, or a typical-week grid per term | H |
| 12 | Occupancy: enrolled students and staff using EH by term, offices per floor, headcounts if any | Internal gains, ventilation, EUI per person | Table | M |
| 13 | HVAC setpoints and schedules as actually run: cooling/heating setpoints, setbacks, BMS start/stop times, holiday schedules | Calibration; no-cost ECMs | BMS screenshots or schedule export | H |
| 14 | Changes in the past 3 years: space use, extensions, retrofits, operating hours, COVID-era patterns (R4 §5.3.2 d) | Non-routine adjustments to the baseline | Written list with dates | H |
| **Envelope** | | | | |
| 15 | Wall build-up (layers, thicknesses), roof build-up before and after the RSI 2.6 retrofit, retrofit date | Wall U is currently an assumption bracket (0.6–2.2 W/m²K) | Specification, drawings or a core sample | H |
| 16 | Glazing and frame specification per facade (U, SHGC/g, VT, frame type), louver and tray dimensions | WWR ≈ 46–57 % makes glazing dominant | Datasheet or glazing ID (pane-marker / laser gauge); measured louver geometry | H |
| 17 | Air tightness: any blower-door test; else an infiltration observation survey (doors, seals, shafts) | Std 211 6.2.1.2(e) requires an enclosure-tightness assessment | Test report or a documented walk-through rating | M |
| 18 | Roof condition, finish/colour (solar reflectance), skylight specification over the light well | Cooling load, PV feasibility | Photos + specification | M |
| **Lighting** | | | | |
| 19 | Lamp/fixture inventory by space type: type, W per lamp including driver, count, controls (IR/occupancy sensors, daylight) — the 1,148 LED retrofit details | Lighting kWh (model 19 MWh vs reported 33 MWh saving: discrepancy E2) | Representative sample per space type (Std 211 allows sampling) | H |
| 20 | Exterior/façade lighting: fixtures, W, hours, control | Std 211 6.2.1.5(b) | List | L |
| **Plug and process loads** | | | | |
| 21 | Inventory of the ~200 appliances: PCs, monitors, projectors, printers, lab/IT equipment, server/comms rooms, vending, kettles, water dispensers, lifts (count, rating, duty) | Appliances are 24 % of EH energy (R7); W/m² density required by 6.2.1.6 | Table + spot power measurements for the top 10 load types | H |
| 22 | Lifts / conveyance: number, type, rating, condition | Std 211 6.2.1.6(c) | List | L |
| **HVAC** (≥ 80 % of HVAC energy must be inventoried) | | | | |
| 23 | 600 kW gas-operated VRF / GHP: make, model, number of outdoor units, rated cooling/heating capacity, rated fuel input (kW or kg/h LPG), GUE/COP, electrical auxiliaries, commissioning date | Main energy user; the model currently uses ideal loads + COP 4 | Nameplate photos + manufacturer datasheets | H |
| 24 | Indoor-unit schedule: type, capacity and zone served for each unit; VRF controller and zone map | Zoning for EnergyPlus (currently 1 zone per storey) | Commissioning sheet or BMS list | H |
| 25 | Ventilation: AHUs/FCUs/DOAS, heat recovery, OA rates, exhaust fans (W, hours); CO₂-sensor control (R7 mentions CO₂ sensors) | Fan energy, OA load | Nameplates + schedule | H |
| 26 | Legacy 500 kW water-cooled chiller: decommissioned? date; cooling tower and pumps still energised? | Defines the baseline period for VRF savings (discrepancy E1: model 154 vs reported 385 MWh/yr) | Statement + date | H |
| 27 | Any boilers, split/DX units, electric heaters in EH | Completeness | List + nameplates | M |
| 28 | BMS: points list, trend logs (supply temperatures, unit run status, zone temperatures) for ≥ 2 weeks summer + 2 weeks winter | Hourly calibration, fault detection, O&M measures | CSV export | M |
| 29 | Maintenance contracts and logs (filter changes, refrigerant top-ups, GHP engine service hours) | O&M measures; Std 211 appendix requires O&M logs (6.2.7) | Last 24 months | M |
| **DHW** | | | | |
| 30 | DHW heaters: type (electric, LPG, solar), capacity, storage volume, setpoint, recirculation pump, end uses (WCs, café) | Std 211 6.2.1.4 | Nameplates + description | M |
| **History, costs and decision criteria** | | | | |
| 31 | Past ECMs: roof insulation, LED, VRF, EE appliances — install dates, actual invoiced costs (R7 Table 2 gives $15k, $3k, $300k, $7k), measured savings, the HAP model and audit workbook from the 2023 study | Avoid double-counting; reuse CIU's prior audit; measured vs predicted savings | Files from the Sustainable Energy Research Centre | H |
| 32 | CIU financial criteria: hurdle/discount rate, maximum simple payback, analysis currency (TL/EUR/USD), budget cycle, tax/VAT status, whether loans or grants apply | Std 211 6.2.6 economics; NPV needs CIU's own rate | Email from finance office | H |
| 33 | Local cost data: recent contractor quotes or invoices for insulation, glazing film, LED, controls, PV (TL or EUR per unit), labour rates (TL/h), maintenance costs | Std 211 6.2.5 requires built-up cost estimates | Quotes/invoices less than 12 months old | M |
| 34 | Planned works (roof replacement, campus PV/biogas expansion, BMS upgrade) | Measure bundling; DER section (6.2.4.3) | List | L |
| 35 | Site weather station data (if CIU has one) for the billing period | Guideline 14 calibration uses actual-year weather, not TMY | Hourly CSV; otherwise we use TRNC Met Office/Ercan observations | M |

---

## B. TRNC economic and emission parameters

FX reference: **1 EUR = 55.0748 TRY** (ECB reference rate 2026-12-21, via https://api.frankfurter.dev/v1/latest?base=EUR). Earlier rates: 32.5684 (2024-01-02) and 50.4838 (2025-12-31). The TRNC uses the Turkish lira.

| Parameter | Value | Date / validity | Source | Status |
|---|---|---|---|---|
| **Electricity: tariff 16 "Üniversiteler", single-rate energy charge** | **12.0920 TL/kWh** (≈ 0.220 EUR/kWh at 55.07) | From 1 Jun 2026; current sheet dated 28 Jul 2026 | KIB-TEK tariff sheet https://www.kibtek.com/wp-content/uploads/Tarifeler/28072026.pdf (index: https://www.kibtek.com/tarifeler/) | Verified |
| Tariff 16, fixed charge (maktu) | **33.40 TL per kVA** (period: presumably monthly per kVA of contracted capacity; confirm on the bill) | Since 1 Feb 2026 | Same sheet; https://www.kibtek.com/wp-content/uploads/Tarifeler/01022026.pdf | Verified value; period UNVERIFIED |
| Tariff 16, 3-zone (TOU) option | Peak (puant) **16.7282**, normal **12.0920**, off-peak **7.9711** TL/kWh | From 1 Jun 2026 | 28072026.pdf | Verified |
| TOU periods | Winter (1 Nov–31 May): off-peak 22:00–07:00, normal 07:00–17:00, peak 17:00–22:00. Summer (1 Jun–31 Oct): off-peak 23:00–09:00, **peak 09:00–18:00**, normal 18:00–23:00 | 2026 sheets | 28072026.pdf, 01022026.pdf | Verified. Summer peak falls in teaching hours, so TOU is likely unfavourable for EH; test with interval data |
| Separate kW demand charge | None shown on the published tariff sheet. Any kVA/MDI-based billing must be confirmed from CIU's actual bills. | 2026 | 28072026.pdf | Absence verified on the sheet only |
| VAT / other levies on electricity | Not stated on the tariff sheet | — | — | **UNVERIFIED** (read from bills) |
| Tariff 16 history (energy TL/kWh; maktu TL/kVA) | 1 Jan 2024: 5.9396; 10.72 · 1 Jun 2024: 7.7185; 20.09 · 1 Oct 2024: 8.8763; 23.95 · 1 Apr 2025: 9.9115; 23.95 · 1 Aug 2025: 9.9115; 28.21 · 1 Feb 2026: 9.9115; 33.40 · 1 Jun 2026: 12.0920; 33.40 | 2024–2026 | https://www.kibtek.com/wp-content/uploads/Tarifeler/01012024n.pdf, …/01062024.pdf, …/01102024.pdf, …/01042025.pdf, …/01082025.pdf, …/01022026.pdf, …/28072026.pdf | Verified. +104 % in TL over 30 months. In EUR: 0.182 → 0.220 EUR/kWh (Jan 2024 vs Dec 2026 FX), i.e. roughly +20 % real-in-EUR |
| **LPG, 10 kg household cylinder, max retail** | **1,070 TL incl. VAT** (= 107 TL/kg ≈ 1.94 EUR/kg) | ~19 Nov 2026 | Kıbrıs Mercek / Ada Telgraf posts citing the Ministry emirname: https://www.instagram.com/reel6/reel/DhBTfILAk8g/, https://www.facebook.com/AdaTelgraf/posts/ada-telgraf-haber-g%C3%B6r%C3%BC%C5%9F-%C3%B6nce-sofray%C4%B1-koruyun-et-s%C3%BCt-ve-yumurtaya-zam-gelmesin-le/122116024149532120/ | **Secondary**: confirm in Resmi Gazete |
| LPG 2026 price path (10 kg, TL) | 555 → 610 (6 Feb) → 650 (8 Apr) → 815 (16 May) → 800 (date not found) → 900 (15 Oct) → 1,070 (Nov) | 2026 | https://www.mykibris.com/ekonomi/haber/tup-gaza-165-tl-zam-daha-70303 ; https://tak.gov.ct.tr/public/index.php/haber-detay/tup-gaza-100-tl-zam10-kiloluk-tup-gaz-900-tl-oldu (TAK, state news agency) | Secondary (TAK is official media) |
| LPG, other cylinder sizes (per-kg cap) | ≤ 81.50 TL/kg incl. VAT (May 2026 emirname). The November cap is mentioned but truncated in the source. | 16 May 2026 | mykibris (above) | Secondary; Nov value UNVERIFIED |
| LPG, importer price excl. VAT (10 kg) | 487.19 TL (May 2026) | 16 May 2026 | mykibris (above) | Secondary |
| **LPG bulk (tank) contract price paid by CIU** | — | — | Must come from CIU invoices (item 5) | **UNVERIFIED**: retail cylinder prices are an upper bound only |
| LPG energy price (retail basis) | 107 TL/kg ÷ 13.14 kWh/kg = **8.14 TL/kWh_LPG (NCV)** | Nov 2026 | Derived: NCV 47.3 MJ/kg (IPCC, below) | Derived |
| **LPG CO₂ factor** | **63,100 kg CO₂/TJ** (95 % CI 61,600–65,600); CH₄ 5 kg/TJ; N₂O 0.1 kg/TJ (commercial/institutional) | IPCC 2006 | IPCC 2006 GL Vol 2 Ch 2 Table 2.4: https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_2_Ch2_Stationary_Combustion.pdf | Verified |
| LPG NCV | 47.3 TJ/Gg (range 44.8–52.2) | IPCC 2006 | Vol 2 Ch 1 Table 1.2: https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_1_Ch1_Introduction.pdf | Verified |
| LPG CO₂ derived | **2.985 kg CO₂/kg LPG**; **0.227 kg CO₂/kWh (NCV)** | — | 47.3 × 63.1 / 1000; 63.1 × 0.0036 | Derived |
| **Grid electricity CO₂ factor (TRNC)** | **No published delivered-electricity factor found.** Published inputs: (a) 0.263 kg CO₂ per kWh of No. 6 fuel oil burned (the fuel used at Teknecik), fuel basis, 2010; (b) IPCC residual fuel oil 77,400 kg CO₂/TJ = 0.279 kg CO₂/kWh_fuel | 2010; IPCC 2006 | (a) *Energy Trend and Energy Efficiency in TRNC*: https://www.researchgate.net/publication/299533680 ; (b) IPCC Vol 2 Ch 2 Table 2.2 (link above) | Inputs verified; **grid factor UNVERIFIED**. Grid EF = Σ(fuel_i × NCV_i × EF_i) / net generation. Needs KIB-TEK + AKSA fuel tonnage per plant (request from KIB-TEK). Until then we report CO₂ as a sensitivity range and label it as an assumption. |
| TRNC generation mix (context for the grid factor) | Jan–Jul 2024: Kalecik diesel gensets (AKSA) 45.4 %, Teknecik diesel gensets 22.7 %, Teknecik steam units 1+2 22.4 %, gas turbines 2.3 %, PV 6.3 %, imports from the south 1.2 % | 2024 (partial year; latest file published) | KIB-TEK statistics: https://www.kibtek.com/wp-content/uploads/Statistikler/2024%20statistic.pdf (index https://www.kibtek.com/statistikler/) | Verified. About 92 % oil-fired |
| Implied factor in the CIU 2023 audit | 700,000 kg CO₂ for 2,750,000 kWh saved → 0.255 kg/kWh. Basis unstated; probably a mix of LPG and electricity. Do not reuse. | 2023 | R7 §4 | Derived from the paper; method unknown |
| South Cyprus (EAC) grid, comparator only | 0.585 t CO₂e/MWh (2024), down from 0.706 (2013) | 2024 | https://stoixeia.com/en/arthra/power-carbon-intensity-decline-2024 | Secondary. **Different grid**; use only as a bound for an oil-fired island system |
| **Discount rate** | No TRNC public-sector appraisal rate found. Published North Cyprus energy studies use **6 %** (100 MW PV, 2020), **7 %** (CIU office EE case, 2010) and **8 %** (PV investments, 2018). All appear to be real or USD-basis rates. | 2010–2020 | https://www.mdpi.com/1996-1073/13/4/940 (Table 9: inflation 8 %, discount 6 %, life 25 y); ResearchGate 299533680 (above); https://icce2018.emu.edu.tr/Documents/proceedings/ECON-01-Mohammad%20Abujubbeh-PV%20Investments%20in%20N%20Cyprus.pdf | Verified values; applicability is a judgement |
| Nominal TL context | TCMB policy rate **36 %** (decision 10 Dec 2026); TRNC CPI **34.29 % y/y** (Nov 2026); "Konut, Su, Elektrik, Gaz" CPI group 31.99 % y/y | Dec 2026 | https://www.tcmb.gov.tr/wps/wcm/connect/tr/tcmb+tr/main+menu/duyurular/basin/2026/duy2026-53 ; https://istatistik.gov.ct.tr/Portals/39/Users/054/78/1078/Basin_Aciklamasi_Kasim_2026.pdf | Verified |
| **Recommended financial basis** | Do the LCCA in **real EUR** (TL costs converted at the ECB rate on the quote date): base real discount rate **6 %**, sensitivity **4 % / 8 % / CIU hurdle rate** (item 32). Energy escalation 0 % real (base) and +2 %/yr real (sensitivity). Nominal-TL NPV would need a ~35–40 % discount rate and is unstable. | — | Method choice (FEMP/ASHRAE LCCA practice); rate values from the rows above | Our assumption, labelled as such |
| **PV specific yield, Nicosia** | **1,655 kWh/kWp/yr** at optimum fixed tilt 32°, azimuth −3°, 14 % system loss; **1,495 kWh/kWp/yr** for a 10° building-mounted array (ballasted flat roof) | SARAH3/ERA5 2005–2023 | PVGIS 5.3 at 35.2218 N, 33.4180 E: https://re.jrc.ec.europa.eu/api/v5_3/PVcalc?lat=35.2218&lon=33.4180&peakpower=1&loss=14&optimalangles=1&outputformat=json | Verified (model output) |
| PV yield, measured/modelled locally | 1,653.6 (CIS) – 1,725.5 (CdTe) kWh/kWp/yr; c-Si 1,675.5; tilt 31°, Near East University, North Nicosia | 2020 | http://www.irphouse.com/ijert19/ijertv12n12_135.pdf | Verified (agent-extracted quote) |
| CIU 1.3 MWp PV plant, actual yield | — | — | Request from CIU (item 7) | UNVERIFIED |
| PV permitting (net metering) | 2019 quota: non-residential LV installations ≤ 200 kWp; MV applications only for public bodies that submit an energy-efficiency action plan. CIU is private, so check current eligibility. | 28 Jan 2019 (may be superseded) | KKTC Yenilenebilir Enerji Kurulu: https://yek.gov.ct.tr/DUYURULAR/2019-y%c4%b1l%c4%b1-kota-bilgileri ; legislation list https://yek.gov.ct.tr/MEVZUAT-VE-UYGULAMALAR (Law 47/2011, RG 8 Mar 2016; permit regulation 10 May 2017) | Verified, dated |
| **TRNC building energy regulation** | **None identified.** The YEK legislation page lists only renewable-energy law and regulations. No TRNC "Binalarda Enerji Performansı" or "Isı Yalıtım" regulation was found. Turkey's TS 825:2024 has been mandatory in **Turkey** since 1 Apr 2025, but its legal force in the TRNC is not established. | — | https://yek.gov.ct.tr/MEVZUAT-VE-UYGULAMALAR ; https://www.izoder.org.tr/sayfa/81/ts-825-2024-binalarda-isi-yalitimi-kurallari-standardi | **UNVERIFIED**: ask the TRNC Ministry of Public Works / Chamber of Architects. Use TS 825 and ASHRAE 90.1 only as benchmarks, not as compliance tests. |
| Prior CIU ECM economics (reference) | Envelope + pipe insulation 60,000 kWh, $15k, payback 1.3 y; EE appliances 26,600 kWh, $7k, 1.3 y; LED 33,000 kWh, $3k, 1.9 y; VRF 385,440 kWh, $300k, 3.9 y. Implied energy price $0.20/kWh. | 2023 | R7 Table 2 | Verified (CIU's own figures) |

---

## C. ASHRAE Guideline 14 calibration procedure (as we will apply it)

**Criteria.** FEMP M&V 4.0/5.0 §4.5.3 reproduce G14 §5.3.3.3.10 (R5).

| Data resolution | NMBE (MBE) | CV(RMSE) |
|---|---|---|
| Monthly | ≤ ±5 % | ≤ 15 % |
| Hourly | ≤ ±10 % | ≤ 30 % |

**Indices.** With measured values *M_i*, simulated values *S_i*, *n* periods and mean measured value *M̄*:
- NMBE = Σ(M_i − S_i) / [(n − p) · M̄] × 100
- CV(RMSE) = √[Σ(M_i − S_i)² / (n − p)] / M̄ × 100

FEMP gives the RMSE/CV equations (Eq. 4-1 to 4-4). The exact value of *p* for calibrated simulation should be checked against the purchased G14 text: **UNVERIFIED** (p = 1 is common practice).

**Steps.**
1. **Data:** ≥ 12 consecutive months of bills (items 1–3, 5), ideally the same 12 months of interval data (item 4). Separate electricity and LPG; each fuel is calibrated on its own.
2. **Weather:** replace the TMYx file with an actual-year (AMY) file for the billing period. Sources: Ercan / Lefkoşa observations (TRNC Met Office, or NOAA ISD for WMO 176074/175150), or a CIU weather station (item 35). TMY is used only after calibration, for normalised savings.
3. **Baseline period:** choose a 12-month window with no ECM changes, after the VRF and LED retrofits (item 26 and item 31 dates). Document non-routine events (COVID, closures, summer school).
4. **Inputs:** replace assumptions in this order, from most to least influential, logging every change in `reports/ASSUMPTIONS.md`:
   - schedules and occupancy (11–13);
   - HVAC performance curves and GHP fuel input (23–25);
   - glazing (16);
   - lighting and plug W/m² (19, 21);
   - wall U (15);
   - infiltration (17).
5. **HVAC model:** replace ideal loads with an explicit VRF model, and model the gas-engine heat pump fuel use (LPG) so the LPG meter can be calibrated.
6. **Iterate:** compare monthly kWh and kg LPG, and hourly kWh where interval data exist. Check monthly peak kW as a secondary check (not a G14 criterion). Tune only parameters with real uncertainty; never tune measured values.
7. **Accept:** the model passes when both fuels meet the monthly limits, and the hourly limits where hourly data exist. Report NMBE, CV(RMSE), residual plots and a parameter-change log. If the model does not pass, savings are reported as estimates (Std 211 Level 2 allows engineering calculations); they are not presented as calibrated.
8. **M&V plan for recommended ECMs:**
   - IPMVP/FEMP Option A or B for LED, controls and plug-load measures;
   - Option C (whole-building, regression on CDD/HDD + calendar) for packages;
   - Option D (this calibrated model) only where retrofit isolation is impractical.

---

## D. Audit report outline we will produce

The outline follows Std 211-2018 Appendix D section numbering (R1), plus the Normative Annex C forms (R2).

1. **Executive summary.** Building, audit level, total baseline energy and cost, EUI and ECI, recommended measures, aggregate savings/cost/payback, CO₂.
2. **Introduction and scope.** Audit level (2), team and qualifications, site-visit dates, data received (§A status), limitations (geometry was reconstructed from public data).
3. **Building description** (6.2.1).
   - Use and occupancy; schedules; floor areas.
   - Envelope: roof, walls, fenestration and WWR, floors, tightness rating.
   - HVAC inventory (≥ 80 % of HVAC energy); SHW/DHW.
   - Lighting (sampled inventory); process and plug loads, conveyance; BMS/controls.
4. **Historical energy use** (6.2.2).
   - 36-month utility tables by fuel and meter; TOU split; peak demand; load factor.
   - LPG deliveries.
   - EUI (kWh/m²·yr and MJ/m²·yr) and ECI (TL/m² and EUR/m²), benchmarked against CIU's 2023 campus EUI (53.53 kWh/m² projected, R7) and peer university buildings.
   - Tariff analysis: tariff 16 single-rate vs 3-zone, with the actual rate structure, no average-cost shortcut.
   - Weather normalisation; energy-source pie chart.
5. **End-use breakdown** (6.2.2.2). Calibrated-model end uses reconciled to metered totals; spot measurements; pie chart summing to 100 %; G14 calibration statistics (§C).
6. **Energy efficiency measures** (6.2.4).
   - 6.1 No/low-cost and O&M measures: setpoints/schedules, VRF controls, BMS tuning, plug-load management, GHP maintenance.
   - 6.2 Capital measures, each with existing condition, description, assumptions, savings by fuel, kW, cost savings, non-energy impacts and measure life.
   - 6.3 DER/RER: rooftop PV (PVGIS yield, permit limits) and solar DHW, each with size, savings, cost and payback.
   - 6.4 Measures considered but not recommended, with reasons.
   - Interactive effects are applied for the package.
7. **Cost estimates** (6.2.5). Built-up local costs (TL and EUR, quote dates); hazardous-material flags.
8. **Economic analysis** (6.2.6).
   - Simple payback and simple ROI per measure and for the package (required).
   - NPV, IRR and SIR in real EUR, using the §B discount and escalation assumptions plus sensitivity on discount rate, tariff and LPG price.
   - CO₂ reduction, with the grid factor flagged as assumed until KIB-TEK fuel data are obtained.
9. **Measurement & verification plan.** Option per measure, metering points, baseline model, reporting frequency.
10. **Appendices** (6.2.7).
    - Utility data tables; KIB-TEK tariff sheets; calculation methods.
    - EnergyPlus model description and calibration log; lighting and equipment inventories; O&M logs; equipment datasheets.
    - Std 211 Annex C forms.
    - Data-gap register (§A items not received).

---

### Notes on what was not verified

- Std 211 clause text is quoted from NYSERDA's reproduction (R1). The standard itself is paywalled.
- The ISO 50002 and EN 16247-2:2022 final texts were not read.
- No published TRNC grid CO₂ factor was found. It must be derived from KIB-TEK/AKSA fuel data.
- No TRNC building energy regulation was found.
- The November 2026 LPG price comes from secondary sources, and CIU's bulk LPG price is unknown.
- Electricity VAT and levies, and the billing period of the kVA charge, must be read from CIU bills.
