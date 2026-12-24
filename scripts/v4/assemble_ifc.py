"""V4 element files -> models/EH_EngineeringBIM_V4.ifc (IFC4).   .venv/bin/python scripts/v4/assemble_ifc.py [--no-check]

Also the one place for the material table and the element loader (blender_v4.py imports both; ifcopenshell is only imported in main).
Walls carry their net tessellated body plus IfcOpeningElement voids, so applying the voids must not change the volume (checked)."""
import json, pathlib, sys, uuid
from collections import Counter

P = pathlib.Path(__file__).resolve().parents[2]
D = P / "data/processed/v4"
LEV = json.load(open(D / "levels.json"))
ORIGIN = (538041.0, 3897717.0)
# key: (sRGB hex, roughness, metallic, IFC category, label)
MAT = {
    "white_render": ("ECEBE6", .85, 0, "render", "White render"), "grey_metal_panel": ("8F9BAB", .42, 0, "metal", "Grey-blue metal panel (painted)"),
    "white_shelf_concrete": ("EFEEEA", .75, 0, "concrete", "White painted shelf"), "grey_shelf_metal": ("A9AEB5", .4, 0, "metal", "Grey shelf (painted metal)"),
    "glass_clear": ("DCE8E8", .03, 0, "glass", "Clear glazing"), "alu_frame": ("B4B8BC", .35, 0, "aluminium", "Aluminium frame (coated)"),
    "alu_dark": ("54585C", .4, 0, "aluminium", "Dark aluminium frame (coated)"), "blind_white": ("E9E5DB", .9, 0, "textile", "Pale blind fabric"),
    "terrazzo_grey": ("8E8A83", .12, 0, "stone", "Polished grey floor"), "wall_white": ("E9E8E4", .8, 0, "plaster", "White wall paint"),
    "dado_beige": ("E2DED5", .7, 0, "plaster", "Beige dado"), "skirting_dark": ("4A4A4A", .5, 0, "stone", "Dark skirting"), "skirting_stone": ("989389", .35, 0, "stone", "Grey stone skirting"),
    "steel_brushed": ("B4B4B2", .38, 1, "steel", "Brushed stainless steel"),
    "door_white": ("E4E3DE", .5, 0, "wood", "White door"), "door_timber": ("B08D62", .5, 0, "wood", "Timber veneer"),
    "ceiling_white": ("F0F0EE", .9, 0, "gypsum", "White ceiling"), "shadow_gap_black": ("0A0A0A", .7, 0, "gypsum", "Black shadow gap"),
    "stair_stone": ("A5A5A3", .3, 0, "stone", "Stair stone"), "balustrade_white": ("ECEBE7", .7, 0, "plaster", "White balustrade"),
    "roof_membrane": ("B09F87", .9, 0, "bitumen", "Roof membrane"), "granite_sill": ("77777A", .3, 0, "stone", "Granite sill"),
    "paving": ("BDBAB2", .85, 0, "concrete", "Paving"), "grass": ("6C7049", .95, 0, "earth", "Grass"),
    "equipment_grey": ("9FA3A6", .5, 0, "steel", "Equipment"), "sign_red": ("8C1F2B", .5, 0, "metal", "Red sign"),
    "lettering_black": ("141414", .5, 0, "metal", "Black lettering")}


def rgb(key): h = MAT[key][0]; return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def load():
    """All element files that exist; a missing discipline is reported, not fatal."""
    out = []
    for n in ("exterior", "interior"):
        f = D / f"{n}.json"
        if not f.exists(): print("MISSING", f.name, "- continuing without it"); continue
        out += [{**e, "discipline": n} for e in json.load(open(f))["elements"]]
    ids = Counter(e["id"] for e in out); assert max(ids.values()) == 1, [i for i, n in ids.items() if n > 1]
    for e in out: assert e["material"] in MAT and e["level"] in ("L0", "L1", "L2", "RF", "EXT"), e["id"]
    return out


def express_ready():
    """ifcopenshell's EXPRESS rule runner imports pytest only to word its assert messages; without pytest a stand-in puts the failed expression there, and every rule still runs."""
    import ast, importlib.util, types
    if importlib.util.find_spec("_pytest"): return "messages by pytest"
    def rewrite(mod, source):
        for q in ast.walk(mod):
            if isinstance(q, ast.Assert) and q.msg is None: q.msg = ast.copy_location(ast.Constant(ast.unparse(q.test)), q)
    m = types.ModuleType("_pytest"); m.assertion = types.SimpleNamespace(rewrite=types.SimpleNamespace(rewrite_asserts=rewrite)); sys.modules["_pytest"] = m
    return "pytest NOT INSTALLED: built-in stand-in used, all rules run, shorter messages"


def main():
    import numpy as np, ifcopenshell, ifcopenshell.api, ifcopenshell.guid, ifcopenshell.util.element as ue
    from shapely.geometry import Polygon, MultiPoint
    from shapely.ops import unary_union
    api = ifcopenshell.api.run
    els = load(); byid = {e["id"]: e for e in els}
    f = api("project.create_file", version="IFC4")
    gid = lambda s: ifcopenshell.guid.compress(uuid.uuid5(uuid.NAMESPACE_URL, "ciu-eh-v4/" + s).hex)
    new = f.create_entity
    floats = lambda p: [float(c) for c in p]
    pt = lambda p: new("IfcCartesianPoint", floats(p))
    dz, dx = new("IfcDirection", (0., 0., 1.)), new("IfcDirection", (1., 0., 0.))
    ax = lambda o: new("IfcAxis2Placement3D", pt(o), dz, dx)
    place = lambda o, rel=None: new("IfcLocalPlacement", rel, ax(o))

    proj = api("root.create_entity", f, ifc_class="IfcProject", name="CIU Education and Humanities building - V4 reconstruction")
    proj.GlobalId = gid("project"); proj.Description = "Reconstruction from public, photographic and scan evidence; not a survey. See EH_Evidence on every element."
    api("unit.assign_unit", f, units=[api("unit.add_si_unit", f, unit_type=u) for u in ("LENGTHUNIT", "AREAUNIT", "VOLUMEUNIT", "PLANEANGLEUNIT")])
    ctx = api("context.add_context", f, context_type="Model")
    body = api("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)
    tn = json.load(open(P / "data/processed/eh_model_v3.json"))["meta"]["true_north_local_xy"]; ctx.TrueNorth = new("IfcDirection", floats(tn))
    crs = new("IfcProjectedCRS", Name="EPSG:32636", Description="WGS 84 / UTM zone 36N", GeodeticDatum="WGS84", MapProjection="UTM", MapZone="36N",
              MapUnit=next(u for u in f.by_type("IfcSIUnit") if u.UnitType == "LENGTHUNIT"))
    new("IfcMapConversion", ctx, crs, ORIGIN[0], ORIGIN[1], 0.0, 1.0, 0.0, 1.0)   # height is local: 0.00 = grade at the SW corner, no national datum known

    def spatial(cls, name, key, z=0., parent=None):
        s = api("root.create_entity", f, ifc_class=cls, name=name); s.GlobalId = gid(key)
        s.ObjectPlacement = place((0, 0, z), parent.ObjectPlacement if parent else None)
        return s
    site = spatial("IfcSite", "CIU Haspolat campus", "site"); bld = spatial("IfcBuilding", "Education and Humanities (EH)", "building", 0., site)
    zs = {**LEV["ffl"], "RF": LEV["roof_slab_top"]}
    st = {k: spatial("IfcBuildingStorey", n, k, zs[k], bld) for k, n in (("L0", "Ground floor"), ("L1", "First floor"), ("L2", "Second floor"), ("RF", "Roof"))}
    for k, s in st.items(): s.Elevation = float(zs[k])
    agg = lambda par, kids: new("IfcRelAggregates", gid("agg" + par.GlobalId), None, None, None, par, kids)   # raw: the api call deletes placements that share a direction
    agg(proj, [site]); agg(site, [bld]); agg(bld, list(st.values()))
    cont = {**st, "EXT": site}; zs["EXT"] = 0.

    mats, style = {}, {}
    for k in sorted({e["material"] for e in els}):
        mats[k] = new("IfcMaterial", MAT[k][4], k, MAT[k][3])
        c = new("IfcColourRgb", None, *rgb(k))
        style[k] = new("IfcSurfaceStyle", MAT[k][4], "BOTH", [new("IfcSurfaceStyleRendering", c, .75 if k == "glass_clear" else 0., ReflectanceMethod="NOTDEFINED")])

    vol = lambda v, t: float(np.einsum("ij,ij->i", v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum() / 6)
    ring = lambda r, o: new("IfcPolyline", [new("IfcCartesianPoint", (float(x - o[0]), float(y - o[1]))) for x, y in (list(r)[:-1] if tuple(r[0]) == tuple(r[-1]) else r)] )

    def extrude(poly, o, z0, z1):
        def closed(r): pl = ring(list(r.coords), o); pl.Points = (*pl.Points, pl.Points[0]); return pl
        holes = [closed(h) for h in poly.interiors]
        prof = new("IfcArbitraryProfileDefWithVoids", "AREA", None, closed(poly.exterior), holes) if holes else new("IfcArbitraryClosedProfileDef", "AREA", None, closed(poly.exterior))
        return new("IfcExtrudedAreaSolid", prof, ax((0, 0, z0 - o[2])), dz, float(z1 - z0))

    def solid(e, v, t, o):
        """extrusion when the element is one (volume agrees with its mesh), else a tessellation"""
        cand = None
        if e.get("prism"): p = e["prism"]; cand = (Polygon(p["poly"]), p["z0"], p["z1"])
        elif e.get("footprint"): cand = (Polygon(e["footprint"], e["footprint_holes"]), v[:, 2].min(), v[:, 2].max())
        if cand:   # drop zero-width spikes and repeated points, which break the kernel
            q = cand[0].buffer(-1e-3, join_style="mitre").buffer(1e-3, join_style="mitre").simplify(1e-4); cand = (q, *cand[1:]) if q.geom_type == "Polygon" and not q.is_empty else None
        if cand and abs(cand[0].area * (cand[2] - cand[1]) - vol(v, t)) < .01 * max(vol(v, t), .01): return extrude(cand[0], o, *cand[1:]), "SweptSolid"
        edges = Counter(tuple(q) for a, b in ((0, 1), (1, 2), (2, 0)) for q in t[:, [a, b]].tolist())
        closed = all(n == 1 and edges.get(q[::-1]) == 1 for q, n in edges.items()); stats["closed mesh" if closed else "open mesh"] += 1
        return new("IfcTriangulatedFaceSet", new("IfcCartesianPointList3D", [floats(p) for p in np.round(v - o, 4)]), None, closed, (t + 1).tolist()), "Tessellation"

    def pset(p, name, d):
        vals = [new("IfcPropertySingleValue", k, None, new("IfcBoolean" if isinstance(x, bool) else "IfcReal" if isinstance(x, (int, float)) else "IfcText", x if isinstance(x, (bool, str)) else float(x)), None)
                for k, x in d.items() if x is not None and x != ""]
        if vals: new("IfcRelDefinesByProperties", gid(p.GlobalId + name + "r"), None, None, None, [p], new("IfcPropertySet", gid(p.GlobalId + name), None, name, None, vals))

    stats, prod, expect, bymat, bylev = Counter(), {}, {}, {}, {}
    enum = {}
    schema = ifcopenshell.schema_by_name("IFC4")
    skip = {"id", "ifc", "mesh", "prism", "footprint", "footprint_holes", "confidence", "sources", "method", "uncertainty_m", "predefined", "level", "center", "z_range", "between", "connects", "fixtures", "openings", "panels", "panes"}
    for e in els:
        v, t = np.array(e["mesh"]["v"], float), np.array(e["mesh"]["f"], int); o = np.round(v.min(0), 3); c = e["ifc"]
        x = prod[e["id"]] = new(c, gid(e["id"]), Name=e.get("name") or e["id"], Description=e["method"][:255])
        if c == "IfcSpace": x.LongName = e["type"] if isinstance(e.get("type"), str) else e["name"]; x.ObjectType = "Net area model"
        else: x.Tag = e["id"]
        if hasattr(x, "PredefinedType"):
            if c not in enum:
                d = schema.declaration_by_name(c).as_entity(); enum[c] = next(a.type_of_attribute().declared_type().enumeration_items() for a in d.all_attributes() if a.name() == "PredefinedType")
            pd = e.get("predefined") or "NOTDEFINED"
            if pd not in enum[c]: x.ObjectType = pd; pd = "USERDEFINED"
            x.PredefinedType = pd
        par = cont[e["level"]]; item, kind = solid(e, v, t, o); stats[kind] += 1; expect[x.GlobalId] = vol(v, t)
        new("IfcStyledItem", item, [style[e["material"]]], None)
        x.ObjectPlacement = place(o - (0, 0, zs[e["level"]]), par.ObjectPlacement)
        x.Representation = new("IfcProductDefinitionShape", None, None, [new("IfcShapeRepresentation", body, "Body", kind, [item])])
        if c == "IfcDoor" and e.get("width_m"): x.OverallWidth, x.OverallHeight = float(e["width_m"]), float(e["height_m"])
        pset(x, "EH_Evidence", dict(confidence=e["confidence"], sources=", ".join(e["sources"]), method=e["method"], uncertainty_m=e["uncertainty_m"]))
        pset(x, "EH_Element", {"id": e["id"], **{k: y for k, y in e.items() if k not in skip and isinstance(y, (str, int, float, bool))},
                               **{k: " / ".join(map(str, e[k])) for k in ("between", "connects") if e.get(k)}})
        if c == "IfcWall": pset(x, "Pset_WallCommon", dict(IsExternal=e["discipline"] == "exterior"))
        if c == "IfcSpace":
            q = new("IfcElementQuantity", gid(e["id"] + "q"), None, "Qto_SpaceBaseQuantities", None, None, [
                new("IfcQuantityArea", "NetFloorArea", None, None, float(e["net_area_m2"])), new("IfcQuantityLength", "Height", None, None, float(np.ptp(v[:, 2]))),
                new("IfcQuantityVolume", "NetVolume", None, None, vol(v, t))])
            new("IfcRelDefinesByProperties", gid(e["id"] + "qr"), None, None, None, [x], q)
        else: bymat.setdefault(e["material"], []).append(x)
        bylev.setdefault((e["level"], c == "IfcSpace"), []).append(x)
    for (lev, sp), xs in bylev.items():
        if sp: agg(cont[lev], xs)
        else: new("IfcRelContainedInSpatialStructure", gid("cont" + lev), None, None, None, xs, cont[lev])
    for k, xs in bymat.items(): new("IfcRelAssociatesMaterial", gid("mat" + k), None, None, None, xs, mats[k])
    for flag, n in ((True, "Conditioned"), (False, "Unconditioned")):
        xs = [prod[e["id"]] for e in els if e["ifc"] == "IfcSpace" and e.get("conditioned") is flag]
        if xs: new("IfcRelAssignsToGroup", gid("zr" + n), None, None, None, xs, None, new("IfcZone", gid("z" + n), None, n, "Modelled assumption; basis per space in EH_Element", None, n))

    # openings: a frame (or a door without parts) makes the void, every other part of the same window joins the void it sits in
    voids = {}
    for e in sorted((e for e in els if e.get("host")), key=lambda e: e.get("part", "frame") != "frame"):
        v, t = np.array(e["mesh"]["v"], float), np.array(e["mesh"]["f"], int)
        if e.get("surface_mounted"): stats["surface mounted, no void"] += 1; continue
        if e.get("part", "frame") != "frame":
            hit = [(abs((v.mean(0) @ w[1]) - w[2].centroid.x), w[0]) for w in voids.get(e["host"], []) if w[2].buffer(.12).contains(MultiPoint([(v.mean(0) @ w[1], v[:, 2].mean())]))]
            if not hit: stats["part without void"] += 1; print("no void for", e["id"]); continue
            op = min(hit, key=lambda h: h[0])[1]
        else:
            r = MultiPoint(v[:, :2]).minimum_rotated_rectangle.exterior.coords; a = max((np.subtract(r[i + 1], r[i]) for i in (0, 1)), key=np.linalg.norm)
            u = np.append(a / np.linalg.norm(a), 0.); n = np.array([-u[1], u[0], 0.]); s = v @ u
            def elevation(v, t): return unary_union([q for q in (Polygon(np.c_[v @ u, v[:, 2]][tri]) for tri in t) if q.area > 1e-6]).buffer(1e-4, join_style="mitre")
            big = lambda g: max(getattr(g, "geoms", [g]), key=lambda x: x.area)
            poly = MultiPoint(np.c_[s, v[:, 2]]).envelope if e["ifc"] == "IfcDoor" else Polygon(big(elevation(v, t)).exterior)
            hm = byid[e["host"]]["mesh"]; hole = big(poly.difference(elevation(np.array(hm["v"], float), np.array(hm["f"], int))))
            if hole.area > .85 * poly.area: poly = Polygon(hole.exterior)   # the frame laps into the wall: the void is the hole in the wall, not the frame outline
            poly = poly.buffer(-2e-3, join_style="mitre").simplify(1e-3)     # 2 mm inside the hole: coplanar faces break the kernel
            host = prod[e["host"]]; hz = zs[byid[e["host"]]["level"]]; m = float(np.mean([(v @ n).min(), (v @ n).max()])); T = .35
            org = u * poly.bounds[0] + n * (m + T) + (0, 0, poly.bounds[1]); hv = np.array(byid[e["host"]]["mesh"]["v"]).min(0).round(3)
            op = new("IfcOpeningElement", gid("void" + e["id"]), None, "Opening " + e["id"], None, None, PredefinedType="OPENING")
            op.ObjectPlacement = new("IfcLocalPlacement", host.ObjectPlacement, new("IfcAxis2Placement3D", pt(org - hv), new("IfcDirection", floats(-n)), new("IfcDirection", floats(u))))
            # local x = u, z = -n  ->  y = z cross x = -n x u = +Z
            pl = [new("IfcCartesianPoint", (float(x - poly.bounds[0]), float(y - poly.bounds[1]))) for x, y in poly.exterior.coords[:-1]]
            prof = new("IfcArbitraryClosedProfileDef", "AREA", None, new("IfcPolyline", [*pl, pl[0]]))
            op.Representation = new("IfcProductDefinitionShape", None, None, [new("IfcShapeRepresentation", body, "Body", "SweptSolid", [new("IfcExtrudedAreaSolid", prof, ax((0, 0, 0)), dz, 2 * T)])])
            new("IfcRelVoidsElement", gid("vr" + e["id"]), None, None, None, host, op); voids.setdefault(e["host"], []).append((op, u, poly)); stats["voids"] += 1
            x = prod[e["id"]]
            if e["ifc"] in ("IfcWindow", "IfcDoor") and x.OverallWidth is None: x.OverallWidth, x.OverallHeight = float(poly.bounds[2] - poly.bounds[0]), float(poly.bounds[3] - poly.bounds[1])
        new("IfcRelFillsElement", gid("fr" + e["id"]), None, None, None, op, prod[e["id"]]); stats["fills"] += 1

    out = P / "models/EH_EngineeringBIM_V4.ifc"; f.header.file_name.name = out.name; f.write(str(out))
    print(out.name, out.stat().st_size // 1024, "kB", dict(stats)); print(dict(Counter(x.is_a() for x in f.by_type("IfcProduct"))))
    if "--no-check" in sys.argv: return
    import ifcopenshell.validate, ifcopenshell.geom, multiprocessing
    g = ifcopenshell.open(out); log = ifcopenshell.validate.json_logger()
    how = express_ready(); ifcopenshell.validate.validate(g, log, express_rules=True)
    print(f"VALIDATE schema + EXPRESS rules ({how}):", len(log.statements), "issues", Counter((s.get("attribute") or s.get("type") or "") + " " + str(s["message"])[:140] for s in log.statements).most_common(8))
    bad, n = [], 0; it = ifcopenshell.geom.iterator(ifcopenshell.geom.settings(), g, 2, exclude=("IfcOpeningElement",))
    ok = it.initialize()
    while ok:
        s = it.get(); v = np.array(s.geometry.verts).reshape(-1, 3); t = np.array(s.geometry.faces).reshape(-1, 3); n += 1
        if len(t) and abs(vol(v, t) - expect[s.guid]) > max(.02 * expect[s.guid], .002): bad.append((g.by_guid(s.guid).Tag if hasattr(g.by_guid(s.guid), "Tag") else s.guid, round(expect[s.guid], 3), round(vol(v, t), 3)))
        ok = it.next()
    print(f"GEOMETRY {n}/{len(els)} products shaped; volume differs from the element file (voids applied): {len(bad)}", bad[:15])


if __name__ == "__main__": main()
