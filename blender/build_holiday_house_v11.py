"""Finish the joints of the assembled V10 house and export a Studio candidate."""

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from holiday_house_geometry import STUD, box, color, export_batches, mesh, slab

NAME = "left_alone_holiday_house_v11"
SOURCE = HERE / "left_alone_holiday_house_v10.blend"
QUICK = "--quick" in sys.argv

# Both outlines run counter-clockwise in plan. The garage is west (negative X).
LOWER = [(-74,-21),(-50,-21),(-50,-26.5),(-27.6,-26.5),(-27.6,-34),
         (30,-34),(30,-26.5),(71,-26.5),(71,33.8),(49.2,33.8),
         (49.2,57),(-41.5,57),(-41.5,33.8),(-74,33.8)]
UPPER = [(-50,-26.5),(-27.6,-26.5),(-27.6,-34),(30,-34),(30,-26.5),
         (70.3,-26.5),(70.3,51.85),(-69,51.85),(-69,17.25),(-50,17.25)]
MAIN_EAVE = [(-51.35,-27.75),(-28.8,-27.75),(-28.8,-35.35),(31.12,-35.35),
             (31.12,-27.75),(72,-27.75),(72,53.20),(-70.35,53.20),
             (-70.35,16.20),(-51.35,16.20)]
GARAGE_COVER = [(-75.18,-22.16),(-50.35,-22.16),(-50.35,16.88),(-69.37,16.88),
                (-69.37,34.88),(-75.18,34.88)]
REAR_COVER = [(-42.58,52.20),(50.28,52.20),(50.28,58.12),(-42.58,58.12)]
RIGHT_COVER = [(70.66,-26.85),(71.82,-26.85),(71.82,34.20),(70.66,34.20)]

# V10's four main pitch planes, all returning the elevation before sheathing.
# Dormer gables sit well inside these eave and top-of-wall outlines.
HIP_PLANES = ((0,24.69/47.35,28.16+35.35*24.69/47.35),
              (0,-24.69/41.20,28.16+53.20*24.69/41.20),
              (.999,0,28.16+.999*70.35),(-.999,0,28.16+.999*72))
LOWER_TOP, UPPER_DECK, UPPER_TOP, ATTIC_DECK = 13.45, 14, 27.45, 27.78


def along(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def hip(x,y):
    return min(u*x+v*y+w for u,v,w in HIP_PLANES)


def crossings(a,b):
    """Locations at which a fascia or wall run may change pitch."""
    start=[u*a[0]+v*a[1]+w for u,v,w in HIP_PLANES]
    end=[u*b[0]+v*b[1]+w for u,v,w in HIP_PLANES]
    points=set()
    for i in range(len(start)):
        for j in range(i):
            u,v=start[i]-start[j],end[i]-end[j]
            if u*v<0:
                points.add(round(u/(u-v),8))
    return sorted(points)


def offset(loop,distance):
    result=[]
    for i,(x,y) in enumerate(loop):
        incoming=(Vector((x,y))-Vector(loop[i-1])).normalized()
        outgoing=(Vector(loop[(i+1)%len(loop)])-Vector((x,y))).normalized()
        outward=Vector((incoming.y+outgoing.y,-incoming.x-outgoing.x))
        result.append(tuple(Vector((x,y))+distance*outward))
    return result


def strips(near,far,split=False):
    for i,a in enumerate(near):
        j=(i+1)%len(near)
        b,c,d=near[j],far[i],far[j]
        middle=sorted(set(crossings(a,b)+crossings(c,d))) if split else []
        knots=[0,*[t for t in middle if .000015<t<.999985],1]
        for u,v in zip(knots,knots[1:]):
            if math.dist(a,b)*(v-u)>.002 and math.dist(c,d)*(v-u)>.002:
                yield along(a,b,u),along(a,b,v),along(c,d,u),along(c,d,v)


def panels(collection,name,quads,material,uv=None):
    # One material per object keeps the common Roblox exporter unchanged.
    # Reuse vertices at the matching edges of adjacent runs.
    points,ids,faces=[],{},[]
    for polygon in quads:
        indices=[]
        for point in polygon:
            p=tuple(round(v,6) for v in point)
            if p not in ids:
                ids[p]=len(points)
                points.append(p)
            indices.append(ids[p])
        if len(set(indices))>=3:
            faces.append(tuple(dict.fromkeys(indices)))
    if faces:
        return mesh(collection,name,points,faces,material,uv)


def walls(collection,name,outline,out_distance,in_distance,bottom,top,outer,inner,split=False,cap_top=True):
    off,inside=offset(outline,out_distance),offset(outline,in_distance)
    outside_faces,inside_faces,caps=[],[],[]
    for a,b,c,d in strips(off,inside,split):
        z0=lambda p: bottom(*p) if callable(bottom) else bottom
        ab,bb,cb,db=[(*p,z0(p)) for p in (a,b,c,d)]
        ah,bh,ch,dh=[(*p,top(*p)) for p in (a,b,c,d)]
        outside_faces.append((ab,bb,bh,ah))
        inside_faces.append((db,cb,ch,dh))
        caps.append((bb,ab,cb,db))
        if cap_top:
            caps.append((ah,bh,dh,ch))
    panels(collection,name+" exterior",outside_faces,outer,(7.8,3.05) if outer==BRICK else (8.5,3.9))
    panels(collection,name+" lining",inside_faces,inner)
    panels(collection,name+" returns",caps,inner)


def cornice(collection,name,outline,grade,wall=None,split=False):
    back=offset(outline,-.23)
    face_top=lambda x,y: grade(x,y)+.09
    face_base=lambda x,y: grade(x,y)-.58
    walls(collection,name+" mitered fascia",outline,.065,-.23,face_base,face_top,FASCIA,TIMBER,split)
    edge_low=lambda x,y: grade(x,y)-.03
    edge_high=lambda x,y: grade(x,y)+.105
    walls(collection,name+" rolled slate drip edge",outline,.13,.071,edge_low,edge_high,EDGE,EDGE,split)
    if wall is None:
        return
    inner=offset(wall,.35)
    faces=[]
    for a,b,c,d in strips(back,inner,split):
        # Triangulate the underside explicitly because pitch and wall endpoints
        # need not share a plane at a hip transition.
        a,b=(*a,face_base(*a)+.028),(*b,face_base(*b)+.028)
        c,d=(*c,grade(*c)-.42),(*d,grade(*d)-.42)
        faces.extend([(b,a,c),(c,d,b)])
    panels(collection,name+" fitted soffit",faces,TIMBER,(8.5,3.9))


def snow_edge(collection,name,a,b,grade,width,segments,inset=.57):
    a,b=Vector(a),Vector(b)
    normal=Vector((a.y-b.y,b.x-a.x)).normalized()
    points=[]
    for i in range(segments+1):
        t=i/segments
        taper=min(1,.09+6*t,.09+6*(1-t))
        spread=width*taper*(.72+.23*math.sin(t*19)+.09*math.cos(t*53))
        for side,lift in ((-.48,.105),(0,.30),(.57,.115)):
            x,y=a.lerp(b,t)+normal*(inset+spread*side)
            points.append((x,y,grade(x,y)+lift))
    faces=[(i*3+j,(i+1)*3+j,(i+1)*3+j+1,i*3+j+1)
           for i in range(segments) for j in (0,1)]
    obj=mesh(collection,name,points,faces,SNOW)
    for poly in obj.data.polygons:
        poly.use_smooth=True


def roof_sheet(collection,name,plan,grade,attachments,visible_snow):
    mesh(collection,name+" slate skin",[(*q,grade(*q)+.065) for q in plan],
         [tuple(range(len(plan)))],SLATE,(10.6,7.8))
    mesh(collection,name+" wood underside",[(*q,grade(*q)-.39) for q in plan],
         [tuple(reversed(range(len(plan))))],TIMBER,(8.5,3.9))
    cornice(collection,name,plan,grade)
    flashing=[]
    for a,b in attachments:
        direction=Vector(b)-Vector(a)
        outward=Vector((direction.y,-direction.x)).normalized()
        # The plan edge terminates against masonry. The flashing extends
        # downslope over the slate and rises up the face of that masonry.
        p,q=Vector(a)+outward*.075,Vector(b)+outward*.075
        c,d=Vector(a)-outward*.57,Vector(b)-outward*.57
        flashing.extend([((*c,grade(*c)+.10),(*d,grade(*d)+.10),(*q,grade(*q)+.13),(*p,grade(*p)+.13)),
                         ((*p,grade(*p)+.13),(*q,grade(*q)+.13),(*q,grade(*q)+.35),(*p,grade(*p)+.35))])
    panels(collection,name+" folded wall flashing",flashing,EDGE)
    for i in visible_snow:
        a,b=plan[i],plan[(i+1)%len(plan)]
        snow_edge(collection,name+" snow accumulated at eave",a,b,grade,1.2,
                  max(6,math.ceil(math.dist(a,b))))


def skirt(collection,name,outer,grade,thickness=.53):
    # One continuous weather face per wing. Miter the inside of each turn
    # and leave the ends open where they are buried against the upper walls.
    outer=[Vector(p) for p in outer]
    inward=[]
    for a,b in zip(outer,outer[1:]):
        tangent=(b-a).normalized()
        inward.append(Vector((-tangent.y,tangent.x))*thickness)
    inner=[outer[0]+inward[0],
           *[p+a+b for p,a,b in zip(outer[1:-1],inward,inward[1:])],
           outer[-1]+inward[-1]]
    front,back=[],[]
    for i in range(len(outer)-1):
        a,b,c,d=outer[i],outer[i+1],inner[i],inner[i+1]
        front.append(((*a,UPPER_DECK),(*b,UPPER_DECK),(*b,grade(*b)-.22),(*a,grade(*a)-.22)))
        back.append(((*d,UPPER_DECK),(*c,UPPER_DECK),(*c,grade(*c)-.224),(*d,grade(*d)-.224)))
    panels(collection,name+" exterior",front,BRICK,(7.8,3.05))
    panels(collection,name+" lining",back,TIMBER)


def finish_shell():
    old=tuple(bpy.data.collections["III Front roof"].objects)+tuple(bpy.data.collections["III Rear roof"].objects)
    superseded=[o for o in old if "exposed timber edge" in o.name or
                o.name.startswith(("Brick and timber eave closure","Wind-packed snow at roof eave"))]
    superseded.extend(o for o in bpy.data.collections["Architecture"].objects if o.name.startswith("Slate section cap"))
    bpy.data.batch_remove(ids=superseded)

    walls(JOINS,"First-floor matching brick header",LOWER,.41,-.410,LOWER_TOP,
          lambda x,y: UPPER_DECK,BRICK,PLASTER,cap_top=False)
    walls(JOINS,"Upper stepped wall below the eaves",UPPER,.41,-.413,UPPER_TOP,
          lambda x,y: hip(x,y)-.29,BRICK,TIMBER,True)
    cornice(EAVES,"Main roof",MAIN_EAVE,hip,UPPER,True)
    for i,(a,b) in enumerate(zip(MAIN_EAVE,MAIN_EAVE[1:]+MAIN_EAVE[:1])):
        snow_edge(EAVES,"Wind-packed main eave snow",a,b,hip,1.62 if i in (2,6) else .98,
                  max(6,math.ceil(math.dist(a,b))))

    garage_grade=lambda x,y: 14.58+.091*(x+75.18)
    rear_grade=lambda x,y: 14.52+.235*(58.12-y)
    right_grade=lambda x,y: 14.45+.30*(71.82-x)
    roof_sheet(EXTENSIONS,"Slated garage wing",GARAGE_COVER,garage_grade,
               [(GARAGE_COVER[i],GARAGE_COVER[i+1]) for i in (1,2,3)],(0,4,5))
    roof_sheet(EXTENSIONS,"Slated rear wing",REAR_COVER,rear_grade,[(REAR_COVER[0],REAR_COVER[1])],(1,2,3))
    roof_sheet(EXTENSIONS,"East brick step coping",RIGHT_COVER,right_grade,[(RIGHT_COVER[3],RIGHT_COVER[0])],())
    skirt(EXTENSIONS,"Garage upper brick packer",
          [(-69.36,34.21),(-74.41,34.21),(-74.41,-21.41),(-50.34,-21.41)],garage_grade)
    skirt(EXTENSIONS,"Rear upper brick packer",
          [(49.61,52.19),(49.61,57.41),(-41.91,57.41),(-41.91,52.19)],rear_grade)
    skirt(EXTENSIONS,"East coping brick packer",
          [(71.41,-26.65),(71.41,34.21),(70.65,34.21)],right_grade,.34)

    return len(superseded)


def finish_rear_junctions():
    # These parts of the existing upper storey project beyond the lower rear
    # walls. Keep the terrace open under the west span and land each pier on
    # the foundation rather than burying the terrace in new masonry.
    stone=bpy.data.materials["Limestone trim"]
    for lo,hi in [(-69.0,-41.50),(49.20,70.30)]:
        slab(JOINS,"Boxed underside below projecting upper floor",(lo+.035,33.811,hi-.024,51.91),
             13.68,TIMBER,.29,(8.5,3.9))
        box(JOINS,"Continuous support beam under rear brickwork",((lo+hi)/2,51.29,13.48),
            (hi-lo-.095,.98,.83),TIMBER,.045)
        xx=lo+.64 if lo<0 else hi-.64
        box(JOINS,"Side return beam under rear brickwork",(xx,42.57,13.47),
            (1.03,17.52,.82),TIMBER,.045)
    for x,y in [(-67.78,50.90),(-43.08,50.90),(50.78,50.90),(69.08,50.90)]:
        box(JOINS,"Rear projection limestone footing",(x,y,.49),(1.82,1.70,1.02),stone,.09)
        box(JOINS,"Continuous brick pier beneath rear wall",(x,y,6.85),
            (1.20,1.14,12.22),BRICK,.022,uv=(7.8,3.05))
        box(JOINS,"Stone bearing at the rear support",(x,y,12.955),(1.46,1.41,.38),stone,.071)
    for x,y,width,z0,z1 in [
        (-49.1,52.31,7.35,18.4,24.9),(-14.6,52.31,7.50,18.4,24.9),(19.2,52.31,7.70,18.4,24.9),
        (-21.6,57.46,7.70,5.40,10.6),(30.5,57.46,9.80,4.50,11.3),
    ]:
        for edge in (x-width/2,x+width/2):
            box(JOINS,"Rear window exterior jamb trim",(edge,y,(z0+z1)/2),
                (.235,.37,z1-z0+.23),stone,.052)
        box(JOINS,"Rear window exterior sill",(x,y+.13,z0),(width+.78,.62,.24),stone,.057)
        box(JOINS,"Rear window exterior lintel",(x,y,z1),(width+.55,.39,.29),stone,.047)
        for f in (-.25,0,.25):
            box(JOINS,"Rear vertical window glazing division",(x+width*f,y-.065,(z0+z1)/2),
                (.094,.20,z1-z0),FASCIA,.020)
        for f in (.33,.67):
            box(JOINS,"Rear horizontal window glazing division",(x,y-.085,z0+(z1-z0)*f),
                (width,.198,.098),FASCIA,.020)


def finish_decks():
    # The absent foreground in the V9 and V10 section was closed by the
    # lower storey's ceiling. Bring that area to the actual gallery level.
    for bounds in [(-49.58,-26.09,69.88,5),(-27.18,-33.59,29.58,-26.09)]:
        slab(DECKS,"Level upper floor beyond former section",bounds,UPPER_DECK,PLANK,.34,(9.5,5.3))
    # Close ceiling-level strips between the existing gallery and side walls.
    slab(DECKS,"Level east edge of second-floor gallery",(58.8,5,69.88,17.25),UPPER_DECK,PLANK,.34,(9.5,5.3))
    # Finish the remaining visible upper surface of the attic ceiling.
    # Keep its original joists and both stair openings intact.
    ceiling=bpy.data.collections["II Ceiling"]
    n=0
    for obj in tuple(ceiling.objects):
        if not obj.name.startswith("II surface beyond the attic deck"):
            continue
        # Retain the original fire-facing ceiling thickness and switch the
        # upper face to the same continuous plank UVs as the adjacent deck.
        pts=[tuple(obj.matrix_world@v.co/STUD) for v in obj.data.vertices]
        a,b=[min(p[i] for p in pts) for i in (0,1)]
        c,d=[max(p[i] for p in pts) for i in (0,1)]
        top=max(p[2] for p in pts)
        slab(DECKS,"Plank finish toward attic eave",(a,b,c,d),top,PLANK,.315,(9.40,5.3))
        bpy.data.objects.remove(obj,do_unlink=True)
        n+=1
    return n


def items(groups):
    for c in groups:
        if c.name not in ("Lighting and cameras","III Section detail"):
            yield c
            yield from items(c.children)


def shot(name,eye,target,lens,width,height,samples):
    camera=SCENE.camera
    camera.location=Vector(eye)*STUD
    camera.rotation_euler=(Vector(target)*STUD-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens=lens
    SCENE.cycles.samples=samples
    render=SCENE.render
    render.resolution_x,render.resolution_y=width,height
    render.resolution_percentage=100
    destination=Path("/tmp/left-alone-v11") if QUICK else ROOT/"exports"
    render.filepath=str(destination/f"{NAME}_{name}.png")
    bpy.ops.render.render(write_still=True)


def collection(name):
    c=bpy.data.collections.new(name)
    SCENE.collection.children.link(c)
    return c


def verify():
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()

    def cast(a,b):
        p,q=Vector(a)*STUD,Vector(b)*STUD
        ray=q-p
        hit=SCENE.ray_cast(deps,p,ray.normalized(),distance=ray.length)
        return (hit[4].name,hit[1]/STUD) if hit[0] else ("",None)

    # Query each structural weather face itself. The soffit and flashing
    # are allowed to occlude the wall from the exterior.
    def weather_surface(obj):
        vertices=[obj.matrix_world@v.co/STUD for v in obj.data.vertices]
        faces=[tuple(poly.vertices) for poly in obj.data.polygons]
        return BVHTree.FromPolygons(vertices,faces)
    checks={}
    for loop,name,heights in (
        (LOWER,"First-floor matching brick header",lambda x,y:(13.47,13.72,13.98)),
        (UPPER,"Upper stepped wall below the eaves",
         lambda x,y:(27.47,(UPPER_TOP+hip(x,y)-.29)/2,hip(x,y)-.44)),
    ):
        face=weather_surface(JOINS.objects[name+" exterior"])
        count=0
        for a,b in zip(loop,loop[1:]+loop[:1]):
            direction=Vector(b)-Vector(a)
            normal=Vector((direction.y,-direction.x)).normalized()
            for f in (.12,.32,.52,.72,.89):
                anchor=Vector(a).lerp(Vector(b),f)+normal*.41
                for z in heights(*anchor):
                    p=anchor+normal*.025
                    q=anchor-normal*.385
                    p3=Vector((*p,z))
                    hit=face.ray_cast(p3,Vector((*q,z))-p3,.80)
                    assert hit[0] is not None,(name,a,b,f,z)
                    count+=1
        checks["lower_shell_rays" if loop is LOWER else "eave_wall_rays"]=count

    roof_count=0
    for loop,expected in [
        (GARAGE_COVER,"Slated garage wing"),
        (REAR_COVER,"Slated rear wing"),
        (RIGHT_COVER,"East brick step coping"),
        (MAIN_EAVE,"Main roof"),
    ]:
        c=EAVES if loop is MAIN_EAVE else EXTENSIONS
        face=weather_surface(c.objects[expected+" rolled slate drip edge returns"])
        for a,b in zip(loop,loop[1:]+loop[:1]):
            for f in (.23,.50,.78):
                anchor=Vector(a).lerp(Vector(b),f)
                direction=Vector(b)-Vector(a)
                normal=Vector((direction.y,-direction.x)).normalized()
                p=anchor+normal*.095
                hit=face.ray_cast(Vector((*p,60)),Vector((0,0,-1)),48)
                assert hit[0] is not None,(expected,a,b,f)
                roof_count+=1
    checks["roof_edge_rays"]=roof_count

    for x,y,name in [(-62,-10,"Slated garage wing"),(-62,10,"Slated garage wing"),(-71,29,"Slated garage wing"),
                     (5,55,"Slated rear wing"),(36,54,"Slated rear wing"),(71.25,2,"East brick step coping")]:
        hit,p=cast((x,y,24),(x,y,13.67))
        assert hit.startswith(name) and p.z>14,(x,y,hit,p)
    checks["new_roof_cover_rays"]=6

    rear_support=0
    for side,edge,inner in [(-1,-67.78,-43.08),(1,69.08,50.78)]:
        for x in (edge,inner):
            hit,_=cast((x,47.3,11.6),(x,51.15,11.6))
            assert hit.startswith("Continuous brick pier"),(x,hit)
            rear_support+=1
        x=-62.2 if side<0 else (edge+inner)/2
        hit,_=cast((x,49.5,8.7),(x,54.2,8.7))
        assert not hit,(x,side,hit)
        rear_support+=1
    checks["rear_support_and_passage_rays"]=rear_support

    for x,y,z in [(-23,-28,14),(0,-24,14),(30,-10,14),(65,-9,14),(64,9,14),
                  (-42,-18,ATTIC_DECK),(0,-18,ATTIC_DECK),(19,-22,ATTIC_DECK),(60,-3,ATTIC_DECK)]:
        hit,p=cast((x,y,z+.26),(x,y,z-.13))
        assert p is not None and abs(p.z-z)<.15,(x,y,z,hit,p)
    checks["joined_floor_samples"]=9
    stair_count=0
    for sign,lower_end in [(-1,-48),(1,54.1)]:
        for i in (0,5,9,14):
            y=.62+(20.55-.62)*(i+.5)/15
            z=.5+(9.95-.5)*(i+1)/15
            hit,_=cast((sign*21.2,y,z+4.6),(sign*21.2,y,z-.08))
            assert hit.startswith("Garnet runner on stair tread"),(i,hit)
            stair_count+=1
        for i in (0,3,6):
            y=27.74+(36.30-27.74)*(i+.5)/7
            z=9.95+(14-9.95)*(i+1)/7
            hit,_=cast((lower_end,y,z+4.55),(lower_end,y,z-.13))
            assert hit.startswith("Side indoor flight garnet tread runner"),(i,hit)
            stair_count+=1
        for title,a,b,n in [
            ("Attic lower flight",(sign*17.2,11.44,14),(sign*39.94,11.44,21.28),12),
            ("Attic last flight",(sign*43.5,7.86,21.28),(sign*43.5,-6.05,27.78),10),
        ]:
            for i in (0,n//2,n-1):
                x,y,_=along(a,b,(i+.48)/n)
                z=a[2]+(b[2]-a[2])*(i+1)/n
                hit,_=cast((x,y,z+5.3),(x,y,z-.22))
                assert hit.startswith(title),(title,i,hit)
                stair_count+=1
    checks["interfloor_stair_samples"]=stair_count
    gates=0
    for x,y in [(-58.9,25.42),(-35.7,31.50),(36.25,31.22),(58.6,25.62)]:
        for dx in (-2.2,0,2.2):
            hit,_=cast((x+dx,y-1.12,32.1),(x+dx,y+1.12,32.1))
            assert not hit,(x,y,dx,hit)
            gates+=1
    checks["attic_arch_samples"]=gates
    return checks


SHOTS = [
    ("front",(0,-189,56),(0,-7,22.5),42.0),
    ("front_three_quarter",(149,-175,101),(0,11,23),43),
    ("garage_three_quarter",(-136,-143,81),(-8,4,23),40.5),
    ("rear",(103,183,81),(0,18,23),38.5),
    ("inside_eaves",(40,7.7,34),(66,26,33.8),22.5),
]

if __name__=="__main__":
    source_hash=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    SCENE=bpy.context.scene
    SCENE.name="Left Alone V11 | Complete three-floor house"
    mat=bpy.data.materials.__getitem__
    BRICK=mat("Red brick and recessed mortar")
    PLASTER=mat("Foyer warm ivory paint")
    PLANK=mat("Old honey oak planks")
    TIMBER=mat("III aged honey fir lining")
    SLATE=next(o.data.materials[0] for o in bpy.data.collections["III Front roof"].objects
               if o.name.startswith("Main pitch slate"))
    SNOW=mat("Snow")
    FASCIA=color("V11 ivory painted roof fascia",(.57,.42,.263),.71)
    EDGE=color("V11 rolled blue-gray zinc",(.078,.112,.168),.50)
    JOINS=collection("Facade and wall junctions")
    EAVES=collection("Main roof eave joinery")
    EXTENSIONS=collection("Garage, rear and side roofs")
    DECKS=collection("Joined upper decks")
    replaced=finish_shell()
    floor_panels=finish_decks()
    finish_rear_junctions()
    checks=verify()
    print("VERIFICATION",json.dumps(checks),flush=True)
    SCENE.cycles.use_denoising=True
    if not QUICK:
        live_camera=SCENE.camera
        live_camera.name="Assembly inspection camera"
        live_camera.location=Vector(SHOTS[1][1])*STUD
        live_camera.rotation_euler=(Vector(SHOTS[1][2])*STUD-live_camera.location).to_track_quat("-Z","Y").to_euler()
        live_camera.data.lens=SHOTS[1][3]
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f"{NAME}.blend"))
        export_path=ROOT/"exports"/f"{NAME}.glb"
        audit=export_batches(SCENE,items(tuple(SCENE.collection.children)),export_path)
        dimensions={"main_roof_studs":[round(72.13+70.48,2),round(53.33+35.48,2)],
                    "main_ridge_height_studs":54.64}
        report={
            "scale_metres_per_stud":STUD,
            "source_blend_sha256":source_hash,
            "checks":checks,
            "dimensions":dimensions,
            "replaced_eave_and_section_objects":replaced,
            "attic_floor_panels_refinished":floor_panels,
            "bytes":export_path.stat().st_size,
            "sha256":hashlib.sha256(export_path.read_bytes()).hexdigest(),
            "geometry":audit,
        }
        (ROOT/"exports"/f"{NAME}_report.json").write_text(json.dumps(report,indent=2)+"\n")
        print("GLB",report["bytes"],report["sha256"],flush=True)
    for shot_plan in SHOTS:
        if QUICK and shot_plan[0] not in ("garage_three_quarter","rear","inside_eaves"):
            continue
        shot(*shot_plan,1024 if QUICK else 1440,644 if QUICK else 850,10 if QUICK else 24)
