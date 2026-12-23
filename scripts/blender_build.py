"""Build models/EH_DigitalTwin.blend + models/EH_Exterior.blend from data/processed/eh_model.json and render previews.
Headless:  blender -b --factory-startup --python scripts/blender_build.py
Captions/legends are added afterwards by scripts/export_meshes.py (renders/raw/*.png -> renders/*.png).
"""
import json, math, os, pathlib
import bpy
from mathutils import Vector

P = pathlib.Path(__file__).resolve().parents[1]
M = json.load(open(P / "data" / "processed" / "eh_model.json"))
MODELS, RAW = P / "models", P / "renders" / "raw"
MODELS.mkdir(exist_ok=True); RAW.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"; scene.unit_settings.scale_length = 1.0; scene.unit_settings.length_unit = "METERS"

COLS = ["00_Context", "01_Verified_Geometry", "02_Image_Derived", "03_Estimated_and_Provisional",
        "04_Missing_or_Inaccessible", "05_Structural", "06_Windows_Doors", "07_Roof", "08_Interior_Spaces",
        "09_Reference_Markers", "10_Estimated_Interior_Layout"]
col = {}
for name in COLS:
    c = bpy.data.collections.new(name); scene.collection.children.link(c); col[name] = c

CONF_COL = {"verified": "01_Verified_Geometry", "image-derived": "02_Image_Derived", "estimated": "03_Estimated_and_Provisional",
            "provisional": "03_Estimated_and_Provisional", "missing": "04_Missing_or_Inaccessible"}
INTERIOR = {"room", "partition", "door", "stair", "toilet", "lightwell", "unallocated"}
V2_EXT = {"frame", "louver", "bracket", "cladding", "coping", "entrance_wall", "entrance_soffit", "landing", "step",
          "entrance_door", "paving", "column", "railing", "roof_volume", "infill_panel"}
TYPE_COL = {"roof_volume": "07_Roof", "infill_panel": "06_Windows_Doors", "column": "05_Structural", "railing": "05_Structural", "frame": "06_Windows_Doors", "louver": "05_Structural", "bracket": "05_Structural", "cladding": "05_Structural",
            "coping": "07_Roof", "entrance_wall": "05_Structural", "entrance_soffit": "05_Structural", "landing": "05_Structural",
            "step": "05_Structural", "entrance_door": "06_Windows_Doors", "paving": "00_Context",
            "wall": "05_Structural", "slab": "05_Structural", "shading": "05_Structural", "window": "06_Windows_Doors",
            "roof": "07_Roof", "parapet": "07_Roof", "space": "08_Interior_Spaces", "footprint": "01_Verified_Geometry",
            "context": "00_Context"}
ENVELOPE = {"wall", "window", "shading", "slab", "roof", "parapet", "footprint", "context"} | V2_EXT  # exterior model content

COLOR = {"wall": (0.86, 0.87, 0.88, 1), "slab": (0.55, 0.55, 0.58, 1), "roof": (0.62, 0.63, 0.66, 1),
         "parapet": (0.80, 0.81, 0.83, 1), "shading": (0.97, 0.97, 0.97, 1), "window": (0.25, 0.45, 0.70, 0.55),
         "space-provisional": (1.0, 0.55, 0.10, 0.45), "space-missing": (0.85, 0.15, 0.15, 0.25),
         "footprint-FP-OSM": (0.10, 0.75, 0.25, 1), "footprint-FP-MS": (0.15, 0.40, 0.95, 1),
         "footprint-FP-CIUMAP": (0.85, 0.10, 0.75, 1), "context": (0.82, 0.76, 0.65, 1),
         "room": (0.98, 0.80, 0.35, 0.85), "partition": (0.95, 0.95, 0.92, 1), "door": (0.55, 0.33, 0.15, 1),
         "stair": (0.20, 0.65, 0.65, 1), "toilet": (0.55, 0.45, 0.85, 0.9), "lightwell": (0.75, 0.95, 1.0, 0.6),
         "unallocated": (0.80, 0.80, 0.80, 0.6), "default": (0.6, 0.6, 0.6, 1),
         "frame": (0.72, 0.73, 0.75, 1), "louver": (0.80, 0.88, 0.90, 0.5), "bracket": (0.40, 0.40, 0.42, 1),
         "cladding": (0.52, 0.54, 0.57, 1), "coping": (0.75, 0.76, 0.78, 1), "entrance_wall": (0.88, 0.88, 0.86, 1),
         "entrance_soffit": (0.90, 0.90, 0.88, 1), "landing": (0.72, 0.71, 0.68, 1), "step": (0.72, 0.71, 0.68, 1),
         "entrance_door": (0.10, 0.12, 0.14, 0.8), "paving": (0.64, 0.62, 0.58, 1),
         "column": (0.88, 0.88, 0.86, 1), "railing": (0.88, 0.88, 0.86, 1),
         "roof_volume": (0.70, 0.71, 0.73, 1), "infill_panel": (0.87, 0.87, 0.86, 1)}
# physically based materials (Cycles) keyed by element "material"; values are generic architectural presets, not measured
PBR = {"render_white": dict(base=(0.86, 0.86, 0.84), rough=0.85, bump=0.15),
       "cladding_grey": dict(base=(0.36, 0.38, 0.41), metal=0.25, rough=0.45),
       "glass": dict(base=(0.75, 0.84, 0.88), rough=0.02, trans=1.0, ior=1.45),
       "glass_louver": dict(base=(0.85, 0.90, 0.90), rough=0.10, trans=0.85, ior=1.45),
       "glass_dark": dict(base=(0.02, 0.025, 0.03), rough=0.04, metal=0.3),  # opaque dark doors (photo 1)
       "alu": dict(base=(0.78, 0.79, 0.81), metal=1.0, rough=0.30),
       "steel": dict(base=(0.42, 0.42, 0.44), metal=1.0, rough=0.45),
       "concrete_light": dict(base=(0.72, 0.71, 0.68), rough=0.80, bump=0.3),
       "paving": dict(base=(0.63, 0.61, 0.57), rough=0.90, bump=0.4),
       "sign_black": dict(base=(0.02, 0.02, 0.02), rough=0.5),
       "roof_membrane": dict(base=(0.33, 0.33, 0.35), rough=0.90),
       "concrete": dict(base=(0.60, 0.60, 0.60), rough=0.8),
       "roof_light": dict(base=(0.66, 0.67, 0.69), rough=0.7),
       "panel_white": dict(base=(0.87, 0.87, 0.86), rough=0.55, panels=(2.4, 1.2))}  # NW spandrel panels (user photo 2)
TYPE_MAT = {"roof": "roof_membrane", "slab": "concrete", "parapet": "render_white", "shading": "render_white"}
pbr_mats = {}


def pbr(name):
    if name in pbr_mats:
        return pbr_mats[name]
    d = PBR[name]
    m = bpy.data.materials.new("PBR_" + name); m.use_nodes = True
    m.diffuse_color = (*d["base"], 1.0 - 0.5 * d.get("trans", 0))
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    def setin(names, val):
        for nm in names:
            if nm in b.inputs:
                b.inputs[nm].default_value = val; return
    setin(["Base Color"], (*d["base"], 1)); setin(["Roughness"], d.get("rough", 0.5)); setin(["Metallic"], d.get("metal", 0.0))
    if "trans" in d:
        setin(["Transmission Weight", "Transmission"], d["trans"]); setin(["IOR"], d.get("ior", 1.45))
    if d.get("panels"):  # stack-bond panel joints in object space (metres)
        tc = nt.nodes.new("ShaderNodeTexCoord"); br = nt.nodes.new("ShaderNodeTexBrick")
        br.offset = 0.0; br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = d["panels"]
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Color1"].default_value = (*d["base"], 1); br.inputs["Color2"].default_value = (*d["base"], 1)
        br.inputs["Mortar"].default_value = (0.45, 0.46, 0.47, 1)
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"]); nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    if d.get("bump"):
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = 60.0
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = d["bump"] * 0.3
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    pbr_mats[name] = m
    return m
mats = {}


def color_key(e):
    t = e["type"]
    if t == "space":
        return "space-" + e["confidence"]
    if t == "footprint":
        return "footprint-" + e["id"]
    return t if t in COLOR else "default"


def mat(key):
    if key not in mats:
        rgba = COLOR[key]
        m = bpy.data.materials.new(key); m.diffuse_color = rgba; m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba; bsdf.inputs["Alpha"].default_value = rgba[3]
        if rgba[3] < 1:
            try:
                m.surface_render_method = "BLENDED"
            except AttributeError:
                m.blend_method = "BLEND"
        mats[key] = m
    return mats[key]


def make_obj(e):
    me = bpy.data.meshes.new(e["id"])
    me.from_pydata([tuple(v) for v in e["mesh"]["v"]], [], [tuple(f) for f in e["mesh"]["f"]])
    me.validate(); me.update()
    ob = bpy.data.objects.new(e["id"], me)
    key = color_key(e)
    mname = e.get("material") or TYPE_MAT.get(e["type"])
    ob.data.materials.append(pbr(mname) if mname in PBR else mat(key)); ob.color = COLOR[key]
    if mname:
        ob["material"] = mname
    for k in ("id", "type", "confidence", "source", "level", "room", "room_type"):
        if e.get(k) is not None:
            ob[k] = str(e[k])
    ob["exterior"] = bool(e.get("exterior", e["type"] in ENVELOPE))
    if e["id"] == "FP-CIUMAP":
        cols = {"09_Reference_Markers"}
    elif e["type"] == "context":
        cols = {"00_Context"}
    elif e["type"] in INTERIOR:
        cols = {"10_Estimated_Interior_Layout", CONF_COL.get(e["confidence"], "03_Estimated_and_Provisional")}
        if e["type"] == "door":
            cols.add("06_Windows_Doors")
    else:
        cols = {CONF_COL.get(e["confidence"], "03_Estimated_and_Provisional"), TYPE_COL.get(e["type"], "03_Estimated_and_Provisional")}
    for c in cols:
        col[c].objects.link(ob)
    return ob


objs = [make_obj(e) for e in M["elements"] if e.get("mesh")]
for e in M["elements"]:  # 3-D lettering (evidence: photo 1)
    if e["type"] == "signage":
        cu = bpy.data.curves.new(e["id"], "FONT"); cu.body = e["text"]; cu.size = e["height"]; cu.extrude = 0.015
        if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):  # Turkish glyphs (Ğ, İ) for the NE lettering
            cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", check_existing=True)
        cu.align_x = "CENTER"; cu.align_y = "CENTER"
        tx = bpy.data.objects.new(e["id"], cu)
        tx.location = e["pos"]
        nx, ny = e["normal"]
        tx.rotation_euler = (math.radians(90), 0, math.atan2(ny, nx) + math.radians(90))
        tx.data.materials.append(pbr("sign_black"))
        tx["type"] = "signage"; tx["confidence"] = e["confidence"]; tx["source"] = e["source"]; tx["exterior"] = True
        col["02_Image_Derived"].objects.link(tx); col["05_Structural"].objects.link(tx)
        objs.append(tx)

for name, (x, y) in M["points"].items():
    bpy.ops.mesh.primitive_cylinder_add(radius=0.8, depth=6, location=(x, y, 3))
    pin = bpy.context.active_object; pin.name = "PIN " + name
    pin["type"] = "marker"; pin["note"] = "position only; imagery NOT used (Google ToS)" if "Google" in name else "reference coordinate"
    for c in pin.users_collection:
        c.objects.unlink(pin)
    col["09_Reference_Markers"].objects.link(pin)
    key = "footprint-FP-CIUMAP" if "Google" in name else "footprint-FP-MS"
    pin.data.materials.append(mat(key)); pin.color = COLOR[key]

s2 = M["cross_checks"].get("sentinel2")
tex = P / "data" / "processed" / "s2_ground_texture.png"
x0, x1, y0, y1 = s2["texture_extent_local"] if s2 else (-300, 300, -300, 300)
me = bpy.data.meshes.new("Ground_S2")
me.from_pydata([(x0, y0, -0.02), (x1, y0, -0.02), (x1, y1, -0.02), (x0, y1, -0.02)], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(name="UVMap")
for li, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
    uv.data[li].uv = (u, v)
ground = bpy.data.objects.new("Ground_Sentinel2_10m", me)
gm = bpy.data.materials.new("ground_s2"); gm.use_nodes = True; gm.diffuse_color = (0.6, 0.6, 0.5, 1)
if tex.exists():
    nt = gm.node_tree
    img = nt.nodes.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(str(tex))
    nt.links.new(img.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"]); nt.nodes.active = img
ground.data.materials.append(gm); ground["type"] = "ground"
ground["source"] = "Sentinel-2 L2A 10 m (Copernicus), " + (s2["scene"] if s2 else "n/a") + " - cannot resolve building details"
col["00_Context"].objects.link(ground)

scene["model_meta"] = json.dumps({k: M["meta"][k] for k in ("crs", "local_origin_utm", "units", "local_axes", "grid_convergence_deg")})
scene["levels"] = json.dumps(M["levels"])
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5; sun.rotation_euler = (math.radians(40), 0, math.radians(135))
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("World"); scene.world.color = (0.75, 0.82, 0.92)

bpy.ops.wm.save_as_mainfile(filepath=str(MODELS / "EH_DigitalTwin.blend"))

# ----------------------------------------------------------------------------- renders (Workbench)
r = scene.render
r.resolution_x, r.resolution_y = 1600, 1000
r.image_settings.file_format = "PNG"
r.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_shadows = True; sh.show_cavity = True; sh.cavity_type = "WORLD"
scene.display.render_aa = "16"
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); scene.collection.objects.link(cam); scene.camera = cam
has_interior = any(o.get("type") in INTERIOR for o in objs)
axis_true = M["footprint"]["principal_axis_bearing_true_deg"]
conv = M["meta"]["grid_convergence_deg"]


def view_from(true_az, dist, height, target=(0, 0, 6), lens=35):
    """Camera standing on the true azimuth `true_az` (deg cw from true north), looking back at target."""
    g = math.radians(true_az + conv)  # true -> grid
    loc = Vector(target) + Vector((math.sin(g) * dist, math.cos(g) * dist, 0)); loc.z = height
    cam.data.type = "PERSP"; cam.data.lens = lens; cam.data.clip_end = 5000
    cam.location = loc; cam.rotation_euler = (Vector(target) - loc).to_track_quat("-Z", "Y").to_euler()


def show(pred):
    for o in scene.objects:
        if o.type == "MESH":
            o.hide_render = not pred(o)


def shoot(name):
    r.filepath = str(RAW / name); bpy.ops.render.render(write_still=True)


exterior_pred = lambda o: o.get("type") in ("wall", "window", "shading", "slab", "roof", "parapet", "context", "ground") or (
    o.get("type") == "door" and o.get("exterior"))
show(exterior_pred)
view_from(axis_true + 90, 100, 20, lens=26); shoot("exterior_front.png")   # SE long facade
view_from(axis_true - 90, 100, 20, lens=26); shoot("exterior_rear.png")    # NW long facade
view_from(axis_true + 180, 125, 22, lens=30); shoot("exterior_left.png")    # SW end wall
view_from(axis_true, 95, 25, lens=30); shoot("exterior_right.png")         # NE end wall
cam.data.type = "ORTHO"; cam.data.ortho_scale = 185; cam.location = (0, 0, 300); cam.rotation_euler = (0, 0, 0)
shoot("roof_view.png")

# interior cutaway: ground floor only, no roof/upper storeys; interior layout if present, else provisional spaces
interior_types = INTERIOR if has_interior else {"space"}
show(lambda o: o.get("type") == "ground" or (o.get("level") == "L0" and o.get("type") in {"wall", "slab", "window"} | interior_types))
view_from(axis_true + 125, 105, 95, target=(0, -2, 0), lens=28); shoot("interior_view.png")

# exploded storeys: translate per level (temporary, not saved)
off = {"L0": 0.0, "L1": 8.0, "L2": 16.0, "RF": 24.0}
moved = []
hidden = {"shading", "parapet"} | ({"space"} if has_interior else set())
show(lambda o: o.get("type") == "ground" or (o.get("level") in off and o.get("type") not in hidden))
for o in scene.objects:
    if o.type == "MESH" and o.get("level") in off and not o.hide_render:
        o.location.z += off[o["level"]]; moved.append(o)
view_from(axis_true + 110, 105, 55, target=(0, 0, 16), lens=28); shoot("three_floor_exploded.png")
for o in moved:
    o.location.z -= off[o["level"]]
show(lambda o: o.name != "FP-CIUMAP")
bpy.ops.wm.save_as_mainfile(filepath=str(MODELS / "EH_DigitalTwin.blend"))

# ----------------------------------------------------------------------------- exterior-only file
for o in list(scene.objects):
    if o.type == "MESH" and o.get("type") not in ENVELOPE | {"ground", "marker"} and not (o.get("type") == "door" and o.get("exterior")):
        bpy.data.objects.remove(o, do_unlink=True)
for name in ("08_Interior_Spaces", "10_Estimated_Interior_Layout"):
    bpy.data.collections.remove(col[name])
bpy.ops.wm.save_as_mainfile(filepath=str(MODELS / "EH_Exterior.blend"))

# ----------------------------------------------------------------------------- V2 photoreal renders (Cycles, exterior scene)
if os.environ.get("EH_SKIP_V2") != "1":
    r.engine = "CYCLES"
    cy = scene.cycles
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences
        cp.compute_device_type = "CUDA"; cp.get_devices()
        for d in cp.devices:
            d.use = d.type == "CUDA"
        cy.device = "GPU" if any(d.use for d in cp.devices) else "CPU"
    except Exception as ex:
        print("GPU unavailable:", ex); cy.device = "CPU"
    cy.samples = int(os.environ.get("EH_SAMPLES", "384"))
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.015  # no denoiser in this Blender build
    scene.view_settings.exposure = -0.8
    cy.use_denoising = False
    for dn in ("OPTIX", "OPENIMAGEDENOISE"):
        try:
            cy.denoiser = dn; cy.use_denoising = True; break
        except Exception:
            pass
    r.resolution_x, r.resolution_y = 1920, 1200
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    # physical sky + sun from the SE (lit SE facade as in CIU photo 1)
    w = scene.world; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes.get("Background")
    try:
        sky = nt.nodes.new("ShaderNodeTexSky")
        for t in ("NISHITA", "MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
            try:
                sky.sky_type = t; break
            except TypeError:
                pass
        if hasattr(sky, "sun_elevation"):
            sky.sun_elevation = math.radians(55); sky.sun_rotation = math.radians(150 + conv)
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.35
    except Exception as ex:
        print("sky fallback:", ex); bg.inputs["Color"].default_value = (0.6, 0.72, 0.9, 1)
    sun.data.energy = 4.0; sun.data.angle = math.radians(0.6)
    az = math.radians(150 + conv); el = math.radians(55)
    sun.rotation_euler = (math.pi / 2 - el, 0, -az + math.pi)  # light travels from azimuth az
    # ground: grass plane (procedural) replaces the blurry 10 m Sentinel texture near the building
    for o in scene.objects:
        if o.get("type") in ("ground", "context", "marker") or o.name.startswith(("FP-", "PIN ")):
            o.hide_render = True
    gm2 = bpy.data.materials.new("grass"); gm2.use_nodes = True
    gb = gm2.node_tree.nodes["Principled BSDF"]; gb.inputs["Roughness"].default_value = 0.95
    nz = gm2.node_tree.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0
    ramp = gm2.node_tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.08, 0.13, 0.03, 1); ramp.color_ramp.elements[1].color = (0.17, 0.23, 0.06, 1)
    gm2.node_tree.links.new(nz.outputs["Fac"], ramp.inputs["Fac"]); gm2.node_tree.links.new(ramp.outputs["Color"], gb.inputs["Base Color"])
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.035)); grass = bpy.context.active_object
    grass.name = "Grass_estimated"; grass["type"] = "grass"; grass.data.materials.append(gm2)
    for c_ in grass.users_collection:
        c_.objects.unlink(grass)
    col["00_Context"].objects.link(grass)
    for o in scene.objects:
        if o.type in ("MESH", "FONT") and not o.hide_render:
            pass
    # render-only interior backdrop (dark, 1.5 m behind the glass) so the hollow shell does not read as see-through;
    # NOT part of the model or any export
    import bmesh
    for l in M["levels"][:-1]:
        el = next(e for e in M["elements"] if e["type"] == "slab" and e["level"] == l["code"])
        bm = bmesh.new()
        vs = [bm.verts.new((x, y, l["ffl"] + 0.02)) for x, y in el["polygon"]]
        f_ = bm.faces.new(vs); bmesh.ops.inset_region(bm, faces=[f_], thickness=1.5)
        bmesh.ops.extrude_face_region(bm, geom=[f_]); bmesh.ops.translate(bm, vec=(0, 0, 3.2), verts=[v for v in bm.verts if v.co.z > l["ffl"] + 0.01 and v not in vs])
        me_ = bpy.data.meshes.new("backdrop_" + l["code"]); bm.to_mesh(me_); bm.free()
        ob_ = bpy.data.objects.new("RenderOnly_InteriorBackdrop_" + l["code"], me_); ob_["type"] = "render_helper"
        dm = bpy.data.materials.new("backdrop"); dm.use_nodes = True
        dm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.09, 0.09, 1)
        ob_.data.materials.append(dm); scene.collection.objects.link(ob_)
        if l["code"] == "L0":  # keep the entrance porch open: cut its footprint out of the backdrop
            sof = next((e for e in M["elements"] if e["id"] == "EN-SOFFIT"), None)
            if sof:
                bc = bmesh.new()
                vb = [bc.verts.new((x, y, -1.0)) for x, y in sof["polygon"]]
                fc = bc.faces.new(vb); ex = bmesh.ops.extrude_face_region(bc, geom=[fc])
                bmesh.ops.translate(bc, vec=(0, 0, 6.0), verts=[v for v in ex["geom"] if isinstance(v, bmesh.types.BMVert)])
                bmesh.ops.recalc_face_normals(bc, faces=bc.faces)
                mc = bpy.data.meshes.new("porch_cutter"); bc.to_mesh(mc); bc.free()
                cutter = bpy.data.objects.new("porch_cutter", mc); scene.collection.objects.link(cutter)
                mod = ob_.modifiers.new("porch", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.object = cutter; mod.solver = "EXACT"
                bpy.context.view_layer.objects.active = ob_
                bpy.ops.object.modifier_apply(modifier=mod.name)
                bpy.data.objects.remove(cutter, do_unlink=True)
    fp = M["footprint"]["local"]
    edges = M["edges"]

    def edge_pt(i, frac, z):
        a_, b_ = Vector((*fp[i], 0)), Vector((*fp[(i + 1) % (len(fp) - 1)], 0))
        p_ = a_.lerp(b_, frac); p_.z = z; return p_

    def look_at(target, true_az, dist, height, lens):
        g = math.radians(true_az + conv)
        loc = Vector(target) + Vector((math.sin(g) * dist, math.cos(g) * dist, 0)); loc.z = height
        cam.data.type = "PERSP"; cam.data.lens = lens; cam.data.clip_end = 5000
        cam.location = loc; cam.rotation_euler = (Vector(target) - loc).to_track_quat("-Z", "Y").to_euler()

    sw = next(e for e in edges if e["kind"] == "end" and 180 <= e["out_az_true"] < 270)
    ne = next(e for e in edges if e["kind"] == "end" and e is not sw)
    se_long = max((e for e in edges if e["kind"] == "long" and 90 <= e["out_az_true"] < 180), key=lambda e: e["len"])
    ent_w = M["meta"]["params"]["entrance"][0][0]
    ent_frac = (sw["len"] - 0.4 - ent_w / 2) / sw["len"]
    V2 = [("exterior_front_v2", lambda: look_at((-8, -6, 5), axis_true + 125, 95, 16, 24)),   # SE facade, oblique from S
          ("exterior_rear_v2", lambda: look_at((0, 0, 5), axis_true - 55, 78, 14, 26)),     # NW facade, oblique from N
          ("exterior_left_v2", lambda: look_at(edge_pt(sw["i"], 0.5, 6), sw["out_az_true"] + 25, 48, 5, 26)),
          ("exterior_right_v2", lambda: look_at(edge_pt(ne["i"], 0.45, 5), ne["out_az_true"] + 40, 40, 3.5, 22)),   # NE end from the ENE corner
          ("roof_v2", lambda: look_at((0, 0, 8), axis_true + 130, 105, 75, 30)),
          ("facade_detail_v2", lambda: look_at(edge_pt(se_long["i"], 0.5, 7.5), se_long["out_az_true"] - 30, 16, 2.0, 22)),
          ("entrance_detail_v2", lambda: look_at(edge_pt(sw["i"], ent_frac, 2.2), sw["out_az_true"] + 12, 15, 1.7, 24)),
          ("corner1_ene_v3", lambda: look_at((10, 5, 5), 63, 95, 4.5, 26)),      # mirrors user photos 11/111 (from the ENE corner)
          ("corner2_wsw_v3", lambda: look_at((-20, -10, 5), 300, 70, 3.0, 24))]  # mirrors user photo 2 (NW facade from the WSW side)
    only = os.environ.get("EH_ONLY")
    for name, setup in V2:
        if only and not any(k in name for k in only.split(",")):
            continue
        if os.environ.get("EH_NO_RENDER") == "1":  # rebuild .blend files only (scene/material setup kept)
            continue
        setup(); r.filepath = str(RAW / (name + ".png")); bpy.ops.render.render(write_still=True)
        print("RENDERED", name)
    for o in [o for o in scene.objects if o.get("type") == "render_helper"]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(MODELS / "EH_Exterior.blend"))

link = P / "blender" / "CIU_EH_Building.blend"
if link.exists() or link.is_symlink():
    link.unlink()
link.symlink_to(os.path.relpath(MODELS / "EH_DigitalTwin.blend", link.parent))
print("BLEND_OK", len(objs), "elements; interior layout:", has_interior)
