"""V3 digital twin: data/processed/eh_model_v3.json -> models/EH_{DigitalTwin,Exterior,Interior}_V3.blend + .glb, renders/V3_*.png

    blender -b --factory-startup --python scripts/blender_v3.py              # build + export + all renders
    EH_ONLY=front,corridors EH_RES=1920 blender -b ... (subset / lower res)    EH_NO_RENDER=1 (files only)
    EH_ENGINE=CYCLES|EEVEE (default EEVEE: clean result without a denoiser on this build)

Materials follow photo evidence where it exists (CIU photos 1+2, tour panoramas): white render, grey cladding bands,
aluminium frames, inclined glass louvers, polished grey stone corridor floor, white walls with beige dado, timber-veneer
doors.  Everything else (furniture, trees, context heights) is illustrative and tagged so in the object properties.
"""
import json, math, os, pathlib, random
import bpy
from mathutils import Vector

P = pathlib.Path(__file__).resolve().parents[1]
M = json.load(open(P / "data" / "processed" / "eh_model_v3.json"))
MODELS, REN = P / "models", P / "renders"
RES = int(os.environ.get("EH_RES", "3840"))
ONLY = [k for k in os.environ.get("EH_ONLY", "").split(",") if k]
ENGINE = os.environ.get("EH_ENGINE", "EEVEE")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"

# ----------------------------------------------------------------------------- materials
def _mat(name, base, rough=0.5, metal=0.0, trans=0.0, ior=1.45, emit=None, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if trans:
        b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = ior
        if hasattr(m, "use_raytrace_refraction"):
            m.use_raytrace_refraction = True
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1); b.inputs["Emission Strength"].default_value = emit[1]
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            pass
    m.diffuse_color = (*base, alpha if alpha < 1 else (0.35 if trans else 1.0))
    return m, m.node_tree, b


def _tex(nt, b, kind, **kw):
    """Small procedural detail: tile joints (brick), noise bump, wood grain."""
    N, L = nt.nodes, nt.links.new
    tc = N.new("ShaderNodeTexCoord")
    if kind == "tiles":
        br = N.new("ShaderNodeTexBrick"); br.offset = kw.get("offset", 0.0); br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = kw["size"]
        br.inputs["Mortar Size"].default_value = kw.get("joint", 0.004)
        br.inputs["Color1"].default_value = (*kw["c1"], 1); br.inputs["Color2"].default_value = (*kw["c2"], 1)
        br.inputs["Mortar"].default_value = (*kw["joint_c"], 1)
        L(tc.outputs["Object"], br.inputs["Vector"]); L(br.outputs["Color"], b.inputs["Base Color"])
    elif kind == "wood":
        wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 30.0; wv.inputs["Distortion"].default_value = 5.0; wv.bands_direction = "X"
        ramp = N.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*kw["c1"], 1); ramp.color_ramp.elements[1].color = (*kw["c2"], 1)
        L(tc.outputs["Object"], wv.inputs["Vector"]); L(wv.outputs["Fac"], ramp.inputs["Fac"]); L(ramp.outputs["Color"], b.inputs["Base Color"])
    if kw.get("bump"):
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = kw.get("bscale", 60.0)
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = kw["bump"]
        L(tc.outputs["Object"], nz.inputs["Vector"]); L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])


MATS = {}
def mat(name):
    if name in MATS:
        return MATS[name]
    if name == "interior_wall":  # white upper wall, light beige dado to ~1.1 m, dark skirting (CIU photo 2)
        m, nt, b = _mat(name, (0.86, 0.86, 0.84), 0.8)
        N, L = nt.nodes, nt.links.new
        geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ")
        at = N.new("ShaderNodeAttribute"); at.attribute_type = "OBJECT"; at.attribute_name = "ffl"
        sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
        L(geo.outputs["Position"], sep.inputs[0]); L(sep.outputs["Z"], sub.inputs[0]); L(at.outputs["Fac"], sub.inputs[1])
        ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.10, 0.10, 0.10, 1)
        ramp.color_ramp.elements[1].position = 0.10 / 4; ramp.color_ramp.elements[1].color = (0.60, 0.54, 0.45, 1)
        e3 = ramp.color_ramp.elements.new(1.10 / 4); e3.color = (0.86, 0.86, 0.84, 1)
        dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = 4.0
        L(sub.outputs[0], dv.inputs[0]); L(dv.outputs[0], ramp.inputs["Fac"]); L(ramp.outputs["Color"], b.inputs["Base Color"])
    elif name == "stone_polished":
        m, nt, b = _mat(name, (0.28, 0.29, 0.30), 0.06)
        _tex(nt, b, "tiles", size=(1.2, 0.6), c1=(0.25, 0.26, 0.27), c2=(0.31, 0.32, 0.33), joint_c=(0.20, 0.20, 0.21), joint=0.002)
    elif name == "ceramic_floor":
        m, nt, b = _mat(name, (0.75, 0.75, 0.73), 0.25)
        _tex(nt, b, "tiles", size=(0.3, 0.3), c1=(0.74, 0.74, 0.72), c2=(0.78, 0.78, 0.76), joint_c=(0.5, 0.5, 0.5))
    elif name == "timber_veneer":
        m, nt, b = _mat(name, (0.55, 0.40, 0.26), 0.45)
        _tex(nt, b, "wood", c1=(0.40, 0.27, 0.16), c2=(0.50, 0.35, 0.21))
    elif name == "furniture_mix":
        m, nt, b = _mat(name, (0.62, 0.50, 0.36), 0.5)
        _tex(nt, b, "wood", c1=(0.55, 0.44, 0.31), c2=(0.68, 0.56, 0.41))
    elif name == "grass":
        m, nt, b = _mat(name, (0.15, 0.22, 0.06), 0.95)
        N, L = nt.nodes, nt.links.new
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4
        ramp = N.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.10, 0.15, 0.04, 1); ramp.color_ramp.elements[1].color = (0.30, 0.30, 0.12, 1)
        L(nz.outputs["Fac"], ramp.inputs["Fac"]); L(ramp.outputs["Color"], b.inputs["Base Color"])
    elif name == "paving":  # light concrete pavers (CIU photo 1)
        m, nt, b = _mat(name, (0.62, 0.61, 0.58), 0.85)
        _tex(nt, b, "tiles", size=(0.4, 0.2), offset=0.5, c1=(0.60, 0.59, 0.56), c2=(0.66, 0.65, 0.62), joint_c=(0.45, 0.45, 0.43), joint=0.008, bump=0.15)
    elif name == "render_white":
        m, nt, b = _mat(name, (0.86, 0.86, 0.84), 0.85); _tex(nt, b, "noise", bump=0.04, bscale=80)
    else:
        P_ = {"interior_white": ((0.88, 0.88, 0.86), 0.8), "ceiling_white": ((0.90, 0.90, 0.89), 0.9),
              "vinyl_floor": ((0.58, 0.56, 0.52), 0.5), "timber_frame": ((0.50, 0.36, 0.23), 0.5),
              "steel_white": ((0.85, 0.85, 0.85), 0.35), "stone_stair": ((0.55, 0.55, 0.55), 0.25),
              "shadow_gap": ((0.02, 0.02, 0.02), 0.6), "whiteboard": ((0.92, 0.93, 0.93), 0.15),
              "ceramic": ((0.93, 0.93, 0.92), 0.12), "laminate_grey": ((0.55, 0.57, 0.60), 0.4),
              "context_grey": ((0.78, 0.77, 0.74), 0.85), "cladding_grey": ((0.36, 0.38, 0.41), 0.45),
              "concrete_light": ((0.72, 0.71, 0.68), 0.8), "concrete": ((0.60, 0.60, 0.60), 0.8),
              "roof_membrane": ((0.33, 0.33, 0.35), 0.9), "roof_light": ((0.66, 0.67, 0.69), 0.7),
              "panel_white": ((0.87, 0.87, 0.86), 0.55), "sign_black": ((0.02, 0.02, 0.02), 0.5),
              "trunk": ((0.25, 0.18, 0.12), 0.9), "foliage": ((0.12, 0.22, 0.07), 0.9), "foliage2": ((0.18, 0.26, 0.09), 0.9)}
        if name in P_:
            m, nt, b = _mat(name, *P_[name])
        elif name == "alu":
            m, nt, b = _mat(name, (0.78, 0.79, 0.81), 0.3, metal=1.0)
        elif name == "steel":
            m, nt, b = _mat(name, (0.42, 0.42, 0.44), 0.45, metal=1.0)
        elif name == "glass":
            m, nt, b = _mat(name, (0.80, 0.87, 0.90), 0.02, trans=1.0)
        elif name == "glass_louver":  # light green-grey glass blades (CIU photo 1)
            m, nt, b = _mat(name, (0.70, 0.80, 0.78), 0.12, trans=0.55)
        elif name == "glass_dark":
            m, nt, b = _mat(name, (0.03, 0.035, 0.04), 0.05, metal=0.3)
        elif name == "emissive_panel":
            m, nt, b = _mat(name, (0.95, 0.95, 0.95), 0.4, emit=((1.0, 0.97, 0.92), 6.0))
        else:
            m, nt, b = _mat(name, (0.6, 0.6, 0.6), 0.6)
    MATS[name] = m
    return m


TYPE_MAT = {"wall": "render_white", "parapet": "render_white", "shading": "render_white", "slab": "concrete", "roof": "roof_membrane",
            "window": "glass", "frame": "alu", "louver": "glass_louver", "bracket": "steel", "column": "render_white",
            "context_massing": "context_grey", "partition": "interior_wall"}
EXTERIOR_T = {"wall", "window", "frame", "louver", "bracket", "cladding", "coping", "parapet", "shading", "roof", "roof_volume",
              "column", "landing", "step", "paving", "entrance_wall", "entrance_soffit", "entrance_door", "infill_panel", "skylight", "slab"}
SPACE_T = {"room", "toilet", "unallocated", "lightwell", "space", "space_gross"}
SKIP_T = {"footprint", "context"}

# ----------------------------------------------------------------------------- collections
def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or scene.collection).children.link(c); return c


C = {"ext": coll("EH_Exterior"), "roof": coll("EH_Roof"), "env": coll("Environment_illustrative"), "spaces": coll("IfcSpace_volumes")}
for c in ("L0", "L1", "L2"):
    C[c] = coll(f"EH_Interior_{c}")
C["spaces"].hide_render = True; C["spaces"].hide_viewport = True


def link(ob, c):
    for u in list(ob.users_collection):
        u.objects.unlink(ob)
    c.objects.link(ob)


OBJ = []
for e in M["elements"]:
    t = e["type"]
    if t in SKIP_T or not e.get("mesh"):
        continue
    me = bpy.data.meshes.new(e["id"])
    me.from_pydata([tuple(v) for v in e["mesh"]["v"]], [], [tuple(f) for f in e["mesh"]["f"]])
    me.validate(); me.update()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(e["id"], me)
    mname = e.get("material") or TYPE_MAT.get(t, "concrete")
    ob.data.materials.append(mat(mname))
    for k in ("id", "type", "confidence", "source", "level", "room", "room_type", "material"):
        if e.get(k) is not None:
            ob[k] = str(e[k])[:500]
    if t == "partition":
        ob["ffl"] = float(e.get("ffl", 0.0))
    exterior = (t in EXTERIOR_T or bool(e.get("exterior"))) and t not in ("door",) or (t == "door" and e.get("exterior"))
    ob["exterior"] = bool(exterior)
    if t in SPACE_T:
        link(ob, C["spaces"])
    elif t == "context_massing":
        link(ob, C["env"])
    elif e.get("level") == "RF" or t in ("roof", "roof_volume", "parapet", "coping", "skylight"):
        link(ob, C["roof"])
    elif exterior or e.get("level") is None:
        link(ob, C["ext"])
    else:
        link(ob, C[e["level"]])
    if mname in ("glass", "glass_louver"):
        ob.visible_shadow = False  # EEVEE: let daylight through glazing/skylight
    OBJ.append(ob)

for e in M["elements"]:  # lettering (CIU photo 1; NE lettering from user photos)
    if e["type"] == "signage":
        cu = bpy.data.curves.new(e["id"], "FONT"); cu.body = e["text"]; cu.size = e["height"]; cu.extrude = 0.015
        if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
            cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", check_existing=True)
        cu.align_x = "CENTER"; cu.align_y = "CENTER"
        tx = bpy.data.objects.new(e["id"], cu); tx.location = e["pos"]
        nx, ny = e["normal"]; tx.rotation_euler = (math.radians(90), 0, math.atan2(ny, nx) + math.radians(90))
        tx.data.materials.append(mat("sign_black"))
        tx["type"] = "signage"; tx["confidence"] = e["confidence"]; tx["source"] = e["source"]; tx["exterior"] = True
        C["ext"].objects.link(tx); OBJ.append(tx)

# ----------------------------------------------------------------------------- environment (illustrative)
fp = [tuple(p) for p in M["footprint"]["local"]]


def inside(poly, x, y):
    c = False
    for i in range(len(poly) - 1):
        (x1, y1), (x2, y2) = poly[i], poly[i + 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            c = not c
    return c


def dist_poly(poly, x, y):
    d = 1e9
    for i in range(len(poly) - 1):
        a, b = Vector(poly[i]), Vector(poly[i + 1]); p = Vector((x, y))
        ab = b - a; t = max(0, min(1, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
        d = min(d, (a + ab * t - p).length)
    return 0 if inside(poly, x, y) else d


bpy.ops.mesh.primitive_plane_add(size=800, location=(0, 0, -0.03)); gr = bpy.context.active_object
gr.name = "Ground_grass_illustrative"; gr["type"] = "ground"; gr["confidence"] = "estimated"
gr["source"] = "illustrative lawn (CIU photo 1 shows lawn beside paved paths); terrain not surveyed (flat)"
gr.data.materials.append(mat("grass")); link(gr, C["env"])

masses = [[tuple(v[:2]) for v in e["mesh"]["v"][: len(e["mesh"]["v"]) // 2]] + [tuple(e["mesh"]["v"][0][:2])]
          for e in M["elements"] if e["type"] == "context_massing"]
paving = [[tuple(v[:2]) for v in e["mesh"]["v"][: len(e["mesh"]["v"]) // 2]] + [tuple(e["mesh"]["v"][0][:2])]
          for e in M["elements"] if e["type"] == "paving"]
# one trunk + canopy mesh, linked duplicates
bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.18, depth=3.0, location=(0, 0, 1.5)); trunk = bpy.context.active_object
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=2.4, location=(0, 0, 4.6)); can = bpy.context.active_object
can.scale = (1, 1, 0.85); bpy.ops.object.transform_apply(scale=True)
tx_ = bpy.data.textures.new("canopy", "CLOUDS"); tx_.noise_scale = 0.9
dm_ = can.modifiers.new("d", "DISPLACE"); dm_.texture = tx_; dm_.strength = 0.9
bpy.context.view_layer.objects.active = can; bpy.ops.object.modifier_apply(modifier="d"); bpy.ops.object.shade_smooth()
trunk.data.materials.append(mat("trunk")); can.data.materials.append(mat("foliage"))
bpy.ops.object.select_all(action="DESELECT"); trunk.select_set(True); can.select_set(True)
bpy.context.view_layer.objects.active = trunk; bpy.ops.object.join(); tree = trunk; tree.name = "Tree_proto"
link(tree, C["env"]); tree.hide_render = True; tree.hide_viewport = True
rng = random.Random(20261223); n_tree = 0
for _ in range(2500):
    x, y = rng.uniform(-150, 150), rng.uniform(-150, 150)
    r = math.hypot(x, y)
    if r < 20 or r > 150 or dist_poly(fp, x, y) < 20 or any(dist_poly(p, x, y) < 2.5 for p in paving) or any(dist_poly(p, x, y) < 5 for p in masses):
        continue
    t = bpy.data.objects.new(f"Tree_{n_tree:03d}", tree.data); s = rng.uniform(0.7, 1.35)
    t.location = (x, y, 0); t.scale = (s, s, s * rng.uniform(0.9, 1.2)); t.rotation_euler.z = rng.uniform(0, 6.28)
    t["type"] = "tree"; t["confidence"] = "estimated"; t["source"] = "ILLUSTRATIVE planting; species/positions not surveyed"
    C["env"].objects.link(t); n_tree += 1
    if n_tree >= 140:
        break

# ----------------------------------------------------------------------------- light, world, camera
conv = M["meta"]["grid_convergence_deg"]; axis_true = M["footprint"]["principal_axis_bearing_true_deg"]
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); scene.collection.objects.link(sun)
sun.data.energy = 4.0; sun.data.angle = math.radians(0.6)
az, el = math.radians(200 + conv), math.radians(55)  # sun from the S: SW end + SE facade both lit, as in CIU photo 1
sun.rotation_euler = (math.pi / 2 - el, 0, -az + math.pi)
w = bpy.data.worlds.new("World"); scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
sky = nt.nodes.new("ShaderNodeTexSky")
for tp in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
    try:
        sky.sky_type = tp; break
    except TypeError:
        pass
if hasattr(sky, "sun_elevation"):
    sky.sun_elevation = el; sky.sun_rotation = az
    sky.sun_disc = False
nt.links.new(sky.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.30
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.clip_start = 0.05; cam.data.clip_end = 3000
scene["model_meta"] = json.dumps({k: M["meta"][k] for k in ("crs", "local_origin_utm", "units", "local_axes", "grid_convergence_deg")})
scene["levels"] = json.dumps(M["levels"])
scene["disclaimer"] = "Reconstruction from public + photographic evidence. Not surveyed. See object property 'confidence'."

# ----------------------------------------------------------------------------- files
def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=str(path)); print("SAVED", path)


def glb(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_extras=True,
                              export_apply=True, export_yup=True, export_lights=False, export_cameras=False)
    print("GLB", path, os.path.getsize(path) // 1024, "kB")


render_objs = [o for o in scene.objects if o.type in ("MESH", "FONT") and o.name != "Tree_proto" and o.users_collection[0] is not C["spaces"]]
save(MODELS / "EH_DigitalTwin_V3.blend")
glb(MODELS / "EH_DigitalTwin_V3.glb", [o for o in render_objs if o.get("type") != "ground"])
ext_objs = [o for o in render_objs if o.get("exterior") or o.users_collection[0] in (C["roof"], C["env"])]
glb(MODELS / "EH_Exterior_V3.glb", [o for o in ext_objs if o.get("type") != "ground"])

# ----------------------------------------------------------------------------- renders
r = scene.render
r.resolution_x, r.resolution_y = RES, int(RES * 9 / 16)
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"
r.use_stamp = True; r.use_stamp_note = True
for a in ("date", "time", "render_time", "frame", "frame_range", "memory", "hostname", "camera", "lens", "scene", "filename", "marker", "sequencer_strip"):
    if hasattr(r, "use_stamp_" + a):
        setattr(r, "use_stamp_" + a, False)
r.stamp_font_size = max(12, RES // 110); r.stamp_background = (0, 0, 0, 0.85); r.stamp_foreground = (1, 1, 1, 1)
try:
    scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
if ENGINE == "CYCLES":
    r.engine = "CYCLES"; cy = scene.cycles
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences; cp.compute_device_type = "CUDA"; cp.get_devices()
        for d in cp.devices:
            d.use = d.type == "CUDA"
        cy.device = "GPU"
    except Exception as ex:
        print("GPU unavailable", ex)
    cy.samples = int(os.environ.get("EH_SAMPLES", "256")); cy.use_adaptive_sampling = True; cy.use_denoising = False
else:
    r.engine = "BLENDER_EEVEE"; ee = scene.eevee
    ee.taa_render_samples = int(os.environ.get("EH_SAMPLES", "64"))
    for k, v in (("use_raytracing", True), ("use_shadows", True), ("shadow_resolution_scale", 1.0), ("use_gtao", True),
                 ("fast_gi_method", "GLOBAL_ILLUMINATION"), ("use_fast_gi", True)):
        if hasattr(ee, k):
            try:
                setattr(ee, k, v)
            except Exception:
                pass
    if hasattr(ee, "ray_tracing_options"):
        ee.ray_tracing_options.resolution_scale = "1"
    if hasattr(ee, "ray_tracing_method"):
        ee.ray_tracing_method = "SCREEN"
scene.view_settings.exposure = float(os.environ.get("EH_EXPOSURE", "-0.6"))
fpts = M["footprint"]["local"]; edges = M["edges"]


def look(target, true_az, dist, height, lens, persp=True):
    g = math.radians(true_az + conv)
    loc = Vector(target) + Vector((math.sin(g) * dist, math.cos(g) * dist, 0)); loc.z = height
    cam.data.type = "PERSP"; cam.data.lens = lens
    cam.location = loc; cam.rotation_euler = (Vector(target) - loc).to_track_quat("-Z", "Y").to_euler()


def edge_pt(i, frac, z):
    a_, b_ = Vector((*fpts[i], 0)), Vector((*fpts[(i + 1) % (len(fpts) - 1)], 0))
    p_ = a_.lerp(b_, frac); p_.z = z; return p_


def visible(pred):
    for o in render_objs:
        o.hide_render = not pred(o)


LVZ = {l["code"]: l["ffl"] for l in M["levels"]}
ALL = lambda o: True
sw = next(e for e in edges if e["kind"] == "end" and 180 <= e["out_az_true"] < 270)
ne = next(e for e in edges if e["kind"] == "end" and e is not sw)
se_long = max((e for e in edges if e["kind"] == "long" and 90 <= e["out_az_true"] < 180), key=lambda e: e["len"])
rh = M["meta"]["v3_lightwell_rhombus"]
lwc = Vector((sum(p[0] for p in rh) / 4, sum(p[1] for p in rh) / 4, 0))
ax = Vector((math.sin(math.radians(axis_true + conv)), math.cos(math.radians(axis_true + conv)), 0))
NOTE = " | CIU EH V3 - exterior image-derived; interior layout ESTIMATED; trees/lawn/context blocks ILLUSTRATIVE; not surveyed"


def plan_view(code):
    order = ["L0", "L1", "L2", "RF"]
    above = set(order[order.index(code) + 1:])
    def pred(o):
        lv = o.get("level")
        if o.get("type") in ("ceiling", "light_fixture") and lv == code:
            return False
        if o.get("type") in ("tree", "context_massing"):
            return True
        if o.get("type") == "ground" or o.get("type") == "paving":
            return True
        if lv in above or o.users_collection[0] is C["roof"]:
            return False
        if o.get("type") in ("shading", "louver", "bracket", "frame") and lv == code:  # keep facade elements of this storey
            return True
        return lv in order[: order.index(code) + 1] or lv is None
    return pred


def floor_cam(code):
    look((0, 0, LVZ[code]), axis_true + 120, 70, LVZ[code] + 95, 30)


SP = [Vector((*p, 0)) for p in M["spine"]]
_seg = min(range(len(SP) - 1), key=lambda i: (SP[i] + (SP[i + 1] - SP[i]) * max(0, min(1, (lwc - SP[i]).dot(SP[i + 1] - SP[i]) / (SP[i + 1] - SP[i]).length_squared)) - lwc).length)
cdir = (SP[_seg + 1] - SP[_seg]).normalized()


def corridor_cam():  # mirrors CIU photo 2: eye level in the L0 corridor, looking along it towards the light well
    eye = lwc - cdir * 5.0; eye.z = LVZ["L0"] + 0.95   # photo 2: camera ~0.95 m high, nearly level (QA perspective analysis)
    tgt = lwc + cdir * 6.0; tgt.z = LVZ["L0"] + 2.3
    cam.data.type = "PERSP"; cam.data.lens = 15
    cam.location = eye; cam.rotation_euler = (tgt - eye).to_track_quat("-Z", "Y").to_euler()


HELP = []
for e in M["elements"]:
    if e["id"] in ("LF-L0-CORR", "LF-L1-CORR", "LF-L2-CORR"):
        v = e["mesh"]["v"]
        for k in range(0, len(v), 8):
            c = Vector([sum(q[i] for q in v[k:k + 8]) / 8 for i in range(3)])
            if (c.xy - lwc.xy).length < 22:
                L_ = bpy.data.lights.new("corr_light", "AREA"); L_.shape = "RECTANGLE"; L_.size, L_.size_y = 1.2, 0.3
                L_.energy = 90; L_.color = (1.0, 0.96, 0.9)
                lo = bpy.data.objects.new("RenderHelper_CorrLight", L_); lo.location = c - Vector((0, 0, 0.05))
                lo.hide_render = True; scene.collection.objects.link(lo); HELP.append(lo)
sky_l = bpy.data.lights.new("skylight_fill", "AREA"); sky_l.size = 2.5; sky_l.energy = 2500
skl = bpy.data.objects.new("RenderHelper_Skylight", sky_l); skl.location = (lwc.x, lwc.y, LVZ["L2"] + 3.0)
skl.hide_render = True; scene.collection.objects.link(skl); HELP.append(skl)
bounce = bpy.data.lights.new("floor_bounce_fake", "AREA"); bounce.size = 10; bounce.energy = 450; bounce.color = (0.95, 0.93, 0.9)
bo = bpy.data.objects.new("RenderHelper_FloorBounce", bounce); bo.location = (lwc.x, lwc.y, LVZ["L0"] + 0.3)
bo.rotation_euler = (math.pi, 0, 0)  # faces up: stands in for light bounced off the polished floor (EEVEE has little GI)
bo.hide_render = True; scene.collection.objects.link(bo); HELP.append(bo)
EXPO = {"V3_interior_corridors": 0.0}


def exploded(on):
    off = {"L0": 0.0, "L1": 9.0, "L2": 18.0, "RF": 27.0}
    for o in render_objs:
        lv = o.get("level")
        if lv in off and o.get("type") not in ("tree",):
            o.location.z = off[lv] if on else 0.0


def ext_vis(o):
    return o.get("type") not in ("ceiling",) or True


SHOTS = [
    ("V3_exterior_front", "SE facade (louvers, trays) seen from the south lawn", ALL, lambda: look((-6, -6, 5), axis_true + 115, 78, 6, 24)),
    ("V3_exterior_rear", "NW facade, flush ribbon glazing (CIU tour, user photo 2)", ALL, lambda: look((0, 0, 5), axis_true - 60, 95, 12, 26)),
    ("V3_exterior_left", "SW end: cladding bands, window boxes, lettering, corner porch (CIU photo 1)", ALL,
     lambda: look(edge_pt(sw["i"], 0.72, 5.8), sw["out_az_true"] - 36, 17, 1.4, 15)),  # CIU photo 1 viewpoint (building fills the frame)
    ("V3_exterior_right", "NE end: solid end wall, terrace on columns, NW-corner loggias (user photos, tour)", ALL,
     lambda: look(edge_pt(ne["i"], 0.45, 5), ne["out_az_true"] + 35, 45, 4.0, 22)),
    ("V3_roof", "Roof: membrane, parapet, raised central volume + skylight (tour drone panoramas)", ALL, lambda: look((0, 0, 10), axis_true + 135, 110, 80, 30)),
    ("V3_facade_details", "SE facade detail: slab-edge trays, inclined glass louvers on brackets, ribbon glazing", ALL,
     lambda: look(edge_pt(se_long["i"], 0.55, 7.0), se_long["out_az_true"] - 32, 15, 2.0, 20)),
    ("V3_ground_floor", "Ground floor (L0) cutaway - interior layout ESTIMATED from FIBAA room list", plan_view("L0"), lambda: floor_cam("L0")),
    ("V3_first_floor", "First floor (L1) cutaway - light-well void, stairs; layout ESTIMATED", plan_view("L1"), lambda: floor_cam("L1")),
    ("V3_second_floor", "Second floor (L2) cutaway - layout ESTIMATED", plan_view("L2"), lambda: floor_cam("L2")),
    ("V3_interior_corridors", "L0 corridor under the light well - compare CIU photo 2 (finishes image-derived, position estimated)", ALL, corridor_cam),
    ("V3_exploded_building", "Exploded storeys L0 / L1 / L2 / roof - stairs connect all floors", lambda o: o.get("type") not in ("tree", "context_massing"), None),
]
if os.environ.get("EH_NO_RENDER") != "1":
    for name, cap, pred, setup in SHOTS:
        if ONLY and not any(k in name for k in ONLY):
            continue
        visible(pred)
        if name == "V3_exploded_building":
            exploded(True); look((0, 0, 14), axis_true + 120, 125, 70, 30)
            for o in render_objs:
                if o.get("type") in ("ceiling", "light_fixture"):
                    o.hide_render = True
        else:
            setup()
        for h in HELP:
            h.hide_render = name != "V3_interior_corridors"
        scene.view_settings.exposure = EXPO.get(name, float(os.environ.get("EH_EXPOSURE", "-0.6")))
        bg.inputs["Strength"].default_value = 0.04 if name == "V3_interior_corridors" else 0.30
        r.stamp_note_text = cap + NOTE
        for o in render_objs:  # keep foreground trees out of the lens
            if o.get("type") == "tree" and not o.hide_render and (o.location.xy - cam.location.xy).length < 28:
                o.hide_render = True
        r.filepath = str(REN / (name + ".png")); bpy.ops.render.render(write_still=True); print("RENDERED", name)
        exploded(False)
    visible(ALL)

# ----------------------------------------------------------------------------- split files
for h in HELP:
    bpy.data.objects.remove(h, do_unlink=True)
save(MODELS / "EH_DigitalTwin_V3.blend")
keep_int = {"wall", "window", "slab", "frame"}
for o in list(scene.objects):  # interior file: interior + the storey shell (walls/windows/slabs) for context
    if o.type in ("MESH", "FONT") and not (o.users_collection[0] in (C["L0"], C["L1"], C["L2"], C["spaces"]) or o.get("type") in keep_int):
        bpy.data.objects.remove(o, do_unlink=True)
save(MODELS / "EH_Interior_V3.blend")
bpy.ops.wm.open_mainfile(filepath=str(MODELS / "EH_DigitalTwin_V3.blend"))
for o in list(bpy.context.scene.objects):
    if o.type in ("MESH", "FONT") and not (o.get("exterior") or o.users_collection[0].name in ("EH_Roof", "Environment_illustrative")):
        bpy.data.objects.remove(o, do_unlink=True)
save(MODELS / "EH_Exterior_V3.blend")
print("BLENDER_V3_OK objects:", len(OBJ), "trees:", n_tree)
