"""Refine room 1.3, the ground-floor foyer of the assembled V16 house."""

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

from build_holiday_house_v12 import bounds, grid_solids, verify_rooms
from build_holiday_house_v13 import collection, find_route, geometry_bvh, review_camera, save_export
from build_holiday_house_v16_mudroom import check as check_mudroom
from holiday_house_geometry import STUD, box, color, ellipse, mesh, section

NAME = "left_alone_holiday_house_v17_foyer"
SOURCE = HERE / "left_alone_holiday_house_v16_mudroom.blend"
OUTPUT = HERE.parent / "exports"
ROOM = "03 Entrance hall"
DETAILS = "V17 Foyer finish and holiday centerpiece"
SOFFIT = "Boxed underside below projecting upper floor"
VIEWS = {
    "entrance": ((.15, -31.6, 7.2), (.15, 12, 5.9), 19.5),
    "centerpiece": ((11.0, -5.65, 6.5), (-5.1, 11, 5.45), 25),
    "stair": ((-24.0, -10.25, 6.85), (-19.9, 15.9, 8.5), 24),
}
PATHS = {
    "entry_to_west_stair": ((.5,-26.5),(-21.5,-2.5),(-28,-32,28,0)),
    "entry_to_east_stair": ((.5,-26.5),(21.5,-2.5),(-28,-32,28,0)),
    "entry_to_back_arch": ((.5,-26.5),(.5,23.5),(-16,-32,17,27)),
    "hall_to_lounge_front": ((19.5,-15.5),(34.5,-15.5),(16,-25,39,-10)),
    "hall_to_lounge_rear": ((27.5,1.5),(34.5,1.5),(25,-4,40,7)),
}


def add_joinery(group, materials):
    def detail(name, at, size, material="ivory", edge=.042):
        return box(group,"V17 " + name,at,size,materials[material],edge)

    # Stop the trim where the stair passages start at x = ±16.8.
    for z, depth, height in ((12.57,.13,.43),(12.89,.23,.22),(13.116,.35,.208)):
        detail("Foyer built-up crown", (0,15.51-depth*.22,z),(33.36,depth,height))
    for side in (-1,1):
        x = side*10.285
        detail("Foyer arch pilaster", (x,15.45,7.38),(.75,.24,8.58),"cream")
        detail("Foyer arch pilaster bead", (x,15.297,7.37),(.40,.096,8.14))
        detail("Foyer arch pilaster capital", (x,15.345,11.54),(1.01,.41,.25))
        detail("Foyer arch pilaster base transition", (x,15.34,3.12),(1.01,.38,.16))

    contour = ((-.34,9.58),(.34,9.58),(.56,10.39),(-.56,10.39))
    points = [(x,y,z) for y in (15.15,15.55) for x,z in contour]
    block = mesh(group,"V17 Foyer arch keystone",points,
                 [(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],
                 materials["ivory"])
    bevel = block.modifiers.new("Soft masonry edges","BEVEL")
    bevel.width, bevel.segments = .047*STUD, 2

    # Attached panels stay clear of the trim around the side openings.
    runs = (
        (-29.55,1,-24.9,-9.35),(-29.55,1,1.45,14.9),
        (29.55,-1,-25.25,-22),(29.55,-1,-11.72,-4.18),(29.55,-1,6.24,14.0),
    )
    for x, inward, lo, hi in runs:
        mid, length = (hi+lo)/2, hi-lo
        detail("Foyer side wainscot field",(x+inward*.044,mid,1.75),(.13,length,2.5),"cream")
        for z, depth, h in ((.76,.23,.51),(2.9,.22,.20),(3.045,.28,.105)):
            detail("Foyer side wall rail",(x+inward*.086,mid,z),(depth,length,h))
        count = round(length/3.4)
        for index in range(count):
            pitch = length/count
            detail("Foyer recessed panel trim",(x+inward*.125,lo+(index+.5)*pitch,1.86),
                   (.13,pitch-.49,1.53))

    for x in (-25.42,-16.98,16.98,25.42):
        detail("Lower newel stepped plinth",(x,.62,.76),(.85,.85,.32))
        detail("Lower newel plinth cap",(x,.62,1.00),(.74,.74,.15))
        detail("Lower newel walnut collar",(x,.62,3.26),(.68,.68,.12),"oak",.026)

    for side in (-1,1):
        x = side*15.51
        ellipse(group,"V17 Foyer glazed bud vase",(x,13.96,3.32),(.21,.21,.27),
                materials["glaze"],16)
        ellipse(group,"V17 Foyer bud vase neck",(x,13.96,3.57),(.104,.104,.10),
                materials["glaze"],12)
        for dx, dy, height in ((.15,.04,4.07),(-.13,.075,3.98),(.035,-.09,3.92)):
            section(group,"V17 Foyer winter stem",(x,13.96,3.62),
                    (x+side*dx,13.96+dy,height),.032,materials["leaf"],.006)


def fix_chandelier(scene, hall, group, materials):
    x,y = .25,11.9
    cast = geometry_bvh(scene)
    old_name, old_point = cast((x,y,12.48),(x,y,13.38))
    assert old_name == "Fitted first-floor ceiling", old_name
    ceiling = old_point.z
    canopy = hall.objects["V8 Foyer ceiling canopy"]
    offset = ceiling - 12.398
    canopy.location.z += offset*STUD
    section(group,"V17 Chandelier extended brass suspension",(x,y,12.205),(x,y,ceiling-.17),
            .161,materials["brass"],.021)
    ellipse(group,"V17 Foyer plaster ceiling rose",(x,y,ceiling-.027),
            (1.32,1.26,.081),materials["ivory"],32)
    ellipse(group,"V17 Foyer ceiling rose molding",(x,y,ceiling-.059),
            (.905,.874,.088),materials["cream"],32)
    return round(offset,3)


def replace_centerpiece(hall, group, materials):
    old_flowers = [obj for obj in hall.objects if obj.name.startswith("V8 Poinsettia")]
    assert old_flowers
    bpy.data.batch_remove(ids=old_flowers)
    centers = ((-.56,5.97,4.58),(.76,5.59,4.63), (1.22,6.57,4.69),
               (.19,7.04,4.58),(.49,6.45,5.075))
    for index, at in enumerate(centers):
        cx,cy,cz = at
        section(group,"V17 Poinsettia stem",(.42,6.25,3.865),at,.062,materials["leaf"],.012)
        for layer, leaf_count, length, material in (
            (0,6,.78,"leaf"), (1,7,.64,"scarlet"), (2,5,.40,"red")
        ):
            points, faces = [], []
            for i in range(leaf_count):
                a = math.tau*i/leaf_count + index*.68 + layer*.43
                reach = length*(.88 + .17*math.sin(i*2.3+index))
                # A short midrib warps each pointed leaf across two planes.
                local = ((.025,0,0),(.48,-.255,.044),(.79,-.132,.018),(1,0,-.085),
                         (.77,.137,.011),(.44,.244,.036),(.5,0,.14))
                start = len(points)
                for u,v,w in local:
                    points.append((cx + reach*(u*math.cos(a)-v*math.sin(a)),
                                   cy + reach*(u*math.sin(a)+v*math.cos(a)),
                                   cz + w + (layer-1)*.12 -.24*u*(layer==0)))
                faces += [(start+6,start+j,start+(j+1)%6) for j in range(6)]
            obj = mesh(group,"V17 Poinsettia bracts and leaves",points,faces,materials[material])
            solidify = obj.modifiers.new("Leaf thickness","SOLIDIFY")
            solidify.thickness = .009*STUD
        for dx,dy in ((0,0),(.071,.043),(-.064,.035),(.027,-.068)):
            ellipse(group,"V17 Poinsettia gold flower center",(cx+dx,cy+dy,cz+.211),
                    (.042,.042,.049),materials["pollen"],8)
    return len(old_flowers)


def set_lighting(lights):
    for name in ("Left hall lamp","Right hall lamp"):
        light = lights.objects[name].data
        light.energy, light.color = 82, (1,.79,.55)
    chandelier = lights.objects["Hall chandelier"].data
    chandelier.energy, chandelier.color = 427, (1,.81,.61)
    for side, label in ((-1,"west"),(1,"east")):
        source = Vector((side*12.8,-15.2,12.38))*STUD
        target = Vector((side*17.9,4.4,1.6))*STUD
        bulb = bpy.data.lights.new("V17 Foyer soft bounce " + label,"AREA")
        bulb.energy, bulb.color, bulb.size = 150, (1,.89,.77), 7.6*STUD
        fixture = bpy.data.objects.new(bulb.name,bulb)
        lights.objects.link(fixture)
        fixture.location = source
        fixture.rotation_euler = (target-source).to_track_quat("-Z","Y").to_euler()


def clear_upper_stair_soffits():
    junctions = bpy.data.collections["Facade and wall junctions"]
    soffits = sorted((obj for obj in junctions.objects if obj.name.startswith(SOFFIT)),
                     key=lambda obj: bounds(obj)[0])
    assert len(soffits) == 2
    # Match the two existing shafts up to the start of the finished deck.
    for old, (lo,hi) in zip(soffits, ((-52.58,-43.42),(49.52,58.68))):
        name = old.name
        x0,y0,z0,x1,y1,z1 = bounds(old)
        replacement = grid_solids(junctions,"V17 temporary soffit",((x0,y0,x1,y1),),
                                  ((lo,27.74,hi,36.30),),z0,z1,old.data.materials[0])
        data = replacement.data
        uv = data.uv_layers.new(name="Surface UV")
        for face in data.polygons:
            dominant = max(range(3),key=lambda axis: abs(face.normal[axis]))
            axes = [axis for axis in range(3) if axis != dominant]
            for index in face.loop_indices:
                p = data.vertices[data.loops[index].vertex_index].co / STUD
                uv.data[index].uv = (p[axes[0]]/8.5,p[axes[1]]/3.9)
        bpy.data.objects.remove(old,do_unlink=True)
        replacement.name = name
        data.name = name + " with V17 stair opening"


def check(scene, allow_existing_soffit=False):
    cast = geometry_bvh(scene)
    routes = {name:find_route(cast,*coordinates,.5) for name,coordinates in PATHS.items()}
    stairs = 0
    blocked = []
    for start,end in ((-21.2,-48.0),(21.2,54.1)):
        traces = []
        for i in range(15):
            y = .62 + (20.55-.62)*(i+.5)/15
            top = .5 + 9.45*(i+1)/15 + .054
            traces.append((start,y,top,"Garnet runner on stair tread"))
        for n in range(5):
            traces.append((start+(end-start)*n/4,24.0,9.95,"Lateral stair crossover"))
        for i in range(7):
            y = 27.74 + (36.3-27.74)*(i+.5)/7
            top = 9.95 + 4.05*(i+1)/7 + .058
            traces.append((end,y,top,"Side indoor flight garnet tread runner"))
        for x,y,top,prefix in traces:
            for lateral in (-1.45,0,1.45):
                # On the crossover sample depth instead of along its length.
                a,b = (x,y+lateral) if prefix.startswith("Lateral") else (x+lateral,y)
                hit,point = cast((a,b,top+5.25),(a,b,top-.20))
                if allow_existing_soffit and hit.startswith(SOFFIT):
                    blocked.append(tuple(round(value,3) for value in (a,b,top)))
                    continue
                assert hit.startswith(prefix) and abs(point.z-top)<.11, (a,b,top,hit,point)
                stairs += 1
    return {"stairs_and_crossovers":stairs,"paths_studs":routes,
            "assembly":verify_rooms(scene),"mudroom":check_mudroom(cast),"blocked":blocked}


def render_views(scene,cameras):
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = min(scene.cycles.max_bounces,8)
    scene.render.resolution_percentage = 100
    for label,camera in cameras.items():
        scene.camera = camera
        main = label == "entrance"
        scene.cycles.samples = 14 if main else 10
        scene.render.resolution_x,scene.render.resolution_y = (1120,700) if main else (900,560)
        scene.render.filepath = str(OUTPUT/(NAME+"_"+label+".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    hall = bpy.data.collections[ROOM]
    lights = bpy.data.collections["Lighting and cameras"]
    before = check(scene,allow_existing_soffit=True)
    assert before["blocked"], "Expected the V16 rear soffit obstruction"
    print("FOYER_BASELINE",json.dumps(before),flush=True)
    details = collection(hall,DETAILS)
    materials = {key:bpy.data.materials[name] for key,name in {
        "ivory":"Ivory painted wood","cream":"Foyer warm ivory paint",
        "oak":"Walnut","brass":"Aged brass","glaze":"V16 Mudroom pine green glaze",
    }.items()}
    materials.update({
        "leaf":color("V17 Poinsettia dark leaf",(.044,.117,.027),.70),
        "scarlet":color("V17 Poinsettia garnet bract",(.36,.028,.025),.67),
        "red":color("V17 Poinsettia crimson bract",(.48,.035,.024),.71),
        "pollen":color("V17 Poinsettia golden center",(.73,.42,.10),.78),
    })
    add_joinery(details,materials)
    offset = fix_chandelier(scene,hall,details,materials)
    flowers = replace_centerpiece(hall,details,materials)
    clear_upper_stair_soffits()
    set_lighting(lights)
    after = check(scene)
    assert all(after[k] == before[k] for k in ("paths_studs","assembly","mudroom")), (before,after)
    assert after["stairs_and_crossovers"] == before["stairs_and_crossovers"] + len(before["blocked"])
    print("FOYER_CHECKS",json.dumps(after),flush=True)
    scene.name = "Left Alone V17 | Entrance hall review"
    cameras = {key:review_camera(lights,"V17 Foyer "+key,pose) for key,pose in VIEWS.items()}
    scene.camera = cameras["entrance"]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(NAME+".blend")))
    report = {"source":SOURCE.name,"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              "collection":ROOM,"detail_objects":len(details.objects),
              "canopy_raise_studs":offset,"replaced_flower_meshes":flowers,
              "before":before,"after":after,
              "geometry":save_export(scene,OUTPUT/(NAME+".glb"),("V13 Passage walls",))}
    (OUTPUT/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")
    render_views(scene,cameras)
