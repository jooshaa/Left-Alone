import bpy
import bmesh
import math
import json
import os
from mathutils import Vector, Euler

EXPORT_DIR = "/Users/asal/Documents/left-alone-traps/exports"
BLEND_PATH = "/Users/asal/Documents/left-alone-traps/blender/left_alone_traps_v3.blend"
GLB_PATH = os.path.join(EXPORT_DIR, "left_alone_traps_v3.glb")
PREVIEW_PATH = os.path.join(EXPORT_DIR, "left_alone_traps_v3_preview.png")
REPORT_PATH = os.path.join(EXPORT_DIR, "left_alone_traps_v3_report.json")

os.makedirs(EXPORT_DIR, exist_ok=True)

# Clean scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def make_mat(name, color, metallic=0.0, roughness=0.5, emission=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 2.0
    return mat

# Materials
M_IRON_DARK  = make_mat("IronDark",   (0.14, 0.16, 0.20), metallic=0.85, roughness=0.35)
M_CHROME     = make_mat("Chrome",     (0.78, 0.82, 0.86), metallic=0.95, roughness=0.18)
M_FAN_TEAL   = make_mat("FanTeal",    (0.16, 0.44, 0.48), metallic=0.55, roughness=0.32)
M_PILLOW     = make_mat("Pillow",     (0.95, 0.94, 0.90), metallic=0.0,  roughness=0.85)
M_RED_GLOSS  = make_mat("RedGloss",   (0.82, 0.12, 0.12), metallic=0.1,  roughness=0.25)
M_BLUE_GLOSS = make_mat("BlueGloss",  (0.12, 0.36, 0.82), metallic=0.15, roughness=0.25)
M_YELLOW     = make_mat("Yellow",     (0.95, 0.74, 0.10), metallic=0.1,  roughness=0.28)
M_RUBBER     = make_mat("Rubber",     (0.10, 0.10, 0.12), metallic=0.0,  roughness=0.80)
M_GLASS_BLUE = make_mat("GlassBlue",  (0.45, 0.76, 0.98), metallic=0.0,  roughness=0.10)
M_GLASS_GRN  = make_mat("GlassGreen", (0.18, 0.82, 0.42), metallic=0.0,  roughness=0.10)
M_BRASS      = make_mat("Brass",      (0.80, 0.58, 0.20), metallic=0.90, roughness=0.25)
M_WHITE_CUFF = make_mat("WhiteCuff",  (0.94, 0.94, 0.96), metallic=0.0,  roughness=0.70)

def add_part(col, name, prim, loc=(0,0,0), scale=(1,1,1), rot=(0,0,0), mat=None, segs=16):
    if prim == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    elif prim == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=0.5, depth=1.0, location=loc, rotation=rot)
    elif prim == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=max(8, segs//2), radius=0.5, location=loc, rotation=rot)
    elif prim == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=0.5, radius2=0.15, depth=1.0, location=loc, rotation=rot)
    elif prim == "torus":
        bpy.ops.mesh.primitive_torus_add(major_segments=24, minor_segments=10, major_radius=0.5, minor_radius=0.04, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    for c in obj.users_collection:
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj

def join_collection_into_model(col, model_name, offset_x=0.0):
    objs = list(col.objects)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = model_name
    # Apply smooth shading by angle
    bpy.ops.object.shade_auto_smooth()
    # Ground at Z = 0, center X/Y at (offset_x, 0)
    bbox = [joined.matrix_world @ Vector(corner) for corner in joined.bound_box]
    min_z = min(v.z for v in bbox)
    cx = (min(v.x for v in bbox) + max(v.x for v in bbox)) * 0.5
    cy = (min(v.y for v in bbox) + max(v.y for v in bbox)) * 0.5
    joined.location.x += (offset_x - cx)
    joined.location.y -= cy
    joined.location.z -= min_z
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return joined

# ==============================================================================
# 1. Prop_FanFeathers_v3 — Tall Vintage Standing Pedestal Fan + Feather Pillow
# ==============================================================================
c1 = bpy.data.collections.new("Prop_FanFeathers_v3")
scene.collection.children.link(c1)

# Heavy round base + collar
add_part(c1, "Base", "cyl", (0, 0, 0.06), (0.62, 0.62, 0.12), mat=M_IRON_DARK, segs=24)
add_part(c1, "BaseDome", "cone", (0, 0, 0.16), (0.38, 0.38, 0.12), mat=M_FAN_TEAL, segs=20)
# Telescopic vertical pole (tall!)
add_part(c1, "PoleLower", "cyl", (0, 0, 0.52), (0.10, 0.10, 0.72), mat=M_IRON_DARK, segs=14)
add_part(c1, "PoleUpper", "cyl", (0, 0, 1.02), (0.07, 0.07, 0.45), mat=M_CHROME, segs=14)
# Motor housing at top (Z = 1.28)
add_part(c1, "MotorBody", "cyl", (0, 0.10, 1.28), (0.26, 0.26, 0.34), (math.radians(90), 0, 0), mat=M_FAN_TEAL, segs=18)
add_part(c1, "MotorCap", "sphere", (0, 0.27, 1.28), (0.24, 0.18, 0.24), mat=M_FAN_TEAL, segs=14)
# Outer protective wire cage (2 rings + 4 crossbars)
add_part(c1, "CageRingFront", "torus", (0, -0.14, 1.28), (0.86, 0.86, 0.86), (math.radians(90), 0, 0), mat=M_CHROME)
add_part(c1, "CageRingBack",  "torus", (0, -0.02, 1.28), (0.82, 0.82, 0.82), (math.radians(90), 0, 0), mat=M_CHROME)
for ang in (0, 45, 90, 135):
    add_part(c1, f"CageBar_{ang}", "cyl", (0, -0.14, 1.28), (0.025, 0.025, 0.84), (0, math.radians(ang), 0), mat=M_CHROME, segs=8)
# Center hub + 4 wide turbine blades
add_part(c1, "Hub", "sphere", (0, -0.08, 1.28), (0.18, 0.12, 0.18), mat=M_IRON_DARK, segs=12)
for i in range(4):
    a = math.radians(i * 90 + 20)
    bx = math.cos(a) * 0.21
    bz = 1.28 + math.sin(a) * 0.21
    add_part(c1, f"Blade_{i}", "cube", (bx, -0.08, bz), (0.34, 0.03, 0.16), (math.radians(22), a, 0), mat=M_CHROME)
# Plump open feather pillow propped next to base + 3 loose feathers
add_part(c1, "FeatherPillow", "sphere", (0.44, -0.06, 0.22), (0.48, 0.36, 0.34), (0.2, -0.35, 0.4), mat=M_PILLOW, segs=14)
add_part(c1, "Feather1", "sphere", (-0.36, -0.22, 0.04), (0.18, 0.07, 0.03), (0, 0, 0.5), mat=M_PILLOW, segs=8)
add_part(c1, "Feather2", "sphere", (0.24, -0.34, 0.04), (0.16, 0.06, 0.03), (0, 0, -0.7), mat=M_PILLOW, segs=8)

m1 = join_collection_into_model(c1, "Prop_FanFeathers_v3", offset_x=-3.0)

# ==============================================================================
# 2. Prop_MiniToys_v3 — 3 Crisp Retro Toy Cars + 4 Glass Marbles (Not a Cluttered Pile!)
# ==============================================================================
c2 = bpy.data.collections.new("Prop_MiniToys_v3")
scene.collection.children.link(c2)

def add_toy_car(col, prefix, cx, cy, yaw_deg, body_mat):
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    def p(lx, ly, lz):
        return (cx + lx*ca - ly*sa, cy + lx*sa + ly*ca, lz)
    add_part(col, prefix+"_Body", "cube", p(0, 0, 0.10), (0.26, 0.48, 0.11), (0, 0, r), mat=body_mat)
    add_part(col, prefix+"_Cabin","cube", p(0, 0.03, 0.18), (0.22, 0.24, 0.09), (0, 0, r), mat=M_GLASS_BLUE)
    for wx in (-0.13, 0.13):
        for wy in (-0.14, 0.14):
            add_part(col, prefix+f"_W_{wx}_{wy}", "cyl", p(wx, wy, 0.055), (0.11, 0.11, 0.05), (0, math.radians(90), r), mat=M_RUBBER, segs=12)

add_toy_car(c2, "RedCar",    -0.28,  0.14,  28, M_RED_GLOSS)
add_toy_car(c2, "BlueTruck",  0.30, -0.10, -40, M_BLUE_GLOSS)
add_toy_car(c2, "YellowCar",  0.02, -0.34,  75, M_YELLOW)

# 4 Shiny Glass Marbles scattered cleanly
marbles = [(-0.04, 0.32, M_GLASS_GRN), (0.34, 0.24, M_GLASS_BLUE), (-0.34, -0.22, M_YELLOW), (0.04, 0.02, M_RED_GLOSS)]
for idx, (mx, my, mmat) in enumerate(marbles):
    add_part(c2, f"Marble_{idx}", "sphere", (mx, my, 0.06), (0.12, 0.12, 0.12), mat=mmat, segs=12)

m2 = join_collection_into_model(c2, "Prop_MiniToys_v3", offset_x=-1.0)

# ==============================================================================
# 3. Prop_DoorTorch_v3 — Detailed Plumber's Blowtorch (Blue Tank + Brass Burner)
# ==============================================================================
c3 = bpy.data.collections.new("Prop_DoorTorch_v3")
scene.collection.children.link(c3)

# Blue propane tank cylinder + domed top + foot ring
add_part(c3, "TankBase", "cyl", (0, 0, 0.04), (0.32, 0.32, 0.08), mat=M_IRON_DARK, segs=20)
add_part(c3, "TankBody", "cyl", (0, 0, 0.34), (0.30, 0.30, 0.54), mat=M_BLUE_GLOSS, segs=20)
add_part(c3, "TankDome", "sphere", (0, 0, 0.61), (0.30, 0.30, 0.20), mat=M_BLUE_GLOSS, segs=16)
# Brass collar & valve assembly
add_part(c3, "BrassCollar", "cyl", (0, 0, 0.74), (0.11, 0.11, 0.14), mat=M_BRASS, segs=14)
add_part(c3, "ValveStem",   "cyl", (0, 0.10, 0.78), (0.04, 0.04, 0.14), (math.radians(90), 0, 0), mat=M_BRASS, segs=10)
add_part(c3, "ValveKnob",   "cyl", (0, 0.18, 0.78), (0.12, 0.12, 0.05), (math.radians(90), 0, 0), mat=M_RUBBER, segs=12)
# Angled brass burner tube & nozzle
add_part(c3, "BurnerTube",  "cyl", (0, -0.18, 0.84), (0.055, 0.055, 0.42), (math.radians(72), 0, 0), mat=M_BRASS, segs=12)
add_part(c3, "BurnerTip",   "cone",(0, -0.39, 0.90), (0.10, 0.10, 0.14), (math.radians(-108), 0, 0), mat=M_CHROME, segs=14)

m3 = join_collection_into_model(c3, "Prop_DoorTorch_v3", offset_x=1.0)

# ==============================================================================
# 4. Prop_SpringGlove_v3 — Steel Mounting Plate + Coiled Spring + Red Boxing Glove
# ==============================================================================
c4 = bpy.data.collections.new("Prop_SpringGlove_v3")
scene.collection.children.link(c4)

# Heavy mounting plate
add_part(c4, "Plate", "cube", (0, 0.36, 0.32), (0.42, 0.08, 0.42), mat=M_IRON_DARK)
# Coiled steel spring (6 angled torus loops)
for i in range(6):
    sy = 0.28 - i * 0.09
    add_part(c4, f"Coil_{i}", "torus", (0, sy, 0.32), (0.20, 0.20, 0.20), (math.radians(82), 0, 0), mat=M_CHROME)
# White leather wrist cuff
add_part(c4, "GloveCuff", "cyl", (0, -0.26, 0.32), (0.22, 0.22, 0.16), (math.radians(90), 0, 0), mat=M_WHITE_CUFF, segs=16)
# Puffy glossy red boxing glove fist + thumb
add_part(c4, "GloveFist", "sphere", (0, -0.46, 0.32), (0.34, 0.38, 0.32), mat=M_RED_GLOSS, segs=18)
add_part(c4, "GloveThumb","sphere", (0.16, -0.40, 0.28), (0.14, 0.20, 0.14), (0, 0, -0.3), mat=M_RED_GLOSS, segs=12)

m4 = join_collection_into_model(c4, "Prop_SpringGlove_v3", offset_x=3.0)

# Save .blend and export GLB
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.export_scene.gltf(
    filepath=GLB_PATH,
    export_format="GLB",
    use_selection=False,
    export_apply=True,
    export_materials="EXPORT",
)

# Gather triangle stats
report = {"models": {}}
total_tris = 0
for obj in [m1, m2, m3, m4]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    tris = len(bm.faces)
    bm.free()
    total_tris += tris
    report["models"][obj.name] = {
        "tris": tris,
        "dims": [round(d, 3) for d in obj.dimensions],
    }
report["total_tris"] = total_tris
with open(REPORT_PATH, "w") as f:
    json.dump(report, f, indent=2)

# Render quick preview PNG (EEVEE)
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
scene.render.resolution_x = 1280
scene.render.resolution_y = 640
scene.render.filepath = PREVIEW_PATH
scene.world = bpy.data.worlds.new("PreviewWorld")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.09, 0.11, 0.15, 1.0)

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (0.0, -6.2, 2.3)
direction = Vector((0.0, 0.0, 0.55)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

light_data = bpy.data.lights.new("Key", type="SUN")
light_data.energy = 3.2
light = bpy.data.objects.new("Key", light_data)
scene.collection.objects.link(light)
light.rotation_euler = (math.radians(48), math.radians(15), math.radians(-30))

bpy.ops.render.render(write_still=True)
print("BUILD_V3_DONE:", json.dumps(report))
