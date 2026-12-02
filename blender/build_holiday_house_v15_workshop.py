"""Make the first room review pass on the V14 holiday house."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_holiday_house_v13 import collection, find_route, geometry_bvh, review_camera, save_export
from holiday_house_geometry import STUD, box, color, ellipse, mesh, section

NAME = "left_alone_holiday_house_v15_workshop"
SOURCE = HERE / "left_alone_holiday_house_v14.blend"
OUTPUT = ROOT / "exports"
ROOM = "01 Workshop"
VIEWS = {
    "entrance": ((-56, -10, 6.65), (-62.5, 26, 5.55), 27),
    "workbench": ((-62.65, 15.65, 5.8), (-62.5, 31.3, 4.85), 23),
    "service_door": ((-60.7, 20.2, 5.5), (-72.1, 24.3, 4.4), 23),
}


def anchored_objects(room):
    left = []
    work = []
    for obj in room.objects:
        y = (obj.matrix_world @ Vector(obj.bound_box[0])).y / STUD
        if obj.name.startswith(("V8 Workshop open side storage", "V8 Paper storage label")) and y > 13:
            left.append(obj)
        if obj.name.startswith("V8 Workshop") and not obj.name.startswith("V8 Workshop open side storage"):
            work.append(obj)
    assert 20 < len(left) < 95, len(left)
    assert len(work) > 50, len(work)
    for obj in left:
        obj.location.y -= 5.65 * STUD
    for obj in work:
        obj.location.y += (1.18 if "pendant" in obj.name else 1.63) * STUD
    return sorted(o.name for o in left + work)


def fix_light(lighting):
    bench = lighting.objects["Tool bench pendant"]
    bench.location.y += 1.18 * STUD
    bench.data.energy = 385
    bench.data.color = (1, .77, .52)
    bench.data.shadow_soft_size = .44

    def area(name, eye, target, power, rgb, size):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.color, light.size = power, rgb, size * STUD
        item = bpy.data.objects.new(name, light)
        lighting.objects.link(item)
        item.location = Vector(eye) * STUD
        item.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()

    area("V15 Workshop ceiling bounce", (-62, 13.8, 12.85), (-61, 19.5, .5),
         290, (1, .86, .72), 17)
    area("V15 Workshop service door bounce", (-73.13, 25.1, 7.6), (-61, 25, 2.35),
         135, (.64, .78, 1), 5.2)


def detail_shop(g, mats):
    def block(name, at, dims, mat, edge=.047):
        return box(g, "V15 " + name, at, dims, mats[mat], edge)

    # The board is moved onto the rear wall. Trim is raised slightly from its face.
    board_front = 32.92
    for x in (-70.7,-56.45):
        block("Toolboard mounting cleat", (x,33.24,6.6), (.47,.28,4.17), "dark")
    for x in (-71.55, -55.55):
        block("Toolboard oak side molding", (x, board_front-.08, 6.6), (.20,.24,4.51), "oak")
    for z in (4.43, 8.79):
        block("Toolboard oak cross molding", (-63.55, board_front-.08,z), (15.78,.24,.22), "oak")
    pts, faces = [], []
    for j in range(8):
        for i in range(30):
            x = -71.03 + i*.515
            z = 4.64 + j*.54
            at = len(pts)
            pts.extend((x+.038*math.cos(k*math.tau/6), board_front-.004,
                        z+.038*math.sin(k*math.tau/6)) for k in range(6))
            faces.append(tuple(range(at, at+6)))
    mesh(g, "V15 Recess pattern on the pegboard", pts, faces, mats["peg"])

    # Right-hand shelf is shallow and entirely behind the walking corridor.
    for x in (-54.44, -51.02):
        block("Tall shelf recessed upright", (x,31.62,4.81), (.22,2.45,8.62), "oak")
    block("Tall shelf board backing", (-52.73,32.73,4.81), (3.23,.16,8.62), "dark")
    for tier, z in enumerate((.70,2.45,4.20,5.95,7.68,9.12)):
        block("Tall shelf pine deck", (-52.72,31.60,z), (3.36,2.43,.19), "pine")
        if tier==5:
            continue
        for index, x in enumerate((-53.55,-51.90)):
            w = 1.34 - .13*((tier + index) % 3)
            h = 1.09 - .17*((tier + index) % 3)
            shade = ("sage", "russet", "blue", "pine")[(tier + index) % 4]
            block("Box with matte painted sides", (x,31.62,z+.10+h/2), (w,1.51,h), shade, .064)
            block("Box seam cap", (x,31.62,z+h+.12), (w+.105,1.59,.12), shade)
            block("Paper inventory slip", (x,30.852,z+.47), (.42,.036,.23), "paper", .012)

    # Bench accessories remain behind the front edge and are separate mesh objects.
    for i, (x,y,w) in enumerate(((-64.2,30.1,2.36),(-64.33,30.03,2.27),(-64.38,30.01,2.12))):
        block("Folded woodworking plans", (x,y,3.70+i*.029), (w,1.31,.024), "paper", .004)
    for j in range(4):
        block("Faint plan marks", (-64.7,29.62+j*.175,3.774), (1.03+.20*(j%2),.034,.007), "peg", 0)
    for x,y,z in ((-69.4,31.06,.99),(-68.55,31.28,.78),(-69.31,30.34,.61)):
        ellipse(g, "V15 Small tins on the worktop", (x,y,3.67+z/2), (.29,.29,z/2), mats["steel"], 12)
        ellipse(g, "V15 Painted tin lid", (x,y,3.68+z), (.305,.305,.061), mats["blue"], 12)
    block("Fastener tray sides", (-59.75,31.09,3.81), (1.43,.92,.29), "pine", .066)
    block("Dark tray inset", (-59.75,31.09,3.964), (1.18,.68,.025), "dark", .006)
    for i in range(4):
        box(g, "V15 Small fastener detail", (-60.16+i*.22,31.1+(i%2)*.14,4.01),
            (.15,.12,.08),mats["steel"],.018)
    section(g,"V15 Wooden pencil",(-65.08,29.94,3.81),(-63.95,30.24,3.81),.052,mats["russet"],.014)

    # Short skirting runs terminate before the exterior service opening.
    for a,b in ((-18.55,-6.2),(4.05,12.28),(29.5,32.99)):
        block("Workshop stone skirting", (-73.48,(a+b)/2,.73), (.24,b-a,.40), "sill", .058)
    for y in (20.59,29.43):
        block("Service opening oak stile", (-73.51,y,5.20), (.29,.31,9.36), "oak", .041)
    block("Service opening oak lintel", (-73.51,25.01,10.04), (.29,9.15,.41), "oak", .052)
    for x in (-73.84,-73.67):
        block("Service jamb threshold edge", (x,25.0,.55), (.14,7.81,.09), "sill", .021)


def span_across_service(cast):
    free = []
    for n in range(64):
        y = 21 + .125*n
        if all(not cast((-75.06,y,z),(-71.33,y,z))[0] for z in (1.55,3.12,5.2)):
            free.append(n)
    groups = []
    for n in free:
        if not groups or n != groups[-1][-1]+1:
            groups.append([n])
        else:
            groups[-1].append(n)
    return max((len(x)*.125 for x in groups), default=0)


def check(scene, before):
    cast = geometry_bvh(scene)
    door = span_across_service(cast)
    assert door >= 7 and door >= before+1, (before,door)
    arch_rays = 0
    for x in (-54,-51.8,-49.6):
        for z in (1.4,3.6,5.2):
            hit,_ = cast((x,9.95,z),(x,13.1,z))
            assert not hit, (x,z,hit)
            arch_rays+=1
    paths = {
        "garage to workshop":((-63.5,-10.5),(-62.5,24.5),(-73,-19,-48,26)),
        "workshop to mudroom arch":((-62.5,23.5),(-51.5,15.5),(-72,5,-46,28)),
        "garage to service jamb":((-63.5,-10.5),(-72.5,25.5),(-73,-19,-55,29)),
    }
    return {"service_clear_width_before_studs":before, "service_clear_width_after_studs":door,
            "mudroom_arch_rays":arch_rays, "path_radius_studs":1.45,
            "paths":{k:find_route(cast,*v,.5) for k,v in paths.items()}}


def renders(scene, cameras, out):
    scene.cycles.samples = 22
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1260
    scene.render.resolution_y = 735
    scene.render.resolution_percentage = 100
    for k,camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(out / (NAME+"_"+k+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    room = bpy.data.collections[ROOM]
    lighting = bpy.data.collections["Lighting and cameras"]
    before = span_across_service(geometry_bvh(scene))
    touched = anchored_objects(room)
    decor = collection(room, "V15 Workshop woodworking details")
    mats = {k:bpy.data.materials[n] for k,n in {
        "oak":"Walnut", "dark":"Ground dark shellac oak", "pine":"Storage pine",
        "sage":"Kitchen paneled sage", "blue":"Mudroom indigo wool", "paper":"Warm lamp linen",
        "steel":"Ground dark forged steel","sill":"Limestone trim",
    }.items()}
    mats["peg"] = color("V15 Deep openings in oak",(.082,.037,.016),.86)
    mats["russet"] = color("V15 Workshop red ochre",(.43,.09,.048),.65)
    detail_shop(decor,mats)
    fix_light(lighting)
    check_result=check(scene,before)
    print("WORKSHOP_CHECKS",json.dumps(check_result),flush=True)
    scene.name="Left Alone V15 | Workshop review"
    cameras={k:review_camera(lighting,"V15 Workshop "+k,pose) for k,pose in VIEWS.items()}
    scene.camera = cameras["workbench"]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / (NAME+".blend")))
    summary={"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"collection":ROOM,
             "furniture_transforms":touched,"checks":check_result,
             "geometry":save_export(scene,OUTPUT/(NAME+".glb"),("V13 Passage walls",))}
    (OUTPUT/(NAME+"_report.json")).write_text(json.dumps(summary,indent=2)+"\n")
    renders(scene,cameras,OUTPUT)
