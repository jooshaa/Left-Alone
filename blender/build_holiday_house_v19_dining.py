"""Finish the dining room and its thresholds in the assembled V18 house."""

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

from build_holiday_house_v12 import bounds
from build_holiday_house_v13 import collection, find_route, geometry_bvh, review_camera, save_export
from build_holiday_house_v17_foyer import check as check_foyer
from build_holiday_house_v18_kitchen import verify_kitchen
from holiday_house_geometry import STUD, box, color, ellipse, mesh, section

NAME = "left_alone_holiday_house_v19_dining"
SOURCE = HERE / "left_alone_holiday_house_v18_kitchen.blend"
OUTPUT = HERE.parent / "exports"
ROOM = "05 Dining"
DETAILS = "V19 Dining joinery and holiday table"
DOOR_TRIM = "V19 French door leaf stiles"
FLOOR = "Tongue and groove main floor.002"
RUG = "V8 Dining room woven border"
OLD_BOUQUET = ("V8 Dining bouquet stem","V8 Dining small red bouquet")
VIEWS = {
    "dining": ((12.75,32.4,7.48),(32.2,51.35,5.72),20.1),
    "table": ((44.2,38.0,6.6),(31.8,47.2,4.15),24),
    "garden_doors": ((-5.5,43.1,6.62),(3.0,56.4,5.22),19.0),
}
WALKS = {
    "from_kitchen": ((-.5,38.5),(20.5,38.5),(-6,34,24,43)),
    "front_of_table": ((20.5,38.5),(43.5,38.5),(18,34,47,43)),
    "behind_table": ((23.5,53.5),(40.5,53.5),(19,50,45,56)),
    "towards_garden": ((20.5,38.5),(.5,54.5),(-3,34,24,56)),
}
LOUNGE_WALK = ((41.5,38.5),(54.5,23.5),(32,20,59,45))
DOOR_RAYS = [(x,z) for x in (-2.375,2.375) for z in (1.4,4.85,9.68)]
DOOR_RAYS += [(x,10.33) for x in (-4.6,0,4.6)]


def align_floor_and_rug(room):
    floor = bpy.data.objects[FLOOR]
    assert not floor.parent
    old = bounds(floor)
    assert abs(old[4]-32.19794)<.001, old
    assert abs(max(v.co.y for v in floor.data.vertices)/STUD-33.8)<.001
    # The original local mesh already matches the authored walls and adjoining floor.
    floor.location = (0,0,0)
    bpy.context.view_layer.update()

    rug = room.objects[RUG]
    bottom,top = bounds(rug)[1],bounds(rug)[4]
    inset = (55.92-bottom)/(top-bottom)
    inverse = rug.matrix_world.inverted()
    for vert in rug.data.vertices:
        world = rug.matrix_world @ vert.co
        world.y = bottom*STUD + (world.y-bottom*STUD)*inset
        vert.co = inverse @ world
    rug.data.update()
    return {"floor_before":old,"floor_after":bounds(floor),"rug_rear_before":top,"rug_rear_after":55.92}


def add_door_details(doors,room,materials):
    # The tall strips ride with the removable leaves in the export hierarchy.
    ivory = materials["ivory"]
    for sign in (-1,1):
        box(doors,"V19 French outer leaf meeting stile",(sign*2.498,56.878,5.39),
            (.313,.183,9.645),ivory,.015)
        box(doors,"V19 French center leaf meeting stile",(sign*2.228,56.880,5.39),
            (.238,.177,9.645),ivory,.014)
        box(doors,"V19 Overlapping French door astragal",(sign*2.348,56.769,5.39),
            (.161,.071,9.645),ivory,.022)
        x = sign*6.354
        box(room,"V19 Fixed French door jamb lining",(x,56.746,5.415),
            (.19,.578,9.72),ivory,.024)
        box(room,"V19 French door architrave pilaster",(sign*6.495,56.445,5.52),
            (.46,.228,10.13),ivory,.052)
    box(room,"V19 French door upper stop",(0,56.868,10.365),(12.75,.358,.315),ivory,.019)
    box(room,"V19 French door architrave head",(0,56.442,10.743),(13.49,.24,.49),ivory,.061)
    box(room,"V19 French door limestone threshold",(0,57.00,.5045),(12.51,1.23,.103),
        materials["stone"],.021)


def leaf(center,angle,length,width,drop):
    contour = ((0,0,0),(.28,-.32,.047),(.63,-.50,.029),(1,0,drop),
               (.66,.47,.033),(.28,.30,.041),(.50,0,.14))
    c,s = math.cos(angle),math.sin(angle)
    return [(center[0]+c*u*length-s*v*width,center[1]+s*u*length+c*v*width,center[2]+z)
            for u,v,z in contour]


def add_furnishings(room,group,materials):
    def part(name,at,dims,key,bevel=.044,angle=0):
        return box(group,"V19 "+name,at,dims,materials[key],bevel,angle)

    # The end-wall panel runs stop at the rear molding and the wing wall.
    low,high = 34.42,56.17
    part("Dining side wainscot field",(48.659,(low+high)/2,1.75),(.134,high-low,2.48),"cream")
    for z,h,w in ((.76,.51,.25),(2.89,.19,.22),(3.035,.12,.294)):
        part("Dining end wall panel rail",(48.62,(low+high)/2,z),(w,high-low,h),"ivory")
    pitch = (high-low)/7
    for i in range(7):
        part("Dining side raised field",(48.564,low+(i+.5)*pitch,1.86),
             (.109,pitch-.53,1.54),"ivory",.055)

    # Work within the buffet's present outer silhouette.
    for x in (10.467,18.328):
        part("Hutch molded face frame",(x,54.63,7.04),(.245,.237,5.43),"oak")
        part("Hutch pilaster stop",(x,54.565,9.65),(.35,.21,.20),"oak")
    for z in (4.366,6.063,7.715):
        part("Hutch shelf beaded edge",(14.4,54.612,z),(7.58,.14,.125),"oak",.031)
    part("Hutch cove molding",(14.40,54.34,9.88),(8.02,.18,.154),"pine",.033)
    for x in (12.029,14.429,16.81):
        for z in (5.027,6.728,8.376):
            ellipse(group,"V19 Hutch gilt porcelain medallion",(x,54.898,z),
                    (.11,.014,.137),materials["trim"],12)

    # The linen and flower arrangement sit within the tabletop footprint.
    part("Dining table linen runner",(32.9,46.2,3.804),(8.28,1.22,.052),"linen",.018)
    for y in (43.269,49.131):
        part("Dining table skirt bead",(32.9,y,3.425),(14.28,.079,.10),"oak",.021)
    for side in (-1,1):
        part("Runner woven edge",(32.9,46.2+side*.504,3.835),(8.14,.036,.012),"trim",.005)
        x = 32.9 + side*2.83
        ellipse(group,"V19 Brass taper saucer",(x,46.2,3.892),
                (.276,.246,.048),materials["brass"],16)
        ellipse(group,"V19 Turned brass candle stem",(x,46.2,4.07),
                (.10,.10,.17),materials["brass"],12)
        part("Ivory wax dining taper",(x,46.2,4.37),(.141,.141,.49),"wax",.031)
        part("Dark candle wick",(x,46.2,4.641),(.035,.032,.075),"dark",.007)

    old = [obj for obj in room.objects if obj.name.startswith(OLD_BOUQUET)]
    assert len(old)==18, len(old)
    bpy.data.batch_remove(ids=old)
    for layer,(length,width,z) in enumerate(((.95,.51,4.52),(.73,.47,4.73),(.55,.35,4.97))):
        points,faces = [],[]
        for k in range(7):
            a = k*math.tau/7+.49*layer
            at = (32.9+.17*math.cos(a),46.2+.14*math.sin(a),z+.081*math.sin(k*1.9))
            section(group,"V19 Winter centerpiece stem",(32.9,46.2,4.29),at,.038,
                    materials["leaf"],.009)
            i = len(points)
            points.extend(leaf(at,a,length*(.92+.11*math.sin(k*2.41)),width,-.19+.055*layer))
            faces.extend((i+6,i+j,i+(j+1)%6) for j in range(6))
        obj = mesh(group,"V19 Winter centerpiece leaf cluster",points,faces,materials["leaf"+str(layer)])
        obj.modifiers.new("Leaf thickness","SOLIDIFY").thickness = .012*STUD
    for x,y,z in ((32.62,46.04,4.99),(33.06,46.31,5.07),(32.83,46.06,5.19),(33.17,46.09,4.97)):
        ellipse(group,"V19 Winter berry",(x,y,z),(.097,.095,.100),materials["berry"],12)

    # Layer the canopy without widening the planter or its circulation footprint.
    for i,(x,y,z) in enumerate(((44.29,53.0,7.03),(44.83,53.44,7.17),(44.42,52.73,7.37))):
        pts,polys = [],[]
        for j in range(5):
            start = len(pts)
            a = j*math.tau/5+.62*i
            pts.extend(leaf((x,y,z),a,.81+.13*math.sin(j*2.4),.55,-.055))
            polys.extend((start+6,start+k,start+(k+1)%6) for k in range(6))
        obj = mesh(group,"V19 Ficus folded canopy leaves",pts,polys,materials["leaf"+str(i)])
        obj.modifiers.new("Leaf thickness","SOLIDIFY").thickness = .012*STUD


def add_light(scene, group, lights, materials):
    x,y = 32.9,46.2
    cast=geometry_bvh(scene)
    ceiling,p = cast((x,y,13.02),(x,y,13.4))
    assert ceiling=="Fitted first-floor ceiling", ceiling
    section(group,"V19 Dining chandelier brass ceiling link",(x,y,12.879),(x,y,p.z-.024),
            .19,materials["brass"],.019)
    ellipse(group,"V19 Dining ceiling canopy",(x,y,p.z-.051),(.59,.53,.083),materials["brass"],24)
    ellipse(group,"V19 Dining ceiling plaster rose",(x,y,p.z-.023),(.92,.85,.048),materials["ivory"],26)

    for name,energy,tint in (
        ("Dining chandelier",364,(1,.82,.61)), ("Dining buffet fill",92,(1,.86,.69)),
    ):
        bulb=lights.objects[name].data
        bulb.energy,bulb.color=energy,tint
    for name,at,target,power,tone,width in (
        ("Table soft fill",(23,41,12.48),(32,47,3.4),119,(1,.90,.80),8),
        ("Window winter fill",(30.5,56.32,8.6),(33,44.7,3.6),82,(.63,.78,1),6.6),
    ):
        lamp=bpy.data.lights.new("V19 Dining "+name,"AREA")
        lamp.energy,lamp.color,lamp.size=power,tone,width*STUD
        obj=bpy.data.objects.new(lamp.name,lamp)
        lights.objects.link(obj)
        obj.location=Vector(at)*STUD
        obj.rotation_euler=(Vector(target)-Vector(at)).to_track_quat("-Z","Y").to_euler()
    return round(p.z-12.95,3)


def scene_checks(scene, before=False):
    cast=geometry_bvh(scene)
    walk={name:find_route(cast,*coords,.5) for name,coords in WALKS.items()}
    floor=[]
    for x in (3.0,12.5,21.5,33.5,45.5):
        for y in (32.35,32.7,33.1,33.55):
            hit,p=cast((x,y,.88),(x,y,.35))
            floor.append(bool(hit and abs(p.z-.5)<.08))
    if before:
        assert not any(floor),floor
        try:
            find_route(cast,*LOUNGE_WALK,.5)
        except AssertionError:
            lounge=None
        else:
            raise AssertionError("Expected the V18 flooring break")
    else:
        assert all(floor),floor
        lounge=find_route(cast,*LOUNGE_WALK,.5)
    open_seams = sum(not cast((x,56.15,z),(x,57.49,z))[0] for x,z in DOOR_RAYS)
    if not before:
        assert open_seams==0,open_seams
    return {"dining_routes_studs":walk,"to_lounge_studs":lounge,
            "floor_contact_samples":sum(floor),"rear_closed_seam_rays":open_seams}


def verify_open_doors(scene, doors):
    doors.hide_viewport=True
    try:
        cast=geometry_bvh(scene)
        for x in (-4.8,-2.37,0,2.37,4.8):
            for z in (1.2,3.7,5):
                a,b=(x,55.4,z),(x,57.54,z)
                hit,_=cast(a,b)
                assert not hit,(x,z,hit)
    finally:
        doors.hide_viewport=False
        bpy.context.view_layer.update()
    return 15


def render_views(scene,cameras):
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=min(scene.cycles.max_bounces,8)
    scene.render.resolution_percentage=100
    for label,camera in cameras.items():
        scene.camera=camera
        main=label=="dining"
        scene.cycles.samples=13 if main else 9
        scene.render.resolution_x,scene.render.resolution_y=(1120,700) if main else (900,560)
        scene.render.filepath=str(OUTPUT/(NAME+"_"+label+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene
    room=bpy.data.collections[ROOM]
    door_group=bpy.data.collections["Door leaves"]
    lights=bpy.data.collections["Lighting and cameras"]
    prior_foyer,prior_kitchen=check_foyer(scene),verify_kitchen(scene)
    before=scene_checks(scene,before=True)
    print("DINING_BASELINE",json.dumps(before),flush=True)
    details=collection(room,DETAILS)
    door_trim=collection(door_group,DOOR_TRIM)
    materials={key:bpy.data.materials[name] for key,name in {
        "ivory":"Ivory painted wood","cream":"Foyer warm ivory paint","oak":"Walnut",
        "pine":"Storage pine","dark":"Ground dark shellac oak","brass":"Aged brass",
        "stone":"Limestone trim","wax":"Glazed cream stoneware","leaf":"Fir green 1",
    }.items()}
    for i in range(3):
        materials["leaf"+str(i)]=bpy.data.materials[f"Fir green {i}"]
    materials.update({
        "linen":color("V19 Muted oat dining linen",(.53,.42,.29),.89),
        "trim":color("V19 Antique muted gold trim",(.51,.31,.122),.62),
        "berry":color("V19 Winter red berry",(.34,.037,.026),.38),
    })
    saved_bounds=align_floor_and_rug(room)
    add_door_details(door_trim,details,materials)
    add_furnishings(room,details,materials)
    canopy_gap=add_light(scene,details,lights,materials)
    after=scene_checks(scene)
    assert before["dining_routes_studs"]==after["dining_routes_studs"], (before,after)
    assert before["rear_closed_seam_rays"]==len(DOOR_RAYS),before
    assert check_foyer(scene)==prior_foyer
    new_kitchen=verify_kitchen(scene)
    assert all(new_kitchen[key]<=prior_kitchen[key] for key in new_kitchen),(prior_kitchen,new_kitchen)
    door_rays=verify_open_doors(scene,door_group)
    print("DINING_CHECKS",json.dumps(after),flush=True)
    scene.name="Left Alone V19 | Dining room review"
    cameras={key:review_camera(lights,"V19 Dining "+key,pose) for key,pose in VIEWS.items()}
    scene.camera=cameras["dining"]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(NAME+".blend")))
    report={"source":SOURCE.name,"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "collection":ROOM,"detail_objects":len(details.objects),"door_detail_objects":len(door_trim.objects),
            "floor_and_rug":saved_bounds,"canopy_gap_studs":canopy_gap,
            "before":before,"after":after,"open_door_clear_rays":door_rays,
            "kitchen_before":prior_kitchen,"kitchen_after":new_kitchen,
            "geometry":save_export(scene,OUTPUT/(NAME+".glb"),("V13 Passage walls",))}
    (OUTPUT/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")
    render_views(scene,cameras)
