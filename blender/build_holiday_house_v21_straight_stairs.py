"""Replace the four winding indoor stairs with straight, guarded flights."""

import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_holiday_house_v12 import GROUND_CEILING, GROUND_UNDERSIDE, bounds, grid_solids
from build_holiday_house_v13 import collection, find_route, geometry_bvh, review_camera, save_export, verify as verify_upper
from build_holiday_house_v14 import verify_attic
from build_holiday_house_v16_mudroom import check as verify_mudroom
from build_holiday_house_v17_foyer import PATHS as FOYER_PATHS
from build_holiday_house_v18_kitchen import verify_kitchen
from build_holiday_house_v19_dining import scene_checks as verify_dining, verify_open_doors
from build_holiday_house_v20_interiors import verify_lounge, verify_steps
from holiday_house_geometry import STUD, box, ellipse, mesh, section

NAME = "left_alone_holiday_house_v21_straight_stairs"
SOURCE = HERE/"left_alone_holiday_house_v20_interiors.blend"
DESTINATION = HERE/(NAME+".blend")
OUTPUT = HERE.parent/"exports"
GROUND_START,GROUND_END = .62,31.42
ATTIC_START,ATTIC_END,ATTIC_Y = 17.2,45.50,11.44
ATTIC_SHAFT_START = 30.0
SECOND_FLOOR,ATTIC_FLOOR = 14,27.78
GROUND_SHAFT = [(x-4.51,13.73,x+4.51,GROUND_END) for x in (-21.2,21.2)]
ATTIC_SHAFT = [(-ATTIC_END,7.44,-ATTIC_SHAFT_START,15.44),(ATTIC_SHAFT_START,7.44,ATTIC_END,15.44)]
SECOND_DECK = ((-69,17.25,70.3,51.85),(-52.7,5,58.8,17.25))
ATTIC_DECK = ((-69,17.25,70.3,51.85),(-50,-1,70.3,17.25),(-49.8,-11.45,50,-1))
ATTIC_CEILING = ((-69,17.25,70.3,51.85),(-50,-26.5,70.3,17.25),(-27.6,-34,30,-26.5))
VIEWS = {
    "hall": ((0,-31.3,7.1),(0,13.8,6.3),20.4),
    "second_floor_exit": ((-32.6,39.8,20.1),(-21.2,21.2,12.8),22),
    "attic_stair": ((-10.9,11.35,19.1),(-34.5,11.5,24.65),24),
    "attic_exit": ((-47.9,17.45,34.20),(-38.8,11.8,26.6),21.7),
}


def remove(group, prefixes):
    objects = [obj for obj in group.objects if obj.name.startswith(prefixes)]
    assert objects, (group.name,prefixes)
    names = [obj.name for obj in objects]
    bpy.data.batch_remove(ids=objects)
    return names


def shell(group,name,regions,holes,bottom,top,material,uv=None):
    obj = grid_solids(group,name,regions,holes,bottom,top,material)
    if uv:
        layer = obj.data.uv_layers.new(name="Surface UV")
        for face in obj.data.polygons:
            axis = max(range(3),key=lambda i: abs(face.normal[i]))
            u,v = [i for i in range(3) if i != axis]
            for index in face.loop_indices:
                pt = obj.data.vertices[obj.data.loops[index].vertex_index].co/STUD
                layer.data[index].uv = (pt[u]/uv[0],pt[v]/uv[1])
    return obj


def rebuild_decks():
    removed = []
    groups = bpy.data.collections
    ceiling, gallery, deck = (groups[n] for n in (
        "Ceiling and stair head openings","II Gallery","II Deck"))
    old_planks = deck.objects["Sectioned plank floor 1"].data.materials[0]
    old_ceiling = ceiling.objects["Fitted first-floor ceiling"].data.materials[0]
    removed += remove(ceiling,("Fitted first-floor ceiling",))
    removed += remove(deck,("Sectioned plank floor",))
    removed += remove(gallery,("Side indoor flight","Oak stair aperture guard","Small returning stair head guard",
                               "Ivory stair cheek wall","Plain ebony stair cheek coping","Sepia picture on stair cheek"))
    removed += remove(groups["Upper stair treads beyond cut line"],("Lateral stair crossover","Crossover "))
    removed += remove(groups["03 Entrance hall"],("Oak joinery stair tread","Garnet runner on stair",
                  "Ivory sloped stringer","Stair dark wood handrail","Ivory stair baluster","Turned stair spindle",
                  "Squared ivory stair newel","Newel overhanging wood cap","Turned newel cap","Intermediate stair landing"))
    removed += remove(groups["V17 Foyer finish and holiday centerpiece"],("V17 Lower newel",))
    shell(ceiling,"Fitted first-floor ceiling",GROUND_CEILING,GROUND_SHAFT,GROUND_UNDERSIDE,13.643,old_ceiling)
    shell(deck,"V21 Straight stair second-floor deck",SECOND_DECK,GROUND_SHAFT,13.66,SECOND_FLOOR,old_planks,(9.5,5.3))

    facades = groups["Facade and wall junctions"]
    soffit = facades.objects["Boxed underside below projecting upper floor"].data.materials[0]
    removed += remove(facades,("Boxed underside below projecting upper floor",))
    for lo,hi in ((-68.965,-41.524),(49.235,70.276)):
        shell(facades,"V21 Reclosed side soffit",((lo,33.811,hi,51.91),),(),13.39,13.68,soffit,(8.5,3.9))

    upper = groups["II Ceiling"]
    attic_deck = groups["III Attic deck and gallery"]
    attic_planks = attic_deck.objects["III jointed attic plank deck"].data.materials[0]
    old_ii = upper.objects["II fitted ceiling below attic"].data.materials[0]
    removed += remove(upper,("II fitted ceiling below attic",))
    removed += remove(attic_deck,("III jointed attic plank deck","Attic open stair side balustrade",
                                 "Attic opening rear rail","Attic landing balustrade end"))
    removed += remove(groups["III Stairs from the second floor"],("Attic lower flight","Attic last flight","Attic elbow landing","Elbow "))
    shell(upper,"II fitted ceiling below attic",ATTIC_CEILING,ATTIC_SHAFT,27.10,27.40,old_ii)
    shell(attic_deck,"V21 Straight stair attic deck",ATTIC_DECK,ATTIC_SHAFT,27.40,ATTIC_FLOOR,attic_planks,(9.40,5.3))
    return removed


def span_rail(group,name,a,b,z,post_mat,hand_mat):
    a,b = Vector(a),Vector(b)
    vec = b-a
    count = max(2,math.ceil(vec.length/1.09))
    section(group,name+" oak handrail",(*a,z+2.98),(*b,z+2.98),.30,hand_mat,.061)
    section(group,name+" base rail",(*a,z+.22),(*b,z+.22),.23,hand_mat,.029)
    for i in range(count+1):
        p=a+vec*(i/count)
        heavy=(i in (0,count))
        width=.42 if heavy else .16
        box(group,name+" baluster",(*p,z+1.5),(width,width,3.02),post_mat,.039)
        if heavy:
            ellipse(group,name+" newel cap",(*p,z+3.08),(.25,.25,.21),hand_mat,12)


def stair_body(group,name,point,length,width,z0,z1,count,wood):
    positions=[length*i/count for i in range(count+1)]
    bottom=[z0-.25 + (z1-z0-.51)*i/count for i in range(count+1)]
    tops=[z0+(z1-z0)*i/count for i in range(count+1)]
    vertices,indices,faces=[],{},[]

    def face(coords):
        row=[]
        for coord in coords:
            if coord not in indices:
                indices[coord]=len(vertices)
                vertices.append(point(*coord))
            row.append(indices[coord])
        faces.append(tuple(row))

    left,right=-width/2,width/2
    for i,(u,v) in enumerate(zip(positions,positions[1:])):
        low0,low1=bottom[i:i+2]
        prev,top=tops[i:i+2]
        face(((u,left,top),(v,left,top),(v,right,top),(u,right,top)))
        face(((u,left,low0),(u,right,low0),(v,right,low1),(v,left,low1)))
        face(((u,left,prev),(u,left,top),(u,right,top),(u,right,prev)))
        for side in (left,right):
            # The adjoining riser shares the split point on this side face.
            a,b,c,d,e=(u,side,low0),(v,side,low1),(v,side,top),(u,side,top),(u,side,prev)
            face((a,b,e))
            face((b,c,e))
            face((c,d,e))
    for i in (0,count):
        u,lo,hi=positions[i],bottom[i],tops[i]
        face(((u,left,lo),(u,left,hi),(u,right,hi),(u,right,lo)))
    obj=mesh(group,name,vertices,faces,wood,(9.50,5.30))
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(edge.is_manifold for edge in bm.edges),name
    bm.to_mesh(obj.data)
    bm.free()


def build_flight(group,label,a,b,z0,z1,width,count,wood,handrail,post_mat,carpet):
    a,b = Vector(a),Vector(b)
    direction = (b-a).normalized()
    cross = Vector((-direction.y,direction.x))
    length=(b-a).length
    run,rise = length/count,(z1-z0)/count
    angle=math.atan2(cross.y,cross.x)
    def point(u,v,z):
        return (*(a + direction*u + cross*v), z)

    stair_body(group,label+" continuous timber stair",point,length,width,z0,z1,count,wood)

    for i in range(count):
        top=z0+(i+1)*rise
        box(group,label+" garnet tread",point((i+.5)*run,0,top+.026),
            (width*.64,run-.042,.043),carpet,.013,angle,(1.80,1.42))
        box(group,label+" garnet riser",point(i*run-.012,0,top-rise/2),
            (width*.64,.024,rise-.033),carpet,.008,angle,(1.80,1.42))
    for v in (-width/2-.19,width/2+.19):
        section(group,label+" inclined oak handrail",point(.06,v,z0+3.13),point(length-.035,v,z1+3.13),
                .31,handrail,.067)
        section(group,label+" pale stair stringer",point(.013,v,z0-.065),point(length-.03,v,z1-.47),
                .33,post_mat,.053)
        for i in range(count):
            u=(i+.49)*run
            z=z0+(i+.5)*rise
            box(group,label+" upright baluster",point(u,v,z+1.59),
                (.163,.163,2.99),post_mat,.041)
        for u,z in ((.06,z0),(length-.13,z1)):
            box(group,label+" chamfered newel",point(u,v,z+1.66),(.51,.51,3.36),post_mat,.077)
            ellipse(group,label+" round newel cap",point(u,v,z+3.47),(.227,.227,.195),handrail,12)

    return (label,a,b,z0,z1,count,width)


def move_attic_runners():
    deck=bpy.data.collections["III Attic deck and gallery"]
    runners=[obj for obj in deck.objects
             if obj.name.startswith("Long side gallery runner beneath the loft supports")]
    assert len(runners)==2
    # Lay each carpet on the inner side of the new opening.
    for obj in runners:
        x0,_,_,x1,_,_=bounds(obj)
        center=(x0+x1)/2
        obj.location.x+=(math.copysign(26.9,center)-center)*STUD
    return sorted(obj.name for obj in runners)


def add_stairs(scene):
    group=collection(scene.collection,"V21 Straight stairs and opening guards")
    mats=bpy.data.materials
    oak,cream,dark,carpet=(mats[n] for n in (
        "Walnut","Ivory painted wood","Ground dark shellac oak","Crimson rug lattice"))
    plans=[]
    for side,x in (("West",-21.2),("East",21.2)):
        label="V21 "+side+" hall stair"
        plans.append(build_flight(group,label,(x,GROUND_START),(x,GROUND_END),
                                  .5,SECOND_FLOOR,7.96,22,oak,dark,cream,carpet))
        for edge in (x-4.63,x+4.63):
            span_rail(group,label+" well side",(edge,13.38),(edge,GROUND_END+.14),SECOND_FLOOR,cream,oak)
        span_rail(group,label+" well front",(x-4.63,13.38),(x+4.63,13.38),SECOND_FLOOR,cream,oak)
    for side,sign in (("West",-1),("East",1)):
        label="V21 "+side+" attic stair"
        plans.append(build_flight(group,label,(sign*ATTIC_START,ATTIC_Y),(sign*ATTIC_END,ATTIC_Y),
                                  SECOND_FLOOR,ATTIC_FLOOR,7.12,22,oak,dark,oak,carpet))
        front=sign*(ATTIC_SHAFT_START-.13)
        for y in (7.31,15.57):
            span_rail(group,label+" well side",(front,y),(sign*(ATTIC_END+.09),y),ATTIC_FLOOR,oak,dark)
        span_rail(group,label+" well front",(front,7.31),(front,15.57),ATTIC_FLOOR,oak,dark)
    span_rail(group,"V21 West attic outer landing rail",(-49.82,7.31),(-49.82,15.57),ATTIC_FLOOR,oak,dark)
    return plans


def verify_flights(scene,plans):
    cast=geometry_bvh(scene)
    steps,runout,guards=0,0,0
    lowest=100.0
    for name,a,b,z0,z1,count,width in plans:
        direction=(b-a).normalized()
        normal=Vector((-direction.y,direction.x))
        rise=(z1-z0)/count
        for i in range(count):
            xy=a+(b-a)*((i+.5)/count)
            z=z0+(i+1)*rise
            for v in (-2.1,0,2.1):
                p=xy+normal*v
                floor,hit=cast((*p,z+.15),(*p,z-.18))
                assert floor.startswith(name+" garnet tread") and .038<hit.z-z<.071,(name,i,v,floor,hit)
                head,point=cast((*p,z+.12),(*p,z+8.25))
                clearance=point.z-z if head else 8.25
                assert clearance>=6.0,(name,i,v,head,point)
                lowest=min(lowest,clearance)
                steps+=1
        for start,end,z in ((a-direction*2.65,a-direction*.32,z0),(b+direction*.24,b+direction*2.87,z1)):
            for v in (-1.45,0,1.45):
                for h in (1.1,3,4.95):
                    u,w=start+normal*v,end+normal*v
                    hit,_=cast((*u,z+h),(*w,z+h))
                    assert not hit,(name,tuple(u),tuple(w),z,h,hit)
                    runout+=1
                for t in (0,.4,.8,1):
                    p=(start+(end-start)*t)+normal*v
                    hit,point=cast((*p,z+.22),(*p,z-.11))
                    assert point is not None and abs(point.z-z)<.10,(name,p,z,hit,point)
        # At the upper lip the only forward opening is the width of the flight.
        p=b-direction*1.56
        offset=4.13 if "attic" in name else 4.63
        for sign in (-1,1):
            inside=p+normal*sign*(offset-.45)
            outside=p+normal*sign*(offset+.44)
            hit,_=cast((*inside,z1+2.98),(*outside,z1+2.98))
            assert hit.startswith(name+" well side"),(name,sign,hit)
            guards+=1

    paths={}
    for x in (-47.5,47.5):
        label="west" if x<0 else "east"
        bounds=(x-7,-12,x+7,28)
        for route,end in (("to front",-8.5),("to workshop",23.5)):
            paths[label+" landing "+route]=find_route(cast,(x,11.5),(x,end),bounds,ATTIC_FLOOR)
    return {"tread_probes":steps,"minimum_sampled_headroom_studs":round(lowest,3),
            "approach_clearance_rays":runout,"upper_well_guard_checks":guards,
            "attic_landing_walks_studs":paths,"old_horizontal_turns":[2,2,1,1],
            "new_horizontal_turns":[0,0,0,0],
            "new_runs_studs":[round((b-a).length,2) for _,a,b,*_ in plans]}


def lower_rooms(scene):
    cast=geometry_bvh(scene)
    return {"foyer":{n:find_route(cast,*args,.5) for n,args in FOYER_PATHS.items()},
            "mudroom":verify_mudroom(cast),"kitchen":verify_kitchen(scene),
            "lounge":verify_lounge(scene),"dining":verify_dining(scene),
            "rear_steps":verify_steps(scene)}


def light_attic_exits(lighting):
    for label,sign in (("West",-1),("East",1)):
        name="V21 "+label+" attic landing bounce"
        light=bpy.data.lights.new(name,"AREA")
        light.energy,light.color,light.size=78,(1,.84,.69),4.2*STUD
        obj=bpy.data.objects.new(name,light)
        lighting.objects.link(obj)
        obj.location=Vector((sign*44.6,ATTIC_Y,33.8))*STUD
        target=Vector((sign*40,ATTIC_Y,25.8))*STUD
        obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()


def render(scene,cameras):
    scene.cycles.use_denoising=True
    scene.cycles.samples=9
    scene.cycles.max_bounces=min(scene.cycles.max_bounces,7)
    scene.render.resolution_percentage=100
    scene.render.resolution_x,scene.render.resolution_y=960,600
    for key,camera in cameras.items():
        scene.camera=camera
        scene.render.filepath=str(OUTPUT/(NAME+"_"+key+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene
    before=lower_rooms(scene)
    removed=rebuild_decks()
    moved=move_attic_runners()
    plans=add_stairs(scene)
    checks=verify_flights(scene,plans)
    print("STRAIGHT_STAIRS",json.dumps(checks),flush=True)
    after=lower_rooms(scene)
    assert after==before,(before,after)
    checks.update({"rooms":after,"attic_circulation":verify_attic(scene,original_flights=False),
                   "second_floor_circulation":verify_upper(scene),
                   "rear_door_clearance":verify_open_doors(scene,bpy.data.collections["Door leaves"])})
    print("STAIR_VERIFICATION",json.dumps(checks),flush=True)
    lighting=bpy.data.collections["Lighting and cameras"]
    light_attic_exits(lighting)
    cameras={key:review_camera(lighting,"V21 "+key,view) for key,view in VIEWS.items()}
    scene.name="Left Alone V21 | Straight indoor stairs"
    scene.camera=cameras["hall"]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(DESTINATION))
    report={"source":SOURCE.name,"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "replaced_mesh_names":removed,"moved_mesh_names":moved,"checks":checks,
            "geometry":save_export(scene,OUTPUT/(NAME+".glb"),("V13 Passage walls",))}
    (OUTPUT/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")
    render(scene,cameras)
