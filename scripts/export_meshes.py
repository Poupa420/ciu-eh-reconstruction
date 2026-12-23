#!/usr/bin/env python3
"""GLB/OBJ exports from data/processed/eh_model.json (trimesh; Kali Blender lacks numpy for its glTF exporter)
and caption strips for renders (renders/raw/*.png -> renders/*.png).

    python scripts/export_meshes.py
"""
import json, pathlib
import numpy as np
import trimesh

P = pathlib.Path(__file__).resolve().parents[1]
M = json.load(open(P / "data" / "processed" / "eh_model.json"))
ENVELOPE = {"wall", "window", "shading", "slab", "roof", "parapet", "frame", "louver", "bracket", "cladding", "coping",
            "entrance_wall", "entrance_soffit", "landing", "step", "entrance_door", "column", "railing", "roof_volume", "infill_panel"}
COLOR = {"wall": (0.86, 0.87, 0.88, 1), "slab": (0.55, 0.55, 0.58, 1), "roof": (0.62, 0.63, 0.66, 1),
         "parapet": (0.80, 0.81, 0.83, 1), "shading": (0.97, 0.97, 0.97, 1), "window": (0.25, 0.45, 0.70, 0.55),
         "space": (1.0, 0.55, 0.10, 0.45), "room": (0.98, 0.80, 0.35, 0.85), "partition": (0.95, 0.95, 0.92, 1),
         "door": (0.55, 0.33, 0.15, 1), "stair": (0.20, 0.65, 0.65, 1), "toilet": (0.55, 0.45, 0.85, 0.9),
         "lightwell": (0.75, 0.95, 1.0, 0.6), "unallocated": (0.80, 0.80, 0.80, 0.6), "context": (0.82, 0.76, 0.65, 1),
         "frame": (0.78, 0.79, 0.81, 1), "louver": (0.85, 0.90, 0.90, 0.45), "bracket": (0.42, 0.42, 0.44, 1),
         "cladding": (0.50, 0.52, 0.55, 1), "coping": (0.78, 0.79, 0.81, 1), "entrance_wall": (0.86, 0.86, 0.84, 1),
         "entrance_soffit": (0.88, 0.88, 0.86, 1), "landing": (0.72, 0.71, 0.68, 1), "step": (0.72, 0.71, 0.68, 1),
         "entrance_door": (0.08, 0.10, 0.12, 0.8), "paving": (0.63, 0.61, 0.57, 1),
         "column": (0.86, 0.86, 0.84, 1), "railing": (0.86, 0.86, 0.84, 1),
         "roof_volume": (0.66, 0.67, 0.69, 1), "infill_panel": (0.87, 0.87, 0.86, 1)}
METAL = {"frame": (1.0, 0.3), "bracket": (1.0, 0.45), "coping": (1.0, 0.3), "cladding": (0.6, 0.35), "window": (0.0, 0.05),
         "louver": (0.0, 0.1), "entrance_door": (0.0, 0.05)}
Z_UP_TO_Y_UP = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])  # (x,y,z) -> (x,z,-y)


def scene_for(pred):
    sc = trimesh.Scene()
    for e in M["elements"]:
        if not e.get("mesh") or not pred(e):
            continue
        m = trimesh.Trimesh(np.array(e["mesh"]["v"]), np.array(e["mesh"]["f"]), process=False)
        rgba = COLOR.get(e["type"], (0.6, 0.6, 0.6, 1))
        m.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            name=e["type"], baseColorFactor=[int(c * 255) for c in rgba], alphaMode="BLEND" if rgba[3] < 1 else "OPAQUE",
            metallicFactor=METAL.get(e["type"], (0.0, 0.8))[0], roughnessFactor=METAL.get(e["type"], (0.0, 0.8))[1]))
        m.metadata.update({k: str(e.get(k)) for k in ("id", "type", "confidence", "level", "source")})
        sc.add_geometry(m, geom_name=e["id"], node_name=e["id"])
    sc.metadata.update({"crs": M["meta"]["crs"], "local_origin_utm": M["meta"]["local_origin_utm"], "units": "metre",
                             "note": "glTF Y-up; model Z-up rotated -90 deg about X. Heights/openings ESTIMATED; not surveyed."})
    return sc


def export():
    out = P / "models"; out.mkdir(exist_ok=True)
    ext = scene_for(lambda e: e["type"] in ENVELOPE or (e["type"] == "door" and e.get("exterior")))
    ext.export(out / "EH_Exterior.obj")  # OBJ stays Z-up metres (CAD convention)
    twin = scene_for(lambda e: e["type"] not in ("footprint", "space_gross", "context"))  # neighbours are 300 m-wide context, not building
    for sc, name in ((ext, "EH_Exterior.glb"), (twin, "EH_DigitalTwin.glb")):
        sc.apply_transform(Z_UP_TO_Y_UP)
        sc.export(out / name)
        print(name, len(sc.geometry), "nodes")


CAPTIONS = {
    "exterior_front": "SE long facade (outward ~140° true) — ribbon glazing/cantilevers seen on ONE long facade in CIU photo (which one unknown); applied to both; sizes estimated",
    "exterior_rear": "NW long facade (outward ~320° true) — ribbon glazing/cantilevers seen on ONE long facade in CIU photo (which one unknown); applied to both; sizes estimated",
    "exterior_left": "SW end wall — window sizes estimated",
    "exterior_right": "NE end wall — window sizes estimated",
    "roof_view": "Flat roof + parapet, plan view north-up — outline verified (OSM+Microsoft), height estimated (12.45 m)",
    "three_floor_exploded": "Three storeys separated by +8 m for viewing — floor heights estimated (4.0 m)",
    "interior_view": "Ground floor cutaway — ESTIMATED interior layout, not surveyed (no public floor plans)",
    "exterior_front_v2": "SE facade (CIU photo 1, 2008 aerial, user photos 1/11/111): trays, inclined louvers, two-tier ribbon glazing — dims estimated",
    "exterior_rear_v2": "NW facade (user photo 2): flush ribbons, two-tier glazing, panelled spandrels, no trays/louvers — dims estimated",
    "exterior_left_v2": "SW end wall (photographed): grey cladding bands, projecting window boxes, lettering, corner entrance — dims estimated",
    "exterior_right_v2": "NE end from the ENE corner (user photos 1/11/111/1111): solid white end, open terrace on columns, NW-corner loggias — dims estimated",
    "corner1_ene_v3": "View from the ENE corner, matching user photos 11/111: SE facade + NE end — dims estimated",
    "corner2_wsw_v3": "View from the WSW side, matching user photo 2: NW facade (flush, panelled) — dims estimated",
    "roof_v2": "Roof (CIU tour drone panos): flat roof, raised central volume (function unknown), 2 rooftop boxes; positions/sizes estimated",
    "facade_detail_v2": "SE facade detail: slab-edge trays stepping out, inclined glass louvers on brackets, ~1.3 m mullions (all sizes estimated)",
    "entrance_detail_v2": "Entrance porch at the SW-end / SE-facade corner (photographed): recess, 2 steps + landing — dims estimated",
}
LEGEND = {"interior_view": ["room", "partition", "door", "stair", "toilet", "lightwell", "unallocated", "space", "wall"],
          "three_floor_exploded": ["slab", "wall", "window", "room", "stair", "space"]}


def caption():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt, matplotlib.image as mpimg
    from matplotlib.patches import Patch
    present = {e["type"] for e in M["elements"]}
    for raw in sorted((P / "renders" / "raw").glob("*.png")):
        k = raw.stem
        im = mpimg.imread(raw); h, w = im.shape[:2]
        fig = plt.figure(figsize=(w / 100, (h + 90) / 100), dpi=100)
        ax = fig.add_axes([0, 0, 1, h / (h + 90)]); ax.imshow(im); ax.axis("off")
        fig.text(0.01, 1 - 30 / (h + 90), "CIU EH Building — " + k.replace("_", " "), fontsize=18, weight="bold", va="center")
        fig.text(0.01, 1 - 68 / (h + 90), CAPTIONS.get(k, "") + "   |   ESTIMATED geometry — not surveyed", fontsize=12, va="center")
        items = [t for t in LEGEND.get(k, ["wall", "window", "shading", "roof"]) if t in present]
        if items:
            ax.legend(handles=[Patch(fc=COLOR[t][:3], ec="k", label=t) for t in items], loc="lower left", fontsize=11, framealpha=0.9)
        fig.savefig(P / "renders" / raw.name); plt.close(fig)


def floor_plans():
    """Estimated floor plans, local metres, grid north up (true north 0.24° west of grid)."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP, Patch
    kinds = ["room", "unallocated", "toilet", "stair", "lightwell", "space", "partition", "door"]
    fig, axs = plt.subplots(3, 1, figsize=(13, 16))
    for ax, lv in zip(axs, ["L0", "L1", "L2"]):
        ax.add_patch(MP(M["footprint"]["local"], fill=False, lw=2))
        for e in M["elements"]:
            if e.get("level") == lv and e["type"] in kinds and e.get("polygon"):
                ax.add_patch(MP(e["polygon"], fc=COLOR[e["type"]][:3], ec="k", lw=.3, alpha=.85))
                if e["type"] == "room":
                    c = np.mean(e["polygon"], axis=0); ax.text(*c, e["room"], fontsize=5.5, ha="center", va="center")
        ax.set_aspect("equal"); ax.autoscale(); ax.grid(alpha=.3)
        ax.set_xlabel("m east (local, UTM 36N grid)"); ax.set_ylabel("m north")
        ax.annotate("N", xy=(0.95, 0.93), xytext=(0.95, 0.78), xycoords="axes fraction", ha="center", fontsize=14,
                    arrowprops=dict(arrowstyle="-|>", lw=2))
        ax.set_title(f"{lv} — ESTIMATED arrangement: FIBAA rooms with real net areas, positions ASSUMED (no public plan)")
    axs[0].legend(handles=[Patch(fc=COLOR[k][:3], ec="k", label=k) for k in kinds], loc="lower right", fontsize=8, ncol=4)
    plt.tight_layout(); plt.savefig(P / "renders" / "estimated_floor_plans.png", dpi=90); plt.close(fig)


if __name__ == "__main__":
    export()
    caption()
    floor_plans()
