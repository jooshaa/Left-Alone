"""
Deterministic Blender 5.3 generator for Left Alone! Shop Props Pack v1 (10 Hero Props).
Builds 6 Defender trap props + 4 Thief tool props at Roblox scale (0.28 m / stud),
applies smooth shading + bevels + PBR Principled BSDF materials, saves .blend,
exports validated .glb, and renders a crisp studio showcase preview PNG.
"""
import hashlib
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path("/Users/asal/Documents/left-alone-traps")
BLEND_OUT = ROOT / "blender/left_alone_shop_props_v1.blend"
GLB_OUT = ROOT / "exports/left_alone_shop_props_v1.glb"
PREVIEW_OUT = ROOT / "exports/left_alone_shop_props_v1_preview.png"
REPORT_OUT = ROOT / "exports/left_alone_shop_props_v1_report.json"

BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
GLB_OUT.parent.mkdir(parents=True, exist_ok=True)

# Reset scene cleanly
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# ---------- PBR Material Library ----------
MATS = {}


def get_mat(name: str, rgba, metallic=0.0, roughness=0.45, emission=None, emission_strength=0.0):
    if name in MATS:
        return MATS[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    MATS[name] = mat
    return mat


M_STEEL = get_mat("Steel_Brushed", (0.72, 0.75, 0.79, 1.0), metallic=0.92, roughness=0.28)
M_DARK_METAL = get_mat("Metal_Dark", (0.14, 0.16, 0.20, 1.0), metallic=0.85, roughness=0.38)
M_CHROME = get_mat("Chrome", (0.86, 0.89, 0.92, 1.0), metallic=0.98, roughness=0.14)
M_RED_PAINT = get_mat("Paint_Red", (0.82, 0.11, 0.11, 1.0), metallic=0.05, roughness=0.18)
M_RED_MATTE = get_mat("Red_Matte", (0.76, 0.13, 0.12, 1.0), metallic=0.0, roughness=0.48)
M_BLUE_TOY = get_mat("Blue_Toy", (0.12, 0.36, 0.85, 1.0), metallic=0.15, roughness=0.22)
M_GREEN_TOY = get_mat("Green_Toy", (0.14, 0.68, 0.32, 1.0), metallic=0.05, roughness=0.22)
M_YELLOW = get_mat("Yellow_Safety", (0.94, 0.72, 0.06, 1.0), metallic=0.0, roughness=0.28)
M_ORANGE = get_mat("Orange_Plastic", (0.92, 0.38, 0.08, 1.0), metallic=0.0, roughness=0.35)
M_WHITE = get_mat("White_Clean", (0.92, 0.93, 0.95, 1.0), metallic=0.0, roughness=0.45)
M_FABRIC = get_mat("White_Fabric", (0.90, 0.90, 0.87, 1.0), metallic=0.0, roughness=0.85)
M_CARDBOARD = get_mat("Cardboard", (0.58, 0.39, 0.22, 1.0), metallic=0.0, roughness=0.82)
M_WOOD = get_mat("Wood_Handle", (0.45, 0.27, 0.14, 1.0), metallic=0.0, roughness=0.65)
M_RUBBER = get_mat("Rubber_Black", (0.08, 0.08, 0.09, 1.0), metallic=0.0, roughness=0.72)
M_GLASS = get_mat("Glass_Blue", (0.55, 0.78, 0.96, 1.0), metallic=0.1, roughness=0.08)
M_SPARK = get_mat(
    "Spark_Glow",
    (1.0, 0.82, 0.22, 1.0),
    metallic=0.0,
    roughness=0.2,
    emission=(1.0, 0.72, 0.15, 1.0),
    emission_strength=3.0,
)


# ---------- Mesh Construction Helpers ----------
def make_submesh(name, bm, mat, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    scene.collection.objects.link(obj)
    return obj


def add_cylinder(parts, mat, radius1, radius2, depth, segs=20, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        matrix=Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4(),
    )
    parts.append(make_submesh("cyl", bm, mat, smooth=smooth))


def add_box(parts, mat, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    scale_m = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.transform(bm, matrix=scale_m, verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=segs,
            affect="EDGES",
            clamp_overlap=True,
        )
    xf = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    parts.append(make_submesh("box", bm, mat, smooth=(bevel > 0)))


def add_sphere(parts, mat, radius, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), segs=16, rings=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    parts.append(make_submesh("sph", bm, mat, smooth=True))


def add_tube_path(parts, mat, points, radius, segs=10):
    bm = bmesh.new()
    rings = []
    for i, pt in enumerate(points):
        p = Vector(pt)
        if i == 0:
            tangent = (Vector(points[1]) - p).normalized()
        elif i == len(points) - 1:
            tangent = (p - Vector(points[i - 1])).normalized()
        else:
            tangent = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tangent.z) < 0.9 else Vector((1, 0, 0))
        side = tangent.cross(up).normalized()
        binorm = side.cross(tangent).normalized()
        ring = []
        for s in range(segs):
            ang = 2 * math.pi * s / segs
            vpos = p + (side * math.cos(ang) + binorm * math.sin(ang)) * radius
            ring.append(bm.verts.new(vpos))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    # Cap ends
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    parts.append(make_submesh("tube", bm, mat, smooth=True))


def join_prop(name: str, parts, target_loc=(0, 0, 0)):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name + "_Mesh"
    # Ground bottom to Z=0 and center XY around 0 before moving to target_loc
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(v.z for v in bbox)
    cx = 0.5 * (min(v.x for v in bbox) + max(v.x for v in bbox))
    cy = 0.5 * (min(v.y for v in bbox) + max(v.y for v in bbox))
    for v in obj.data.vertices:
        v.co -= Vector((cx, cy, min_z))
    obj.data.update()
    obj.location = Vector(target_loc)
    return obj


# ---------- 10 HERO PROPS (0.28 m/stud scale: ~0.45–0.65m width) ----------

def build_paint_can(loc):
    parts = []
    # Tapered galvanized steel bucket
    add_cylinder(parts, M_STEEL, 0.19, 0.21, 0.44, segs=24, loc=(0, 0, 0.22))
    # Rolled bottom & top rims
    add_cylinder(parts, M_CHROME, 0.20, 0.20, 0.03, segs=24, loc=(0, 0, 0.015))
    add_cylinder(parts, M_CHROME, 0.222, 0.222, 0.035, segs=24, loc=(0, 0, 0.43))
    # Wrap-around red/white paint label
    add_cylinder(parts, M_RED_MATTE, 0.201, 0.211, 0.24, segs=24, loc=(0, 0, 0.22))
    add_cylinder(parts, M_WHITE, 0.205, 0.210, 0.08, segs=24, loc=(0, 0, 0.23))
    # Glossy red paint pool on top + realistic front paint drips
    add_cylinder(parts, M_RED_PAINT, 0.198, 0.198, 0.025, segs=24, loc=(0, 0, 0.445))
    for dx, dz, h in [(-0.04, 0.36, 0.16), (0.03, 0.39, 0.10), (0.09, 0.34, 0.20)]:
        add_cylinder(parts, M_RED_PAINT, 0.018, 0.015, h, segs=10, loc=(dx, -0.212, dz))
        add_sphere(parts, M_RED_PAINT, 0.020, loc=(dx, -0.212, dz - h * 0.5))
    # Side mounting ears
    add_box(parts, M_STEEL, (0.03, 0.05, 0.05), loc=(-0.22, 0, 0.40), bevel=0.005)
    add_box(parts, M_STEEL, (0.03, 0.05, 0.05), loc=(0.22, 0, 0.40), bevel=0.005)
    # Curved wire bail handle + wooden grip
    pts = []
    for i in range(13):
        t = i / 12
        ang = math.pi * (1 - t)
        pts.append((math.cos(ang) * 0.225, 0.0, 0.40 + math.sin(ang) * 0.24))
    add_tube_path(parts, M_CHROME, pts, radius=0.009, segs=8)
    add_cylinder(parts, M_WOOD, 0.022, 0.022, 0.14, segs=12, loc=(0, 0, 0.64), rot=(0, math.pi / 2, 0))
    return join_prop("Prop_PaintCan", parts, loc)


def build_mini_toys(loc):
    parts = []
    # Retro stylized toy race car
    add_box(parts, M_BLUE_TOY, (0.42, 0.22, 0.09), loc=(-0.06, 0.04, 0.09), rot=(0, 0, 0.25), bevel=0.025)
    add_box(parts, M_RED_PAINT, (0.18, 0.18, 0.085), loc=(-0.08, 0.035, 0.165), rot=(0, 0, 0.25), bevel=0.025)
    add_box(parts, M_GLASS, (0.15, 0.19, 0.055), loc=(-0.08, 0.035, 0.17), rot=(0, 0, 0.25), bevel=0.01)
    # 4 rubber wheels + chrome hubs
    rot_m = Matrix.Rotation(0.25, 4, "Z")
    for wx in (-0.13, 0.13):
        for wy in (-0.115, 0.115):
            wpos = Vector((-0.06, 0.04, 0.0)) + (rot_m @ Vector((wx, wy, 0.055)))
            add_cylinder(parts, M_RUBBER, 0.055, 0.055, 0.042, segs=16, loc=wpos, rot=(math.pi / 2, 0, 0.25))
            add_cylinder(parts, M_CHROME, 0.028, 0.028, 0.046, segs=12, loc=wpos, rot=(math.pi / 2, 0, 0.25))
    # 4 colorful glass marbles scattered beside the toy car
    for mpos, mmat in [
        ((0.20, -0.08, 0.055), M_RED_PAINT),
        ((0.26, 0.05, 0.055), M_GREEN_TOY),
        ((0.15, 0.15, 0.055), M_YELLOW),
        ((-0.24, -0.14, 0.055), M_GLASS),
    ]:
        add_sphere(parts, mmat, 0.055, loc=mpos, segs=16, rings=10)
    return join_prop("Prop_MiniToys", parts, loc)


def build_fan_feathers(loc):
    parts = []
    # Retro desk fan (left side)
    fx = -0.14
    add_cylinder(parts, M_DARK_METAL, 0.14, 0.10, 0.05, segs=20, loc=(fx, 0, 0.025))
    add_cylinder(parts, M_STEEL, 0.028, 0.022, 0.20, segs=14, loc=(fx, 0.01, 0.14), rot=(0.15, 0, 0))
    add_cylinder(parts, M_DARK_METAL, 0.065, 0.055, 0.14, segs=16, loc=(fx, 0.04, 0.30), rot=(math.pi / 2, 0, 0))
    # Fan hub + 4 pitched blades
    add_sphere(parts, M_CHROME, 0.042, loc=(fx, -0.05, 0.30))
    for i in range(4):
        ang = i * math.pi / 2
        bx = fx + math.cos(ang) * 0.11
        bz = 0.30 + math.sin(ang) * 0.11
        add_box(parts, M_STEEL, (0.16, 0.012, 0.065), loc=(bx, -0.05, bz), rot=(0.25, ang, 0), bevel=0.004)
    # Protective outer cage ring
    ring_pts = [(fx + math.cos(2 * math.pi * i / 20) * 0.205, -0.05, 0.30 + math.sin(2 * math.pi * i / 20) * 0.205) for i in range(21)]
    add_tube_path(parts, M_DARK_METAL, ring_pts, radius=0.009, segs=8)
    # Plump white feather pillow (right side) + 2 loose feathers
    add_sphere(parts, M_FABRIC, 0.20, scale=(0.95, 0.85, 0.55), loc=(0.20, 0.02, 0.11), rot=(0, 0.12, -0.25))
    add_sphere(parts, M_WHITE, 0.08, scale=(1.5, 0.45, 0.18), loc=(0.08, -0.17, 0.025), rot=(0, 0.1, 0.5))
    add_sphere(parts, M_WHITE, 0.07, scale=(1.4, 0.4, 0.16), loc=(0.24, -0.16, 0.02), rot=(0, -0.1, -0.4))
    return join_prop("Prop_FanFeathers", parts, loc)


def build_firecrackers(loc):
    parts = []
    # 7 cylindrical red firecrackers in a tight hex cluster
    offsets = [(0, 0)]
    for i in range(6):
        a = i * math.pi / 3
        offsets.append((math.cos(a) * 0.095, math.sin(a) * 0.095))
    for ox, oy in offsets:
        add_cylinder(parts, M_RED_MATTE, 0.046, 0.046, 0.38, segs=16, loc=(ox, oy, 0.19))
        add_cylinder(parts, M_YELLOW, 0.047, 0.047, 0.028, segs=16, loc=(ox, oy, 0.365))
        add_cylinder(parts, M_YELLOW, 0.047, 0.047, 0.028, segs=16, loc=(ox, oy, 0.02))
    # Two dark binding straps
    add_cylinder(parts, M_RUBBER, 0.148, 0.148, 0.045, segs=20, loc=(0, 0, 0.12))
    add_cylinder(parts, M_RUBBER, 0.148, 0.148, 0.045, segs=20, loc=(0, 0, 0.26))
    # Curved braided fuse + glowing spark ball
    fuse_pts = [(0, 0, 0.38), (0.02, 0, 0.45), (0.07, 0, 0.50), (0.12, -0.02, 0.48)]
    add_tube_path(parts, M_CARDBOARD, fuse_pts, radius=0.011, segs=8)
    add_sphere(parts, M_SPARK, 0.042, loc=(0.125, -0.02, 0.48), segs=12, rings=8)
    return join_prop("Prop_MiniFirecrackers", parts, loc)


def build_super_glue(loc):
    parts = []
    # Contoured industrial yellow squeeze bottle
    add_box(parts, M_YELLOW, (0.24, 0.14, 0.34), loc=(0, 0, 0.17), bevel=0.045, segs=3)
    # White label wrap
    add_box(parts, M_WHITE, (0.246, 0.146, 0.17), loc=(0, 0, 0.17), bevel=0.03, segs=2)
    add_box(parts, M_RED_MATTE, (0.18, 0.150, 0.04), loc=(0, 0, 0.21), bevel=0.005)
    # Red ribbed collar + precision conical nozzle
    add_cylinder(parts, M_RED_MATTE, 0.062, 0.056, 0.075, segs=18, loc=(0, 0, 0.375))
    add_cylinder(parts, M_RED_PAINT, 0.032, 0.010, 0.14, segs=16, loc=(0, 0, 0.48))
    return join_prop("Prop_SuperGlue", parts, loc)


def build_nails(loc):
    parts = []
    # Open cardboard hardware box with 2 folded top flaps
    add_box(parts, M_CARDBOARD, (0.38, 0.26, 0.18), loc=(0, 0, 0.09), bevel=0.012)
    add_box(parts, M_DARK_METAL, (0.35, 0.23, 0.02), loc=(0, 0, 0.175))
    add_box(parts, M_CARDBOARD, (0.38, 0.12, 0.016), loc=(0, 0.18, 0.21), rot=(0.45, 0, 0), bevel=0.004)
    add_box(parts, M_CARDBOARD, (0.38, 0.12, 0.016), loc=(0, -0.18, 0.21), rot=(-0.45, 0, 0), bevel=0.004)
    # Cluster of shiny beveled carpentry nails sticking out + 2 loose nails
    nail_coords = [
        (-0.12, -0.04, 0.22, 0.18, -0.12),
        (-0.04, 0.03, 0.24, -0.12, 0.10),
        (0.04, -0.03, 0.23, 0.15, 0.08),
        (0.11, 0.04, 0.22, -0.16, -0.14),
        (0.0, 0.0, 0.25, 0.05, -0.05),
        (-0.08, 0.05, 0.22, -0.10, 0.16),
        (0.08, -0.05, 0.23, 0.12, 0.15),
    ]
    for nx, ny, nz, rx, ry in nail_coords:
        add_cylinder(parts, M_CHROME, 0.012, 0.012, 0.20, segs=8, loc=(nx, ny, nz), rot=(rx, ry, 0))
        head_off = Euler((rx, ry, 0), "XYZ").to_matrix() @ Vector((0, 0, 0.10))
        add_cylinder(parts, M_STEEL, 0.034, 0.034, 0.014, segs=10, loc=Vector((nx, ny, nz)) + head_off, rot=(rx, ry, 0))
    return join_prop("Prop_Nails", parts, loc)


def build_crowbar(loc):
    parts = []
    # Authentic forged gooseneck crowbar (red shaft + bare steel hook & chisel ends)
    shaft_pts = [
        (-0.30, 0, 0.04),
        (-0.12, 0, 0.05),
        (0.14, 0, 0.05),
        (0.24, 0, 0.08),
        (0.30, 0, 0.16),
        (0.26, 0, 0.23),
        (0.18, 0, 0.22),
    ]
    add_tube_path(parts, M_RED_MATTE, shaft_pts[:4], radius=0.024, segs=8)
    add_tube_path(parts, M_STEEL, shaft_pts[3:], radius=0.023, segs=8)
    # Flat chisel pry tip on left end
    add_box(parts, M_STEEL, (0.11, 0.06, 0.018), loc=(-0.34, 0, 0.03), rot=(0, -0.22, 0), bevel=0.004)
    # Small dark display cradles so it sits proudly on the shop shelf
    add_box(parts, M_DARK_METAL, (0.04, 0.10, 0.06), loc=(-0.15, 0, 0.02), bevel=0.005)
    add_box(parts, M_DARK_METAL, (0.04, 0.10, 0.06), loc=(0.12, 0, 0.02), bevel=0.005)
    return join_prop("Prop_Crowbar", parts, loc)


def build_screwdriver(loc):
    parts = []
    # Fluted ergonomic yellow/black mechanic handle
    add_cylinder(parts, M_YELLOW, 0.052, 0.046, 0.22, segs=12, loc=(-0.16, 0, 0.06), rot=(0, math.pi / 2, 0))
    add_sphere(parts, M_YELLOW, 0.052, loc=(-0.27, 0, 0.06), segs=12, rings=8)
    add_cylinder(parts, M_RUBBER, 0.055, 0.055, 0.04, segs=12, loc=(-0.16, 0, 0.06), rot=(0, math.pi / 2, 0))
    add_cylinder(parts, M_RUBBER, 0.042, 0.032, 0.04, segs=12, loc=(-0.035, 0, 0.06), rot=(0, math.pi / 2, 0))
    # Chrome steel shaft + flared flathead tip
    add_cylinder(parts, M_CHROME, 0.015, 0.015, 0.30, segs=12, loc=(0.13, 0, 0.06), rot=(0, math.pi / 2, 0))
    add_box(parts, M_STEEL, (0.06, 0.036, 0.012), loc=(0.30, 0, 0.06), bevel=0.003)
    return join_prop("Prop_Screwdriver", parts, loc)


def build_bandage(loc):
    parts = []
    # Compact white first-aid pouch with raised red medical cross
    add_box(parts, M_WHITE, (0.28, 0.22, 0.18), loc=(-0.08, 0.02, 0.09), bevel=0.035, segs=3)
    add_box(parts, M_RED_MATTE, (0.12, 0.03, 0.038), loc=(-0.08, -0.095, 0.095), bevel=0.004)
    add_box(parts, M_RED_MATTE, (0.038, 0.03, 0.12), loc=(-0.08, -0.095, 0.095), bevel=0.004)
    # Gauze bandage roll + unrolled cloth tail
    add_cylinder(parts, M_FABRIC, 0.085, 0.085, 0.14, segs=20, loc=(0.16, -0.02, 0.085), rot=(math.pi / 2, 0, 0.25))
    add_cylinder(parts, M_CARDBOARD, 0.032, 0.032, 0.146, segs=14, loc=(0.16, -0.02, 0.085), rot=(math.pi / 2, 0, 0.25))
    add_box(parts, M_FABRIC, (0.16, 0.13, 0.014), loc=(0.24, -0.06, 0.008), rot=(0, 0, 0.25), bevel=0.004)
    return join_prop("Prop_Bandage", parts, loc)


def build_hard_hat(loc):
    parts = []
    # Industrial yellow safety helmet dome (hemisphere)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=0.22)
    # Cut bottom half
    to_del = [v for v in bm.verts if v.co.z < -0.02]
    bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, 0.05)) @ Matrix.Diagonal((0.95, 1.08, 0.92, 1.0)), verts=bm.verts)
    parts.append(make_submesh("helmet_dome", bm, M_YELLOW, smooth=True))
    # Central stiffening ridge
    add_box(parts, M_YELLOW, (0.065, 0.34, 0.055), loc=(0, 0.0, 0.235), bevel=0.018, segs=2)
    # Wrap-around brim + front peak visor
    add_cylinder(parts, M_YELLOW, 0.25, 0.235, 0.028, segs=24, loc=(0, -0.02, 0.035))
    add_box(parts, M_YELLOW, (0.28, 0.14, 0.024), loc=(0, -0.22, 0.032), rot=(0.12, 0, 0), bevel=0.01)
    # Dark inner suspension band
    add_cylinder(parts, M_RUBBER, 0.19, 0.19, 0.04, segs=20, loc=(0, 0, 0.03))
    return join_prop("Prop_HardHat", parts, loc)


# ---------- Build All 10 Props in a Clean 2-Row Showcase Grid ----------
# Row 1 (Y = 0.45): 6 Defender Shop Props
defender_builders = [
    build_paint_can,
    build_mini_toys,
    build_fan_feathers,
    build_firecrackers,
    build_super_glue,
    build_nails,
]
# Row 2 (Y = -0.45): 4 Thief Shop Props
thief_builders = [
    build_crowbar,
    build_screwdriver,
    build_bandage,
    build_hard_hat,
]

created_props = []
for idx, fn in enumerate(defender_builders):
    x = (idx - 2.5) * 0.85
    created_props.append(fn((x, 0.45, 0.0)))

for idx, fn in enumerate(thief_builders):
    x = (idx - 1.5) * 0.95
    created_props.append(fn((x, -0.45, 0.0)))

# Apply transforms and validate geometry
report = {"props": [], "total_triangles": 0, "max_triangles": 0}
for obj in created_props:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    report["total_triangles"] += tris
    report["max_triangles"] = max(report["max_triangles"], tris)
    report["props"].append({
        "name": obj.name,
        "triangles": tris,
        "dimensions_m": [round(d, 3) for d in obj.dimensions],
        "materials": [m.name for m in mesh.materials],
    })

# Save editable .blend BEFORE adding temporary render studio objects
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

# Export ONLY the 10 production props to GLB
bpy.ops.object.select_all(action="DESELECT")
for obj in created_props:
    obj.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(GLB_OUT),
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_materials="EXPORT",
)

# Compute SHA-256 and file size
sha256 = hashlib.sha256(GLB_OUT.read_bytes()).hexdigest()
report["glb_bytes"] = GLB_OUT.stat().st_size
report["glb_sha256"] = sha256
REPORT_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")

# ---------- Studio Showcase Render (Temporary Lighting + Camera) ----------
# Add clean floor sweep
bm_floor = bmesh.new()
bmesh.ops.create_grid(bm_floor, x_segments=1, y_segments=1, size=6.0)
floor_obj = make_submesh("StudioFloor", bm_floor, get_mat("StudioFloor", (0.14, 0.16, 0.21, 1.0), roughness=0.7), smooth=False)
floor_obj.location = (0, 0, -0.002)

# World ambient
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.18, 0.21, 0.27, 1.0)
bg.inputs["Strength"].default_value = 0.85

# Key & Fill Area Lights
for lname, lloc, lrot, energy, size in [
    ("KeyLight", (2.5, -3.5, 3.8), (0.85, 0.1, 0.55), 320.0, 2.5),
    ("FillLight", (-3.2, -2.5, 2.5), (1.0, 0.0, -0.8), 160.0, 3.0),
    ("RimLight", (0.0, 3.5, 2.6), (-0.95, 0.0, 0.0), 180.0, 4.0),
]:
    ld = bpy.data.lights.new(lname, type="AREA")
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(lname, ld)
    lo.location = lloc
    lo.rotation_euler = lrot
    scene.collection.objects.link(lo)

# Camera framing all 10 props clearly
cam_data = bpy.data.cameras.new("PreviewCam")
cam_data.lens = 50
cam = bpy.data.objects.new("PreviewCam", cam_data)
cam.location = (0.0, -4.4, 2.35)
direction = Vector((0.0, 0.05, 0.22)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam)
scene.camera = cam

# Fast clean EEVEE/Workbench render
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1440
scene.render.resolution_y = 810
scene.render.filepath = str(PREVIEW_OUT)
bpy.ops.render.render(write_still=True)

print("SUCCESS:", json.dumps(report, indent=2))
