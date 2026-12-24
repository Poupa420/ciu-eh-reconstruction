"""EH building, V4 energy model: geometry -> EnergyPlus -> per-surface results.  NOT CALIBRATED (no metered EH data is public).

  .venv/bin/python scripts/v4/energy.py            everything: 18 runs, V3 -> V4 ladder, both JSON files, tables of the report (about 35 min, 4 threads)
  options: --check  geometry asserts and the base run only;  --report  rewrite the report tables from the JSON files;  --source v3  test on V3 geometry

Per storey the outline is split into thermal zones: unconditioned (corridor, voids, stairs; one variant conditions the stairs) and conditioned (the rest,
one zone per connected part, so the two sides of the corridor are separate). Storey heights come from levels.json.
"""
import argparse, collections, concurrent.futures, hashlib, json, os, pathlib, re, shutil, sqlite3, subprocess, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union

P = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(P / "scripts"))
from reconstruct import cap_tris, idf_obj, read_rooms  # noqa: E402

V4 = P / "data/processed/v4"
EP = pathlib.Path(os.environ.get("ENERGYPLUS_DIR", pathlib.Path.home() / ".local/opt/EnergyPlus-26.2.0")) / "energyplus"
WX = P / "energy/weather"
TMY = WX / "CYP_NI_Lefkosa.175150_TMYx.2011-2025"
WEATHER = {"TMYx": TMY / f"{TMY.name}.epw",
           **{f"AMY{y}": WX / f"amy/CIU_Haspolat_AMY_{y}_OpenMeteo_era5_seamless.epw" for y in (2023, 2024, 2025)}}
CODES = ("L0", "L1", "L2")
WALL_T = 0.32  # TEAM-SURVEY, VERIFIED
N_LAMPS, N_APPL, W_APPL = 1148, 200, 150.0  # counts: Akhgar 2023; W per appliance ASSUMED

# state A "as audited" (about 2020). U wall/window: derived from the audit's HAP table; SHGC, lamp W, ACH, schedules ASSUMED
BASE = dict(roofU=1.867, wallU=1.41, winU=3.34, shgc=0.60, lampW=18.0, ach=0.5, cool=24.0, heat=22.0, cop=2.0,
            stairs_cond=False, corr_cond="none", louver_tau=0.0, wx="TMYx")
RUNS = {
    "A_as_audited": {},
    "A_stairs_conditioned": dict(stairs_cond=True),
    "A_upper_corridors_conditioned": dict(corr_cond="upper"),
    "B_measures_claimed_2023": dict(roofU=0.335, lampW=9.0, cop=4.0),
    "S_roofU_0.335": dict(roofU=0.335),
    "S_wallU_1.2": dict(wallU=1.2), "S_wallU_2.0": dict(wallU=2.0),
    "S_glass_low": dict(winU=2.7, shgc=0.40), "S_glass_high": dict(winU=5.7, shgc=0.75),
    "S_ach_0.3": dict(ach=0.3), "S_ach_1.5": dict(ach=1.5),
    "S_cool_22.5": dict(cool=22.5), "S_cool_26": dict(cool=26.0),
    "S_heat_20": dict(heat=20.0),
    "S_lamp_36W": dict(lampW=36.0),
    "W_AMY2023": dict(wx="AMY2023"), "W_AMY2024": dict(wx="AMY2024"), "W_AMY2025": dict(wx="AMY2025"),
}  # COP needs no run: electricity = load / COP
V3_ZLEV = {"L0": (0.45, 3.90), "L1": (3.90, 8.10), "L2": (8.10, 12.30)}  # levels.json, "supersedes"
_v3 = dict(corr_cond="all", stairs_cond=True)
LADDER = {  # V3 -> V4, one change at a time: name -> (V3 heights?, inputs)
    "1_V3_rebuilt": (True, dict(_v3, louver_tau=0.5, wallU=1.5, winU=3.0, heat=20.0)),
    "2_audit_derived_U_and_22C": (True, dict(_v3, louver_tau=0.5)),
    "3_opaque_shelves": (True, _v3),
    "4_corridor_stairs_unconditioned": (True, {}),
    "5_V4_storey_heights": (False, {}),
}  # step 6 = the V4 geometry itself, run A_as_audited


# ---------------------------------------------------------------- geometry input -> one normal form
def load_levels():
    L = json.load(open(V4 / "levels.json"))
    z = [L["ffl"][c] for c in CODES] + [L["roof_slab_top"]]
    return L, {c: (z[i], z[i + 1]) for i, c in enumerate(CODES)}


def outline_from(facades, code):
    """Largest ring closed by the facade segments of one storey."""
    segs = [LineString([np.round(f["a"], 2), np.round(f["b"], 2)]) for f in facades if f["level"] == code]
    polys = list(polygonize(unary_union(segs)))
    assert polys, f"{code}: facade segments do not close a ring"
    return max(polys, key=lambda p: p.area)


def load_v3(z):
    m = json.load(open(P / "data/processed/eh_model_v3.json"))
    old = [l["ffl"] for l in m["levels"]]
    zmap = lambda v: float(np.interp(v, [0] + old + [old[-1] + 3], [0] + [z[c][0] for c in CODES] + [z["L2"][1], z["L2"][1] + 3]))
    win = {e["host"]: e for e in m["elements"] if e["type"] == "window"}
    fac, wins, spaces, shades, louvers = [], [], [], [], set()
    for e in m["elements"]:
        t = e["type"]
        if t == "wall":
            a, b = map(np.array, e["plan_quad"][:2])
            fac.append(dict(id=e["id"], level=e["level"], a=a, b=b))
            if g := win.get(e["id"]):
                u = (b - a) / np.linalg.norm(b - a)
                sill, head = zmap(g["sill"]), zmap(g["head"])
                wins.append(dict(id=g["id"], level=e["level"], a=a + u * g["s0"], b=a + u * g["s1"], sill=sill, head=head,
                                 area=g["width"] * (head - sill) * g.get("glazed_fraction", 1.0)))
        elif t in ("space", "lightwell"):
            spaces.append(dict(id=e["id"], level=e["level"], poly=Polygon(e["polygon"]).buffer(0), cond=False,
                               kind="void" if t == "lightwell" else "corridor"))
        elif t == "stair_flight":  # V3 has no stair space: the plan hull of the flight, on the storey it starts from
            spaces.append(dict(id=e["id"], level=e["level"], cond=True, kind="stairs",
                               poly=shapely.MultiPoint([v[:2] for me in ([e["mesh"]] if "v" in e["mesh"] else e["mesh"]) for v in me["v"]]).convex_hull))
        elif t in ("room", "toilet", "unallocated"):
            spaces.append(dict(id=e["id"], level=e["level"], poly=Polygon(e["polygon"]).buffer(0), cond=True, kind=t))
        elif t == "shading":  # opaque tray
            shades += [(f"{e['id']}_{k}", [(x, y, zmap(e["z"])) for x, y in tr]) for k, tr in enumerate(cap_tris(Polygon(e["polygon"])))]
        elif t == "louver":  # opaque slab-edge shelf; V3 wrongly made this 50 % transparent glass
            shades.append((e["id"], [(x, y, zmap(v)) for x, y, v in e["quad3d"]]))
            louvers.add(e["id"])
        elif t == "parapet":
            (ax, ay), (bx, by) = e["plan_quad"][:2]
            z0, z1 = zmap(e["z0"]), zmap(e["z1"])
            shades.append((e["id"], [(bx, by, z1), (bx, by, z0), (ax, ay, z0), (ax, ay, z1)]))
    out = {c: outline_from(fac, c) for c in CODES}
    return dict(zlev=z, louvers=louvers, walls=fac, windows=wins, spaces=spaces, shades=shades, outlines=out, roof_id="RF-SLAB", sky=[("LW-SKYLIGHT", s["poly"]) for s in spaces if s["kind"] == "void" and s["level"] == "L2"],
                label="V3 geometry (data/processed/eh_model_v3.json), TEST ONLY")


def wide(t):
    """False for sliver triangles, which EnergyPlus collapses to a line (severe error)."""
    return Polygon(t).area > 0.01 * max(np.hypot(t[k][0] - t[k - 1][0], t[k][1] - t[k - 1][1]) for k in range(3)) + 2e-3


def plan(e):
    """Plan projection of an element."""
    if e.get("prism"):
        return Polygon(e["prism"]["poly"]).buffer(0)
    v = np.array(e["mesh"]["v"])[:, :2]
    t = [Polygon(v[f]) for f in e["mesh"]["f"]]
    return unary_union([x.buffer(0) for x in t if x.area > 1e-6])


def long_axis(g):
    r = np.array(g.minimum_rotated_rectangle.exterior.coords)
    k = int(np.argmax(np.linalg.norm(np.diff(r[:4], axis=0), axis=1)))
    return (r[k] + r[k - 1]) / 2, (r[k + 1] + r[(k + 2) % 4]) / 2


def load_v4(z):
    """exterior.json: walls, meta.facades[].ribbons (glazed openings), role 'shading'. interior.json: role 'space' with a conditioned flag."""
    files = {n: hashlib.sha256((V4 / n).read_bytes()).hexdigest() for n in ("exterior.json", "interior.json", "levels.json", "footprint.json")}
    X = json.load(open(V4 / "exterior.json"))
    ring = np.array(json.load(open(V4 / "footprint.json"))["v4_adopted"]["outline"])
    lv = json.load(open(V4 / "levels.json"))
    assert X["meta"]["levels"]["ffl"] == lv["ffl"] and X["meta"]["levels"]["roof_slab_top"] == lv["roof_slab_top"], "exterior.json was built on other levels: rerun exterior.py"
    soffits = [(e["id"], plan(e)) for e in X["elements"] if e["id"].startswith("EX-SOFFIT")]
    foot, out, walls, wins, shades = Polygon(ring), {}, [], [], []
    W = {e["id"]: e for e in X["elements"] if e["role"] == "envelope" and (e["ifc"] == "IfcWall" or e["ifc"] == "IfcCurtainWall" and not e.get("host"))}
    for c in CODES:  # storey outline = footprint minus the open areas behind the recess walls (porch, undercroft, bay, loggias); walls stop up to 0.5 m short of the facade line
        rec = [plan(e) for e in W.values() if e["level"] == c and "facade_edge" not in e]
        pieces = polys(foot.difference(unary_union(rec).buffer(0.55, join_style="mitre"))) if rec else [foot]
        main = max(pieces, key=lambda p: p.area)
        op = unary_union([p.buffer(0.55, join_style="mitre") for p in pieces if p is not main and p.area > 1.0]).buffer(0)
        if c == "L0":  # the soffits over the porch, undercroft and bay are exactly the open areas
            op = unary_union([g for _, g in soffits]).buffer(0.02)
        out[c] = max(polys(foot.difference(op).buffer(-0.35, join_style="mitre").buffer(0.35, join_style="mitre").intersection(foot).simplify(0.05)), key=lambda p: p.area)
        for i in range(len(ring)):
            if f"EX-WALL-{c}-E{i:02d}" in W:
                walls.append(dict(id=f"EX-WALL-{c}-E{i:02d}", level=c, a=ring[i], b=ring[(i + 1) % len(ring)]))
        for e in W.values():
            if e["level"] == c and "facade_edge" not in e:
                a, b = long_axis(plan(e))
                walls.append(dict(id=e["id"], level=c, a=a, b=b))
    byid, members = {w["id"]: w for w in walls}, {}
    for f in X["meta"]["facades"]:
        i = int(f["id"][1:])
        a, b = ring[i], ring[(i + 1) % len(ring)]
        u = (b - a) / np.linalg.norm(b - a)
        for r in f["ribbons"]:  # glazed opening = glass + frame, so U and SHGC are whole-window values
            if "s0" in r:
                w = dict(host=f"EX-WALL-{r['level']}-{f['id']}", a=a + u * r["s0"], b=a + u * r["s1"])
            else:
                h = byid[f"EX-WALL-{r['level']}-{r['name'].upper()}"]
                w = dict(host=h["id"], a=h["a"], b=h["b"])
            n = r.get("name")
            gid = f"EX-BAY-GLASS-{n[-1]}" if n and n.startswith("bay") else f"EX-SWGL-{r['level']}-{n}" if n else f"EX-GLZ-{r['level']}-{f['id']}-{r['s0']:.0f}"
            members[gid] = sorted(e["id"] for e in X["elements"] if e["id"].startswith(gid.replace("-GLZ-", "-SASH-") + "-"))
            wins.append(dict(id=gid, level=r["level"], sill=r["sill"], head=r["head"], area=r["opening_area_m2"], **w))
    covered = {w["id"] for w in wins} | {i for m in members.values() for i in m}
    for e in X["elements"]:  # glazing that meta.facades does not list (curtain-wall tip, glass doors): extent of the element itself
        if e["role"] != "glazing" or e["id"] in covered or e["level"] not in CODES:
            continue
        a, b = long_axis(plan(e))
        z = [e["prism"]["z0"], e["prism"]["z1"]] if e.get("prism") else np.array(e["mesh"]["v"])[:, 2]
        w = dict(id=e["id"], level=e["level"], a=a, b=b, sill=float(min(z)), head=float(max(z)), area=float(np.linalg.norm(b - a) * (max(z) - min(z))))
        same = [o for o in wins if o["level"] == w["level"] and min(o["head"], w["head"]) - max(o["sill"], w["sill"]) > 0.05
                and LineString([o["a"], o["b"]]).buffer(0.4, cap_style="flat").intersection(LineString([a, b])).length > 0.5 * np.linalg.norm(b - a)]
        if same:  # a door inside a window band: same surface in the model
            members.setdefault(same[0]["id"], []).append(e["id"])
        else:
            wins.append(w)
    spaces = []
    I = json.load(open(V4 / "interior.json"))
    assert I["meta"]["ffl"] == lv["ffl"], "interior.json was built on other levels: rerun interior.py"
    sky = [(e["id"], plan(e)) for e in I["elements"] if "SKYGLASS" in e["id"]]
    for e in I["elements"]:
        if e.get("role") != "space":
            continue
        assert "conditioned" in e, f"{e['id']}: no conditioned flag"
        txt = " ".join(str(e.get(k, "")) for k in ("kind", "usage", "space_type", "predefined", "name", "id")).lower()
        kind = next((k for k, pat in (("void", r"void|light.?well|skylight"), ("stairs", r"stair"), ("corridor", r"corr|hall|circul")) if re.search(pat, txt)), "room")
        spaces.append(dict(id=e["id"], level=e["level"], poly=plan(e), cond=bool(e["conditioned"]), kind=kind))
    low = unary_union([q["poly"] for q in spaces if q["level"] == "L0" and not q["cond"]])
    for c in CODES[1:]:  # an upper-floor area without a space, above an open ground-floor area = double height (seating area)
        gap = out[c].difference(unary_union([q["poly"].buffer(0.2, join_style="mitre") for q in spaces if q["level"] == c]))
        for g in polys(gap.buffer(-0.5, join_style="mitre").buffer(0.7, join_style="mitre").intersection(out[c])):
            if g.area > 10:
                assert g.intersection(low).area > 0.5 * g.area, f"{c}: {g.area:.0f} m2 without a space near {g.centroid.coords[0]}"
                spaces.append(dict(id=f"{c}-DOUBLE-HEIGHT", level=c, poly=g, cond=False, kind="void"))
    for e in X["elements"]:
        if e["role"] == "shading" or (e["role"] == "roof" and e["ifc"] == "IfcWall"):  # shelves, ledges, eaves; parapets
            if "-SILL-" in e["id"]:
                continue  # below the glass: cannot shade it
            pr = e.get("prism")
            if not pr:
                v = np.array(e["mesh"]["v"])
                shades += [(f"{e['id']}_M{k}", v[t].tolist()) for k, t in enumerate(e["mesh"]["f"])
                           if np.linalg.norm(np.cross(v[t[1]] - v[t[0]], v[t[2]] - v[t[0]])) / 2 > 0.02]
                continue
            r = pr["poly"]
            if e["role"] == "shading":  # top plane; a quadrilateral stays one polygon
                shades += [(f"{e['id']}_T{k}", [(x, y, pr["z1"]) for x, y in t])
                           for k, t in enumerate([r] if len(r) == 4 else cap_tris(orient(Polygon(r).buffer(0), 1.0))) if len(r) == 4 or wide(t)]
            if pr["z1"] - pr["z0"] > 0.3:  # eaves and parapets: outer face
                a, b = max(zip(r, r[1:] + r[:1]), key=lambda q: np.hypot(q[0][0] - q[1][0], q[0][1] - q[1][1]) + 9 * LineString(q).centroid.distance(foot.buffer(-2)))
                shades.append((f"{e['id']}_S", [(*a, pr["z1"]), (*a, pr["z0"]), (*b, pr["z0"]), (*b, pr["z1"])]))
    enclosed = unary_union([g for _, g in soffits]).intersection(out["L0"]).area
    assert enclosed < 6, f"{enclosed:.0f} m2 under an outside soffit is counted as indoor space at L0"
    ground = next(e["id"] for e in I["elements"] if e["ifc"] == "IfcSlab" and e["level"] == "L0" and "-SLAB-" in e["id"])
    roof = next(e["id"] for e in X["elements"] if e["role"] == "roof" and e["ifc"] == "IfcSlab")
    return dict(walls=walls, windows=wins, spaces=spaces, shades=shades, outlines=out, roof_id=roof, sky=sky, soffits=soffits, ground_id=ground, members=members, ids={e["id"] for M in (X, I) for e in M["elements"]}, label="V4: exterior.json, interior.json, levels.json", files=files)


# ---------------------------------------------------------------- thermal zoning
def polys(g):
    return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-6]


def zones(outlines, spaces, c):
    """[{id, level, poly, cond}], outlines, voids. Unconditioned spaces grow to the partition centre line, and to the outline at the ends."""
    out, Z, voids = {}, [], {}
    for code in CODES:
        o = shapely.set_precision(outlines[code], 0.01)
        is_u = lambda s: (s["kind"] in ("corridor", "void") and not s["cond"] and not (s["kind"] == "corridor" and (c["corr_cond"] == "all" or c["corr_cond"] == "upper" and code != "L0"))) \
            or (s["kind"] == "stairs" and not c["stairs_cond"]) or (s["kind"] == "room" and not s["cond"])
        here = [s for s in spaces if s["level"] == code]
        U = unary_union([s["poly"] for s in here if is_u(s)])
        C = unary_union([s["poly"] for s in here if not is_u(s)]).difference(U)
        edge = o.difference(o.buffer(-(WALL_T + 0.3), join_style="mitre"))
        U = unary_union([U.buffer(0.08, join_style="mitre"), U.buffer(WALL_T + 0.3, join_style="mitre").intersection(edge)]).difference(C).intersection(o)
        U = shapely.set_precision(U.buffer(-0.05, join_style="mitre").buffer(0.05, join_style="mitre").simplify(0.03).intersection(o), 0.01)
        cp = polys(shapely.set_precision(o.difference(U), 0.01))
        r = np.array(U.exterior.coords) if U.geom_type == "Polygon" else np.array(max(polys(U), key=lambda p: p.area).exterior.coords)
        ax = np.linalg.svd(r - r.mean(0), full_matrices=False)[2][0]
        cuts = []
        for tip in (r[np.argmax(r @ ax)], r[np.argmin(r @ ax)]):  # where the corridor stops short of an end wall, keep the two long sides apart
            sgn = np.sign((tip - r.mean(0)) @ ax)
            cuts.append(LineString([tip - ax * sgn * 0.05, tip + ax * sgn * 40]))
        cp = [q for p in cp for q in polygonize(shapely.union_all([p.boundary, *cuts], grid_size=0.01)) if p.contains(q.representative_point())]
        parts = [[p, False] for p in polys(U)] + [[p, True] for p in cp]
        big = [p for p in parts if p[0].area >= 8.0]
        for q, cond in sorted((p for p in parts if p[0].area < 8.0), key=lambda t: -t[0].area):  # slivers join the neighbour with the longest shared edge
            k = max(range(len(big)), key=lambda i: big[i][0].buffer(0.02).intersection(q.exterior).length)
            big[k][0] = max(polys(shapely.set_precision(big[k][0].union(q), 0.01)), key=lambda p: p.area)
        # one noded line network -> faces -> zones, so neighbours share exactly the same vertices (no 1 cm gaps read as outside walls)
        net = shapely.union_all([p.boundary for p, _ in big] + [o.boundary], grid_size=0.01)
        mine = [[] for _ in big]
        for f in polygonize(net):
            pt = f.representative_point()
            if o.buffer(0.02).contains(pt):
                mine[max(range(len(big)), key=lambda i: (round(big[i][0].intersection(f).area, 3), -big[i][0].distance(pt)))].append(f)
        big = [[max(polys(unary_union(fs)), key=lambda p: p.area), cond] for fs, (_, cond) in zip(mine, big)]
        o = unary_union([p for p, _ in big])
        for i, (p, cond) in enumerate(big):
            Z.append(dict(id=f"{code}_{'C' if cond else 'U'}{i}", level=code, poly=p, cond=cond))
        out[code] = o
        voids[code] = unary_union([s["poly"] for s in here if s["kind"] == "void"]).intersection(o) if any(s["kind"] == "void" for s in here) else Polygon()
    return Z, out, voids


# ---------------------------------------------------------------- IDF
def near(items, tri, default):
    """Id of the nearest (id, polygon) to a triangle."""
    return min(items, key=lambda g: g[1].distance(Point(np.mean(tri, axis=0))))[0] if items else default


def compact(name, typ, *parts):
    return idf_obj("Schedule:Compact", name, typ, *parts)


def build_idf(c, src):
    L, zlev = load_levels()
    zlev = src.get("zlev", zlev)
    spaces = src["spaces"]
    Z, outl, voids = zones(src["outlines"], spaces, c)
    m = json.load(open(P / "data/processed/eh_model_v3.json"))["meta"]  # georeference only
    epw = WEATHER[c["wx"]]
    hdr = open(epw).readline().split(",")
    o = ["! CIU EH building, V4 energy model. NOT CALIBRATED. Generated by scripts/v4/energy.py\n! " + json.dumps(c) + "\n"]
    A = lambda *f: o.append(idf_obj(*f))
    vs = lambda pts: [f"{x:.3f},{y:.3f},{zz:.3f}" for x, y, zz in pts]
    A("Version", "26.2")
    A("SimulationControl", "No", "No", "No", "No", "Yes", "No", "1")
    A("Building", "CIU EH", f"{m['energyplus_north_axis_deg']:.3f}", "City", "0.04", "0.4", "FullExterior", "25", "6")
    A("Timestep", "4")
    A("Site:Location", "CIU Haspolat", f"{m['local_origin_lonlat'][1]:.5f}", f"{m['local_origin_lonlat'][0]:.5f}", "2.0", "129.3")
    dd = re.sub(r"!.*", "", open(TMY / f"{TMY.name}.ddy").read())
    for pat in (r"Ann Htg 99\.6% Condns DB", r"Ann Clg \.4% Condns DB=>MWB"):
        o.append(re.search(r"SizingPeriod:DesignDay,\s*\n\s*[^,]*" + pat + r".*?;", dd, re.S).group(0) + "\n")
    A("RunPeriod", "Annual", "1", "1", "", "12", "31", "", "", "Yes", "Yes", "No", "Yes", "Yes")
    A("GlobalGeometryRules", "UpperLeftCorner", "Counterclockwise", "Relative")
    A("ScheduleTypeLimits", "Any")
    # academic calendar: ASSUMPTION carried over from V3 (term 15 Sep - 15 Jun; summer 20 %)
    term = [("08:00", 0), ("09:00", .3), ("12:00", .8), ("13:00", .5), ("17:00", .8), ("20:00", .3), ("24:00", 0)]
    summ = [("09:00", 0), ("16:00", .2), ("24:00", 0)]
    prof = lambda t, lo: ["For: Weekdays"] + [x for h, v in t for x in (f"Until: {h}", max(v, lo))]
    for name, lo, off in (("OCC", 0, .02), ("LIGHT", .05, .05), ("EQUIP", .15, .15)):
        rest = lambda v: ["For: AllOtherDays", "Until: 24:00", v]
        A("Schedule:Compact", name, "Any", "Through: 6/15", *prof(term, lo), *rest(off), "Through: 9/14", *prof(summ, lo), *rest(off if lo else 0),
          "Through: 12/31", *prof(term, lo), *rest(off))
    for name, v in (("ACTIVITY", 120), ("ALWAYS", 1)):
        A("Schedule:Compact", name, "Any", "Through: 12/31", "For: AllDays", "Until: 24:00", v)
    for name, off, on in (("HTG_SP", 15, c["heat"]), ("CLG_SP", 30, c["cool"])):
        A("Schedule:Compact", name, "Any", "Through: 12/31", "For: Weekdays", "Until: 07:00", off, "Until: 20:00", on, "Until: 24:00", off,
          "For: AllOtherDays", "Until: 24:00", off)
    # wall: 25 mm render + 270 mm brick + 25 mm render = 0.32 m, no insulation; brick conductivity solved for the target U
    kb = 0.27 / (1 / c["wallU"] - 0.17 - 0.05)
    A("Material", "RENDER", "MediumRough", 0.025, 1.0, 1800, 1000, 0.9, 0.4, 0.4)
    A("Material", "BRICK", "Rough", 0.27, f"{kb:.4f}", 1500, 900, 0.9, 0.7, 0.7)
    A("Material", "RC_250", "MediumRough", 0.25, 1.7, 2300, 900, 0.9, 0.7, 0.7)
    A("Material", "BLOCK_150", "MediumRough", 0.15, 0.5, 1200, 900, 0.9, 0.5, 0.5)
    A("Material:NoMass", "ROOF_R", "MediumRough", f"{max(.001, 1 / c['roofU'] - .14 - .25 / 1.7):.4f}", 0.9, 0.6, 0.6)
    A("Material:NoMass", "FINISH_R", "Smooth", 0.15, 0.9, 0.6, 0.6)
    A("Material:NoMass", "GROUND_R", "Rough", 0.50, 0.9, 0.6, 0.6)
    A("WindowMaterial:SimpleGlazingSystem", "GLAZ", c["winU"], c["shgc"], f"{min(.85, c['shgc'] + .1):.2f}")
    for n, *lay in (("EXT_WALL", "RENDER", "BRICK", "RENDER"), ("ROOF", "ROOF_R", "RC_250"), ("INT_FLOOR", "RC_250", "FINISH_R"),
                    ("INT_CEIL", "FINISH_R", "RC_250"), ("PARTITION", "BLOCK_150"), ("GROUND_FLOOR", "GROUND_R", "RC_250"), ("WINDOW", "GLAZ")):
        A("Construction", n, *lay)
    A("Construction:AirBoundary", "OPEN_VOID", "SimpleMixing", 0.5, "ALWAYS")
    gl = next(l for l in open(epw) if l.startswith("GROUND TEMPERATURES")).split(",")
    A("Site:GroundTemperature:BuildingSurface", *gl[6:18])

    surf = {}  # EnergyPlus surface name -> (element id, kind, area)
    def tris(g):
        return [t if Polygon(t).exterior.is_ccw else t[::-1] for p in polys(g) if p.area > 0.05 for t in cap_tris(orient(p, 1.0)) if wide(t)]
    closure = collections.defaultdict(float)  # (zone, Floor|Wall|Top) -> m2, for the self-check
    def bsd(n, typ, con, zn, bc, obj, sun, wind, pts, el=None, kind=None, area=0):
        v = np.array(pts)
        closure[zn, typ if typ in ("Floor", "Wall") else "Top"] += float(np.linalg.norm(sum(np.cross(v[k], v[(k + 1) % len(v)]) for k in range(len(v)))) / 2)
        A("BuildingSurface:Detailed", n, typ, con, zn, "", bc, obj, sun, wind, "autocalculate", len(pts), *vs(pts))
        if el:
            surf[n] = (el, kind, area)
    byl = {k: [q for q in Z if q["level"] == k] for k in CODES}
    seats = {k: sum(int(r["student_capacity"]) for r in read_rooms() if r["level"].rstrip("?") == k) for k in CODES}
    gfa = sum(q["poly"].area for q in Z) - sum(voids[k].area for k in CODES[1:])
    glazed = 0.0
    for k in CODES:
        z0, z1 = zlev[k]
        carea = sum(q["poly"].area for q in byl[k] if q["cond"])
        for q in byl[k]:
            zn, a = q["id"], q["poly"].area
            hole = voids[k].intersection(q["poly"]).area if k != "L0" else 0
            A("Zone", zn, 0, 0, 0, 0, 1, 1, f"{z1 - z0:.3f}", f"{a * (z1 - z0):.2f}", f"{a - hole:.2f}")
            A("Lights", f"{zn}_LT", zn, "LIGHT", "Watts/Area", "", f"{N_LAMPS * c['lampW'] / gfa:.3f}", "", 0, 0.42, 0.18, 1)
            A("ZoneInfiltration:DesignFlowRate", f"{zn}_INF", zn, "ALWAYS", "AirChanges/Hour", "", "", "", c["ach"], 1, 0, 0, 0)
            if q["cond"]:
                A("People", f"{zn}_PPL", zn, "OCC", "People", f"{seats[k] * a / carea:.1f}", "", "", 0.3, "autocalculate", "ACTIVITY")
                A("ElectricEquipment", f"{zn}_EQ", zn, "EQUIP", "EquipmentLevel", f"{N_APPL * W_APPL * a / sum(p['poly'].area for p in Z if p['cond']):.0f}", "", "", 0, 0.3, 0)
                A("HVACTemplate:Zone:IdealLoadsAirSystem", zn, "TSTAT")
        # walls: node all zone boundaries of the storey, then look at both sides of every elementary segment
        net = unary_union([LineString(r.coords) for q in byl[k] for r in (q["poly"].exterior, *q["poly"].interiors)])
        n = 0
        lf = [f for f in src["walls"] if f["level"] == k]
        lw = [w for w in src["windows"] if w["level"] == k]
        for ln in getattr(net, "geoms", [net]):
            pts = list(ln.coords)
            for a, b in zip(pts, pts[1:]):
                a, b = np.array(a), np.array(b)
                d = np.linalg.norm(b - a)
                if d < 0.02:
                    continue
                nl, mid = np.array([-(b - a)[1], (b - a)[0]]) / d, (a + b) / 2
                side = [next((q for q in byl[k] if q["poly"].contains(Point(mid + s * 0.008 * nl))), None) for s in (1, -1)]
                n += 1
                if side[0] is side[1]:
                    continue
                if side[0] and side[1]:
                    na, nb = f"{side[0]['id']}_P{n:03d}", f"{side[1]['id']}_P{n:03d}"
                    bsd(na, "Wall", "PARTITION", side[0]["id"], "Surface", nb, "NoSun", "NoWind", [(*a, z1), (*a, z0), (*b, z0), (*b, z1)])
                    bsd(nb, "Wall", "PARTITION", side[1]["id"], "Surface", na, "NoSun", "NoWind", [(*b, z1), (*b, z0), (*a, z0), (*a, z1)])
                    continue
                q = side[0] or side[1]
                if side[1]:
                    a, b = b, a
                f = min(lf, key=lambda f: LineString([f["a"], f["b"]]).distance(Point(mid)))
                sn, u, own = f"{q['id']}_W{n:03d}", (b - a) / d, []
                for w in lw:  # windows lying on this wall piece (parallel, within 0.6 m)
                    wa, wb = w["a"] - a, w["b"] - a
                    if max(abs(np.cross((*u, 0), (*x, 0))[2]) for x in (wa, wb)) > 0.6 or (wb - wa) @ u / np.linalg.norm(wb - wa) < 0.95 and (wa - wb) @ u / np.linalg.norm(wb - wa) < 0.95:
                        continue
                    t0, t1 = max(min(wa @ u, wb @ u), 0.01), min(max(wa @ u, wb @ u), d - 0.01)
                    h0, h1 = max(w["sill"], z0 + .01), min(w["head"], z1 - .01)
                    if t1 - t0 < 0.05:
                        continue
                    share = min(1.0, w["area"] / ((w["head"] - w["sill"]) * np.linalg.norm(wb - wa)))
                    mid_, half = (t0 + t1) / 2, (t1 - t0) / 2 * share
                    own.append((w, a + u * (mid_ - half), a + u * (mid_ + half), h0, h1, 2 * half * (h1 - h0)))
                bsd(sn, "Wall", "EXT_WALL", q["id"], "Outdoors", "", "SunExposed", "WindExposed", [(*a, z1), (*a, z0), (*b, z0), (*b, z1)],
                    f["id"], "wall", d * (z1 - z0) - sum(x[5] for x in own))
                for j, (w, p0, p1, h0, h1, ar) in enumerate(own):
                    A("FenestrationSurface:Detailed", f"{sn}_G{j}", "Window", "WINDOW", sn, "", "", "", "", 4, *vs([(*p0, h1), (*p0, h0), (*p1, h0), (*p1, h1)]))
                    surf[f"{sn}_G{j}"] = (w["id"], "window", ar)
                    glazed += ar
    dn, up = (lambda t, h: [(x, y, h) for x, y in t[::-1]]), (lambda t, h: [(x, y, h) for x, y in t])
    for i, k in enumerate(CODES):
        z0, z1 = zlev[k]
        above = byl[CODES[i + 1]] if i < 2 else []
        for q in byl[k]:
            if i == 0:
                for j, t in enumerate(tris(q["poly"])):
                    bsd(f"{q['id']}_GF{j}", "Floor", "GROUND_FLOOR", q["id"], "Ground", "", "NoSun", "NoWind", dn(t, z0), src.get("ground_id", "GROUND_SLAB"), "ground_floor", Polygon(t).area)
            else:
                rest = shapely.set_precision(q["poly"].difference(unary_union([p["poly"] for p in byl[CODES[i - 1]]])), 0.001)
                for j, t in enumerate(tris(rest)):
                    bsd(f"{q['id']}_XF{j}", "Floor", "INT_FLOOR", q["id"], "Outdoors", "", "NoSun", "WindExposed", dn(t, z0), near(src.get("soffits"), t, f"{k}_EXPOSED_FLOOR"), "exposed_floor", Polygon(t).area)
            for r in above:
                inter = unary_union(polys(q["poly"].intersection(r["poly"])))  # drop shared edges and points
                if inter.is_empty:
                    continue
                v = voids[r["level"]] if not q["cond"] and not r["cond"] else Polygon()
                for tag, g, con in (("H", inter.difference(v), None), ("V", inter.intersection(v), "OPEN_VOID")):
                    for j, t in enumerate(tris(shapely.set_precision(g, 0.001))):
                        nc, nf = f"{q['id']}_{r['id']}_{tag}{j}_C", f"{r['id']}_{q['id']}_{tag}{j}_F"
                        bsd(nc, "Ceiling", con or "INT_CEIL", q["id"], "Surface", nf, "NoSun", "NoWind", up(t, z1))
                        bsd(nf, "Floor", con or "INT_FLOOR", r["id"], "Surface", nc, "NoSun", "NoWind", dn(t, z1))
            open_ = shapely.set_precision(q["poly"].difference(unary_union([p["poly"] for p in above])), 0.001) if above else q["poly"]
            sky = unary_union([g for _, g in src["sky"]]).buffer(0) if i == 2 and not q["cond"] else Polygon()
            for tag, g in (("R", open_.difference(sky)), ("K", open_.intersection(sky))):
                for j, t in enumerate(tris(shapely.set_precision(g, 0.001))):
                    sn, ta = f"{q['id']}_{tag}{j}", Polygon(t).area
                    gl_a = 0.95 * ta if tag == "K" else 0  # EnergyPlus wants the glass inside its roof triangle
                    bsd(sn, "Roof", "ROOF", q["id"], "Outdoors", "", "SunExposed", "WindExposed", up(t, z1), src["roof_id"] if i == 2 else f"{k}_TERRACE_ROOF", "roof", ta - gl_a)
                    if gl_a:
                        cen = np.mean(t, axis=0)
                        A("FenestrationSurface:Detailed", sn + "_G", "Window", "WINDOW", sn, "", "", "", "", 3, *vs(up([cen + (np.array(p) - cen) * .95 ** .5 for p in t], z1)))
                        surf[sn + "_G"] = (near(src["sky"], t, "SKYLIGHT"), "skylight", gl_a)
    A("HVACTemplate:Thermostat", "TSTAT", "HTG_SP", "", "CLG_SP", "")
    A("Schedule:Compact", "LOUVER_TRANS", "Any", "Through: 12/31", "For: AllDays", "Until: 24:00", c["louver_tau"])
    for n, pts in src["shades"]:
        A("Shading:Building:Detailed", n, "LOUVER_TRANS" if c["louver_tau"] and n in src.get("louvers", ()) else "", len(pts), *vs(pts))  # no transmittance schedule = opaque
    A("Output:SQLite", "Simple")
    for mt in ("DistrictCooling:Facility", "DistrictHeatingWater:Facility", "InteriorLights:Electricity", "InteriorEquipment:Electricity"):
        A("Output:Meter", mt, "Hourly")
    for q in Z:
        if not q["cond"]:
            A("Output:Variable", q["id"], "Zone Mean Air Temperature", "Hourly")
    area = lambda f: round(sum(q["poly"].area for q in Z if f(q)), 1)
    st = sum(s["poly"].area for s in spaces if s["kind"] == "stairs")
    info = dict(zones={q["id"]: dict(conditioned=q["cond"], area_m2=round(q["poly"].area, 1)) for q in Z},
                outline_m2={k: round(outl[k].area, 1) for k in CODES}, conditioned_m2=area(lambda q: q["cond"]), unconditioned_m2=area(lambda q: not q["cond"]),
                by_level={k: dict(conditioned=area(lambda q: q["cond"] and q["level"] == k), unconditioned=area(lambda q: not q["cond"] and q["level"] == k)) for k in CODES},
                stairs_m2=round(st, 1), voids_m2={k: round(voids[k].area, 1) for k in CODES}, glazed_m2=round(float(glazed), 1), skylight_m2=round(sum(g.area for _, g in src["sky"]), 1),
                spaces_outside_envelope_m2={k: round(sum(s["poly"].difference(outl[k]).area for s in spaces if s["level"] == k), 1) for k in CODES}, glazed_input_m2=round(sum(w["area"] for w in src["windows"]), 1),
                n_shading=len(src["shades"]), levels_version=L["version"])
    info["_closure"] = {q["id"]: (q["poly"].area, q["poly"].length * (zlev[q["level"]][1] - zlev[q["level"]][0]), *(closure[q["id"], t] for t in ("Floor", "Top", "Wall"))) for q in Z}
    return o, surf, info


# ---------------------------------------------------------------- run and read
def simulate(name, c, src, outroot, flux):
    o, surf, info = build_idf(c, src)
    del info["_closure"]
    if flux:
        for n, (_, kind, _) in surf.items():
            for v in (("Surface Window Transmitted Solar Radiation Rate", "Surface Window Net Heat Transfer Rate") if kind in ("window", "skylight")
                      else ("Surface Inside Face Conduction Heat Transfer Rate",)):
                o.append(idf_obj("Output:Variable", n, v, "Hourly"))
    d = outroot / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    (d / "model.idf").write_text("".join(o))
    r = subprocess.run([str(EP), "-x", "-w", str(WEATHER[c["wx"]]), "-d", str(d), str(d / "model.idf")], capture_output=True, text=True,
                       cwd=d, env={**os.environ, "OMP_NUM_THREADS": "1"})  # cwd: ExpandObjects writes there, parallel runs would collide
    assert (d / "eplusout.err").exists(), (name, r.returncode, r.stdout[-500:], r.stderr[-500:])
    err = (d / "eplusout.err").read_text()
    msgs = collections.Counter(re.sub(r'"[^"]*"|=\S+|[-\d.]+', "#", l.split("**", 2)[2].strip())[:110] for l in err.splitlines() if "** Warning **" in l)
    res = dict(inputs=c, area=info, returncode=r.returncode, severe=err.count("** Severe  **"), fatal=err.count("**  Fatal  **"),
               warnings=err.count("** Warning **"), warning_types=dict(msgs.most_common(8)))
    flux_rows = None
    if r.returncode == 0:
        con = sqlite3.connect(d / "eplusout.sql")
        def series(where, *a):
            out = collections.defaultdict(list)
            for n, v in con.execute("SELECT COALESCE(d.KeyValue,'')||'|'||d.Name, r.Value FROM ReportData r JOIN ReportDataDictionary d USING(ReportDataDictionaryIndex) "
                                    "JOIN Time t ON r.TimeIndex=t.TimeIndex WHERE t.EnvironmentPeriodIndex=(SELECT MAX(EnvironmentPeriodIndex) FROM EnvironmentPeriods) "
                                    f"AND {where} ORDER BY t.TimeIndex", a):
                out[n].append(v)
            return {n: np.array(v) for n, v in out.items()}
        M = {n.split("|")[1]: v / 3.6e6 for n, v in series("d.IsMeter=1").items()}
        cl, ht = M["DistrictCooling:Facility"], M["DistrictHeatingWater:Facility"]
        assert len(cl) == 8760, len(cl)
        lt, eq, A = M["InteriorLights:Electricity"].sum(), M["InteriorEquipment:Electricity"].sum(), info["conditioned_m2"]
        may = slice(120 * 24, 151 * 24)
        res["results"] = dict(cooling_load_kWh=cl.sum(), heating_load_kWh=ht.sum(), cooling_kWh_m2_cond=cl.sum() / A, heating_kWh_m2_cond=ht.sum() / A,
                              peak_cooling_kW=cl.max(), peak_heating_kW=ht.max(), may_peak_cooling_kW=cl[may].max(), lighting_kWh=lt, equipment_kWh=eq,
                              cooling_elec_kWh_COP2=cl.sum() / 2, cooling_elec_kWh_COP3=cl.sum() / 3, cooling_elec_kWh_COP4=cl.sum() / 4)
        res["results"] = {k: round(float(v), 1) for k, v in res["results"].items()}
        T = series("d.Name='Zone Mean Air Temperature'")
        res["unconditioned_air_C"] = {n.split("|")[0]: dict(min=round(v.min(), 1), mean=round(v.mean(), 1), max=round(v.max(), 1)) for n, v in T.items()}
        if flux:
            flux_rows = surface_flux(series("d.IsMeter=0 AND d.Name LIKE 'Surface%'"), surf)
    con = None
    for f in d.iterdir():  # publish every error file, and the models of the A and B runs; no local paths
        if f.name == "eplusout.err" or (f.name == "model.idf" and name[0] in "AB"):
            f.write_text(f.read_text().replace(f"{P}/", "").replace(str(pathlib.Path.home()), "~"))
        else:
            f.unlink()
    return name, res, flux_rows


def surface_flux(S, surf):
    """EnergyPlus surfaces -> building elements, area-weighted. Opaque: conduction at the inside face, + = heat into the room."""
    g = collections.defaultdict(list)
    for n, (el, kind, a) in surf.items():
        g[el, kind].append((n.upper(), a))
    S = {k.upper(): v for k, v in S.items()}
    rows = []
    for (el, kind), l in sorted(g.items()):
        area = sum(a for _, a in l)
        if area < 0.01:
            continue
        tot = lambda var: sum(S[f"{n}|{var}".upper()] for n, _ in l) / area  # W/m2, hourly
        glass = kind in ("window", "skylight")
        q = tot("Surface Window Transmitted Solar Radiation Rate" if glass else "Surface Inside Face Conduction Heat Transfer Rate")
        r = dict(id=el, element=kind, quantity="transmitted solar" if glass else "net conduction", kwh_per_m2=round(q.sum() / 1e3, 1),
                 peak_w_per_m2=round(q.max(), 1), area_m2=round(area, 2))
        if glass:
            r["net_heat_kwh_per_m2"] = round(tot("Surface Window Net Heat Transfer Rate").sum() / 1e3, 1)
        else:
            r.update(gain_kwh_per_m2=round(q.clip(0).sum() / 1e3, 1), loss_kwh_per_m2=round(-q.clip(None, 0).sum() / 1e3, 1), peak_loss_w_per_m2=round(-q.min(), 1))
        rows.append(r)
    return rows


# ---------------------------------------------------------------- self-check
def check(src, res=None):
    _, surf, i = build_idf(BASE, src)
    if "ids" in src:
        assert not (bad := {x[0] for x in surf.values()} - src["ids"]), f"result ids that are not element ids: {bad}"
    for k in CODES:
        b = i["by_level"][k]
        assert abs(b["conditioned"] + b["unconditioned"] - i["outline_m2"][k]) < 0.005 * i["outline_m2"][k], f"{k}: zone areas do not sum to the outline"
        assert b["unconditioned"] > 0, f"{k}: no unconditioned zone (the V3 error)"
        cor = unary_union([s["poly"] for s in src["spaces"] if s["level"] == k and not s["cond"] or s["level"] == k and s["kind"] == "stairs"]).intersection(src["outlines"][k]).area
        assert abs(b["unconditioned"] - cor) < 0.1 * cor, f"{k}: unconditioned {b['unconditioned']} vs corridor, void, stairs and open areas {cor:.0f}"
    for n, (area, side, floor, top, wall) in i["_closure"].items():
        assert abs(floor - area) < .01 * area and abs(top - area) < .01 * area and abs(wall - side) < .02 * side, (n, area, floor, top, side, wall)
    assert abs(i["glazed_m2"] - i["glazed_input_m2"]) < 0.03 * i["glazed_input_m2"], (i["glazed_m2"], i["glazed_input_m2"])
    assert all(v["conditioned"] == ("_C" in n) for n, v in i["zones"].items())
    s = build_idf({**BASE, "stairs_cond": True}, src)[2]
    assert s["conditioned_m2"] > i["conditioned_m2"], "stairs variant changes nothing"
    for n, r in (res or {}).items():
        assert r["returncode"] == 0 and r["severe"] == 0 and r["fatal"] == 0, (n, r["severe"], r["fatal"])
        assert all(z in r["unconditioned_air_C"] for z, v in r["area"]["zones"].items() if not v["conditioned"]), f"{n}: an unconditioned zone has no free-floating temperature"
    print("self-check OK:", i["conditioned_m2"], "m2 conditioned,", i["unconditioned_m2"], "m2 unconditioned")


# ---------------------------------------------------------------- report
REPORT = P / "reports/V4_HISTORICAL_ENERGY_AUDIT.md"
LABEL = {
    "A_as_audited": "**A. As audited**", "A_stairs_conditioned": "A, stairs conditioned", "A_upper_corridors_conditioned": "A, upper corridors conditioned",
    "B_measures_claimed_2023": "**B. Claimed after measures** (roof 0.335, 9 W lamps)", "S_roofU_0.335": "Roof U 0.335 only", "S_wallU_1.2": "Wall U 1.2",
    "S_wallU_2.0": "Wall U 2.0", "S_glass_low": "Glass U 2.7, SHGC 0.40", "S_glass_high": "Glass U 5.7, SHGC 0.75", "S_ach_0.3": "Air change 0.3 per hour",
    "S_ach_1.5": "Air change 1.5 per hour", "S_cool_22.5": "Cooling to 22.5 C", "S_cool_26": "Cooling to 26 C", "S_heat_20": "Heating to 20 C",
    "S_lamp_36W": "36 W lamps", "W_AMY2023": "Weather of 2023", "W_AMY2024": "Weather of 2024", "W_AMY2025": "Weather of 2025",
    "1_V3_rebuilt": "1. V3 inputs and heights, rebuilt in the V4 code", "2_audit_derived_U_and_22C": "2. Wall U 1.41 (was 1.5), window U 3.34 (was 3.0), heating 22 C (was 20 C)",
    "3_opaque_shelves": "3. Slab-edge shelves opaque (were 50 % transparent)", "4_corridor_stairs_unconditioned": "4. Corridor and stairs unconditioned (were conditioned)",
    "5_V4_storey_heights": "5. Storeys 3.86 m each (were 3.45, 4.20, 4.20 m)"}


def report():
    """Rewrite the result blocks of the report, <!-- auto:NAME --> ... <!-- /auto -->, from the two result files. The text around them is written by hand."""
    D, F = (json.load(open(V4 / f"energy_{n}.json")) for n in ("results", "surface_flux"))
    R, lad = D["runs"], D["ladder_v3_to_v4"]
    v3 = json.load(open(P / "energy/model/scenario_results.json"))["S0_baseline_as_audited"]["annual_meters_kWh"]
    n0 = lambda v: f"{v:,.0f}"
    table = lambda head, rows: "\n".join("| " + " | ".join(map(str, r)) + " |" for r in (head, ["---"] * len(head), *rows))
    A, a0, a1 = R["A_as_audited"]["results"], R["A_as_audited"]["area"], R["A_stairs_conditioned"]["area"]
    C, H = "cooling_load_kWh", "heating_load_kWh"
    pct = lambda x, k: f"{n0(x[k])} ({100 * (x[k] / A[k] - 1):+.0f} %)"
    one = [R[n]["results"] for n in R if n[0] == "S" or n == "A_as_audited"]
    air = R["A_as_audited"]["unconditioned_air_C"].items()
    B = dict(
        areas=table(["Storey", "Conditioned, stairs excluded (run A), m2", "Conditioned, stairs included, m2", "Unconditioned in run A, m2"],
                    [[c, n0(a0["by_level"][c]["conditioned"]), n0(a1["by_level"][c]["conditioned"]), n0(a0["by_level"][c]["unconditioned"])] for c in CODES]
                    + [["**Total**", f"**{n0(a0['conditioned_m2'])}**", f"**{n0(a1['conditioned_m2'])}**", f"**{n0(a0['unconditioned_m2'])}**"]])
        + f"\n\nVoids inside the unconditioned zones: {n0(a0['voids_m2']['L1'])} m2 at L1, {n0(a0['voids_m2']['L2'])} m2 at L2. "
          f"Facade openings: {n0(a0['glazed_m2'])} m2. Skylights: {n0(a0['skylight_m2'])} m2. L2 outline (roof): {n0(a0['outline_m2']['L2'])} m2.",
        base=table(["Run A, as audited, typical year", "Value"], [
            ["Cooling load", f"{n0(A[C])} kWh/yr ({A['cooling_kWh_m2_cond']:.0f} kWh per m2 conditioned)"], ["Heating load", f"{n0(A[H])} kWh/yr ({A['heating_kWh_m2_cond']:.0f} kWh per m2 conditioned)"],
            ["Peak cooling / heating", f"{n0(A['peak_cooling_kW'])} / {n0(A['peak_heating_kW'])} kW"], ["May peak cooling", f"{n0(A['may_peak_cooling_kW'])} kW"],
            ["Electricity for that cooling at COP 2 / 3 / 4", " / ".join(n0(A[C] / x) for x in (2, 3, 4)) + " kWh/yr"],
            ["Lighting / equipment (follow from the assumptions)", f"{n0(A['lighting_kWh'])} / {n0(A['equipment_kWh'])} kWh/yr"],
            ["Air in the unconditioned zones, min / mean / max", "; ".join(f"{z[:2]} {v['min']:.0f} / {v['mean']:.0f} / {v['max']:.0f} C" for z, v in air)]]),
        range=f"Changing one input at a time gives **{n0(min(x[C] for x in one))} to {n0(max(x[C] for x in one))} kWh/yr of cooling load** and "
              f"**{n0(min(x[H] for x in one))} to {n0(max(x[H] for x in one))} kWh/yr of heating load**."
              f"\n\nInsulating the roof to U 0.335 lowers the calculated load by {n0(A[C] - R['S_roofU_0.335']['results'][C])} kWh of cooling and "
              f"{n0(A[H] - R['S_roofU_0.335']['results'][H])} kWh of heating a year.",
        runs=table(["Run", "Cooling load, kWh/yr", "Heating load, kWh/yr", "Peak cooling, kW"], [[LABEL[n], pct(r["results"], C), pct(r["results"], H), n0(r["results"]["peak_cooling_kW"])] for n, r in R.items()]),
        flux=f"{F['meta']['id_match']}. Glazing: {F['meta']['glazing_coverage']}.\n\n" + table(["Element", "Area, m2", "Annual, kWh per m2", "Annual, MWh"], [
            [k, n0(a), f"{q / a:+.1f}", f"{q / 1e3:+,.1f}"] for k in dict.fromkeys(s["element"] for s in F["surfaces"])
            for a, q in [np.sum([(s["area_m2"], s["area_m2"] * s["kwh_per_m2"]) for s in F["surfaces"] if s["element"] == k], axis=0)]]),
        checks=f"{len(R) + len(lad)} runs: **{sum(r['severe'] for r in [*R.values(), *lad.values()])} severe, {sum(r['fatal'] for r in [*R.values(), *lad.values()])} fatal errors**. "
               "Warnings in the V4 runs: " + "; ".join(sorted({re.sub(r"[#. ]+$", "", w[:75]) for r in R.values() for w in r["warning_types"]})) + ".")
    steps = [("V3 as published", v3["DistrictCooling:Facility"], v3["DistrictHeatingWater:Facility"], "all")]
    steps += [(LABEL[n], r["results"][C], r["results"][H], n0(r["area"]["conditioned_m2"])) for n, r in lad.items()] + [("6. V4 geometry = run A", A[C], A[H], n0(a0["conditioned_m2"]))]
    B["ladder"] = table(["Step (each adds to the one before)", "Conditioned, m2", "Cooling, kWh/yr", "Change", "Heating, kWh/yr", "Change"],
                        [[l, m, n0(c), f"{c - p[1]:+,.0f}" if p else "", n0(h), f"{h - p[2]:+,.0f}" if p else ""] for p, (l, c, h, m) in zip([None, *steps], steps)])
    t = REPORT.read_text()
    assert set(re.findall(r"<!-- auto:(\w+) -->", t)) == set(B), "report blocks and script blocks differ"
    REPORT.write_text(re.sub(r"<!-- auto:(\w+) -->.*?<!-- /auto -->", lambda m: f"<!-- auto:{m[1]} -->\n{B[m[1]]}\n<!-- /auto -->", t, flags=re.S))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=("v3", "v4"), default="v4")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        return report()
    L, zlev = load_levels()
    src = (load_v3 if a.source == "v3" else load_v4)(zlev)
    check(src)
    root = P / "energy/model/v4"
    out = root / ("test_v3_geometry" if a.source == "v3" else "runs")
    jobs = [(n, {**BASE, **c}, src, out, n == "A_as_audited") for n, c in RUNS.items()]
    if a.check:
        jobs = jobs[:1]
    elif a.source == "v4":
        old, new = load_v3(V3_ZLEV), load_v3(zlev)
        jobs += [(n, {**BASE, **c}, old if h else new, root / "ladder_v3_to_v4", False) for n, (h, c) in LADDER.items()]
    with concurrent.futures.ThreadPoolExecutor(4) as ex:  # 4 single-thread EnergyPlus processes
        done = list(ex.map(lambda j: simulate(*j), jobs))
    res = {n: r for n, r, _ in done}
    for n, r in res.items():
        print(n, "severe", r["severe"], "warn", r["warnings"], r.get("results", {}))
    check(src, res)
    if a.check or a.source == "v3":  # V3-geometry tests never overwrite the V4 results
        return
    meta = dict(status="NOT CALIBRATED: no metered consumption of EH is public", geometry=src["label"], input_sha256=src["files"], levels=L, energyplus="26.2.0",
                weather="TMYx 2011-2025, Lefkosa 175150 (typical year); AMY 2023-2025 = Open-Meteo ERA5 actual years, sensitivity only",
                base_inputs=BASE, base_state="A: as audited (about 2020)")
    json.dump(dict(meta=meta, runs={n: res[n] for n in RUNS}, ladder_v3_to_v4={n: res[n] for n in LADDER}), open(V4 / "energy_results.json", "w"), indent=1)
    rows = done[0][2]
    for r in rows:
        if src["members"].get(r["id"]):
            r["also_applies_to"] = src["members"][r["id"]]  # sashes of the same ribbon; their area is already inside area_m2
    hit = sum(r["id"] in src["ids"] for r in rows)
    assert hit == len(rows), [r["id"] for r in rows if r["id"] not in src["ids"]]
    glz = {e["id"] for e in json.load(open(V4 / "exterior.json"))["elements"] if e["role"] == "glazing"}
    cov = glz & {i for r in rows for i in (r["id"], *r.get("also_applies_to", ()))}
    json.dump(dict(meta={**meta, "run": "A_as_audited", "sign": "+ = heat into the building",
                         "id_match": f"{hit} of {len(rows)} surface ids are element ids in exterior.json or interior.json",
                         "glazing_coverage": f"{len(cov)} of {len(glz)} exterior glazing elements; without a value: {sorted(glz - cov)}",
                         "kwh_per_m2": "annual, per m2 of element: net inside-face conduction (opaque) or transmitted solar (glass)", "peak_w_per_m2": "highest hourly value, same quantity"},
                   surfaces=rows), open(V4 / "energy_surface_flux.json", "w"), indent=1)
    print(hit, "of", len(rows), "ids match;", len(cov), "of", len(glz), "glazing elements covered", sorted(glz - cov))
    report()


if __name__ == "__main__":
    main()
