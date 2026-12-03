"""Add two attic rooms and a winding front route to the assembled V13 house."""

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

from build_holiday_house_v13 import collection, find_route, geometry_bvh, recess_rim_caps, review_camera, save_export
from build_holiday_house_v13 import verify as verify_second_floor
from holiday_house_geometry import STUD, box, ellipse, mesh, section

NAME = "left_alone_holiday_house_v14"
SOURCE = HERE / "left_alone_holiday_house_v13.blend"
Z = 27.78
THICKNESS = .72
QUICK = "--quick" in sys.argv

# Keep the built-in arches and the model workshop to the rear of these rooms.
# Door spans are in studs along the wall, measured from the first endpoint.
WALLS = (
    ("West room outside", (-37,-20), (-37,-7), ()),
    ("West room roof return", (-36.64,-20), (-21.36,-20), ()),
    ("West room gallery", (-36.64,-7), (-21.36,-7), ((3.44,10.44),)),
    ("West corridor turn", (-21,-20), (-21,-3), ((2,9),)),
    ("East corridor turn", (20.5,-20), (20.5,-3.4), ((2.2,9.2),)),
    ("East room roof return", (20.86,-20), (35.64,-20), ()),
    ("East room gallery", (20.86,-7), (35.64,-7), ((4.64,11.64),)),
    ("East room outside", (36,-20), (36,-7), ()),
)
DOOR_SHOULDER, DOOR_RISE = 5.4, 2.55

VIEWS = {
    "attic_overview": ((5,-149,171),(3,13,30),50),
    "attic_west_turn": ((-33.5,-3.8,32.50),(-21.9,-9.7,31.88),23),
    "attic_east_turn": ((13.6,-8.6,32.5),(27.8,-13.9,31.8),25),
    "attic_storage_room": ((-33,-18,32.5),(-25.5,-10.2,31.2),19),
}


def roof_height(y):
    # Measured from the existing front hip lining. Its plane is linear
    # throughout the room bounds, away from the central dormer.
    return 27.81+(y+35.35)*(52.85-28.16)/(12+35.35)


def timber_wall(group, name, start, finish, openings, materials):
    a,b=Vector(start),Vector(finish)
    axis=(b-a).normalized()
    normal=Vector((-axis.y,axis.x))
    length=(b-a).length

    def at(u,v,h):
        p=a+axis*u+normal*v
        return (*p,Z+h)

    def cap(u,v):
        return roof_height(at(u,v,0)[1])-Z

    def extrude(label, profile, material, thickness):
        points=[at(u,side*thickness/2,h(u,side*thickness/2) if callable(h) else h)
                for side in (-1,1) for u,h in profile]
        n=len(profile)
        # The profile, viewed from negative V, proceeds counterclockwise.
        faces=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
        faces.extend((i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n))
        item=mesh(group,"V14 "+name+" "+label,points,faces,material)
        uv=item.data.uv_layers.new(name="Attic timber UV")
        for poly in item.data.polygons:
            for index in poly.loop_indices:
                p=points[item.data.loops[index].vertex_index]
                uv.data[index].uv=((Vector(p[:2])-a).dot(axis)/4.9,(p[2]-Z)/4.6)
        return item

    # Use one profile across the arched openings so jambs and headers share
    # the same skin. A thin already-open casing follows the opening.
    count=22
    profile=[(0,0)]
    for lo,hi in openings:
        profile.extend(((lo,0),(lo,DOOR_SHOULDER)))
        center,radius=(lo+hi)/2,(hi-lo)/2
        profile.extend(
            (center-radius*math.cos(math.pi*i/count),
             DOOR_SHOULDER+DOOR_RISE*math.sin(math.pi*i/count))
            for i in range(1,count+1)
        )
        profile.extend(((hi,0),))
    profile.extend(((length,0),(length,cap),(0,cap)))
    body=extrude("roof-fitted pine body",profile,materials["pine"],THICKNESS)
    for lo,hi in openings:
        center,radius=(lo+hi)/2,(hi-lo)/2
        for side in (-1,1):
            def arch_ring(extra):
                return [at(center-(radius+extra)*math.cos(math.pi*i/count),
                           side*.46,DOOR_SHOULDER+(DOOR_RISE+extra)*math.sin(math.pi*i/count))
                        for i in range(count+1)]
            for offset in (0,.12):
                p,q=arch_ring(offset),arch_ring(offset+.11)
                n=len(p)
                faces=[(i,i+1,i+1+n,i+n) for i in range(count)]
                mesh(group,"V14 "+name+" carved arch casing",p+q,
                     faces if side==1 else [f[::-1] for f in faces],materials["oak"])
            for u in (lo-.12,hi+.12):
                section(group,"V14 "+name+" casing upright",at(u,side*.46,.11),
                        at(u,side*.46,DOOR_SHOULDER),.24,materials["oak"],.035)
    angle=math.atan2(axis.y,axis.x)
    breaks=(0,*(p for gap in openings for p in gap),length)
    for lo,hi in zip(breaks[::2],breaks[1::2]):
        for side in (-1,1):
            box(group,"V14 "+name+" dark base rail",at((lo+hi)/2,side*.40,.23),
                (hi-lo-.16,.13,.38),materials["oak"],.035,angle)
            for i in range(1,max(1,round((hi-lo)/3.4))):
                u=lo+(hi-lo)*i/max(1,round((hi-lo)/3.4))
                section(group,"V14 "+name+" firewood joint batten",at(u,side*.40,.47),
                        at(u,side*.40,cap(u,side*.40)-.26),.13,materials["oak"],.018)
    return body


def props(groups, lights, materials):
    left, middle, right=groups

    def add(group,label,xy,z,dims,mat,edge=.048):
        return box(group,"V14 "+label,(*xy,Z+z),dims,materials[mat],edge)

    def rail(group,label,p,q,width=.17):
        section(group,"V14 "+label,(*p[:2],Z+p[2]),(*q[:2],Z+q[2]),width,materials["oak"],.026)

    def crate(group,x,y,z,w,d,h):
        add(group,"Dovetailed storage crate",(x,y),z+h/2,(w,d,h),"pine",.088)
        add(group,"Crate removable lid",(x,y),z+h+.053,(w+.13,d+.13,.15),"oak")
        for t in (-1,1):
            add(group,"Crate edge rail",(x+t*(w/2-.15),y+d/2+.054),z+h/2,(.23,.13,h),"oak")
            rail(group,"Crate pinned X brace",(x-t*(w/2-.24),y+d/2+.09,z+.14),
                 (x+t*(w/2-.24),y+d/2+.09,z+h-.16))

    def lamp(group,label,x,y,h,power,mount=None):
        at=(x,y,Z+h)
        if mount is None:
            rail(group,label+" hanging stem",(x,y,h+.24),(x,y,h+1.52),.11)
        else:
            rail(group,label+" hanging stem",(x,y,h+.32),(x,y,h+.79),.11)
            rail(group,label+" wall bracket",(x,y,h+.79),(*mount,h+.79),.17)
        ellipse(group,"V14 "+label+" amber glass",at,(.38,.38,.50),materials["lamp"],12)
        for dh in (-.40,.39):
            add(group,label+" brass lantern ring",(x,y),h+dh,(.87,.87,.13),"oak")
        light=bpy.data.lights.new("V14 "+label,"POINT")
        light.energy,light.color,light.shadow_soft_size=power,(1,.67,.39),.24
        obj=bpy.data.objects.new(light.name,light)
        lights.objects.link(obj)
        obj.location=Vector((x,y,Z+h-.20))*STUD

    for group,x in ((left,-34.7),(right,33.8)):
        crate(group,x,-16.85,0,3.4,2.55,2.27)
        crate(group,x+.12,-16.9,2.28,2.55,1.85,1.46)
        crate(group,x,-13.70,0,2.25,2.03,1.61)
        for j in range(4):
            add(group,"Packing bench with book and folded fabric",(x,-19.08),.32+j*.55,
                (2.50-j*.15,1.12,.44),"undyed" if j%2 else "tile",.072)
        beam=(-37,-21) if group==left else (20.5,36)
        rail(group,"Rough timber lantern support",(beam[0],-12.75,8.67),
             (beam[1],-12.75,8.67),.73)
        lamp(group,"West box room" if group==left else "East linen trunk room",
             x+2.15 if group==left else x-2.15,-12.75,7.1,240)
    # Freestanding eight-stud timber case. Its exposed cap is finished, so
    # the open space above reads as a cupboard rather than a ceiling gap.
    add(middle,"Offset hall high-backed timber cabinet",(0,1.80),4.05,(1.08,14.1,8.10),"oak",.098)
    add(middle,"Cabinet oak cornice",(0,1.8),8.13,(1.37,14.27,.25),"oak",.075)
    for y in (-4.7,-1.4,1.9,5.20,8.40):
        add(middle,"Cabinet upright trim",(-.65,y),4.10,(.19,.24,7.84),"pine")
    for y in (-3.10,.24,3.58,6.85):
        for h in (1.74,5.02):
            add(middle,"Cabinet raised carved field",(-.67,y),h,(.16,2.72,2.53),"pine",.065)
            ellipse(middle,"V14 Cabinet brass rosette",(-.78,y+.92,Z+h),(.10,.12,.14),materials["brass"],10)
    lamp(middle,"Lantern at middle offset",.98,-3.85,6.53,246,(.50,-3.85))
    lamp(left,"West corridor lantern",-20.04,-4.25,6.78,206,(-20.64,-4.25))
    lamp(right,"East corridor lantern",21.46,-5.05,6.8,206,(20.86,-5.05))


def verify_attic(scene, original_flights=True):
    cast=geometry_bvh(scene)
    doors=0
    for name,start,end,gaps in WALLS:
        direction=(Vector(end)-Vector(start)).normalized()
        normal=Vector((-direction.y,direction.x))
        for a,b in gaps:
            for side in (-2.45,0,2.45):
                p=Vector(start)+direction*((a+b)/2+side)
                for dz in (.8,2.80,4.85,6.25):
                    hit,_=cast((*(p-normal*.82),Z+dz),(*(p+normal*.82),Z+dz))
                    assert not hit,(name,side,dz,hit)
                    doors+=1
    for y,label in ((-9.0,"West corridor turn"),(-3.8,"Offset hall"),(-9.0,"East corridor turn")):
        x={"West corridor turn":-21,"East corridor turn":20.5,"Offset hall":0}[label]
        hit,_=cast((x+2,y,Z+4.8),(x-2,y,Z+4.8))
        assert hit.startswith("V14 "+label),(x,y,hit)
    # Sample contact with the retained roof beside structural wall faces.
    roof_count=0
    for x in (-37,-21,20.5,36):
        for y in (-19.5,-9.0):
            x_probe=x+.65
            hit,p=cast((x_probe,y,roof_height(y)-.42),(x_probe,y,roof_height(y)+.38))
            assert hit.startswith("Main pitch wooden underside") and abs(p.z-roof_height(y))<.04,(x,y,hit,p)
            roof_count+=1
    routes=(
        ("front passage between both stairs",(-43.5,-8.5),(43.5,-8.5),(-50,-19,50,8)),
        ("rear workshop bypass",(-49.5,23.5),(50.5,24.5),(-63,12,65,37)),
        ("west room through both doors",(-30.5,-3.5),(-16.5,-14.5),(-35,-18,-15.5,-3)),
        ("east room through both doors",(29.5,-3.5),(16.5,-14.5),(15,-18,33,-3)),
        ("west landing to workshop",(-43.5,-8.5),(-49.5,23.5),(-64,-12,-22,32)),
        ("east landing to workshop",(43.5,-8.5),(50.5,24.5),(21,-12,65,33)),
    )
    lengths={name:find_route(cast,start,end,limits,Z) for name,start,end,limits in routes}
    # The landing and underlying final tread for each attic flight must survive
    # the new dividing walls and the cabinets beside the stairs.
    if original_flights:
        for x in (-43.5,43.5):
            floor,p=cast((x,-8.35,Z+.45),(x,-8.35,Z-.15))
            tread,_=cast((x,-5.35,Z+.45),(x,-5.35,Z-1.5))
            assert p is not None and abs(p.z-Z)<.07,(x,floor,p)
            assert tread.startswith("Attic last flight"),(x,tread)
    return {"door_clearance_rays":doors,"sightlines_blocked":3,"roof_fit_samples":roof_count,
            "stair_landings_preserved":2 if original_flights else 0,"route_lengths_studs":lengths}


def render(scene,cameras,output):
    scene.cycles.samples=12 if QUICK else 24
    scene.cycles.use_denoising=True
    scene.render.resolution_x=800 if QUICK else 1260
    scene.render.resolution_y=490 if QUICK else 780
    scene.render.resolution_percentage=100
    for key in cameras:
        if key=="attic_overview":
            for name in ("III Front roof","III Rear roof","III Front dormer",
                         "Main roof eave joinery","Facade and wall junctions"):
                bpy.data.collections[name].hide_render=True
            for item in bpy.data.collections["V14 Roof-fitted pine partitions"].objects:
                if "room roof return" in item.name:
                    item.hide_render=True
            for item in bpy.data.collections["III Model workshop"].objects:
                if item.name.startswith(("Fine brass pendant drop","Warm scalloped brass attic pendant")):
                    item.hide_render=True
        scene.camera=cameras[key]
        scene.render.filepath=str(output/f"{NAME}_{key}.png")
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene
    group=collection(scene.collection,"III Front trunk rooms and winding passage")
    wall_group=collection(group,"V14 Roof-fitted pine partitions")
    groups=tuple(collection(group,name) for name in (
        "V14 West trunk room","V14 Attic corridor furniture","V14 East linen trunk room"))
    lights=bpy.data.collections["Lighting and cameras"]
    names={"pine":"Storage pine","oak":"Ground dark shellac oak","brass":"Aged brass",
           "lamp":"Warm holiday lights","undyed":"II linen bedding","tile":"II sage quilt linen"}
    materials={key:bpy.data.materials[name] for key,name in names.items()}
    for row in WALLS:
        timber_wall(wall_group,*row,materials)
    props(groups,lights,materials)
    rims=recess_rim_caps(bpy.data.collections["III Attic deck and gallery"],
                        ("Deep exposed gallery rim","Dark stair gallery return rim"),Z)
    assert rims
    attic=verify_attic(scene)
    attic["recessed_section_rim_caps"]=rims
    upper=verify_second_floor(scene)
    print("V14 CHECKS",json.dumps({"attic":attic,"second_floor":upper}),flush=True)
    cameras={key:review_camera(lights,"V14 "+key.replace("_"," "),view) for key,view in VIEWS.items()}
    scene.camera=bpy.data.objects["V13 02 guest turn"]
    scene.name="Left Alone V14 | Winding upper floor and attic"
    output=Path("/tmp/left-alone-v14-review") if QUICK else HERE.parent/"exports"
    output.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str((output if QUICK else HERE)/(NAME+".blend")))
    if not QUICK:
        report={"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"attic_floor_studs":Z,
                "walls":WALLS,"checks":attic,"second_floor_regression":upper,
                "geometry":save_export(scene,output/(NAME+".glb"),("V13 Passage walls",))}
        (output/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")
    render(scene,cameras,output)
