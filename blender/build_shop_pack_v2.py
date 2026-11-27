"""
Blender 5.3 generator for Left Alone! Shop Pack v2:
- 4 Realistic Shop Interior Assets: Shop_ChristmasTree, Shop_CashRegister (POS + printer + scanner),
  Shop_WoodenCrate (slatted crate), Shop_PendantLamp (conical metal shade + bulb)
- 4 New Defender Traps: Prop_IceStairs, Prop_DoorTorch, Prop_SpringGlove, Prop_FallingIron
- 4 New Thief Tools: Prop_SpikedBoots, Prop_FireExtinguisher, Prop_SmokeBomb, Prop_GrappleHook
Optimized low-poly PBR geometry for 60 FPS mobile Roblox!
"""
import hashlib
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path("/Users/asal/Documents/left-alone-traps")
BLEND_OUT = ROOT / "blender/left_alone_shop_pack_v2.blend"
GLB_OUT = ROOT / "exports/left_alone_shop_pack_v2.glb"
PREVIEW_OUT = ROOT / "exports/left_alone_shop_pack_v2_preview.png"
REPORT_OUT = ROOT / "exports/left_alone_shop_pack_v2_report.json"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

MATS = {}


def get_mat(name: str, rgba, metallic=0.0, roughness=0.45):
    if name in MATS:
        return MATS[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    MATS[name] = mat
    return mat


M_PINE = get_mat("Pine_Green", (0.08, 0.34, 0.14, 1.0), 0.0, 0.78)
M_WOOD = get_mat("Wood_Warm", (0.46, 0.28, 0.15, 1.0), 0.0, 0.68)
M_WOOD_DARK = get_mat("Wood_Dark", (0.28, 0.17, 0.09, 1.0), 0.0, 0.70)
M_RED = get_mat("Red_Gloss", (0.78, 0.11, 0.11, 1.0), 0.05, 0.25)
M_GOLD = get_mat("Gold_Metal", (0.95, 0.74, 0.12, 1.0), 0.85, 0.22)
M_BLUE = get_mat("Blue_Tank", (0.12, 0.38, 0.82, 1.0), 0.25, 0.30)
M_ICE = get_mat("Ice_Blue", (0.58, 0.86, 0.98, 1.0), 0.05, 0.08)
M_STEEL = get_mat("Steel", (0.74, 0.77, 0.81, 1.0), 0.92, 0.26)
M_DARK_METAL = get_mat("Dark_Metal", (0.13, 0.15, 0.19, 1.0), 0.82, 0.38)
M_RUBBER = get_mat("Rubber", (0.08, 0.08, 0.09, 1.0), 0.0, 0.75)
M_WHITE = get_mat("White_Paper", (0.93, 0.94, 0.96, 1.0), 0.0, 0.55)
M_SCREEN = get_mat("POS_Screen", (0.10, 0.68, 0.45, 1.0), 0.0, 0.18)
M_BRASS = get_mat("Brass", (0.78, 0.58, 0.20, 1.0), 0.88, 0.28)
M_ROPE = get_mat("Rope_Tan", (0.62, 0.48, 0.28, 1.0), 0.0, 0.85)
M_BULB = get_mat("Warm_Bulb", (1.0, 0.88, 0.65, 1.0), 0.0, 0.15)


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


def add_cone(parts, mat, r1, r2, depth, segs=18, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth,
        matrix=Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4(),
    )
    parts.append(make_submesh("cone", bm, mat, smooth=smooth))


def add_box(parts, mat, size, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    xf = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    parts.append(make_submesh("box", bm, mat, smooth=(bevel > 0)))


def add_sphere(parts, mat, radius, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), segs=14, rings=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    parts.append(make_submesh("sph", bm, mat, smooth=True))


def add_tube(parts, mat, points, radius, segs=8):
    bm = bmesh.new()
    rings = []
    for i, pt in enumerate(points):
        p = Vector(pt)
        if i == 0:
            t = (Vector(points[1]) - p).normalized()
        elif i == len(points) - 1:
            t = (p - Vector(points[i - 1])).normalized()
        else:
            t = (Vector(points[i + 1]) - Vector(points[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        side = t.cross(up).normalized()
        bn = side.cross(t).normalized()
        rings.append([bm.verts.new(p + (side * math.cos(2 * math.pi * s / segs) + bn * math.sin(2 * math.pi * s / segs)) * radius) for s in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    parts.append(make_submesh("tube", bm, mat, smooth=True))


def join_asset(name: str, parts, target_loc=(0, 0, 0)):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = name + "_Mesh"
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(v.z for v in bbox)
    cx = 0.5 * (min(v.x for v in bbox) + max(v.x for v in bbox))
    cy = 0.5 * (min(v.y for v in bbox) + max(v.y for v in bbox))
    for v in obj.data.vertices:
        v.co -= Vector((cx, cy, min_z))
    obj.data.update()
    obj.location = Vector(target_loc)
    return obj


# ==================== 4 SHOP INTERIOR HERO ASSETS ====================

def build_christmas_tree(loc):
    parts = []
    # Ceramic red planter pot + wooden trunk
    add_cone(parts, M_RED, 0.24, 0.30, 0.36, segs=18, loc=(0, 0, 0.18))
    add_cone(parts, M_GOLD, 0.31, 0.31, 0.04, segs=18, loc=(0, 0, 0.35))
    add_cone(parts, M_WOOD_DARK, 0.09, 0.07, 0.55, segs=12, loc=(0, 0, 0.52))
    # 5 Layered Conical Pine Tiers (sculpted evergreen silhouette!)
    tiers = [
        (0.76, 0.26, 0.58, 0.85),
        (0.64, 0.20, 0.54, 1.24),
        (0.50, 0.14, 0.50, 1.60),
        (0.36, 0.08, 0.45, 1.92),
        (0.22, 0.01, 0.40, 2.20),
    ]
    for r1, r2, h, z in tiers:
        add_cone(parts, M_PINE, r1, r2, h, segs=16, loc=(0, 0, z), smooth=False)
    # Round ornaments spiraled around tree
    for i in range(14):
        t = i / 14.0
        z = 0.68 + t * 1.48
        rad = 0.70 * (1.0 - t * 0.78)
        ang = i * 2.1
        omat = M_RED if i % 3 == 0 else (M_GOLD if i % 3 == 1 else M_BLUE)
        add_sphere(parts, omat, 0.055, loc=(math.cos(ang) * rad, math.sin(ang) * rad, z), segs=10, rings=8)
    # 5-pointed star topper (2 crossed elongated cones/octahedron style)
    add_sphere(parts, M_GOLD, 0.11, scale=(1.0, 0.4, 1.35), loc=(0, 0, 2.48), segs=10, rings=8)
    add_sphere(parts, M_GOLD, 0.11, scale=(1.35, 0.4, 0.6), loc=(0, 0, 2.48), segs=10, rings=8)
    # 2 Wrapped Gift Boxes at base
    add_box(parts, M_RED, (0.28, 0.28, 0.22), loc=(0.42, -0.25, 0.11), rot=(0, 0, 0.35), bevel=0.012)
    add_box(parts, M_GOLD, (0.29, 0.05, 0.23), loc=(0.42, -0.25, 0.11), rot=(0, 0, 0.35))
    add_box(parts, M_BLUE, (0.24, 0.22, 0.18), loc=(-0.44, -0.20, 0.09), rot=(0, 0, -0.25), bevel=0.012)
    add_box(parts, M_WHITE, (0.25, 0.04, 0.19), loc=(-0.44, -0.20, 0.09), rot=(0, 0, -0.25))
    return join_asset("Shop_ChristmasTree", parts, loc)


def build_cash_register(loc):
    parts = []
    # Cash drawer base with silver key slot
    add_box(parts, M_DARK_METAL, (0.52, 0.44, 0.13), loc=(0, 0, 0.065), bevel=0.012)
    add_box(parts, M_STEEL, (0.14, 0.02, 0.03), loc=(0, -0.22, 0.065), bevel=0.003)
    # Angled POS Monitor Stand + Beveled Touch Screen
    add_box(parts, M_DARK_METAL, (0.12, 0.10, 0.22), loc=(-0.06, 0.06, 0.22), rot=(0.25, 0, 0), bevel=0.008)
    add_box(parts, M_DARK_METAL, (0.38, 0.045, 0.26), loc=(-0.06, 0.02, 0.36), rot=(-0.35, 0, 0), bevel=0.012)
    add_box(parts, M_SCREEN, (0.33, 0.015, 0.21), loc=(-0.06, -0.005, 0.36), rot=(-0.35, 0, 0))
    # Receipt Printer on right side + paper receipt sticking out!
    add_box(parts, M_DARK_METAL, (0.18, 0.22, 0.15), loc=(0.24, -0.02, 0.20), bevel=0.012)
    add_box(parts, M_WHITE, (0.10, 0.012, 0.14), loc=(0.24, -0.04, 0.32), rot=(-0.3, 0, 0))
    # Handheld Barcode Scanner in cradle on left
    add_box(parts, M_RUBBER, (0.06, 0.06, 0.14), loc=(-0.32, -0.06, 0.18), rot=(0.35, 0, -0.15), bevel=0.01)
    add_box(parts, M_RED, (0.07, 0.09, 0.05), loc=(-0.33, -0.09, 0.25), rot=(0.35, 0, -0.15), bevel=0.008)
    return join_asset("Shop_CashRegister", parts, loc)


def build_wooden_crate(loc):
    parts = []
    # Recessed inner box + 12 outer wooden frame slats + diagonal brace
    add_box(parts, M_WOOD_DARK, (0.44, 0.44, 0.44), loc=(0, 0, 0.22))
    # Corner posts
    for sx in (-0.21, 0.21):
        for sy in (-0.21, 0.21):
            add_box(parts, M_WOOD, (0.065, 0.065, 0.48), loc=(sx, sy, 0.24), bevel=0.006)
    # Top & bottom horizontal rails
    for sz in (0.035, 0.445):
        for sy in (-0.215, 0.215):
            add_box(parts, M_WOOD, (0.48, 0.055, 0.065), loc=(0, sy, sz), bevel=0.005)
        for sx in (-0.215, 0.215):
            add_box(parts, M_WOOD, (0.055, 0.48, 0.065), loc=(sx, 0, sz), bevel=0.005)
    # Diagonal front & back braces
    add_box(parts, M_WOOD, (0.50, 0.04, 0.055), loc=(0, -0.225, 0.24), rot=(0, 0.78, 0), bevel=0.004)
    add_box(parts, M_WOOD, (0.50, 0.04, 0.055), loc=(0, 0.225, 0.24), rot=(0, -0.78, 0), bevel=0.004)
    return join_asset("Shop_WoodenCrate", parts, loc)


def build_pendant_lamp(loc):
    parts = []
    # Ceiling canopy + cord + brass socket + flared industrial conical shade + warm bulb
    add_cone(parts, M_DARK_METAL, 0.09, 0.09, 0.04, segs=16, loc=(0, 0, 0.88))
    add_cone(parts, M_RUBBER, 0.014, 0.014, 0.56, segs=10, loc=(0, 0, 0.60))
    add_cone(parts, M_BRASS, 0.06, 0.045, 0.09, segs=14, loc=(0, 0, 0.30))
    add_cone(parts, M_DARK_METAL, 0.28, 0.075, 0.19, segs=20, loc=(0, 0, 0.18))
    add_sphere(parts, M_BULB, 0.075, loc=(0, 0, 0.09), segs=14, rings=10)
    return join_asset("Shop_PendantLamp", parts, loc)


# ==================== 4 NEW DEFENDER TRAP PROPS ====================

def build_ice_stairs(loc):
    parts = []
    # Sculpted glossy blue ice slab + jagged icicle crystals
    add_box(parts, M_ICE, (0.48, 0.34, 0.06), loc=(0, 0, 0.03), bevel=0.02, segs=2)
    for cx, cy, r, h, rx, ry in [
        (-0.14, 0.04, 0.07, 0.26, 0.12, -0.1),
        (0.0, -0.02, 0.09, 0.34, -0.08, 0.08),
        (0.14, 0.03, 0.065, 0.22, 0.1, 0.15),
        (-0.06, -0.09, 0.055, 0.18, -0.15, -0.05),
        (0.09, -0.08, 0.06, 0.20, 0.08, -0.12),
    ]:
        add_cone(parts, M_ICE, r, 0.008, h, segs=6, loc=(cx, cy, 0.05 + h * 0.5), rot=(rx, ry, 0), smooth=False)
    return join_asset("Prop_IceStairs", parts, loc)


def build_door_torch(loc):
    parts = []
    # Classic blue propane cylinder + brass valve + angled burner nozzle + orange tip
    add_cone(parts, M_BLUE, 0.11, 0.11, 0.36, segs=20, loc=(0, 0, 0.18))
    add_sphere(parts, M_BLUE, 0.11, scale=(1, 1, 0.55), loc=(0, 0, 0.36), segs=20, rings=10)
    add_cone(parts, M_BRASS, 0.035, 0.035, 0.09, segs=14, loc=(0, 0, 0.44))
    add_cone(parts, M_RUBBER, 0.045, 0.045, 0.025, segs=12, loc=(-0.05, 0, 0.45), rot=(0, math.pi / 2, 0))
    add_tube(parts, M_BRASS, [(0, 0, 0.47), (0.04, 0, 0.52), (0.18, 0, 0.55)], radius=0.018, segs=10)
    add_cone(parts, M_STEEL, 0.022, 0.034, 0.07, segs=14, loc=(0.21, 0, 0.555), rot=(0, math.pi / 2 - 0.15, 0))
    return join_asset("Prop_DoorTorch", parts, loc)


def build_spring_glove(loc):
    parts = []
    # Wall mount plate + coiled steel spring + glossy red boxing glove!
    add_box(parts, M_DARK_METAL, (0.04, 0.22, 0.22), loc=(-0.26, 0, 0.18), bevel=0.006)
    # Helical spring coil
    pts = []
    for i in range(28):
        t = i / 27.0
        ang = t * 4.5 * 2 * math.pi
        pts.append((-0.24 + t * 0.30, math.cos(ang) * 0.065, 0.18 + math.sin(ang) * 0.065))
    add_tube(parts, M_STEEL, pts, radius=0.012, segs=8)
    # Red boxing glove cuff + padded fist + thumb
    add_cone(parts, M_WHITE, 0.075, 0.085, 0.09, segs=16, loc=(0.08, 0, 0.18), rot=(0, math.pi / 2, 0))
    add_sphere(parts, M_RED, 0.145, scale=(1.15, 0.92, 0.95), loc=(0.22, 0, 0.19), segs=16, rings=12)
    add_sphere(parts, M_RED, 0.072, scale=(1.2, 0.8, 0.8), loc=(0.18, -0.10, 0.12), rot=(0, 0, 0.4), segs=12, rings=8)
    return join_asset("Prop_SpringGlove", parts, loc)


def build_falling_iron(loc):
    parts = []
    # Heavy vintage cast-iron clothes iron (pointed steel soleplate + dark body + curved handle)
    add_box(parts, M_STEEL, (0.34, 0.20, 0.045), loc=(-0.03, 0, 0.025), bevel=0.01)
    add_cone(parts, M_STEEL, 0.11, 0.01, 0.18, segs=4, loc=(0.20, 0, 0.025), rot=(0, math.pi / 2, math.pi / 4), smooth=False)
    add_box(parts, M_DARK_METAL, (0.30, 0.17, 0.085), loc=(-0.03, 0, 0.09), bevel=0.02)
    # Curved arched handle + wooden grip
    add_tube(parts, M_DARK_METAL, [(-0.14, 0, 0.12), (-0.14, 0, 0.24), (0.08, 0, 0.24), (0.12, 0, 0.11)], radius=0.020, segs=10)
    add_cone(parts, M_WOOD, 0.032, 0.032, 0.16, segs=12, loc=(-0.03, 0, 0.24), rot=(0, math.pi / 2, 0))
    return join_asset("Prop_FallingIron", parts, loc)


# ==================== 4 NEW THIEF TOOL PROPS ====================

def build_spiked_boots(loc):
    parts = []
    # Pair of heavy work boots with metallic ice spikes on soles!
    for side, ox, oy, rz in [(-1, -0.14, 0.02, 0.15), (1, 0.14, -0.02, -0.15)]:
        add_box(parts, M_RUBBER, (0.14, 0.28, 0.045), loc=(ox, oy, 0.04), rot=(0, 0, rz), bevel=0.01)
        add_box(parts, M_WOOD_DARK, (0.13, 0.24, 0.11), loc=(ox, oy + 0.01, 0.11), rot=(0, 0, rz), bevel=0.025)
        add_cone(parts, M_WOOD_DARK, 0.068, 0.072, 0.20, segs=14, loc=(ox, oy + 0.06, 0.22))
        # Metal ice spikes under sole
        for sy in (-0.08, 0.0, 0.08):
            add_cone(parts, M_STEEL, 0.018, 0.003, 0.038, segs=6, loc=(ox, oy + sy, 0.018), rot=(math.pi, 0, 0))
    return join_asset("Prop_SpikedBoots", parts, loc)


def build_fire_extinguisher(loc):
    parts = []
    # Red steel cylinder + dome + brass valve + lever + black discharge horn hose
    add_cone(parts, M_RED, 0.115, 0.115, 0.40, segs=20, loc=(0, 0, 0.20))
    add_sphere(parts, M_RED, 0.115, scale=(1, 1, 0.55), loc=(0, 0, 0.40), segs=20, rings=10)
    add_cone(parts, M_WHITE, 0.117, 0.117, 0.14, segs=20, loc=(0, 0, 0.22))
    add_cone(parts, M_BRASS, 0.035, 0.035, 0.08, segs=14, loc=(0, 0, 0.48))
    add_box(parts, M_DARK_METAL, (0.13, 0.025, 0.025), loc=(-0.06, 0, 0.52), rot=(0, 0.22, 0), bevel=0.004)
    add_box(parts, M_DARK_METAL, (0.12, 0.025, 0.02), loc=(-0.05, 0, 0.49), bevel=0.004)
    # Hose + flared black nozzle horn
    add_tube(parts, M_RUBBER, [(0.03, 0, 0.49), (0.14, 0, 0.45), (0.17, 0, 0.30), (0.16, -0.04, 0.16)], radius=0.016, segs=8)
    add_cone(parts, M_DARK_METAL, 0.042, 0.018, 0.10, segs=14, loc=(0.16, -0.05, 0.11))
    return join_asset("Prop_FireExtinguisher", parts, loc)


def build_smoke_bomb(loc):
    parts = []
    # Tactical steel smoke canister + purple stripe + spoon lever + pull ring
    add_cone(parts, M_DARK_METAL, 0.11, 0.11, 0.32, segs=20, loc=(0, 0, 0.16))
    add_cone(parts, M_BLUE, 0.113, 0.113, 0.08, segs=20, loc=(0, 0, 0.16))
    add_cone(parts, M_STEEL, 0.055, 0.055, 0.06, segs=16, loc=(0, 0, 0.35))
    add_box(parts, M_STEEL, (0.025, 0.04, 0.22), loc=(0.125, 0, 0.23), rot=(0, -0.08, 0), bevel=0.004)
    # Pull ring
    ring_pts = [(-0.08 + math.cos(2 * math.pi * i / 12) * 0.045, 0, 0.36 + math.sin(2 * math.pi * i / 12) * 0.045) for i in range(13)]
    add_tube(parts, M_GOLD, ring_pts, radius=0.008, segs=6)
    return join_asset("Prop_SmokeBomb", parts, loc)


def build_grapple_hook(loc):
    parts = []
    # Coiled tan rope + central steel shaft + 3 curved grappling claws!
    for z_ring in (0.035, 0.085, 0.135):
        pts = [(math.cos(2 * math.pi * i / 18) * 0.16, math.sin(2 * math.pi * i / 18) * 0.16, z_ring) for i in range(19)]
        add_tube(parts, M_ROPE, pts, radius=0.024, segs=8)
    # Central shaft + 3 forged claws standing up
    add_cone(parts, M_DARK_METAL, 0.026, 0.026, 0.36, segs=12, loc=(0, 0, 0.22))
    for i in range(3):
        a = i * 2 * math.pi / 3
        ca, sa = math.cos(a), math.sin(a)
        claw_pts = [
            (ca * 0.02, sa * 0.02, 0.38),
            (ca * 0.13, sa * 0.13, 0.42),
            (ca * 0.21, sa * 0.21, 0.36),
            (ca * 0.18, sa * 0.18, 0.28),
        ]
        add_tube(parts, M_STEEL, claw_pts, radius=0.018, segs=8)
    return join_asset("Prop_GrappleHook", parts, loc)


# ==================== BUILD ALL 12 ASSETS ====================
row1 = [build_christmas_tree, build_cash_register, build_wooden_crate, build_pendant_lamp]
row2 = [build_ice_stairs, build_door_torch, build_spring_glove, build_falling_iron]
row3 = [build_spiked_boots, build_fire_extinguisher, build_smoke_bomb, build_grapple_hook]

all_objs = []
for i, fn in enumerate(row1):
    all_objs.append(fn(((i - 1.5) * 1.35, 1.1, 0.0)))
for i, fn in enumerate(row2):
    all_objs.append(fn(((i - 1.5) * 1.0, 0.0, 0.0)))
for i, fn in enumerate(row3):
    all_objs.append(fn(((i - 1.5) * 1.0, -0.95, 0.0)))

report = {"assets": [], "total_triangles": 0, "max_triangles": 0}
for obj in all_objs:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.data.calc_loop_triangles()
    tris = len(obj.data.loop_triangles)
    report["total_triangles"] += tris
    report["max_triangles"] = max(report["max_triangles"], tris)
    report["assets"].append({
        "name": obj.name,
        "triangles": tris,
        "materials": [m.name for m in obj.data.materials],
    })

bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

bpy.ops.object.select_all(action="DESELECT")
for obj in all_objs:
    obj.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(GLB_OUT),
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_materials="EXPORT",
)

report["glb_bytes"] = GLB_OUT.stat().st_size
report["glb_sha256"] = hashlib.sha256(GLB_OUT.read_bytes()).hexdigest()
REPORT_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")

# Render clean studio preview
bm_f = bmesh.new()
bmesh.ops.create_grid(bm_f, x_segments=1, y_segments=1, size=8.0)
fl = make_submesh("Floor", bm_f, get_mat("Floor", (0.14, 0.16, 0.20, 1.0), 0.0, 0.7), smooth=False)
fl.location = (0, 0, -0.002)

world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.16, 0.19, 0.24, 1.0)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

for ln, ll, lr, en, sz in [
    ("Key", (3.0, -4.5, 4.5), (0.85, 0.1, 0.5), 420.0, 3.0),
    ("Fill", (-3.5, -3.0, 3.0), (1.0, 0.0, -0.8), 200.0, 3.5),
]:
    ld = bpy.data.lights.new(ln, type="AREA"); ld.energy = en; ld.size = sz
    lo = bpy.data.objects.new(ln, ld); lo.location = ll; lo.rotation_euler = lr
    scene.collection.objects.link(lo)

cd = bpy.data.cameras.new("Cam"); cd.lens = 45
cam = bpy.data.objects.new("Cam", cd)
cam.location = (0.0, -5.8, 3.2)
cam.rotation_euler = (Vector((0.0, 0.15, 0.45)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam)
scene.camera = cam

scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1440
scene.render.resolution_y = 810
scene.render.filepath = str(PREVIEW_OUT)
bpy.ops.render.render(write_still=True)

print("PACK_V2_OK", report["total_triangles"], "tris", report["glb_bytes"], "bytes")
