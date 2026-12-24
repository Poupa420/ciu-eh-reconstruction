"""V4 element files -> models/EH_VisualTwin_V4.{blend,glb}, models/EH_EngineeringBIM_V4.{blend,glb}, renders/V4_*.png

    blender -b --python-exit-code 1 --python scripts/v4/blender_v4.py                   everything, 3840x2160
    EH_RES=960 EH_OUT=/tmp/x EH_ONLY=exterior_front,corridor EH_NO_FILES=1 blender -b ...   low-res subset
EH_OUT redirects models and renders; EH_NO_FILES skips the models; EH_NO_RENDER skips the renders.
Do not pass --factory-startup: this Blender build finds numpy/cattrs only through the user scripts folder (reports/V4_BLENDER_ENVIRONMENT.md)."""
import json, math, os, pathlib, sys
from collections import Counter
from compression import zstd
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from assemble_ifc import D, LEV, MAT, P, load

RES, ONLY = int(os.environ.get("EH_RES", 3840)), [k for k in os.environ.get("EH_ONLY", "").split(",") if k]
FILES, OUT = "EH_NO_FILES" not in os.environ, os.environ.get("EH_OUT")
REN, MOD = (pathlib.Path(OUT), pathlib.Path(OUT)) if OUT else (P / "renders", P / "models"); REN.mkdir(parents=True, exist_ok=True)
FFL = {**LEV["ffl"], "RF": LEV["roof_slab_top"], "EXT": 0.}
ELS = load(); META = {e["id"]: e for e in ELS}
CLASS_COL = {"IfcWall": "D9D2C3", "IfcWindow": "6FB7D6", "IfcDoor": "C98A4B", "IfcShadingDevice": "E0B13C", "IfcSlab": "A7A7A7", "IfcSpace": "9BD3A0", "IfcStairFlight": "B07CC6",
             "IfcRailing": "D46A6A", "IfcColumn": "5B7DB1", "IfcCovering": "E8E3EF", "IfcCurtainWall": "3F8FB5", "IfcBuildingElementProxy": "8F8F6B", "IfcFurniture": "7A9E7E"}
lin = lambda c: tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
hexrgb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
LOOK = {"roof_membrane": "B1A894", "sign_red": "521019", "grass": "6B6C52", "blind_white": "F4F1E8", "alu_dark_soft": "777B7E", "grey_metal_panel": "6B7C93"}   # tuned against photo 1 and the drone views under this file's light; the IFC keeps the colours of MAT
rgb = lambda key: hexrgb(LOOK.get(key) or MAT[key][0])
FP = np.array(json.load(open(D / "footprint.json"))["v4_adopted"]["outline"]); _a = FP[-3] - FP[-1] + FP[-4] - FP[1]
AXIS = math.atan2(_a[1], _a[0])                                        # long axis of the building in the plan frame (SW end -> NE end)


# ---------------------------------------------------------------- materials (generated image textures, so render and GLB agree)
def texture(key):
    """(tint map around 1.0, tile size in m) or None.  Own procedural patterns, no photo pixels."""
    n = 512; r = np.random.default_rng(sum(map(ord, key))); y, x = np.mgrid[0:n, 0:n] / n
    def noise(k):   # periodic value noise
        g = r.random((k, k)); a, b = (y * k).astype(int), (x * k).astype(int); s = lambda q: q * q * (3 - 2 * q); p, q = s(y * k - a), s(x * k - b); a1, b1 = (a + 1) % k, (b + 1) % k
        return (g[a, b] * (1 - q) + g[a, b1] * q) * (1 - p) + (g[a1, b] * (1 - q) + g[a1, b1] * q) * p - .5
    joint = lambda nx, ny, w, off=0.: ((x * nx + off * (np.floor(y * ny) % 2)) % 1 < w * nx) | ((y * ny) % 1 < w * ny)
    if key == "terrazzo_grey": g = noise(256); t = 1 + .03 * noise(5) + .06 * noise(120) - .22 * (g > .30) + .20 * (g < -.32); t[joint(1, 1, .0028)] *= .72; return t, .9   # one slab per tile, light and dark chips of about 3 mm
    if key == "paving": t = 1 + .08 * noise(5) + .10 * noise(128); t[joint(2, 4, .006, .5)] *= .75; return t, 1.6
    if key == "grass": return 1 + .10 * noise(40) + .20 * noise(170), 9.
    if key == "door_timber": return 1 + .10 * np.sin(2 * np.pi * (x * 14 + .5 * noise(4))) + .15 * noise(100), .6
    if key in ("roof_membrane", "stair_stone", "granite_sill"): return 1 + .03 * noise(7) + .07 * noise(140), 3.1
    if key == "steel_brushed": return np.repeat(1 + .16 * (r.random((1, n)) - .5), n, 0), .5
    if key == "white_render": return 1 + .03 * noise(7) + .03 * noise(140), 2.5


def principled(name, col, rough, metal=0.):
    m = bpy.data.materials.new(name); b = m.node_tree.nodes["Principled BSDF"]; m.diffuse_color = (*col, 1)
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m, m.node_tree, b


def material(key):
    if key in bpy.data.materials: return bpy.data.materials[key]
    if key == "light_panel":
        m, nt, b = principled(key, (.9, .9, .88), .5); b.inputs["Emission Color"].default_value = (1, .97, .92, 1); b.inputs["Emission Strength"].default_value = 0.; return m   # off by day; shot() lights them indoors
    if key == "roof_riser": return principled(key, lin(hexrgb("6F675B")), .9)[0]
    row = {"glass_shaded": "glass_clear", "panel_as_glass": "glass_clear", "alu_dark_soft": "alu_dark"}.get(key, key); m, nt, b = principled(key, lin(rgb(key if key in LOOK else row)), MAT[row][1], MAT[row][2]); t = texture(key)
    if t:
        im = bpy.data.images.new("tex_" + key, 512, 512); px = np.ones((512, 512, 4)); px[..., :3] = np.clip(np.array(rgb(key)) * t[0][..., None], 0, 1)
        im.pixels.foreach_set(px[::-1].astype("f4").ravel()); im.pack(); q = nt.nodes.new("ShaderNodeTexImage"); q.image = im
        nt.links.new(q.outputs["Color"], b.inputs["Base Color"]); m["tile_m"] = t[1]
    if key == "blind_white": b.inputs["Emission Color"].default_value = (*lin(rgb(key)), 1); b.inputs["Emission Strength"].default_value = 0.
    if key == "grass":   # GLB: tiled image.  Render: noise in world metres at two scales, so nothing repeats
        N, L = nt.nodes.new, nt.links.new; out, pr, geo, mul = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"), N("ShaderNodeNewGeometry"), None; out.name = "RenderOut"; pr.inputs["Roughness"].default_value = .95; pr.inputs["Specular IOR Level"].default_value = .1
        for size, lo, hi, det in ((14., .88, 1.12, 3.), (.35, .78, 1.22, 4.)):
            ns, mr = N("ShaderNodeTexNoise"), N("ShaderNodeMapRange"); ns.inputs["Scale"].default_value = 1 / size; ns.inputs["Detail"].default_value = det; L(geo.outputs["Position"], ns.inputs["Vector"]); L(ns.outputs[0], mr.inputs[0])
            for k, x in (("From Min", .3), ("From Max", .7), ("To Min", lo), ("To Max", hi)): mr.inputs[k].default_value = x
            if mul is None: mul = mr
            else: mm = N("ShaderNodeMath"); mm.operation = "MULTIPLY"; L(mul.outputs[0], mm.inputs[0]); L(mr.outputs[0], mm.inputs[1]); mul = mm
        vs = N("ShaderNodeVectorMath"); vs.operation = "SCALE"; vs.inputs[0].default_value = lin(rgb(key)); L(mul.outputs[0], vs.inputs["Scale"]); L(vs.outputs[0], pr.inputs["Base Color"]); L(pr.outputs[0], out.inputs["Surface"]); out.is_active_output = True
    if key.startswith("glass_") or key == "panel_as_glass":   # GLB: alpha blend.  Render: Fresnel mirror over a clear, slightly tinted layer, so the blinds behind show (photo 1), no refraction needed for thin panes
        b.inputs["Alpha"].default_value = .25; b.inputs["Base Color"].default_value = (.40, .48, .51, 1); m.surface_render_method = "BLENDED"; m.use_backface_culling = True   # one layer per pane, or the tint depends on face order
        N, L = nt.nodes.new, nt.links.new; out = N("ShaderNodeOutputMaterial"); out.name = "RenderOut"
        mx, tr, gl, fr, veil, df, mr, skyc, add = (N("ShaderNode" + k) for k in ("MixShader", "BsdfTransparent", "BsdfGlossy", "Fresnel", "MixShader", "BsdfDiffuse", "MapRange", "Emission", "AddShader"))
        # the lighting sky is dimmer and warmer than the visible one, so its mirror image is added by direction: paving below the horizon, pale haze at it, blue above
        tc, sx, rampn = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeValToRGB"); L(tc.outputs["Reflection"], sx.inputs[0]); L(sx.outputs[2], rampn.inputs[0]); L(rampn.outputs[0], skyc.inputs[0]); L(gl.outputs[0], add.inputs[0]); L(skyc.outputs[0], add.inputs[1])
        el = rampn.color_ramp.elements; el[0].position, el[0].color = 0., (.42, .47, .52, 1); el[1].position, el[1].color = .75, (.16, .33, .62, 1); q = el.new(.06); q.color = (.62, .78, .95, 1); q = el.new(.35); q.color = (.36, .57, .86, 1)
        df.inputs[0].default_value = (.30, .35, .38, 1); veil.inputs[0].default_value = .28; mr.inputs["To Min"].default_value = .32; L(tr.outputs[0], veil.inputs[1]); L(df.outputs[0], veil.inputs[2]); L(fr.outputs[0], mr.inputs[0]); veil.name, mr.name, skyc.name = "veil", "mirror", "sky"
        tr.inputs[0].default_value = (.80, .86, .86, 1); gl.inputs["Color"].default_value = (.86, .96, 1., 1); gl.inputs["Roughness"].default_value = .02; fr.inputs[0].default_value = 1.9
        L(mr.outputs[0], mx.inputs[0]); L(veil.outputs[0], mx.inputs[1]); L(add.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"]); out.is_active_output = True
        if key == "glass_shaded": tr.inputs[0].default_value = (.045, .055, .065, 1); b.inputs["Alpha"].default_value = .8; b.inputs["Base Color"].default_value = (.03, .04, .05, 1); glass_look(m, .04, .10, .25)
        if key == "panel_as_glass":   # opaque wall panel between the SW panes: same mirror, black behind it
            m.surface_render_method = "DITHERED"; b.inputs["Alpha"].default_value = 1.; b.inputs["Base Color"].default_value = (.03, .04, .05, 1); b.inputs["Roughness"].default_value = .15; df.inputs[0].default_value = (.012, .016, .02, 1); glass_look(m, 1., .10, .25)
    return m


def glass_look(m, veil, mirror, sky):
    n = m.node_tree.nodes; n["veil"].inputs[0].default_value = veil; n["mirror"].inputs["To Min"].default_value = mirror; n["sky"].inputs[1].default_value = sky


def class_material(c, clear):
    """clear: panes (role glazing) and rooms; frames and every other part of the same class are opaque"""
    k = "class_" + c + ("_glazing" if clear and c != "IfcSpace" else "")
    if k in bpy.data.materials: return bpy.data.materials[k]
    m, nt, b = principled(k, lin(hexrgb(CLASS_COL[c])), .7)
    if clear: b.inputs["Alpha"].default_value = .25 if c == "IfcSpace" else .55; m.surface_render_method = "BLENDED"
    return m


# ---------------------------------------------------------------- scene
def scene_new():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0
    s = bpy.context.scene; s.unit_settings.system = "METRIC"; s["crs"] = "EPSG:32636 minus (538041, 3897717), Z up, 0 = grade at the SW corner"
    s["disclaimer"] = "Reconstruction, not a survey. Read the confidence property on each object."; return s


def coll(name, parent):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); parent.children.link(c)
    return c


def build(scene, engineering):
    """one object per element: Level / Level_role collections, contract fields as custom properties"""
    obs = {}
    for e in ELS:
        if e["ifc"] == "IfcSpace" and not engineering: continue
        v, f = np.array(e["mesh"]["v"], "f8"), np.array(e["mesh"]["f"], "i4"); o = v.min(0); me = bpy.data.meshes.new(e["id"])
        me.from_pydata((v - o).tolist(), [], f.tolist()); me.shade_flat()
        if e["material"] == "glass_clear":   # flat panes as single polygons, or their triangle diagonals show as fine lines
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.dissolve_limit(bm, angle_limit=.002, verts=bm.verts, edges=bm.edges); bm.to_mesh(me); bm.free()
        key = "light_panel" if "-LIGHT-" in e["id"] else "steel_brushed" if e["id"].endswith("LIFTDOOR") else "glass_shaded" if e["id"].startswith("EX-SWGL-") else "panel_as_glass" if e["id"].startswith("EX-SW-DARK-PANEL") else "alu_dark_soft" if e["material"] == "alu_dark" and "-SW" not in e["id"] else e["material"]   # SW panes: same glass, dark as in photo 1, where they mirror no sky
        m = class_material(e["ifc"], e["role"] == "glazing" or e["ifc"] == "IfcSpace") if engineering else material(key); me.materials.append(m)
        if not engineering and "-STAIR-" in e["id"] and key == "stair_stone":   # plastered soffits: the downward faces
            me.materials.append(material("ceiling_white")); me.polygons.foreach_set("material_index", [int(p.normal.z < -.3) for p in me.polygons])
        if not engineering and m.get("tile_m"):   # box projection in metres
            c = v[f]; n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            h = np.c_[-n[:, 1], n[:, 0]]; h /= np.maximum(np.linalg.norm(h, axis=1, keepdims=True), 1e-9); R = np.array([[math.cos(AXIS), math.sin(AXIS)], [-math.sin(AXIS), math.cos(AXIS)]])
            uv = np.where(np.abs(n[:, 2])[:, None, None] > .7, c[:, :, :2] @ R.T, np.stack([np.einsum("ijk,ik->ij", c[:, :, :2], h), c[:, :, 2]], -1)) / m["tile_m"]
            me.uv_layers.new(name="UVMap").uv.foreach_set("vector", uv.astype("f4").ravel())
        ob = obs[e["id"]] = bpy.data.objects.new(e["id"], me); ob.location = o
        for k in ("id", "ifc", "level", "role", "material", "confidence", "method", "uncertainty_m", "discipline"): ob[k] = e[k]
        ob["sources"] = ", ".join(e["sources"])
        if e.get("name"): ob["room"] = e["name"]
        if e["material"] in ("glass_clear", "grass"): ob.visible_shadow = False   # grass: the 2 cm edge of the site patch drew a line on the lawn
        if not engineering and e["id"].startswith(("EX-ROOF-STEP", "EX-ROOF-UPSTAND")):   # the drone views show dark riser lines
            me.materials.append(material("roof_riser")); me.polygons.foreach_set("material_index", [int(abs(p.normal.z) < .3) for p in me.polygons])
        coll(f"{e['level']}_{e['role']}", coll(e["level"], scene.collection)).objects.link(ob)
    return obs


def check(obs, what):
    """contract: glass on glazing only, frames and shading opaque (read from the materials actually assigned); rooms are the one other see-through thing"""
    for i, o in obs.items():
        if o["ifc"] == "IfcSpace": continue
        for m in o.data.materials:
            b = m.node_tree.nodes["Principled BSDF"].inputs; clear = m.name.startswith("glass_") or b["Alpha"].default_value < 1 or b["Transmission Weight"].default_value > 0
            assert clear == (o["role"] == "glazing"), ("see-through / role mismatch", what, i, m.name)
    n = Counter(o["role"] for o in obs.values()); print("OPAQUE CHECK ok,", what + ":", n["shading"], "shading opaque,", n["glazing"], "glazing see-through")


def no_home(path):
    """public repo: no local path may be left in a written file (.blend is zstd inside, so look at the unpacked bytes)"""
    b = path.read_bytes(); b = zstd.decompress(b) if b[:4] == b"\x28\xb5\x2f\xfd" else b
    assert b[:7] == b"BLENDER" or path.suffix != ".blend", "unpacked nothing"; bad = [w for w in (b"/home/", b"/Users/", str(pathlib.Path.home()).encode(), str(P).encode()) if w in b]; assert not bad, (path.name, bad)
    print("NO LOCAL PATH ok:", path.name)


def save(path):
    for sc in bpy.data.scenes: sc.render.filepath = "//"
    for q in (s for w in bpy.data.screens for a in w.areas for s in a.spaces if s.type == "FILE_BROWSER" and s.params): q.params.directory = b"//"
    assert not bpy.data.libraries and not bpy.data.texts and not any(i.filepath for i in bpy.data.images)
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True); print("SAVED", path.name, path.stat().st_size // 1024, "kB"); no_home(path)


def glb(path, obs):
    def render_shader(on):
        for n in (n for m in bpy.data.materials if "RenderOut" in m.node_tree.nodes for n in m.node_tree.nodes):
            if n.type == "OUTPUT_MATERIAL" and (n.name == "RenderOut") == on: n.is_active_output = True
    render_shader(False); bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_extras=True, export_yup=True, export_lights=False, export_cameras=False)
    render_shader(True); no_home(path); print("GLB", path.name, path.stat().st_size // 1024, "kB", len(obs), "objects")


scene = scene_new()
if FILES:
    obs = build(scene, True); check(obs, "engineering"); glb(MOD / "EH_EngineeringBIM_V4.glb", list(obs.values()))
    for c in bpy.data.collections:
        if c.name.endswith("_space"): c.hide_render = c.hide_viewport = True
    save(MOD / "EH_EngineeringBIM_V4.blend"); scene = scene_new()
OB = build(scene, False)
check(OB, "twin")

# ---------------------------------------------------------------- sun, sky, horizon ground (render aids, not exported)
AID = coll("Render_aids", scene.collection); WARM_SKY = (.44, .445, .445)
EL, AZ = 46, 172   # late-morning sun in Cyprus, chosen for the look: SE facade brighter than the SW end and ledges casting shadows, as in photo 1
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); AID.objects.link(sun); sun.data.energy = 9.; sun.data.color = (1, .945, .85); sun.data.angle = math.radians(.55)
sun.data.use_shadow_jitter = True; sun.data.shadow_jitter_overblur = 40.; sun.data.shadow_filter_radius = 2.   # each of the render samples shifts the shadow map: smooth edges instead of its texels


def aim_sun(el, az):
    e, a = math.radians(el), math.radians(az); sun.rotation_euler = Vector((-math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), -math.sin(e))).to_track_quat("-Z", "Y").to_euler()


aim_sun(EL, AZ)
scene.world = bpy.data.worlds.new("World"); nt = scene.world.node_tree
if "Background" not in nt.nodes: nt.links.new(nt.nodes.new("ShaderNodeBackground").outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); sky = nt.nodes.new("ShaderNodeTexSky"); bg.inputs[1].default_value = .15
sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_elevation, sky.sun_rotation, sky.sun_disc = math.radians(EL), math.radians(AZ), False; hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.1
nt.links.new(sky.outputs[0], hs.inputs["Color"]); nt.links.new(hs.outputs[0], bg.inputs[0])
warm, lp, mxs = (nt.nodes.new("ShaderNode" + k) for k in ("Background", "LightPath", "MixShader"))   # the camera sees the sky; surfaces are lit by a warm sky of the same strength, so shaded white stays white
warm.inputs[0].default_value = (*WARM_SKY, 1); warm.inputs[1].default_value = 1.; wo = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
nt.links.new(lp.outputs["Is Camera Ray"], mxs.inputs[0]); nt.links.new(warm.outputs[0], mxs.inputs[1]); nt.links.new(bg.outputs[0], mxs.inputs[2]); nt.links.new(mxs.outputs[0], wo.inputs[0])
bounce = bpy.data.objects.new("Ground_bounce", bpy.data.lights.new("Ground_bounce", "SUN")); AID.objects.link(bounce); bounce.rotation_euler.x = math.pi; bounce.data.use_shadow = False; bounce.data.color = (1, .96, .89)   # light off the sunlit ground: soffits
GROUND = max(v[2] for v in META["EX-SITE-GRASS"]["mesh"]["v"]) - .0005   # level with the site lawn, or the edge of that patch shows as a dark line
me = bpy.data.meshes.new("Horizon_ground"); me.from_pydata([(x * 4000, y * 4000, GROUND) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
hg = bpy.data.objects.new("Horizon_ground", me); hg["confidence"] = "ILLUSTRATIVE"; me.materials.append(material("grass")); me.uv_layers.new(name="UVMap").uv.foreach_set("vector", [0, 0, 200, 0, 200, 200, 0, 200]); AID.objects.link(hg)
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")); AID.objects.link(cam); scene.camera = cam; cam.data.clip_start, cam.data.clip_end = .3, 9000

r = scene.render; r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y = RES, RES * 9 // 16; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 100
ee = scene.eevee; ee.taa_render_samples = 64; ee.use_raytracing = True; ee.ray_tracing_options.resolution_scale = "1" if RES < 2000 else "2"; ee.use_fast_gi = True
ee.shadow_pool_size = "1024"
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - High Contrast"
r.use_stamp = r.use_stamp_note = True; r.stamp_font_size = max(9, RES // 160); r.stamp_background = (0, 0, 0, .8)
r.stamp_note_text = "CIU EH V4 reconstruction, not a survey | exterior image-derived | interior from tour plan and published areas, partly ESTIMATED | ground illustrative"
for k in ("date", "time", "render_time", "frame", "frame_range", "memory", "hostname", "camera", "lens", "scene", "filename", "marker", "sequencer_strip"):
    if hasattr(r, "use_stamp_" + k): setattr(r, "use_stamp_" + k, False)

LAMPS, ORDER = [], ["L0", "L1", "L2", "RF"]
u = Vector((math.cos(AXIS), math.sin(AXIS), 0)); n = Vector((u.y, -u.x, 0))   # along the building to the NE; across it to the SE
at = lambda s, d, z: u * s + n * d + Vector((0, 0, z))


def lamp(p, size, watts, upward=False):
    l = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA")); l.data.size = size; l.data.energy = watts; l.data.color = (1, .98, .95); l.location = p; l.rotation_euler.x = math.pi * upward; AID.objects.link(l); LAMPS.append(l)


def shrink(path, limit=7.9e6):
    """a file over the limit is written again with colours rounded to steps of 2, then 3, of 255 levels: the error is at most 1 level, no visible banding"""
    if os.path.getsize(path) > limit:
        assert scene.render.image_settings.compression == 100
        im = bpy.data.images.load(path); px = np.empty(len(im.pixels), "f4"); im.pixels.foreach_get(px); a = np.rint(px * 255)
        for step in (2, 3):
            q = np.minimum(np.floor((a + 1) / step) * step, 255); assert np.abs(q - a).max() <= 1
            im.pixels.foreach_set((q / 255).astype("f4")); im.save(filepath=path, quality=100)
            if os.path.getsize(path) <= limit: break
        bpy.data.images.remove(im)
    return os.path.getsize(path)


def fit(pos, target, wide=.82, high=.80, up=.5):
    """lens and shift that make the building fill the picture: `wide` of its width or `high` of its height, centre at height `up`"""
    q = (Vector(target) - pos).to_track_quat("-Z", "Y"); M = np.array(q.to_matrix()); p = (np.concatenate([np.array(e["mesh"]["v"]) for e in ELS if e["level"] != "EXT"]) - np.array(pos)) @ M; x, y = p[:, 0] / -p[:, 2], p[:, 1] / -p[:, 2]
    k = min(wide / np.ptp(x), high * 9 / 16 / np.ptp(y)); return dict(pos=pos, quat=q, lens=36 * k, shift=((x.min() + x.max()) / 2 * k, (y.min() + y.max()) / 2 * k + (.5 - up) * 9 / 16))


def shot(name, pos, target=None, lens=35., exposure=-.32, show=lambda e: True, ortho=None, shift=(0, 0), quat=None, indoor=False, sun_at=(EL, AZ)):
    if ONLY and name not in ONLY: return
    aim_sun(*sun_at); bounce.data.energy = 0. if indoor else 1.3; bpy.data.materials["light_panel"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3. * indoor
    glass_look(material("glass_clear"), *((.03, .05, .1) if indoor else (.03, .20, .85))); material("blind_white").node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0. if indoor else .55   # fabric scatters the daylight; and from inside, daylight glass is simply clear
    for i, o in OB.items(): o.hide_render = not show(META[i])
    c = cam.data; c.type = "ORTHO" if ortho else "PERSP"; c.lens = lens; c.ortho_scale = ortho or 1; c.shift_x, c.shift_y = shift
    cam.location = pos; cam.rotation_euler = (quat or (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y")).to_euler()
    scene.view_settings.exposure = exposure; r.filepath = str(REN / f"V4_{name}.png"); bpy.ops.render.render(write_still=True); print("RENDER", name, round(shrink(r.filepath) / 1e6, 2), "MB", flush=True)


# photo-1 camera, solved by exterior.py for a 900 x 600 image: x, y, z, yaw, pitch, roll, focal px, cx, cy.  Without meta.photo1_camera: its result for the first freeze (3.7 px RMS)
C = json.load(open(D / "exterior.json"))["meta"].get("photo1_camera"); print("PHOTO-1 CAMERA from", "exterior.json" if C else "the built-in default (no meta.photo1_camera)")
X = [*C["position"], C["yaw_rad"], C["pitch_rad"], C["roll_rad"], C["focal_px"], *C["principal_point_px"]] if C else [-35.686, -61.096, .763, 1.406, -.001, -.009, 632.631, 497.628, 383.109]
assert len(X) == 9 and (not C or C["image_px"] == [900, 600])
yw, pt, ro = X[3:6]; fw = Vector((math.cos(yw) * math.cos(pt), math.sin(yw) * math.cos(pt), math.sin(pt))); rt = Vector((math.sin(yw), -math.cos(yw), 0)); up = rt.cross(fw)
Q = Matrix((rt * math.cos(ro) + up * math.sin(ro), up * math.cos(ro) - rt * math.sin(ro), -fw)).transposed().to_quaternion()
W = 600 * 16 / 9   # same height of view as the 3:2 photo, wider to 16:9
PHOTO1 = dict(pos=X[:3], quat=Q, lens=X[6] / W * 36, shift=((450 - X[7]) / W, (X[8] - 300) / W))


# ---------------------------------------------------------------- plan annotation (render aids, not exported)
TINT = {True: ("F7DFA6", "Space with ESTIMATED layout (area or number known at most)"), False: ("C9E0F7", "Space placed from the tour plan or published areas")}   # keyed by "is estimated"


def flat(name, h):
    """unlit colour, the same in sun and shade"""
    if name in bpy.data.materials: return bpy.data.materials[name]
    m, nt, b = principled(name, (0, 0, 0), 1.); b.inputs["Specular IOR Level"].default_value = 0.; b.inputs["Emission Color"].default_value = (*lin(hexrgb(h)), 1); b.inputs["Emission Strength"].default_value = 1.; return m


def centre(poly, holes):
    """(point farthest from the outline, that distance)"""
    p = np.array(poly, float); g = np.stack(np.meshgrid(*(np.linspace(p[:, k].min(), p[:, k].max(), 90) for k in (0, 1))), -1).reshape(-1, 2); inside, dist = np.zeros(len(g), bool), np.full(len(g), 1e9)
    for q in [p] + [np.array(h, float) for h in holes]:
        for a, b in zip(q, np.roll(q, -1, 0)):
            d = b - a
            if not d.any(): continue
            t = np.clip((g - a) @ d / (d @ d), 0, 1); dist = np.minimum(dist, np.hypot(*(g - a - t[:, None] * d).T))
            if d[1]: inside ^= ((a[1] > g[:, 1]) != (b[1] > g[:, 1])) & (g[:, 0] < d[0] * (g[:, 1] - a[1]) / d[1] + a[0])
    i = np.argmax(np.where(inside, dist, -1)); return g[i], float(dist[i])


def annotate(l, title, pos, tgt):
    q = (tgt - pos).to_track_quat("-Z", "Y"); R, U, B = (q @ Vector(a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))); out = []
    def add(name, data, mat, at, rot=None):
        data.materials.append(mat); o = bpy.data.objects.new(name, data); o.location = at; o.visible_shadow = False; AID.objects.link(o); out.append(o)
        if rot: o.rotation_euler = rot.to_euler()
        return o
    def text(s, at, size, align="CENTER"):
        for mat, h, fat, back in (("plan_ink", "101418", .012, 0), ("plan_halo", "FFFFFF", .075, .3)):   # white rim: readable on dark stairs too
            c = bpy.data.curves.new("Label", "FONT"); c.body, c.size, c.align_x, c.align_y, c.offset = s, size, align, "CENTER", size * fat; add("Label", c, flat(mat, h), at - B * back, q)
    screen = lambda x, y: pos + R * x + U * y - B * 20   # x, y in metres on the picture, in front of everything
    rooms = [e for e in ELS if e["ifc"] == "IfcSpace" and e["level"] == l]; n = Counter()
    for e in rooms:
        void = e["name"].startswith("Void"); est = e["confidence"] == "ESTIMATED"; z = e["z_range"][0] + .04; holes = e.get("footprint_holes") or []
        if not void:
            bm = bmesh.new(); n[est] += 1
            for ring in [e["footprint"], *holes]:
                vs = [bm.verts.new((*p, z)) for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > 1e-3]   # some outlines repeat a point
                for a, b in zip(vs, vs[1:] + vs[:1]): bm.edges.new((a, b))
            bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=bm.edges, normal=(0, 0, 1)); me = bpy.data.meshes.new("Tint"); bm.to_mesh(me); bm.free(); add("Tint", me, flat(f"plan_{est}", TINT[est][0]), (0, 0, 0))
        c, d = centre(e["footprint"], holes); p = Vector((*c, FFL[l] + 1.7)); lab = "Void" if void else e.get("number") or e["name"].replace(l + "-", "").replace("Seating ledge", "Ledge")
        words = lab.split(" ") if d < 2.6 else [lab]; size = max(.75, min(1.35, 2 * d / (.62 * max(map(len, words)))))
        text("\n".join(words), p + B * ((pos - p).dot(B) - 20), size)
    text(title, screen(-62, 32.5), 3.2, "LEFT"); y = -26.
    for est in (False, True):
        if not n[est]: continue
        me = bpy.data.meshes.new("Key"); me.from_pydata([screen(x, y + v) for x, v in ((-62, -.9), (-59, -.9), (-59, .9), (-62, .9))], [], [(0, 1, 2, 3)]); add("Key", me, flat(f"plan_{est}", TINT[est][0]), (0, 0, 0)); text(f"{TINT[est][1]}: {n[est]}", screen(-57.8, y), 1.7, "LEFT"); y -= 2.8
    if any("-U" in e["name"] for e in rooms): text("U01, U02 ...: room whose number is not known", screen(-62, y), 1.7, "LEFT")
    return out


def views():
    shot("exterior_front", **PHOTO1)
    shot("exterior_rear", **fit(at(-92, -62, 6), at(-20, 0, 6))); shot("exterior_left", **fit(at(-105, 25, 4), at(-45, 0, 6), high=.74)); shot("exterior_right", at(88, 14, 3.2), at(46, 0, 5.2), 27)
    # roof from the NE: its planes rise to the NE, so only this side shows the risers
    shot("roof", **fit(at(100, 58, 48), at(10, 0, 6), .9, .9), exposure=-.4, sun_at=(30, 196)); shot("facade_detail", at(-20, 46, 4.5), at(-24, 25, 7.2), 45); v = {e["id"]: np.array(e["mesh"]["v"]) for e in ELS if "PORCH" in e["id"]}["EX-DOOR-SW-PORCH-FRAME"].mean(0); q = Vector(FP[2] - FP[1]).normalized().to_3d(); c = Vector((v[0], v[1], 0))   # the glazed screen, seen square on through the porch opening
    shot("entrance", c + Vector((q.y, -q.x, 0)) * 24 - q * 7 + Vector((0, 0, 1.7)), c + q * .5 + Vector((0, 0, 3.6)), 26)
    mc = Vector((*(FP.min(0) + FP.max(0)) / 2, 0)) + u * 2; top = lambda e: e["predefined"] in ("CEILING", "SKYLIGHT") or any(k in e["id"] for k in ("-LIGHT-", "-GAP-", "-FASCIA-", "-CEIL-"))
    for l, nm in (("L0", "ground_floor"), ("L1", "first_floor"), ("L2", "second_floor")):
        if ONLY and nm not in ONLY: continue
        pos, tgt = mc + at(0, 26, FFL[l] + 95), mc + at(0, 0, FFL[l]); tmp = annotate(l, nm.replace("_", " ").capitalize(), pos, tgt)
        shot(nm, pos, tgt, ortho=130, show=lambda e: e["level"] == "EXT" or e["level"] in ORDER[:ORDER.index(l) + 1] and not (e["level"] == l and top(e)))
        for o in tmp: bpy.data.objects.remove(o)
    if not ONLY or "exploded_building" in ONLY:
        lift = {"L1": 8, "L2": 16, "RF": 24}
        for i, o in OB.items(): o.location.z += lift.get(META[i]["level"], 0)
        shot("exploded_building", at(-95, 105, 62), at(0, 0, 14), 34, show=lambda e: not top(e))
        for i, o in OB.items(): o.location.z -= lift.get(META[i]["level"], 0)
    void = {e["name"][-1]: [Vector((*q, 0)) for q in e["footprint"]] for e in ELS if e["ifc"] == "IfcSpace" and e["level"] == "L1" and e["name"].startswith("Void")}
    if "1" in void and "0" in void:   # the two hall light wells; daylight that EEVEE cannot carry down a shaft is replaced by soft lamps below each skylight
        far = lambda k, s: max(void[k], key=lambda q: s * q.dot(u)); mid = {k: sum(q, Vector()) / len(q) for k, q in void.items()}
        for k, m in mid.items(): lamp(m + Vector((0, 0, FFL["RF"] - .5)), 5, 900); lamp(m + Vector((0, 0, FFL["L1"] - .3)), 5, 220); lamp(m + Vector((0, 0, FFL["L0"] + .3)), 9, 260, True)
        for t in (.25, .5, .75):
            m = mid["1"].lerp(mid["0"], t); lamp(m + Vector((0, 0, FFL["L0"] + 2.6)), 2, 80); lamp(m + Vector((0, 0, FFL["L0"] + .3)), 2.5, 110, True)
        ee.shadow_resolution_scale = .4   # many soft lamps at 4K overflow the shadow pool at full resolution
        e0 = Vector((0, 0, FFL["L0"]))
        tip = np.concatenate([np.array(e["mesh"]["v"]) for e in ELS if e["id"].startswith("EX-TIP-GLASS")]).mean(0)
        shot("corridor", far("0", 1) + e0 + Vector((0, 0, 1.6)) - u * 9, Vector((tip[0], tip[1], FFL["L0"] + 1.7)), 24, .55, indoor=True)
        a, b = far("1", -1), far("1", 1); shot("lightwell", a.lerp(b, .36) + e0 + Vector((0, 0, .95)), b + e0 + Vector((0, 0, 3.0)), 20, -.35, indoor=True)


# the saved .blend opens on the photo-1 view
cam.location = PHOTO1["pos"]; cam.rotation_euler = Q.to_euler(); cam.data.lens = PHOTO1["lens"]; cam.data.shift_x, cam.data.shift_y = PHOTO1["shift"]; scene.view_settings.exposure = -.32
if FILES: glb(MOD / "EH_VisualTwin_V4.glb", list(OB.values())); save(MOD / "EH_VisualTwin_V4.blend")
if "EH_NO_RENDER" not in os.environ: views()
