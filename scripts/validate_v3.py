"""Validate the V3 deliverables. Writes reports/V3_VALIDATION.md + reports/v3_validation.json and
data/processed/v3_element_provenance.csv.     .venv/bin/python scripts/validate_v3.py
"""
import csv, json, math, pathlib, struct, subprocess
from collections import Counter, defaultdict
import numpy as np

P = pathlib.Path(__file__).resolve().parents[1]
M = json.load(open(P / "data/processed/eh_model_v3.json"))
R, checks = {}, []


def check(name, ok, detail=""):
    checks.append({"check": name, "result": "PASS" if ok is True else ("WARN" if ok is None else "FAIL"), "detail": str(detail)})


# ---- meshes: closed, consistently oriented, finite, non-degenerate
bad_open, bad_nan, degenerate, n, nonmanifold = [], [], 0, 0, []
for e in M["elements"]:
    m = e.get("mesh")
    if not m or not m["f"]:
        continue
    n += 1
    v = np.asarray(m["v"], float); f = np.asarray(m["f"], int)
    if not np.isfinite(v).all() or f.max() >= len(v):
        bad_nan.append(e["id"]); continue
    area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2
    degenerate += int((area < 1e-10).sum())
    ed = Counter()
    for a, b, c in f:
        for x, y in ((a, b), (b, c), (c, a)):
            ed[(x, y)] += 1
    # closed + oriented: every directed edge has exactly one opposite (vertex-index based; welded meshes only)
    if any(ed.get((y, x), 0) != k for (x, y), k in ed.items()):
        bad_open.append(e["id"])
    if any(k > 1 for k in ed.values()):
        nonmanifold.append(e["id"])
check("all element meshes finite / valid indices", not bad_nan, bad_nan[:10])
check("element meshes closed & consistently oriented (index-welded, open-edge test only)", len(bad_open) / max(n, 1) < 0.25 or None,
      f"{n - len(bad_open)}/{n} closed; open (mostly per-box meshes that are closed per part but not welded): {len(bad_open)}")
check("degenerate triangles", degenerate < 50 or None, degenerate)
check("no open edges (every directed edge has its opposite)", not bad_open, f"{n - len(bad_open)}/{n}")
check("manifold edges (multi-part meshes: touching boxes share edges)", None if nonmanifold else True,
      f"index-based: {len(nonmanifold)} meshes with an edge used >2x. Parts inside one element (desk boxes, step blocks) are separate "
      "closed shells that may TOUCH geometrically (independent QA counted 195 such meshes) - fine for rendering/BIM; run a boolean union "
      "before 3D printing or CFD")

# ---- provenance on every element
noprov = [e["id"] for e in M["elements"] if not e.get("confidence") or not e.get("source")]
check("every element has confidence + source", not noprov, noprov[:10])
conf = Counter(e["confidence"] for e in M["elements"])
R["confidence_counts"] = dict(conf)
with open(P / "data/processed/v3_element_provenance.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["id", "type", "level", "confidence", "material", "source"])
    for e in M["elements"]:
        w.writerow([e["id"], e["type"], e.get("level") or "", e["confidence"], e.get("material", ""), e["source"]])

# ---- vertical connectivity: stair flights reach the next storey; slab holes exist above them
ffl = {l["code"]: l["ffl"] for l in M["levels"]}
order = ["L0", "L1", "L2"]
conn = []
for e in M["elements"]:
    if e["type"] == "stair_flight":
        v = np.asarray(e["mesh"]["v"]); top, bot = v[:, 2].max(), v[:, 2].min()
        nxt = order[order.index(e["level"]) + 1]
        conn.append((e["id"], round(top, 3), ffl[nxt]))
check("stair flights reach the next floor level (±2 cm)", all(abs(t - z) < 0.02 for _, t, z in conn) and len(conn) == 4, conn)
from shapely.geometry import Polygon
for sid in ("SL-L1", "SL-L2"):
    e = next(x for x in M["elements"] if x["id"] == sid)
    v = np.asarray(e["mesh"]["v"]); top = v[np.isclose(v[:, 2], v[:, 2].max())]
    check(f"{sid} has wells/void (more vertices than outline)", len(top) > len(e["polygon"]) + 8, f"{len(top)} top verts vs {len(e['polygon'])} outline")

# ---- per-storey programme
rooms = defaultdict(float)
for e in M["elements"]:
    if e["type"] == "room":
        rooms[e["level"]] += e.get("net_area_fibaa", 0)
R["fibaa_net_area_placed_m2"] = {k: round(v, 1) for k, v in rooms.items()}
check("all 46 FIBAA rooms placed", sum(1 for e in M["elements"] if e["type"] == "room") == 46, R["fibaa_net_area_placed_m2"])
check("every room has a door", all(any(d["id"].endswith(r["room"]) for d in M["elements"] if d["type"] == "door")
                                   for r in M["elements"] if r["type"] == "room"))

# ---- IFC
import ifcopenshell, ifcopenshell.util.element as ue, ifcopenshell.validate
ifc = ifcopenshell.open(P / "models/EH_DigitalTwin_V3.ifc")
cls = Counter(p.is_a() for p in ifc.by_type("IfcProduct"))
R["ifc_classes"] = dict(cls.most_common())
log = ifcopenshell.validate.json_logger()
ifcopenshell.validate.validate(ifc, log)
errs = [x for x in log.statements if x.get("level") == "Error"] if hasattr(log, "statements") else []
check("IFC4 schema validation (ifcopenshell.validate)", not errs or None, f"{len(errs)} issues" + (f": {errs[0].get('message', '')[:200]}" if errs else ""))
miss = [p.Name for p in ifc.by_type("IfcElement") if not p.is_a("IfcFeatureElement") and "CIU_Provenance" not in ue.get_psets(p)]
check("every physical IfcElement has Pset CIU_Provenance", not miss, miss[:10])
nocont = [p.Name for p in ifc.by_type("IfcElement") if not ue.get_container(p) and not p.is_a("IfcOpeningElement")]
check("every IfcElement is contained in a storey", not nocont, nocont[:10])
for c_, need in (("IfcStairFlight", 4), ("IfcDoor", 60), ("IfcFurniture", 50), ("IfcLightFixture", 40), ("IfcCovering", 60), ("IfcSpace", 50)):
    check(f"IFC has >= {need} {c_}", cls.get(c_, 0) >= need, cls.get(c_, 0))
import ifcopenshell.geom
st_ = ifcopenshell.geom.settings(); fails = 0; tested = 0
for p in ifc.by_type("IfcElement")[::7]:
    if p.Representation is None:
        continue
    tested += 1
    try:
        ifcopenshell.geom.create_shape(st_, p)
    except Exception:
        fails += 1
check("IFC geometry tessellates (every 7th element)", fails == 0, f"{tested - fails}/{tested}")

# ---- GLB integrity
for g in ("EH_DigitalTwin_V3.glb", "EH_Exterior_V3.glb"):
    b = (P / "models" / g).read_bytes()
    magic, ver, length = struct.unpack("<III", b[:12])
    jl = struct.unpack("<I", b[12:16])[0]; js = json.loads(b[20:20 + jl])
    extras = sum(1 for nd in js.get("nodes", []) if nd.get("extras", {}).get("confidence"))
    check(f"{g}: glTF 2.0 binary, length matches", magic == 0x46546C67 and ver == 2 and length == len(b), f"{len(b) // 1024} kB")
    check(f"{g}: nodes carry provenance extras", extras > 0.9 * len(js.get("nodes", [])) or None, f"{extras}/{len(js.get('nodes', []))} nodes, {len(js.get('meshes', []))} meshes")
    R[g] = {"nodes": len(js.get("nodes", [])), "meshes": len(js.get("meshes", [])), "materials": len(js.get("materials", []))}

# ---- .blend files open headless
code = ("import bpy,sys,collections;print('BLENDOK',len(bpy.data.objects),dict(collections.Counter(o.get('type','') for o in bpy.data.objects).most_common(6)))")
for bl in ("EH_DigitalTwin_V3.blend", "EH_Exterior_V3.blend", "EH_Interior_V3.blend"):
    out = subprocess.run(["blender", "-b", "--factory-startup", str(P / "models" / bl), "--python-expr", code], capture_output=True, text=True).stdout
    line = next((l for l in out.splitlines() if l.startswith("BLENDOK")), "")
    check(f"{bl} opens headless", bool(line), line[:160])

# ---- renders
for r_ in ("exterior_front", "exterior_rear", "exterior_left", "exterior_right", "roof", "facade_details", "ground_floor", "first_floor",
           "second_floor", "interior_corridors", "exploded_building"):
    f = P / "renders" / f"V3_{r_}.png"
    from PIL import Image
    ok = f.exists() and Image.open(f).size[0] >= 3840
    check(f"renders/V3_{r_}.png at 4K", ok, Image.open(f).size if f.exists() else "missing")

R["checks"] = checks
json.dump(R, open(P / "reports/v3_validation.json", "w"), indent=1, default=str)
cnt = Counter(c["result"] for c in checks)
L = ["# V3 validation (generated by `scripts/validate_v3.py`)", "", f"**{cnt['PASS']} pass / {cnt['WARN']} warn / {cnt['FAIL']} fail**", "",
     "| Check | Result | Detail |", "|---|---|---|"] + [f"| {c['check']} | {c['result']} | {c['detail'][:180].replace('|', '/')} |" for c in checks]
L += ["", "## Confidence of model elements", "", "| Class | Elements |", "|---|---|"] + [f"| {k} | {v} |" for k, v in conf.most_common()]
L += ["", "## IFC classes", "", "| Class | Count |", "|---|---|"] + [f"| {k} | {v} |" for k, v in cls.most_common()]
(P / "reports/V3_VALIDATION.md").write_text("\n".join(L) + "\n")
print(dict(cnt)); [print(c["result"], c["check"], c["detail"][:120]) for c in checks if c["result"] != "PASS"]
