# Actual-year (AMY) weather for calibration: 2023, 2024, 2025

Site: CIU EH, Haspolat, 35.22177 N, 33.41801 E, about 129 m. Generated 2026-12-21 by `scripts/make_amy_epw.py`.

## Files

| File | Content |
|---|---|
| `energy/weather/amy/openmeteo_era5_seamless_{2023,2024,2025}.csv` | Raw Open-Meteo CSV exactly as served: hourly, UTC, from 31 Dec of the previous year to 31 Dec of the year. The metadata line gives the grid point. |
| `energy/weather/amy/CIU_Haspolat_AMY_{2023,2024,2025}_OpenMeteo_era5_seamless.epw` | EnergyPlus EPW files, 8760 h each, in local standard time (UTC+2). |
| `energy/weather/amy/isd/{17515099999,17607499999}_{year}_TMP.csv` | NOAA ISD air temperature observations for Lefkosa and Ercan, filtered on the QC flag and trimmed to date, report type and temperature. |
| `scripts/make_amy_epw.py` | `build <years>` fetches and converts. `stats <epw...>` prints the monthly table. `isd <years>` runs the paired bias check against ISD. |

## Sources and licences

| Source | Used for | Access | Terms |
|---|---|---|---|
| **Open-Meteo Historical Weather API**, `archive-api.open-meteo.com/v1/archive`, `models=era5_seamless` (ERA5 at 0.25° combined with ERA5-Land at 0.1°) | All EPW fields | Free, no API key | Terms of use (open-meteo.com/en/terms, read 2026-12-21): the free API is **for non-commercial use only**, with fewer than 10,000 calls per day, 5,000 per hour and 600 per minute, and you accept the CC BY 4.0 licence. Licence page (open-meteo.com/en/licence): API data are **CC BY 4.0**. The required credit is "Weather data by Open-Meteo.com" with a link to the licence, and you must say that changes were made. |
| ERA5 / ERA5-Land, Copernicus Climate Change Service (C3S), the data behind Open-Meteo | (upstream) | n/a | Copernicus licence: free use with the attribution "Contains modified Copernicus Climate Change Service information 2023–2025". |
| **NOAA NCEI Integrated Surface Database (ISD) / Global Hourly**, read from the NOAA Open Data mirror `noaa-global-hourly-pds.s3.amazonaws.com/{year}/{station}.csv`. The `ncei.noaa.gov/data/global-hourly/access/...` path now redirects there. | Temperature cross-check only | Free, no key | US Government data. Non-US station data may carry WMO Resolution 40 limits on commercial redistribution. |
| Meteostat (bulk.meteostat.net) | Station discovery only | Free, no key | CC BY-NC 4.0. Not used for numbers. Meteostat has no North Cyprus station ID for Lefkosa or Ercan: WMO 17607 is listed as "Athalassa" and "Ercan / Alvan" is a station in Turkey. Its observation-only hourly file for 17607 has very few records (2023: 872 h, 2025: 283 h). Its hourly product is built from NOAA ISD anyway, so ISD was used directly. The `meteostat` Python library was not installed. |

**Grid point.** Open-Meteo served the ERA5-Land cell at 35.2000 N, 33.4000 E, 131 m. This is about 2.7 km from the site and almost the same elevation.

## Method (EPW conversion)

- **Time.** The data are requested in UTC. EPW hour *h* on local day *d* covers the interval that ends at *h*:00 local standard time (UTC+2), so it takes the UTC record at *d h*:00 − 2 h. Local 00:00 becomes hour 24 of the previous day. Temperature, dew point, RH, pressure, wind and cloud are instantaneous values at the hour. Open-Meteo radiation and precipitation are **preceding-hour** means and sums, which matches the EPW convention. No DST is applied in the EPW: EnergyPlus applies DST through the IDF (`RunPeriodControl:DaylightSavingTime`).
- **Check on the timing.** Mean June GHI in the AMY files peaks in hour 12 (11–12 h, 919 W/m²), just ahead of hour 13 (902 W/m²). That is right: solar noon is about 11:46 LST, because the site is at 33.42°E against the 30°E standard meridian. The OneBuilding TMYx file peaks one hour later (hour 13: 943, hour 12: 927) and still has 22 W/m² in hour 20. **This suggests the TMYx radiation is about 1 h late.** It is not corrected here, but keep it in mind when comparing hourly profiles.
- **Field mapping.**

| EPW field | Value |
|---|---|
| Dry bulb | `temperature_2m` (°C, 0.1) |
| Dew point | `dew_point_2m`, capped at the dry bulb |
| RH | `relative_humidity_2m` |
| Pressure | `surface_pressure` × 100 (Pa) |
| GHI, DNI, DHI | `shortwave_radiation`, `direct_normal_irradiance`, `diffuse_radiation` (Wh/m²) |
| Wind | `wind_direction_10m` (°) and `wind_speed_10m` (m/s) |
| Total sky cover | `cloud_cover` / 10, rounded to tenths |
| Opaque sky cover | Set equal to total sky cover (ERA5 gives total cloud only) |
| Liquid precipitation | `precipitation` (mm), quantity 1 h |

- **Horizontal infrared** comes from the Clark & Allen sky model, the same one EnergyPlus uses when the field is missing:
  ε_sky = (0.787 + 0.764·ln(T_dp/273))·(1 + 0.0224N − 0.0035N² + 0.00028N³) and IR = ε_sky·σ·T_db⁴, with temperatures in K and N the opaque sky cover in tenths.
- **Fields left at their EPW missing codes:** extraterrestrial radiation, the four illuminance and luminance fields, visibility, ceiling height, present weather, precipitable water, aerosol optical depth, snow and albedo. EnergyPlus does not need these fields or computes them itself.
- **Header.** It is copied from the TMYx Lefkosa 175150 file, with these changes:
  - LOCATION is set to the site coordinates, TZ +2 and 129 m.
  - There are no typical or extreme periods and no holidays.
  - DATA PERIODS starts on the real weekday: Sunday for 2023, Monday for 2024, Wednesday for 2025.
  - Design conditions and ground temperatures are kept from TMYx.
- **No gap filling.** The script stops if any value is missing. ERA5 has no gaps for 2023–2025 and nothing was filled.
- **Leap day.** 29 Feb 2024 is dropped so every file is 8760 h, as requested. This makes the February 2024 weather one day short (28 of 29 days, about −3.4% of February energy).

## Monthly comparison (from `make_amy_epw.py stats`)

Tmean is the mean of the hourly dry bulb. HDD18 and CDD18 are summed from the daily mean temperature with an 18 °C base. GHI is the sum of the hourly values. TMYx-L is the OneBuilding TMYx 2011–2025 file for Lefkosa 175150. The Ercan TMYx file has an annual Tmean of 20.56 °C, 688 HDD, 1642 CDD and 1962 kWh/m² GHI.

**Tmean (°C)**

| Mon | TMYx-L | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Jan | 11.55 | 12.73 | 13.04 | 12.95 |
| Feb | 11.89 | 10.47 | 12.98 | 9.95 |
| Mar | 13.79 | 15.08 | 15.55 | 16.26 |
| Apr | 17.93 | 17.63 | 21.08 | 17.63 |
| May | 22.53 | 21.20 | 23.18 | 23.04 |
| Jun | 26.73 | 26.06 | 30.94 | 28.62 |
| Jul | 30.47 | 31.36 | 31.80 | 30.76 |
| Aug | 29.65 | 30.23 | 30.72 | 30.64 |
| Sep | 26.35 | 27.80 | 26.99 | 27.48 |
| Oct | 21.69 | 23.27 | 22.47 | 22.28 |
| Nov | 17.35 | 19.25 | 16.85 | 19.72 |
| Dec | 12.77 | 15.23 | 13.18 | 13.98 |
| **Year** | **20.23** | **20.86** | **21.57** | **21.11** |

**HDD18 / CDD18 (K·day)**

| Mon | TMYx-L | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Jan | 199.9 / 0.0 | 163.4 / 0.0 | 153.9 / 0.0 | 156.4 / 0.0 |
| Feb | 171.2 / 0.0 | 210.9 / 0.0 | 140.7 / 0.0 | 225.3 / 0.0 |
| Mar | 130.4 / 0.0 | 90.5 / 0.0 | 84.8 / 8.9 | 76.6 / 22.6 |
| Apr | 53.5 / 51.5 | 27.8 / 16.8 | 4.5 / 97.0 | 36.1 / 25.2 |
| May | 2.9 / 143.4 | 1.5 / 100.5 | 0.0 / 160.7 | 1.3 / 157.6 |
| Jun | 0.0 / 261.9 | 0.0 / 241.9 | 0.0 / 388.3 | 0.0 / 318.5 |
| Jul | 0.0 / 386.6 | 0.0 / 414.2 | 0.0 / 427.9 | 0.0 / 395.6 |
| Aug | 0.0 / 361.0 | 0.0 / 379.1 | 0.0 / 394.2 | 0.0 / 391.7 |
| Sep | 0.0 / 250.5 | 0.0 / 294.1 | 0.0 / 269.8 | 0.0 / 284.3 |
| Oct | 3.6 / 118.0 | 0.0 / 163.5 | 0.0 / 138.4 | 0.0 / 132.7 |
| Nov | 43.3 / 23.8 | 24.6 / 62.1 | 50.8 / 16.3 | 8.4 / 59.8 |
| Dec | 162.1 / 0.0 | 86.0 / 0.2 | 149.5 / 0.0 | 124.6 / 0.0 |
| **Year** | **767 / 1597** | **605 / 1672** | **584 / 1902** | **629 / 1788** |

**GHI (kWh/m²)**

| Mon | TMYx-L | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Jan | 86.1 | 89.8 | 79.6 | 93.3 |
| Feb | 105.8 | 111.9 | 103.7 | 109.6 |
| Mar | 155.2 | 159.2 | 167.3 | 170.0 |
| Apr | 197.6 | 190.0 | 191.3 | 187.2 |
| May | 223.3 | 221.4 | 225.5 | 223.1 |
| Jun | 238.5 | 231.1 | 238.0 | 240.3 |
| Jul | 241.9 | 244.9 | 237.2 | 242.8 |
| Aug | 219.9 | 220.6 | 218.6 | 222.4 |
| Sep | 179.2 | 176.5 | 171.6 | 178.9 |
| Oct | 134.8 | 130.9 | 142.0 | 138.0 |
| Nov | 95.9 | 93.3 | 95.1 | 97.0 |
| Dec | 75.6 | 80.0 | 74.0 | 72.5 |
| **Year** | **1954** | **1950** | **1944** | **1975** |

All three actual years were warmer than the TMYx: 0.6 to 1.3 K higher annual mean, 140 to 180 fewer HDD and 75 to 305 more CDD. 2024 had a very hot June (+4.2 K above TMYx). February 2023 and February 2025 were cold. Annual GHI is within ±1.1% of TMYx.

## Cross-check against measured station temperature (NOAA ISD, `make_amy_epw.py isd`)

Each AMY value is paired with an ISD observation, rounded to the nearest hour, in UTC. The bias is AMY − observed.

| Year | Lefkosa 17515 (SYNOP, 131 m): hours / bias / RMSE | Ercan 17607 (METAR/SYNOP, 91 m): hours / bias / RMSE |
|---|---|---|
| 2023 | 8351 / **+0.84 K** / 2.11 K | 8697 / **+0.32 K** / 1.45 K |
| 2024 | 8298 / **+0.74 K** / 1.94 K | 8391 / **+0.64 K** / 1.75 K |
| 2025* | 5543 / **+0.78 K** / 2.09 K | 5609 / **+0.67 K** / 1.94 K |

*The ISD files for 2025 end on 24 Aug 2025, so they cover January to August only.

ERA5-Land runs **about 0.3 to 0.8 K warmer** than both stations. The bias is largest in winter: in December 2023 the AMY mean was 15.2 °C against 13.8 °C at Lefkosa, and in January 2025 it was 13.0 °C against 11.1 °C. In summer the bias is ±0.5 K. The temperatures in the EPW are **not** bias-corrected (see Using the files).

## EnergyPlus 26.2.0 test (S1_post_ECM)

The command was `energyplus -x -w <epw> -d /tmp/amy_test_<year> energy/scenarios/CIU_EH_S1_post_ECM.idf`, run sequentially. Parallel runs from the same working directory break ExpandObjects: three of four failed that way on the first try.

| Weather | Result | District cooling (MWh/yr) | District heating (MWh/yr) | Electricity (MWh/yr) |
|---|---|---|---|---|
| TMYx Lefkosa | 1 warning, **0 severe** | 592.8 | 9.9 | 93.9 |
| AMY 2023 | 1 warning, **0 severe** | 703.0 (+19%) | 4.6 (−54%) | 93.9 |
| AMY 2024 | 1 warning, **0 severe** | 757.4 (+28%) | 2.3 (−77%) | 93.9 |
| AMY 2025 | 1 warning, **0 severe** | 717.9 (+21%) | 4.4 (−56%) | 93.9 |

- **The warning.** The single warning is the same in every run, TMYx included: "Site:GroundTemperature:BuildingSurface values outside 15–25 °C". It comes from the IDF, not from the weather file.
- **What the loads are.** They come from ideal loads (`HVACTemplate:Zone:IdealLoadsAirSystem`) through the DistrictCooling and DistrictHeatingWater meters.
- **Weekdays.** The IDF `RunPeriod` has no Begin Year, so EnergyPlus ran every case as 2017, starting on a Sunday. Only 2023 happens to start on the same weekday. A check run with Begin and End Year set to 2024 or 2025 also finished with 0 severe errors and started on the real weekday (Monday for 2024, Wednesday for 2025). Results: 2024 had 758.7 MWh cooling and 2.2 MWh heating; 2025 had 719.3 MWh cooling and 4.1 MWh heating; electricity was 94.2 MWh in both.

**Monthly district cooling (MWh)**

| Month | TMYx | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| Jan | 0.0 | 3.7 | 3.2 | 4.1 |
| Feb | 0.5 | 1.6 | 2.6 | 1.1 |
| Mar | 3.4 | 13.1 | 15.7 | 18.6 |
| Apr | 21.1 | 25.0 | 43.0 | 22.5 |
| May | 56.0 | 52.4 | 69.1 | 64.6 |
| Jun | 79.6 | 82.0 | 120.2 | 98.9 |
| Jul | 111.5 | 113.9 | 128.1 | 116.3 |
| Aug | 118.9 | 138.1 | 136.9 | 133.8 |
| Sep | 96.2 | 112.4 | 109.9 | 109.9 |
| Oct | 71.3 | 91.5 | 85.6 | 83.5 |
| Nov | 33.2 | 54.0 | 37.2 | 56.2 |
| Dec | 1.2 | 15.3 | 5.7 | 8.4 |

## Using the files for calibration (ASHRAE Guideline 14)

1. **Match weather year to bill year.** Simulate each billing year with its own AMY EPW, and set the IDF `RunPeriod` Begin Year and End Year to that year (2023, 2024 or 2025) so weekday schedules line up with the calendar. Keep `RunPeriodControl:DaylightSavingTime`: North Cyprus uses EEST in summer, and the EPW stays in standard time. Add the year's public and academic holidays as `RunPeriodControl:SpecialDays`.
2. **Line up billing periods.** Bills seldom run from the 1st to the end of the month. Sum hourly or daily meter output over the actual meter-read dates (use `Output:Meter` at Hourly or Daily), or prorate.
3. **Leap day.** For February 2024, the model covers 28 days. Either compare against the bill scaled by 28/29, or rebuild the file with a leap day: keep 29 Feb, set `HOLIDAYS/DAYLIGHT SAVINGS,Yes,...` and Begin Year 2024. That is a small change to `convert()`, not done here because 8760 h was requested.
4. **Error metrics.** Compute NMBE and CV(RMSE) over the monthly bills. Guideline 14 targets for monthly data are |NMBE| ≤ 5% and CV(RMSE) ≤ 15%. Pool all available months from 2023 to 2025 rather than tuning to a single year.
5. **Temperature bias.** ERA5-Land reads about 0.3 to 0.8 K warmer than Lefkosa and Ercan, and the bias is larger in winter. That shifts the cooling load up and the heating load down, so it is a known calibration knob. If the model cannot meet Guideline 14 in shoulder or winter months, try subtracting the monthly station bias from the dry bulb (and the dew point). Record any such adjustment.
6. **Weather source if you use bills.** The Open-Meteo free API is for non-commercial use. For a commercial engagement, use the Open-Meteo commercial API or get ERA5 directly from the Copernicus CDS (free, needs an account). Either way, keep the CC BY 4.0 / Copernicus attribution in deliverables.
7. **Updating.** Run `python scripts/make_amy_epw.py build 2026` once 2026 is complete; ERA5 lags real time by about 5 days. The script reuses any raw CSV already downloaded and only fetches years it does not have.
