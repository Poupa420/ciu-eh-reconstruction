#!/usr/bin/env python3
"""V4 exterior envelope of the CIU EH building -> data/processed/v4/exterior.json

    .venv/bin/python scripts/v4/exterior.py             build + self-check
    .venv/bin/python scripts/v4/exterior.py --photo     photo-1 camera match and residuals (read-only report)

Inputs (plain, rerun picks up changes): levels.json, footprint.json (v4_adopted.outline), scan_metrology.json (windows),
tour_registration.json (stair SE1 = end of the SE bay), interior.json (roof openings, if the file exists).
Window heights are scan heights above FFL.  All other facade heights below are PHOTO heights: metres above SW grade in the photo-1 solve (scale = SW end width of
the adopted outline).  zm() maps them piecewise-linearly onto levels.json, so a level decision is only a rerun.
Local wall frame: s = distance along an outline edge (CCW, so s runs left to right seen from outside),
o = offset outwards, z = up.
"""
import json, math, pathlib, random, sys
from collections import Counter
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

P = pathlib.Path(__file__).resolve().parents[2]
D = P / "data/processed/v4"
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LV = json.loads(pathlib.Path(arg("--levels", D / "levels.json")).read_text())
OUT = pathlib.Path(arg("--out", D / "exterior.json"))
FP = json.loads((D / "footprint.json").read_text())["v4_adopted"]; RING = np.array(FP["outline"], float); VU = [v["uncertainty_m"] for v in FP["vertices"]]
F = [LV["ffl"]["L0"], LV["ffl"]["L1"], LV["ffl"]["L2"], LV["roof_slab_top"]]
PAR = LV["parapet_top"]
SM = {m["id"]: m["value_m"] for m in json.loads((D / "scan_metrology.json").read_text())["measurements"]}
sc = lambda k: (SM[k + "_A"] + SM[k + "_B"]) / 2            # mean of the two scanned classrooms
SILL, TR0, TR1, HEAD = (sc(k) for k in ("win_sill", "win_transom_bottom", "win_transom_top", "win_head"))   # above FFL
SIDE, MID = sc("pane_lower_side"), sc("pane_lower_middle")
GAP = .11                                             # dark line between glazing head and ledge soffit, photo 1
# photo heights that correspond to the levels: grade, porch floor and coping are read; L1, L2 and roof slab are set so that
# the three ledge soffits (4.52, 8.66, 12.72) fall GAP above the scanned glazing head of the storey below
KNOTS = [0, .51]
for _k, _z in enumerate((4.52, 8.66, 12.72)):
    KNOTS.append(KNOTS[-1] + (_z - KNOTS[-1]) * (F[_k + 1] - F[_k]) / (HEAD + GAP))
KNOTS.append(13.95)
zm = lambda z: float(np.interp(z, KNOTS, [0, *F, PAR]))
WT = .32                                             # external wall, team measurement
SRC = {"ph1": "CIU-PHOTOS", "sdg": "CIU-SDG7", "arena": "CIU-TOUR360", "s12": "CIU-TOUR360", "aer": "COMMONS", "fp": "OSM-EH", "lv": "SCAN-B", "tour": "TOUR-WALK"}

# --- measured in photo 1 (photo heights) ----------------------------------------------------------------------
TIERS = {l: dict(sill=F[k] + SILL, shelf=(F[k] + TR0, F[k] + TR1), head=F[k] + HEAD, sill_ledge=(F[k] + SILL - .15, F[k] + SILL))
         for k, l in enumerate(("L0", "L1", "L2"))}   # model heights
SLAB_LEDGE = {"L1": (4.52, 4.76, .95), "L2": (8.66, 8.96, .91)}
EAVE = (12.72, 13.17, .78)
SHELF_P, SILL_P, L0_SHELF_P = .87, .49, .50          # projections, m
PANE = SIDE + MID / 2                                # upper pane = half a room bay (side + middle + side lower panes), m
FO = round(max(0., SM["win_depth_A"] - .32), 2)       # frame inner face offset: sill depth = wall thickness, so the frame hangs on the outer face
LAP = .04
NW_SHELF_P, NW_SILL_P, NW_EAVE_P = .15, .10, .35     # estimated: thin lines only in the NW images
PORCH_S, PORCH_D, PORCH_W = 24.65, 5.2, 20.7          # SW station where the porch opening starts; depth along the SE edge; station of its left wall
UNDER_D, LOG_W, LOG_D = 6.0, 5.0, 3.0                # NE undercroft depth on the NW side, loggia width/depth
ROOF_STEPS = [((17.5, -3.0), (-.8, 7.9)), ((-15.0, -30.4), (-33.8, -17.9)), ((-27.0, -37.8), (-39.2, -30.0))]   # riser lines, SE -> NW, +-4 m
STEP_H = .30                                         # estimated: risers read 0.2-0.4 m in the Arena view
SCREEN_H = SM["ceil_hall_B"]                         # SW entrance screen: up to the scanned hall ceiling
BAY_D = 2.5                                          # recessed SE entrance bay (edges 4+5)
CL0, CL1 = -.40, .10                                 # SW cladding zone (back, front)
REG = json.loads((D / "tour_registration.json").read_text()); TOUR = REG["polygons_local"]
tpx = lambda x, y: np.array(REG["affine_px_to_local"]["origin"]) + x * np.array(REG["affine_px_to_local"]["dx"]) + y * np.array(REG["affine_px_to_local"]["dy"])
TIP_A, TIP, TIP_B = tpx(590.8, 126.7), tpx(581.7, 100.0), tpx(616.7, 130.0)   # glazed corridor tip in the tour plan: NW start, point, SE start
SE, NW = range(1, 9), range(10, 13)
rng, blind = random.Random(4), random.Random(7)


class Line:
    """Plan edge a->b; outward normal to the right.  Ends s=0 / s=L can be mitred against neighbour lines."""
    def __init__(s, a, b):
        s.a, s.b = np.array(a, float), np.array(b, float)
        s.L = float(np.hypot(*(s.b - s.a))); s.u = (s.b - s.a) / s.L; s.n = np.array([s.u[1], -s.u[0]])

    def cut(s, o, other, oo):
        """station on this line (offset o) where it meets `other` at offset oo"""
        M = np.array([s.u, -other.u]).T
        return float(np.linalg.solve(M, other.a + other.n * oo - s.a - s.n * o)[0])


E = [Line(RING[i], RING[(i + 1) % len(RING)]) for i in range(len(RING))]
STAIR = Line(TOUR["stair_SE1"][3], TOUR["stair_SE1"][2])  # SW wall of stair SE1, running towards the facade; its normal points into the bay
BAY_E = E[5].cut(0, STAIR, 0)                         # station on edge 5 where the bay ends
UNDER_SE = -float((TIP_B - E[9].a) @ E[9].n)          # undercroft depth on the SE side, where the tour plan shows the wall further back
prev_, next_ = (lambda i: E[i - 1]), (lambda i: E[(i + 1) % len(E)])


def ends(i, e0="mitre", e1="mitre"):
    """end treatment for edge i: 'mitre' or a fixed neighbour offset"""
    f = lambda e, nb: (lambda o: (nb, o if e == "mitre" else e))
    return f(e0, prev_(i)), f(e1, next_(i))


def station(ln, s, o, en):
    # tolerance above the 1e-6 rounding in panel()
    if en and abs(s) < 1e-5: return ln.cut(o, *en[0](o))
    if en and abs(s - ln.L) < 1e-5: return ln.cut(o, *en[1](o))
    return s


def panel(ln, poly, o0, o1, en=None, warp=None):
    """Extrude an elevation polygon (s, z), holes allowed, from offset o0 to o1.  Closed, outward, index-welded."""
    V, T = [], []
    polys = [g for g in getattr(poly, "geoms", [poly]) if g.geom_type == "Polygon" and g.area > 1e-6]
    for pg in polys:
        pg = orient(shapely.set_precision(pg, 1e-6), 1.0); rings = [list(r.coords)[:-1] for r in (pg.exterior, *pg.interiors)]
        key, n0 = {}, len(V)
        for r in rings:
            for p in r: key.setdefault((round(p[0], 6), round(p[1], 6)), len(key))
        m = len(key)
        for o in (o0, o1):
            for sx, z in key:
                q, w, h = station(ln, sx, o, en), o, z
                if warp: w, h = warp(o, z)
                x = ln.a + ln.u * q + ln.n * w; V.append([float(x[0]), float(x[1]), float(h)])
        k = lambda p: key[(round(p[0], 6), round(p[1], 6))]
        for t in shapely.constrained_delaunay_triangles(pg).geoms:
            a, b, c = (k(p) for p in orient(t, 1.0).exterior.coords[:3])
            T += [[n0 + m + a, n0 + m + b, n0 + m + c], [n0 + c, n0 + b, n0 + a]]    # front face looks along +n
        for r in rings:
            for p, q in zip(r, r[1:] + r[:1]):
                a, b = k(p), k(q); T += [[n0 + a, n0 + b, n0 + m + b], [n0 + a, n0 + m + b, n0 + m + a]]
    return {"v": [[round(c, 4) for c in v] for v in V], "f": T}


def slab(poly, z0, z1):
    """horizontal plate from a plan polygon (holes allowed)"""
    V, T = [], []
    for pg in getattr(poly, "geoms", [poly]):
        pg = orient(shapely.set_precision(pg, 1e-4), 1.0); rings = [list(r.coords)[:-1] for r in (pg.exterior, *pg.interiors)]
        key, n0 = {}, len(V)
        for r in rings:
            for p in r: key.setdefault((round(p[0], 4), round(p[1], 4)), len(key))
        m = len(key); V += [[*p, round(z0, 4)] for p in key] + [[*p, round(z1, 4)] for p in key]
        k = lambda p: key[(round(p[0], 4), round(p[1], 4))]
        for t in shapely.constrained_delaunay_triangles(pg).geoms:
            a, b, c = (k(p) for p in orient(t, 1.0).exterior.coords[:3])
            T += [[n0 + m + a, n0 + m + b, n0 + m + c], [n0 + c, n0 + b, n0 + a]]
        for r in rings:
            for p, q in zip(r, r[1:] + r[:1]):
                a, b = k(p), k(q); T += [[n0 + a, n0 + b, n0 + m + b], [n0 + a, n0 + m + b, n0 + m + a]]
    return {"v": V, "f": T}


def merge(*ms):
    v, f = [], []
    for m in ms: f += [[i + len(v) for i in t] for t in m["f"]]; v += m["v"]
    return {"v": v, "f": f}


ELS, FAC, NE_TIP = [], [], []
_int = D / "interior.json"
ROOF_HOLES = [Polygon(p).buffer(0) for p in json.loads(_int.read_text())["meta"].get("for_exterior", {}).get("roof_openings", [])] if _int.exists() else []


def add(id, ifc, level, role, material, conf, src, method, unc, mesh, **kw):
    if not mesh["f"]: return
    if level != "EXT":            # stated value = absolute plan uncertainty: outline vertices of the (nearest) edge combined with the local reading
        c = shapely.Point(np.array(mesh["v"])[:, :2].mean(0)); i = kw.get("facade_edge", min(range(len(E)), key=lambda i: c.distance(shapely.LineString([E[i].a, E[i].b]))))
        method += f"; +-{unc} m relative to the outline"; unc = round(math.hypot(unc, max(VU[i], VU[(i + 1) % len(VU)])), 1)
    ELS.append(dict(id="EX-" + id, ifc=ifc, predefined=kw.pop("predefined", None), level=level, role=role, material=material,
                    confidence=conf, sources=list(dict.fromkeys(SRC[s] for s in src.split())), method=method, uncertainty_m=unc, **kw, mesh=mesh))


def rect_panel(id, ifc, level, role, mat, conf, src, method, unc, ln, s0, s1, z0, z1, o0, o1, en=None, **kw):
    q = [ln.a + ln.u * station(ln, s, o, en) + ln.n * o for s, o in ((s0, o0), (s0, o1), (s1, o1), (s1, o0))]
    kw["prism"] = {"poly": [[round(float(c), 4) for c in p] for p in q], "z0": round(z0, 4), "z1": round(z1, 4)}
    add(id, ifc, level, role, mat, conf, src, method, unc, panel(ln, box(s0, z0, s1, z1), o0, o1, en), **kw)


# --- windows --------------------------------------------------------------------------------------------------
def modules(i, level, L):
    """upper and lower pane widths. Two upper panes sit over three sashes (side, middle, side: scan); photo 1 shows one of the
    two upper panes split in half on SE edge 1 at L0 and L1, and unsplit panes at L2"""
    n = max(1, round(L / PANE)); w = L / n; up, low = [], []
    for k in range(n):
        split = level != "L2" and k % 2 == (0 if i == 1 else 1)
        up += [w / 2, w / 2] if split else [w]
    for k in range(n // 2): low += [w * SIDE / PANE, w * MID / PANE, w * SIDE / PANE]
    return up, low + [w / 2, w / 2] * (n % 2)


def ribbon(i, level, s0, s1, en, host, conf, open_share, src):
    """two-tier ribbon: fixed upper panes over top-hung sashes; returns the metadata row"""
    ln, t, tag = E[i], TIERS[level], f"{level}-E{i:02d}-{s0:.0f}"
    z0, (za, zb), z1 = t["sill"], t["shelf"], t["head"]; fr = .05
    up, lw = modules(i, level, s1 - s0)
    cells, low, s = [], [], s0
    for w in up: cells.append(box(s + fr / 2 + (s == s0) * fr / 2, zb, s + w - fr / 2, z1 - fr)); s += w
    s = s0
    for w in lw: low.append(box(s + fr / 2, z0 + fr, s + w - fr / 2, za - fr / 2)); s += w
    kw = dict(host="EX-" + host, facade_edge=i); fm = "alu_dark" if i in SE else "alu_frame"
    frame = box(s0 - LAP * (s0 > 0), z0, s1 + LAP * (s1 < ln.L), z1 + LAP).difference(unary_union(cells + low))
    add(f"FRAME-{tag}", "IfcWindow", level, "envelope", fm, conf, src, "fixed ribbon frame: jambs, mullions, transom", .15,
        panel(ln, frame, FO, FO + .10, en), part="frame", **kw)
    add(f"GLZ-{tag}", "IfcWindow", level, "glazing", "glass_clear", conf, src, "fixed upper-tier panes; module from the scanned rooms (ground storey), rhythm from photo 1", .15,
        merge(*(panel(ln, c, FO + .04, FO + .06, en) for c in cells)), part="fixed_panes", panes=len(cells), **kw)
    bl = [box(c.bounds[0], c.bounds[3] - (c.bounds[3] - c.bounds[1]) * blind.choice((.5, .8, 1, 1)), c.bounds[2], c.bounds[3]).buffer(-.01, join_style="mitre") for c in cells if blind.random() < .5]
    if bl: add(f"BLIND-{tag}", "IfcCovering", level, "finish", "blind_white", "ILLUSTRATIVE", src, "pale blinds behind part of the upper panes; that many are drawn is seen, which ones is illustrative", .5,
               merge(*(panel(ln, c, FO - .06, FO - .05, en) for c in bl)), predefined="NOTDEFINED", facade_edge=i, blinds=len(bl))
    n_open = 0
    for k, c in enumerate(low):
        a0, b0, a1, b1 = c.bounds
        op = (i == 1 and level == "L1" and k in (0, 2, 3)) or rng.random() < open_share
        th = math.radians(rng.choice((24, 30, 35))) if op else 0; n_open += op
        oh, zh = FO + .09, b1
        warp = (lambda o, z: (oh + (o - oh) * math.cos(th) - (z - zh) * math.sin(th), zh + (o - oh) * math.sin(th) + (z - zh) * math.cos(th))) if op else None
        g = .004; glass = box(a0 + .045, b0 + .045, a1 - .045, b1 - .045)
        meshes = [panel(ln, box(a0 + g, b0 + g, a1 - g, b1).difference(glass), FO + .02, oh, None, warp)]
        if op:   # stay arms: jamb foot -> sash stile, both sides
            for x in (a0 + .012, a1 - .024):
                p = warp(oh, b0 + .35 * (b1 - b0)); q = (oh + .01, b0 + .12 * (b1 - b0))
                w = np.array([p[0] - q[0], p[1] - q[1]]); w = w / np.hypot(*w); nn = np.array([-w[1], w[0]]) * .008
                sec = [(q[0] + nn[0], q[1] + nn[1]), (q[0] - nn[0], q[1] - nn[1]), (p[0] - nn[0], p[1] - nn[1]), (p[0] + nn[0], p[1] + nn[1])]
                meshes.append(section(ln, sec, x, x + .012))
        cf = "ILLUSTRATIVE" if op else conf
        note = f"top-hung outward sash; {'open %d deg, opening pattern illustrative' % round(math.degrees(th)) if op else 'closed'}"
        sid = f"SASH-{tag}-{k:02d}"
        add(sid, "IfcWindow", level, "glazing", "glass_clear", cf, src, note, .15, panel(ln, glass, FO + .04, FO + .06, None, warp),
            part="sash_glass", operation="TOPHUNG", open_deg=round(math.degrees(th)), **kw)
        add(sid + "-F", "IfcWindow", level, "envelope", fm, cf, src, note, .15, merge(*meshes), part="sash_frame",
            operation="TOPHUNG", open_deg=round(math.degrees(th)), **kw)
    glass = sum(c.area for c in cells) + sum((c.bounds[2] - c.bounds[0] - .09) * (c.bounds[3] - c.bounds[1] - .09) for c in low)
    return dict(level=level, s0=round(s0, 2), s1=round(s1, 2), sill=round(z0, 3), transom=round(za, 3), head=round(z1, 3),
                opening_area_m2=round((s1 - s0) * (z1 - z0), 2), glass_area_m2=round(glass, 2), sashes=len(low), sashes_open_illustrative=n_open)


def section(ln, sec, s0, s1):
    """extrude an (o, z) section along s"""
    sec = list(orient(Polygon(sec), 1.0).exterior.coords)[:-1]; m = len(sec); V = []
    for s in (s0, s1):
        for o, z in sec: x = ln.a + ln.u * s + ln.n * o; V.append([round(float(x[0]), 4), round(float(x[1]), 4), round(float(z), 4)])
    f = [[0, a + 1, a] for a in range(1, m - 1)] + [[m, m + a, m + a + 1] for a in range(1, m - 1)]
    for a in range(m): b = (a + 1) % m; f += [[a, b, m + b], [a, m + b, m + a]]
    M = {"v": V, "f": f}
    return M if volume(M) > 0 else {"v": V, "f": [t[::-1] for t in f]}


def volume(m):
    v, f = np.array(m["v"]), np.array(m["f"]); v = v - v.mean(0)
    return float(np.einsum("ij,ij->i", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() / 6)


# --- build ----------------------------------------------------------------------------------------------------
def build():
    ne, e8, e10 = E[9], E[8], E[10]
    u8, u10 = e8.cut(0, ne, -UNDER_SE), e10.cut(0, ne, -UNDER_D)      # undercroft limits on the SE / NW edges
    l10 = e10.cut(0, ne, -LOG_D)
    Zs = {"L0": (0, F[1]), "L1": (F[1], F[2]), "L2": (F[2], F[3])}
    beam = zm(3.84)
    # long facades ---------------------------------------------------------------------------------------------
    for i in [*SE, *NW]:
        ln, se = E[i], i in SE
        en = ends(i, CL0 if i == 1 else "mitre", CL0 if i == 12 else "mitre")
        slo = ends(i, CL0 if i == 1 else 0 if i == 10 else "mitre", CL1 if i == 12 else 0 if i == 8 else "mitre")
        led = ends(i, CL1 if i == 1 else 0 if i == 10 else "mitre", CL1 if i == 12 else 0 if i == 8 else "mitre")
        az = math.degrees(math.atan2(*ln.n)) % 360
        row = dict(id=f"E{i:02d}", facade="SE" if se else "NW", azimuth_grid_deg=round(az, 1), length_m=round(ln.L, 2), ribbons=[], shading=[], open_zones=[])
        conf = "IMAGE-DERIVED"; src = "ph1 sdg" if i in (1, 2) else "s12 aer" if se else "arena sdg"
        for lv in ("L0", "L1", "L2"):
            t = TIERS[lv]; a, b = Zs[lv]; host = f"WALL-{lv}-E{i:02d}"; head, sill = t["head"], t["sill"]
            wall, runs = box(0, a, ln.L, b), [(0, ln.L)]
            if i == 1: runs = [(PORCH_D + .3, ln.L)] if lv == "L0" else [(.25, ln.L)]
            if i == 12: runs = [(0, ln.L - .45)]
            if i == 8: runs = [(0, u8 - .3)] if lv == "L0" else [(0, ln.L - .45)]
            if i == 10: runs = [(u10 + .3, ln.L - 7.0)] if lv == "L0" else [(l10 + .3, ln.L)]
            if lv == "L0":
                if i == 1: wall = wall.difference(box(-1, -1, PORCH_D, zm(4.52))); row["open_zones"].append("L0 corner porch")
                if i in (4, 5): 
                    sb = ln.L if i == 4 else BAY_E; wall = wall.difference(box(-1, -1, sb + (i == 4), zm(4.52)))
                    runs = [] if i == 4 else [(sb + .3, ln.L)]; row["open_zones"].append("L0 recessed entrance bay")
                if i == 8: wall = wall.difference(box(u8, -1, ln.L + 1, beam)); row["open_zones"].append("L0 undercroft")
                if i == 10: wall = wall.difference(box(-1, -1, u10, beam)); row["open_zones"] += ["L0 undercroft", "L0 last 7 m solid"]
                if i == 11: runs = [(16.0, ln.L)]; row["open_zones"].append("L0 first 16 m solid")
                if i == 3: runs = [(0, ln.L - .3)]
                if i == 6: runs = [(0, ln.L)]
            elif i == 10:
                wall = wall.difference(box(-1, a + 1.1, l10, head)); row["open_zones"].append(f"{lv} loggia")
            for s0, s1 in runs: wall = wall.difference(box(s0 - (s0 == 0), sill, s1 + (s1 == ln.L), head))
            add(host, "IfcWall", lv, "envelope", "white_render", "IMAGE-DERIVED", src + " fp lv",
                "external wall 0.32 m with real openings; heights photo 1 mapped to levels.json", .3, panel(ln, wall, -WT, 0, en), facade_edge=i, thickness_m=WT)
            for s0, s1 in runs:
                cf = conf if i in (1, 2) or lv != "L0" or i in (6, 11, 12) else "INFERRED"
                row["ribbons"].append(ribbon(i, lv, s0, s1, en, host, cf, (.32 if se else .10), src))
                sh = [("SHELF", "grey_shelf_metal", t["shelf"], (L0_SHELF_P if lv == "L0" else SHELF_P) if se else NW_SHELF_P),
                      ("SILL", "white_shelf_concrete", t["sill_ledge"], SILL_P if se else NW_SILL_P)]
                for nm, mat, (za, zb), p in sh:
                    q0 = 0 if (i == 1 and lv != "L0") else s0
                    q1 = ln.L if s1 > ln.L - .5 else s1
                    rect_panel(f"{nm}-{lv}-E{i:02d}-{s0:.0f}", "IfcShadingDevice", lv, "shading", mat, conf if se else "INFERRED", src,
                               "opaque projecting shelf at the transom" if nm == "SHELF" else "opaque sill ledge under the lower tier", .15 if i in (1, 2) else .25,
                               ln, q0, q1, za, zb, FO + .10 if nm == "SHELF" else 0, p, slo if q0 == 0 or q1 == ln.L else None, facade_edge=i, projection_m=p)
                    row["shading"].append(dict(level=lv, kind=nm.lower(), projection_m=p, z0=round(za, 3), z1=round(zb, 3)))
        for lv, (za, zb, p) in SLAB_LEDGE.items():
            if not se:
                if lv == "L1":
                    q0 = l10 if i == 10 else 0
                    rect_panel(f"LEDGE-L1-E{i:02d}", "IfcShadingDevice", lv, "shading", "white_shelf_concrete", "IMAGE-DERIVED", "sdg", "thin projecting line at the foot of the first-floor spandrel; projection estimated", .25,
                               ln, q0, ln.L, zm(za), zm(za) + .08, 0, .12, led, facade_edge=i, projection_m=.12)
                    row["shading"].append(dict(level=lv, kind="slab_edge", projection_m=.12, z0=round(zm(za), 3), z1=round(zm(za) + .08, 3)))
                continue
            rect_panel(f"LEDGE-{lv}-E{i:02d}", "IfcShadingDevice", lv, "shading", "white_shelf_concrete", conf, src, "opaque slab-edge ledge above the glazing below",
                       .15 if i in (1, 2) else .25, ln, 0, ln.L, zm(za), zm(zb), 0, p, led, facade_edge=i, projection_m=p)
            row["shading"].append(dict(level=lv, kind="slab_edge", projection_m=p, z0=round(zm(za), 3), z1=round(zm(zb), 3)))
        za, zb, p = EAVE if se else (EAVE[0], 13.95, NW_EAVE_P)
        rect_panel(f"EAVE-E{i:02d}", "IfcShadingDevice", "RF", "shading", "white_shelf_concrete", conf, src, "roof eave: white soffit and fascia", .2,
                   ln, 0, ln.L, zm(za), zm(zb), 0, p, led, facade_edge=i, projection_m=p)
        row["shading"].append(dict(level="RF", kind="eave", projection_m=p, z0=round(zm(za), 3), z1=round(zm(zb), 3)))
        top = zm(13.6) if se else PAR
        rect_panel(f"PARAPET-E{i:02d}", "IfcWall", "RF", "roof", "white_render", conf, src + " lv", "low roof parapet", .3, ln, 0, ln.L, F[3], top, -WT, 0, en,
                   predefined="PARAPET", facade_edge=i)
        FAC.append(row)

    sw_end(E[0], Zs); ne_end(ne, Zs, beam, u8, u10, l10); porch(); cheeks(); bay(Zs); roof(); site()


def grid_cut(poly, zs=(), ss=(), g=.012):
    """panel joints: remove thin strips so every cassette is its own closed body"""
    a, b, c, d = poly.bounds
    return poly.difference(unary_union([box(a - 1, z - g, c + 1, z + g) for z in zs] + [box(s - g, b - 1, s + g, d + 1) for s in ss]))


def zpoly(pts): return Polygon([(s, zm(z)) for s, z in pts])


def sw_end(ln, Zs):
    en, L = ends(0, -WT, -WT), ln.L
    cen = ends(0, 0, 0)
    # L0: one dark strip outside, but from inside four openings with solid wall between them (tour; stations +-0.7 m)
    strip = zpoly([(3.84, 2.90), (7.38, 2.90), (7.38, 1.90), (19.31, 1.90), (19.31, 2.70), (9.88, 2.70), (9.88, 4.50), (3.84, 4.50)])
    part = lambda a, b: strip.intersection(box(a, 0, b, 9))
    W = {"L0": [("STAIR", part(3.84, 4.9), -.10, 0.), ("HALL", part(6.5, 9.88), -.10, 0.), ("LONG", part(12.1, 15.5), -.10, 0.), ("SHORT", part(16.8, 19.31), -.10, 0.)],
         "L1": [("WIDE", box(8.2, zm(7.22), 15.65, zm(8.72)), -.08, .02), ("LOW", box(11.9, zm(6.02), 16.5, zm(6.86)), -.55, -.45)],
         "L2": [("SLOT", box(3.3, zm(10.08), 12.3, zm(10.93)), -.55, -.45)]}
    row = dict(id="E00", facade="SW", azimuth_grid_deg=round(math.degrees(math.atan2(*ln.n)) % 360, 1), length_m=round(L, 2), ribbons=[],
               shading=[], open_zones=["L0 corner porch"])
    m = "stepped ribbon composition read on the wall plane in photo 1"
    for lv in Zs:
        a, b = Zs[lv]; wall = box(0, a, L, b)
        if lv == "L0": wall = wall.difference(box(PORCH_S, -1, L + 1, zm(3.84)))
        for nm, pg, o0, o1 in W[lv]: wall = wall.difference(pg)
        host = f"WALL-{lv}-E00"
        add(host, "IfcWall", lv, "envelope", "white_render", "IMAGE-DERIVED", "ph1 aer fp lv", "end wall; its outer face is the recessed white render field", .3,
            panel(ln, wall, CL0 - WT, CL0, en), facade_edge=0, thickness_m=WT)
        for nm, pg, o0, o1 in W[lv]:
            x0, y0, x1, y1 = pg.bounds; n = 2 if nm == "LOW" else 1          # undivided dark panes in photo 1; one thin mullion in LOW seen from inside
            inner = pg.buffer(-.05, join_style="mitre")
            cells = inner.difference(unary_union([box(x0 + k * (x1 - x0) / n - .02, y0, x0 + k * (x1 - x0) / n + .02, y1) for k in range(1, n)]))
            kw = dict(host="EX-" + host, facade_edge=0); src = "ph1 tour" if lv != "L2" else "ph1 aer"
            add(f"SWFR-{lv}-{nm}", "IfcWindow", lv, "envelope", "alu_dark", "IMAGE-DERIVED", src, m, .2, panel(ln, pg.difference(cells), o0, o1), part="frame", **kw)
            add(f"SWGL-{lv}-{nm}", "IfcWindow", lv, "glazing", "glass_clear", "IMAGE-DERIVED", src, m, .2,
                panel(ln, cells, o0 + .04, o0 + .06), part="fixed_panes", **kw)
            row["ribbons"].append(dict(level=lv, name=nm, s0=round(x0, 2), s1=round(x1, 2), sill=round(y0, 3), head=round(y1, 3),
                                       opening_area_m2=round(pg.area, 2), glass_area_m2=round(cells.area, 2), sashes=0))
    wins = unary_union([strip] + [w[1] for v in W.values() for w in v])
    add("SW-DARK-PANEL-L0", "IfcCovering", "L0", "envelope", "alu_dark", "INFERRED", "ph1 tour", "opaque dark panel: the strip reads dark over its whole length outside, but solid wall lies behind these parts", .7,
        panel(ln, strip.difference(unary_union([w[1] for w in W["L0"]])), -.10, 0), predefined="CLADDING", facade_edge=0)
    # one cladding face: long horizontal courses in the left zone, only the few faint vertical joints that photo 1 shows
    zones = {"BAND-L1": (box(0, zm(4.50), L, zm(6.01)), (26.27, 27.56)), "BAND-L2": (box(0, zm(8.75), L, zm(10.07)), (21.34, 27.61)), "BAND-RF": (box(0, zm(12.69), L, PAR + .05), ()),
             "LEFT-L2": (box(0, zm(10.07), 12.3, zm(12.69)), ()), "LEFT-L1": (box(0, zm(6.01), 16.5, zm(8.75)), ()), "LEFT-L0": (box(0, zm(.26), 10.2, zm(4.50)), ()),
             "FRAME-L0": (box(10.2, zm(.26), 20.2, zm(2.97)), ())}
    left = unary_union([box(-1, zm(z) - .015, w, zm(z) + .015) for z, w in ((12.69, 11.9), (10.94, 12.3), (10.07, 12.3), (8.75, 16.0), (7.21, 16.5), (6.01, 16.5), (4.50, 10.2), (2.90, 7.38), (1.90, 7.38))]
                       + [box(4.65, zm(7.23), 4.674, zm(8.73))])
    joints = left.intersection(unary_union([z_[0] for z_ in zones.values()])).difference(wins)
    for lv, z0, z1 in zip(("L0", "L1", "L2"), (-1, F[1], F[2]), (F[1], F[2], PAR + 1)):   # split by storey, or the joints stick up in the floor plans
        add(f"CLAD-SW-JOINTS-{lv}", "IfcCovering", lv, "envelope", "alu_dark", "IMAGE-DERIVED", "ph1", "dark horizontal joint lines between the cladding courses; width estimated", .2,
            panel(ln, joints.intersection(box(-1, z0, L + 1, z1)), CL0, CL1 - .02), predefined="CLADDING", facade_edge=0)
    for nm, (pg, ss) in zones.items():
        pg = grid_cut(pg.difference(wins).difference(left), (), ss)
        add(f"CLAD-SW-{nm}", "IfcCovering", nm[-2:], "envelope", "grey_metal_panel", "IMAGE-DERIVED", "ph1 aer",
            "smooth grey-blue metal courses; horizontal and faint vertical joints and the 0.5 m reveal depth read in photo 1", .2, panel(ln, pg, CL0, CL1, cen),
            predefined="CLADDING", facade_edge=0, panels=len(getattr(pg, "geoms", [pg])))
    rect_panel("PARAPET-E00", "IfcWall", "RF", "roof", "white_render", "IMAGE-DERIVED", "ph1 lv", "end-wall parapet behind the grey top band", .3, ln, 0, L, F[3], PAR,
               CL0 - WT, CL0, en, predefined="PARAPET", facade_edge=0)
    text(ln, "EDUCATION AND HUMANITIES CENTER", 19.27, 24.60, zm(7.44), .225, CL0)
    FAC.insert(0, row)


def text(ln, s, s0, s1, z, h, o):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    rings = [Polygon(p) for p in TextPath((0, 0), s, size=1, prop=FontProperties(family="DejaVu Sans")).to_polygons() if len(p) > 3]
    g = Polygon()
    for r in sorted(rings, key=lambda r: -r.area): g = g.symmetric_difference(r.buffer(0))
    a, b, c, d = g.bounds
    g = shapely.affinity.affine_transform(g, [(s1 - s0) / (c - a), 0, 0, h / (d - b), s0 - a * (s1 - s0) / (c - a), z - b * h / (d - b)]).simplify(.002)
    add("SIGN-SW-LETTERS", "IfcBuildingElementProxy", "L1", "finish", "lettering_black", "IMAGE-DERIVED", "ph1", "wording, position and length from photo 1; typeface approximate", .3,
        panel(ln, g, o, o + .04), facade_edge=0, text=s)


def door(id, ln, s0, s1, z0, z1, o0, o1, host, conf, src, method, glazed=False, leaves=1, level="L0", mat="alu_frame"):
    pg = box(s0, z0, s1, z1); fr = .06; w = (s1 - s0 - 2 * fr) / leaves
    lv = [box(s0 + fr + k * w + .004, z0 + .005, s0 + fr + (k + 1) * w - .004, z1 - fr - .004) for k in range(leaves)]
    kw = dict(host="EX-" + host)
    add(id + "-FRAME", "IfcDoor", level, "envelope", mat, conf, src, method, .3, panel(ln, pg.difference(box(s0 + fr, z0 - 1, s1 - fr, z1 - fr)), o0, o1), part="frame", **kw)
    mid = (o0 + o1) / 2
    if glazed:
        g = [l.buffer(-.09, join_style="mitre") for l in lv]
        add(id + "-GLASS", "IfcDoor", level, "glazing", "glass_clear", conf, src, method, .3, merge(*(panel(ln, x, mid - .01, mid + .01) for x in g)), part="leaf_glass", **kw)
        lv = [l.difference(x) for l, x in zip(lv, g)]
    add(id + "-LEAF", "IfcDoor", level, "opening", mat, conf, src, method + ("" if glazed else "; dark leaf"), .3, merge(*(panel(ln, l, mid - .025, mid + .025) for l in lv)), part="leaf", **kw)


def ne_end(ln, Zs, beam, u8, u10, l10):
    en, L = ends(9), ln.L
    row = dict(id="E09", facade="NE", azimuth_grid_deg=round(math.degrees(math.atan2(*ln.n)) % 360, 1), length_m=round(L, 2), ribbons=[], shading=[],
               open_zones=["L0 undercroft", "L1 loggia", "L2 loggia"])
    for lv in Zs:
        a, b = Zs[lv]; wall = box(0, a, L, b)
        if lv == "L0": wall = wall.difference(box(1.4, -1, 8.6, beam)).difference(box(9.61, -1, L - .45, beam))
        else: wall = wall.difference(box(L - LOG_W, a + 1.1, L + 1, TIERS[lv]["head"]))
        add(f"WALL-{lv}-E09", "IfcWall", lv, "envelope", "white_render", "IMAGE-DERIVED", "arena fp lv", "solid white end wall; piers, undercroft and loggia openings from the drone view", .4,
            panel(ln, wall, -WT, 0, en), facade_edge=9, thickness_m=WT)
    rect_panel("PARAPET-E09", "IfcWall", "RF", "roof", "white_render", "IMAGE-DERIVED", "arena lv", "end-wall parapet", .3, ln, 0, L, F[3], PAR, -WT, 0, en, predefined="PARAPET", facade_edge=9)
    # undercroft back wall in two parts, parallel to the end wall, with the glazed corridor tip between them
    a = E[8].a + E[8].u * E[8].cut(-WT, ln, -UNDER_SE) - E[8].n * WT; c = E[10].a + E[10].u * E[10].cut(-WT, ln, -UNDER_D) - E[10].n * WT
    A = TIP_A - ln.n * float((TIP_A - ln.a) @ ln.n + UNDER_D); B, zc = TIP_B, F[1] - .36
    for nm, w in (("SE", Line(a, B)), ("NW", Line(A, c))):
        rect_panel(f"WALL-L0-UNDERCROFT-{nm}", "IfcWall", "L0", "envelope", "white_render", "INFERRED", "tour arena fp", "undercroft back wall beside the glazed corridor tip; line from the registered tour plan", .8,
                   w, 0, w.L, 0, zc, -WT, 0, thickness_m=WT)
    note = "V-shaped full-height glazed corridor tip, white frames; seen from inside in the tour, plan from the registered tour plan"
    R, Lf, cut, fr = Line(B, TIP), Line(TIP, A), .42, .06
    for nm, w, s0, s1, dr in (("SE", R, 0, R.L - cut, 1.1), ("NW", Lf, cut, Lf.L, 0)):
        zt = F[0] + 2.2; q0 = s0 + dr; m = (s1 - q0) / 2; host = f"TIP-FRAME-{nm}"
        cells = [box(q0 + k * m + fr / 2, F[0] + fr, q0 + (k + 1) * m - fr / 2, zc - fr) for k in (0, 1)]
        if dr: cells.append(box(s0 + fr, zt + fr, q0 - fr / 2, zc - fr))
        hole = box(s0 + .02, F[0] - 1, q0 - fr / 2, zt) if dr else Polygon()
        rest = box(s0, F[0], s1, zc).difference(unary_union(cells + [hole]))
        add(host, "IfcCurtainWall", "L0", "envelope", "door_white", "IMAGE-DERIVED", "tour", note, .6, panel(w, rest, -.10, 0), part="frame")
        add(f"TIP-GLASS-{nm}", "IfcCurtainWall", "L0", "glazing", "glass_clear", "IMAGE-DERIVED", "tour", note, .6, merge(*(panel(w, x.buffer(-.004, join_style="mitre"), -.06, -.04) for x in cells)), part="fixed_panes", host="EX-" + host)
        if dr: door("DOOR-NE", w, s0 + .02, q0 - fr / 2, F[0], zt, -.08, -.02, host, "IMAGE-DERIVED", "tour", "glazed door with overlight in the corridor tip, opening onto the undercroft", True, 1, mat="door_white")
    post = shapely.MultiPoint([TIP, TIP - R.u * cut, TIP - R.u * cut - R.n * .1, TIP + Lf.u * cut, TIP + Lf.u * cut - Lf.n * .1]).convex_hull
    add("TIP-POST", "IfcColumn", "L0", "structure", "white_render", "IMAGE-DERIVED", "tour", "narrow white pier at the point of the corridor tip", .6, slab(post, F[0], zc))
    for k, (x, s) in enumerate(((E[8], u8 + (E[8].L - u8) / 2), (E[10], u10 / 2))):
        q = x.a + x.u * s - x.n * .2; add(f"COL-NE-{k}", "IfcColumn", "L0", "structure", "white_render", "IMAGE-DERIVED", "arena aer", "free-standing undercroft column; section estimated", .8,
                                         slab(shapely.geometry.Point(*q).buffer(.2, 6), F[0], beam))
    # loggias
    for lv in ("L1", "L2"):
        z0, head = F[int(lv[1])], TIERS[lv]["head"]
        q0 = ln.a + ln.u * (L - LOG_W) - ln.n * WT; q1 = ln.a + ln.u * (L - LOG_W) - ln.n * LOG_D
        side = Line(q1, q0)       # outward normal looks into the loggia
        if side.n @ ln.u < 0: side = Line(q0, q1)
        rect_panel(f"WALL-{lv}-LOGGIA-SIDE", "IfcWall", lv, "envelope", "white_render", "IMAGE-DERIVED", "arena", "loggia side wall", .5, side, 0, side.L, z0, head, -.2, 0)
        w = E[10].a + E[10].u * E[10].cut(-WT, ln, -LOG_D) - E[10].n * WT
        back = Line(q1 - ln.u * .2, w); wl = box(0, z0, back.L, head); d = (.7, 1.6, z0, z0 + 2.1)
        add(f"WALL-{lv}-LOGGIA-BACK", "IfcWall", lv, "envelope", "white_render", "IMAGE-DERIVED", "arena", "loggia back wall with one dark door at its left, as in the drone view; depth estimated", .8,
            panel(back, wl.difference(box(d[0], d[2], d[1], d[3])), -.25, 0), thickness_m=.25)
        door(f"DOOR-{lv}-LOGGIA", back, *d, -.18, -.08, f"WALL-{lv}-LOGGIA-BACK", "IMAGE-DERIVED", "arena", "loggia door", level=lv)
        lf = Polygon([tuple(v) for v in (q0, q1, w, E[10].a + E[10].u * E[10].cut(-WT, ln, -WT) - E[10].n * WT)])
        add(f"LOGGIA-FLOOR-{lv}", "IfcSlab", lv, "structure", "white_shelf_concrete", "INFERRED", "arena lv", "loggia floor slab; follows from the occupied loggia in the drone view, 0.30 m estimated", .5, slab(lf, z0 - .30, z0), predefined="FLOOR")
        lb = zm(SLAB_LEDGE[lv][0])
        rect_panel(f"LOGGIA-BOX-{lv}-NE", "IfcCovering", lv, "envelope", "white_render", "IMAGE-DERIVED", "arena", "protruding loggia balustrade box; projection estimated", .3, ln, L - LOG_W, L, lb, z0 + 1.1, 0, .3, en, predefined="CLADDING")
        rect_panel(f"LOGGIA-BOX-{lv}-NW", "IfcCovering", lv, "envelope", "white_render", "IMAGE-DERIVED", "arena", "protruding loggia balustrade box; projection estimated", .3, E[10], 0, l10, lb, z0 + 1.1, 0, .3, ends(10), predefined="CLADDING")
    rect_panel("SIGN-NE-STRIP", "IfcBuildingElementProxy", "L1", "finish", "lettering_black", "IMAGE-DERIVED", "arena", "dark lettering strip; text is not legible, so no wording is modelled", .4, ln, 2.0, 7.5, zm(4.55), zm(4.8), 0, .03)
    soffit = Polygon([tuple(p) for p in (a, E[8].a + E[8].u * E[8].cut(-WT, ln, -WT) - E[8].n * WT, E[10].a + E[10].u * E[10].cut(-WT, ln, -WT) - E[10].n * WT, c, A, TIP, B)])
    add("SOFFIT-NE", "IfcCovering", "L0", "finish", "ceiling_white", "ESTIMATED", "arena", "undercroft soffit lining", .4, slab(soffit, F[1] - .36, F[1] - .30), predefined="CEILING")
    add("PAVE-NE", "IfcSlab", "L0", "structure", "paving", "INFERRED", "arena tour", "undercroft floor, level with the corridor floor in the tour view", .4, slab(soffit, 0, F[0]), predefined="FLOOR")
    edge = lambda w, a, b: panel(w, box(a, 0, b, F[0]), -WT + .002, 0)
    add("PAVE-NE-EDGE", "IfcSlab", "L0", "structure", "paving", "INFERRED", "arena tour", "undercroft floor in the openings between the piers", .4,
        merge(edge(ln, 1.4, 8.6), edge(ln, 9.61, L - .45), edge(E[8], u8 + .01, u8 + .5), edge(E[8], u8 + 3.3, E[8].L - .35), edge(E[10], .35, u10 - .01)), predefined="FLOOR")
    w = E[8]; s0, s1 = u8 + .5, u8 + 3.3           # way down on the SE side, which the tip door faces
    for k, (o0, o1) in enumerate(((-WT + .002, 0), (0, .35), (.35, .7))):
        rect_panel(f"STEP-NE-{k}", "IfcSlab", "L0", "structure", "paving", "ESTIMATED", "tour", "way down from the undercroft floor; the tour shows nearly level ground, so these steps follow from the flat model site", .8,
                   w, s0, s1, 0, F[0] * (3 - k) / 3, o0, o1, predefined="FLOOR")
    NE_TIP.extend([[round(float(v), 3) for v in p] for p in (B, TIP, A)])
    FAC.append(row)


def porch():
    sw, e1 = E[0], E[1]; zf, zs = F[0], zm(4.52)
    pt = lambda s, d: sw.a + sw.u * s + e1.u * d          # skew frame: along the SW wall / along the SE edge
    x1 = sw.L
    side = Line(pt(PORCH_W, PORCH_D), pt(PORCH_W, 0) + e1.u * (WT - CL0) / abs(e1.u @ sw.n))
    if side.n @ sw.u < 0: side = Line(side.b, side.a)
    back = Line(pt(PORCH_W, PORCH_D), pt(x1, PORCH_D) - sw.u * WT / abs(sw.u @ e1.n))
    dl = (.12, side.L - .35) if np.hypot(*(side.b - pt(PORCH_W, PORCH_D))) < .1 else (.35, side.L - .12)    # screen: back-wall pier .. SW wall
    ztop = F[0] + SCREEN_H
    add("WALL-L0-PORCH-SIDE", "IfcWall", "L0", "envelope", "white_render", "IMAGE-DERIVED", "ph1 aer tour", "pier and lintel around the glazed entrance screen; station from the back-wall soffit line in photo 1 and the registered tour plan", .4,
        panel(side, box(0, zf - .15, side.L, zs).difference(box(dl[0], zf, dl[1], ztop)), -WT, 0), thickness_m=WT)
    door("DOOR-SW-PORCH", side, *dl, zf, ztop, -.24, -.14, "WALL-L0-PORCH-SIDE", "IMAGE-DERIVED", "tour ph1", "white-framed folding glazed screen, about 6 leaves, seen from inside in the tour; photo 1 shows its far end as a dark opening; leaf width estimated, drawn closed", True, 6, mat="door_white")
    rect_panel("WALL-L0-PORCH-BACK", "IfcWall", "L0", "envelope", "white_render", "IMAGE-DERIVED", "ph1 sdg", "solid render back wall (no glazing)", .4, back, 0, back.L, zf - .15, zs, -WT, 0, thickness_m=WT)
    zd = zm(1.95); DEV = float((pt(25.05, PORCH_D) - back.a) @ back.u)
    rect_panel("DADO-PORCH-BACK", "IfcCovering", "L0", "finish", "dado_beige", "IMAGE-DERIVED", "ph1", "beige dado, top edge read in photo 1", .15, back, .02, back.L, zf, zd, 0, .012, predefined="CLADDING")
    add("DADO-PORCH-SIDE", "IfcCovering", "L0", "finish", "dado_beige", "INFERRED", "ph1", "dado continued on the side wall", .15,
        panel(side, box(.02, zf, side.L - .02, zd).difference(box(dl[0] - .001, 0, dl[1] + .001, 9)), 0, .012), predefined="CLADDING")
    rect_panel("PORCH-DEVICE", "IfcBuildingElementProxy", "L0", "equipment", "equipment_grey", "IMAGE-DERIVED", "ph1", "small dark wall device on the porch back wall; function unknown", .2, back, DEV, DEV + .16, zm(1.86), zm(2.5), .012, .10)
    # soffit and landing
    q = lambda s, d: tuple(pt(s, d))
    a, b = CL0 * -1 + WT, x1 - WT / abs(sw.u @ e1.n)
    inner = Polygon([q(PORCH_W, a), q(b, a), q(b, PORCH_D), q(PORCH_W, PORCH_D)])
    add("SOFFIT-PORCH", "IfcCovering", "L0", "finish", "ceiling_white", "IMAGE-DERIVED", "ph1", "white porch soffit", .3, slab(inner, zs, zs + .05), predefined="CEILING")
    land = Polygon([q(PORCH_W, a), q(PORCH_S + .01, a), q(PORCH_S + .01, -.1), q(x1 + 1.9, -.1), q(x1 + 1.9, PORCH_D), q(x1 + .02, PORCH_D), q(x1 + .02, PORCH_D - .02), q(PORCH_W, PORCH_D - .02)])
    add("LANDING-SW", "IfcSlab", "L0", "structure", "paving", "IMAGE-DERIVED", "ph1 aer", "porch landing extended to the SE; outline estimated", .6, slab(land, 0, zf), predefined="FLOOR")
    for k in (1, 2):
        s0 = x1 + 1.9 + .35 * (k - 1)
        add(f"STEP-SW-{k}", "IfcSlab", "L0", "structure", "paving", "IMAGE-DERIVED", "ph1", "entrance step; count and going estimated", .4,
            slab(Polygon([q(s0, -.1), q(s0 + .35, -.1), q(s0 + .35, PORCH_D), q(s0, PORCH_D)]), 0, zf * (3 - k) / 3), predefined="FLOOR")


def cheeks():
    """low capped walls in front of the porch landing, stepping down to the SE; stations from photo 1.  Photo heights run from the porch
    floor (0.50) down to the real ground there (about -0.70), which the flat site compresses to 0.50 .. 0"""
    for k, (s0, s1, z) in enumerate(((PORCH_S + .05, 28.4, .12), (28.4, 31.8, -.14), (31.8, 33.5, -.40))):
        h = F[0] * (z + .70) / (F[0] + .70); a = ("IfcWall", "L0", "context"); note = "low capped wall beside the porch steps; stations read in photo 1, height adapted to the flat model site"
        rect_panel(f"STEP-SW-CHEEK-{k}", *a, "white_render", "INFERRED", "ph1", note, .5, E[0], s0, s1, 0, h - .05, .14, .36)
        rect_panel(f"STEP-SW-CHEEKCAP-{k}", "IfcCovering", *a[1:], "white_shelf_concrete", "INFERRED", "ph1", note, .5, E[0], s0, s1, h - .05, h, .11, .39, predefined="CLADDING")


def bay(Zs):
    """recessed ground-floor entrance bay under SE edges 4+5 with columns at the facade line"""
    a, b, c = E[4], E[5], F[1] - .30
    p0 = a.a - a.n * BAY_D; pk = a.a + a.u * a.cut(-BAY_D, b, -BAY_D) - a.n * BAY_D; p1 = b.a + b.u * b.cut(-BAY_D, STAIR, 0) - b.n * BAY_D; pe = b.a + b.u * BAY_E
    L1, L2 = Line(p0, pk), Line(pk, p1); z0, hd = 0, zm(4.35)
    for nm, ln in (("A", L1), ("B", L2)):
        s0, s1 = (.12, ln.L) if nm == "A" else (0, ln.L - .35)
        host = f"WALL-L0-BAY-{nm}"; fx = lambda pg, o0, o1: panel(ln, pg, o0, o1, mitre_end(ln, L1, L2, nm))
        wall = box(0, z0, ln.L, c).difference(box(s0, F[0], s1 + (nm == "A"), hd) if nm == "A" else box(-1, F[0], s1, hd))
        add(host, "IfcWall", "L0", "envelope", "white_render", "INFERRED", "aer s12", "back wall of the recessed bay; depth estimated", .8, fx(wall, -WT, 0), thickness_m=WT)
        ztr = F[0] + 2.3; tall = np.linspace(s0, 5.7, 5) if nm == "A" else np.array([s0])      # tall narrow frames only in the SW third (start12)
        big_ = np.linspace(tall[-1], s1, 3); dk = (1, 2) if nm == "A" else ()
        cells = [box(a_ + .03, (ztr if k in dk else F[0]) + .05, b_ - .03, hd - .05) for k, (a_, b_) in enumerate([*zip(tall, tall[1:]), *zip(big_, big_[1:])])]
        hole = box(tall[1] + .03, F[0] - 1, tall[3] - .03, ztr - .03) if dk else Polygon()
        kw = dict(host="EX-" + host)
        add(f"BAY-FRAME-{nm}", "IfcCurtainWall", "L0", "envelope", "alu_frame", "INFERRED", "aer s12", "glazed screen: tall narrow frames in the SW third, larger panes beyond; pane count estimated", .6,
            fx(box(s0, F[0], s1, hd).difference(unary_union(cells + [hole])), -.2, -.1), part="frame", **kw)
        add(f"BAY-GLASS-{nm}", "IfcCurtainWall", "L0", "glazing", "glass_clear", "INFERRED", "aer s12", "glazed screen panes", .6, merge(*(panel(ln, x, -.16, -.14) for x in cells)), part="fixed_panes", **kw)
        if dk: door("DOOR-SE-BAY", ln, tall[1] + .03, tall[3] - .03, F[0], ztr - .03, -.2, -.1, host, "INFERRED", "aer s12", "main SE entrance door set; position in the bay estimated", True, 2)
        op_a = sum(x.area for x in cells)
        next(f for f in FAC if f["id"] == ("E04" if nm == "A" else "E05"))["ribbons"].append(
            dict(level="L0", name=f"bay-{nm}", recess_m=BAY_D, sill=F[0], head=round(hd, 3), opening_area_m2=round((s1 - s0) * (hd - F[0]), 2), glass_area_m2=round(op_a, 2), sashes=0))
    r = Line(a.a - a.n * BAY_D, a.a - a.n * WT); r = r if r.n @ a.u > 0 else Line(r.b, r.a)
    pi = b.a + b.u * b.cut(-WT, STAIR, 0) - b.n * WT; q = Line(p1, pi); q = q if q.n @ b.u < 0 else Line(q.b, q.a)
    for nm, ln, o0, o1, note in (("A", r, -.2, 0, "return wall of the recessed bay"), ("B", q, 0, .2, "NE return wall of the bay on the SW wall of stair SE1 (registered tour plan)")):
        rect_panel(f"WALL-L0-BAY-RET-{nm}", "IfcWall", "L0", "envelope", "white_render", "INFERRED", "aer tour" if nm == "B" else "aer", note, .8, ln, 0, ln.L, 0, c, o0, o1)
    for k, s in enumerate((5.9, a.cut(-.35, b, -.35) - .25)):
        rect_panel(f"COL-SE-{k}", "IfcColumn", "L0", "structure", "white_render", "IMAGE-DERIVED", "aer s12 tour", "square white post; station read in the start12 view, section estimated", 1.0, a, s - .2, s + .2, F[0], zm(4.52), -.55, -.15)
    # nearly level terrace seen from inside; depth and steps estimated
    off = lambda o: [tuple(a.a + a.n * o), tuple(a.a + a.u * a.cut(o, b, o) + a.n * o), tuple(pe + b.n * o)]
    for nm, o0, o1, zt in (("STEP-SE-0", .002, 2.2, F[0]), ("STEP-SE-1", 2.2, 2.55, F[0] * 2 / 3), ("STEP-SE-2", 2.55, 2.9, F[0] / 3)):
        add(nm, "IfcSlab", "L0", "structure", "paving", "INFERRED" if o1 == 2.2 else "ESTIMATED", "tour s12", "terrace level with the entrance floor; depth estimated" if o1 == 2.2 else "terrace step; count estimated", 1.5,
            slab(Polygon(off(o0) + off(o1)[::-1]), 0, zt), predefined="FLOOR")
    fl = Polygon([tuple(x) for x in (E[4].a, E[4].b, pe, p1, pk, p0)])
    add("LANDING-SE", "IfcSlab", "L0", "structure", "paving", "INFERRED", "aer s12", "bay floor", .5, slab(fl.buffer(-.001, join_style="mitre"), 0, F[0]), predefined="FLOOR")
    fs = Polygon([tuple(x) for x in (E[4].a - E[4].n * WT, E[4].a + E[4].u * E[4].cut(-WT, E[5], -WT) - E[4].n * WT, pi, p1, pk, p0)])
    add("SOFFIT-SE", "IfcCovering", "L0", "finish", "ceiling_white", "INFERRED", "aer s12", "bay soffit", .4, slab(fs, F[1] - .36, F[1] - .30), predefined="CEILING")


def mitre_end(ln, A, B, nm):
    """square outer end, mitred inner corner of the two bay walls"""
    sq = lambda s: (lambda o: (Line(ln.a + ln.u * s, ln.a + ln.u * s + ln.n), 0))
    return (sq(0), lambda o: (B, o)) if nm == "A" else (lambda o: (A, o), sq(ln.L))


def roof():
    holes = unary_union(ROOF_HOLES)
    inner = Polygon([tuple(E[i].a + E[i].u * E[i].cut(-WT if i else CL0 - WT, E[i - 1], -WT if i != 1 else CL0 - WT) - E[i].n * (WT if i else WT - CL0)) for i in range(len(E))])
    add("ROOF-SLAB", "IfcSlab", "RF", "roof", "white_shelf_concrete", "IMAGE-DERIVED", "arena s12 lv", f"flat roof slab, 0.30 m estimated; {len(ROOF_HOLES)} skylight openings from interior.json", .3, slab(inner.difference(holes), F[3] - .30, F[3]), predefined="ROOF")
    add("ROOF-MEMBRANE", "IfcCovering", "RF", "finish", "roof_membrane", "IMAGE-DERIVED", "arena s12", "brown-beige base membrane; tone varies in patches", .3, slab(inner.difference(holes), F[3], F[3] + .04), predefined="ROOFING")
    z = F[3] + .04; zone = inner.buffer(-.6).difference(holes); free = inner.buffer(-.02).difference(holes.buffer(.35, join_style="mitre"))
    # three risers facing NE cross the whole roof (Arena view; the two SW ones agree with the plane edges in start12).  All face the
    # same way under one low parapet, so each plane is drawn falling back to the base level before the next riser.
    cuts = [(np.array(a, float), np.array(b, float)) for a, b in ROOF_STEPS]; steps = []
    far = lambda a, b, k: Polygon([tuple(a - (b - a) * 9), tuple(b + (b - a) * 9), tuple(b + (b - a) * 9 + k * 99), tuple(a - (b - a) * 9 + k * 99)])
    for k, (a, b) in enumerate(cuts):
        d = np.array([(b - a)[1], -(b - a)[0]]) / np.hypot(*(b - a)); d = d if d[0] < 0 else -d        # towards the SW
        g = free.intersection(far(a, b, d)); lim = 1e9
        if k + 1 < len(cuts):
            c, e = cuts[k + 1]; g = g.difference(far(c, e, d)); lim = min((c - a) @ d, (e - a) @ d)
        g = shapely.set_precision(shapely.MultiPolygon([q for q in getattr(g, "geoms", [g]) if q.area > .5]), 1e-3); D_ = min(lim, max((np.array(q) - a) @ d for p in g.geoms for q in p.exterior.coords))
        h = lambda x, y, a=a, d=d, D_=D_: max(.01, STEP_H * (1 - float((np.array([x, y]) - a) @ d) / D_)); steps.append((g, h))
        M = slab(g, z, z + 1); M["v"] = [[x, y, round(z + h(x, y), 4) if w > z + .5 else w] for x, y, w in M["v"]]
        add(f"ROOF-STEP-{k}", "IfcCovering", "RF", "finish", "roof_membrane", "ESTIMATED", "arena s12", f"stepped roof plane; riser line back-projected from the drone views, height {STEP_H} m and fall estimated", 4.0, M, predefined="ROOFING")
        up = shapely.LineString([tuple(a - (b - a) * 9), tuple(b + (b - a) * 9)]).buffer(.05, cap_style="flat").difference(far(a, b, d)).intersection(free)
        add(f"ROOF-UPSTAND-{k}", "IfcCovering", "RF", "finish", "white_render", "ESTIMATED", "arena s12", "pale upstand at the roof step", 4.0, slab(shapely.set_precision(shapely.MultiPolygon([q for q in getattr(up, "geoms", [up]) if q.area > .005]), 1e-3), z, z + STEP_H + .05), predefined="NOTDEFINED")
    lift = lambda g: max([0.] + [h(*q) for s_, h in steps if s_.intersects(g) for q in g.exterior.coords] + [STEP_H + .05 for a, b in cuts if shapely.LineString([a - (b - a) * 9, b + (b - a) * 9]).distance(g) < .1])
    def bx(id, x, y, ang, l, w, h, mat, note, unc=4.0, ifc="IfcBuildingElementProxy", role="equipment"):
        g = shapely.affinity.translate(shapely.affinity.rotate(box(-l / 2, -w / 2, l / 2, w / 2), ang, origin=(0, 0)), x, y)
        assert zone.contains(g), id
        add(id, ifc, "RF", role, mat, "IMAGE-DERIVED", "arena s12", note, unc, slab(g, z + lift(g), z + lift(g) + h))
    # two separate clusters: positions = mean of the two drone back-projections, +-4 m
    n = "roof unit; cluster position back-projected from two drone views, single sizes estimated"
    for k, (dx, dy, l, w, h) in enumerate(((0, 0, 3.6, 2.2, 1.9), (3.1, .4, 1.8, 1.8, 1.5), (-3.0, -.3, 1.4, 1.1, .9), (.6, 2.4, 1.2, .9, .8))):
        bx(f"EQUIP-A{k}", 13.0 + dx * .66 - dy * .75, 12.5 + dx * .75 + dy * .66, 48, l, w, h, "equipment_grey", n)
    for k, (dx, dy, l, w, h) in enumerate(((0, 0, 3.0, 2.0, 1.7), (2.8, .5, 1.6, 1.6, 1.3), (-3.0, .2, 2.0, 2.0, 1.6), (5.4, 0, 1.3, 1.0, .9), (.4, -2.3, 1.1, .8, .7))):
        bx(f"EQUIP-B{k}", -20.5 + dx * .68 - dy * .73, -15.0 + dx * .73 + dy * .68, 47, l, w, h, "equipment_grey", n)
    k = 0
    for i in range(3, 9):       # small dark items along the SE parapet
        for q in np.arange(3.0, E[i].L - 1.5, 6.5):
            p = E[i].a + E[i].u * q - E[i].n * (WT + .35)
            add(f"PARAPET-ITEM-{k:02d}", "IfcBuildingElementProxy", "RF", "equipment", "equipment_grey", "IMAGE-DERIVED", "arena", "evenly spaced small item at the SE parapet; function unknown", 2.0,
                (lambda g: slab(g, z + lift(g), z + lift(g) + .45))(shapely.affinity.rotate(box(p[0] - .2, p[1] - .2, p[0] + .2, p[1] + .2), math.degrees(math.atan2(E[i].u[1], E[i].u[0]))))); k += 1


def site():
    b = Polygon(RING); land = unary_union([shapely.convex_hull(shapely.MultiPoint([v[:2] for v in e["mesh"]["v"]])) for e in ELS if e["id"].startswith(("EX-LANDING", "EX-STEP"))])
    solid = unary_union([b.buffer(.002, join_style="mitre"), land.buffer(.002)])
    sw = E[0]; q = lambda s, o: tuple(sw.a + sw.u * s + sw.n * o)
    pav = unary_union([Polygon([q(-12, 6.5), q(52, 6.5), q(52, 16), q(-12, 16)]), Polygon([q(30.5, 0), q(38, 0), q(38, 7), q(30.5, 7)]).difference(solid),
                       shapely.LineString([tuple(E[i].a + E[i].n * 10.5) for i in SE] + [tuple(E[8].b + E[8].n * 10.5)]).buffer(1.6, join_style="mitre"),
                       Polygon([tuple(E[4].a + E[4].u * s + E[4].n * o) for s, o in ((1, 2.8), (8, 2.8), (8, 10), (1, 10))])]).difference(solid)
    area = b.buffer(26, join_style="round", quad_segs=4)
    pav = pav.intersection(area); gr = area.difference(solid).difference(pav)
    big = lambda g: shapely.MultiPolygon([p for p in getattr(g, "geoms", [g]) if p.area > .5])
    add("SITE-PAVING", "IfcSlab", "EXT", "context", "paving", "ILLUSTRATIVE", "ph1 aer", "neutral flat paving; real ground rises towards the NE", 3.0, slab(big(pav), -.12, 0), predefined="PAVING")
    add("SITE-GRASS", "IfcSlab", "EXT", "context", "grass", "ILLUSTRATIVE", "ph1 aer", "neutral flat lawn", 3.0, slab(big(gr), -.12, -.01), predefined="NOTDEFINED")
    p = Line((-37.90, -49.88), (-36.87, -50.05))          # rays of the adopted-plan camera; the depth (10.7 m, +-2 m) assumes a person-high eye level
    add("SIGN-BOARD", "IfcBuildingElementProxy", "EXT", "context", "sign_red", "IMAGE-DERIVED", "ph1", "red direction sign, three boards; small text not modelled", 1.5,
        merge(*(panel(p, box(.06, z, 1.04, z + .21), 0, .03) for z in (.54, .78, 1.02))))
    add("SIGN-POST", "IfcBuildingElementProxy", "EXT", "context", "equipment_grey", "IMAGE-DERIVED", "ph1", "light grey sign post", 1.5, panel(p, box(0, 0, .05, 1.23), 0, .03))


# --- photo 1 check --------------------------------------------------------------------------------------------
OBS = {  # pixel readings in the 900 x 600 photo: (px, py) -> model point (kind, station or offset, photo height)
    "SW end, left corner v0": [((2, 143), ("sw", 0, 13.95)), ((2, 200), ("sw", 0, 10.95)), ((2, 218), ("sw", 0, 10.06)), ((2, 241), ("sw", 0, 8.75)), ((2, 274), ("sw", 0, 7.21)),
                               ((2, 296), ("sw", 0, 6.0)), ((2, 324), ("sw", 0, 4.5)), ((2, 411), ("sw", 0, 0))],
    "SW end, right corner v1": [((409.5, 24), ("sw", 28.49, 10.06)), ((409.5, 76), ("sw", 28.49, 8.75)), ((409.5, 187.5), ("sw", 28.49, 6.0)), ((409.5, 247), ("sw", 28.49, 4.5))],
    "SW windows": [((67, 218), ("sw", 8.2, 8.72)), ((151, 224), ("sw", 15.65, 7.22)), ((30, 352), ("sw", 3.84, 2.9)), ((60, 371), ("sw", 7.38, 1.9)), ((206, 341), ("sw", 19.31, 2.7)),
                   ((206, 365), ("sw", 19.31, 1.9)), ((26, 189), ("sw", 3.3, 10.93))],
    "ledge ends at v1": [((438, 70), ("end", .91, 8.66)), ((441, 242), ("end", .95, 4.52)), ((438, 139), ("end", .87, 7.0)), ((425, 189), ("end", .49, 5.88))],
    "SE edge 1 mullions": [((448.5, 105), ("m1", 1, 8.66)), ((475.5, 120), ("m1", 2, 8.66)), ((524.5, 148), ("m1", 3, 8.66)), ((528, 279), ("m1", 0, 4.52))],
    "kink v2 ledges and heads": [((697, 247), ("k2", 0, 8.66)), ((700, 324.5), ("k2", 0, 4.52)), ((713, 246), ("k2", .91, 8.66)), ((714, 321), ("k2", .95, 4.52)), ((711, 274), ("k2", .87, 7.0)),
                                 ((708, 297), ("k2", .49, 5.88)), ((710, 168), ("k2", .78, 12.8))],
    "corner v3 ledges and heads": [((877, 226), ("k3", 0, 12.72)), ((882, 281), ("k3", 0, 8.66)), ((886, 338), ("k3", 0, 4.52)), ((895, 279), ("k3", .91, 8.66)), ((890, 221), ("k3", .78, 12.8))]}


def photo():
    """One pinhole camera (free principal point: the photo is upright-corrected) solved for the model's own 3-D points.
    'free' also lets the plan move: SW end length factor k, SE kink v2 and SE corner v3; heights stay on levels.json."""
    from scipy.optimize import least_squares
    corner = lambda i, o: E[i].a + E[i].u * E[i].cut(o, E[i - 1], o) + E[i].n * o
    def pt(k, w):
        t, s, z = k; L = E[0].L
        xy = (E[0].a + E[0].u * (L - (L - s * L / 28.49) * w[0]) + E[0].n * CL1 if t == "sw" else E[1].a + E[0].u * s if t == "end" else
              E[1].a + E[1].u * (.25 + sum(modules(1, "L1", E[1].L - .25)[0][:s]) if s else PORCH_D + .3) if t == "m1" else corner(int(t[1]), s) + w[1:3] * (t == "k2") + w[3:5] * (t == "k3"))
        return np.array([*xy, {7.0: TIERS["L1"]["shelf"][0], 5.88: TIERS["L1"]["sill_ledge"][0]}.get(z, zm(z)) if t != "sw" else zm(z)])
    def proj(x, Q):
        d = Q - x[:3]; y, p, r = x[3:6]
        fw = np.array([math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), math.sin(p)]); rt = np.array([math.sin(y), -math.cos(y), 0]); up = np.cross(rt, fw)
        a, b = rt * math.cos(r) + up * math.sin(r), -rt * math.sin(r) + up * math.cos(r); k = d @ fw
        return np.array([x[8] + x[6] * (d @ a) / k, x[7] - x[6] * (d @ b) / k])
    allo, out = [(g, *o) for g, v in OBS.items() for o in v], {}
    for nm, free in (("adopted plan", False), ("plan free", True)):
        w = lambda x: x[9:] if free else np.array([1., 0, 0, 0, 0])
        fun = lambda x: np.concatenate([proj(x, pt(k, w(x))) - p for _, p, k in allo] + [[x[4] * 100, x[5] * 100, (x[8] - 450) * .05], (w(x) - [1, 0, 0, 0, 0]) * .05])
        x = least_squares(fun, [-36.4, -61.9, 1.08, 1.43, .01, -.01, 644, 377, 452] + [1., 0, 0, 0, 0] * free, loss="soft_l1", f_scale=3, max_nfev=3000).x
        r = {g: np.array([proj(x, pt(k, w(x))) - p for gg, p, k in allo if gg == g]) for g in OBS}; A = np.concatenate(list(r.values()))
        rms = lambda a: round(float(np.sqrt((a ** 2).sum(1).mean())), 1)
        out[nm] = dict(camera=[round(float(c), 3) for c in x[:9]], points=len(A), rms_px=rms(A), median_px=round(float(np.median(np.hypot(*A.T))), 1),
                       max_px=round(float(np.hypot(*A.T).max()), 1), by_group={g: rms(v) for g, v in r.items()})
        if free: out[nm]["photo_plan"] = dict(sw_end_length_m=round(E[0].L * x[9], 2), v2=(RING[2] + x[10:12]).round(1).tolist(), v3=(RING[3] + x[12:14]).round(1).tolist(),
                                              adopted=[round(E[0].L, 2), *RING[2:4].round(1).tolist()])
    return out


# --- self-check -----------------------------------------------------------------------------------------------
def closed(m):
    c = Counter((t[k], t[(k + 1) % 3]) for t in m["f"] for k in range(3))
    return all(v == 1 and c.get((b, a)) == 1 for (a, b), v in c.items())


def embedded(pts, m):
    """True for points inside a closed mesh (winding number by solid angles)"""
    v, f = np.array(m["v"]), np.array(m["f"]); p = np.atleast_2d(pts)[:, None]; A, B, C = (v[f[:, k]][None] - p for k in range(3))
    a, b, c = (np.linalg.norm(x, axis=2) for x in (A, B, C))
    den = a * b * c + (A * B).sum(2) * c + (B * C).sum(2) * a + (C * A).sum(2) * b
    return np.abs(2 * np.arctan2((A * np.cross(B, C)).sum(2), den).sum(1)) > 2 * np.pi


def check():
    reg = {x["id"] for x in json.loads((D / "source_register.json").read_text())["sources"]}; assert not {s for e in ELS for s in e["sources"]} - reg, "source id not in the register"
    ids = [e["id"] for e in ELS]; assert len(ids) == len(set(ids)), [i for i, n in Counter(ids).items() if n > 1][:5]
    by = {e["id"]: e for e in ELS}; bad = [i for i in ids if not closed(by[i]["mesh"])]; assert not bad, ("open mesh", bad[:8])
    bad = [i for i in ids if volume(by[i]["mesh"]) <= 0]; assert not bad, ("inverted", bad[:8])
    for e in ELS:
        assert (e["material"] == "glass_clear") == (e["role"] == "glazing"), e["id"]
        assert e["ifc"] != "IfcShadingDevice" or (e["role"] == "shading" and e["material"] in ("white_shelf_concrete", "grey_shelf_metal")), e["id"]
        if "host" in e:
            assert e["host"] in by, e["host"]
            a, h = np.array(e["mesh"]["v"]), by[e["host"]]["mesh"]; b = np.array(h["v"])
            assert not embedded(a.mean(0) if e["role"] == "envelope" else a, h).any() or e["role"] == "envelope", ("glass embedded in wall", e["id"])
            if not e.get("open_deg"):       # closed units sit in the plan strip and height range of their wall
                strip = shapely.MultiPoint(b[:, :2]).convex_hull.buffer(.46 if e["facade_edge"] == 0 else FO + .11) if "facade_edge" in e else shapely.MultiPoint(b[:, :2]).convex_hull.buffer(.01)
                assert strip.contains(shapely.MultiPoint(a[:, :2])) and b[:, 2].min() - 1e-3 <= a[:, 2].min() and a[:, 2].max() <= b[:, 2].max() + 1e-3, ("outside host", e["id"])
    for e in ELS:                               # mesh and prism describe the same body
        if "prism" in e:
            v = np.array(e["mesh"]["v"]); q = np.array(e["prism"]["poly"]); d = np.abs(np.r_[v.min(0) - [*q.min(0), e["prism"]["z0"]], v.max(0) - [*q.max(0), e["prism"]["z1"]]]).max(); assert d < .01, ("mesh differs from prism", e["id"], d)
    foot = {e["id"]: (e["level"], unary_union([t for t in shapely.polygons(np.array(e["mesh"]["v"])[np.array(e["mesh"]["f"])][:, :, :2]) if t.area > 1e-6])) for e in ELS if e["ifc"] == "IfcWall"}
    bad = [(a, b, round(foot[a][1].intersection(foot[b][1]).area, 4)) for a in foot for b in foot if a < b and foot[a][0] == foot[b][0] and foot[a][1].intersection(foot[b][1]).area > .005]; assert not bad, ("walls overlap", bad)
    for e in ELS:                               # ground slabs and paving reach grade; upper slabs bear on a wall
        if e["ifc"] != "IfcSlab" and e["material"] != "paving": continue
        z = np.array(e["mesh"]["v"])[:, 2]
        if e["level"] in ("L0", "EXT"): assert z.min() < .011, ("hangs above grade", e["id"], z.min())
        else:
            g = unary_union([t for t in shapely.polygons(np.array(e["mesh"]["v"])[np.array(e["mesh"]["f"])][:, :, :2]) if t.area > 1e-6]).buffer(.03)
            assert any(g.intersects(foot[i][1]) and (w := np.array(by[i]["mesh"]["v"])[:, 2]).min() <= z.max() + .01 and w.max() >= z.min() - .01 for i in foot), ("slab without support", e["id"])
    # glazing never enters a shading body: sample glass vertices against shading prisms
    sh = [(Polygon(e["prism"]["poly"]), e["prism"]["z0"], e["prism"]["z1"], e["id"]) for e in ELS if e["role"] == "shading"]
    tree = shapely.STRtree([s[0] for s in sh]); hits = []
    for e in ELS:
        if e["role"] != "glazing": continue
        m = e["mesh"]; v = np.array(m["v"]); c = np.vstack([v, v[np.array(m["f"])].mean(1)])
        pts = shapely.points(c[:, :2]); I, J = tree.query(pts, predicate="within")
        hits += [(e["id"], sh[j][3]) for i, j in zip(I, J) if sh[j][1] + 1e-4 < c[i, 2] < sh[j][2] - 1e-4]
    assert not hits, ("glass inside shading", hits[:5])
    return dict(elements=len(ELS), by_ifc=dict(Counter(e["ifc"] for e in ELS)), by_material=dict(Counter(e["material"] for e in ELS)),
                by_confidence=dict(Counter(e["confidence"] for e in ELS)), closed_meshes="all", glass_in_shading=0, triangles=sum(len(e["mesh"]["f"]) for e in ELS))


def main():
    build(); rep = check(); ph = photo()["adopted plan"]; cam = ph["camera"]
    for r in FAC:
        r["glazed_opening_m2"] = {l: round(sum(x["opening_area_m2"] for x in r["ribbons"] if x["level"] == l), 1) for l in ("L0", "L1", "L2")}
        r["glass_m2"] = {l: round(sum(x["glass_area_m2"] for x in r["ribbons"] if x["level"] == l), 1) for l in ("L0", "L1", "L2")}
        r["gross_wall_m2"] = {l: round(r["length_m"] * (F[k + 1] - (F[k] if k else 0)), 1) for k, l in enumerate(("L0", "L1", "L2"))}
    FAC.sort(key=lambda r: r["id"])
    meta = dict(discipline="exterior", frame="EPSG:32636 minus (538041, 3897717), m, Z up", script="scripts/v4/exterior.py", levels=LV, footprint="footprint.json v4_adopted",
                height_map=dict(photo=KNOTS, model=[0, *F, PAR]), facades=FAC, self_check=rep,
                window_module=dict(source="scan_metrology.json, mean of A and B", sill=round(SILL, 3), transom=[round(TR0, 3), round(TR1, 3)], head=round(HEAD, 3), lower_side=round(SIDE, 3),
                                   lower_middle=round(MID, 3), upper=round(PANE, 3), note="ground-storey rooms measured; L1 and L2 INFERRED"),
                for_interior=dict(ne_tip=NE_TIP, ne_tip_note="outer glass line B (SE wall) - point - A (NW wall), frames 0.10 m inwards, floor to L1 soffit; the exterior has no floor or ceiling inside it", skylight=dict(height_m=.35, datum="roof slab top", uncertainty_m=.2, width_m=1.6, material="white_render", confidence="IMAGE-DERIVED", source="CIU-TOUR360",
                                                look="long low raised strips on the spine, clearly lighter than the brownish membrane, matte, flat top; no glazing bars or panes resolved",
                                                seen_centres=[[27.5, 21.5], [-7.0, -3.5], [-38.8, -27.6]], seen_lengths_m=[15, 11, 14.5], position_uncertainty_m=4)),
                roof_openings_cut=len(ROOF_HOLES), photo1_camera=dict(position=cam[:3], yaw_rad=cam[3], pitch_rad=cam[4], roll_rad=cam[5], focal_px=cam[6], principal_point_px=[cam[8], cam[7]], image_px=[900, 600],
                    rms_px=ph["rms_px"], max_px=ph["max_px"], points=ph["points"], note="yaw from +X towards +Y, pitch up; forward=(cos y cos p, sin y cos p, sin p), right=(sin y, -cos y, 0), up=right x forward; roll turns right towards up; px = cx + f*r/d, py = cy - f*u/d"),
                open_areas=dict(porch="SW/SE corner, L0", undercroft_depth_m=UNDER_D, loggia_m=[LOG_W, LOG_D], se_bay_depth_m=BAY_D, se_bay_end_edge5_m=round(BAY_E, 2)))
    OUT.write_text(json.dumps({"meta": meta, "elements": ELS}, separators=(",", ":")))
    print(json.dumps(rep, indent=1)); print("MB", round(OUT.stat().st_size / 1e6, 1))


if __name__ == "__main__":
    print(json.dumps(photo(), indent=1)) if "--photo" in sys.argv else main()
