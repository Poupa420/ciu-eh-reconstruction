#!/usr/bin/env python3
"""V4 interior of the EH building -> data/processed/v4/interior.json (see reports/V4_INTERIOR_VALIDATION.md).

usage: .venv/bin/python scripts/v4/interior.py [plan.png]      builds, self-checks (assert), writes
Inputs re-read on every run: levels.json, tour_registration.json, footprint.json, scan_metrology.json, room_program_fibaa.csv,
exterior.json (its walls decide what is indoors on each storey: porch, undercroft, recessed bay, loggias).
PX = pixels of the tour floor plan (10.92 px/m), traced by eye; (s, t) = metres along / across the building axis, t > 0 = north-west.
"""
import csv, json, math, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import split, unary_union

ROOT = Path(__file__).resolve().parents[2]; V4 = ROOT / "data/processed/v4"
J = lambda n: json.loads((V4 / n).read_text())
LV, REG, FP = J("levels.json"), J("tour_registration.json"), J("footprint.json")
SCAN = {m["id"]: m["value_m"] for m in J("scan_metrology.json")["measurements"]} if (V4 / "scan_metrology.json").exists() else {}
FIBAA = {r["room"]: r for r in csv.DictReader(open(ROOT / "data/processed/room_program_fibaa.csv"))}

EXT_WALL, PART = .32, .15                 # team survey; partition thickness ESTIMATED
SLAB = .30                                # ESTIMATED
H_ROOM = SCAN.get("ceil_room_B", 3.30)    # classroom clear height
H_CORR = SCAN.get("ceil_corridor_B", 2.75)  # corridor dropped ceiling
FRAME = (SCAN.get("door_frame_width_B", .98) - SCAN.get("door_leaf_width_B", .84)) / 2
DOOR_W, DOOR_H = SCAN.get("door_leaf_width_B", .84), SCAN.get("door_height_B", 2.15) - FRAME          # leaf; scanned size is over the frame
W_ROOM = (SCAN.get("room_width_A", 4.95) + SCAN.get("room_width_B", 4.95)) / 2     # two scanned classrooms, ESTIMATED; their place in the plan is unknown
D_ROOM = (SCAN.get("room_depth_A_optical", 7.4) + SCAN.get("room_depth_A_chain", 7.4) + 2 * SCAN.get("room_depth_B_chain", 7.4)) / 4
GAP_OFF, GAP_W, VOID1_OFF, VOID2_OFF = 2.30, .12, 2.90, 3.50   # void edge offsets from the corridor walls (L2 one ESTIMATED)
BAL_H, BAL_T, DADO, SKIRT = 1.00, .12, SCAN.get("dado_height_B", 1.0), .10
SKY_TIP = (34.0, 25.8)                   # north-east end of the NE skylight strip in the aerial view, +-4 m, ESTIMATED
RISERS_LOW = dict(SE1=10, SE2=10, SE3=10, NW1=11)              # counted in the tour, floor to mid landing
GOING, RISER = .30, .175                                       # target riser; total per storey = round(H / RISER)
LEVELS = ["L0", "L1", "L2"]
Z = {k: LV["ffl"][k] for k in LEVELS}; TOP = dict(L0=Z["L1"], L1=Z["L2"], L2=LV["roof_slab_top"])
SOFFIT = {k: TOP[k] - SLAB for k in LEVELS}
CEIL = {k: min(Z[k] + H_ROOM, SOFFIT[k] - .02) for k in LEVELS}; CCEIL = {k: min(Z[k] + H_CORR, SOFFIT[k] - .15) for k in LEVELS}

# ---------------------------------------------------------------- frame
A = REG["affine_px_to_local"]; o, dx, dy = (np.array(A[k]) for k in ("origin", "dx", "dy"))
px = lambda x, y: o + x * dx + y * dy
assert math.dist(px(597, 133), REG["polygons_local"]["corridor"][0]) < .01, "tour affine and polygons_local do not belong together"
u = px(712, 104) - px(635, 152); u /= np.hypot(*u)                       # bay direction = side walls of EH111, pointing SE
ax, nn = np.array([-u[1], u[0]]), -u                                     # s axis (NE), t axis (NW)
if ax[0] < 0: ax = -ax
S = lambda p: float(np.dot(p, ax)); T = lambda p: float(np.dot(p, nn)); st = lambda s, t: s * ax + t * nn
spx = lambda x, y: S(px(x, y))
strip = lambda s0, s1: Polygon([st(s0, -200), st(s1, -200), st(s1, 200), st(s0, 200)])
band = lambda t0, t1: Polygon([st(-200, t0), st(200, t0), st(200, t1), st(-200, t1)])
buf = lambda g, d: g.buffer(d, join_style=2)
def polys(g, amin=.004):
    if g.is_empty: return []
    return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and p.area > amin]
big = lambda g: max(polys(g, 0), key=lambda p: p.area)

OUT = Polygon(FP["v4_adopted"]["outline"]); INNER = buf(OUT, -EXT_WALL)
CORR_SCAN = Polygon(REG["polygons_local"]["corridor"])
s_ne = spx(618, 133)                                                      # recessed NE end of the ground floor
axis = LineString([px(*p) for p in [(1420, 1400), (1270, 1115), (1155, 925), (1010, 720), (890, 520), (745, 340), (608, 133), (520, -40)]])
halves = sorted(polys(split(buf(OUT, 1), axis)), key=lambda p: T(p.centroid.coords[0]))
SEH, NWH = halves; 
# west end: frame along the west facade, from the entrance doors to the stair
near_in = lambda c: np.array(min(INNER.exterior.coords, key=lambda p: math.dist(p, c)))
w0, w1 = near_in(FP["v4_adopted"]["outline"][1]), near_in(FP["v4_adopted"]["outline"][0])
rW = (w1 - w0) / np.hypot(*(w1 - w0)); cW = np.array([rW[1], -rW[0]])
q = px(1210, 1100); qa, qc = float((q - w0) @ rW), float((q - w0) @ cW); da = float((px(1338, 1090) - w0) @ rW)
wrect = lambda a0, a1, c0, c1: Polygon([w0 + a * rW + c * cW for a, c in ((a0, c0), (a1, c0), (a1, c1), (a0, c1))])
W_HALL = (wrect(da, qa + 1.0, -2, qc) & INNER) - CORR_SCAN
CORR = big(buf(buf(unary_union([CORR_SCAN & INNER, W_HALL]), .01), -.01)); CORR = Polygon(CORR.exterior)      # full trace, used upstairs
UNDER = {}                                                                # exterior walls that stand on a slab edge inside the outline (loggias)
def indoors(lev):
    """INNER minus the recesses that the exterior model builds on this storey"""
    if not (V4 / "exterior.json").exists(): return INNER
    walls, below, z = [], [], Z[lev] + 1.
    for e in J("exterior.json")["elements"]:
        v = np.array(e["mesh"]["v"])
        if v[:, 2].min() < Z[lev] - .02 and v[:, 2].max() > Z[lev] - SLAB + .02: below += [t for t in shapely.polygons(v[np.array(e["mesh"]["f"])][:, :, :2]) if t.area > 1e-5]
        if e["ifc"] in ("IfcWall", "IfcCurtainWall", "IfcDoor", "IfcWindow") and v[:, 2].min() < z < v[:, 2].max(): walls += [t for t in shapely.polygons(v[np.array(e["mesh"]["f"])][:, :, :2]) if t.area > 1e-5]
    g = big(buf(buf(big(OUT - buf(unary_union(walls), .02)), -.06), .06).simplify(.02) & INNER)
    UNDER[lev] = buf(buf((unary_union(walls) & buf(OUT, -EXT_WALL - .02)) - buf(unary_union(below), .003) - buf(g, .002), -.03), .03)
    return g
INN = {k: indoors(k) for k in LEVELS}
# stair SE1: the traced side walls of polygons_local.stair_SE1, extended to the facade (the exterior bay ends on the same line)
P0, P1, P2, P3 = (np.array(p) for p in REG["polygons_local"]["stair_SE1"][:4])      # corridor NE, facade NE, facade SW, corridor SW
SE1 = big((Polygon([P0 - (P1 - P0), P0 + 3 * (P1 - P0), P3 + 3 * (P2 - P3), P3 - (P2 - P3)]) & SEH & INNER) - CORR); SE1_CLASH = (SE1 - INN["L0"]).area
PORCH_LEFT = (CORR_SCAN & INNER) - INN["L0"]                                # traced corridor in or beyond the exterior model's ground-floor walls: cut, reported
INN["L0"] = big(buf(buf(unary_union([INN["L0"], SE1]), .03), -.03) & INNER)
FORINT = (J("exterior.json")["meta"].get("for_interior") or {}) if (V4 / "exterior.json").exists() else {}
def ring_in(o):
    """first list of 3+ xy points inside a meta entry, whatever its key"""
    if isinstance(o, list) and len(o) > 2 and all(isinstance(c, list) and len(c) >= 2 and isinstance(c[0], (int, float)) for c in o): return Polygon([c[:2] for c in o])
    return next((g for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []) for g in [ring_in(v)] if g), None)
NE_TIP = ring_in(FORINT.get("ne_tip"))                                    # glazed V tip built by the exterior model
TIP = shapely.MultiPoint([*NE_TIP.exterior.coords, px(618, 133), px(597, 133)]).convex_hull if NE_TIP else strip(s_ne - .5, 200) & band(T(px(618, 133)), T(px(597, 133)))      # without it: corridor straight to the undercroft wall
CORRS = dict(L0=big(buf(buf(unary_union([CORR, TIP]) & INN["L0"], .01), -.01)), L1=big(CORR & INN["L1"]), L2=big(CORR & INN["L2"]))

# ---------------------------------------------------------------- open (corridor-connected) spaces
def bay(name, a, b, side):
    s0, s1 = sorted((spx(*a), spx(*b)))
    return big((strip(s0, s1) & side & INN["L0"]) - CORR)
BAYS = dict(SE1=SE1, SE2=bay("SE2", (1147, 882), (1177, 927), SEH), SE3=bay("SE3", (618, 133), (635, 152), SEH),
            NW1=bay("NW1", (702, 363), (722, 397), NWH), NW2=bay("NW2", (958, 733), (990, 777), NWH), W1=big(wrect(qa + 1.0, qa + 6.4, -2, 5.0) & INN["L0"]))
STARTPX = dict(SE1=(928, 521), SE2=(1188, 904), NW1=(701, 397), NW2=(962, 777))     # first riser, traced
k = np.array([-.835, .55]) * 44                                           # the passage towards Amphi 3 is followed for 4 m
LOBBY = big((Polygon([px(*p) for p in [(790, 440), (725, 382), (727, 401), (699, 419), (728, 463), (728 + k[0], 463 + k[1]), (762 + k[0], 475 + k[1]), (788, 458), (800, 470)]]) & INNER & NWH) - CORR - buf(BAYS["NW1"], PART))
SEAT1 = big((strip(spx(1040, 675), S(SE1.centroid.coords[0])) & SEH & INNER) - CORR - buf(SE1, PART)); SEAT = big(SEAT1 & INN["L0"])   # the storey above projects over the glazed recess
def front(g, d): return big((g & buf(CORR, d)) - buf(CORR, PART))         # part of g within d of the corridor
s_l = spx(990, 777) - .2; LIFT = front(strip(s_l - 2.2, s_l) & NWH & INNER, PART + 2.2)
s_r0, s_r1 = spx(1040, 832), spx(1034, 820) + .35
RECESS = big((strip(s_r0, s_r1) & NWH & INNER & buf(CORR, 2.0)) - CORR)

# ---------------------------------------------------------------- voids: corridor lozenges offset inwards
def hexa(lines, d):
    g = box(-300, -300, 300, 300); c = np.mean([px(*p) for l in lines for p in l], axis=0)
    for a, b in lines:
        a, b = px(*a), px(*b); e = (b - a) / np.hypot(*(b - a)); n = np.array([-e[1], e[0]]); n = n if (c - a) @ n > 0 else -n
        p = a + n * d; g &= Polygon([p - 900 * e, p + 900 * e, p + 900 * e + 900 * n, p - 900 * e + 900 * n])
    return big(g & INN["L0"])
VLINES = [[((597, 133), (702, 363)), ((788, 458), (866, 538)), ((718, 237), (799, 320)), ((799, 320), (885, 502))],
          [((866, 538), (958, 733)), ((990, 777), (1133, 922)), ((1040, 675), (1060, 696)), ((1060, 696), (1147, 882))],
          [((1177, 927), (1302, 1056)), ((1133, 922), (1210, 1100))]]
VOID = lambda d: [hexa(l, d) for l in VLINES]
V_GAP, V1 = VOID(GAP_OFF), VOID(VOID1_OFF); V2 = [big(v & INN["L2"]) for v in VOID(VOID2_OFF)]

sw_ = np.array(min(V2[0].exterior.coords, key=S)); e = np.subtract(SKY_TIP, sw_); tip_ = np.array(SKY_TIP) - .6 * e / np.hypot(*e)      # the 0.12 m rim reaches 0.6 m further at the point
SKYV = [shapely.MultiPoint([*V2[0].exterior.coords, tip_]).convex_hull, *V2[1:]]      # roof openings; the L2 floor void keeps its nested size
def rim(v, d, lev, keep=INNER):
    """ring of width d round a void; nothing along the facade, where the void ends at the plain wall"""
    return buf(buf((buf(v, d) - v) & INN[lev] & keep, -.02), .02)

# ---------------------------------------------------------------- mesh helpers
def pinched(p): c = [q for r in (p.exterior, *p.interiors) for q in list(r.coords)[:-1]]; return len(set(c)) < len(c)
def prism(poly, z0, z1, snap=True):
    """closed prism(s), outward normals"""
    v, f = [], []
    ps = polys(shapely.set_precision(poly, 1e-3) if snap else poly)
    for p in [q for p in ps for q in (polys(buf(p, -.002)) if pinched(p) else [p])]:                # a ring touching itself is shrunk by 2 mm
        p = shapely.geometry.polygon.orient(p); n0 = len(v)
        rings = [list(r.coords)[:-1] for r in (p.exterior, *p.interiors)]; pts = [c for r in rings for c in r]; n = len(pts)
        idx = {c: i for i, c in enumerate(pts)}; assert len(idx) == n, "pinched ring"
        v += [[x, y, z0] for x, y in pts] + [[x, y, z1] for x, y in pts]; i0 = 0
        for r in rings:
            for i in range(len(r)):
                a, b = n0 + i0 + i, n0 + i0 + (i + 1) % len(r); f += [[a, b, b + n], [a, b + n, a + n]]
            i0 += len(r)
        for t in shapely.constrained_delaunay_triangles(p).geoms:
            a, b, c = (n0 + idx[w] for w in shapely.geometry.polygon.orient(t).exterior.coords[:3]); f += [[a, c, b], [a + n, b + n, c + n]]
    return v, f
def merge(*ms):
    v, f = [], []
    for a, b in ms: f += [[i + len(v) for i in t] for t in b]; v += a
    return v, f
def volume(v, f): p = np.array(v)[np.array(f)]; return float(np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6)
def sweep(profile, org, run, across, c0, c1):
    """profile in (distance along run, z), extruded across from c0 to c1"""
    pg = Polygon(profile); assert pg.is_valid, "stair profile crosses itself"; v, f = prism(pg, 0, 1, snap=False); org = np.asarray(org)
    v = [[*(org + x * run + (c0 + w * (c1 - c0)) * across), z] for x, z, w in v]
    return v, (f if volume(v, f) > 0 else [t[::-1] for t in f])

EL, CHECK = [], {"doors": {}}
R3 = lambda ring: [[round(float(c), 3) for c in p] for p in list(ring.coords)[:-1]]
clean = lambda g: unary_union(polys(shapely.set_precision(buf(buf(g, -.002), .002), 1e-3)))      # no zero-width spikes
def add(id, ifc, level, role, material, conf, src, method, unc, mesh=None, poly=None, z=None, predefined="NOTDEFINED", **kw):
    if poly is not None: poly = clean(poly)                              # same outline for mesh and prism
    if poly is not None and mesh is None: mesh = prism(poly, *z)
    if not mesh[1]: return None
    e = dict(id=id, ifc=ifc, predefined=predefined, level=level, role=role, material=material, confidence=conf, sources=src, method=method, uncertainty_m=unc,
             mesh=dict(v=[[round(float(c), 4) for c in p] for p in mesh[0]], f=mesh[1]))
    if poly is not None and z and len(polys(poly)) == 1 and not polys(poly)[0].interiors:
        e["prism"] = dict(poly=R3(polys(poly)[0].exterior), z0=round(z[0], 3), z1=round(z[1], 3))
    e.update(kw); EL.append(e); return e

# ---------------------------------------------------------------- room solver: strips parallel to the traced side walls
def bis(area, goal, hi, lo=0.):
    for _ in range(40): m = (lo + hi) / 2; lo, hi = (m, hi) if area(m) < goal else (lo, m)
    return hi
STD = 49.1                                                               # published area of the standard classroom
def cuts(region, items):
    """items: (name, published m2 | None).  Width of each room = weighted mean of what is known, spare width shared by variance:
    scanned classroom width +-0.35 m (standard rooms and rooms whose door was seen), published area +-1.3 m of width (soft), filler +-10 m."""
    region = big(region); ss = [S(c) for c in region.exterior.coords]; lo, hi = min(ss), max(ss); depth = region.area / (hi - lo)
    while True:
        est = []
        for name, a in items:
            filler = a is None and "-U" in name and name[:2] != "L0"
            obs = [(W_ROOM, 10. if filler else .35)] if a in (None, STD) else []
            if a: obs.append((a / depth, 1.3))
            q = sum(d ** -2 for _, d in obs); est.append((sum(w * d ** -2 for w, d in obs) / q, 1 / q, filler))
        spare = hi - lo - (len(items) - 1) * PART - sum(w for w, _, _ in est); tot = sum(v for _, v, _ in est); W = [w + spare * v / tot for w, v, _ in est]
        bad = [i for i, (w, e) in enumerate(zip(W, est)) if e[2] and w < 2.4]
        if not bad: break
        items = [x for i, x in enumerate(items) if i != bad[0]]          # no space for this filler
    assert min(W) > 2, (items, W); out, a = {}, lo
    for (name, _), w in zip(items, W): out[name] = big(region & strip(a, a + w)); a += w + PART
    return out
def tar(*names): return [(n, float(FIBAA[n]["net_area_m2"]) if n in FIBAA else None) for n in names]
bs = {k: (min(S(c) for c in b.exterior.coords), max(S(c) for c in b.exterior.coords)) for k, b in BAYS.items()}
s111 = (spx(718, 237) + PART / 2, spx(635, 152)); s_q = spx(1210, 1100) - .4

BAYN = {f"Stair {k}": b for k, b in BAYS.items()}
def shape(g):
    """clear width across the side walls, depth square to the facade and side-wall angle, to compare with the scanned classrooms"""
    ss = [S(c) for c in g.exterior.coords]; w = max(ss) - min(ss); c = list(OUT.exterior.coords); m = g.centroid
    a, b = min((e for e in zip(c, c[1:]) if abs(np.dot(np.subtract(*e), u)) < .5 * math.dist(*e)), key=lambda e: LineString(e).distance(m)); d = np.subtract(b, a) / math.dist(a, b); sn = abs(d[0] * u[1] - d[1] * u[0])
    return dict(clear_width_m=round(w, 2), depth_m=round(g.area * sn / w, 2), side_wall_angle_deg=round(math.degrees(math.asin(min(sn, 1))), 1))
def layout(lev):
    opens = {"Corridor": CORRS[lev], **BAYN, "Recess": RECESS}
    if lev == "L0": opens["Stair SE3"] = big((unary_union([BAYS["SE3"], strip(bs["SE3"][1] - .1, 200) & SEH]) & INN["L0"]) - CORRS["L0"])   # strip up to the undercroft wall
    if lev == "L0": opens |= {"Lobby": LOBBY, "Seating": SEAT}
    if lev == "L1": opens |= {"Seating": SEAT1}
    opens = {k: big(g & INN[lev]) for k, g in opens.items()}
    blocked = buf(unary_union([*opens.values(), LIFT]), PART)
    z = lambda side, a, b: (INN[lev] & side & strip(a, b)) - blocked - CORRS[lev]
    U = lambda k: f"{lev}-U{k:02d}"; r = {}                               # U.. = space without a known number
    A_, B_, C_ = z(SEH, S(SE1.centroid.coords[0]), s111[0] - PART), z(SEH, bs["SE2"][1], spx(1040, 675) - PART), z(SEH, -200, bs["SE2"][0])
    cap0 = s_ne - .4 if lev != "L0" else 200
    sq = s_q + (0 if lev == "L0" else .30)                               # upstairs the west room is wide enough for its own corridor door; on L0 the tour shows a plain wall with notice boards there
    D_, G_, WB = z(NWH, bs["NW1"][1], cap0), z(NWH, sq, spx(1133, 922) - PART / 2), z(NWH, -200, sq - PART)
    F_, E_ = z(NWH, spx(1133, 922) + PART / 2, s_r0 - PART), z(NWH, bs["NW2"][1], bs["NW1"][0])
    M_, T_ = z(SEH, bs["SE2"][1], S(SE1.centroid.coords[0])), z(SEH, *s111)
    wcA = big(z(NWH, s_r1 + PART, s_l - 2.2 - PART) & buf(CORR, 4.6)); r["WC-A"] = wcA
    r["WC-B"] = big(z(NWH, s_r0, bs["NW2"][0]) - buf(wcA, PART))
    if lev == "L0":
        r["EH111"] = big(T_); r |= cuts(A_, tar("EH107", "EH108", "EH109", "EH110")); r |= cuts(B_, tar("EH104", "EH105", "EH106", U(1)))
        r |= cuts(C_, tar("EH101", "EH102", "EH103"))
        e114 = (spx(678, 323), spx(660, 281)); r["EH114"] = big(D_ & strip(*e114)); r["EH115"] = big(D_ & strip(-200, e114[0] - PART))
        r |= cuts(D_ & strip(e114[1] + PART, 200), [(U(k), None) for k in (2, 3, 4)])
        s_p = spx(728, 463) + .05; r[U(5)] = big(E_ & strip(s_p, 200)); E2 = E_ & strip(-200, s_p - PART)
        t0 = T(px(788, 458)); f = E2 & strip(spx(866, 538), spx(788, 458) + 1)
        r["EH116"] = big(f & band(-200, t0 + bis(lambda m: (f & band(-200, t0 + m)).area, W_ROOM * D_ROOM, 12))); rest = E2 - buf(r["EH116"], PART); a = bs["NW2"][1]
        w = W_ROOM; r["EH117"] = big(rest & strip(-200, a + w)); r["Amphi 3"] = big(rest & strip(a + w + PART, 200))
        r |= cuts(F_, tar("EH119", "EH118")); r |= cuts(G_, tar("EH121", "EH120")); r["EH122"] = big(WB)
    else:
        cap = z(unary_union([buf(SEH, .001), buf(NWH, .001)]), cap0 + PART, 200)
        if lev == "L1":
            r["EH211"] = big(T_); r |= cuts(A_, tar("EH207", "EH208", U(1), "EH210")); r |= cuts(B_, tar("EH204", "EH205", "EH206", U(2)))
            r |= cuts(C_, tar("EH201", "EH202", "EH203")); r |= cuts(D_, [(U(k), None) for k in (3, 4, 5, 6)]); r |= cuts(E_, [*tar("EH220"), (U(7), None), (U(8), None), (U(9), None)])
            r |= cuts(F_, tar("EH222", "EH221")); r |= cuts(G_, tar("EH225", "EH224", "EH223")); r[U(10)] = big(WB); r[U(11)] = big(cap)
        else:
            r["EH310"] = big(T_); r |= cuts(A_, tar("EH308", U(1), "EH309")); r |= cuts(M_, tar("EH301", U(2))); r |= cuts(C_, [(U(3), None), (U(4), None)])
            r |= cuts(D_, tar(U(5), "EH312")); r |= cuts(E_, tar("EH317", "EH316", "EH314", "EH313", U(6))); r |= cuts(F_, [(U(7), None), (U(8), None)])
            r |= cuts(G_, tar("EH326", "EH325", U(9))); r[U(10)] = big(WB); r["EH311"] = big(cap)
    return opens, r

# ---------------------------------------------------------------- stairs
def frame(k):
    if k == "W1":
        c = [float((np.array(p) - w0) @ cW) for p in BAYS[k].exterior.coords]; c0 = max(min(c), 0) + .02      # inner face of the facade, which is thicker at the recessed panels
        c0 = next(x for x in np.arange(c0, 2, .05) if LineString([w0 + (qa + 1.2) * rW + x * cW, w0 + (qa + 6) * rW + x * cW]).within(BAYS[k])); return w0 + (qa + 1.7) * rW + c0 * cW, rW, cW, max(c) - c0
    if k == "SE1":                                                       # side walls converge by a few degrees: flights on the bisector, width at the landing
        d0, d1 = (P1 - P0) / math.dist(P0, P1), (P2 - P3) / math.dist(P2, P3); run = (d0 + d1) / np.hypot(*(d0 + d1)); c = np.array([-run[1], run[0]]); x0 = float((px(*STARTPX[k]) - P3) @ run)
        at = lambda p, d, x: float((p + d * ((P3 + x * run - p) @ run) / (d @ run) - P3) @ c); lo = max(at(P3, d1, x) for x in (x0 - .7, x0 + 3.1)); hi = min(at(P0, d0, x) for x in (x0 - .7, x0 + 3.1))
        return P3 + x0 * run + (lo + .01) * c, run, c, hi - lo - .02
    run = u if k.startswith("SE") else -u; W = bs[k][1] - bs[k][0]
    return st(bs[k][0], T(px(*STARTPX[k])) if k in STARTPX else T(px(626, 142)) - 2.0), run, ax, W
LINE_SKIP, DADO_CUT, CLOSET = {}, {}, {}
CLEAR = ("SE1", "SE2", "SE3", "NW1")                                      # stairs seen from close by, lower risers counted
def stair(k):
    org, run, c, W = frame(k); half = (W - .2) / 2; x0 = 0.; holes = {}; b = BAYS[k]; LINE_SKIP[k] = {}
    quad = lambda xa, xb: Polygon([org + x * run + y * c for x, y in ((xa, -1), (xb, -1), (xb, W + 1), (xa, W + 1))])
    avail = min(LineString([org + w * c, org + w * c + 40 * run]).intersection(b).length for w in (.1, W / 2, W - .1))
    for lev, up in (("L0", "L1"), ("L1", "L2")):
        H = Z[up] - Z[lev]; N = round(H / RISER); n = RISERS_LOW.get(k, 10) if lev == "L0" else N // 2; m = N - n; r = H / N
        g = min(GOING, (avail - x0 - 1.1) / (n - 1)); assert g > .24, (k, lev, g, avail)
        w = .15 * math.hypot(r, g) / g; xl = x0 + (n - 1) * g; zl = Z[lev] + n * r; xe = xl - (m - 1) * g; seen = lev == "L0"
        kw = dict(conf="ESTIMATED" if not seen else "IMAGE-DERIVED" if k in CLEAR else "INFERRED", src=["TOUR-WALK", "TOUR-PLAN"] if seen else ["TOUR-PLAN"], unc=(.4 if k in CLEAR else .8) if seen else 1.0)
        nov = "" if seen else "; no view shows this storey, assumed to repeat the ground floor"
        part = lambda xa, xb, ca, cb: Polygon([org + x * run + y * c for x, y in ((xa, ca), (xb, ca), (xb, cb), (xa, cb))])
        def flight(nr, zb, x, sg):
            p = [(x, zb)]                                                # the last riser is the edge of the landing / slab
            for i in range(nr - 1): p += [(x + sg * i * g, zb + (i + 1) * r), (x + sg * (i + 1) * g, zb + (i + 1) * r)]
            return p + [(x + sg * (nr - 1) * g, zb + (nr - 1) * r - w)] + ([(x + w * g / r, zb)] if sg > 0 else [(x, zb - w)])
        note = dict(risers=N, riser_m=round(r, 4), going_m=round(g, 3), connects=[lev, up], stair=k)
        add(f"INT-{lev}-STAIR-{k}-F1", "IfcStairFlight", lev, "structure", "stair_stone", method=f"lower flight, {n} risers " + ("counted in the tour" if seen and k in RISERS_LOW else "read in one distant view" if seen and k == "W1" else "assumed") + nov,
            mesh=sweep(flight(n, Z[lev], x0, 1), org, run, c, 0, half), z_range=[Z[lev], round(zl, 3)], n_risers=n, **note, **kw)
        add(f"INT-{lev}-STAIR-{k}-F2", "IfcStairFlight", lev, "structure", "stair_stone", method=f"return flight, {m} risers, treads not visible in the tour" + nov,
            mesh=sweep(flight(m, zl, xl, -1), org, run, c, half + .2, W), z_range=[round(zl, 3), Z[up]], n_risers=m, **note, **(kw | dict(conf="INFERRED" if seen else "ESTIMATED")))
        add(f"INT-{lev}-STAIR-{k}-LAND", "IfcSlab", lev, "structure", "stair_stone", method="mid landing to the facade" + nov, poly=big(b & quad(xl, 40)), z=(zl - .2, zl), predefined="LANDING", **note, **kw)
        holes[up] = big(b & quad(xe, 40)); LINE_SKIP[k][up] = part(xe - .1, xe + .05, half + .2, W)      # the slab edge is the top riser there and stays stone
        so = .015; xf = x0 + (w + so) * g / r                            # smooth white soffits, 15 mm
        under = lambda xa, za, xb, zb, c0, c1: sweep([(xa, za - so), (xb, zb - so), (xb, zb - .001), (xa, za - .001)], org, run, c, c0, c1)
        add(f"INT-{lev}-STAIR-{k}-SOFFIT", "IfcCovering", lev, "finish", "ceiling_white", method="smooth white plaster under flights and landing" + nov, predefined="CEILING",
            mesh=merge(under(xf, Z[lev] + so, xl, zl - r - w, 0, half), under(xe, Z[up] - r - w, xl, zl - w, half + .2, W), prism(big(b & quad(xl, 40)), zl - .2 - so, zl - .201)), **kw)
        if seen:                                                         # closed store under the landing, small door
            kc = dict(conf=kw["conf"], src=["TOUR-WALK"], unc=.3 if k in CLEAR else .8); more = "" if k in CLEAR else ", as at the other stairs"; zc = zl - .2 - so - .002; zd = zc - .04
            cw = CLOSET[k] = big(b & part(xl + .002, xl + .10, half + .002, W + 1)); d1 = W - .15; d0 = d1 - min(.70, W - half - .45)
            add(f"INT-L0-STAIR-{k}-CLOSETWALL", "IfcWall", lev, "partition", "wall_white", method="closed wall below the front edge of the mid landing" + more, mesh=merge(prism(cw - part(xl - 1, xl + 1, d0, d1), Z[lev], zd), prism(cw, zd, zc)), predefined="PARTITIONING", between=[f"Stair {k}", f"Closet {k}"], openings=[f"Closet {k}"], **kc)
            add(f"INT-L0-CLOSETDOOR-{k}", "IfcDoor", lev, "opening", "door_white", method="small door to the space under the landing" + more, poly=part(xl + .02, xl + .06, d0 + .003, d1 - .003), z=(Z[lev] + .005, zd - .003), predefined="DOOR", host=f"INT-L0-STAIR-{k}-CLOSETWALL", room=f"Closet {k}", opens_to=f"Stair {k}", width_m=round(d1 - d0, 2), height_m=round(zd - Z[lev], 2), **kc)
            DADO_CUT[k] = part(x0, 40, -1, half + .1) | part(xl, 40, half, W + 1)
            if k not in ("SE1", "W1"): add(f"INT-L0-STAIR-{k}-DADO", "IfcCovering", lev, "finish", "dado_beige", method="dado follows the lower flight", mesh=sweep([(x0, Z[lev] + r), (xl, zl), (xl, zl + DADO - r), (x0, Z[lev] + DADO)], org, run, c, .0, .01), predefined="CLADDING", **kw)      # SE1, W1: wall not parallel to the flight
        segs = ((x0, Z[lev] + r, xl, zl, half, Z[lev]), (xl, zl + r, xe, Z[up], half + .1, zl - .2))
        add(f"INT-{lev}-STAIR-{k}-BAL", "IfcRailing", lev, "finish", "balustrade_white", method="solid white balustrade between the flights" + nov, predefined="BALUSTRADE",
            mesh=merge(*(sweep([(xa, zf), (xb, zb - r - w), (xb, zb + .85), (xa, za + .85)], org, run, c, c0, c0 + .1) for xa, za, xb, zb, c0, zf in segs)), **kw)
        add(f"INT-{lev}-STAIR-{k}-CAP", "IfcRailing", lev, "finish", "door_timber", method="timber handrail cap" + (" seen in the tour" if seen else nov), predefined="HANDRAIL",
            mesh=merge(*(sweep([(xa, za + .85), (xb, zb + .85), (xb, zb + .90), (xa, za + .90)], org, run, c, c0 - .02, c0 + .12) for xa, za, xb, zb, c0, _ in segs)), **kw)
        x0 = xe
    e = org + x0 * run                                                   # guard at the top storey, across the lower-flight half
    add(f"INT-L2-STAIR-{k}-GUARD", "IfcRailing", "L2", "finish", "balustrade_white", "ESTIMATED", ["TOUR-WALK"], "guard at the head of the stair", 1.0,
        poly=Polygon([e, e + half * c, e + half * c - .1 * run, e - .1 * run]) & b, z=(Z["L2"], Z["L2"] + BAL_H), predefined="GUARDRAIL")
    return holes

# ---------------------------------------------------------------- partitions and doors
READ = {"EH104", "EH106", "EH108", "EH109", "EH111", "EH114", "EH115"}      # door plates legible in the tour
SEEN_DOOR = {"EH101", "EH102", "EH103", "EH105", "EH107", "EH110", "L0-U01", "L0-U02", "L0-U03", "L0-U04", "L0-U05", "WC-A", "WC-B", "EH116", "EH117", "Amphi 3", "EH118", "EH119", "EH120", "EH121"}
LEVER = {"L0-U02", "L0-U03", "L0-U04", "L0-U05", "EH115", "EH114", "EH117", "Amphi 3", "WC-B"}      # plain doors with a lever; the others have a push plate
PLATE = {"EH101", "EH102", "EH104", "EH106", "EH111", "EH114", "EH116", "EH118", "EH119"}              # wall plates seen, not all legible
DOORPX = {"EH111": (712, 230), "EH114": (672, 300), "EH104": (1140, 866), "EH118": (1075, 867), "L0-U01": (1066, 708), "EH117": (950, 716), "WC-A": (1017, 804)}
_d = px(1133, 922) - px(990, 777); _d /= np.hypot(*_d); _n = np.array([-_d[1], _d[0]]); _c = np.array(big(buf(LIFT, .15) & buf(CORR, .03)).centroid.coords[0]); _n = _n if (np.array(LIFT.centroid.coords[0]) - _c) @ _n > 0 else -_n
lift_rect = lambda w, y0, y1: Polygon([_c + x * _d + y * _n for x, y in ((-w, y0), (w, y0), (w, y1), (-w, y1))])      # at the lift door, y from the corridor face into the wall
def partitions(lev, opens, rooms):
    net = {**opens, "Lift": LIFT, **rooms}; wall = INN[lev] - unary_union(list(net.values())); names = list(net); pieces = {}; taken = Polygon()
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if net[a].distance(net[b]) > PART + .02: continue
            g = (wall & buf(net[a], PART + .01) & buf(net[b], PART + .01)) - taken
            g = [p for p in polys(buf(buf(g, -.01), .01)) if p.area > .02]
            if g: pieces[a, b] = unary_union(g); taken = taken | buf(pieces[a, b], .002)
    junk = {}
    for p in polys(wall - taken, .01):                                   # corners, piers, thick bits
        near = min(pieces, key=lambda w: (round(pieces[w].distance(p), 2), -buf(pieces[w], .02).intersection(p).area)); junk.setdefault(near, []).append(p)
    jam = {}
    for room in rooms:                                                   # one door per room
        pref = {"EH116": "Lobby", "L0-U05": "Lobby", "WC-B": "Recess"}.get(room); cand = []
        for kk in pieces:
            if room not in kk or "Lift" in kk or any(x.startswith("Stair") for x in kk): continue   # no doors into flights or stair holes
            near = buf(net[kk[0] if kk[1] == room else kk[1]], PART + .03); best = None; c = list(net[room].simplify(.02).exterior.coords)
            for p0, p1 in zip(c, c[1:]):
                l = LineString([p0, p1]).intersection(near)
                for l in getattr(l, "geoms", [l]):
                    if l.geom_type == "LineString" and l.length > (best.length if best else 1.05): best = l
            if best: cand.append((kk, best))
        assert cand, f"{lev} {room}: no wall long enough for a door"
        kk, e = max(cand, key=lambda c: (pref in c[0], "Corridor" in c[0], any(x in opens for x in c[0]), c[1].length))
        d = float(np.clip(e.project(Point(px(*DOORPX[room]))), .55, e.length - .55)) if room in DOORPX and lev == "L0" else e.length / 2
        p = np.array(e.interpolate(d).coords[0]); t = np.diff(np.array(e.coords)[[0, -1]], axis=0)[0]; t /= np.hypot(*t); n = np.array([-t[1], t[0]])
        jam.setdefault(kk, []).append((room, lambda w, p=p, t=t, n=n: Polygon([p + x * t + y * n for x, y in ((-w, -.3), (w, -.3), (w, .3), (-w, .3))])))
        CHECK["doors"].setdefault(lev, {})[room] = kk[1] if kk[0] == room else kk[0]
    z0, z1 = Z[lev], SOFFIT[lev]; holes = []
    for (a, b), g in pieces.items():
        host = f"INT-{lev}-WALL-{a}-{b}".replace(" ", "_"); cor = "Corridor" in (a, b) and lev == "L0"
        meta = dict(conf="IMAGE-DERIVED" if cor else "INFERRED" if lev == "L0" else "ESTIMATED", src=["TOUR-PLAN"] if cor else ["TOUR-WALK", "FIBAA"] if lev == "L0" else ["FIBAA"], unc=.3 if cor else 1.5 if lev == "L0" else 3.0, predefined="PARTITIONING", between=[a, b])
        for i, p in enumerate(junk.get((a, b), [])): add(f"{host}-J{i}", "IfcWall", lev, "partition", "wall_white", method="wall junction or pier", poly=p, z=(z0, z1), **meta)
        ds = jam.get((a, b), []); zh = z0 + DOOR_H + FRAME
        if {a, b} == {"Corridor", "Lift"}: cut = lift_rect(.5, -.3, .3); holes.append(cut); add(host, "IfcWall", lev, "partition", "wall_white", method="gap between solved spaces, floor to slab, lift opening cut", mesh=merge(prism(g - cut, z0, z0 + 2.1), prism(g, z0 + 2.1, z1)), openings=["Lift"], **meta); continue
        if not ds: add(host, "IfcWall", lev, "partition", "wall_white", method="gap between solved spaces, floor to slab", poly=g, z=(z0, z1), **meta); continue
        cut = unary_union([f(DOOR_W / 2 + FRAME) for _, f in ds]); holes.append(cut)
        add(host, "IfcWall", lev, "partition", "wall_white", method="gap between solved spaces, floor to slab, door openings cut", mesh=merge(prism(g - cut, z0, zh), prism(g, zh, z1)), openings=[r for r, _ in ds], **meta)
        for room, f in ds:
            seen = lev == "L0" and (room in READ or room in SEEN_DOOR); leaf = big(f(DOOR_W / 2) & g); c0 = np.array(leaf.centroid.coords[0])
            t = np.diff(np.array(f(1).exterior.coords)[:2], axis=0)[0]; t /= np.hypot(*t); n = np.array([-t[1], t[0]]); h = PART / 2; w = DOOR_W / 2
            bx = lambda x0, x1, y0, y1: Polygon([c0 + x * t + y * n for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
            dconf = "ESTIMATED" if not seen else "IMAGE-DERIVED" if room in DOORPX else "INFERRED"
            m = merge(prism(bx(-w, w, -.02, .02), z0 + .01, z0 + DOOR_H), prism(bx(-w - FRAME + .003, -w - .003, -h, h), z0, z0 + DOOR_H), prism(bx(w + .003, w + FRAME - .003, -h, h), z0, z0 + DOOR_H), prism(bx(-w - FRAME + .003, w + FRAME - .003, -h, h), z0 + DOOR_H + .003, z0 + DOOR_H + FRAME - .002))
            add(f"INT-{lev}-DOOR-{room}".replace(" ", "_"), "IfcDoor", lev, "opening", "door_white", dconf, ["TOUR-WALK"] if seen else ["FIBAA"],
                "door traced in the tour" if room in DOORPX and seen else "door and its order along the wall seen in the tour; position within the room frontage solved" if seen else "one door per room assumed", 1.5 if seen else 3.0, mesh=m, predefined="DOOR",
                host=host, room=room, width_m=DOOR_W, height_m=round(DOOR_H, 3), frame_width_m=round(DOOR_W + 2 * FRAME, 3), frame_height_m=round(DOOR_H + FRAME, 3), center=[round(float(c), 3) for c in c0], opens_to=CHECK["doors"][lev][room], plate_read=lev == "L0" and room in READ)
            if not seen: continue
            q = net[CHECK["doors"][lev][room]]; side = 1 if q.distance(Point(c0 + .4 * n)) < q.distance(Point(c0 - .4 * n)) else -1      # hardware on the corridor side
            hw = lambda x0, x1, y0, y1, za, zb: prism(bx(x0, x1, *sorted((side * y0, side * y1))), z0 + za, z0 + zb)
            parts = [hw(w - .34, w - .06, .021, .068, DOOR_H - .11, DOOR_H - .05), hw(-w + .06, -w + .19, .021, .06, 1.00, 1.03) if room in LEVER else hw(-w + .05, -w + .13, .021, .034, .88, 1.28)]
            if room in PLATE: parts.append(hw(-w - .36, -w - .14, h + .001, h + .014, 1.52, 1.62))
            add(f"INT-L0-DOORHW-{room}".replace(" ", "_"), "IfcBuildingElementProxy", lev, "equipment", "equipment_grey", "INFERRED", ["TOUR-WALK"], "closer, " + ("lever" if room in LEVER else "push plate") + (", number plate" if room in PLATE else "") + " as on the doors seen; simplified, hinge side assumed", .3, mesh=merge(*parts), door=f"INT-L0-DOOR-{room}".replace(" ", "_"))
    return wall, holes

# ---------------------------------------------------------------- build
TRACED = {"Corridor", "Lobby", "EH111", "EH114", *(f"Stair {k}" for k in CLEAR), "Stair NW2"}
NOTE = {"Stair W1": "stair seen in one view; its rectangle is set here, not traced", "Seating": "area seen in the tour; its limits are set here from the columns, stair SE1 and the facade", "Recess": "recess seen in the tour; its depth is set here", "Lift": "lift door seen beside stair NW2; shaft size assumed"}
ROOMS, OPENS = {}, {}
LOW = []                                                                 # exterior glazing and doors that start below the dado top
for e in J("exterior.json")["elements"] if (V4 / "exterior.json").exists() else []:
    v = np.array(e["mesh"]["v"])
    if e["level"] == "L0" and e["ifc"] in ("IfcDoor", "IfcWindow", "IfcCurtainWall") and v[:, 2].min() < Z["L0"] + DADO - .02 and v[:, 2].max() > Z["L0"] + .3: LOW.append(buf(shapely.MultiPoint(v[:, :2]).convex_hull, .25))
HOLES = {"L0": [], "L1": [*V1, SEAT, LIFT], "L2": [*V2, LIFT]}
for k in BAYS:
    for lev, h in stair(k).items(): HOLES[lev].append(h)
for lev in LEVELS:
    opens, rooms = layout(lev); ROOMS[lev], OPENS[lev] = rooms, opens
    wall, doorcut = partitions(lev, opens, rooms); z0 = Z[lev]; up = {"L0": "L1", "L1": "L2"}.get(lev); g0 = lev == "L0"
    P = lambda s: f"INT-{lev}-{s}".replace(" ", "_"); vs = {"L0": [], "L1": V1, "L2": V2}[lev]; vup = {"L0": V1, "L1": V2, "L2": V2}[lev]
    est, img, u1 = ("INFERRED", "IMAGE-DERIVED", .4) if g0 else ("ESTIMATED", "ESTIMATED", 1.0)
    low = LEVELS[max(LEVELS.index(lev) - 1, 0)]                          # void walls run through the slab, every other hole edge gets a 30 mm white facing
    if not g0: add(P("LOGGIA-EDGE"), "IfcCovering", lev, "finish", "white_render", "ESTIMATED", ["USER-PHOTOS"], "white face of the floor edge below the loggia walls", .5, mesh=prism(UNDER[lev], z0 - SLAB, z0 - .002), predefined="CLADDING")
    ledge = (buf(SEAT, BAL_T) - SEAT) & SEAT1 & INN[lev] if lev == "L1" else Polygon()
    rings = unary_union([*(buf(v, BAL_T) for v in vs), ledge]); lined = [h for h in HOLES[lev] if not any(h is v for v in [*vs, LIFT])]
    skip = unary_union([LINE_SKIP[k][lev] for k in BAYS]) if not g0 else Polygon()
    line = (unary_union([buf(h, .03) for h in lined]) - unary_union([*HOLES[lev], rings, skip])) & INN[lev] if lined else Polygon()
    if not g0: add(P("EDGE"), "IfcCovering", lev, "finish", "wall_white", "INFERRED" if lev == "L1" else "ESTIMATED", ["TOUR-WALK"], "white facing on the slab edge at stairs and seating; no bare floor edge is seen in the tour", .3 if lev == "L1" else 1.0, mesh=prism(line, z0 - SLAB, z0 - .001), predefined="CLADDING")
    for i, p in enumerate(polys(INN[lev] - unary_union([*HOLES[lev], rings, line]) if not g0 else INN[lev], .05)):
        add(P(f"SLAB-{i}"), "IfcSlab", lev, "structure", "terrazzo_grey", est, ["TOUR-PLAN", "OSM-EH"], "inner face of the external wall minus voids, stairs, lift; 0.30 m thick is typical", .5, poly=p, z=(z0 - SLAB, z0), predefined="BASESLAB" if g0 else "FLOOR")
    for name, g in {**opens, "Lift": LIFT, **rooms}.items():             # spaces
        kind = name.split()[0]; no = name in FIBAA; op = name in opens or name == "Lift"
        if name == "Seating" and lev == "L1": name = "Seating ledge"; g = big((SEAT1 & INN[lev]) - buf(SEAT, .001))   # the rest is the double-height L0 space
        poly = big(g - unary_union([buf(v, BAL_T) for v in vs])) if name == "Corridor" and vs else big(g - buf(CLOSET[name[6:]], .002)) if g0 and name[6:] in CLOSET else g; poly = big(clean(poly))
        ztop = CCEIL["L1"] if kind == "Seating" else CCEIL[lev] if name in ("Corridor", "Lobby", "Recess") else (TOP[lev] if up else SOFFIT[lev]) if name == "Lift" or (kind == "Stair" and up) else CEIL[lev]
        fib = float(FIBAA[name]["net_area_m2"]) if no else None; loc = g0 and name in TRACED
        dims = {} if op else shape(poly)
        conf = "IMAGE-DERIVED" if loc else "INFERRED" if g0 and (no or name in SEEN_DOOR or name in NOTE or name == "EH115") else "ESTIMATED"
        add(P(f"SPACE-{name}"), "IfcSpace", lev, "space", "wall_white", conf, ["TOUR-PLAN"] if loc else ["FIBAA", "TOUR-WALK"] if no and g0 else ["FIBAA"] if no else ["TOUR-WALK"] if g0 else ["TOUR-PLAN"],
            "traced in the tour plan" if loc else NOTE[name] if g0 and name in NOTE else "assumed to continue from the ground floor, no view shows it" if name.startswith(("Stair", "Lift", "Recess")) else "strip in door-number order; width from the scanned classrooms and, weakly, the published area" if no else "space without a published number, fills the solved plan", .3 if loc else 2.0 if g0 else 4.0,
            mesh=prism(poly, z0, ztop), predefined="INTERNAL", number=name if name.startswith("EH") else None, name=name, storey=lev, net_area_m2=round(poly.area, 1), published_net_area_m2=fib, residual_m2=round(poly.area - fib, 1) if fib else None,
            **dims, conditioned=not op, conditioning_basis="team survey: corridor is unconditioned" if name == "Corridor" else "lift shaft" if name == "Lift" else "open to the unconditioned corridor, no door: INFERRED" if op else "team survey: everything but the corridor is conditioned",
            footprint=R3(poly.exterior), footprint_holes=[R3(r) for r in poly.interiors], z_range=[round(z0, 3), round(ztop, 3)], type=FIBAA[name]["type"] if no else kind)
    holes_up = unary_union(HOLES[up]) if up else Polygon()               # ceilings and lights
    for name, g in {**{k: v for k, v in opens.items() if k not in ("Corridor", "Seating")}, **rooms}.items():
        c = g - holes_up if up else g
        if c.area < .3: continue                                          # stair bay fully open to the storey above
        c = big(c); zc = CCEIL[lev] if name in ("Lobby", "Recess") else CEIL[lev]
        add(P(f"CEIL-{name}"), "IfcCovering", lev, "finish", "ceiling_white", "IMAGE-DERIVED" if g0 and name in ("EH111", "EH114") else est, ["SCAN-B", "TOUR-WALK"], "flat ceiling at the scanned classroom height, capped by the slab above", .1 if g0 else .5, poly=c, z=(zc, zc + .015), predefined="CEILING")
        pts = [p for p in (st(s, t) for s in np.arange(-70, 70, 3.) for t in np.arange(-45, 45, 3.)) if buf(c, -.6).contains(Point(p))]
        if pts and name not in ("Lobby", "Recess"):
            add(P(f"LIGHT-{name}"), "IfcBuildingElementProxy", lev, "equipment", "ceiling_white", "ESTIMATED", ["TOUR-WALK"], "0.6 m louvre panels as seen in EH114 and the stairs; count and spacing assumed", 1.5, fixtures=len(pts),
                mesh=merge(*(prism(Polygon([p + a * ax + b * nn for a, b in ((-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3))]), zc - .06, zc - .001) for p in pts)))
    if lev == "L1": add(P("CEIL-Seating"), "IfcCovering", "L1", "finish", "ceiling_white", "IMAGE-DERIVED", ["TOUR-WALK", "SCAN-B"], "seating area is double height; about 6.6 m in the tour, set to the scanned void ceiling", .4, poly=SEAT1, z=(CCEIL["L1"], CCEIL["L1"] + .015), predefined="CEILING")
    gap = V_GAP if g0 else VOID(VOID2_OFF - .6) if lev == "L1" else SKYV; zc, zs = CCEIL[lev], SOFFIT[lev]
    add(P("CEIL-Corridor"), "IfcCovering", lev, "finish", "ceiling_white", img, ["SCAN-B", "TOUR-PLAN", "CIU-PHOTOS"], "dropped ceiling, edge traced from the shadow gap", u1, mesh=prism(CORRS[lev] - unary_union(gap), zc, zc + .03), predefined="CEILING")
    if lev != "L2":
        for i, (g, v) in enumerate(zip(gap, vup)):
            add(P(f"GAP-{i}"), "IfcCovering", lev, "finish", "shadow_gap_black", img, ["TOUR-PLAN", "CIU-PHOTOS"], "black recess between the dropped ceiling and the void edge", u1, mesh=prism((g - buf(v, .6 - GAP_W)) & INNER, zc + .10, zc + .12))
            add(P(f"FASCIA-{i}"), "IfcCovering", lev, "finish", "wall_white", img, ["TOUR-WALK", "CIU-PHOTOS"], "white band between shadow gap and balustrade (drawn flat; sloped in reality)", u1, mesh=prism(((g & buf(v, .6 - GAP_W)) - buf(v, BAL_T)) & INN[lev], zc, zs))
    bulk = (CORRS[lev] - buf(CORRS[lev], -.10)) & buf(unary_union([v for k_, v in opens.items() if k_ != "Corridor"]), .2)
    for i, p in enumerate(polys(bulk, .01)): add(P(f"BULKHEAD-{i}"), "IfcCovering", lev, "finish", "wall_white", img, ["TOUR-WALK"], "beam face where the corridor opens to stairs, lobby or seating", .3, poly=p, z=(zc + .03, zs))
    for i, v in enumerate(vs):                                           # void edge balustrades
        conf, un = ("IMAGE-DERIVED", .5) if lev == "L1" else ("ESTIMATED", 1.0)
        add(P(f"BAL-{i}"), "IfcRailing", lev, "finish", "balustrade_white", conf, ["CIU-PHOTOS", "TOUR-WALK"], "continuous white void wall, from the ceiling below to the balustrade top", un, mesh=prism(rim(v, BAL_T, lev, INN[low]), CCEIL[low], z0 + BAL_H), predefined="BALUSTRADE")
        add(P(f"BALCAP-{i}"), "IfcRailing", lev, "finish", "door_timber", conf, ["TOUR-WALK"], "thin timber cap", un, mesh=prism(buf(rim(v, BAL_T, lev, INN[low]), .02) & buf(INN[lev], -.005), z0 + BAL_H, z0 + BAL_H + .04), predefined="HANDRAIL")
    if lev == "L1": add(P("BAL-Seating"), "IfcRailing", lev, "finish", "balustrade_white", "ESTIMATED", ["TOUR-WALK"], "guard between the L1 corridor and the double-height seating area; the L1 side is not visible from below", 1.0, mesh=prism(SEAT1 & buf(CORR, BAL_T), z0 - SLAB, z0 + BAL_H), predefined="BALUSTRADE")
    if lev == "L1": add(P("BAL-Ledge"), "IfcRailing", lev, "finish", "balustrade_white", "INFERRED", ["TOUR-WALK"], "solid white band between the lower glazing and the clerestory, seen from the seating area; read as slab edge plus upstand", .5, mesh=prism(ledge, z0 - SLAB, z0 + BAL_H), predefined="BALUSTRADE")
    facade = buf(INN[lev].exterior, .06) - unary_union(LOW) if g0 else Polygon()      # west wall, both sides of SE3; hairline gaps between open spaces are not walls
    face = (buf(buf(buf(wall, -.02), .02), .02) | facade) - (unary_union(doorcut) if doorcut else Polygon())   # dado and skirting on corridor-side wall faces
    for tag, mat, d, a, b in (("SKIRT", "skirting_stone", .018, 0, SKIRT), ("DADO", "dado_beige", .010, SKIRT, DADO)):
        for name, g in opens.items():
            if name == "Seating" and lev == "L1": continue
            m = [prism(p, z0 + a, z0 + b) for p in polys(((g - buf(g, -d)) & face) - (DADO_CUT.get(name[6:], Polygon()) if g0 else Polygon()), .001)]
            if m: add(P(f"{tag}-{name}"), "IfcCovering", lev, "finish", mat, img, ["TOUR-WALK", "CIU-PHOTOS"], "along corridor, lobby and stair walls" + ("" if g0 else "; assumed to continue upstairs"), .1, mesh=merge(*m), predefined="SKIRTINGBOARD" if tag == "SKIRT" else "CLADDING")
    add(P("LIFTDOOR"), "IfcDoor", lev, "opening", "steel_brushed", "IMAGE-DERIVED" if g0 else "ESTIMATED", ["TOUR-WALK", "TEAM-SURVEY"] if g0 else ["TEAM-SURVEY"], "steel lift door beside stair NW2; lift out of service" if g0 else "lift door assumed above the one seen on the ground floor", .7, poly=lift_rect(.497, .02, .08), z=(z0 + .003, z0 + 2.097),
        host=f"INT-{lev}-WALL-Corridor-Lift", predefined="GATE", room="Lift", opens_to="Corridor", width_m=1.0, height_m=2.1)
zt = TOP["L2"]
SKY = FORINT.get("skylight") or {}
KERB = next((float(v) for k_, v in SKY.items() if "height" in k_ and isinstance(v, (int, float)) and .1 <= v <= 2.5), .30)      # kerb above the roof slab; 0.30 ESTIMATED when the exterior gives none
for i, (a, b, sk) in enumerate(zip(V1, V2, SKYV)):                                 # voids as spaces, shafts, skylights
    for lev, g, z in (("L1", a, (CCEIL["L0"], CCEIL["L1"])), ("L2", b, (CCEIL["L1"], zt))):
        add(f"INT-{lev}-SPACE-Void_{i}", "IfcSpace", lev, "space", "wall_white", "IMAGE-DERIVED" if lev == "L1" else "ESTIMATED", ["TOUR-PLAN", "CIU-PHOTOS"], "corridor lozenge offset inwards" if lev == "L1" else "corridor lozenge offset inwards; the smaller L2 void is seen, its size is assumed", .5 if lev == "L1" else 1.0, poly=g, z=z, predefined="INTERNAL",
            name=f"Void {i}", number=None, storey=lev, net_area_m2=0.0, void_area_m2=round(g.area, 1), conditioned=False, conditioning_basis="open to the unconditioned corridor", footprint=R3(g.exterior), footprint_holes=[], z_range=[round(z[0], 3), round(z[1], 3)], type="Void")
    ring = rim(sk, .12, "L2")
    SU, SN, SS = (4.0, "; length from the aerial view, +-4 m", ["TOUR-WALK", "CIU-TOUR360"]) if i == 0 else (1.0, "", ["TOUR-WALK"])   # shaft, kerb, glass and frame share the length
    add(f"INT-L2-SHAFT-{i}", "IfcWall", "L2", "finish", "wall_white", "ESTIMATED", SS, "skylight shaft from the L2 ceiling to the roof kerb" + SN, SU, mesh=prism(ring, CCEIL["L2"] + .03, zt), between=["Void", "Roof"])
    add(f"INT-RF-SKYKERB-{i}", "IfcBuildingElementProxy", "RF", "roof", SKY.get("material", "white_render"), "INFERRED" if SKY else "ESTIMATED", list(dict.fromkeys([SKY.get("source", "TOUR-WALK")] + SS)), "raised kerb; height and finish from the exterior evidence, plan position from the void below" + SN, SU, mesh=prism(ring, zt, zt + KERB))
    add(f"INT-RF-SKYGLASS-{i}", "IfcWindow", "RF", "glazing", "glass_clear", "ESTIMATED", SS, "skylight glass; daylight and cross ribs are seen from below, height and pitch are not" + SN, SU, poly=sk, z=(zt + KERB + .03, zt + KERB + .06), predefined="SKYLIGHT")
    sb = [S(c) for c in sk.exterior.coords]; ribs = [prism(p, zt + KERB - .12, zt + KERB + .03) for s in np.arange(min(sb) + .3, max(sb) - .15, .30) for p in polys(sk & strip(s - .025, s + .025), .002)]
    add(f"INT-RF-SKYFRAME-{i}", "IfcBuildingElementProxy", "RF", "structure", "wall_white", "INFERRED", SS, "close white cross ribs up to the pointed ends, seen in three views; 0.30 m spacing and size estimated" + SN, SU, mesh=merge(prism(ring, zt + KERB, zt + KERB + .08), *ribs))
COL = [("SEAT-1", px(957, 588), "IMAGE-DERIVED", .6), ("SEAT-2", px(997, 635), "IMAGE-DERIVED", .6), ("LOBBY", px(768, 437), "IMAGE-DERIVED", .5)]
for i in (0, 1):
    s = S(COL[i][1]); l = LineString([st(s, -60), st(s, T(COL[i][1]))]).intersection(SEAT); COL.append((f"SEAT-{i + 3}", st(s, min(T(c) for c in l.coords) + .6), "INFERRED", 1.0))
for n, c, conf, un in COL:
    add(f"INT-L0-COL-{n}", "IfcColumn", "L0", "structure", "wall_white", conf, ["TOUR-PLAN", "TOUR-WALK"], "square column seen in the tour; 0.45 m side estimated", un, poly=Polygon([c + a * ax + b * nn for a, b in ((-.225, -.225), (.225, -.225), (.225, .225), (-.225, .225))]), z=(Z["L0"], SOFFIT["L0"] if n == "LOBBY" else CCEIL["L1"]), predefined="COLUMN")
f0, f1 = px(1060, 851.5), px(1064, 855.5); f0 = np.array(CORR.exterior.interpolate(CORR.exterior.project(Point(f0))).coords[0]); d = (f1 - px(1060, 851.5)) / np.hypot(*(f1 - px(1060, 851.5))); n = np.array([-d[1], d[0]]); n = n if CORR.contains(Point(f0 + .5 * n)) else -n
add("INT-L0-FOUNTAIN", "IfcFurniture", "L0", "equipment", "equipment_grey", "INFERRED", ["TOUR-WALK"], "wall-hung drinking fountain seen south-west of the recess", 1.0, poly=Polygon([f0 + a * d + b * n for a, b in ((0, .03), (.5, .03), (.5, .42), (0, .42))]), z=(Z["L0"] + .60, Z["L0"] + .95))

c = SEAT.centroid.coords[0]; e = np.array(max(getattr(g := LineString([c, st(S(c) - 60, T(c))]).intersection(SEAT), "geoms", [g]), key=lambda l: l.length).coords[-1])      # SW wall of the seating area
add("INT-L0-SERVERY", "IfcFurniture", "L0", "equipment", "wall_white", "INFERRED", ["TOUR-WALK"], "white counter seen at the south-west end of the seating area; size and exact place estimated", 1.5, poly=Polygon([e + a * ax + b * nn for a, b in ((1.0, -1.3), (1.6, -1.3), (1.6, 1.3), (1.0, 1.3))]) & SEAT, z=(Z["L0"], Z["L0"] + 1.05))

# ---------------------------------------------------------------- self-check
def selfcheck():
    ids = [e["id"] for e in EL]; assert len(ids) == len(set(ids)), "duplicate ids"
    known = {x["id"] for x in J("source_register.json")["sources"]}
    assert not (lost := {x for e in EL for x in e["sources"]} - known), f"sources not in source_register.json: {lost}"
    assert not (lost := [e["id"] for e in EL if e.get("host") and e["host"] not in ids]), f"no host: {lost}"
    for e in EL:
        f = np.array(e["mesh"]["f"]); d = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]
        assert len(np.unique(d, axis=0)) == len(d) and np.all(np.unique(np.sort(d, axis=1), axis=0, return_counts=True)[1] == 2), f"open or badly wound mesh {e['id']}"
        assert volume(e["mesh"]["v"], e["mesh"]["f"]) > 0, f"inward normals {e['id']}"
        if "prism" in e:
            v, q = np.array(e["mesh"]["v"]), np.array(e["prism"]["poly"]); a, b = np.r_[v.min(0), v.max(0)], np.r_[q.min(0), e["prism"]["z0"], q.max(0), e["prism"]["z1"]]; assert np.abs(a - b).max() < .01, f"mesh and prism differ {e['id']}"
            q = Polygon(q); assert q.is_valid and q.hausdorff_distance(buf(buf(q, -.001), .001)) < .01, f"spike in {e['id']}"
        assert e["material"] != "glass_clear" or e["role"] == "glazing"
    sp = [e for e in EL if e["ifc"] == "IfcSpace"]; F = {e["id"]: Polygon(e["footprint"], e["footprint_holes"]) for e in sp}
    assert all(g.is_valid for g in F.values()), "invalid space outline"
    for i, a in enumerate(sp):
        assert F[a["id"]].difference(buf(OUT, .001)).area < .01, f"{a['id']} outside the footprint"
        assert F[a["id"]].difference(buf(INN[a["level"]], .005)).area < .02, f"{a['id']} crosses the external wall"
        for b in sp[i + 1:]:
            dz = min(a["z_range"][1], b["z_range"][1]) - max(a["z_range"][0], b["z_range"][0])
            assert dz <= .001 or F[a["id"]].intersection(F[b["id"]]).area < .02, f"{a['id']} overlaps {b['id']}"
    for lev in LEVELS:
        for r in ROOMS[lev]:
            assert any(e["ifc"] == "IfcDoor" and e["level"] == lev and e["room"] == r and e["host"] in ids for e in EL), f"{lev} {r} has no door"
            x, seen = r, set()
            while x not in OPENS[lev]: assert x not in seen, f"{lev} {r} is cut off from the corridor"; seen.add(x); x = CHECK["doors"][lev][x]
        for k_, g in OPENS[lev].items(): assert g.distance(CORRS[lev]) < .01, f"{lev} {k_} does not touch the corridor"
    foot = lambda e: unary_union([t for t in shapely.polygons(np.array(e["mesh"]["v"])[np.array(e["mesh"]["f"])][:, :, :2]) if t.area > 1e-6])
    if NE_TIP: assert CORRS["L0"].intersection(NE_TIP).area > .5 * NE_TIP.area, "the corridor does not reach into the glazed NE tip"
    low_ = unary_union([foot(e) for e in EL if e["level"] == "L0" and e["id"].startswith(("INT-L0-DADO", "INT-L0-SKIRT", "INT-L0-WALL"))])
    for k_, g in OPENS["L0"].items():
        if k_ != "Corridor": front_ = buf(CORRS["L0"], .015) & g; assert (free := max((p.length / 2 for p in polys(front_ - buf(low_, .01), .001)), default=0)) > .9, f"{k_}: opening to the corridor is blocked ({free:.2f} m free)"
    for k_ in BAYS:
        for lo, hi in (("L0", "L1"), ("L1", "L2")):
            a, b, l = (next(e for e in EL if e["id"] == f"INT-{lo}-STAIR-{k_}-{x}") for x in ("F1", "F2", "LAND"))
            za, zb = (np.array(e["mesh"]["v"])[:, 2] for e in (a, b)); zl = max(p[2] for p in l["mesh"]["v"]); rs = a["riser_m"]
            assert abs(za.min() - Z[lo]) < .002 and abs(za.max() + rs - zl) < .002 and abs(zb.max() + rs - Z[hi]) < .002 and .14 < a["riser_m"] <= .19, f"stair {k_} {lo}-{hi}"
    for a, b in zip(V1, V2): assert b.difference(buf(a, .001)).area < .01 and a.difference(buf(CORRS["L0"], .001)).area < .01, "voids do not nest"
    for a, b in zip(V2, SKYV): assert a.difference(buf(b, .01)).area < .01 and b.difference(buf(CORRS["L2"], .01)).area < .01, "skylight does not cover the void or leaves the corridor"
    for lev in ("L1", "L2"):
        for e in EL:
            if e["id"].startswith(f"INT-{lev}-SLAB") and "prism" in e: assert Polygon(e["prism"]["poly"]).intersection(unary_union(HOLES[lev])).area < .05, e["id"]
    F2 = {l: [] for l in LEVELS}                                         # plan of what a person at a door must not meet
    for e in EL:
        if e["ifc"] in ("IfcStairFlight", "IfcColumn", "IfcRailing", "IfcFurniture") and e["mesh"]["v"] and min(p[2] for p in e["mesh"]["v"]) < Z[e["level"]] + DOOR_H: F2[e["level"]].append((e["id"], foot(e)))
    bad = []
    for e in EL:
        if e["ifc"] == "IfcDoor" and "center" in e:
            lev = e["level"]; f = foot(e).minimum_rotated_rectangle; c = np.array(f.exterior.coords); a, b = c[1] - c[0], c[2] - c[1]; a, b = (a, b) if np.hypot(*a) > np.hypot(*b) else (b, a); a, b, m = a / np.hypot(*a), b / np.hypot(*b), np.array(e["center"])
            sweep_ = Polygon([m + x * a + y * b for x, y in ((-DOOR_W / 2, -DOOR_W - PART / 2), (DOOR_W / 2, -DOOR_W - PART / 2), (DOOR_W / 2, DOOR_W + PART / 2), (-DOOR_W / 2, DOOR_W + PART / 2))])      # leaf swing to either side
            for n_, g in [*F2[lev], *((f"hole {i}", h) for i, h in enumerate(HOLES[lev]))]:
                if g.intersection(sweep_).area > .01: bad.append((e["id"], n_))
            if sweep_.difference(INN[lev]).area > .01: bad.append((e["id"], "facade"))
    assert not bad, f"door swing blocked: {bad}"
    for lev in ("L1", "L2"):                                             # every floor edge at a hole has a balustrade, a wall, the facade or a flight
        prev = LEVELS[LEVELS.index(lev) - 1]
        ok = unary_union([buf(foot(e), .16) for e in EL if (e["level"] == lev and e["ifc"] in ("IfcWall", "IfcRailing", "IfcStairFlight")) or (e["level"] == prev and e["ifc"] == "IfcStairFlight")] + [buf(INN[lev].exterior, .2)])
        for i, h in enumerate(HOLES[lev]):
            open_ = [g for g in getattr(h.exterior.difference(ok), "geoms", [h.exterior.difference(ok)]) if g.length > .15]
            assert not open_, f"{lev} hole {i}: unguarded edge {[(round(g.length, 2), [round(c, 1) for c in g.centroid.coords[0]]) for g in open_]}"
    return sorted(set(FIBAA) - {n_ for r in ROOMS.values() for n_ in r})

unplaced = selfcheck()
sp = [e for e in EL if e["ifc"] == "IfcSpace"]; r1 = lambda x: round(float(x), 1); rooms = [e for e in sp if e.get("published_net_area_m2")]
tot = lambda f: r1(sum(e["net_area_m2"] for e in sp if f(e)))
SUM = {lev: dict(corridor_m2=tot(lambda e: e["level"] == lev and e["name"] == "Corridor"), stairs_m2=tot(lambda e: e["level"] == lev and e["name"].startswith("Stair")), other_open_m2=tot(lambda e: e["level"] == lev and e["name"] in ("Lobby", "Seating", "Seating ledge", "Recess", "Lift")),
                 listed_rooms=sum(e["level"] == lev for e in rooms), listed_model_m2=r1(sum(e["net_area_m2"] for e in rooms if e["level"] == lev)), listed_published_m2=r1(sum(e["published_net_area_m2"] for e in rooms if e["level"] == lev)),
                 unlisted_conditioned_m2=tot(lambda e: e["level"] == lev and e["conditioned"] and not e.get("published_net_area_m2")), max_abs_residual_m2=max(abs(e["residual_m2"]) for e in rooms if e["level"] == lev)) for lev in LEVELS}
warn = []
if (V4 / "exterior.json").stat().st_mtime < (V4 / "footprint.json").stat().st_mtime: warn.append("exterior.json is older than footprint.json: rerun this script after the exterior")
if SKY and not any("height" in k_ for k_ in SKY): warn.append(f"exterior meta.for_interior.skylight has no height, 0.30 m used; keys {list(SKY)}")
if Z["L0"] + H_ROOM > SOFFIT["L0"]: warn.append(f"levels.json leaves {SOFFIT['L0'] - Z['L0']:.2f} m under the L1 slab, less than the scanned classroom height {H_ROOM:.2f} m")
META = dict(discipline="interior", frame=FP["frame"], levels_version=LV.get("version"), ffl=LV["ffl"], roof_slab_top=LV["roof_slab_top"], clear_height_room_m=H_ROOM, clear_height_corridor_m=H_CORR, corridor_scan_area_m2=r1(CORR_SCAN.area), corridor_trace_outside_exterior_walls_m2=[dict(m2=round(g.area, 2), at=[r1(c) for c in g.centroid.coords[0]]) for g in polys(PORCH_LEFT, .05)], stair_SE1_in_exterior_bay_m2=r1(SE1_CLASH), corridor_added_m2=r1((CORRS["L0"] - CORR_SCAN).area),
            summary=SUM, not_placed=unplaced, warnings=warn, for_exterior=dict(note="roof slab must be open at roof_openings; l0_inner_outline = inner face of the ground-floor external wall; indoor outline taken from exterior.json walls",
            roof_openings=[R3(big(buf(v, .12) & INN["L2"]).exterior) for v in SKYV], l0_inner_outline=R3(INN["L0"].exterior)),
            ne_tip_from_exterior=bool(NE_TIP), skylight=dict(kerb_height_m=KERB, from_exterior=SKY or None), stairs={f"{e['stair']} {e['connects'][0]}-{e['connects'][1]}": dict(risers=e["risers"], lower=e["n_risers"], riser_m=e["riser_m"], going_m=e["going_m"]) for e in EL if e["id"].endswith("-F1")}, scanned_classroom=dict(width_m=round(W_ROOM, 2), depth_m=round(D_ROOM, 2)), selfcheck="passed")
(V4 / "interior.json").write_text(json.dumps(dict(meta=META, elements=EL), separators=(",", ":")))
print(len(EL), "elements", json.dumps(SUM), "\nnot placed", unplaced, "| corridor added", META["corridor_added_m2"], "trace in porch", META["corridor_trace_outside_exterior_walls_m2"], "indoors", {k: r1(v.area) for k, v in INN.items()}, warn, "\n", META["stairs"])
for e in sorted(rooms, key=lambda e: e["name"]): print(e["name"], e["clear_width_m"], e["depth_m"], e["side_wall_angle_deg"], "|", e["net_area_m2"], e["published_net_area_m2"], e["residual_m2"], e["confidence"], "->", CHECK["doors"][e["level"]][e["name"]])
print("unlisted", {e["level"] + " " + e["name"]: e["net_area_m2"] for e in sp if not e.get("published_net_area_m2")})
if len(sys.argv) > 1:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    for lev in LEVELS:
        fig, a = plt.subplots(figsize=(17, 14)); a.plot(*OUT.exterior.xy, "k", lw=1)
        for name, g in {**OPENS[lev], "Lift": LIFT, **ROOMS[lev]}.items():
            a.fill(*g.exterior.xy, fc="#ddd" if name in OPENS[lev] else "#9cf" if name in FIBAA else "#fd9", ec="k", lw=.6); c = g.representative_point(); a.text(c.x, c.y, f"{name}\n{g.area:.0f}", ha="center", va="center", fontsize=8)
        for v in {"L0": V_GAP, "L1": V1, "L2": V2}[lev]: a.plot(*v.exterior.xy, "r", lw=1)
        for e in EL:
            if e["level"] == lev and e["ifc"] in ("IfcStairFlight", "IfcColumn", "IfcDoor", "IfcFurniture"): v = np.array(e["mesh"]["v"]); a.plot(v[:, 0], v[:, 1], "." if e["ifc"] == "IfcDoor" else "-", ms=3, lw=.4, c={"IfcDoor": "m", "IfcColumn": "b"}.get(e["ifc"], "g"))
        a.set_aspect("equal"); a.set_title(lev); fig.tight_layout(); fig.savefig(sys.argv[1].replace(".png", f"_{lev}.png"), dpi=75)
