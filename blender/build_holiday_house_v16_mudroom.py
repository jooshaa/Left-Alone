"""Refine the entry mudroom in a copy of the V15 three-floor house."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_holiday_house_v13 import collection, find_route, geometry_bvh, review_camera, save_export
from holiday_house_geometry import STUD, box, color, ellipse, section

NAME = "left_alone_holiday_house_v16_mudroom"
SOURCE = HERE / "left_alone_holiday_house_v15_workshop.blend"
OUTPUT = HERE.parent / "exports"
ROOM = "02 Mudroom"
DETAILS = "V16 Mudroom fitted joinery and accessories"
COAT_CENTERS = (-43.407, -41.755, -40.103, -38.452)
VIEWS = {
    "entry": ((-39.8, -11.8, 6.4), (-40.9, 22.7, 5.0), 24),
    "coat_niche": ((-41.9, 11.3, 6.0), (-40.8, 24.9, 4.4), 22),
    "hall_arch": ((-23.2, -4.12, 5.95), (-40.4, -1.3, 4.85), 23),
}
PATHS = {
    "garage_to_mudroom": ((-65.5, -9.5), (-40.5, -5.5), (-73, -23, -31, 26)),
    "mudroom_to_hall": ((-38.5, -4.5), (-25.5, -4.5), (-43, -11, -22, 5)),
    "mudroom_to_kitchen": ((-40.5, 11.5), (-33.5, 32.5), (-49, 8, -25, 37)),
}


def add_details(room, group):
    materials = {key:bpy.data.materials[name] for key,name in {
        "oak": "Walnut", "dark": "Ground dark shellac oak",
        "cream": "Foyer warm ivory paint", "trim": "Ivory painted wood",
        "pine": "Storage pine", "brass": "Aged brass", "linen": "Warm lamp linen",
        "blue": "Mudroom indigo wool", "red": "Ground cranberry wool",
        "sage": "Kitchen paneled sage",
    }.items()}
    materials["rattan"] = color("V16 Mudroom honey wicker", (.365, .196, .083), .81)
    materials["scarlet"] = color("V16 Mudroom scarlet wool", (.395, .048, .033), .89)
    materials["ceramic"] = color("V16 Mudroom pine green glaze", (.062, .147, .111), .27)
    materials["glass"] = color("V16 Mudroom antique mirror", (.53, .56, .57), .19)
    materials["glass"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = .92

    def part(name, point, size, material, edge=.042, angle=0):
        return box(group, "V16 " + name, point, size, materials[material], edge, angle)

    # Panels follow the existing inner wall faces and stop before arch trim.
    runs = (
        (-45.05, 1, -20.25, 10.35),
        (-30.45, -1, -25.55, -9.36),
        (-30.45, -1, 1.44, 16.28),
        (-30.45, -1, 19.12, 21.18),
    )
    for x, inward, lo, hi in runs:
        center = (lo + hi) / 2
        span = hi - lo
        part("Mudroom wainscot field", (x + inward*.045, center, 1.75),
             (.14, span, 2.50), "cream", .022)
        for z, thickness, height in ((.75, .21, .50), (2.88, .22, .20), (3.025, .285, .12)):
            part("Mudroom continuous molding", (x + inward*.08, center, z),
                 (thickness, span, height), "trim")
        panels = max(1, round(span/3.25))
        pitch = span / panels
        for index in range(panels):
            middle = lo + (index + .5) * pitch
            width = pitch - .53
            part("Mudroom raised inset", (x + inward*.127, middle, 1.865),
                 (.11, width, 1.53), "trim", .057)

    # Joinery stays inside the existing coat-niche and bench footprints.
    part("Oak niche header", (-40.9, 27.52, 6.91), (7.79, .38, .36), "oak", .081)
    part("Oak niche shelf", (-40.9, 26.76, 6.13), (7.55, 1.57, .26), "oak", .068)
    part("Oak shelf beaded lip", (-40.9, 25.94, 6.12), (7.57, .13, .28), "dark")
    for x in (-44.36, -37.44):
        part("Oak shelf corbel back", (x, 27.14, 5.87), (.30, .22, .47), "dark")
        section(group, "V16 Shelf sloped oak brace", (x,27.16,5.65), (x,26.36,6.01),
                .22, materials["oak"], .045)
    part("Bench front molded apron", (-40.9, 24.04, 1.523), (6.40, .23, .19), "dark")
    part("Bench slim lower shelf", (-40.9, 25.19, .79), (5.57, 1.90, .16), "oak")

    for x, inside, cloth in ((-42.36, 25.11, "blue"), (-39.45, 25.25, "linen")):
        part("Wicker basket body", (x, inside, 1.117), (1.63, 1.13, .48), "rattan", .12)
        part("Wicker basket rim", (x, inside, 1.362), (1.62, 1.15, .108), "pine", .053)
        for n in range(3):
            part("Basket horizontal weave", (x, inside-.564, .97+n*.122),
                 (1.51, .049, .048), "pine", .013)
        part("Basket folded gloves", (x+.13, inside+.02, 1.434), (.88, .47, .075), cloth)
    for x, y, count, cloth in ((-43.22,26.62,3,"linen"), (-41.92,26.76,2,"sage"),
                               (-39.45,26.51,2,"red")):
        for layer in range(count):
            part("Folded wool on the coat shelf", (x+layer*.022,y,6.332+layer*.105),
                 (1.12-layer*.075,.71,.132), cloth, .073, angle=.062*layer)
    ellipse(group, "V16 Knitted hat", (-38.16,26.63,6.46), (.49,.36,.225), materials["blue"], 16)
    ellipse(group, "V16 Knitted hat pompom", (-38.16,26.65,6.695), (.13,.13,.133), materials["blue"], 12)

    fabrics = ("blue", "sage", "red", "scarlet")
    for obj in room.objects:
        if obj.name.startswith(("V8 Mudroom wool coat body", "V8 Mudroom wool coat sleeve")):
            x = sum((obj.matrix_world @ Vector(corner)).x for corner in obj.bound_box) / (8*STUD)
            index = min(range(len(COAT_CENTERS)), key=lambda i: abs(COAT_CENTERS[i]-x))
            obj.data.materials[0] = materials[fabrics[index]]
    for x, fabric in zip(COAT_CENTERS, fabrics):
        section(group, "V16 Coat welt seam", (x+.24,26.37,3.37), (x+.34,26.37,3.59),
                .051, materials[fabric], .01)
    part("Brass key tray", (-34.49, 17.38, 3.50), (.73, .39, .08), "brass", .035)
    ellipse(group, "V16 Glazed sideboard vase", (-32.35,17.89,3.725),
            (.19,.19,.265), materials["ceramic"], 16)
    ellipse(group, "V16 Glazed vase neck", (-32.35,17.89,3.986),
            (.115,.115,.101), materials["ceramic"], 16)
    for dx,dy,z in ((-.12,.03,4.43),(.10,.04,4.39),(.03,-.08,4.28)):
        section(group, "V16 Winter sprig", (-32.35,17.89,3.99), (-32.35+dx,17.89+dy,z),
                .033, materials["sage"], .007)

    # The oval mirror projects only a few inches from the wall by the lamp.
    for x, ry, rz, depth, material in (
        (-30.42, 1.10, 1.53, .103, "dark"),
        (-30.50, .993, 1.407, .073, "brass"),
        (-30.556, .93, 1.323, .060, "glass"),
    ):
        ellipse(group, "V16 Oval wall mirror " + material, (x,17.91,5.92),
                (depth,ry,rz), materials[material], 40)


def adjust_lighting(lighting):
    niche = lighting.objects["Coat niche light"].data
    niche.energy = 148
    niche.color = (1, .82, .66)
    lighting.objects["Mudroom lamp"].data.energy = 82
    bulb = bpy.data.lights.new("V16 Mudroom ceiling bounce", "AREA")
    bulb.energy, bulb.color, bulb.size = 245, (1, .88, .76), 8.4 * STUD
    light = bpy.data.objects.new(bulb.name, bulb)
    lighting.objects.link(light)
    light.location = Vector((-39.5, 6.15, 11.75)) * STUD
    light.rotation_euler = (Vector((-39, 11, 1)) * STUD - light.location).to_track_quat("-Z", "Y").to_euler()


def check(cast):
    openings = {
        "garage_arch": [((x,9.95,z),(x,13.1,z))
                        for x in (-54,-51.8,-49.6) for z in (1.4,3.6,5.2)],
        "hall_arch": [((-31.15,y,z),(-28.85,y,z))
                      for y in (-6.37,-3.97,-1.6) for z in (1.4,3.6,5.2)],
        "kitchen_arch": [((x,20.95,z),(x,23.15,z))
                         for x in (-43.75,-40.9,-38.05) for z in (1.4,3.6,5.2)],
    }
    for name,rays in openings.items():
        for a,b in rays:
            hit,_ = cast(a,b)
            assert not hit, (name,a,b,hit)
    return {
        "arch_samples": {name:len(rays) for name,rays in openings.items()},
        "path_radius_studs": 1.45,
        "paths_studs": {name:find_route(cast,*args,.5) for name,args in PATHS.items()},
    }


def render_views(scene, cameras):
    scene.cycles.samples = 22
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1260, 780
    scene.render.resolution_percentage = 100
    for label,camera in cameras.items():
        scene.camera = camera
        scene.render.filepath = str(OUTPUT/(NAME+"_"+label+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    room = bpy.data.collections[ROOM]
    lighting = bpy.data.collections["Lighting and cameras"]
    before = check(geometry_bvh(scene))
    details = collection(room,DETAILS)
    add_details(room,details)
    adjust_lighting(lighting)
    after = check(geometry_bvh(scene))
    assert before == after, (before,after)
    print("MUDROOM_CHECKS",json.dumps(after),flush=True)
    scene.name = "Left Alone V16 | Mudroom review"
    cameras = {label:review_camera(lighting,"V16 Mudroom "+label,pose) for label,pose in VIEWS.items()}
    scene.camera = cameras["entry"]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(NAME+".blend")))
    report = {
        "source": SOURCE.name,
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "collection": ROOM,
        "detail_objects": len(details.objects),
        "before": before,
        "after": after,
        "geometry": save_export(scene,OUTPUT/(NAME+".glb"),("V13 Passage walls",)),
    }
    (OUTPUT/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")
    render_views(scene,cameras)
