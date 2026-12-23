"""CadQuery exterior of the CIU EH building, built from data/processed/eh_model.json (ESTIMATED geometry, same
provenance as the model JSON). Run through the cadquery MCP server:
    code = "exec(open('<project>/scripts/cadquery_exterior.py').read(), globals())"   (project dir from $CIU_PROJ)
Output: an assembly of named parts (envelope with entrance recess, trays, parapets, cladding, louvers, landing/steps).
ponytail: parts kept as an assembly instead of one boolean union (robust STEP; union only if a single solid is needed).
"""
import json, os
import numpy as np
import cadquery as cq

PROJ = os.environ.get("CIU_PROJ", os.path.expanduser("~/projects/ciu-eh-reconstruction"))
M = json.load(open(os.path.join(PROJ, "data", "processed", "eh_model.json")))
E = M["elements"]
roof_top = next(l["ffl"] for l in M["levels"] if l["code"] == "RF")
ent_w, ent_d, ent_h = M["meta"]["params"]["entrance"][0]


def prism(poly, z0, z1):
    pts = [tuple(map(float, p[:2])) for p in poly]
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    return cq.Workplane("XY").workplane(offset=float(z0)).polyline(pts).close().extrude(float(z1 - z0))


# envelope: per-storey enclosures (terrace, porch, SE bay and loggias are open), stacked
lv = {l["code"]: l for l in M["levels"]}
nxt = {"L0": lv["L1"]["ffl"], "L1": lv["L2"]["ffl"], "L2": roof_top}
env = None
for d in M["level_polys"]:
    sl = prism(d["polygon"], 0.0 if d["code"] == "L0" else lv[d["code"]]["ffl"], nxt[d["code"]])
    env = sl if env is None else env.union(sl)

assy = cq.Assembly(name="CIU_EH_exterior_ESTIMATED")
assy.add(env, name="envelope", color=cq.Color(0.88, 0.88, 0.86))
for e in E:
    t = e["type"]
    if t == "shading":  # slab-edge trays
        assy.add(prism(e["polygon"], e["z0"], e["z1"]), name=e["id"], color=cq.Color(0.95, 0.95, 0.93))
    elif t == "parapet":
        assy.add(prism(e["plan_quad"], e["z0"], e["z1"]), name=e["id"], color=cq.Color(0.9, 0.9, 0.88))
    elif t == "cladding":
        assy.add(prism(e["polygon"], e["z0"], e["z1"]), name=e["id"], color=cq.Color(0.5, 0.52, 0.55))
    elif t in ("column", "railing", "roof_volume"):
        assy.add(prism(e["polygon"], e["z0"], e["z1"]), name=e["id"], color=cq.Color(0.86, 0.86, 0.84))
    elif t in ("landing", "step"):
        assy.add(prism(e["polygon"], e["z0"], e["z1"]), name=e["id"], color=cq.Color(0.72, 0.71, 0.68))
    elif t == "louver":  # inclined section (o outward from wall face, z) extruded along the host edge
        w = next(x for x in E if x["id"] == e["host"] and x["level"] == e["level"])
        wa, wb = np.array(w["plan_quad"][0]), np.array(w["plan_quad"][1])
        wu = (wb - wa) / np.linalg.norm(wb - wa); n_out = np.array([wu[1], -wu[0]])
        o = wa + wu * e["s0"]
        # plane: x = -n_out, normal = u  ->  y = +Z, so section point (o, z) maps to (-o, z)
        pl = cq.Plane(origin=(float(o[0]), float(o[1]), 0.0), xDir=(float(-n_out[0]), float(-n_out[1]), 0.0),
                      normal=(float(wu[0]), float(wu[1]), 0.0))
        sec = [(-float(q[0]), float(q[1])) for q in e["section"]]
        solid = cq.Workplane(pl).polyline(sec).close().extrude(float(e["s1"] - e["s0"]))
        assy.add(solid, name=e["id"], color=cq.Color(0.8, 0.88, 0.9, 0.5))

show_object(assy)
