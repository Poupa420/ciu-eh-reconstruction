"""Independent technical QA of the V4 deliverables.   .venv/bin/python scripts/v4/validate_v4.py [--json] [SNAPSHOT_DIR]     --json: element files, registers and paper only, while models and energy are being rebuilt

Reads the final IFC, GLB and .blend files with its own parsers and recomputes everything; imports none of the builders.
Writes data/processed/v4/validation_v4.json. Exit code 1 if a check of severity high or medium fails."""
import collections, csv, hashlib, itertools, json, math, pathlib, re, struct, subprocess, sys, tempfile
import ifcopenshell, ifcopenshell.geom, ifcopenshell.util.element as ue, ifcopenshell.util.placement as up, ifcopenshell.validate
import numpy as np
from pyproj import Geod, Transformer
from shapely import affinity
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

P = pathlib.Path(__file__).resolve().parents[2]; JSON_ONLY = "--json" in sys.argv; ARGS = [a for a in sys.argv[1:] if a != "--json"]; A = pathlib.Path(ARGS[0]).resolve() if ARGS and __name__ == "__main__" else P   # A: the repo, or a snapshot with the same folders
D = A / "data/processed/v4"; M = A / "models"; R = A / "reports"
J = lambda n: json.load(open(D / n))
ORIGIN = (538041.0, 3897717.0); CLASSES = {"VERIFIED", "IMAGE-DERIVED", "INFERRED", "ESTIMATED", "ILLUSTRATIVE", "MISSING"}
RES = []


def check(q, name, ok, detail="", severity="high"):
    RES.append(dict(question=q, check=name, ok=bool(ok), severity=severity, detail=detail)); return bool(ok)


def none(q, name, bad, severity="high", n=60):
    """passes when the list of offenders is empty"""
    bad = list(bad); return check(q, name, not bad, {"count": len(bad), "items": bad[:n]} if bad else "0", severity)


# ---------------------------------------------------------------- geometry helpers
def vol(v, t): return abs(float(np.einsum("ij,ij->i", v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum() / 6)) if len(t) else 0.


def summary(v, t): return dict(lo=v.min(0), hi=v.max(0), vol=vol(v - v.min(0), t), v=v, t=t)


def plan(g):
    """plan outline of a mesh (union of its projected triangles)"""
    if "plan" not in g:
        q = [Polygon(x) for x in g["v"][:, :2][g["t"]]]; q = [x for x in q if x.area > 1e-7]
        g["plan"] = unary_union([x.buffer(1e-4) for x in q]) if q else MultiPoint(g["v"][:, :2]).convex_hull.buffer(1e-4)
    return g["plan"]


def inside(pts, g):
    """ray parity along a slightly tilted z axis"""
    s = np.array([[1, 0, .00137], [0, 1, .00071]]); xy = lambda a: a[:, :2] - a[:, 2:] * s[:, 2]
    a, b, c = (xy(g["v"])[g["t"][:, i]] for i in range(3)); za, zb, zc = (g["v"][g["t"][:, i], 2] for i in range(3)); p = xy(pts)[:, None]
    d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); ok = abs(d) > 1e-12; dd = np.where(ok, d, 1)
    q = p - a; w1 = (q[..., 0] * (c[:, 1] - a[:, 1]) - q[..., 1] * (c[:, 0] - a[:, 0])) / dd; w2 = ((b[:, 0] - a[:, 0]) * q[..., 1] - (b[:, 1] - a[:, 1]) * q[..., 0]) / dd
    hit = ok & (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1) & (za + w1 * (zb - za) + w2 * (zc - za) > pts[:, 2:]); return hit.sum(1) % 2 == 1


# ---------------------------------------------------------------- readers
def read_ifc(path):
    f = ifcopenshell.open(path); out = {}
    it = ifcopenshell.geom.iterator(ifcopenshell.geom.settings(USE_WORLD_COORDS=True), f, 4, exclude=("IfcOpeningElement",)); ok = it.initialize(); shp = {}
    while ok:
        s = it.get(); shp[s.guid] = (np.array(s.geometry.verts).reshape(-1, 3), np.array(s.geometry.faces, int).reshape(-1, 3), [(m.name, m.transparency if m.has_transparency else 0.) for m in s.geometry.materials]); ok = it.next()
    for x in f.by_type("IfcProduct"):
        if x.is_a("IfcSpatialElement") and not x.is_a("IfcSpace") or x.is_a("IfcOpeningElement"): continue
        ps = {r.RelatingPropertyDefinition.Name: {q.Name: q.NominalValue.wrappedValue for q in r.RelatingPropertyDefinition.HasProperties} for r in x.IsDefinedBy if r.is_a("IfcRelDefinesByProperties") and r.RelatingPropertyDefinition.is_a("IfcPropertySet")}   # ue.get_psets overwrites a property called "id"
        ev, el = ps.get("EH_Evidence", {}), ps.get("EH_Element", {}); mat = ue.get_material(x); c = ue.get_container(x) or ue.get_aggregate(x)
        g = summary(*shp[x.GlobalId][:2]) if x.GlobalId in shp else None
        out[el.get("id") or x.GlobalId] = dict(cls=x.is_a(), g=g, style=shp.get(x.GlobalId, (0, 0, []))[2], mat=(mat.Description if mat else None), cont=c.Name if c else None, ev=ev, el=el, host=[r.RelatingOpeningElement.VoidsElements[0].RelatingBuildingElement.Tag for r in getattr(x, "FillsVoids", ())])
    return f, out


def read_glb(path):
    b = path.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]; out = {}
    def acc(i):
        a = j["accessors"][i]; bv = j["bufferViews"][a["bufferView"]]; dt = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        return np.frombuffer(bin_, dt, a["count"] * k, bv.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        vs, ts, ms, k = [], [], [], 0
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(float); vs.append(v); ts.append(acc(p["indices"]).astype(int).reshape(-1, 3) + k); k += len(v); m = j["materials"][p["material"]]
            ms.append((m["name"], m.get("alphaMode", "OPAQUE") != "OPAQUE" or m["pbrMetallicRoughness"].get("baseColorFactor", [1] * 4)[3] < 1 or any("transmission" in e or "volume" in e for e in m.get("extensions", {}))))
        v = np.vstack(vs) + nd.get("translation", [0, 0, 0]); assert not {"rotation", "scale", "matrix", "children"} & set(nd)
        out[nd["name"]] = dict(g=summary(np.c_[v[:, 0], -v[:, 2], v[:, 1]], np.vstack(ts)), mats=ms, x=nd.get("extras", {}))
    return j, out


BL = r'''
import bpy, json, sys, numpy as np
o = {"obj": {}, "images": [[i.name, i.filepath, bool(i.packed_file), list(i.size)] for i in bpy.data.images], "texts": [t.name for t in bpy.data.texts], "libs": [l.filepath for l in bpy.data.libraries], "scene": {k: str(v) for k, v in bpy.context.scene.items()}}
def see_through(m):
    outs = [n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"]; todo, seen = list(outs), set(); bad = False
    while todo:
        n = todo.pop()
        if n.name in seen: continue
        seen.add(n.name); bad |= n.type in ("BSDF_TRANSPARENT", "BSDF_GLASS", "BSDF_REFRACTION")
        if n.type == "BSDF_PRINCIPLED": bad |= any(bool(n.inputs[k].is_linked) or n.inputs[k].default_value != d for k, d in (("Alpha", 1.), ("Transmission Weight", 0.)))
        skip = {0: 2, 1: 1}.get(n.inputs[0].default_value) if n.type == "MIX_SHADER" and not n.inputs[0].links else None   # a constant 0 or 1 switches one branch off
        todo += [l.from_node for k, i in enumerate(n.inputs) if k != skip for l in i.links]
    return bool(bad or m.surface_render_method == "BLENDED")
st = {m.name: see_through(m) for m in bpy.data.materials}
for x in bpy.data.objects:
    if x.type != "MESH": o["obj"][x.name] = {"type": x.type}; continue
    me = x.data; me.calc_loop_triangles(); assert x.parent is None; W = np.array(x.matrix_basis);   # matrix_world is stale in hidden collections
    v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    t = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3); q = v - v.min(0)
    o["obj"][x.name] = {"type": "MESH", "lo": v.min(0).tolist(), "hi": v.max(0).tolist(), "vol": abs(float(np.einsum("ij,ij->i", q[t[:, 0]], np.cross(q[t[:, 1]], q[t[:, 2]])).sum() / 6)),
        "mats": [[s.material.name, st[s.material.name]] for s in x.material_slots], "x": {k: x[k] for k in x.keys() if isinstance(x[k], (str, int, float))}}
json.dump(o, open(sys.argv[-1], "w"))
'''


def read_blend(path):
    with tempfile.TemporaryDirectory() as t:
        (pathlib.Path(t) / "d.py").write_text(BL)
        r = subprocess.run(["blender", "-b", str(path), "--python-exit-code", "1", "--python", f"{t}/d.py", "--", f"{t}/o.json"], capture_output=True, text=True); assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        return json.load(open(f"{t}/o.json"))


# ---------------------------------------------------------------- checks
def q3_shading(I, E, G, B):
    glazed = {i for i, e in I.items() if e["mat"] == "glass_clear"}; shade = [i for i, e in I.items() if e["cls"] == "IfcShadingDevice"]
    tr = lambda i: max((t for _, t in I[i]["style"]), default=0.)
    none("Q3", f"IFC: {len(shade)} IfcShadingDevice, none with glass or transparency", [i for i in shade if I[i]["mat"] in (None, "glass_clear") or tr(i) > 0])
    none("Q3", "IFC: every shelf, sill, ledge and eave is an IfcShadingDevice", [i for i in I if re.match(r"EX-(SHELF|SILL|LEDGE|EAVE)-", i) and i not in shade])
    none("Q3", f"IFC: glass only on glazing elements ({len(glazed)})", [i for i in I if (i in glazed) != (I[i]["el"]["role"] == "glazing") or (tr(i) > 0) != (i in glazed)] + [i for i in glazed if I[i]["cls"] not in ("IfcWindow", "IfcDoor", "IfcCurtainWall")])
    none("Q3", "IFC: open sashes are IfcWindow, never shading", [i for i in I if "-SASH-" in i and I[i]["cls"] != "IfcWindow"])
    for k in G:
        for kind, src in (("glb", {i: x["mats"] for i, x in G[k].items()}), ("blend", {i: x["mats"] for i, x in B[k]["obj"].items() if x["type"] == "MESH" and i in I})):
            see = {i for i, m in src.items() if any(t for _, t in m)}; nm = f"{k}.{kind}"
            none("Q3", f"{nm}: every IfcShadingDevice opaque", [i for i in shade if i in see or i not in src])
            none("Q3", f"{nm}: see-through material only on glazing", sorted(i for i in see if I[i]["el"]["role"] != "glazing" and I[i]["cls"] != "IfcSpace"), "high" if k == "VisualTwin" else "medium", 5)
            if k == "VisualTwin": none("Q3", f"{nm}: all glazing see-through", [i for i in glazed if i not in see])


def q5_levels(f, I, E, lev, scan):
    z = {**lev["ffl"], "RF": lev["roof_slab_top"]}; names = {"Ground floor": "L0", "First floor": "L1", "Second floor": "L2", "Roof": "RF"}; S = {i: x for i, x in I.items() if x["cls"] != "IfcSpace"}
    top = lambda i: float(I[i]["g"]["hi"][2]); bot = lambda i: float(I[i]["g"]["lo"][2]); near = lambda a, b, t=.005: abs(a - b) <= t
    none("Q5", "storey elevation and placement = levels.json", [s.Name for s in (f.by_type("IfcBuildingStorey") if f else ()) if not near(s.Elevation, z[names[s.Name]], 1e-6) or not near(up.get_local_placement(s.ObjectPlacement)[2, 3], z[names[s.Name]], 1e-6)])
    none("Q5", "storey heights add up", [k for k, a, b in (("L0-L1", "L0", "L1"), ("L1-L2", "L1", "L2"), ("L2-RF", "L2", "RF")) if not near(z[b] - z[a], lev["storey_height"], 1e-6)])
    none("Q5", "element container = its level", [i for i, x in I.items() if x["cls"] != "IfcSpace" and (names.get(x["cont"], "EXT")) != E[i]["level"]])
    none("Q5", "floor slab tops = FFL", [i for i in I if re.match(r"INT-L\d-SLAB", i) and not near(top(i), z[i[4:6]])])
    check("Q5", "roof slab top", near(top("EX-ROOF-SLAB"), z["RF"]), top("EX-ROOF-SLAB"))
    pt = {i: round(top(i), 3) for i in I if i.startswith("EX-PARAPET")}; hi = max(top(i) for i in I if re.match(r"EX-(PARAPET|EAVE|CLAD)", i))
    check("Q5", f"highest facade edge = parapet_top {lev['parapet_top']} (+-0.06)", near(hi, lev["parapet_top"], .06), dict(highest=round(hi, 3), parapet_elements=sorted(set(pt.values()))), "low")
    m = {q["id"]: q["value_m"] for q in scan["measurements"]}; H = {"Corridor": m["ceil_corridor_B"], "room": m["ceil_room_B"]}; bad = []
    for i in I:
        k = re.match(r"INT-(L\d)-CEIL-(.+)", i)
        if k and k[2] != "Seating": h = bot(i) - z[k[1]]; bad += [(i, round(h, 3))] if min(abs(h - v) for v in H.values()) > .01 or k[2] == "Corridor" and not near(h, H["Corridor"], .01) else []
        if k and top(i) > z[{"L0": "L1", "L1": "L2", "L2": "RF"}[k[1]]] - .3 + .001: bad.append((i, "inside the slab above"))
    none("Q5", "ceilings at a scanned clear height and below the slab", bad)
    # stairs: recomputed from the solids, the stated z_range is only compared
    nx = {"L0": "L1", "L1": "L2"}; bad, riser = [], {}
    fl = collections.defaultdict(dict)
    for i in I:
        k = re.match(r"INT-(L\d)-STAIR-(\w+)-(F1|F2|LAND)$", i)
        if k: fl[k[2], k[1]][k[3]] = i
    for (s, l), d in fl.items():
        a, b, c = d["F1"], d["F2"], d["LAND"]; r = lev["storey_height"] / E[a]["risers"]; riser[f"{s} {l}"] = round(r, 4)
        if E[a]["n_risers"] + E[b]["n_risers"] != E[a]["risers"]: bad.append((s, l, "riser sum"))
        if not near(bot(a), z[l]): bad.append((s, l, "start", bot(a)))
        if not near(top(a) + r, top(c), .01): bad.append((s, l, "lower flight to landing", top(a), top(c)))
        if not near(top(b) + r, z[nx[l]], .01): bad.append((s, l, "upper flight to floor", top(b)))
        gap = [plan(I[p]["g"]).distance(plan(I[c]["g"])) for p in (a, b)]; bad += [(s, l, "flight off its landing", [round(g, 3) for g in gap])] if max(gap) > .02 else []
        sp = I.get(f"INT-{l}-SPACE-Stair_{s}"); out = max((plan(I[p]["g"]).difference(plan(sp["g"]).buffer(.05)).area for p in (a, b, c)), default=9) if sp else 9; bad += [(s, l, "outside its stair space, m2", round(out, 2))] if out > .05 else []
    names_ = {s for s, _ in fl}; none("Q5", f"{len(names_)} stairs join L0-L1-L2, flights meet landing and floors", bad + [(s, "missing storey") for s in names_ if {(s, "L0"), (s, "L1")} - set(fl)])
    check("Q5", "riser 0.15-0.18 m", all(.15 <= r <= .18 for r in riser.values()), sorted(set(riser.values())))
    # connected to the building, not buried, not outside
    ids = list(S); lo = np.array([S[i]["g"]["lo"] for i in ids]); hi_ = np.array([S[i]["g"]["hi"] for i in ids]); T = .03; par = list(range(len(ids)))
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a in range(len(ids)):
        for b in np.where((lo <= hi_[a] + T).all(1) & (hi_ >= lo[a] - T).all(1))[0]:
            if b > a and root(a) != root(b) and plan(S[ids[a]]["g"]).distance(plan(S[ids[b]]["g"])) <= T: par[root(b)] = root(a)
    main = collections.Counter(root(a) for a in range(len(ids))).most_common(1)[0][0]   # ponytail: contact = plan distance plus z-range overlap within 3 cm, not a face test
    none("Q5", "no floating element (contact graph, 3 cm)", [i for a, i in enumerate(ids) if root(a) != main])
    bad = []
    for a, i in enumerate(ids):
        g = S[i]["g"]; c = g["v"][g["t"]]; n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); A = np.linalg.norm(n, axis=1); k = A > 1e-9; r = np.random.default_rng(a); j = r.choice(np.where(k)[0], 60, p=A[k] / A[k].sum()); w = r.dirichlet((1, 1, 1), 60)
        p = np.einsum("ij,ijk->ik", w, c[j]) - .004 * n[j] / A[j, None]
        for b in np.where((lo <= hi_[a]).all(1) & (hi_ >= lo[a]).all(1))[0]:
            if b != a and (q := inside(p, S[ids[b]]["g"]).mean()) > .5: bad.append((i, ids[b], round(float(q), 2)))
    none("Q5", "no element buried in another (more than half of its skin inside)", bad, "medium")
    fp = Polygon(J("footprint.json")["v4_adopted"]["outline"]); why = {"SHELF": 1.0, "SILL": .6, "LEDGE": 1.0, "EAVE": 1.0, "SASH": .7, "CLAD": .35, "LOGGIA-BOX": .45, "WALL": .12, "FRAME": .12, "GLZ": .12, "STEP": 3., "LANDING-SW": 2.5,
        "STEP-SW-CHEEK": 5.3}; bad = []   # low walls beside the porch steps: their drops at x = 410 and 530 px in CIU photo 1, cast onto the SW wall line, lie 0.1 and 3.5 m past the corner; the last piece is visible to about x = 610 px = 5.2 m
    for i, x in S.items():
        d = max(Point(p).distance(fp) for p in np.unique(x["g"]["v"][:, :2].round(3), axis=0)); lim = max((v for k, v in why.items() if i.startswith("EX-" + k)), default=.05)
        if d > lim and E[i]["level"] != "EXT": bad.append((i, round(d, 2)))
    none("Q5", "outside the outline only: projections, steps, site items (limits per kind)", bad)


def q67_spaces(I, E, lev, reg):
    Sp = {i: x for i, x in I.items() if x["cls"] == "IfcSpace"}; fp = Polygon(J("footprint.json")["v4_adopted"]["outline"]); P_ = {i: plan(x["g"]).buffer(-2e-4) for i, x in Sp.items()}; bad = []
    for a, b in itertools.combinations(Sp, 2):
        dz = min(Sp[a]["g"]["hi"][2], Sp[b]["g"]["hi"][2]) - max(Sp[a]["g"]["lo"][2], Sp[b]["g"]["lo"][2])
        if dz > .01 and P_[a].intersects(P_[b]) and (A := P_[a].intersection(P_[b]).area) > .02: bad.append((a, b, f"{A:.2f} m2 x {dz:.2f} m"))
    none("Q6", f"{len(Sp)} spaces: no 3-D overlap", bad)
    none("Q6", "spaces inside the outline", [(i, round(q.difference(fp).area, 2)) for i, q in P_.items() if q.difference(fp).area > .02])
    walls = {l: unary_union([plan(x["g"]) for i, x in I.items() if x["cls"] == "IfcWall" and E[i]["level"] == l and x["el"].get("role") != "roof"]) for l in ("L0", "L1", "L2")}
    wz = [(E[i]["level"], x["g"]) for i, x in I.items() if x["cls"] == "IfcWall" and x["el"].get("role") != "roof"]; hit = lambda i: unary_union([plan(g) for l, g in wz if l == E[i]["level"] and min(g["hi"][2], Sp[i]["g"]["hi"][2]) - max(g["lo"][2], Sp[i]["g"]["lo"][2]) > .01])
    none("Q6", "spaces do not run through walls (plan and height)", [(i, round(A, 2)) for i, q in P_.items() if (A := q.intersection(hit(i)).area) > .1], "medium")
    none("Q6", "net area property = plan area of the solid (1 %)", [(i, E[i]["net_area_m2"], round(P_[i].area, 1)) for i in Sp if E[i]["net_area_m2"] > 0 and abs(E[i]["net_area_m2"] - P_[i].area) > max(.01 * P_[i].area, .1)], "medium")
    # access: which two spaces does each door really touch
    graph, drs = collections.defaultdict(set), {}
    for i, x in I.items():
        if x["cls"] != "IfcDoor" or not i.startswith("INT"): continue
        l = E[i]["level"]; q = plan(x["g"]).minimum_rotated_rectangle.buffer(.12); near_ = sorted(((P_[s].intersection(q).area, s) for s in Sp if E[s]["level"] == l and "Void" not in s and P_[s].intersects(q)), reverse=True)[:2]
        drs[i] = [s for A, s in near_ if A > .02]
        if len(drs[i]) == 2: graph[drs[i][0]].add(drs[i][1]); graph[drs[i][1]].add(drs[i][0])
    none("Q6", f"{len(drs)} interior doors each join two spaces", [(i, s) for i, s in drs.items() if len(s) != 2 and not re.search("LIFTDOOR|CLOSETDOOR", i)]); none("Q6", "each closet door under a landing lies in exactly one space, the stair it names", [(i, s) for i, s in drs.items() if "CLOSETDOOR" in i and [E[a]["name"] for a in s] != [E[i]["opens_to"]]]); none("Q6", "lift doors stand in an opening of their wall", [i for i in drs if "LIFTDOOR" in i and not I[i]["host"]], "low")
    none("Q6", "door joins the two spaces it names", [(i, s) for i, s in drs.items() if len(s) == 2 and {E[a]["name"] for a in s} != {E[i]["room"], E[i]["opens_to"]}], "medium")
    lift = {i for i in Sp if E[i]["name"] == "Lift"}; open_ = ("Corridor", "Lobby", "Seating", "Seating ledge", "Recess") ; lone, via = [], []
    for l in ("L0", "L1", "L2"):
        core = {i for i in Sp if E[i]["level"] == l and (E[i]["name"] in open_ or E[i]["name"].startswith(("Stair", "Void")))}; todo = [i for i in core if E[i]["name"] in open_]; seen = set(todo)   # lobby, seating, recess: open to the corridor, tested below
       
        while todo:
            for b in graph[a := todo.pop()] - seen: seen.add(b); todo.append(b)
        for i in Sp:
            if E[i]["level"] == l and i not in core | lift and i not in seen: lone.append(i)
            elif E[i]["level"] == l and i not in core and not any(E[b]["name"] in open_ for b in graph[i]) and i not in lift: via.append((i, sorted(graph[i])))
    none("Q6", "every room reaches the corridor through doors", lone); none("Q6", "rooms whose only door leads through another room", via, "low")
    bad = []   # open spaces have no door: they must touch the corridor over at least 0.9 m with no wall between
    for i in Sp:
        if E[i]["name"] in open_[1:3] + open_[4:] or E[i]["name"].startswith("Stair"):
            l = E[i]["level"]; cor = P_[f"INT-{l}-SPACE-Corridor"]; via_ = [P_[s] for s in Sp if E[s]["level"] == l and s != i and E[s]["name"] in open_]
            free = max(((P_[i].buffer(.12).intersection(c.buffer(.12))).difference(walls[l]).area / .24 for c in via_), default=0)
            if free < .9: bad.append((i, f"free opening about {free:.2f} m"))
    none("Q6", "stairs, lobby, seating and recess open to the corridor (0.9 m)", bad, "medium")
    # voids
    V = {(l, k): P_[f"INT-{l}-SPACE-Void_{k}"] for l in ("L1", "L2") for k in range(3)}; roof = plan(I["EX-ROOF-SLAB"]["g"]); bad = []
    for k in range(3):
        a, b = V["L1", k], V["L2", k]; bad += [(k, "L2 void outside L1 void", round(b.difference(a).area, 2))] if b.difference(a.buffer(.01)).area > .02 else []
        for l in ("L1", "L2"):
            for i in I:
                if re.match(rf"INT-{l}-SLAB", i) and (A := plan(I[i]["g"]).intersection(V[l, k]).area) > .02: bad.append((k, i, "slab in void", round(A, 2)))
        if (A := roof.intersection(b).area) > .02 and not (sk := plan(I[f"INT-RF-SKYGLASS-{k}"]["g"])).buffer(.05).contains(b): bad.append((k, "skylight does not cover the L2 void", round(b.difference(sk).area, 2)))
        if (A := roof.intersection(plan(I[f"INT-RF-SKYGLASS-{k}"]["g"]).buffer(-.35)).area) > .05: bad.append((k, "roof slab under the skylight", round(A, 2)))
    none("Q7", "three voids nest L1 > L2 > skylight, slabs and roof open", bad)
    for l in ("L1", "L2"):
        h = unary_union([plan(I[i]["g"]) for i in I if re.match(rf"INT-{l}-SLAB", i)]); bad = [(i, round(A, 2)) for i in I if re.match(rf"INT-L{int(l[1]) - 1}-STAIR-\w+-F[12]$", i) and (A := plan(I[i]["g"]).intersection(h).area) > .05]
        none("Q7", f"{l} slab open over the flights below", bad)
    st = {k[1] for i in I if (k := re.match(r"INT-L0-STAIR-(\w+)-F1", i))}; n = next(r for r in reg if r["element"] == "Ground-floor stairs")
    check("Q7", "stair count = register", len(st) == int(n["value"]), dict(model=sorted(st), register=n["value"], register_class=n["class"], conflict=n["conflicts"], evidence={f"{l} {k}": E[f"INT-{l}-STAIR-{k}-F1"]["confidence"] for l in ("L0", "L1") for k in sorted(st)}))


def q9_trace(I, E, src):
    ids = {s["id"]: s for s in src}; need = ("confidence", "sources", "method", "uncertainty_m")
    none("Q9", "every element has confidence, sources, method, uncertainty (JSON and IFC)", [i for i in I if any(not E[i].get(k) for k in need) or any(not I[i]["ev"].get(k) for k in need) or E[i]["confidence"] not in CLASSES])
    none("Q9", "IFC evidence = JSON evidence", [i for i in I if I[i]["ev"].get("confidence") != E[i]["confidence"] or I[i]["ev"].get("sources", "").split(", ") != E[i]["sources"]])
    miss = collections.Counter(s for e in E.values() for s in e["sources"] if s not in ids); none("Q9", "every source id resolves in source_register.json", [f"{s} ({n} elements)" for s, n in miss.items()])
    unused = {"MISSING", "EMPTY", "NOT USABLE", "NOT PROCESSED", "DUPLICATE", "IDENTITY ONLY"}; none("Q9", "no element cites an empty or unusable source", [i for i, e in E.items() if any(ids.get(s, {}).get("status") in unused for s in e["sources"])])
    none("Q9", "no VERIFIED element without a measurement source", [i for i, e in E.items() if e["confidence"] == "VERIFIED" and not {"SCAN-A", "SCAN-B", "TEAM-SURVEY", "TOUR-MEAS"} & set(e["sources"])])
    none("Q9", "upper-floor rooms, partitions, doors, stairs not above ESTIMATED", [i for i, e in E.items() if re.match(r"INT-L[12]-(SPACE-(EH|L\d-U|WC|Stair|Corridor)|WALL|DOOR|STAIR|SLAB)", i) and e["confidence"] not in ("ESTIMATED", "ILLUSTRATIVE", "MISSING")])
    none("Q9", "other upper-floor interior elements above ESTIMATED (review by hand)", [(i, e["confidence"]) for i, e in E.items() if re.match(r"INT-(L[12]|RF)", i) and e["confidence"] not in ("ESTIMATED", "ILLUSTRATIVE", "MISSING")], "info")
    none("Q9", "IMAGE-DERIVED or VERIFIED elements do not call themselves assumed or not visible", [(i, e["method"][:90]) for i, e in E.items() if e["confidence"] in ("VERIFIED", "IMAGE-DERIVED") and re.search(r"assumed|not visible|existence", e["method"])], "low")
    v = J("footprint.json")["v4_adopted"]["vertices"]; bad = []
    for i, e in E.items():
        if k := re.match(r"EX-(WALL-L\d|PARAPET|EAVE)-E(\d\d)$", i):
            u = max(v[int(k[2])]["uncertainty_m"], v[(int(k[2]) + 1) % len(v)]["uncertainty_m"])
            if e["uncertainty_m"] < u: bad.append((i, e["uncertainty_m"], f"outline vertex {u}"))
    none("Q9", "wall position uncertainty not smaller than the outline vertex it stands on", bad, "medium", 60)


def q10_solids(I, E):
    bad, spikes = [], []
    for i, e in E.items():
        if e.get("prism"):
            raw = Polygon(e["prism"]["poly"]); a = raw.buffer(-1e-3, join_style="mitre").buffer(1e-3, join_style="mitre")   # drops zero-width spikes
            if not raw.is_valid or raw.convex_hull.hausdorff_distance(a.convex_hull) > .05: spikes.append(i)
            a, b = a.convex_hull, MultiPoint(e["g"]["v"][:, :2]).convex_hull; d = a.hausdorff_distance(b)
            if d > .01: bad.append((round(d, 3), i))
    none("Q10", "element JSON: prism and mesh describe the same solid (1 cm)", sorted(bad, reverse=True), "medium", 90); none("Q10", "element JSON: prism outlines are valid polygons", spikes, "low")
    lv = ("L0", "L1", "L2"); ov = {}
    for l in lv:
        W = {i: plan(I[i]["g"]) for i in I if re.match(rf"EX-WALL-{l}-E\d\d$", i)}; ov.update({f"{a} / {b}": round(A, 3) for a, b in itertools.combinations(W, 2) if (A := W[a].intersection(W[b]).area) > .002})
    none("Q10", "external walls are mitred, not overlapping, at the corners (m2)", ov.items(), "low")


def q10_ifc_blend(f, I, E, G, B):
    ref = {i: x["g"] for i, x in I.items()}; fmt = lambda x: x.get("g") or (dict(lo=np.array(x["lo"]), hi=np.array(x["hi"]), vol=x["vol"]) if x.get("type") == "MESH" else None)
    aids = {"Horizon_ground"} | {i for k in B for i, x in B[k]["obj"].items() if x["type"] in ("CAMERA", "LIGHT")}; spaces = {i for i, x in I.items() if x["cls"] == "IfcSpace"}
    for nm, X in [(f"{k}.glb", G[k]) for k in G] + [(f"{k}.blend", B[k]["obj"]) for k in B] + [("exterior/interior.json", {i: dict(g=e["g"]) for i, e in E.items()})]:
        want = set(I) - (spaces if nm.startswith("Visual") else set()); none("Q10", f"{nm}: same element ids as the IFC ({len(want)})", sorted(want ^ (set(X) - aids)))
        box_, v_ = [], []
        for i in want & set(X):
            a, b = fmt(X[i]), ref[i]; d = max(abs(a["lo"] - b["lo"]).max(), abs(a["hi"] - b["hi"]).max())
            if d > .01: box_.append((round(float(d), 3), i))
            if abs(a["vol"] - b["vol"]) > .01 * max(a["vol"], b["vol"]) + 1e-6: v_.append((i, round(a["vol"], 4), round(b["vol"], 4)))
        none("Q10", f"{nm}: bounding boxes within 1 cm of the IFC", sorted(box_, reverse=True), "medium", 80); none("Q10", f"{nm}: volumes within 1 %", v_, "medium")
    none("Q10", "fills: every hosted window or door part sits in an opening of its host", [i for i, e in E.items() if e.get("host") and not e.get("surface_mounted") and I[i]["host"] != [e["host"]] and I[e["host"]]["cls"] != "IfcCurtainWall"], "medium")   # panes of a free-standing glazed frame: no wall, so no opening; next line
    none("Q10", "panes of a glazed frame stay inside the box of that frame (5 cm)", [i for i, e in E.items() if e.get("host") and I[e["host"]]["cls"] == "IfcCurtainWall" and ((I[i]["g"]["lo"] < I[e["host"]]["g"]["lo"] - .05).any() or (I[i]["g"]["hi"] > I[e["host"]]["g"]["hi"] + .05).any())], "medium")
    mc, = f.by_type("IfcMapConversion"); crs = mc.TargetCRS
    check("Q10", "IfcMapConversion and CRS", (mc.Eastings, mc.Northings) == ORIGIN and crs.Name == "EPSG:32636" and (mc.XAxisAbscissa, mc.XAxisOrdinate, mc.Scale or 1.) == (1., 0., 1.), dict(E=mc.Eastings, N=mc.Northings, H=mc.OrthogonalHeight, crs=crs.Name))
    w = next(e for e in json.load(open(P / "data/raw/osm/near_buildings_detail.json"))["elements"] if e.get("id") == 690488226)["geometry"]; T = Transformer.from_crs(32636, 4326, always_xy=True); geod = Geod(ellps="WGS84"); fp = J("footprint.json")["v4_adopted"]
    dist = [min(geod.inv(*T.transform(x + mc.Eastings, y + mc.Northings), n["lon"], n["lat"])[2] for n in w) for x, y in fp["outline"]]; moved = [v["moved_m"] for v in fp["vertices"]]
    none("Q10", "outline corner -> lon/lat = OSM way 690488226 (1 cm, except the declared moved kink)", [(k, round(d, 3), m) for k, (d, m) in enumerate(zip(dist, moved)) if abs(d - m) > .02])
    wall = unary_union([plan(I[i]["g"]) for i in I if re.match(r"EX-(WALL-L1-E\d\d|CLAD-SW-LEFT-L1)$", i)]); c = [wall.distance(Point(p)) for p in fp["outline"]]
    check("Q10", "IFC first-floor walls and SW cladding reach every outline corner (0.26 m: the SW white field is recessed 0.25 m)", max(c) < .26, round(max(c), 3), "medium")
    lon, lat = T.transform(ORIGIN[0], ORIGIN[1]); g = Transformer.from_crs(4326, 32636, always_xy=True); a, b = g.transform(lon, lat), g.transform(lon, lat + 1e-4); u = np.subtract(b, a); u /= np.linalg.norm(u); ctx = next(c for c in f.by_type("IfcGeometricRepresentationContext", False)); tn = ctx.TrueNorth.DirectionRatios
    check("Q10", "TrueNorth = grid convergence (0.05 deg)", abs(math.degrees(math.atan2(u[0], u[1]) - math.atan2(tn[0], tn[1]))) < .05, dict(model=[round(x, 5) for x in tn[:2]], computed=u.round(5).tolist()), "medium")


def express(f):
    """runs the EXPRESS rules shipped with ifcopenshell with plain asserts and an own loop (its runner needs pytest); then the schema check"""
    scope = {}; exec(compile((pathlib.Path(ifcopenshell.__file__).parent / "express/rules" / f"{f.schema_identifier}.py").read_text(), "rules", "exec"), scope); S = ifcopenshell.settings; bad, n = collections.Counter(), 0
    S.unpack_non_aggregate_inverses = S.compare_instances_by_value = True
    try:
        for r in [r for r in scope.values() if isinstance(r, type) and getattr(r, "SCOPE", "") in ("file", "entity")]:
            for x in [f] if r.SCOPE == "file" else f.by_type(r.TYPE_NAME):
                n += 1
                try: r()(x)
                except Exception as e: bad[f"{r.__name__}: {type(e).__name__}"] += 1
    finally: S.unpack_non_aggregate_inverses = S.compare_instances_by_value = False
    none("Q10", f"IFC: EXPRESS rules hold ({n} entity and file rule calls; value-type rules not run)", bad.items()); log = ifcopenshell.validate.json_logger(); ifcopenshell.validate.validate(f, log); none("Q10", "IFC: valid against the schema", [str(x["message"])[:150] for x in log.statements])


def read_idf(path):
    out = collections.defaultdict(list)
    for o in re.sub(r"!.*", "", path.read_text()).split(";"):
        x = [w.strip() for w in o.replace("\n", " ").split(",")]; out[x[0].lower()].append(x[1:])
    return out


def q11_energy(E):
    r = J("energy_results.json"); runs = r["runs"]; flux = J("energy_surface_flux.json"); sha = lambda n: hashlib.sha256((D / n).read_bytes()).hexdigest()
    none("Q11", "energy results were calculated on the current geometry files", [n for n, h in r["meta"]["input_sha256"].items() if h != sha(n)] + [n for n, h in flux["meta"]["input_sha256"].items() if h != sha(n)], "medium")
    none("Q11", f"{len(runs) + len(r['ladder_v3_to_v4'])} runs without severe or fatal errors", [n for q in (runs, r["ladder_v3_to_v4"]) for n, x in q.items() if x["severe"] or x["fatal"] or x["returncode"]])
    for n, roof in (("A_as_audited", 1.867), ("B_measures_claimed_2023", .335)):
        d = read_idf(A / f"energy/model/v4/runs/{n}/model.idf"); res = {m[0]: float(m[2]) / float(m[3]) for m in d["material"]} | {m[0]: float(m[2]) for m in d["material:nomass"]}
        U = {c[0]: 1 / (sum(res[l] for l in c[1:]) + (.14 if c[0] == "ROOF" else .17)) for c in d["construction"] if all(l in res for l in c[1:])}; w = d["windowmaterial:simpleglazingsystem"][0]
        check("Q11", f"run {n}: roof U {roof}, wall U 1.41, window U 3.34 recomputed from the layers", abs(U["ROOF"] - roof) < .005 and abs(U["EXT_WALL"] - 1.41) < .005 and float(w[1]) == 3.34, {**U, "window": w})
        use = {"Roof": {"ROOF"}, "Wall": {"EXT_WALL"}, "Floor": {"INT_FLOOR"}}; none("Q11", f"run {n}: outdoor surfaces use the matching construction, soil contact the ground floor", [x[0] for x in d["buildingsurface:detailed"] if x[5] == "Outdoors" and x[2] not in use[x[1]] or (x[5] == "Ground") != (x[2] == "GROUND_FLOOR")])
        hv = {h[0] for h in d["hvactemplate:zone:idealloadsairsystem"]}; un = {z[0] for z in d["zone"]} - hv
        check("Q11", f"run {n}: at least one unconditioned zone on every storey, without heating, cooling or people", {z[:2] for z in un} == {"L0", "L1", "L2"} and not un & {p[1] for p in d["people"]}, sorted(un))
        none("Q11", f"run {n}: shading surfaces are opaque (no transmittance schedule)", [x[0] for x in d["shading:building:detailed"] if x[1]])
        ids = [x[0] for x in d["shading:building:detailed"]]; none("Q11", f"run {n}: every shelf, ledge, eave and parapet shades the model", [i for i in E if re.match(r"EX-(SHELF|LEDGE|EAVE|PARAPET-E)", i) and not any(k == i or k.startswith(i + "_") for k in ids)], "medium")
        gt = list(map(float, d["site:groundtemperature:buildingsurface"][0][:12])); check("Q11", f"run {n}: soil temperature under the slab within 15-25 C (EnergyPlus guidance)", min(gt) >= 15 and max(gt) <= 25, gt, "low")
    a = runs["A_as_audited"]["area"]; none("Q11", "zones add up to the storey outline", [(k, x, a["outline_m2"][k]) for k, x in a["by_level"].items() if abs(sum(x.values()) - a["outline_m2"][k]) > 1])
    core = {k: unary_union([plan(e["g"]) for e in E.values() if e["role"] == "space" and e["level"] == k and not e["conditioned"]]).area for k in a["by_level"]}
    none("Q11", "unconditioned zone area agrees with the interior spaces (10 %; L1 also holds the double-height seating, which has no space there)", [(k, a["by_level"][k]["unconditioned"], round(c)) for k, c in core.items() if abs(a["by_level"][k]["unconditioned"] / c - 1) > .10], "low")
    ok = {"wall": ("IfcWall", "IfcCurtainWall"), "roof": ("IfcSlab",), "ground_floor": ("IfcSlab",)}; none("Q11", "heat flow is attached to elements of the right class", [(x["id"], x["element"]) for x in flux["surfaces"] if x["id"] not in E or x["element"] in ok and (E[x["id"]]["ifc"] not in ok[x["element"]] or E[x["id"]]["role"] == "glazing") or x["element"] in ("window", "skylight") and E[x["id"]]["role"] != "glazing"])
    none("Q11", "electricity = load / COP", [n for n, x in runs.items() for c in (2, 3, 4) if abs(x["results"][f"cooling_elec_kWh_COP{c}"] - x["results"]["cooling_load_kWh"] / c) > 1])
    t = (R / "V4_HISTORICAL_ENERGY_AUDIT.md").read_text(); none("Q11", "energy report has no empty tables or unfilled markers", re.findall(r"@@\w+@@", t) + re.findall(r"<!-- auto:(\w+) -->\s*<!-- /auto -->", t))
    c = [x["results"]["cooling_load_kWh"] for x in runs.values()]; m = re.search(r"\*\*([\d,]+) to ([\d,]+) kWh/yr of cooling", t); q = [float(x.replace(",", "")) for x in m.groups()] if m else None
    check("Q11", "the cooling range quoted in the report covers every run, actual weather years included", q and q[0] <= min(c) + 1 and q[1] >= max(c) - 1, dict(quoted=q, runs=[min(c), max(c)]), "low"); check("Q11", "report says it is not calibrated", "Not calibrated" in t)


def q12_audit():
    pdf = P / "data/raw/web/energy_lit/akhgar2023_jsp_20714.pdf"   # local, not in the repo
    if not pdf.exists(): return check("Q12", "audit paper available locally", False, str(pdf.relative_to(P)), "low")
    t = re.sub(r"\s+", " ", subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout)
    none("Q12", "audit paper: roof U current 1.867, recommended 0.335; 500 kW chiller COP 2, 600 kW VRF COP > 4; 1148 CFL", [x for x in (r"Current Roof U-Value\s+Recommended Roof U-Value", r"RSI 2\.6 1\.867 0\.335", r"500kW water-cooled chiller system that had a COP of 2", r"600kW gas- operated VRF system with a COP of more than 4", r"switch 1148 CFLs to LED") if not re.search(x, t)])
    dT = 104838 / 1.867 / 2762; u = [38868 / 1357 / dT, 87718 / 1292 / dT, 18835 / 2762 / dT]   # load table of the paper, an image: read by eye
    check("Q12", "wall 1.41, window 3.34 and roof 0.335 follow from the load table", abs(u[0] - 1.41) < .01 and abs(u[1] - 3.34) < .01 and abs(u[2] - .335) < .002, u)
    m = {r["claim_id"]: r for r in csv.DictReader(open(R / "EH_ENERGY_EVIDENCE_MATRIX.csv"))}; none("Q12", "evidence matrix keeps existing and recommended states apart", [i for i, v, w in (("E01", "1.867", "existing"), ("E02", "0.335", "recommended"), ("E22", "1148", "decided"), ("E28", "2", "previous")) if m[i]["value"] != v or w not in m[i]["recommended_or_implemented"]])


def registers(I, E, reg, lev):
    T = {r["element"]: r for r in reg}; num = lambda k: float(T[k]["value"]); fp = J("footprint.json")["v4_adopted"]; tour = J("tour_registration.json"); im = J("interior.json")["meta"]; m = {q["id"]: q["value_m"] for q in J("scan_metrology.json")["measurements"]}; q = lambda i: plan(I[i]["g"]).area
    cor = Polygon(tour["polygons_local"]["corridor"]).area; stairs = sum(q(i) for i in I if i.startswith("INT-L0-SPACE-Stair")); lst = [e["published_net_area_m2"] for e in E.values() if e.get("published_net_area_m2")]
    kink = [float(x) for x in re.findall(r"-?\d+\.\d+", T["First SE kink, V4"]["value"])]; c0 = [i for i in E if i == "INT-L0-SPACE-Corridor"][0]; grab = lambda pat, t: float(q_[1]) if (q_ := re.search(pat, t)) else math.nan   # a figure no longer quoted is skipped
    rows = [("outline area OSM", num("Footprint area, OSM"), Polygon(J("footprint.json")["osm"]["outline"]).area, .1), ("outline area V4", num("Footprint area, V4 adopted"), Polygon(fp["outline"]).area, .1), ("kink x", kink[0], fp["outline"][2][0], .005), ("kink y", kink[1], fp["outline"][2][1], .005),
            ("storey", num("Storey height"), lev["storey_height"], .001), ("roof slab", num("Roof slab top"), lev["roof_slab_top"], .001), ("parapet", num("Parapet top"), lev["parapet_top"], .001), ("corridor trace area", num("Corridor area, ground floor"), cor, .5),
            ("corridor area of the interior model quoted in the register", grab(r"interior model ([\d.]+)", T["Corridor area, ground floor"]["conflicts"]), q(c0), 1.), ("ground-floor stair area, model", num("Ground-floor stair area, model"), stairs, 1.), ("EH111 model area quoted", grab(r"model ([\d.]+)", T["EH111 net area"]["conflicts"]), q("INT-L0-SPACE-EH111"), .5),
            ("tour rotation", num("Tour registration"), tour["rotation_deg"], .01), ("tour rms", float(T["Tour registration"]["uncertainty"].split()[1]), tour["rms_m"], .005), ("corridor clear height", num("Corridor clear height"), m["ceil_corridor_B"], .006), ("room A clear", num("Classroom clear height, room A"), m["ceil_room_A"], .006),
            ("room B clear", num("Classroom clear height, room B"), m["ceil_room_B"], .006), ("door height", num("Door height, over frame"), m["door_height_B"], .006), ("void rise", num("Hall void ceiling above lower hall ceiling"), m["void_rise_B"], .006), ("window sill A", num("Window sill above floor, room A"), m["win_sill_A"], .006),
            ("window head B", num("Window head above floor, room B"), m["win_head_B"], .006), ("three storeys x outline", grab(r"3 x V4 outline = ([\d,]+)", T["Reported floor area"]["conflicts"].replace(",", "", 1)), 3 * Polygon(fp["outline"]).area, 1.)]
    ffl = [float(x) for x in T["FFL L0 / L1 / L2"]["value"].split("/")]; rows += [(f"FFL {k}", a, lev["ffl"][k], .001) for k, a in zip(("L0", "L1", "L2"), ffl)]
    none("REG", f"dimension register = JSON / model ({len(rows)} values)", [(n, "register", a, "found", round(float(b), 3)) for n, a, b, t in rows if abs(a - b) > t], "medium")
    none("REG", "published copy of the dimension register = data copy", [] if (R / "V4_DIMENSION_REGISTER.csv").read_text() == (D / "dimension_register.csv").read_text() else ["differ"], "medium")
    md = (R / "V4_SOURCE_REGISTER.md").read_text(); S = J("source_register.json")["sources"]; rows = {r.split("|")[1].strip(): r for r in md.splitlines() if r.startswith("| ") and r.count("|") > 9}; none("REG", f"source register .md = .json ({len(S)})", [s["id"] for s in S if s["id"] not in rows or s["status"] not in rows[s["id"]] or s["proves"] not in rows[s["id"]]] + [k for k in rows if k not in {s["id"] for s in S} | {"Id"}], "medium")
    none("REG", "registers cite known source ids", sorted({s for r in reg for s in r["source_ids"].split(";") if s not in {x["id"] for x in S} | {"none", ""}}), "medium")
    un = list(csv.DictReader(open(R / "V4_UNCERTAINTY_REGISTER.csv"))); t = {r["item"]: r for r in un}; w = im["corridor_trace_outside_exterior_walls_m2"]; a = grab(r"([\d.]+) m2 of traced", " ".join(r["range"] for r in un))
    lo, hi = map(float, re.search(r"(\d+)-(\d+) m2", next(r["range"] for k, r in t.items() if k.startswith("Conditioned area")).replace("unconditioned ", "")).groups()); un0 = [sum(q(i) for i in I if i.startswith("INT-L0-SPACE") and E[i].get("conditioned") is False and (s or "Stair" not in i)) for s in (0, 1)]
    none("REG", "uncertainty register = current model", ([("corridor trace inside the porch, m2", a, "model", sum(x["m2"] for x in w))] if abs(a - sum(x["m2"] for x in w)) > .5 else []) + ([("unconditioned L0 without / with stairs, m2", (lo, hi), "model", [round(x) for x in un0])] if abs(lo - un0[0]) > 5 or abs(hi - un0[1]) > 5 else []), "medium")


def privacy(B, gltf):
    git = lambda *a: subprocess.run(["git", *a], cwd=P, capture_output=True, text=True, check=True).stdout.split("\n")[:-1]; new = sorted({n for n in git("ls-files", "-o", "--exclude-standard") + git("diff", "--name-only", "HEAD") if (P / n).exists()}); home = pathlib.Path.home(); own = {"scripts/v4/validate_v4.py", "data/processed/v4/validation_v4.json", "reports/V4_QA_TECHNICAL.md"}
    pats = {"absolute home path": re.compile(rb"/(?:home|Users)/[A-Za-z0-9_.-]+"), "e-mail": re.compile(rb"[A-Za-z0-9._%+-]{2,}@[A-Za-z0-9-]{2,}\.(?:com|org|net|edu|cy|tr|io)\b"), "token": re.compile(rb"(?:gh[pousr]_|sk-|AKIA)[A-Za-z0-9_-]{16,}"), "phone": re.compile(rb"(?<![\w.])\+(?:90|357)[ \d-]{8,}")}
    extra = P / "inputs/private/qa_names.txt"   # optional ignored word list, one per line: names never appear in this script
    if extra.exists(): pats["private word"] = re.compile(b"|".join(re.escape(w) for w in extra.read_bytes().split(b"\n") if w.strip()), re.I)
    bad = []
    for n in new:
        if n in own or n.startswith("viewer/v4/three/"): continue
        b = (P / n).read_bytes()
        if b[:4] == b"\x28\xb5\x2f\xfd": b = subprocess.run(["zstd", "-dcq", str(P / n)], capture_output=True).stdout
        for k, r in pats.items():
            if h := {x.decode(errors="replace").replace(home.name, "<user>") for x in r.findall(b)}: bad.append((n, k, sorted(h)[:4]))
    none("PRIV", f"no private strings in {len(new)} new or changed files (text, IFC, GLB, unpacked .blend)", bad, "medium")
    link = [(n, u) for n in new if n.endswith(".md") for u in re.findall(r"\]\(([^)#\s]+)", (P / n).read_text()) if "://" not in u and not u.startswith("mailto:") and not ((P / n).parent / u).exists()]; none("REG", "links in the new or changed reports lead to a file", link, "medium")
    raw = re.compile(r"\.(sql|eso|mtr|eio|audit|shd|bnd|rdd|mdd|mtd|dbg|expidf|end)$"); none("PRIV", "no raw EnergyPlus output would be added", [n for n in new if raw.search(n)], "low", 8)
    none("PRIV", "nothing from inputs/ or data/raw would be added", [n for n in new if n.startswith(("inputs/", "data/raw/"))])
    img = [(k, i) for k in B for i in B[k]["images"]] + [(k, i.get("name")) for k in gltf for i in gltf[k].get("images", [])]; none("PRIV", "embedded images are only generated textures; no external files, texts, libraries", [(k, i) for k, i in img if not str(i[0] if isinstance(i, list) else i).startswith("tex_") or isinstance(i, list) and (i[1] or not i[2])] + [(k, B[k]["texts"], B[k]["libs"]) for k in B if B[k]["texts"] or B[k]["libs"]])
    h = (M / "EH_EngineeringBIM_V4.ifc").read_text()[:2000]; check("PRIV", "IFC header names no author", bool(re.search(r"FILE_NAME\('[^']*','[^']*',\(''\),\(''\)", h)), re.search(r"FILE_NAME.*", h)[0], "medium")


def main_json(E):
    """the same checks with the element files standing in for the IFC"""
    lev, reg = J("levels.json"), list(csv.DictReader(open(R / "V4_DIMENSION_REGISTER.csv"))); st = {"L0": "Ground floor", "L1": "First floor", "L2": "Second floor", "RF": "Roof"}
    I = {i: dict(cls=e["ifc"], g=e["g"], el=e, cont=st.get(e["level"]), host=[e["host"]] if e.get("host") and not e.get("surface_mounted") else [], ev={**e, "sources": ", ".join(e["sources"])}) for i, e in E.items()}
    none("Q3", "shading elements have no glass material, glass only on glazing", [i for i, e in E.items() if ("glass" in e["material"]) != (e["role"] == "glazing") and (e["role"] == "shading" or "glass" in e["material"])])
    return (("Q5", q5_levels, (None, I, E, lev, J("scan_metrology.json"))), ("Q6", q67_spaces, (I, E, lev, reg)), ("Q9", q9_trace, (I, E, J("source_register.json")["sources"])), ("Q10", q10_solids, (I, E)), ("Q12", q12_audit, ()), ("REG", registers, (I, E, reg, lev)))


def main():
    fz = [l.split() for l in (D / "geometry_freeze.sha256").read_text().splitlines() if l.strip()]; none("FILES", f"geometry_freeze.sha256 ({len(fz)} files) still matches", [n for h, n in fz if hashlib.sha256((D / n).read_bytes()).hexdigest() != h])
    E = {e["id"]: e for n in ("exterior.json", "interior.json") for e in J(n)["elements"]}
    for e in E.values(): e["g"] = summary(np.array(e["mesh"]["v"], float), np.array(e["mesh"]["f"], int))
    if JSON_ONLY: todo = main_json(E)
    else:
        miss = [n for n in ("EH_EngineeringBIM_V4.ifc", "EH_EngineeringBIM_V4.blend", "EH_EngineeringBIM_V4.glb", "EH_VisualTwin_V4.blend", "EH_VisualTwin_V4.glb") if not (M / n).exists()]; none("FILES", "five model files exist", miss)
        t = {n: (M / n).stat().st_mtime for n in ("EH_EngineeringBIM_V4.ifc", "EH_EngineeringBIM_V4.blend", "EH_VisualTwin_V4.blend", "EH_VisualTwin_V4.glb")}; none("FILES", "models newer than the frozen geometry", [n for n, x in t.items() if x < max((D / n2).stat().st_mtime for n2 in ("exterior.json", "interior.json"))], "low")
        f, I = read_ifc(M / "EH_EngineeringBIM_V4.ifc"); none("FILES", "every IFC product has geometry and an element id", [i for i, x in I.items() if x["g"] is None or i not in E])
        gl = {k: read_glb(M / f"EH_{k}_V4.glb") for k in ("EngineeringBIM", "VisualTwin")}; G = {k: v[1] for k, v in gl.items()}; B = {k: read_blend(M / f"EH_{k}_V4.blend") for k in G}
        if not none("FILES", "IFC and element JSON hold the same ids (otherwise rebuild the models)", sorted(set(E) ^ set(I))):
            both = set(E) & set(I); E = {i: E[i] for i in E if i in both}; I = {i: I[i] for i in I if i in both}; keep = both | {"Horizon_ground"}   # still compare what can be compared
            G = {k: {i: x for i, x in v.items() if i in keep} for k, v in G.items()}; [B[k].update(obj={i: x for i, x in B[k]["obj"].items() if i in keep or x["type"] != "MESH"}) for k in B]
        lev, reg = J("levels.json"), list(csv.DictReader(open(R / "V4_DIMENSION_REGISTER.csv")))
        todo = (("Q3", q3_shading, (I, E, G, B)), ("Q5", q5_levels, (f, I, E, lev, J("scan_metrology.json"))), ("Q6", q67_spaces, (I, E, lev, reg)), ("Q9", q9_trace, (I, E, J("source_register.json")["sources"])), ("Q10", q10_ifc_blend, (f, I, E, G, B)), ("Q10", express, (f,)), ("Q11", q11_energy, (E,)), ("Q12", q12_audit, ()), ("Q10", q10_solids, (I, E)), ("REG", registers, (I, E, reg, lev)), ("PRIV", privacy, (B, {k: v[0] for k, v in gl.items()})))
    for q, fn, a in todo:
        try: fn(*a)
        except Exception as x: check(q, f"{fn.__name__} ran to the end", False, f"{type(x).__name__}: {x}")   # one crash must not hide the other sections
    fails = [r for r in RES if not r["ok"] and r["severity"] in ("high", "medium")]
    json.dump(dict(generated_by="scripts/v4/validate_v4.py", scope="JSON files only" if JSON_ONLY else "all files", elements=len(E), checks=len(RES), failed_high_or_medium=len(fails), results=RES), open(D / "validation_v4.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    for r in RES: print("ok  " if r["ok"] else f"{r['severity'].upper():6}", r["question"], r["check"], "" if r["ok"] else json.dumps(r["detail"], default=lambda o: o.item() if hasattr(o, "item") else str(o))[:420])
    print(f"{len(RES)} checks, {len(fails)} high/medium failures"); return 1 if fails else 0


if __name__ == "__main__": sys.exit(main())
