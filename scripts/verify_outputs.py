#!/usr/bin/env python3
"""Headless re-open checks of every delivered model file (Blender, trimesh, IfcOpenShell, FreeCAD as independent importer).

    python scripts/verify_outputs.py      ->  reports/output_verification.json + .md
"""
import json, math, os, pathlib, subprocess, sys, tempfile
import numpy as np

P = pathlib.Path(__file__).resolve().parents[1]
MD = P / "models"
M = json.load(open(P / "data" / "processed" / "eh_model.json"))
EXPECT = {"len": M["footprint"]["principal_axis_len_m"], "wid": M["footprint"]["principal_axis_wid_m"],
          "axis_true": M["footprint"]["principal_axis_bearing_true_deg"],
          "top": M["levels"][-1]["ffl"] + M["meta"]["params"]["parapet_h"][0]}
R = {"expected": EXPECT, "checks": []}


def check(name, ok, detail):
    R["checks"].append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})
    print(("PASS " if ok else "FAIL ") + name, detail)


def axis_dims(xy):
    """Length/width along the model's principal axis + bearing of the long axis (true deg)."""
    g = math.radians(EXPECT["axis_true"] + M["meta"]["grid_convergence_deg"])
    u = np.array([math.sin(g), math.cos(g)]); v = np.array([-u[1], u[0]])
    return float(np.ptp(xy @ u)), float(np.ptp(xy @ v))


# expected envelope size = the model's own envelope meshes (overhangs make it wider than the footprint rectangle)
sys.path.insert(0, str(P / "scripts"))
from export_meshes import ENVELOPE  # single source of truth for EH_Exterior.* content
TYPE = {e["id"]: e["type"] for e in M["elements"]}
_env = np.array([v[:2] for e in M["elements"] if e["type"] in ENVELOPE and e.get("mesh") for v in e["mesh"]["v"]])
EXPECT["len"], EXPECT["wid"] = axis_dims(_env)
_z = [v[2] for e in M["elements"] if e["type"] in ENVELOPE and e.get("mesh") for v in e["mesh"]["v"]]
EXPECT["top"] = max(_z) - min(_z)  # envelope height from the JSON (V2 coping sits on the parapet)


BLENDER_PROBE = r"""
import bpy, json, sys
from mathutils import Vector
env = set(json.loads(sys.argv[sys.argv.index('--') + 1])) if '--' in sys.argv else set()
out = {'mesh_objects': 0, 'verts': 0, 'faces': 0, 'collections': {c.name: len(c.objects) for c in bpy.data.collections}, 'types': {}}
pts = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    out['mesh_objects'] += 1; out['verts'] += len(o.data.vertices); out['faces'] += len(o.data.polygons)
    t = o.get('type', '?'); out['types'][t] = out['types'].get(t, 0) + 1
    if t in env: pts += [list(o.matrix_world @ v.co) for v in o.data.vertices]
out['envelope_pts'] = pts
out['unit'] = bpy.context.scene.unit_settings.length_unit
print('PROBE' + json.dumps(out))
"""


def blend(path):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(BLENDER_PROBE)
    r = subprocess.run(["blender", "-b", "--factory-startup", str(path), "--python", f.name, "--", json.dumps(sorted(ENVELOPE))], capture_output=True, text=True)
    line = next((l for l in r.stdout.splitlines() if l.startswith("PROBE")), None)
    if not line:
        check(f"{path.name} opens in Blender", False, r.stderr[-300:]); return
    d = json.loads(line[5:]); pts = np.array(d.pop("envelope_pts"))
    L, W = axis_dims(pts[:, :2]); H = float(pts[:, 2].max() - pts[:, 2].min())
    d.update(envelope_len_m=round(L, 2), envelope_wid_m=round(W, 2), envelope_height_m=round(H, 2))
    R[path.name] = d
    check(f"{path.name} opens, has meshes", d["mesh_objects"] > 50, f"{d['mesh_objects']} mesh objects, {d['verts']} verts, {d['faces']} faces")
    check(f"{path.name} units metres", d["unit"] == "METERS", d["unit"])
    check(f"{path.name} envelope dims along 50° axis", abs(L - EXPECT["len"]) < 1.5 and abs(W - EXPECT["wid"]) < 1.5 and abs(H - EXPECT["top"]) < 0.01,
          f"{L:.2f} x {W:.2f} x {H:.2f} m (expected {EXPECT['len']:.2f} x {EXPECT['wid']:.2f} x {EXPECT['top']:.2f})")


ENV_PREFIX = {"W", "G", "SH", "SL", "RF", "PP"}  # wall, glazing, shading, slab, roof, parapet ids


def mesh_file(path, envelope_only):
    import trimesh
    s = trimesh.load(path, force="scene")
    b = s.bounds
    ok = len(s.geometry) > 0 and np.all(np.isfinite(b))
    # GLB is Y-up (x, z_up, -y); OBJ is Z-up
    env = [g for g in s.dump() if TYPE.get(str(g.metadata.get("name", ""))) in ENVELOPE]
    if not env:  # OBJ export may merge nodes; fall back to all geometry
        env = s.dump()
    v = np.vstack([g.vertices for g in env])
    if path.suffix == ".glb":  # Y-up (x, z, -y)
        xy = v[:, [0, 2]] * [1, -1]; z = (v[:, 1].min(), v[:, 1].max())
    else:
        xy = v[:, :2]; z = (v[:, 2].min(), v[:, 2].max())
    L, W = axis_dims(xy); H = float(z[1] - z[0])
    R[path.name] = {"nodes": len(s.geometry), "bounds": b.round(3).tolist(), "len": round(L, 2), "wid": round(W, 2), "height": round(H, 2)}
    dims_ok = abs(L - EXPECT["len"]) < 1.5 and abs(W - EXPECT["wid"]) < 1.5 and abs(H - EXPECT["top"]) < 0.01
    check(f"{path.name} reopens non-empty, dims", ok and dims_ok, f"{len(s.geometry)} nodes, {L:.2f} x {W:.2f} x {H:.2f} m")


def ifc(path):
    import ifcopenshell, ifcopenshell.util.placement
    f = ifcopenshell.open(path)
    cls = {c: len(f.by_type(c)) for c in ("IfcWall", "IfcWindow", "IfcDoor", "IfcSlab", "IfcRoof", "IfcSpace", "IfcStair",
                                           "IfcShadingDevice", "IfcOpeningElement", "IfcBuildingStorey")}
    st = sorted((s.Name, s.Elevation) for s in f.by_type("IfcBuildingStorey"))
    R[path.name] = {"schema": f.schema, "classes": cls, "storeys": st, "bytes": path.stat().st_size}
    check(f"{path.name} opens (IfcOpenShell)", cls["IfcWall"] > 0 and cls["IfcBuildingStorey"] >= 4, f"{f.schema}; {cls}")
    want = sorted((l["name"], l["ffl"]) for l in M["levels"])
    check(f"{path.name} storey elevations match model", [round(e, 3) for _, e in st] == [round(e, 3) for _, e in sorted(want, key=lambda x: x[1])]
          or sorted(round(e, 3) for _, e in st) == sorted(round(e, 3) for _, e in want), str(st))


FC_PROBE = r"""
import os, sys, json
sys.path.append(os.path.expanduser('~/.local/opt/freecad-ifc-pylibs'))
import FreeCAD
from nativeifc import ifc_tools
doc = FreeCAD.newDocument('chk')
prj = ifc_tools.create_document(doc, (sys.argv[-1] if sys.argv[-1].endswith('.ifc') else os.environ['IFC_PATH']), shapemode=0, strategy=2, silent=True)
doc.recompute()
sol = [o for o in doc.Objects if hasattr(o, 'Shape') and not o.Shape.isNull() and o.Shape.Volume > 1e-9]
bb = FreeCAD.BoundBox()
for o in sol: bb.add(o.Shape.BoundBox)
print('FCPROBE' + json.dumps({'objects': len(doc.Objects), 'solids': len(sol), 'bbox_m': [bb.XLength/1000, bb.YLength/1000, bb.ZMin/1000, bb.ZMax/1000]}))
"""


def freecad(path):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(FC_PROBE)
    r = subprocess.run(["freecadcmd", f.name], capture_output=True, text=True, env=os.environ | {"IFC_PATH": str(path)}, timeout=1200)
    line = next((l for l in (r.stdout + r.stderr).splitlines() if "FCPROBE" in l), None)
    if not line:
        check(f"{path.name} opens in FreeCAD (independent importer)", False, (r.stdout + r.stderr)[-400:]); return
    d = json.loads(line.split("FCPROBE", 1)[1]); R["freecad_import"] = d
    zmax = d["bbox_m"][3]
    check(f"{path.name} opens in FreeCAD (independent importer)", d["solids"] > 50 and abs(zmax - EXPECT["top"]) < 0.2,
          f"{d['objects']} objects, {d['solids']} solids, bbox {d['bbox_m'][0]:.1f} x {d['bbox_m'][1]:.1f} m, z {d['bbox_m'][2]:.2f}..{zmax:.2f} m")


def renders():
    import matplotlib.image as mpimg
    for k in ("exterior_front", "exterior_rear", "exterior_left", "exterior_right", "roof_view", "three_floor_exploded", "interior_view",
              "exterior_front_v2", "exterior_rear_v2", "exterior_left_v2", "exterior_right_v2", "roof_v2", "facade_detail_v2", "entrance_detail_v2"):
        p = P / "renders" / f"{k}.png"
        if not p.exists():
            check(f"render {k}", False, "missing"); continue
        im = mpimg.imread(p)[..., :3]
        check(f"render {k}", im.std() > 0.05, f"{im.shape[1]}x{im.shape[0]} px, pixel std {im.std():.3f} (non-blank)")


if __name__ == "__main__":
    for b in ("EH_DigitalTwin.blend", "EH_Exterior.blend"):
        blend(MD / b)
    mesh_file(MD / "EH_Exterior.glb", True); mesh_file(MD / "EH_Exterior.obj", True); mesh_file(MD / "EH_DigitalTwin.glb", False)
    ifc(MD / "EH_DigitalTwin.ifc"); freecad(MD / "EH_DigitalTwin.ifc")
    renders()
    R["summary"] = {s: sum(c["status"] == s for c in R["checks"]) for s in ("PASS", "FAIL")}
    json.dump(R, open(P / "reports" / "output_verification.json", "w"), indent=1, default=str)
    md = ["# Output verification (headless re-open of every delivered file)", "",
          f"**{R['summary']['PASS']} PASS / {R['summary']['FAIL']} FAIL.** Generated by `scripts/verify_outputs.py`. "
          "Dimensions are measured along the footprint's principal axis (50° true). These checks prove the files open and match the model data. "
          "They do NOT prove the model matches the real building: heights and the interior layout are estimates.", "",
          "| Status | Check | Detail |", "|---|---|---|"]
    md += [f"| {c['status']} | {c['check']} | {c['detail']} |" for c in R["checks"]]
    (P / "reports" / "output_verification.md").write_text("\n".join(md) + "\n")
    sys.exit(1 if R["summary"]["FAIL"] else 0)
