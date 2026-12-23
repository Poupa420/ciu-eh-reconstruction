#!/usr/bin/env python3
"""Re-fetch every public source used by the CIU EH reconstruction and write the
source inventory. Idempotent: files already in data/raw are kept (originals are
never overwritten). Run with --refresh to fetch into a dated sibling file instead.

    python scripts/discover_sources.py
"""
import csv, datetime, gzip, json, pathlib, re, subprocess, sys, urllib.parse, urllib.request

P = pathlib.Path(__file__).resolve().parents[1]
RAW = P / "data" / "raw"
UA = "ciu-eh-reconstruction/0.1 (academic research)"
LAT0, LON0 = 35.222038192597694, 33.41755796722664  # user reference point
TODAY = datetime.date.today().isoformat()
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]


def fetch(url, dest, data=None, timeout=180):
    dest = pathlib.Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        f.write(r.read())
    return dest


def overpass(query_file, dest):
    q = (RAW / "osm" / query_file).read_text()
    last = None
    for ep in OVERPASS:  # public endpoints are often overloaded; fall back
        try:
            out = fetch(ep, dest, data=urllib.parse.urlencode({"data": q}).encode())
            json.loads(out.read_text())
            return out
        except Exception as e:  # invalid JSON (HTTP 50x page) -> try next mirror
            last = e
            pathlib.Path(dest).unlink(missing_ok=True)
    raise RuntimeError(f"all Overpass endpoints failed: {last}")


def ms_buildings():
    links = fetch("https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv",
                  RAW / "msbuildings" / "dataset-links.csv")
    url = next(r["Url"] for r in csv.DictReader(open(links))
               if r["Location"] == "Cyprus" and r["QuadKey"] == "122103131")
    gz = fetch(url, RAW / "msbuildings" / "cyprus_q122103131.csv.gz", timeout=600)
    out = RAW / "msbuildings" / "ms_buildings_ciu_400m.geojson"
    if not out.exists():
        feats = []
        with gzip.open(gz, "rt") as f:
            for line in f:
                g = json.loads(line)
                if all(abs(x - LON0) < 0.004 and abs(y - LAT0) < 0.004 for x, y in g["geometry"]["coordinates"][0]):
                    feats.append(g)
        json.dump({"type": "FeatureCollection", "features": feats}, open(out, "w"))
    return out


def ciu_map_polygons():
    """Building polygons + names embedded in the official CIU campus-map JS bundle."""
    base = "https://www.ciu.edu.tr/map/_next/static/chunks/"
    d = RAW / "web" / "ciu_map_assets"
    js588 = fetch(base + "588.65420dd898c1a61a.js", d / "588.js").read_text()
    app = fetch(base + "pages/_app-09356cf0cc1e885a.js", d / "_app-09356cf0cc1e885a.js").read_text()
    names = {}
    for m in re.finditer(r'"(build[^"]*)":\["([^"]+)",o\[', app):
        names.setdefault(m.group(1), m.group(2))
    polys = {}
    for m in re.finditer(r'\{id:"([^"]+)",category:"[^"]+".*?coordinates:(\[\[.*?\]\])\}', js588):
        try:
            polys[m.group(1)] = {"name": names.get(m.group(1)), "coords_lonlat": json.loads(m.group(2))}
        except json.JSONDecodeError:
            pass
    out = RAW / "web" / "ciu_map_building_polygons.json"
    json.dump(polys, open(out, "w"), indent=1)
    for i in (1, 2, 3):
        fetch("https://www.ciu.edu.tr/map/campus/20-Egitim%20ve%20Insani%20Bilimler%20Merkezi/"
              f"ciu-education-humanities-{i}.jpg", RAW / "web" / "ciu_photos" / f"ciu-education-humanities-{i}.jpg")
    return out


def documents():
    fetch("https://static.fibaa.org/berichte/progakkred_k2h/B_CIU_Zypern_3695_KB.pdf",
          RAW / "web" / "fibaa" / "B_CIU_Zypern_3695_KB.pdf", timeout=300)
    fetch("https://ejournal2.undip.ac.id/index.php/jsp/article/download/20714/pdf",
          RAW / "web" / "jsp2023" / "jsp_2023_20714.pdf", timeout=300)
    for pdf in [RAW / "web" / "fibaa" / "B_CIU_Zypern_3695_KB.pdf", RAW / "web" / "jsp2023" / "jsp_2023_20714.pdf"]:
        txt = pdf.with_suffix(".txt")
        if not txt.exists():
            subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=False)


def imagery_catalogues():
    d = RAW / "imagery"
    fetch("https://api.openaerialmap.org/meta?bbox=33.40,35.21,33.43,35.23&limit=50", d / "oam_query.json")
    body = json.dumps({"collections": ["sentinel-2-l2a"],
                       "intersects": {"type": "Point", "coordinates": [33.41756, 35.22204]},
                       "datetime": "2025-06-01T00:00:00Z/2026-12-01T00:00:00Z",
                       "query": {"eo:cloud_cover": {"lt": 2}}, "limit": 5,
                       "sortby": [{"field": "properties.eo:cloud_cover", "direction": "asc"}]}).encode()
    req = urllib.request.Request("https://earth-search.aws.element84.com/v1/search", data=body,
                                 headers={"User-Agent": UA, "Content-Type": "application/json"})
    if not (d / "s2_query.json").exists():
        (d / "s2_query.json").write_bytes(urllib.request.urlopen(req, timeout=120).read())


def weather():
    base = "https://climate.onebuilding.org/WMO_Region_6_Europe/CYP_Cyprus/NI_Nicosia/"
    w = P / "energy" / "weather"
    for name in ["CYP_NI_Lefkosa.175150_TMYx.2011-2025", "CYP_NI_Ercan.Intl.AP.176074_TMYx.2011-2025"]:
        z = fetch(base + name + ".zip", w / (name + ".zip"))
        if not (w / name).exists():
            subprocess.run(["unzip", "-oq", str(z), "-d", str(w / name)], check=True)


GEO = P / "data" / "geodata"
DLS = "https://eservices.dls.moi.gov.cy/inspire"
SITE_BBOX = "33.4160,35.2205,33.4195,35.2235"     # lon/lat envelope around EH
CONTROL_BBOX = "33.3600,35.1700,33.3635,35.1730"  # south Nicosia, known DLS coverage


def overture():
    """Overture Maps buildings / building parts (needs `overturemaps` CLI in the venv)."""
    exe = pathlib.Path(sys.executable).with_name("overturemaps")
    for t in ("building", "building_part"):
        out = GEO / f"overture_{t}s.geojson"
        if not out.exists():
            GEO.mkdir(parents=True, exist_ok=True)
            subprocess.run([str(exe), "download", "--bbox=33.4145,35.2195,33.4210,35.2245", "-f", "geojson",
                            f"--type={t}", "-o", str(out)], check=True)


def cyprus_dls():
    """Republic of Cyprus DLS INSPIRE services: verify (not assume) coverage north of the Green Line."""
    d = GEO / "dls"
    fetch(f"{DLS}/services/INSPIRE/OI_Orthoimagery/MapServer/WMSServer?service=WMS&request=GetCapabilities", d / "oi_wms_caps.xml")
    for tag, bb in (("site", SITE_BBOX), ("control_south", CONTROL_BBOX)):
        x0, y0, x1, y1 = bb.split(",")
        fetch(f"{DLS}/services/INSPIRE/OI_Orthoimagery/MapServer/WMSServer?service=WMS&version=1.3.0&request=GetMap&layers=0"
              f"&styles=&crs=EPSG:4326&bbox={y0},{x0},{y1},{x1}&width=256&height=256&format=image/png&transparent=true",
              d / f"oi_getmap_{tag}.png")
        for svc, layer in (("BU_Buildings", 2), ("BU_Buildings", 6), ("CP_CadastralParcels", 1)):
            fetch(f"{DLS}/rest/services/INSPIRE/{svc}/MapServer/{layer}/query?geometry={bb}&geometryType=esriGeometryEnvelope"
                  f"&inSR=4326&spatialRel=esriSpatialRelIntersects&returnCountOnly=true&f=json", d / f"{svc}_L{layer}_{tag}_count.json")
    fetch(f"{DLS}/rest/services/INSPIRE/BU_Buildings/MapServer/2/query?geometry={SITE_BBOX}&geometryType=esriGeometryEnvelope"
          "&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=*&outSR=4326&f=geojson", d / "bu_L2_site.geojson")


def kartaview():
    fetch("https://api.kartaview.org/2.0/photo/?lat=35.2217&lng=33.4179&radius=200&itemsPerPage=50",
          GEO / "kartaview_photos_200m.json")


INVENTORY = [
    # id, source, url, license, resolution/scale, date, local path, used for, usefulness
    ("S01", "OpenStreetMap way 690488226 (untagged building)", "https://www.openstreetmap.org/way/690488226",
     "ODbL 1.0", "vector, human-traced (~1-2 m typical)", "OSM base 2026-12-21",
     "data/raw/osm/near_buildings_detail.json", "primary footprint, orientation", "HIGH"),
    ("S02", "OpenStreetMap Overpass extract, 400 m radius", "https://overpass-api.de / maps.mail.ru mirror",
     "ODbL 1.0", "vector", "OSM base 2026-12-21", "data/raw/osm/buildings_400m.json",
     "context buildings; no height/levels/roof tags on EH", "MEDIUM"),
    ("S03", "Microsoft Global ML Building Footprints (Cyprus, quadkey 122103131)",
     "https://github.com/microsoft/GlobalMLBuildingFootprints", "ODbL 1.0",
     "ML-extracted from imagery (~0.5 m source px)", "release 2026-02-03",
     "data/raw/msbuildings/ms_buildings_ciu_400m.geojson", "independent footprint check; height=-1 (none)", "HIGH"),
    ("S04", "CIU official campus map, building polygon build-20 (EH)", "https://www.ciu.edu.tr/map/?id=build-20",
     "(c) Cyprus International University - no licence stated; used as reference only",
     "schematic (offset 17-76 m vs OSM/MS)", "accessed " + TODAY, "data/raw/web/ciu_map_building_polygons.json",
     "building identity (name 'Education and Humanities Center (EH)'), shape cross-check", "MEDIUM (identity) / LOW (position)"),
    ("S05", "CIU campus-map photos of EH (3 images, 900x600)", "https://www.ciu.edu.tr/map/",
     "(c) CIU - all rights reserved; viewed as visual reference, not redistributed",
     "900x600 px, uncalibrated", "unknown (pre-2026)", "data/raw/web/ciu_photos/",
     "storey count (3), flat roof, ribbon glazing, cantilevered floors/louvers, corridor + light well", "HIGH (qualitative)"),
    ("S06", "FIBAA accreditation report (CIU), EH room schedule p.102-103",
     "https://static.fibaa.org/berichte/progakkred_k2h/B_CIU_Zypern_3695_KB.pdf",
     "(c) FIBAA - public report; facts cited", "tabular, room net areas to 0.1 m2", "decision 2024-06-14",
     "data/raw/web/fibaa/", "room program per floor (EH1xx/2xx/3xx), areas, capacities", "HIGH"),
    ("S07", "Akhgar, Soyer, Abbasoglu (2023) J. Sustainability Perspectives, doi:10.14710/jsp.2023.20714",
     "https://ejournal2.undip.ac.id/index.php/jsp/article/view/20714", "CC BY-SA 4.0 (per the article PDF; the journal site footer shows BY-NC-SA)",
     "audit report values", "2023-11-15", "data/raw/web/jsp2023/",
     "built 2008; 8286 m2 floor area; roof U 1.867->0.335; 1148 CFL->LED; 500 kW chiller COP2 -> 600 kW gas VRF COP>4; end-use split",
     "HIGH (energy)"),
    ("S08", "Yandex Maps organisation 'CIU, Education and Humanities center'",
     "https://yandex.com/maps/org/ciu_education_and_humanities_center/102156342898/",
     "Yandex terms - single coordinate recorded as metadata only", "point", "accessed " + TODAY,
     "(coordinate in reports)", "independent identity check: point 35.221797,33.418025 falls inside S01", "MEDIUM"),
    ("S09", "Sentinel-2 L2A (ESA Copernicus) via Element84 Earth Search, tile 36SWD",
     "https://earth-search.aws.element84.com/v1", "Copernicus open licence (free, attribution)",
     "10 m (RGB TCI)", "2026-08-20 (cloud 0.0008%)", "data/raw/imagery/",
     "coarse position check of bright roof; ground texture. Cannot resolve windows/roof details", "LOW-MEDIUM"),
    ("S10", "Copernicus DEM GLO-30 (DSM)", "https://registry.opendata.aws/copernicus-dem/",
     "Copernicus DEM licence (free)", "30 m", "2021 release", "data/raw/imagery/",
     "site ground elevation (approx.); too coarse for building height", "LOW"),
    ("S11", "OpenAerialMap catalogue query (bbox around campus)", "https://api.openaerialmap.org/meta",
     "CC BY 4.0 (if any)", "-", "accessed " + TODAY, "data/raw/imagery/oam_query.json", "0 scenes found", "NONE"),
    ("S12", "Wikimedia Commons Category:Cyprus International University", "https://commons.wikimedia.org/wiki/Category:Cyprus_International_University",
     "CC BY-SA 4.0 / CC BY 2.0 / GFDL (per file)", "photos", "2006-2019", "data/raw/web/commons/",
     "campus context only; 2006 photos predate EH (2008); 2019 aerial too oblique/far to measure EH", "LOW"),
    ("S13", "OneBuilding TMYx 2011-2025 Lefkosa WMO 175150 (6.6 km)", "https://climate.onebuilding.org/",
     "CC BY 4.0 (OneBuilding)", "hourly", "2011-2025", "energy/weather/", "primary EnergyPlus weather + design days", "HIGH"),
    ("S14", "OneBuilding TMYx 2011-2025 Ercan Intl AP WMO 176074 (10.9 km)", "https://climate.onebuilding.org/",
     "CC BY 4.0 (OneBuilding)", "hourly", "2011-2025", "energy/weather/", "alternate weather file", "MEDIUM"),
    ("S15", "Google Maps panorama CIABIhB4f8Tl2c4HiZP1_VoJEvqM @35.2217997,33.417745",
     "https://maps.app.goo.gl/7aazFAv6roh6gYD39", "Google Maps ToS - NOT downloaded or processed",
     "360 pano", "2025 (user observation)", "metadata only", "camera position recorded: ~6 m outside NW facade of S01", "REFERENCE ONLY"),
    ("S16", "Google Maps panorama CIABIhAonOy38N3HNsDLrHYsC-mL @35.2216754,33.4181235",
     "https://maps.app.goo.gl/VzDPy7kizpsagLz58", "Google Maps ToS - NOT downloaded or processed",
     "360 pano", "2025 (user observation)", "metadata only", "camera position recorded: just outside SE facade of S01", "REFERENCE ONLY"),
    ("S17", "TRNC cadastral / land registry web data", "(searched; no open endpoint found)", "-", "-",
     "searched " + TODAY, "-", "no openly accessible TRNC cadastral service located; RoC DLS geoportal does not cover TRNC parcels", "NONE"),
    ("S18", "Mapillary / KartaView street-level imagery (CC BY-SA)", "https://www.mapillary.com/developer",
     "CC BY-SA 4.0", "-", "searched " + TODAY, "-",
     "Mapillary API needs a user token (not available, not invented)", "NOT ACCESSED"),
    ("S18b", "KartaView photo API (api.kartaview.org 2.0; api.openstreetcam.org host refused connection)",
     "https://api.kartaview.org/2.0/photo/", "CC BY-SA 4.0", "-", "queried " + TODAY,
     "data/geodata/kartaview_photos_200m.json", "0 photos within 200 m of EH", "NONE"),
    ("S20", "Overture Maps buildings release 2026-12-16.0 (id bb076c34-951e-4d4f-a861-05b076f750a7)",
     "https://overturemaps.org", "ODbL 1.0 (OSM-sourced feature)", "vector", "release 2026-12-16",
     "data/geodata/overture_buildings.geojson", "EH match = OSM w690488226@2 (2019-05-22), IoU 1.000 vs OSM; "
     "no height/num_floors/roof_shape; building_part: 0 features", "LOW (duplicate of OSM)"),
    ("S21", "Cyprus DLS INSPIRE OI_Orthoimagery WMS", f"{DLS}/services/INSPIRE/OI_Orthoimagery/MapServer/WMSServer",
     "RoC DLS INSPIRE terms", "orthophoto", "queried " + TODAY, "data/geodata/dls/",
     "declared north bound 35.208234; GetMap at site fully transparent (0 px) vs control 65525/65536 px -> NO coverage", "NONE"),
    ("S22", "Cyprus DLS INSPIRE BU_Buildings + CP_CadastralParcels (ArcGIS REST)", f"{DLS}/rest/services/INSPIRE",
     "RoC DLS INSPIRE terms", "vector (legacy cadastral plans)", "queried " + TODAY, "data/geodata/dls/",
     "EH itself absent; 1 legacy building 243 m2 (plan 18/42) 3.1 m NE of EH; 3 pre-1974 RoC cadastral parcels (1131-21/24E1-0-5-24/25/26) "
     "under EH - legacy RoC records, NOT current TRNC cadastre; not used for geometry", "LOW"),
    ("S23", "CIU official 360 virtual tour (3DVista)", "https://www.ciu.edu.tr/virtualtour/",
     "(c) CIU - no licence/download/API stated", "360 panos", "accessed " + TODAY, "-",
     "not downloaded; processing needs written permission from CIU", "REFERENCE ONLY"),
    ("S24", "360Gez (Istanbul, AI-based 3D scanning / virtual tours)", "https://360gez.com",
     "commercial - no public licence", "-", "searched " + TODAY, "-",
     "no CIU/North Cyprus tour found on site or web; contact hello@360Gez.com, +90 532 608 28 60", "NONE"),
    ("S19", "Local computer search (~/ Pictures, Downloads, Desktop, Documents; *.ifc/dwg/dxf/e57/las/ply/idf/epw, GPS-tagged photos)",
     "local home directory", "-", "-", TODAY, "-", "no EH photos, scans, CAD or plans found", "NONE"),
]

TOOLS = [  # free tools evaluated (GitHub / upstream)
    ("T01", "COLMAP 4.2.1 (conda-forge, CPU)", "https://github.com/colmap/colmap", "BSD-3", "SfM/MVS for on-site photos"),
    ("T02", "Open3D", "https://github.com/isl-org/Open3D", "MIT", "point-cloud registration/meshing"),
    ("T03", "IfcOpenShell", "https://github.com/IfcOpenShell/IfcOpenShell", "LGPL-3", "IFC authoring + validation"),
    ("T04", "Bonsai (Blender BIM)", "https://extensions.blender.org/add-ons/bonsai/", "GPL-3", "IFC editing in Blender (optional GUI)"),
    ("T05", "EnergyPlus 26.2.0", "https://github.com/NatLabRockies/EnergyPlus", "BSD-3-like", "energy simulation"),
    ("T06", "Blender 5.2.3 LTS (system)", "https://www.blender.org", "GPL", "modelling + render"),
    ("T07", "FreeCAD 1.1.3 (system)", "https://www.freecad.org", "LGPL", "CAD (IFC import available)"),
    ("T08", "CloudCompare 2.13 (Kali apt, needs sudo)", "https://github.com/CloudCompare/CloudCompare", "GPL", "point-cloud GUI inspection"),
    ("T09", "Meshroom", "https://github.com/alicevision/Meshroom", "MPL-2", "not installed: needs CUDA>=11 GPU path; COLMAP covers SfM"),
    ("T10", "Microsoft GlobalMLBuildingFootprints", "https://github.com/microsoft/GlobalMLBuildingFootprints", "ODbL", "footprint data"),
]


def write_inventory():
    out = P / "sources" / "source_inventory.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "source", "url", "license", "resolution_or_scale", "date", "local_path", "used_for", "usefulness"])
        w.writerows(INVENTORY)
        w.writerow([])
        w.writerow(["tool_id", "tool", "url", "license", "role"])
        w.writerows(TOOLS)
    return out


if __name__ == "__main__":
    steps = [("OSM buildings", lambda: overpass("query_buildings.overpassql", RAW / "osm" / "buildings_400m.json")),
             ("OSM detail", lambda: overpass("query_named.overpassql", RAW / "osm" / "near_buildings_detail.json")),
             ("MS footprints", ms_buildings), ("CIU map", ciu_map_polygons), ("documents", documents),
             ("imagery catalogues", imagery_catalogues), ("weather", weather),
             ("Overture", overture), ("Cyprus DLS", cyprus_dls), ("KartaView", kartaview)]
    failed = 0
    for name, fn in steps:
        try:
            fn(); print(f"[ok] {name}")
        except Exception as e:  # keep going: one dead source must not stop discovery
            failed += 1; print(f"[FAIL] {name}: {e}", file=sys.stderr)
    print("inventory ->", write_inventory())
    sys.exit(1 if failed else 0)
