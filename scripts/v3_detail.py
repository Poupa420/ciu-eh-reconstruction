"""EH V3 detail pass: data/processed/eh_model.json -> data/processed/eh_model_v3.json (+ models/EH_DigitalTwin_V3.ifc).

Adds the interior/architectural detail V2 lacked, all in the same local frame (EPSG:32636 offset, metres):
  partitions with real door/stair openings + lintels, door leaves + frames, dog-leg stairs that connect
  L0-L1-L2 through slab wells, the light-well void/shaft/skylight seen in CIU photo 2, ceilings, floor
  finishes, light fixtures, furniture and WC fixtures per FIBAA room type.
Every new element carries confidence + source.  Positions of rooms are still the V1 ESTIMATED layout.

    .venv/bin/python scripts/v3_detail.py            # json + IFC
"""
import json, math, pathlib, sys
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import split, unary_union

P = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "scripts"))
import reconstruct as R  # noqa: E402  (prism, V, build_ifc)

M = json.load(open(P / "data" / "processed" / "eh_model.json"))
E = {e["id"]: e for e in M["elements"]}
LV = {l["code"]: l for l in M["levels"]}
CODES = ["L0", "L1", "L2"]
CH, SLAB_T = R.V["ceiling_clear"], R.V["slab_t"]
g = math.radians(M["footprint"]["principal_axis_bearing_true_deg"] + M["meta"]["grid_convergence_deg"])
U = np.array([math.sin(g), math.cos(g)]); VV = np.array([-U[1], U[0]])

SRC_LAYOUT = E["RM-L0-EH101"]["source"]
SRC_PHOTO2 = ("CIU photo 2 (ciu-education-humanities-2.jpg): corridor hall under a light-well void, solid white upstands "
              "with dark shadow-gap edge, splayed shaft to a skylight, polished grey stone floor, white walls with beige dado, "
              "timber-veneer doors in timber frames; plan position/size ESTIMATED")
SRC_FURN = "ILLUSTRATIVE furniture by FIBAA room type/capacity (FIBAA 2024); layout and counts estimated, not observed"
NEW = []


# ----------------------------------------------------------------------------- mesh helpers
def hexa(bot, top):
    """8-vertex solid from a bottom quad and a top quad (same vertex order)."""
    b2 = np.array([p[:2] for p in bot])
    a = 0.5 * sum(b2[i, 0] * b2[(i + 1) % 4, 1] - b2[(i + 1) % 4, 0] * b2[i, 1] for i in range(4))
    if a < 0:
        bot, top = bot[::-1], top[::-1]
    v = [list(map(float, p)) for p in list(bot) + list(top)]
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)]
    for i in range(4):
        j = (i + 1) % 4
        f += [(i, j, 4 + j), (i, 4 + j, 4 + i)]
    return {"v": v, "f": f}


def ring_xy(o, ex, ey, x0, x1, y0, y1):
    return [(o[0] + ex[0] * x + ey[0] * y, o[1] + ex[1] * x + ey[1] * y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def obox(x0, x1, y0, y1, z0, z1, o=(0, 0), ex=U, ey=VV):
    r = ring_xy(o, ex, ey, x0, x1, y0, y1)
    return hexa([(x, y, z0) for x, y in r], [(x, y, z1) for x, y in r])


class MB:
    def __init__(s):
        s.v, s.f = [], []

    def add(s, m):
        o = len(s.v); s.v += m["v"]; s.f += [[a + o, b + o, c + o] for a, b, c in m["f"]]
        return s

    def out(s):
        return {"v": s.v, "f": s.f}


def prism_h(poly, z0, z1):
    """Closed prism of a polygon WITH holes."""
    poly = orient(shapely.set_precision(poly, 1e-5), 1.0)
    v, f, key = [], [], {}

    def vid(x, y, z):
        k = (round(x, 5), round(y, 5), z)
        if k not in key:
            key[k] = len(v); v.append([float(x), float(y), float(z)])
        return key[k]
    for t in shapely.constrained_delaunay_triangles(poly).geoms:
        c = list(t.exterior.coords)[:3]
        if not Polygon(c).exterior.is_ccw:
            c = c[::-1]
        f.append(tuple(vid(x, y, z1) for x, y in c)); f.append(tuple(vid(x, y, z0) for x, y in c[::-1]))
    for ring in [poly.exterior, *poly.interiors]:
        cs = list(ring.coords)[:-1]
        for i in range(len(cs)):
            (ax, ay), (bx, by) = cs[i], cs[(i + 1) % len(cs)]
            a0, b0, a1, b1 = vid(ax, ay, z0), vid(bx, by, z0), vid(ax, ay, z1), vid(bx, by, z1)
            f += [(a0, b0, b1), (a0, b1, a1)]
    return {"v": v, "f": f}


def parts(g_):
    return [p for p in getattr(g_, "geoms", [g_]) if p.geom_type == "Polygon" and p.area > 0.02]


def add(id_, typ, conf, mesh, level, src, **kw):
    if not mesh["f"]:
        return None
    e = {"id": id_, "type": typ, "confidence": conf, "level": level, "source": src, "mesh": mesh, "mesh_rep": True, **kw}
    NEW.append(e); return e


def st(p):
    return float(np.dot(p, U)), float(np.dot(p, VV))


def to_st(poly):
    return Polygon([st(p) for p in poly.exterior.coords])


def from_st(s, t):
    return U * s + VV * t


def de_hole(poly):
    """Split a polygon with holes into hole-free pieces (cut through every hole along VV)."""
    out = []
    for p in parts(poly):
        if not p.interiors:
            out.append(p); continue
        lines = []
        for h in p.interiors:
            c = np.array(Polygon(h).representative_point().coords[0])
            lines.append(LineString([tuple(c - VV * 300), tuple(c + VV * 300)]))
        pieces = [p]
        for ln in lines:
            nxt = []
            for q in pieces:
                nxt += list(split(q, ln).geoms) if q.intersects(ln) else [q]
            pieces = nxt
        out += [q for q in pieces if q.area > 0.02]
    return out


# ----------------------------------------------------------------------------- per-level inputs
lvl = {}
for c in CODES:
    z = LV[c]["ffl"]; fh = LV[c]["height"]
    cells = [e for e in M["elements"] if e["level"] == c and e["type"] in ("room", "toilet", "stair", "unallocated")]
    lvl[c] = dict(z=z, fh=fh, inner=Polygon(E[f"SP-{c}-GFA"]["polygon"]).buffer(0), corr=Polygon(E[f"SP-{c}-CORR"]["polygon"]).buffer(0),
                  cells=cells, doors=[e for e in M["elements"] if e["level"] == c and e["type"] == "door"])

# ----------------------------------------------------------------------------- light well (CIU photo 2)
cen = np.array(Polygon(E["LW-L0"]["polygon"]).centroid.coords[0])
# Hall + void (V3 QA): photo 2 shows a ~7-10 m wide hall under a large diamond void, narrowing to a corridor behind.
HALL_W, HALL_L, VOID_D = 9.5, 11.0, (8.0, 6.5)  # hall width/length, void diagonals (along, across) - ESTIMATED sizes
sc, tc = st(cen)
HALL = Polygon(ring_xy((0, 0), U, VV, sc - HALL_L / 2, sc + HALL_L / 2, tc - HALL_W / 2, tc + HALL_W / 2))
RHOMB = Polygon([tuple(cen + U * VOID_D[0] / 2), tuple(cen + VV * VOID_D[1] / 2), tuple(cen - U * VOID_D[0] / 2), tuple(cen - VV * VOID_D[1] / 2)])
SRC_HALL = ("central hall under the light well: wide hall in CIU photo 2 (~7-10 m wall to wall, scaled from doors/people); "
            f"modelled {HALL_W} x {HALL_L} m, position = light-well position (ESTIMATED)")
for c in CODES:
    L = lvl[c]; z = L["z"]
    hall_c = HALL.intersection(L["inner"])
    L["corr"] = L["corr"].union(hall_c).buffer(0)
    sp = E[f"SP-{c}-CORR"]
    sp.update(polygon=[list(q) for q in orient(L["corr"], 1.0).exterior.coords][:-1], mesh=prism_h(L["corr"], z, z + CH),
              source=sp["source"] + "; V3: + " + SRC_HALL)
    lwe = E[f"LW-{c}"]  # single light-well definition = the rhombus void
    lwe.update(polygon=[list(q) for q in RHOMB.exterior.coords][:-1], mesh=R.prism(orient(RHOMB, 1.0), lwe["z0"], lwe["z1"]),
               area=RHOMB.area, confidence="image-derived", source=SRC_PHOTO2 + "; void diagonals 8.0 x 6.5 m ESTIMATED")
    for e in L["cells"]:
        cell = Polygon(e["polygon"])
        if not cell.intersects(HALL) or cell.intersection(HALL).area < 0.5:
            continue
        new = max(parts(cell.difference(HALL)), key=lambda q: q.area)
        new = orient(shapely.set_precision(new, 1e-4), 1.0)
        e.update(polygon=[list(q) for q in new.exterior.coords][:-1], mesh=R.prism(new.buffer(-0.05, join_style="mitre"), e["z0"], e["z1"]),
                 area=new.area, source=e["source"] + "; V3: trimmed by the central hall")
        rid = e.get("room")
        dr = next((d for d in L["doors"] if rid and d["id"] == f"DR-{c}-{rid}"), None)
        if dr:  # move the door onto the new corridor/hall edge
            edge = shapely.line_merge(shapely.unary_union(new.boundary.intersection(L["corr"].buffer(0.1))))
            edge = max((g2 for g2 in getattr(edge, "geoms", [edge]) if g2.geom_type == "LineString"), key=lambda q: q.length, default=None)
            if edge is not None and edge.length > 1.4:
                dp = shapely.ops.substring(edge, edge.length / 2 - 0.5, edge.length / 2 + 0.5).buffer(0.1, cap_style="flat")
                dr["polygon"] = [list(q) for q in dp.exterior.coords][:-1]
for e in M["elements"]:
    if e.get("room") == "AMFI4":
        e["confidence"] = "provisional"
        e["source"] += "; AMFI4: LEVEL AND WHETHER IT IS INSIDE EH ARE UNCONFIRMED (FIBAA lists it in the EH table only)"


def scaled(poly, k):
    return Polygon([tuple(cen + (np.array(p) - cen) * k) for p in poly.exterior.coords])


# ----------------------------------------------------------------------------- stairs (dog-leg, connects storeys)
def away_sign(poly, corr):
    """+1 if the cell lies on the +VV side of the (locally nearest) corridor."""
    c = poly.centroid
    q = shapely.ops.nearest_points(corr, c)[0]
    return 1.0 if st(np.array(c.coords[0]))[1] > st(np.array(q.coords[0]))[1] else -1.0


def stair_frame(k, c):
    """Largest dog-leg from storey c to the next that fits both stair cells; flights across the building first, else along it."""
    nxt = CODES[CODES.index(c) + 1]
    shaft = Polygon(E[f"ST-{c}-{k}"]["polygon"]).intersection(Polygon(E[f"ST-{nxt}-{k}"]["polygon"])).buffer(0)
    d0 = away_sign(shaft, lvl[c]["corr"])
    n = round(lvl[c]["fh"] / 0.17); n1 = math.ceil(n / 2)
    for going, land in ((0.28, 1.6), (0.27, 1.4), (0.26, 1.25), (0.25, 1.2)):
        need = 2 * land + (n1 - 1) * going
        for ex, ey, ds in ((U, VV, (d0,)), (VV, U, (1.0, -1.0))):
            sh = Polygon([(float(np.dot(q, ex)), float(np.dot(q, ey))) for q in shaft.exterior.coords]); inside = sh.buffer(-0.1)
            s0, t0, s1, t1 = sh.bounds
            for W in (5.6, 5.0, 4.4, 3.8, 3.2):
                for d in ds:
                    for a in np.arange(s0, s1 - W + 1e-6, 0.1):
                        tes = np.arange(t0, t1 - need + 1e-6, 0.1) if d > 0 else np.arange(t1, t0 + need - 1e-6, -0.1)
                        for te in tes:
                            if inside.contains(box(a, min(te, te + d * need), a + W, max(te, te + d * need))):
                                return dict(a0=float(a), a1=float(a + W), te=float(te), d=d, going=going, land=land,
                                            ex=[float(x) for x in ex], ey=[float(x) for x in ey], poly=shaft)
    raise RuntimeError(f"stair {k} {c}: no dog-leg fits")


def frame_pt(S, x, y):
    return np.array(S["ex"]) * x + np.array(S["ey"]) * y


STAIRS = {(k, c): stair_frame(k, c) for k in (1, 2) for c in ("L0", "L1")}
WELLS = {}  # level code -> list of slab holes (world polygons) for stair wells


def build_stair(k, c):
    S = STAIRS[(k, c)]; z, fh = lvl[c]["z"], lvl[c]["fh"]
    a0, a1, te, d = S["a0"], S["a1"], S["te"], S["d"]
    n = round(fh / 0.17); r = fh / n; n1 = math.ceil(n / 2); n2 = n - n1
    W = a1 - a0; fw = min(1.5, (W - 0.2) / 2); going, land = S["going"], S["land"]
    T = lambda tt: te + d * tt  # depth station -> t
    tb = land; run = (n1 - 1) * going
    flight, landing, rail = MB(), MB(), MB()
    def tb_(x0, x1, y0, y1, z0, z1):
        return obox(x0, x1, min(T(y0), T(y1)), max(T(y0), T(y1)), z0, z1, ex=S["ex"], ey=S["ey"])
    for i in range(n1):            # flight 1 up, away from the corridor
        top = z + (i + 1) * r
        flight.add(tb_(a0, a0 + fw, tb + i * going, tb + (i + 1) * going + (0.0 if i < n1 - 1 else 0.0), top - r - 0.18, top))
    zm = z + n1 * r
    landing.add(tb_(a0, a1, tb + run, tb + run + land, zm - 0.2, zm))
    for i in range(n2):            # flight 2 back towards the corridor, lands on the upper slab strip
        top = zm + (i + 1) * r
        y1 = tb + run - i * going; y0 = y1 - going
        flight.add(tb_(a1 - fw, a1, y0, y1, top - r - 0.18, top))
    # handrails + solid balustrade on the well side of each flight (geometry of balustrade infill unknown)
    for (x, ya, yb, za, zb) in ((a0 + fw, tb, tb + run, z + r, zm), (a1 - fw, tb + run, tb, zm + r, z + fh)):
        p = [frame_pt(S, x - 0.02, T(ya)), frame_pt(S, x + 0.02, T(ya)), frame_pt(S, x + 0.02, T(yb)), frame_pt(S, x - 0.02, T(yb))]
        rail.add(hexa([(*p[0], za - 0.1), (*p[1], za - 0.1), (*p[2], zb - 0.1), (*p[3], zb - 0.1)],
                      [(*p[0], za + 0.95), (*p[1], za + 0.95), (*p[2], zb + 0.95), (*p[3], zb + 0.95)]))
    up = z + fh  # guard at the upper slab edge above flight 1 + gap
    rail.add(tb_(a0, a1 - fw, tb - 0.03, tb + 0.03, up, up + 1.05))
    src = SRC_LAYOUT + "; dog-leg stair geometry (risers ~170 mm, going 280 mm, 1.6 m landings) ESTIMATED"
    add(f"SF-{c}-{k}", "stair_flight", "estimated", flight.out(), c, src, material="stone_stair", z0=z, z1=up)
    add(f"SL-{c}-{k}-MID", "stair_landing", "estimated", landing.out(), c, src, material="stone_stair")
    add(f"RL-{c}-{k}", "railing", "estimated", rail.out(), c, src, material="steel_white")
    nxt = CODES[CODES.index(c) + 1] if c != "L2" else "RF"
    well = Polygon(ring_xy((0, 0), S["ex"], S["ey"], a0, a1, min(T(tb), T(tb + run + land)), max(T(tb), T(tb + run + land))))
    WELLS.setdefault(nxt, []).append(well)
    return well


for k in (1, 2):
    for c in ("L0", "L1"):
        build_stair(k, c)
    S = STAIRS[(k, "L1")]  # top-floor guard around the L2 well
    tb = S["land"]; T = lambda tt: S["te"] + S["d"] * tt
    z2 = lvl["L2"]["z"]
    g_ = MB()
    g_.add(obox(S["a0"], S["a1"], min(T(tb) - 0.03, T(tb) + 0.03), max(T(tb) - 0.03, T(tb) + 0.03), z2, z2 + 1.05, ex=S["ex"], ey=S["ey"]))
    add(f"RL-L2-{k}-GUARD", "railing", "estimated", g_.out(), "L2", SRC_LAYOUT + "; top-floor stair-well guard ESTIMATED", material="steel_white")

# ----------------------------------------------------------------------------- slabs / roof with wells + void
VOID = {"L1": RHOMB, "L2": RHOMB, "RF": scaled(RHOMB, 0.8)}
for sid, c in (("SL-L1", "L1"), ("SL-L2", "L2"), ("RF-SLAB", "RF"), ("RF-VOLUME", "RF")):
    e = dict(E[sid]); poly = Polygon(e["polygon"]).buffer(0)
    holes = [VOID[c]] + (WELLS.get(c, []) if sid != "RF-VOLUME" else [])
    for h in holes:
        poly = poly.difference(h)
    poly = max(parts(poly), key=lambda q: q.area)
    z1 = e.get("z_top", e.get("z1")); z0 = z1 - e["thickness"] if "thickness" in e else e["z0"]
    e.update(mesh=prism_h(poly, z0, z1), mesh_rep=True,
             source=e["source"] + "; V3: holes for stair wells (estimated) and light-well void/skylight (CIU photo 2, position estimated)")
    NEW.append(e)
REPLACED = {"SL-L1", "SL-L2", "RF-SLAB", "RF-VOLUME"}

# void upstands (solid white, ~1.1 m) + dark shadow-gap trim at L1, L2 (photo 2)
for c in ("L1", "L2"):
    z = lvl[c]["z"]
    ring = RHOMB.buffer(0.15, join_style="mitre").difference(RHOMB)
    add(f"LW-{c}-UPSTAND", "railing", "image-derived", prism_h(ring, z, z + 1.1), c, SRC_PHOTO2, material="interior_white")
    trim = RHOMB.buffer(0.02, join_style="mitre").difference(RHOMB)
    add(f"LW-{c}-TRIM", "trim", "image-derived", prism_h(trim, z - SLAB_T - 0.06, z - SLAB_T + 0.04), c, SRC_PHOTO2, material="shadow_gap")
# shaft lining from L2 ceiling to the skylight in the raised roof volume, narrowing (photo 2 shows inclined planes)
zb, zt = lvl["L2"]["z"] + CH, E["RF-VOLUME"]["z1"]
lo, hi = list(RHOMB.exterior.coords)[:4], list(scaled(RHOMB, 0.8).exterior.coords)[:4]
lining = MB()
for i in range(4):
    j = (i + 1) % 4
    o1, o2 = (lambda p: tuple(cen + (np.array(p) - cen) * 1.04))(lo[i]), (lambda p: tuple(cen + (np.array(p) - cen) * 1.04))(lo[j])
    h1, h2 = (lambda p: tuple(cen + (np.array(p) - cen) * 1.05))(hi[i]), (lambda p: tuple(cen + (np.array(p) - cen) * 1.05))(hi[j])
    lining.add(hexa([(*lo[i], zb), (*lo[j], zb), (*o2, zb), (*o1, zb)], [(*hi[i], zt), (*hi[j], zt), (*h2, zt), (*h1, zt)]))
add("LW-SHAFT", "shaft_lining", "image-derived", lining.out(), "L2", SRC_PHOTO2 + "; narrowing shaft height/shape estimated", material="interior_white")
add("LW-SKYLIGHT", "skylight", "estimated", prism_h(scaled(RHOMB, 0.84), zt - 0.02, zt + 0.03), "RF",
    "skylight over the light well: bright opening in CIU photo 2 + raised central roof volume in CIU tour drone panoramas; glazing type/size ESTIMATED",
    material="glass")

# ----------------------------------------------------------------------------- partitions with openings, doors
SRC_WALL = SRC_LAYOUT + "; V3 partitions regenerated on every cell boundary with door/stair openings; thickness 150 mm estimated"
new_doors = []
for c in CODES:
    L = lvl[c]; z, fh = L["z"], L["fh"]
    inner, corr = L["inner"], L["corr"]
    core = inner.buffer(-0.1)
    lines = [Polygon(e["polygon"]).exterior for e in L["cells"]] + [corr.exterior]
    net = unary_union(lines).intersection(core)
    walls = net.buffer(0.075, cap_style="flat", join_style="mitre").intersection(inner)
    cuts = []  # (polygon, head height, door element or None)
    for d in L["doors"]:
        if d.get("exterior"):
            continue
        cuts.append((Polygon(d["polygon"]).buffer(0.12, cap_style="flat", join_style="mitre"), z + 2.1, d))
    for e in L["cells"]:  # stair openings (no leaf) / WC + unallocated doors (new, estimated)
        cell = Polygon(e["polygon"])
        edge = cell.exterior.intersection(corr.buffer(0.12))
        edge = max((g2 for g2 in getattr(edge, "geoms", [edge]) if g2.geom_type == "LineString"), key=lambda q: q.length, default=None)
        if edge is None or edge.length < 2.5:
            continue
        if e["type"] == "stair":
            S = STAIRS[(int(e["id"][-1]), c if c != "L2" else "L1")]
            mid = frame_pt(S, (S["a0"] + S["a1"]) / 2, S["te"])
            dd = edge.project(shapely.Point(mid)); w = 2.2
            seg = shapely.ops.substring(edge, max(0, dd - w / 2), min(edge.length, dd + w / 2))
            cuts.append((seg.buffer(0.2, cap_style="flat"), z + 2.4, None))
        elif e["type"] in ("toilet", "unallocated"):
            fr = (0.3, 0.7) if e["type"] == "toilet" else (0.5,)
            for j, q in enumerate(fr):
                seg = shapely.ops.substring(edge, edge.length * q - 0.5, edge.length * q + 0.5)
                poly = seg.buffer(0.1, cap_style="flat")
                dn = {"id": f"DR-{c}-{e['id'].split('-', 2)[-1]}-{j}", "type": "door", "confidence": "estimated", "level": c,
                      "source": SRC_LAYOUT + "; V3 door added for access (position estimated)", "polygon": [list(p) for p in poly.exterior.coords][:-1],
                      "z0": z, "z1": z + 2.1, "exterior": False}
                new_doors.append(dn); cuts.append((poly.buffer(0.12, cap_style="flat", join_style="mitre"), z + 2.1, dn))
    if c == "L0":  # WC split M/F: dividing wall across the toilet cell
        wc = Polygon(E["WC-L0"]["polygon"]); wst = to_st(wc); s0, t0, s1, t1 = wst.bounds; sm = (s0 + s1) / 2
    cutu = unary_union([q for q, _, _ in cuts])
    solid = walls.difference(cutu)
    top = z + fh - SLAB_T
    for j, p in enumerate(de_hole(solid)):
        p = orient(shapely.set_precision(p, 1e-4), 1.0)
        if p.area < 0.03:
            continue
        add(f"PT3-{c}-{j:03d}", "partition", "estimated", R.prism(p, z, top), c, SRC_WALL, material="interior_wall",
            polygon=[list(q) for q in p.exterior.coords][:-1], z0=z, z1=top, ffl=z)
    for j, (q, head, _) in enumerate(cuts):
        for k2, p in enumerate(parts(walls.intersection(q))):
            add(f"LT3-{c}-{j:03d}-{k2}", "partition", "estimated", R.prism(orient(p, 1.0), head, top), c, SRC_WALL + " (lintel over opening)",
                material="interior_wall", polygon=[list(x) for x in p.exterior.coords][:-1], z0=head, z1=top, ffl=z)
    # WC: M/F dividing wall + cubicles + basins
    for wcid in [f"WC-{c}"]:
        wc = Polygon(E[wcid]["polygon"]); wst = to_st(wc); s0, t0, s1, t1 = wst.bounds
        sgn = away_sign(wc, corr); far = t1 if sgn > 0 else t0
        sm = (s0 + s1) / 2
        div = box(sm - 0.075, t0, sm + 0.075, t1).intersection(wst.buffer(-0.08))
        dw = Polygon([tuple(from_st(*p)) for p in div.exterior.coords])
        add(f"PT3-{c}-WCDIV", "partition", "estimated", R.prism(orient(dw, 1.0), z, z + fh - SLAB_T), c, SRC_WALL + " (WC split)",
            material="interior_wall", polygon=[list(q) for q in dw.exterior.coords][:-1], z0=z, z1=z + fh - SLAB_T, ffl=z)
        fx, cub = MB(), MB()
        wuse = wst.buffer(-0.12)

        def t_span(sv):  # (corridor-side t, far-side t) of the WC cell at station sv
            seg = LineString([(sv, t0 - 1), (sv, t1 + 1)]).intersection(wuse)
            ts = sorted(y for _, y in getattr(seg, "coords", [])) if seg.geom_type == "LineString" else []
            if not ts:
                return None, None
            return (ts[0], ts[-1]) if sgn > 0 else (ts[-1], ts[0])
        for side_s0, side_s1 in ((s0 + 0.4, sm - 0.3), (sm + 0.3, s1 - 0.4)):
            for a in np.arange(side_s0, side_s1 - 0.99, 1.0):
                tn_, tf_ = t_span(a + 0.5)
                if tn_ is None or abs(tf_ - tn_) < 4.0:
                    continue
                o = lambda d0, d1: (min(tf_ - sgn * d0, tf_ - sgn * d1), max(tf_ - sgn * d0, tf_ - sgn * d1))
                fx.add(obox(a + 0.31, a + 0.69, *o(0.0, 0.62), z, z + 0.42))                 # WC pan on the far wall
                cub.add(obox(a - 0.015, a + 0.015, *o(0.0, 1.55), z + 0.15, z + 2.0))       # cubicle side panel
                cub.add(obox(a, a + 1.0, *o(1.55, 1.58), z + 0.15, z + 2.0))                # cubicle front
                q = lambda d0, d1: (min(tn_ + sgn * d0, tn_ + sgn * d1), max(tn_ + sgn * d0, tn_ + sgn * d1))
                fx.add(obox(a, a + 1.0, *q(1.2, 1.75), z + 0.80, z + 0.86))                 # basin counter (inside, past the door swing)
        add(f"SAN-{c}", "sanitary", "estimated", fx.out(), c, SRC_FURN + "; WC pans + basin counters", material="ceramic")
        add(f"CUB-{c}", "furniture", "estimated", cub.out(), c, SRC_FURN + "; WC cubicle partitions", material="laminate_grey")


# door leaves + frames (timber veneer, photo 2); exterior corridor-end doors glazed
def door_mesh(d):
    p = Polygon(d["polygon"]); cs = list(p.exterior.coords)[:4]
    e0, e1 = np.array(cs[1]) - np.array(cs[0]), np.array(cs[2]) - np.array(cs[1])
    along, across = (e0, e1) if np.linalg.norm(e0) > np.linalg.norm(e1) else (e1, e0)
    w = float(np.linalg.norm(along)); ax = along / w; ay = np.array([-ax[1], ax[0]])
    o = np.array(p.centroid.coords[0]); z0, z1 = d["z0"], d["z1"]
    leaf, frame = MB(), MB()
    fw = 0.06; dep = 0.09
    frame.add(obox(-w / 2, -w / 2 + fw, -dep, dep, z0, z1, o, ax, ay)).add(obox(w / 2 - fw, w / 2, -dep, dep, z0, z1, o, ax, ay))
    frame.add(obox(-w / 2, w / 2, -dep, dep, z1 - fw, z1, o, ax, ay))
    if d.get("exterior"):
        leaf.add(obox(-w / 2 + fw, -0.01, -0.025, 0.025, z0, z1 - fw, o, ax, ay)).add(obox(0.01, w / 2 - fw, -0.025, 0.025, z0, z1 - fw, o, ax, ay))
    else:
        leaf.add(obox(-w / 2 + fw, w / 2 - fw, -0.022, 0.022, z0 + 0.01, z1 - fw, o, ax, ay))
        leaf.add(obox(w / 2 - fw - 0.12, w / 2 - fw - 0.08, -0.06, 0.06, z0 + 1.0, z0 + 1.04, o, ax, ay))  # lever handle
    return leaf.out(), frame.out()


for d in [e for e in M["elements"] if e["type"] == "door"] + new_doors:
    lf, fr = door_mesh(d)
    ext = bool(d.get("exterior"))
    base = {k: v for k, v in d.items() if k not in ("mesh",)}
    base.update(mesh=lf, mesh_rep=True, material="glass_dark" if ext else "timber_veneer",
                source=d["source"] + ("; leaf: glazed double door (estimated)" if ext else "; leaf/frame finish: timber veneer as in CIU photo 2"))
    NEW.append(base)
    add(d["id"] + "-FR", "door_frame", d["confidence"], fr, d["level"], "door frame: timber (CIU photo 2); profile estimated",
        material="alu" if ext else "timber_frame")

# ----------------------------------------------------------------------------- ceilings, floor finishes, lights, furniture
for c in CODES:
    L = lvl[c]; z = L["z"]
    ceil = L["inner"]
    for e in L["cells"]:
        if e["type"] == "stair":
            ceil = ceil.difference(Polygon(e["polygon"]).buffer(0.05))
    ceil = ceil.difference(RHOMB.buffer(0.15, join_style="mitre"))
    for j, p in enumerate(parts(ceil)):
        add(f"CL-{c}-{j}", "ceiling", "estimated", prism_h(p, z + CH, z + CH + 0.03), c,
            f"suspended/plastered ceiling at {CH:.2f} m clear (estimated, typical); white flat soffit as in CIU photo 2", material="ceiling_white")
    cf = L["corr"].difference(RHOMB) if c != "L0" else L["corr"]
    for j, p in enumerate(parts(cf)):
        add(f"FF-{c}-CORR-{j}", "floor_finish", "image-derived", prism_h(p, z, z + 0.012), c,
            "polished grey stone floor tiles in the corridor (CIU photo 2); tile size estimated 600x600", material="stone_polished")
    lights = MB()
    for s in np.arange(-70, 70, 3.0):  # corridor panels on the corridor mid-line
        ln = LineString([tuple(from_st(s, -60)), tuple(from_st(s, 60))]).intersection(L["corr"])
        for seg in getattr(ln, "geoms", [ln]):
            if seg.geom_type == "LineString" and seg.length > 2.0:
                m_ = np.array(seg.interpolate(0.5, normalized=True).coords[0])
                if RHOMB.buffer(0.6).contains(shapely.Point(m_)):
                    continue
                ms, mt = st(m_)
                lights.add(obox(ms - 0.6, ms + 0.6, mt - 0.15, mt + 0.15, z + CH - 0.03, z + CH))
    add(f"LF-{c}-CORR", "light_fixture", "estimated", lights.out(), c,
        "linear LED panels on the corridor centreline every 3 m (estimated; luminaire type/count not observed)", material="emissive_panel")

    for e in L["cells"]:
        if e["type"] not in ("room", "unallocated"):
            continue
        cell = Polygon(e["polygon"]); cst = to_st(cell); use = cst.buffer(-0.5)
        if use.is_empty:
            continue
        s0, t0, s1, t1 = cst.bounds
        rt = e.get("room_type", "Office (unallocated)")
        rid = e.get("room", e["id"])
        lt = MB()
        for s in np.arange(s0 + 1.2, s1 - 0.6, 2.4):
            for t in np.arange(t0 + 1.2, t1 - 0.6, 2.4):
                if use.buffer(-0.3).contains(shapely.Point(s, t)):
                    lt.add(obox(s - 0.3, s + 0.3, t - 0.3, t + 0.3, z + CH - 0.03, z + CH))
        add(f"LF-{c}-{rid}", "light_fixture", "estimated", lt.out(), c,
            "600x600 recessed LED panels on a 2.4 m grid (estimated; the audit reports LED retrofit, layout not observed)", material="emissive_panel")
        fu, eq = MB(), MB()
        fits = lambda x0, x1, y0, y1: use.contains(box(x0, y0, x1, y1))
        tc = (t0 + t1) / 2
        cap = int(e.get("capacity", 4))

        def chair(s, t, face):  # face = +1 chair faces +s (towards front at s_min means face=-1)
            fu.add(obox(s - 0.21, s + 0.21, t - 0.21, t + 0.21, z + 0.43, z + 0.47))
            sb = s + 0.19 * (-face)
            fu.add(obox(min(sb, sb - 0.04 * face), max(sb, sb - 0.04 * face), t - 0.21, t + 0.21, z + 0.47, z + 0.86))
            fu.add(obox(s - 0.03, s + 0.03, t - 0.03, t + 0.03, z, z + 0.43))

        def desk(x0, x1, y0, y1, h=0.75):
            fu.add(obox(x0, x1, y0, y1, z + h - 0.03, z + h))
            fu.add(obox(x0, x0 + 0.04, y0, y1, z, z + h - 0.03)); fu.add(obox(x1 - 0.04, x1, y0, y1, z, z + h - 0.03))

        if rt in ("Class", "Class (amphitheatre)", "Computer Lab"):
            seats, pc = 0, rt == "Computer Lab"
            # front = s_min side: whiteboard on the wall + teacher desk
            ts = [y for y in np.linspace(tc - 1.8, tc + 1.8, 5)]
            fr = max(cst.intersection(LineString([(s0 - 1, y), (s1 + 1, y)])).bounds[0] for y in ts)  # front wall face
            eq.add(obox(fr + 0.08, fr + 0.11, tc - 1.8, tc + 1.8, z + 0.9, z + 2.1))
            if fits(fr + 0.6, fr + 1.4, tc - 0.8, tc + 0.8):
                desk(fr + 0.7, fr + 1.4, tc - 0.8, tc + 0.8)
            s = fr + 2.4
            while s < s1 - 0.6 and seats < cap:
                for t in np.arange(t0 + 0.7, t1 - 0.7, 1.6 if not pc else 1.5):
                    if seats >= cap:
                        break
                    if fits(s, s + 0.5, t - 0.6, t + 0.6) and fits(s + 0.5, s + 1.0, t - 0.6, t + 0.6):
                        desk(s, s + 0.5 if not pc else s + 0.7, t - 0.6, t + 0.6)
                        for dt in (-0.3, 0.3):
                            chair(s + 0.75 if not pc else s + 0.95, t + dt, -1)
                            if pc:
                                eq.add(obox(s + 0.08, s + 0.12, t + dt - 0.25, t + dt + 0.25, z + 0.85, z + 1.2))
                        seats += 2
                s += 1.0 if not pc else 1.3
        elif rt in ("Lab", "Medical Lab", "Drawing", "Music Lab", "Meeting Hall"):
            big_t = rt == "Meeting Hall"
            for s in np.arange(s0 + 1.5, s1 - 1.5, 2.6):
                for t in np.arange(t0 + 1.6, t1 - 1.2, 2.4 if not big_t else 99):
                    L_ = 1.8 if not big_t else min(3.0, s1 - s0 - 2.0)
                    if fits(s - 0.45, s + 0.45, t - L_ / 2 - 0.5, t + L_ / 2 + 0.5):
                        desk(s - 0.45, s + 0.45, t - L_ / 2, t + L_ / 2)
                        for dt in np.arange(-L_ / 2 + 0.35, L_ / 2, 0.7):
                            chair(s - 0.7, t + dt, 1); chair(s + 0.7, t + dt, -1)
        # unallocated cells: left EMPTY (use unknown; V3 QA)
        if fu.v:
            add(f"FU-{c}-{rid}", "furniture", "estimated", fu.out(), c, SRC_FURN + f"; room type {rt}, capacity {cap}", material="furniture_mix",
                room=rid)
        if eq.v:
            add(f"EQ-{c}-{rid}", "furniture", "estimated", eq.out(), c, SRC_FURN + "; whiteboard / monitors", material="whiteboard", room=rid)
    for e in L["cells"]:
        if e["type"] in ("room", "toilet", "unallocated"):
            p = Polygon(e["polygon"]).buffer(-0.075)
            mat = "ceramic_floor" if e["type"] == "toilet" else "vinyl_floor"
            add(f"FF-{c}-{e['id'].split('-', 2)[-1]}", "floor_finish", "estimated", prism_h(max(parts(p), key=lambda q: q.area), z, z + 0.01), c,
                "room floor finish (not observed; vinyl/ceramic assumed)", material=mat)

# ----------------------------------------------------------------------------- context massing (illustrative)
for e in M["elements"]:
    if e["type"] == "context":
        p = Polygon(e["outline"]).buffer(0)
        if p.centroid.distance(shapely.Point(0, 0)) < 260:
            add(e["id"] + "-MASS", "context_massing", "estimated", R.prism(orient(max(parts(p), key=lambda q: q.area), 1.0), 0, 9.0), None,
                e["source"].split(";")[0] + "; height UNKNOWN -> 9 m illustrative massing (render only, not a building element)", material="context_grey")

# ----------------------------------------------------------------------------- assemble
drop = {e["id"] for e in M["elements"] if e["type"] in ("partition", "stair", "door")} | REPLACED
elements = [e for e in M["elements"] if e["id"] not in drop] + NEW
M3 = dict(M); M3["elements"] = elements
M3["meta"] = dict(M["meta"]); M3["meta"]["version"] = "V3 (scripts/v3_detail.py)"
M3["meta"]["v3_lightwell_rhombus"] = [list(p) for p in RHOMB.exterior.coords][:-1]
M3["meta"]["v3_stairs"] = {f"{k}-{c}": {kk: vv for kk, vv in s.items() if kk != "poly"} for (k, c), s in STAIRS.items()}
json.dump(M3, open(P / "data" / "processed" / "eh_model_v3.json", "w"), default=float)
from collections import Counter
print("V3 elements:", len(elements), "new:", len(NEW), Counter(e["type"] for e in NEW))
if "--no-ifc" not in sys.argv:
    print("IFC ->", R.build_ifc(M3, P / "models" / "EH_DigitalTwin_V3.ifc"))
