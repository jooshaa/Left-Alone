"""Finish the ground-floor kitchen in a copy of the assembled V17 house."""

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
from build_holiday_house_v17_foyer import check as check_foyer
from holiday_house_geometry import CUBE, FACES, STUD, box, color, ellipse, mesh, section

NAME = "left_alone_holiday_house_v18_kitchen"
SOURCE = HERE / "left_alone_holiday_house_v17_foyer.blend"
OUTPUT = HERE.parent / "exports"
ROOM = "04 Kitchen"
DETAILS = "V18 Kitchen fitted finishes and counter accessories"
OLD_FITTINGS = (
    "V8 Kitchen tap neck", "V8 Kitchen tap spout", "Rear stone splash course",
    "V8 Kitchen return backsplash", "V8 Sage side base cabinets raised oak panel.001",
    "V8 Sage side base cabinets brass knob.001",
)
PENDANT_ROSE = "V8 Kitchen centered island pendant brass ceiling rose"
VIEWS = {
    "island": ((-12.60,27.30,7.45),(-22.35,49.3,5.44),18.75),
    "sink": ((-33.25,46.7,6.85),(-22.5,54.7,5.50),27),
    "range": ((-28.7,41.64,6.7),(-38.55,47.6,4.47),23),
}
PATHS = {
    "west_side_of_island": ((-33.5,32.5),(-29.5,49.5),(-39,29,-26,52)),
    "behind_island": ((-29.5,49.5),(-12.5,49.5),(-34,47,-10,52)),
    "east_side_of_island": ((-12.5,49.5),(-3.5,38.5),(-15,35,3,51)),
    "stool_approach": ((-29.5,38.5),(-12.5,38.5),(-32,33,-10,40)),
    "kitchen_to_hall": ((-29.5,36.5),(.5,24.5),(-38,20,6,42)),
    "rear_door_approach": ((-12.5,49.5),(.5,54.5),(-15,46,4,56)),
}


def fittings(group, materials):
    def part(name, at, size, material, edge=.042, angle=0):
        return box(group,"V18 " + name,at,size,materials[material],edge,angle)

    # Carry the L-shaped counter into the back corner, above its own support.
    part("Corner sage cabinet extension",(-38.72,54.57,2.15),(2.56,1.37,3.30),"sage")
    part("Corner matching stone worktop",(-38.727,54.7375,3.99),(2.614,1.405,.24),"stone",.021)

    def tiled(panel, side, lo, hi, low, high):
        # Set the front plane separately for each wall and back it to plaster.
        length,z_mid = hi-lo,(low+high)/2
        center = (lo+hi)/2
        if side == "rear":
            base_at,base_size = (center,55.905,z_mid),(length,1.200,high-low)
        else:
            base_at,base_size = (-40.49,center,z_mid),(1.061,length,high-low)
        part(panel + " backing",base_at,base_size,"grout",0)
        cols,rows = max(1,round(length/1.03)),max(1,round((high-low)/.53))
        step,rise = length/cols,(high-low)/rows
        for tone in range(3):
            verts,faces = [],[]
            for row in range(rows):
                for col in range(cols):
                    if (2*col+4*row+col//5)%9//3 != tone:
                        continue
                    h = lo + step*(col+.5)
                    z = low + rise*(row+.5)
                    if side == "rear":
                        at,dims = (h,55.279,z),(step-.030,.085,rise-.027)
                    else:
                        at,dims = (-39.938,h,z),(.080,step-.030,rise-.027)
                    offset = len(verts)
                    verts.extend(tuple(a + sign*d*.5 for a,d,sign in zip(at,dims,corner)) for corner in CUBE)
                    faces.extend(tuple(i+offset for i in face) for face in FACES)
            if faces:
                mesh(group,"V18 " + panel + " glazed tile",verts,faces,materials[f"tile{tone}"])

    tiled("Rear low backsplash","rear",-40.03,-11.70,4.105,5.080)
    tiled("Rear west backsplash","rear",-40.03,-29.43,5.080,6.485)
    tiled("Below spice shelf","rear",-29.43,-25.93,5.080,5.460)
    tiled("Rear east backsplash","rear",-17.27,-11.70,5.080,6.485)
    tiled("Cooktop backsplash","left",43.55,55.24,4.054,6.301)

    for x,y,length in ((-33.32,55.54,6.15),(-14.79,55.54,5.69)):
        part("Walnut under-cabinet light rail",(x,y,6.475),(length,.31,.14),"oak",.027)
        part("Frosted lamp diffuser",(x,y,6.394),(length-.38,.13,.043),"lamp",.012)
    for y in (46.57,51.75):
        part("Range under-cabinet light rail",(-39.69,y,6.265),(.30,4.50,.13),"oak",.028)
        part("Range lamp diffuser",(-39.69,y,6.190),(.146,4.04,.041),"lamp",.009)

    # Narrow spice shelf fits the gap left of the existing window jamb.
    part("Spice shelf wood backing",(-27.68,56.28,7.38),(3.36,.16,3.81),"pine")
    for x in (-29.25,-26.11):
        part("Spice shelf cut side", (x,55.78,7.38),(.19,1.08,3.83),"oak")
    part("Spice shelf crown",(-27.68,55.76,9.29),(3.48,1.17,.22),"oak",.065)
    for row,z in enumerate((5.65,6.94,8.22)):
        part("Spice shelf board",(-27.68,55.77,z),(3.17,1.07,.15),"oak")
        for col,d in enumerate((.53,.43,.57,.40)):
            x = -28.74 + .70*col + .055*(row%2)
            y = 55.66 + .08*(col%2)
            h = .52 + .11*((row+col)%3)
            material = ("pot","sage","porcelain")[(row+col)%3]
            part("Glazed kitchen spice jar",(x,y,z+.075+h/2),(d,.49,h),material,.085)
            ellipse(group,"V18 Spice jar lid",(x,y,z+h+.087),(d*.47,.229,.074),materials["copper"],10)
            part("Spice jar cream label",(x,y-.248,z+h*.54),(.20,.025,.22),"porcelain",.013)

    # The range face replaces a cupboard panel directly under the existing hob.
    x,y = -36.991,47.49
    part("Enamel oven housing",(x,y,2.18),(.28,3.53,3.03),"iron",.101)
    part("Oven upper control fascia",(x+.127,y,3.29),(.10,3.25,.49),"steel",.049)
    part("Oven recessed glass pane",(x+.133,y,1.84),(.11,2.89,1.76),"glass",.087)
    for dy in (-1.15,-.38,.38,1.15):
        ellipse(group,"V18 Oven control knob",(x+.227,y+dy,3.27),(.106,.124,.124),materials["iron"],12)
    for dy in (-1.18,1.18):
        part("Oven handle stand-off",(x+.227,y+dy,2.67),(.22,.137,.137),"steel")
    section(group,"V18 Brushed oven handle",(x+.312,y-1.27,2.67),(x+.312,y+1.27,2.67),
            .124,materials["steel"],.028)
    for bx in (-38.982,-38.072):
        for by in (45.67,47.64):
            for k in range(4):
                angle = math.pi*.5*k
                part("Cast iron burner pan support",
                     (bx+.316*math.cos(angle),by+.316*math.sin(angle),4.275),
                     (.244,.089,.109),"iron",.024,angle)

    part("Stove-side oiled cutting board",(-38.54,50.84,4.117),(1.57,1.73,.13),"pine",.09,.16)
    part("Island closed recipe notebook",(-17.45,43.86,4.45),(1.42,.94,.107),"pot",.048,-.16)
    part("Island folded kitchen linen",(-23.12,46.34,4.474),(1.42,.99,.154),"porcelain",.088,.15)
    for n in range(2):
        part("Waxed linen stripe",(-23.14,46.23+n*.17,4.553),(1.25,.051,.012),"sage",.004,.15)

    for a in range(8):
        theta = a*math.tau/8
        x = -20.5+.519*math.cos(theta)
        y = 45+.552*math.sin(theta)
        z = 5.12 if a%2==0 else 5.24
        section(group,"V18 Apple stem",(x,y,z-.065),(x+.04,y+.024,z+.076),
                .043,materials["oak"],.007)
    return part


def add_sink(group, materials, part):
    # Line the original opening without moving the stone or the cabinet bodies.
    rim = ((-23.30,52.56),(-19.90,52.56),(-19.90,54.66),(-23.30,54.66))
    lip = ((-23.16,52.71),(-20.04,52.71),(-20.04,54.51),(-23.16,54.51))
    foot = ((-23.03,52.81),(-20.17,52.81),(-20.17,54.41),(-23.03,54.41))
    coords = [(*xy,z) for perimeter,z in ((rim,4.137),(lip,4.127),(foot,3.833)) for xy in perimeter]
    faces = [(4*j+i,4*j+(i+1)%4,4*(j+1)+(i+1)%4,4*(j+1)+i) for j in (0,1) for i in range(4)]
    collar = mesh(group,"V18 Brushed sink rim and bowl lining",coords,faces,materials["steel"])
    body = collar.modifiers.new("Folded sink sheet","SOLIDIFY")
    body.thickness = .022*STUD
    ellipse(group,"V18 Strainer rim",(-21.60,53.61,3.865),(.245,.245,.025),materials["iron"],20)
    for i in range(6):
        a = i*math.tau/6
        ellipse(group,"V18 Strainer steel opening",(-21.6+.120*math.cos(a),53.61+.120*math.sin(a),3.892),
                (.025,.025,.013),materials["steel"],8)

    x,y,r = -21.6,54.97,.465
    ellipse(group,"V18 Brass tap base",(x,y,4.144),(.205,.205,.063),materials["brass"],18)
    path = [(x,y,4.13),(x,y,4.78)]
    path += [(x,y-r+r*math.cos(i*math.pi/14),4.78+r*math.sin(i*math.pi/14)) for i in range(1,15)]
    path.append((x,y-2*r,4.63))
    vertices,faces = [],[]
    sides = 12
    for i,at in enumerate(path):
        slope = (Vector(path[min(i+1,len(path)-1)])-Vector(path[max(0,i-1)])).normalized()
        normal = slope.cross(Vector((1,0,0)))
        vertices.extend(Vector(at)+.07*(math.cos(k*math.tau/sides)*Vector((1,0,0))
                                        + math.sin(k*math.tau/sides)*normal) for k in range(sides))
        if i:
            faces.extend(((i-1)*sides+k,(i-1)*sides+(k+1)%sides,
                          i*sides+(k+1)%sides,i*sides+k) for k in range(sides))
    faces += [tuple(range(sides))[::-1],tuple(range(len(vertices)-sides,len(vertices)))]
    neck = mesh(group,"V18 Swept brass faucet",vertices,faces,materials["brass"])
    for face in neck.data.polygons:
        face.use_smooth = len(face.vertices)==4
    part("Brass faucet lever",(x+.157,y,4.51),(.34,.087,.080),"brass",.025)


def lighting(scene,room,details,lights,materials):
    cast = geometry_bvh(scene)
    x,y = -20.5,45.0
    surface,point = cast((x,y,13.0),(x,y,13.4))
    assert surface == "Fitted first-floor ceiling", surface
    delta = point.z-12.94
    room.objects[PENDANT_ROSE].location.z += delta*STUD
    section(details,"V18 Cabinet island pendant brass extension",(x,y,12.68),
            (x,y,point.z-.11),.15,materials["brass"],.018)
    for name,power,tone in (
        ("Kitchen island pendant",285,(1,.84,.66)),
        ("Kitchen sink downlight",105,(1,.91,.78)),
        ("Kitchen return downlight",145,(1,.82,.62)),
    ):
        lamp = lights.objects[name].data
        lamp.energy,lamp.color = power,tone
    for name,at,target,power,tone,width in (
        ("Window winter fill",(-21.6,56.25,8.2),(-21.35,45.2,4.55),135,(.64,.77,1),5.25),
        ("Rear under-cabinet bounce",(-33.4,55.48,6.12),(-33.27,53.97,4.14),29,(1,.86,.67),3.6),
        ("Return under-cabinet bounce",(-39.56,47,5.99),(-38.0,47.4,4.16),36,(1,.86,.67),3.15),
        ("Island soft ceiling fill",(-15.4,40.5,12.08),(-23.9,46,4.2),112,(1,.92,.80),7.6),
    ):
        bulb = bpy.data.lights.new("V18 Kitchen "+name,"AREA")
        bulb.energy,bulb.color,bulb.size = power,tone,width*STUD
        fixture = bpy.data.objects.new(bulb.name,bulb)
        lights.objects.link(fixture)
        fixture.location = Vector(at)*STUD
        fixture.rotation_euler = (Vector(target)-Vector(at)).to_track_quat("-Z","Y").to_euler()
    return round(delta,3)


def verify_kitchen(scene):
    cast = geometry_bvh(scene)
    return {name:find_route(cast,*points,.5) for name,points in PATHS.items()}


def render_views(scene,cameras):
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = min(scene.cycles.max_bounces,8)
    scene.render.resolution_percentage = 100
    for label,camera in cameras.items():
        scene.camera = camera
        main = label=="island"
        scene.cycles.samples = 13 if main else 9
        scene.render.resolution_x,scene.render.resolution_y = (1120,700) if main else (900,560)
        scene.render.filepath = str(OUTPUT/(NAME+"_"+label+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    room = bpy.data.collections[ROOM]
    lights = bpy.data.collections["Lighting and cameras"]
    before = verify_kitchen(scene)
    old_foyer = check_foyer(scene)
    print("KITCHEN_BASELINE",json.dumps(before),flush=True)
    details = collection(room,DETAILS)
    materials = {key:bpy.data.materials[name] for key,name in {
        "sage":"Kitchen paneled sage","oak":"Walnut","pine":"Storage pine",
        "stone":"Limestone trim","steel":"Warm brushed nickel","brass":"Aged brass",
        "copper":"Brushed kitchen copper","porcelain":"Glazed cream stoneware",
        "iron":"Blackened cast iron hob","lamp":"Warm holiday lights",
    }.items()}
    for key,name,rgb,roughness in (
        ("grout","Kitchen warm grout",(.55,.48,.36),.83),
        ("tile0","Kitchen ivory glazed tile",(.71,.63,.47),.33),
        ("tile1","Kitchen pearl glazed tile",(.75,.68,.52),.31),
        ("tile2","Kitchen oat glazed tile",(.68,.59,.43),.34),
        ("pot","Kitchen warm red ceramic",(.28,.073,.046),.31),
        ("glass","Kitchen black enamel glass",(.026,.034,.033),.21),
    ):
        materials[key] = color("V18 "+name,rgb,roughness)
    bpy.data.batch_remove(ids=[room.objects[name] for name in OLD_FITTINGS])
    part = fittings(details,materials)
    add_sink(details,materials,part)
    offset = lighting(scene,room,details,lights,materials)
    after = verify_kitchen(scene)
    assert after==before, (before,after)
    foyer = check_foyer(scene)
    assert foyer==old_foyer, (old_foyer,foyer)
    print("KITCHEN_CHECKS",json.dumps(after),flush=True)
    scene.name = "Left Alone V18 | Kitchen review"
    cameras = {key:review_camera(lights,"V18 Kitchen "+key,pose) for key,pose in VIEWS.items()}
    scene.camera = cameras["island"]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(NAME+".blend")))
    report = {"source":SOURCE.name,"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              "collection":ROOM,"detail_objects":len(details.objects),"replaced":list(OLD_FITTINGS),
              "pendant_canopy_raise_studs":offset,"sampled_route_radius_studs":1.45,
              "route_before_studs":before,"route_after_studs":after,"protected_foyer_checks":foyer,
              "geometry":save_export(scene,OUTPUT/(NAME+".glb"),("V13 Passage walls",))}
    (OUTPUT/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")
    render_views(scene,cameras)
