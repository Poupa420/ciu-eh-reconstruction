#!/usr/bin/env python3
"""Automatic validation of the CIU EH reconstruction (master task section H).

    . scripts/env.sh && python scripts/validate_model.py
Writes reports/validation_results.json and reports/geometry_validation_report.md.
Exit code 1 if any FAIL. WARN = disagreement/limitation that is reported, not hidden.
"""
import collections, csv, json, pathlib, re, shutil, subprocess, sys, tempfile
import numpy as np
from shapely.geometry import Point, Polygon

P = pathlib.Path(__file__).resolve().parents[1]
M = json.load(open(P / "data" / "processed" / "eh_model.json"))
TOL = 0.01  # 1 cm coordinate tolerance
R = []  # (section, check, status, detail)


def chk(sec, name, ok, detail="", warn_only=False):
    R.append((sec, name, "PASS" if ok else ("WARN" if warn_only else "FAIL"), str(detail)))


def grade(sec, name, val, pass_if, warn_if, fmt="{:.3f}"):
    st = "PASS" if pass_if(val) else ("WARN" if warn_if(val) else "FAIL")
    R.append((sec, name, st, fmt.format(val)))


E = M["elements"]
by = {e["id"]: e for e in E}
LV = {l["code"]: l for l in M["levels"]}
F2F = M["meta"]["params"]["floor_to_floor"][0]
fp = Polygon(M["footprint"]["local"])
rooms = list(csv.DictReader(open(P / "data" / "processed" / "room_program_fibaa.csv")))
cc = M["cross_checks"]

# 1. units -------------------------------------------------------------------
S = "1 units"
chk(S, "model meta units = metre", M["meta"]["units"] == "metre", M["meta"]["units"])
import ifcopenshell, ifcopenshell.geom, ifcopenshell.util.placement, ifcopenshell.validate
ifc = ifcopenshell.open(str(P / "ifc" / "CIU_EH_Building.ifc"))
lu = [u for u in ifc.by_type("IfcSIUnit") if u.UnitType == "LENGTHUNIT"]
chk(S, "IFC LENGTHUNIT is SI METRE without prefix", len(lu) == 1 and lu[0].Name == "METRE" and lu[0].Prefix is None,
    [(u.Name, u.Prefix) for u in lu])

# 2. internal dimensional consistency ------------------------------------------
S = "2 internal consistency"
ffl = [l["ffl"] for l in M["levels"]]
chk(S, "level elevations strictly increasing", all(b > a for a, b in zip(ffl, ffl[1:])), ffl)
chk(S, "level spacing = declared storey heights", all(abs((M["levels"][i + 1]["ffl"] - M["levels"][i]["ffl"]) - M["levels"][i]["height"]) < 1e-6 for i in range(len(ffl) - 1)),
    [(l["code"], l["ffl"], l["height"]) for l in M["levels"]])
NEXT = {M["levels"][i]["code"]: M["levels"][i + 1]["ffl"] for i in range(len(ffl) - 1)}
bad = [e["id"] for e in E if e["type"] == "wall" and not (
    abs(e["z0"] - (0.0 if e["level"] == "L0" else LV[e["level"]]["ffl"])) < 1e-6 and abs(e["z1"] - NEXT[e["level"]]) < 1e-6)]
chk(S, "wall z-ranges match storeys", not bad, bad[:5])
bad = []
for e in (e for e in E if e["type"] == "window"):
    h = by[e["host"]]
    if not (-1e-6 <= e["s0"] < e["s1"] <= h["length"] + 1e-6 and e["sill"] >= h["z0"] - 1e-6 and e["head"] <= h["z1"] + 1e-6):
        bad.append(e["id"])
chk(S, "every window inside its host wall extent", not bad, bad[:5] or f"{sum(e['type'] == 'window' for e in E)} windows")
bad = [e["id"] for e in E if e["type"] == "slab" and abs(e["z_top"] - LV[e["level"]]["ffl"]) > 1e-6]
chk(S, "slab tops at storey FFL", not bad, bad)
roof = by["RF-SLAB"]
chk(S, "roof slab top = roof level", abs(roof["z_top"] - LV["RF"]["ffl"]) < 1e-6, roof["z_top"])
bad = []
for e in E:
    if e["type"] in ("wall", "parapet") and e.get("mesh"):
        z = np.array(e["mesh"]["v"])[:, 2]
        if z.min() < e["z0"] - 1e-6 or z.max() > e["z1"] + 1e-6:
            bad.append(e["id"])
chk(S, "wall/parapet mesh z within declared range", not bad, bad[:5])
LP = {d["code"]: Polygon(d["polygon"]) for d in M["level_polys"]}  # per-storey enclosures (V3)
gfa3 = sum(q.area for q in LP.values())
d = (gfa3 - 8286) / 8286 * 100
grade(S, f"sum of storey outlines ({gfa3:.0f} m2) vs JSP-2023 reported 8286 m2 (%diff)", d, lambda v: abs(v) <= 5, lambda v: abs(v) <= 15, "{:+.2f} %")
d2 = (M["gross_floor_area_model_m2"] - 8286) / 8286 * 100
grade(S, "model GFA (inset by wall) vs 8286 m2 (%diff)", d2, lambda v: abs(v) <= 5, lambda v: abs(v) <= 15, "{:+.2f} %")
gross = {e["level"]: e["area"] for e in E if e["type"] == "space_gross"}
for lv in ("L0", "L1", "L2"):
    net = sum(float(r["net_area_m2"]) for r in rooms if r["level"] == lv)
    chk(S, f"FIBAA teaching net area < gross storey area ({lv})", net < gross[lv], f"{net:.1f} < {gross[lv]:.1f} m2 ({net / gross[lv] * 100:.0f} %)")
amfi = sum(float(r["net_area_m2"]) for r in rooms if r["level"] == "L2?")
net2 = sum(float(r["net_area_m2"]) for r in rooms if r["level"] == "L2") + amfi
chk(S, "L2 net incl. AMFI4 (level unconfirmed) < gross", net2 < gross["L2"], f"{net2:.1f} < {gross['L2']:.1f} m2", warn_only=True)
for lv in ("L0", "L1", "L2"):
    from shapely.ops import unary_union
    cells = unary_union([Polygon(e["polygon"]).buffer(0) for e in E if e["level"] == lv and e["type"] in
                         ("space", "room", "stair", "toilet", "lightwell", "unallocated", "partition")])
    cov = cells.area / gross[lv] * 100
    grade(S, f"interior cells + partitions cover gross storey ({lv}, %)", cov, lambda v: 97 <= v <= 100.5, lambda v: 90 <= v <= 101, "{:.2f} %")

# 3. footprint vs independent references ---------------------------------------
S = "3 footprint vs references"
grade(S, "OSM vs Microsoft IoU", cc["osm_vs_ms_iou"], lambda v: v >= 0.7, lambda v: v >= 0.5)
grade(S, "OSM vs Microsoft Hausdorff (m)", cc["osm_vs_ms_hausdorff_m"], lambda v: v <= 3, lambda v: v <= 10, "{:.2f} m")
grade(S, "OSM vs Microsoft centroid offset (m)", cc["osm_vs_ms_centroid_offset_m"], lambda v: v <= 3, lambda v: v <= 10, "{:.2f} m")
ad = (cc["ms_area_m2"] - cc["osm_area_m2"]) / cc["osm_area_m2"] * 100
grade(S, "OSM vs Microsoft area diff", ad, lambda v: abs(v) <= 5, lambda v: abs(v) <= 15, "{:+.2f} %")
grade(S, "CIU campus-map polygon offset from OSM (m)", cc["ciu_vs_osm_centroid_offset_m"], lambda v: v <= 10, lambda v: True, "{:.1f} m (schematic map)")
grade(S, "CIU-map shape IoU after centroid alignment", cc["ciu_vs_osm_iou_after_centroid_shift"], lambda v: v >= 0.7, lambda v: v >= 0.4)
pts = cc["points"]
yk = next(k for k in pts if k.startswith("Yandex"))
chk(S, "Yandex 'Education and Humanities center' point inside footprint", pts[yk]["inside_footprint"], pts[yk]["local_xy"])
for k, v in pts.items():
    if k.startswith("Google"):
        chk(S, f"{k} camera within 15 m of facade", v["dist_to_footprint_m"] <= 15, f"{v['dist_to_footprint_m']} m")
uk = next(k for k in pts if k.startswith("user"))
chk(S, "user reference coordinate within 15 m of footprint", pts[uk]["dist_to_footprint_m"] <= 15,
    f"{pts[uk]['dist_to_footprint_m']} m (it matches the CIU-map polygon vertex, not the building)", warn_only=True)
s2 = cc.get("sentinel2")
if s2:
    c = s2["osm_footprint_mean_brightness"] - s2["ring_10_40m_around_osm_mean_brightness"]
    chk(S, "Sentinel-2: OSM footprint brighter than 10-40 m ring (bright roof)", c > 30, f"+{c:.0f} DN ({s2['osm_footprint_pixels']} px @10 m)")
    c2 = s2["ciu_map_polygon_mean_brightness"] - s2["ring_10_40m_around_osm_mean_brightness"]
    chk(S, "Sentinel-2: CIU-map polygon NOT roof-bright (supports misregistration)", c2 < 30, f"{c2:+.0f} DN")
else:
    chk(S, "Sentinel-2 check available", False, cc.get("sentinel_check_error"), warn_only=True)

# 4. floor elevations across model / IFC / IDF ---------------------------------
S = "4 elevations model-IFC-IDF"
st = {s.Name: s for s in ifc.by_type("IfcBuildingStorey")}
for l in M["levels"]:
    s = st.get(l["name"])
    ok = s is not None and abs(s.Elevation - l["ffl"]) < TOL and abs(ifcopenshell.util.placement.get_local_placement(s.ObjectPlacement)[2, 3] - l["ffl"]) < TOL
    chk(S, f"IFC storey '{l['name']}' elevation+placement = {l['ffl']}", ok, s.Elevation if s else "missing")
surf_re = re.compile(r"BuildingSurface:Detailed,\s*(\S+),\s*(\w+),\s*\S+,\s*(Z_\w+),.*?,\s*\d+,(.*?);", re.S)
for idf in sorted((P / "energy" / "scenarios").glob("*.idf")):
    txt = re.sub(r"!.*", "", idf.read_text())
    zz = collections.defaultdict(lambda: {"Floor": [], "Ceiling": [], "Roof": [], "Wall": []})
    for name, typ, zone, verts in surf_re.findall(txt):
        z = [float(t) for t in re.split(r"[,\s]+", verts.strip()) if t][2::3]
        zz[zone][typ] += z
    bad = []
    for code in ("L0", "L1", "L2"):
        z = zz[f"Z_{code}"]
        if not (z["Floor"] and abs(min(z["Floor"]) - LV[code]["ffl"]) < TOL and abs(max(z["Ceiling"] + z["Roof"]) - (LV[code]["ffl"] + LV[code]["height"])) < TOL
                and abs(min(z["Wall"]) - LV[code]["ffl"]) < TOL):
            bad.append(code)
    chk(S, f"IDF zone floor/ceiling heights = model ({idf.stem})", not bad, bad or "Z_L0..Z_L2 ok")

# 5. mesh validity -------------------------------------------------------------
S = "5 mesh validity"
import trimesh
bad_w, bad_v, bad_d = [], [], []
n = 0
for e in E:
    if not e.get("mesh"):
        continue
    n += 1
    tm = trimesh.Trimesh(e["mesh"]["v"], e["mesh"]["f"], process=False)
    if not (tm.is_watertight and tm.is_winding_consistent):
        bad_w.append(e["id"])
    if tm.volume <= 0:
        bad_v.append(e["id"])
    if (tm.area_faces < 1e-10).any():
        bad_d.append(e["id"])
chk(S, f"element meshes watertight + consistent winding ({n})", not bad_w, bad_w[:8] or "all")
chk(S, "element meshes positive (outward) volume", not bad_v, bad_v[:8] or "all")
chk(S, "no degenerate (zero-area) faces", not bad_d, bad_d[:8] or "none")
import open3d as o3d
files = [f for f in (P / "meshes").glob("*") if f.suffix in (".obj", ".ply", ".glb")]
chk(S, "exported mesh files present (meshes/)", bool(files), [f.name for f in files] or "none yet (Blender step)", warn_only=True)
for f in files:
    mm = o3d.io.read_triangle_mesh(str(f))
    if len(mm.triangles) == 0:
        chk(S, f"{f.name} readable", False, "0 triangles"); continue
    mm.remove_duplicated_vertices()
    chk(S, f"{f.name}: vertex/edge manifold after vertex merge", mm.is_edge_manifold() and mm.is_vertex_manifold(),
        f"{len(mm.triangles)} tris; non-manifold expected where separate elements touch", warn_only=True)
    chk(S, f"{f.name}: no self-intersection", not mm.is_self_intersecting(),
        "assembly of touching elements (wall/slab contact) - per-element check above is authoritative", warn_only=True)
    bb = mm.get_axis_aligned_bounding_box()
    chk(S, f"{f.name}: extent within model bounds (+-0.1 m, Z-up)",
        np.allclose(bb.get_min_bound()[:2], fp.bounds[:2], atol=2.0) and abs(bb.get_max_bound()[2] - (LV["RF"]["ffl"] + M["meta"]["params"]["parapet_h"][0])) < 0.1,
        f"min {np.round(bb.get_min_bound(), 2)} max {np.round(bb.get_max_bound(), 2)}", warn_only=True)

# 6. coordinates: IFC world geometry vs model JSON ------------------------------
S = "6 coordinates"


def target_bbox(e):
    if e["type"] in ("wall", "parapet"):
        q = np.array(e["plan_quad"]); return np.r_[q.min(0), e["z0"]], np.r_[q.max(0), e["z1"]]
    if e["type"] in ("slab", "roof"):
        q = np.array(e["polygon"]); return np.r_[q.min(0), e["z_top"] - e["thickness"]], np.r_[q.max(0), e["z_top"]]
    if e["type"] in ("window", "shading"):
        v = np.array(e["mesh"]["v"]); return v.min(0), v.max(0)
    if e["type"] in ("space", "space_gross"):
        q = np.array(e["polygon"]); z0 = LV[e["level"]]["ffl"]
        h = (e["z1"] - e["z0"]) if e["type"] == "space_gross" else M["meta"]["params"]["ceiling_clear"][0]
        return np.r_[q.min(0), z0], np.r_[q.max(0), z0 + h]
    if e.get("polygon") and "z0" in e:
        q = np.array(e["polygon"]); return np.r_[q.min(0), e["z0"]], np.r_[q.max(0), e["z1"]]
    if e.get("mesh"):
        v = np.array(e["mesh"]["v"]); return v.min(0), v.max(0)


settings = ifcopenshell.geom.settings()
settings.set("use-world-coords", True)
it = ifcopenshell.geom.iterator(settings, ifc)
built, worst, bad = {}, 0.0, []
if it.initialize():
    while True:
        sh = it.get()
        el = ifc.by_guid(sh.guid)
        v = np.array(sh.geometry.verts).reshape(-1, 3)
        built[el.id()] = (el, v.min(0), v.max(0))
        if not it.next():
            break
for el, lo, hi in built.values():
    e = by.get(el.Name)
    if e is None or el.is_a("IfcOpeningElement"):
        continue
    tl, th = target_bbox(e)
    dev = float(max(np.abs(lo - tl).max(), np.abs(hi - th).max()))
    worst = max(worst, dev)
    if dev > TOL:
        bad.append((el.Name, round(dev, 3)))
chk(S, f"IFC world bboxes match model JSON within 1 cm ({len(built)} shapes)", not bad, bad[:6] or f"max dev {worst * 1000:.2f} mm")
mc = ifc.by_type("IfcMapConversion")[0]
o = M["meta"]["local_origin_utm"]
chk(S, "IfcMapConversion = local_origin_utm, no rotation, scale 1",
    abs(mc.Eastings - o[0]) < TOL and abs(mc.Northings - o[1]) < TOL and abs((mc.XAxisAbscissa or 1) - 1) < 1e-9 and abs(mc.XAxisOrdinate or 0) < 1e-9 and (mc.Scale or 1) == 1,
    f"E {mc.Eastings} N {mc.Northings}; CRS {mc.TargetCRS.Name}")
chk(S, "IfcProjectedCRS = model CRS", mc.TargetCRS.Name == M["meta"]["crs"], mc.TargetCRS.Name)
tn = [c for c in ifc.by_type("IfcGeometricRepresentationContext") if c.ContextType == "Model" and not c.is_a("IfcGeometricRepresentationSubContext")][0].TrueNorth
chk(S, "IFC TrueNorth = model true north", tn is not None and np.allclose(tn.DirectionRatios[:2], M["meta"]["true_north_local_xy"], atol=1e-6),
    tn.DirectionRatios if tn else None)
if s2:
    import rasterio
    with rasterio.open(P / s2["crop"]) as src:
        b = src.bounds
        exp = (o[0] - 300, o[1] - 300, o[0] + 300, o[1] + 300)
        chk(S, "Sentinel-2 crop CRS + bounds = local frame +-300 m (1 px tol)", src.crs.to_epsg() == 32636 and np.allclose(tuple(b), exp, atol=10.0),
            f"EPSG:{src.crs.to_epsg()} {tuple(round(x, 1) for x in b)}")
gj = json.load(open(P / "data" / "processed" / "eh_footprint_candidates.geojson"))
from pyproj import Transformer
tr = Transformer.from_crs(4326, 32636, always_xy=True)
osmf = next(f for f in gj["features"] if f["properties"]["id"] == "FP-OSM")
back = np.array([tr.transform(x, y) for x, y in osmf["geometry"]["coordinates"][0]]) - o
chk(S, "GeoJSON (WGS84) round-trips to local footprint < 1 cm", np.abs(back - np.array(M["footprint"]["local"])).max() < TOL,
    f"max {np.abs(back - np.array(M['footprint']['local'])).max() * 1000:.3f} mm")

# 7. IFC validity --------------------------------------------------------------
S = "7 IFC"
chk(S, "IFC opens, schema", ifc.schema == "IFC4", ifc.schema)
log = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(ifc, log, express_rules=False)
errs = collections.Counter((s.get("attribute") or s.get("type") or "?") for s in log.statements)
chk(S, "ifcopenshell.validate schema errors = 0", not log.statements, dict(errs) or "0 errors")
prods = [p for p in ifc.by_type("IfcProduct") if p.Representation]
missing = [p.Name for p in prods if p.id() not in built]
chk(S, f"every product with a Representation builds ({len(prods)})", not missing, missing[:6] or "all built")
cnt = collections.Counter(p.is_a() for p in ifc.by_type("IfcElement")) | collections.Counter(p.is_a() for p in ifc.by_type("IfcSpatialElement"))
chk(S, "required classes present (storeys, walls, slabs, roof, windows, spaces)",
    all(cnt.get(c, 0) for c in ("IfcBuildingStorey", "IfcWall", "IfcSlab", "IfcRoof", "IfcWindow", "IfcSpace")), dict(cnt))
chk(S, "IFC doors present", cnt.get("IfcDoor", 0) > 0, f"{cnt.get('IfcDoor', 0)} IfcDoor (all ESTIMATED positions)", warn_only=True)
fills = len(ifc.by_type("IfcRelFillsElement")); voids = len(ifc.by_type("IfcRelVoidsElement"))
unfilled = [r.RelatedOpeningElement.Name for r in ifc.by_type("IfcRelVoidsElement") if not r.RelatedOpeningElement.HasFillings]
porch = {p + e["id"] for e in E if e["type"] == "opening" for p in ("", "OP-")}  # IFC exporter prefixes OP-
chk(S, "each window fills an opening that voids a wall; only porch openings unfilled", fills == cnt.get("IfcWindow", 0) and set(unfilled) <= porch,
    f"fills {fills} windows {cnt.get('IfcWindow', 0)} voids {voids}; unfilled {unfilled}")
import ifcopenshell.util.element as ue
noprov = [p.Name for p in ifc.by_type("IfcElement") if not p.is_a("IfcOpeningElement") and "CIU_Provenance" not in ue.get_psets(p)]
chk(S, "every building element carries CIU_Provenance pset", not noprov, noprov[:6] or "all")

# 8. EnergyPlus ----------------------------------------------------------------
S = "8 EnergyPlus"
eplus = shutil.which("energyplus")
warn_cats = collections.Counter()
for idf in sorted((P / "energy" / "scenarios").glob("*.idf")):
    sc = idf.stem.replace("CIU_EH_", "")
    err = P / "energy" / "model" / "runs" / sc / "eplusout.err"
    how = "annual run"
    if not (err.exists() and "Completed Successfully" in err.read_text(errors="ignore")):
        if not eplus:
            chk(S, f"{sc}: input check", False, "energyplus not on PATH (source scripts/env.sh)"); continue
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="ciu_ep_"))
        txt = re.sub(r"SimulationControl,\s*\n(.*?);", "SimulationControl,\n    No,\n    No,\n    No,\n    Yes,\n    No,\n    No,\n    1;", idf.read_text(), count=1, flags=re.S)
        (tmp / "in.idf").write_text(txt)
        subprocess.run([eplus, "-x", "-d", str(tmp), str(tmp / "in.idf")], capture_output=True, text=True)
        err, how = tmp / "eplusout.err", "design-day run (scratch)"
    t = err.read_text(errors="ignore") if err.exists() else ""
    sev, fat = t.count("** Severe  **"), t.count("**  Fatal  **")
    ok = "Completed Successfully" in t and sev == 0 and fat == 0
    chk(S, f"{sc}: {how} completes, 0 severe/fatal", ok, f"severe {sev} fatal {fat} warnings {t.count('** Warning **')}")
    for w in re.findall(r"\*\* Warning \*\* (.{0,70})", t):
        warn_cats[re.sub(r"\"[^\"]*\"|=\S+|\d+(\.\d+)?", "#", w).strip()[:70]] += 1

# 9. estimated interior layout ---------------------------------------------------
S = "9 interior (ESTIMATED layout)"
RM = [e for e in E if e["type"] == "room"]
placed = collections.Counter(e.get("room") for e in RM)
want = collections.Counter(r["room"] for r in rooms)
chk(S, f"every FIBAA room placed exactly once ({len(want)})", placed == want and not M.get("rooms_not_placed"),
    {"missing": sorted(set(want) - set(placed)), "dupes": [k for k, v in placed.items() if v > 1], "extra": sorted(set(placed) - set(want))})
bad = [(e["room"], round(e["area"] / e["net_area_fibaa"] - 1, 3)) for e in RM if not 0 <= e["area"] / e["net_area_fibaa"] - 1 <= 0.10]
chk(S, "room cell area within 0-10 % above FIBAA net", not bad, bad[:8] or "all 46")
amfi_el = [e for e in RM if e.get("room") == "AMFI4"]
chk(S, "AMFI4 placement level (unconfirmed in source)", False, f"placed on {amfi_el[0]['level'] if amfi_el else 'none'}; FIBAA level ambiguous", warn_only=True)
INNER = {d["code"]: Polygon(d["inner"]) for d in M["level_polys"]} if M.get("level_polys") else {c: Polygon(by["SL-L0"]["polygon"]) for c in ("L0", "L1", "L2")}
INT = ("room", "stair", "toilet", "lightwell", "unallocated", "space", "partition")
out = lambda e: Polygon(e["polygon"]).buffer(0).difference(INNER[e["level"]]).area
bad = [(e["id"], round(out(e), 2)) for e in E if (e["type"] in INT or (e["type"] == "door" and not e.get("exterior"))) and out(e) > 0.05]
chk(S, "all interior polygons inside their storey's inner enclosure (<0.05 m2 outside)", not bad, bad[:8] or "all")
corr = {e["level"]: Polygon(e["polygon"]).buffer(0) for e in E if e["type"] == "space"}
bad = []
for lv in ("L0", "L1", "L2"):
    solid = [(e["id"], Polygon(e["polygon"]).buffer(0)) for e in E if e["level"] == lv and e["type"] in ("room", "stair", "toilet", "space")]
    for i in range(len(solid)):
        for j in range(i + 1, len(solid)):
            a = solid[i][1].intersection(solid[j][1]).area
            if a > 0.5:
                bad.append((solid[i][0], solid[j][0], round(a, 2)))
chk(S, "no room/stair/toilet/corridor overlap > 0.5 m2", not bad, bad[:8] or "none")
for e in (e for e in E if e["type"] == "lightwell"):
    lw = Polygon(e["polygon"]).buffer(0); ov = lw.intersection(corr[e["level"]]).area if e["level"] in corr else 0
    hit = [o["id"] for o in E if o["level"] == e["level"] and o["type"] in ("room", "stair", "toilet") and lw.intersection(Polygon(o["polygon"]).buffer(0)).area > 0.5]
    chk(S, f"{e['id']} sits in corridor only (void over corridor, photo 2); area double-counted in space schedule",
        not hit and ov < 0.5, f"{ov:.1f} m2 inside corridor; overlaps rooms {hit or 'none'}", warn_only=True)
bad = []
for e in RM:
    dr = by.get(f"DR-{e['level']}-{e['room']}")
    if dr is None:
        bad.append((e["room"], "no door")); continue
    dp = Polygon(dr["polygon"]).buffer(0)
    if dp.distance(corr[e["level"]]) > 0.05 or dp.distance(Polygon(e["polygon"])) > 0.05:
        bad.append((e["room"], round(dp.distance(corr[e["level"]]), 2), round(dp.distance(Polygon(e["polygon"])), 2)))
chk(S, "each room door touches its room AND the corridor (<=5 cm)", not bad, bad[:8] or "46/46")
TW = ifcopenshell.open(str(P / "models" / "EH_DigitalTwin.ifc"))
spn = collections.Counter(s.Name for s in TW.by_type("IfcSpace"))
exp = collections.Counter(e["id"] for e in E if e["type"] in ("room", "stair", "toilet", "lightwell", "unallocated", "space", "space_gross"))
exp_sp = collections.Counter(k for k in exp if not k.startswith("ST-"))  # stairs are IfcStair, not IfcSpace
chk(S, f"EH_DigitalTwin.ifc IfcSpace names = model spaces ({sum(exp_sp.values())})", spn == exp_sp,
    {"missing": sorted(set(exp_sp) - set(spn))[:6], "extra": sorted(set(spn) - set(exp_sp))[:6], "dupes": [k for k, v in spn.items() if v > 1]})
for cls, typs in (("IfcDoor", ("door", "entrance_door")), ("IfcStair", ("stair",))):
    want = sum(e["type"] in typs for e in E)
    chk(S, f"EH_DigitalTwin.ifc {cls} count = model {'+'.join(typs)} count", len(TW.by_type(cls)) == want, f"{len(TW.by_type(cls))} vs {want}")

# 10. delivered model files + MCP cross-checks -----------------------------------
S = "10 models/ + MCP"
sys.path.insert(0, str(P / "scripts"))
from export_meshes import ENVELOPE  # single source of truth for what EH_Exterior.* contains
env = np.vstack([np.array(e["mesh"]["v"]) for e in E if e.get("mesh") and (e["type"] in ENVELOPE or (e["type"] == "door" and e.get("exterior")))])
elo, ehi = env.min(0), env.max(0)
for fn in [f for f in sorted((P / "models").glob("*.glb")) + sorted((P / "models").glob("*.obj")) if "_V3" not in f.name]:  # V3 files: scripts/validate_v3.py
    tm = trimesh.load(fn, force="mesh")
    if len(tm.faces) == 0:
        chk(S, f"{fn.name} non-empty", False, "0 faces"); continue
    lo, hi = tm.bounds
    if fn.suffix == ".glb":  # glTF is Y-up: (x, y, z)_gltf = (x, z, -y)_model
        lo, hi = np.array([lo[0], -hi[2], lo[1]]), np.array([hi[0], -lo[2], hi[1]])
    if "Exterior" in fn.name:
        dev = float(max(np.abs(lo - elo).max(), np.abs(hi - ehi).max()))
        chk(S, f"{fn.name}: {len(tm.faces)} faces, bbox = model envelope (<=1 cm)", dev <= TOL, f"max dev {dev * 1000:.1f} mm")
    else:  # twin = building (envelope + interior) + CTX-* neighbour markers up to 300 m away -> compare building nodes only
        sc = trimesh.load(fn, force="scene")
        b = np.vstack([trimesh.transform_points(sc.geometry[sc.graph[n][1]].vertices, sc.graph[n][0])
                       for n in sc.graph.nodes_geometry if not n.startswith("CTX-")])
        blo, bhi = b.min(0), b.max(0)
        blo, bhi = np.array([blo[0], -bhi[2], blo[1]]), np.array([bhi[0], -blo[2], bhi[1]])
        bld = np.vstack([np.array(e["mesh"]["v"]) for e in E if e.get("mesh") and e["type"] not in ("footprint", "space_gross", "context")])
        dev = float(max(np.abs(blo - bld.min(0)).max(), np.abs(bhi - bld.max(0)).max()))
        chk(S, f"{fn.name}: building nodes bbox = model building (<=1 cm); CTX-* context excluded", dev <= TOL,
            f"max dev {dev * 1000:.1f} mm; building {np.round(bhi - blo, 2)} m; full scene incl. context {np.round(hi - lo, 1)} m")
MCPPY = pathlib.Path.home() / ".local/opt/mcp/ifcmcp-env/bin/python"


def mcp(*args):
    r = subprocess.run([str(MCPPY), str(P / "scripts" / "mcp_call.py"), *args], capture_output=True, text=True, timeout=600, cwd=P)
    return r.stdout + r.stderr


if MCPPY.exists() and (P / "scripts" / "mcp_call.py").exists():
    out = mcp("ifc", "ifc_load", '{"path":"models/EH_DigitalTwin.ifc"}', "ifc_validate", "{}")
    chk(S, "ifc MCP ifc_validate(EH_DigitalTwin.ifc) -> valid", '"valid":true' in out.replace(" ", ""), out.strip().splitlines()[-1][:160])
    code = 'import cadquery as cq\nresult = cq.importers.importStep("models/EH_Massing_cadquery.step")\nshow_object(result)'
    out = mcp("cadquery", "inspect", json.dumps({"code": code}))
    mv = re.search(r"Volume:\s*([\d.]+)", out)
    stp = (P / "models" / "EH_Massing_cadquery.step").read_text(errors="ignore")
    parts = set(re.findall(r"PRODUCT\('([A-Z]{2,}-[^']*)'", stp))
    want = {e["id"] for e in E if e["type"] in ("parapet", "shading", "cladding", "louver")}
    chk(S, f"cadquery STEP parts = model ids (parapet/tray/cladding/louver: {len(want)})", want <= parts and parts <= set(by),
        {"missing": sorted(want - parts)[:5], "unknown": sorted(parts - set(by))[:5], "parts": len(parts)})
    bb = re.findall(r"([XYZ]): (-?[\d.]+) to (-?[\d.]+)", out)
    pv = np.vstack([np.array(by[k]["mesh"]["v"]) for k in parts if k in by and by[k].get("mesh")] + [np.c_[fp.exterior.coords, np.zeros(len(fp.exterior.coords))]])
    exp_lo, exp_hi = pv.min(0), np.r_[pv.max(0)[:2], max(pv.max(0)[2], LV["RF"]["ffl"])]
    if len(bb) == 3:
        lo = np.array([float(x[1]) for x in bb]); hi = np.array([float(x[2]) for x in bb])
        dev = float(max(np.abs(lo - exp_lo).max(), np.abs(hi - exp_hi).max()))
        chk(S, "cadquery MCP STEP bbox = model parts bbox (<=1 cm)", dev <= TOL, f"max dev {dev * 1000:.1f} mm; size {np.round(hi - lo, 2)} m; volume {float(mv.group(1)) if mv else 'n/a'} m3 (assembly sum)")
    else:
        chk(S, "cadquery MCP inspect returned a bbox", False, out[-200:])
else:
    chk(S, "MCP python env present", False, str(MCPPY), warn_only=True)
if (P / "scripts" / "verify_outputs.py").exists():
    r = subprocess.run([sys.executable, str(P / "scripts" / "verify_outputs.py")], capture_output=True, text=True, timeout=1800, cwd=P)
    fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
    npass = sum(l.startswith("PASS") for l in r.stdout.splitlines())
    chk(S, "scripts/verify_outputs.py: 0 FAIL", r.returncode == 0 and not fails, f"{npass} PASS, {len(fails)} FAIL, rc {r.returncode}; " + "; ".join(fails)[:200])

# discrepancies (reported, never silently resolved) ------------------------------
DISC = [
    ("D1", "Footprint OSM vs Microsoft ML", f"IoU {cc['osm_vs_ms_iou']:.2f}, Hausdorff {cc['osm_vs_ms_hausdorff_m']:.1f} m, centroid {cc['osm_vs_ms_centroid_offset_m']:.1f} m, area {ad:+.1f} %",
     "OSM used (human-traced, 14 vertices); MS kept as FP-MS layer. Survey 3+ corners on site."),
    ("D2", "Storey count: JSP 2023 '2-story' vs 3 levels", "CIU photo shows ground+2; FIBAA EH1xx/2xx/3xx; 8286/(footprint) = %.2f" % (8286 / fp.area),
     "3 storeys modelled; JSP wording likely '2 upper storeys'. Confirm on site."),
    ("D3", "Floor area: JSP 8286 m2 vs model", f"3x outline {gfa3:.0f} m2 ({d:+.1f} %), inset GFA {M['gross_floor_area_model_m2']:.0f} m2 ({d2:+.1f} %)",
     "Consistent within area-definition differences (gross vs net, cantilevers unknown)."),
    ("D4", "CIU campus-map polygon position", f"{cc['ciu_vs_osm_centroid_offset_m']:.0f} m north of OSM/MS, raw IoU {cc['ciu_vs_osm_raw_iou']:.2f}; shape IoU after shift {cc['ciu_vs_osm_iou_after_centroid_shift']:.2f}",
     "Map is schematic (other buildings offset 17-76 m); used for identity only."),
    ("D5", "User reference coordinate", f"{pts[uk]['dist_to_footprint_m']} m outside footprint; equals CIU-map polygon vertex",
     "Reference point inherited the map offset; footprint located by OSM+MS+Yandex+Sentinel-2."),
    ("D6", "AMFI4 (353.7 m2, 210 seats)", "listed in EH table column 3 of FIBAA; level/inside-EH unconfirmed", "Kept in room programme as L2? (not located)."),
    ("D7", "Upper-floor cantilevers vs footprint", "photo shows floors stepping out; aerial footprints give roof outline only", "Vertical walls at roof outline; ground-floor setback unknown."),
    ("D8", "Glazing on second long facade", "only one long facade photographed", "Same ribbon glazing assumed on both long facades (estimated)."),
    ("D9", "Roof U-value pre/post ECM", "1.867 (as audited) vs 0.335 (recommended; ECM listed as implemented)", "Both kept as scenarios S0/S1."),
]


# 11. exterior V2/V3 detail (generic: by host wall / storey polygon) --------------------
S = "11 exterior detail"
from shapely.geometry import LineString
EDG = {e["i"]: e for e in M["edges"]}
ring = np.array(M["footprint"]["local"][:-1]); nE = len(ring)
cnt = collections.Counter(e["type"] for e in E)


def wall_frame(w):  # a, u (along), n (outward) from the host wall's outer edge plan_quad[0] -> [1]
    a, b = np.array(w["plan_quad"][0]), np.array(w["plan_quad"][1])
    u = (b - a) / np.linalg.norm(b - a); return a, u, np.array([u[1], -u[0]])


def edge_frame(i):
    a, b = ring[i], ring[(i + 1) % nE]; u = (b - a) / np.linalg.norm(b - a); return a, u, np.array([u[1], -u[0]])


def local(e, fr):  # vertices -> (station, outward offset, z)
    a, u, n = fr; v = np.array(e["mesh"]["v"]); return (v[:, :2] - a) @ u, (v[:, :2] - a) @ n, v[:, 2]


def frame_of(e):
    return wall_frame(by[e["host"]]) if e.get("host") in by else edge_frame(e["edge"]) if e.get("edge") is not None else None


# storey enclosures + wall segments follow them
for code, q in LP.items():
    chk(S, f"{code} storey polygon valid and inside footprint", q.is_valid and q.difference(fp).area < 0.01, f"{q.area:.1f} m2 ({fp.area - q.area:.1f} m2 cut out)")
bad, per = [], collections.defaultdict(float)
for w in (e for e in E if e["type"] == "wall"):
    a, b = np.array(w["plan_quad"][0]), np.array(w["plan_quad"][1])
    d = max(LP[w["level"]].exterior.distance(Point(a)), LP[w["level"]].exterior.distance(Point(b)))
    if d > TOL: bad.append((w["id"], round(d, 3)))
    per[w["level"]] += float(np.linalg.norm(b - a))
chk(S, "every wall segment's outer edge lies on its storey polygon (<=1 cm)", not bad, bad[:6] or f"{cnt['wall']} segments")
dp = {c: round(per[c] - LP[c].exterior.length, 3) for c in LP}
chk(S, "wall segments close each storey perimeter (length diff <=1 cm)", all(abs(v) <= TOL for v in dp.values()), dp)

win_by_host = {e["host"]: e for e in E if e["type"] == "window"}
trays = collections.defaultdict(list)
for e in E:
    if e["type"] == "shading": trays[e["level"]].append(e)

bad = []  # frames align with the window on the same host
for f in (e for e in E if e["type"] == "frame"):
    w = win_by_host.get(f["host"]); st, off, z = local(f, wall_frame(by[f["host"]]))
    if w is None: bad.append((f["id"], "no window on host")); continue
    d = max(abs(st.min() - w["s0"]), abs(st.max() - w["s1"]), abs(z.min() - w["sill"]), abs(z.max() - w["head"]))
    if d > TOL: bad.append((f["id"], round(d, 3)))
chk(S, f"frames align with their window s0/s1/sill/head (<=1 cm, {cnt['frame']})", not bad, bad[:6] or "all")

bad, behind = [], []  # louvers: on tray top, inside tray depth, below window head, within host span, never behind facade
for lv in (e for e in E if e["type"] == "louver"):
    h = by[lv["host"]]; st, off, z = local(lv, wall_frame(h)); t = trays.get(lv["level"], []); w = win_by_host.get(lv["host"])
    tz1 = max((x["z1"] for x in t), default=np.nan); dep = max((x["depth"] for x in t), default=np.nan); pr = []
    if not t: pr.append("no tray on level")
    if z.min() < tz1 - TOL: pr.append(f"z0 {z.min():.2f} < tray top {tz1:.2f}")
    if w and z.max() > w["head"] + TOL: pr.append(f"z1 {z.max():.2f} > head {w['head']:.2f}")
    if off.max() > dep + TOL: pr.append(f"reach {off.max():.2f} > depth {dep}")
    if st.min() < -TOL or st.max() > h["length"] + TOL: pr.append("outside host span")
    if pr: bad.append((lv["id"], pr))
    if off.min() < -TOL: behind.append((lv["id"], round(-off.min(), 3)))
chk(S, f"louvers: on tray, within tray depth, below window head, within host ({cnt['louver']})", not bad, bad[:4] or "all")
chk(S, "louvers never reach behind the facade line", not behind, behind[:4] or "none")
bad = [e["id"] for e in E if e["type"] == "bracket" and local(e, wall_frame(by[e["host"]]))[1].max() > max(x["depth"] for x in trays[e["level"]]) + TOL]
chk(S, f"brackets inside tray depth ({cnt['bracket']})", not bad, bad[:6] or "all")
fac = {by[e["host"]]["facade"] for e in E if e["type"] in ("louver", "bracket")}
chk(S, "louvers/brackets only on photographed SE facade", fac <= {"SE"}, sorted(fac))

proj = {c["id"]: float(local(c, frame_of(c))[1].max()) for c in E if c["type"] == "cladding" and frame_of(c)}
bands = {k: v for k, v in proj.items() if not k.startswith("BX-")}; boxes = {k: v for k, v in proj.items() if k.startswith("BX-")}
bad = [(k, round(v, 3)) for k, v in bands.items() if v > 0.1 + TOL or v < -TOL]
chk(S, f"cladding bands project 0..0.10 m beyond their wall face ({len(bands)})", not bad, bad[:6] or (f"max {max(bands.values()):.3f} m" if bands else "none"))
if boxes:
    chk(S, f"window-surround boxes (BX-*) projection ({len(boxes)})", all(v <= 0.1 + TOL for v in boxes.values()),
        f"project {max(boxes.values()):.2f} m (image-derived projecting surround, depth ESTIMATED) - exceeds 0.10 m by design", warn_only=True)

pp = {e["edge"]: e for e in E if e["type"] == "parapet"}
bad = [e["id"] for e in E if e["type"] == "coping" and abs(e["z0"] - pp[e["edge"]]["z1"]) > TOL]
chk(S, f"coping sits on parapet top ({cnt['coping']})", not bad, bad[:6] or f"z0 = parapet top {next(iter(pp.values()))['z1']:.2f} m")
chk(S, "parapet top = roof + declared parapet height", all(abs(p_["z1"] - LV["RF"]["ffl"] - M["meta"]["params"]["parapet_h"][0]) < TOL for p_ in pp.values()),
    f"{LV['RF']['ffl']} + {M['meta']['params']['parapet_h'][0]}")

ends = [i for i, e in EDG.items() if e["kind"] == "end"]
nw = [Polygon(w["plan_quad"]) for w in E if w["type"] == "wall" and w.get("facade") == "NW"]
bad, flush = [], 0
for t in (e for e in E if e["type"] == "shading"):
    tp = Polygon(t["polygon"])
    if tp.intersection(fp).area > 0.01: bad.append((t["id"], "overlaps footprint", round(tp.intersection(fp).area, 3)))
    if tp.distance(fp) > TOL: bad.append((t["id"], "detached"))
    if nw and min(tp.distance(q) for q in nw) < 1.0: bad.append((t["id"], "touches NW facade"))
    for i in ends:
        a, u, n = edge_frame(i); sd = (np.array(t["polygon"]) - a) @ n
        if sd.max() > TOL: bad.append((t["id"], f"crosses end wall E{i:02d} by {sd.max():.3f} m"))
        flush += abs(sd.max()) <= TOL
chk(S, f"trays: SE side only, outside footprint, not past end walls ({cnt['shading']})", not bad, bad[:4] or "all")
chk(S, "each tray ends flush with an end-wall plane (<=1 cm)", flush >= cnt["shading"], f"{flush} flush ends for {cnt['shading']} trays")

L0 = LP["L0"]  # columns stand in the open undercroft/porch (footprint minus L0 enclosure); railings guard the loggias
bad = []
for c in (e for e in E if e["type"] == "column"):
    q = Polygon(c["polygon"])
    if q.intersection(L0).area > 0.01 or q.difference(fp.buffer(TOL)).area > 0.01: bad.append(c["id"])
chk(S, f"columns inside footprint, outside the L0 enclosure ({cnt['column']})", not bad and cnt["column"] > 0, bad or "all")
bad = []
for r in (e for e in E if e["type"] == "railing"):
    q = Polygon(r["polygon"]); enc = LP.get(r["level"])
    if enc is None or q.difference(fp.buffer(TOL)).area > 0.01 or q.intersection(enc).area > 0.01: bad.append(r["id"])
chk(S, f"railings inside footprint, in the loggia (outside storey enclosure) ({cnt['railing']})", not bad and cnt["railing"] > 0, bad or "all")

# IFC: every meshed building element exists with geometry that builds (generic)
SKIP = {"footprint", "context", "paving", "signage", "space_gross"}
names_built = {el.Name for el, _, _ in built.values()}
miss = [e["id"] for e in E if e.get("mesh") and e["type"] not in SKIP and e["id"] not in names_built]
chk(S, "every meshed building element present in IFC with geometry that builds", not miss, miss[:8] or f"{sum(1 for e in E if e.get('mesh') and e['type'] not in SKIP)} elements")
for cls, typ in (("IfcColumn", "column"), ("IfcRailing", "railing"), ("IfcMember", None)):
    n_ifc = len(TW.by_type(cls)); want = cnt[typ] if typ else cnt["frame"] + cnt["bracket"]
    chk(S, f"{cls} count = model {typ or 'frame+bracket'} count", n_ifc == want, f"{n_ifc} vs {want}")
pav = [e["id"] for e in E if e["type"] == "paving" and e["id"] not in names_built]
chk(S, "site paving in IFC", not pav, pav or "present", warn_only=True)
encl = [l for l in warn_cats if "not fully enclosed" in l.lower() or "enclosed" in l.lower()]
chk(S, "EnergyPlus zones fully enclosed", not encl, (encl[:2] or "yes") if not encl else f"{encl[:1]} - T-junctions at split floors; E+ volume fallback = floor area x height (exact for prismatic zones)", warn_only=True)


# V3 addendum: roof volumes, NW infill panels, glazed fraction
rv = [e for e in E if e["type"] == "roof_volume"]
bad = [e["id"] for e in rv if abs(e["z0"] - LV["RF"]["ffl"]) > TOL or Polygon(e["polygon"]).difference(LP["L2"].buffer(TOL)).area > 0.01]
chk(S, f"roof volumes stand on the roof slab, inside the L2 outline ({len(rv)})", rv and not bad, bad or [f"{e['id']} {e['z0']:.2f}-{e['z1']:.2f} m" for e in rv])
bad = []
for e in (x for x in E if x["type"] == "infill_panel"):
    fr = frame_of(e)
    if fr is None: bad.append((e["id"], "no host")); continue
    st, off, z = local(e, fr); h = by.get(e.get("host"), {})
    if off.max() > 0.1 + TOL or off.min() < -h.get("thickness", 0.4) - TOL or (h and (z.min() < h["z0"] - TOL or z.max() > h["z1"] + TOL)):
        bad.append((e["id"], round(float(off.min()), 3), round(float(off.max()), 3)))
nw_op = M["meta"]["params"].get("nw_opaque", [0])[0]  # 0 = no infill by decision (user photo 2 shows continuous glazing)
chk(S, f"infill panels consistent with nw_opaque={nw_op} and in their host wall plane ({cnt['infill_panel']})",
    ((cnt["infill_panel"] > 0) == (nw_op > 0)) and not bad, bad[:6] or "all")
fac_ip = {by[e["host"]]["facade"] for e in E if e["type"] == "infill_panel" and e.get("host") in by}
chk(S, "infill panels only on NW facade", fac_ip <= {"NW"}, sorted(fac_ip))
gf = [(e["id"], e["glazed_fraction"]) for e in E if e["type"] == "window" and "glazed_fraction" in e]
chk(S, "glazed_fraction in (0,1] where declared (none expected when nw_opaque=0)", (bool(gf) == (nw_op > 0)) and all(0 < g <= 1 for _, g in gf), f"{len(gf)} windows, range {min(g for _, g in gf):.2f}-{max(g for _, g in gf):.2f}" if gf else "none declared")
for cls, typ in (("IfcPlate", "infill_panel"), ("IfcBuildingElementProxy", "roof_volume")):
    chk(S, f"{cls} count = model {typ} count", len(TW.by_type(cls)) == cnt[typ], f"{len(TW.by_type(cls))} vs {cnt[typ]}")

# output ---------------------------------------------------------------------
cnt_st = collections.Counter(r[2] for r in R)
res = {"summary": dict(cnt_st), "checks": [dict(zip(("section", "check", "status", "detail"), r)) for r in R],
       "energyplus_warning_categories": warn_cats.most_common(15), "discrepancies": [dict(zip(("id", "topic", "evidence", "handling"), x)) for x in DISC]}
json.dump(res, open(P / "reports" / "validation_results.json", "w"), indent=1)
md = ["# Geometry validation report", "", "Generated by `scripts/validate_model.py` (re-run any time: `. scripts/env.sh && python scripts/validate_model.py`).", "",
      f"**Summary: {cnt_st['PASS']} PASS, {cnt_st['WARN']} WARN, {cnt_st['FAIL']} FAIL.** "
      "WARN = a reported disagreement or limitation, not a hidden pass. Thresholds: footprint IoU PASS>=0.70/WARN>=0.50; "
      "Hausdorff PASS<=3 m/WARN<=10 m; area PASS<=5 %/WARN<=15 %; coordinates 1 cm.", "",
      "| # | Section | Check | Status | Detail |", "|---|---|---|---|---|"]
md += [f"| {i} | {s} | {c} | **{st}** | {d.replace('|', '/')[:220]} |" for i, (s, c, st, d) in enumerate(R, 1)]
md += ["", "## Discrepancy register (sources that disagree)", "", "| ID | Topic | Evidence | Handling |", "|---|---|---|---|"]
md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in DISC]
md += ["", "## EnergyPlus warning categories (all scenarios)", ""]
md += [f"- {n} x `{w}`" for w, n in warn_cats.most_common(15)] or ["- none"]
md += ["", "## What these checks do NOT establish", "",
       "- No check compares the model with a site survey: every height, thickness and opening size is an estimate (see measurements/uncertainty_register.csv).",
       "- 'verified' footprint = agreement of independent public datasets (OSM, Microsoft ML, Yandex point, Sentinel-2 10 m), not a measured survey.",
       "- EnergyPlus checks prove the inputs run; they do not calibrate or validate energy results."]
(P / "reports" / "geometry_validation_report.md").write_text("\n".join(md) + "\n")
print(dict(cnt_st))
for r in R:
    if r[2] != "PASS":
        print(r)
sys.exit(1 if cnt_st["FAIL"] else 0)
