#!/usr/bin/env python3
"""Actual-meteorological-year (AMY) EPW files for the CIU EH site from Open-Meteo reanalysis.

  python scripts/make_amy_epw.py build 2023 2024 2025   # fetch raw CSV (if absent) + write EPW
  python scripts/make_amy_epw.py stats <a.epw> <b.epw>  # monthly Tmean / HDD18 / CDD18 / GHI
  python scripts/make_amy_epw.py isd 2023 2024 2025     # paired temperature bias vs NOAA ISD obs

Source: Open-Meteo Historical Weather API (archive-api.open-meteo.com), model era5_seamless
(ERA5 0.25 deg + ERA5-Land 0.1 deg, Copernicus C3S). Free non-commercial API, data CC BY 4.0:
"Weather data by Open-Meteo.com" (https://open-meteo.com/en/licence).

Time: raw data are requested in UTC. EPW records are local STANDARD time (UTC+2, no DST),
hour h = interval ending at h:00. Instantaneous fields (T, Td, RH, p, wind, cloud) are taken at
the hour end; Open-Meteo radiation and precipitation are preceding-hour means/sums, which is the
EPW convention, so EPW hour h on local day d <- UTC instant (d h:00 - 2 h). Feb 29 is dropped so
every file is 8760 h (see reports/weather_amy_report.md).

Horizontal IR is computed with the same Clark & Allen sky model EnergyPlus applies when the field
is missing (Engineering Reference, "Sky Radiation Modeling"):
  eps_sky = (0.787 + 0.764 ln(Tdp/273)) (1 + 0.0224 N - 0.0035 N^2 + 0.00028 N^3)
  IR      = eps_sky * sigma * Tdb^4        (T in K, N = opaque sky cover in tenths)
Opaque sky cover is set equal to total sky cover (ERA5 gives total cloud cover only).
"""
import csv
import math
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AMY = ROOT / "energy" / "weather" / "amy"
TEMPLATE = ROOT / "energy/weather/CYP_NI_Lefkosa.175150_TMYx.2011-2025/CYP_NI_Lefkosa.175150_TMYx.2011-2025.epw"
LAT, LON, ELEV, TZ = 35.22177, 33.41801, 129.0, 2
MODEL = "era5_seamless"
VARS = ("temperature_2m,dew_point_2m,relative_humidity_2m,surface_pressure,wind_speed_10m,"
        "wind_direction_10m,cloud_cover,shortwave_radiation,direct_normal_irradiance,"
        "diffuse_radiation,precipitation")
SIGMA = 5.6697e-8
FLAGS = "?9?9?9?9E0?9?9?9?9?9?9?9?9?9?9?9?9?9?9?9*9*9?9?9?9"  # uncertainty flags, ignored by E+
DOW = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def raw_path(year):
    return AMY / f"openmeteo_{MODEL}_{year}.csv"


def fetch(year):
    """Raw Open-Meteo CSV (UTC), Dec 31 of year-1 .. Dec 31 of year so the UTC+2 shift is covered."""
    url = ("https://archive-api.open-meteo.com/v1/archive"
           f"?latitude={LAT}&longitude={LON}&start_date={year-1}-12-31&end_date={year}-12-31"
           f"&hourly={VARS}&models={MODEL}&timezone=GMT&wind_speed_unit=ms&format=csv")
    with urllib.request.urlopen(url, timeout=300) as r:
        raw_path(year).write_bytes(r.read())


def read_raw(path):
    lines = path.read_text().splitlines()
    meta = dict(zip(lines[0].split(","), lines[1].split(",")))
    i = next(k for k, l in enumerate(lines) if l.startswith("time,"))
    rows = {}
    for rec in csv.DictReader(lines[i:]):
        rows[datetime.fromisoformat(rec.pop("time"))] = {k.split(" (")[0]: v for k, v in rec.items()}
    return meta, rows


def sky_ir(tdb, tdp, n):
    eps = (0.787 + 0.764 * math.log((tdp + 273.15) / 273.0)) * (1 + 0.0224 * n - 0.0035 * n**2 + 0.00028 * n**3)
    return eps * SIGMA * (tdb + 273.15) ** 4


def convert(year):
    meta, rows = read_raw(raw_path(year))
    head = TEMPLATE.read_text(encoding="latin-1").splitlines()[:8]
    first = date(year, 1, 1)
    head[0] = f"LOCATION,Haspolat-CIU,NI,CYP,Open-Meteo-{MODEL}-AMY{year},175150,{LAT:.5f},{LON:.5f},{TZ:.1f},{ELEV:.1f}"
    head[2] = "TYPICAL/EXTREME PERIODS,0"
    head[4] = "HOLIDAYS/DAYLIGHT SAVINGS,No,0,0,0"
    head[5] = (f'COMMENTS 1,"Actual year {year}: Open-Meteo Historical Weather API model={MODEL} (ERA5+ERA5-Land, '
               f'Copernicus C3S) grid {meta["latitude"]}N {meta["longitude"]}E; CC BY 4.0 Weather data by Open-Meteo.com"')
    head[6] = ('COMMENTS 2,"UTC->UTC+2 standard time; Feb 29 dropped; IR from Clark-Allen sky model; opaque=total sky cover; '
               'design conditions and ground temps copied from OneBuilding TMYx Lefkosa 175150 template"')
    head[7] = f"DATA PERIODS,1,1,Data,{DOW[first.weekday()]},1/ 1,12/31"
    out = []
    t = datetime(year, 1, 1, 1)
    while t <= datetime(year + 1, 1, 1, 0):
        d, h = (t.date(), t.hour) if t.hour else (t.date() - timedelta(days=1), 24)
        t += timedelta(hours=1)
        if (d.month, d.day) == (2, 29):
            continue
        r = rows[t - timedelta(hours=1 + TZ)]
        if any(v == "" for v in r.values()):
            sys.exit(f"missing value at {t} UTC-shifted: {r}")  # reanalysis is gap-free; never fill silently
        tdb, tdp = float(r["temperature_2m"]), min(float(r["dew_point_2m"]), float(r["temperature_2m"]))
        n = round(float(r["cloud_cover"]) / 10)
        out.append(",".join(str(x) for x in [
            d.year, d.month, d.day, h, 0, FLAGS,
            f"{tdb:.1f}", f"{tdp:.1f}", round(float(r["relative_humidity_2m"])),
            round(float(r["surface_pressure"]) * 100),
            9999, 9999, round(sky_ir(tdb, tdp, n)),
            round(float(r["shortwave_radiation"])), round(float(r["direct_normal_irradiance"])),
            round(float(r["diffuse_radiation"])),
            999999, 999999, 999999, 9999,
            round(float(r["wind_direction_10m"])), f"{float(r['wind_speed_10m']):.1f}", n, n,
            9999, 99999, 9, 999999999, 999, 0.999, 999, 99, 999,
            f"{float(r['precipitation']):.1f}", 1.0]))
    assert len(out) == 8760, len(out)
    assert out[0].startswith(f"{year},1,1,1,0,") and out[-1].startswith(f"{year},12,31,24,0,")
    epw = AMY / f"CIU_Haspolat_AMY_{year}_OpenMeteo_{MODEL}.epw"
    epw.write_text("\n".join(head + out) + "\n")
    return epw


def read_epw(path):
    recs = []
    for l in path.read_text(encoding="latin-1").splitlines()[8:]:
        f = l.split(",")
        recs.append((int(f[1]), int(f[2]), float(f[6]), float(f[13])))  # month, day, Tdb, GHI
    return recs


def monthly(path):
    """{month: (Tmean, HDD18, CDD18, GHI kWh/m2)}; degree-days from daily mean temperature."""
    days, ghi = {}, {}
    for m, d, t, g in read_epw(path):
        days.setdefault((m, d), []).append(t)
        ghi[m] = ghi.get(m, 0) + g / 1000
    res = {}
    for m in range(1, 13):
        dm = [sum(v) / len(v) for (mm, _), v in days.items() if mm == m]
        res[m] = (sum(dm) / len(dm), sum(max(0, 18 - x) for x in dm), sum(max(0, x - 18) for x in dm), ghi[m])
    return res


def stats(paths):
    for p in paths:
        r = monthly(Path(p))
        print(f"\n{Path(p).name}\nMon  Tmean  HDD18  CDD18   GHI")
        for m, (t, h, c, g) in r.items():
            print(f"{m:3d} {t:6.2f} {h:6.1f} {c:6.1f} {g:6.1f}")
        tot = [sum(v[i] for v in r.values()) for i in range(4)]
        print(f"Yr  {tot[0]/12:6.2f} {tot[1]:6.0f} {tot[2]:6.0f} {tot[3]:6.0f}")


ISD_OK = set("014569ACIMPRU")
ISD = {"Lefkosa 17515 (35.20N 33.35E, 131 m)": "17515099999", "Ercan 17607 (35.15N 33.50E, 91 m)": "17607499999"}


def isd(years):
    """Paired hourly bias (AMY EPW - ISD obs), obs rounded to the nearest hour, QC-flag filtered."""
    (AMY / "isd").mkdir(exist_ok=True)
    for year in years:
        epw = {}
        for l in (AMY / f"CIU_Haspolat_AMY_{year}_OpenMeteo_{MODEL}.epw").read_text().splitlines()[8:]:
            f = l.split(",")
            epw[datetime(int(f[0]), int(f[1]), int(f[2])) + timedelta(hours=int(f[3]) - TZ)] = float(f[6])  # UTC
        for name, sid in ISD.items():
            trimmed = AMY / "isd" / f"{sid}_{year}_TMP.csv"
            if not trimmed.exists():
                url = f"https://noaa-global-hourly-pds.s3.amazonaws.com/{year}/{sid}.csv"
                with urllib.request.urlopen(url, timeout=300) as r:
                    src = csv.DictReader(r.read().decode().splitlines())
                    with trimmed.open("w", newline="") as fo:
                        w = csv.writer(fo)
                        w.writerow(["DATE_UTC", "REPORT_TYPE", "TMP_C"])
                        for rec in src:
                            v, q = rec["TMP"].split(",")
                            if v != "+9999" and q in ISD_OK:
                                w.writerow([rec["DATE"], rec["REPORT_TYPE"].strip(), int(v) / 10])
            obs = {}
            for rec in csv.DictReader(trimmed.open()):
                k = (datetime.fromisoformat(rec["DATE_UTC"]) + timedelta(minutes=30)).replace(minute=0, second=0)
                obs.setdefault(k, []).append(float(rec["TMP_C"]))
            diff = {}
            for k, v in obs.items():
                if k in epw:
                    diff.setdefault(k.month, []).append((epw[k], sum(v) / len(v)))
            allp = [p for v in diff.values() for p in v]
            b = sum(a - o for a, o in allp) / len(allp)
            rmse = math.sqrt(sum((a - o) ** 2 for a, o in allp) / len(allp))
            print(f"{year} {name}: n={len(allp)} hours, bias(AMY-obs)={b:+.2f} K, RMSE={rmse:.2f} K")
            print("  monthly mean obs / AMY at paired hours: " + "; ".join(
                f"{m}:{sum(o for _, o in v)/len(v):.1f}/{sum(a for a, _ in v)/len(v):.1f}" for m, v in sorted(diff.items())))


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "build":
        AMY.mkdir(parents=True, exist_ok=True)
        for y in map(int, args):
            if not raw_path(y).exists():
                fetch(y)
            print(convert(y))
    elif cmd == "stats":
        stats(args)
    elif cmd == "isd":
        isd(list(map(int, args)))
