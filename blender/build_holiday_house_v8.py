"""Rebuild the first floor against the frontal cutaway, in Roblox stud coordinates.

Run Blender in background mode with -P on this file. V7 supplies material and
furniture meshes. The room envelope, openings, circulation and placement are
authored here in an independent scene. --quick skips export and room renders.
"""

import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
STUD = .28
NAME = "left_alone_holiday_house_v8"
QUICK = "--quick" in sys.argv
TOP = 13.45
BASE = .5
W, H = 1710, 598
CAMERA = (0, -230, 115)
TARGET = (0, 0, 8)
LENS = 58
RNG = random.Random(788)
CUBE = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
        (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
FACES = [(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]

bpy.ops.wm.open_mainfile(filepath=str(ROOT/"blender/left_alone_holiday_house_v7.blend"))
base_scene = bpy.context.scene
sources = tuple(bpy.data.collections["03 Ground floor"].objects)
yard_sources = tuple(bpy.data.collections["06 Yard and snow"].objects)
decor_sources = tuple(bpy.data.collections["07 Holiday decoration"].objects)
scene = bpy.data.scenes.new("Left Alone v8 | Reference rebuilt first floor")
bpy.context.window.scene = scene


def group(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


shell, garage, mud, hall, kitchen, dining, living, garden, ceiling, doors, lights = [
    group(label) for label in
    ("Architecture","01 Workshop","02 Mudroom","03 Entrance hall","04 Kitchen","05 Dining",
     "06 Fireplace lounge","Winter setting","Ceiling and stair head openings","Door leaves","Lighting and cameras")
]
upper_flights=group("Upper stair treads beyond cut line")
model_groups=(shell,garage,mud,hall,kitchen,dining,living,garden,ceiling,doors,upper_flights)


def mat(name):
    return bpy.data.materials[name]


def color(name,rgb,rough=.58,emission=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=(*rgb,1)
    bs.inputs["Roughness"].default_value=rough
    if emission:
        bs.inputs["Emission Color"].default_value=(*rgb,1)
        bs.inputs["Emission Strength"].default_value=emission
    m.diffuse_color=(*rgb,1)
    return m


paint=mat("Foyer warm ivory paint")
oak=mat("Walnut")
clay=color("V8 ochre limewash",(.63,.434,.265))
cream=mat("Ivory painted wood")
brick=mat("Red brick and recessed mortar")
limestone=mat("Limestone trim")
night=mat("Black painted shutters and steel")
snow=mat("Snow")
maple=mat("Old honey oak planks")
tile=mat("Cream and sage checker")
stone=mat("Workshop limestone square pavers")
lace=color("V8 amber window interior",(.62,.325,.12),.37,.58)
glassblue=color("V8 rear winter glass",(.18,.31,.55),.28,.12)
bulb=mat("Warm holiday lights")
bronze=mat("Aged brass")
rug=mat("Crimson rug lattice")
pine=mat("Oiled caramel oak")
cloth=mat("Deep garnet tartan")
green=[mat(f"Fir green {n}") for n in range(3)]
placements={}


def mesh(c,name,points,faces,m,uv=None):
    data=bpy.data.meshes.new(name)
    data.from_pydata([Vector(p)*STUD for p in points],[],faces)
    data.update()
    ob=bpy.data.objects.new(name,data)
    c.objects.link(ob)
    data.materials.append(m)
    if uv:
        layer=data.uv_layers.new(name="Surface UV")
        for p in data.polygons:
            axes=[k for k in range(3) if k!=max(range(3),key=lambda j:abs(p.normal[j]))]
            for index in p.loop_indices:
                coord=points[data.loops[index].vertex_index]
                layer.data[index].uv=tuple(coord[axis]/uv[i] for i,axis in enumerate(axes))
    return ob


def box(c,name,at,size,m,edge=0,angle=0,uv=None):
    rotation=Matrix.Rotation(angle,3,"Z")
    points=[Vector(at)+rotation@Vector(tuple(s*v*.5 for s,v in zip(size,p))) for p in CUBE]
    ob=mesh(c,name,points,FACES,m,uv)
    if edge:
        mod=ob.modifiers.new("Rounded edges","BEVEL")
        mod.width=min(edge,min(size)*.24)*STUD
        mod.segments=2 if edge>=.08 else 1
    return ob


def ellipse(c,name,at,size,m,segments=10):
    # Closed latitude rings with shared poles.
    x,y,z=at
    rx,ry,rz=size
    verts=[(x,y,z-rz)]
    for j in range(1,6):
        theta=math.pi*j/6
        for i in range(segments):
            phi=math.tau*i/segments
            verts.append((x+rx*math.sin(theta)*math.cos(phi),
                          y+ry*math.sin(theta)*math.sin(phi),z-rz*math.cos(theta)))
    verts.append((x,y,z+rz))
    faces=[(0,1+(i+1)%segments,1+i) for i in range(segments)]
    for j in range(4):
        a=1+j*segments
        faces.extend((a+i,a+(i+1)%segments,a+segments+(i+1)%segments,a+segments+i)
                     for i in range(segments))
    a=1+4*segments
    faces.extend((a+i,a+(i+1)%segments,len(verts)-1) for i in range(segments))
    obj=mesh(c,name,verts,faces,m)
    for face in obj.data.polygons:
        face.use_smooth=True
    return obj


def transfer(c,label,prefix,old,new=(),scale=(1,1,1),angle=0,items=None,where=None):
    objects=items if items is not None else sources
    new=new or old
    pose=Matrix.Translation(Vector(new)*STUD)@Matrix.Rotation(angle,4,"Z")@Matrix.Diagonal((*scale,1))@Matrix.Translation(-Vector(old)*STUD)
    matches=[]
    for source in objects:
        if not source.name.startswith(prefix) or where and not where(source):
            continue
        part=source.copy()
        c.objects.link(part)
        part.name=f"V8 {source.name}"
        part.matrix_world=pose @ source.matrix_world
        matches.append(part)
    if not matches:
        raise RuntimeError(f"No source objects for {label}")
    placements[label]={"from":old,"to":new,"parts":len(matches)}
    return matches


def point(name,at,watts,rgb,size=2,area=False):
    data=bpy.data.lights.new(name,"AREA" if area else "POINT")
    data.energy=watts
    data.color=rgb
    if area:
        data.shape="DISK"
        data.size=size*STUD
    else:
        data.shadow_soft_size=size*STUD
    o=bpy.data.objects.new(name,data)
    lights.objects.link(o)
    o.location=Vector(at)*STUD
    return o


def slab(c,name,bounds,z,m,depth=.72,uv=None):
    x0,y0,x1,y1=bounds
    return box(c,name,((x0+x1)/2,(y0+y1)/2,z-depth/2),(x1-x0,y1-y0,depth),m,uv=uv)


def section(c,name,xyz0,xyz1,thick,m,edge=.025):
    a,b=Vector(xyz0),Vector(xyz1)
    obj=box(c,name,(0,0,0),(thick,thick,(b-a).length),m,edge)
    obj.location=(a+b)*.5*STUD
    obj.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
    return obj


def wall(c,name,a,b,top,m,holes=(),thickness=.82,bottom=BASE,lining=None):
    a,b=Vector(a),Vector(b)
    d=(b-a).normalized()
    length=(b-a).length
    angle=math.atan2(d.y,d.x)
    def span(lo,hi,z0,z1):
        if hi-lo<.02 or z1-z0<.02:
            return
        q=a+d*((lo+hi)/2)
        box(c,name,(*q,(z0+z1)/2),(hi-lo,thickness,z1-z0),m,angle=angle,
            uv=(7.8,3.05) if m==brick else None)
        if lining:
            normal=Vector((-d.y,d.x))
            q+=normal*(thickness/2+.045)
            box(c,name+" inner plaster",(*q,(z0+z1)/2),(hi-lo,.086,z1-z0),lining,angle=angle)
    cursor=0
    for u,w,lo,hi in sorted(holes):
        assert u-w/2>=cursor-.001 and u+w/2<=length+.001,(name,u,w,cursor,length)
        span(cursor,u-w/2,bottom,top)
        span(u-w/2,u+w/2,bottom,lo)
        span(u-w/2,u+w/2,hi,top)
        cursor=u+w/2
    span(cursor,length,bottom,top)


def arch(c,name,x,y,w,spring,rise,top,angle=0,m=paint,solid=True,base=BASE):
    count=28
    dz=.45
    ca,sa=math.cos(angle),math.sin(angle)
    def p(xx,yy,z):
        return x+xx*ca-yy*sa,y+xx*sa+yy*ca,z
    def contour(delta):
        return [((w/2+delta)*math.cos(math.pi*i/count),spring+(rise+delta)*math.sin(math.pi*i/count))
                for i in range(count+1)]
    inner=contour(0)
    if solid:
        pts=[p(u,v,z) for v in (-dz,dz) for xx,zz in inner for u,z in ((xx,zz),(xx,top))]
        n=(count+1)*2
        faces=[(0,n,n+1,1),(n-2,n-1,2*n-1,2*n-2)]
        for i in range(0,n-2,2):
            faces.extend([(i,i+1,i+3,i+2),(n+i+2,n+i+3,n+i+1,n+i),
                          (i,n+i,n+i+2,i+2),(i+3,n+i+3,n+i+1,i+1)])
        mesh(c,name+" masonry arch above opening",pts,faces,m)
    for side in (-1,1):
        radii=[(0,.461),(.12,.565),(.27,.598),(.38,.52),(.54,.466)]
        pts=[p(u,side*depth,z) for j in range(count+1) for of,depth in radii
             for u,z in [contour(of)[j]]]
        n=len(radii)
        faces=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(count) for i in range(n-1)]
        if side>0:
            faces=[f[::-1] for f in faces]
        mesh(c,name+" molded arch face",pts,faces,cream)
        for s in (-1,1):
            box(c,name+" casing",p(s*(w/2+.26),side*.51,(base+spring)/2),
                (.52,.24,spring-base),cream,.07,angle)
            box(c,name+" paneled base",p(s*(w/2+.26),side*.57,base+.39),(.70,.30,.76),cream,.07,angle)
            box(c,name+" spring cap",p(s*(w/2+.26),side*.55,spring),(.70,.30,.26),cream,.035,angle)


def arcade(c,name,x0,x1,y,items,h=11.85):
    wall(c,name,(x0,y),(x1,y),h,clay,[(x-x0,w,BASE,h) for x,w,_,_ in items],thickness=.90)
    for x,w,spring,rise in items:
        if spring:
            arch(c,name,x,y,w,spring,rise,h)


def window(c,name,x,y,w=6.2,lo=3.0,height=6.15,front=False):
    pane=lace if front else glassblue
    box(c,name+" colored pane",(x,y,lo+height/2),(w,.052,height),pane)
    for side in (-1,1):
        box(c,name+" jamb",(x+side*(w/2+.12),y-.04,lo+height/2),(.28,.30,height+.28),cream,.038)
        if front:
            xx=x+side*(w/2+.76)
            box(c,name+" black raised shutter",(xx,y-.47,lo+height/2),(1.01,.31,height+.17),night,.065)
            for j in range(10):
                box(c,name+" shutter louver",(xx,y-.655,lo+.36+j*(height-.68)/9),(.82,.055,.10),night)
    for frac in (-.168,.168):
        box(c,name+" mullion",(x+w*frac,y-.105,lo+height/2),(.097,.12,height),cream,.012)
    for frac in (0,.333,.666,1):
        box(c,name+" transom",(x,y-.069,lo+frac*height),(w,.124,.104),cream,.013)
    for z in (lo-.13,lo+height+.16):
        box(c,name+" limestone header or sill",(x,y-.11,z),(w+.83,.65,.31),limestone,.05)


def floorplan():
    for bounds in [(-50,-26.5,-30,33.8),(-27.6,-34,30,-26.5),(-30,-26.5,71,33.8),
                   (-41.5,33.8,49.2,57)]:
        slab(shell,"Tongue and groove main floor",bounds,BASE,maple,uv=(9.5,5.3))
    slab(garage,"Garage stone tiles",(-74,-21,-50,33.8),BASE,stone,uv=(5.1,5.1))
    slab(kitchen,"Kitchen olive and cream diamond grid",(-40.77,27.0,-7.10,56.55),.551,tile,.05,(4.65,4.65))
    # Butt-joined first-floor perimeter, with distinct forward steps at the
    # garage, side wings and central entrance.
    perimeter=[
        ((-74,-21),(-50,-21),[(12.0,19.4,BASE,10.25)]),
        ((-50,-21),(-50,-26.5),[]),
        ((-50,-26.5),(-27.6,-26.5),[(10.0,6.1,3.1,9.5)]),
        ((-27.6,-26.5),(-27.6,-34),[]),
        ((-27.6,-34),(30,-34),[(10.0,6.7,3.1,9.5),(27.6,11.8,BASE,10.8),(46.2,6.7,3.1,9.5)]),
        ((30,-34),(30,-26.5),[]),
        ((30,-26.5),(71,-26.5),[(11.3,5.9,3.1,9.5),(27.9,6.3,3.1,9.5)]),
        ((71,-26.5),(71,33.8),[(48,6.2,3.30,9.45)]),
        ((71,33.8),(49.2,33.8),[]),
        ((49.2,33.8),(49.2,57),[]),
        ((49.2,57),(-41.5,57),[(18.7,9.8,4.50,11.3),
                               (49.2,12.6,BASE,10.5),(70.8,7.7,5.4,10.6)]),
        ((-41.5,57),(-41.5,33.8),[]),
        ((-41.5,33.8),(-74,33.8),[]),
        ((-74,33.8),(-74,-21),[(8.8,8.5,BASE,9.8)]),
    ]
    for a,b,holes in perimeter:
        # Shorten the vertical wall runs to meet the edge of the transverse
        # ones, so the sections have a single visible face at their joints.
        if a[0]==b[0]:
            sign=1 if b[1]>a[1] else -1
            a=(a[0],a[1]+.411*sign)
            b=(b[0],b[1]-.411*sign)
            holes=[(u-.411,w,lo,hi) for u,w,lo,hi in holes]
        else:
            sign=1 if b[0]>a[0] else -1
            a=(a[0]-.410*sign,a[1])
            b=(b[0]+.410*sign,b[1])
            holes=[(u+.410,w,lo,hi) for u,w,lo,hi in holes]
        wall(shell,"Exterior red brick",a,b,TOP,brick,holes,lining=clay)
        wall(shell,"Slate section cap",a,b,TOP+.31,night,thickness=.95,bottom=TOP+.015)
    for x,y,w in [(-40,-26.5,6.1),(-17.6,-34,6.7),(18.6,-34,6.7),(41.3,-26.5,5.9),(57.9,-26.5,6.3)]:
        window(shell,"Front sash",x,y-.42,w,3.10,6.40,front=True)
    for x,w,lo,hi in [(-21.6,7.7,5.4,10.6),(30.5,9.8,4.50,11.3)]:
        window(shell,"Rear sash",x,57-.43,w,lo,hi-lo)
    # Garage access arch is crosswise to the street and visible at the near
    # front corner of the adjoining mudroom.
    wall(garage,"Workshop flat divider",(-45.5,-20.55),(-45.5,10.99),10.6,clay,thickness=.90)
    arcade(garage,"Workshop crosswise entry",-58.2,-45.96,11.45,[(-51.8,10.30,5.31,5.13)],12.28)
    wall(garage,"Workshop alcove west return",(-58.2,11.91),(-58.2,18.35),9.3,clay,thickness=.90)
    wall(garage,"Workshop alcove rear return",(-57.74,18.35),(-50.0,18.35),9.3,clay,thickness=.90)
    wall(garage,"Workshop rear divider",(-50.0,18.8),(-50.0,33.39),10.2,clay,thickness=.90)
    # Mudroom connects to the kitchen beside the coat niche.
    arcade(mud,"Mudroom back partition",-49.54,-30,22.0,[(-40.9,10.9,5.60,3.36)],11.85)
    wall(mud,"Mudroom hall wall",(-30,-26.07),(-30,22),11.5,clay,
         [(22.1,9.1,BASE,11.5)],thickness=.90)
    arch(mud,"Mudroom to foyer arch",-30,-3.97,9.1,5.5,3.05,11.5,math.pi/2)
    arcade(hall,"Foyer back arcade",-29.54,29.54,16.0,
           [(-21.2,8.8,0,0),(0,18.7,6.62,2.60),(21.2,8.8,0,0)],12.65)
    for x in (-8.65,8.65):
        wall(hall,"Rear passage short side return",(x,16.47),(x,29.0),10.2,clay,thickness=.72)
    wall(living,"Hall and lounge partition",(30,-26.07),(30,14.15),11.7,clay,
         [(9.3,9,BASE,11.7),(27.1,9.1,BASE,11.7)],thickness=.90)
    for y in (-16.77,1.03):
        arch(living,"Side lounge access",30,y,9,5.45,3.04,11.7,math.pi/2)
    arcade(living,"Paired lounge arches",30.46,61.15,14.15,[(36.7,10.3,5.65,3.09),(55.3,10.3,5.65,3.09)],11.86)
    wall(dining,"Rear reading bay to dining return",(49.2,14.61),(49.2,33.39),11.8,clay,
         [(9.3,9.4,BASE,11.8)],thickness=.81)
    arch(dining,"Dining short return arch",49.2,23.91,9.4,5.5,3.1,11.8,math.pi/2)
    # Ceiling sections in an assembled view. Both independent flights have
    # an open vertical shaft through the ceiling near their top landings.
    for bounds in [(-49.5,-26,-25.6,33.39),(-16.8,-33.55,16.8,33.39),
                   (25.6,-26,70.55,33.39),(-41.05,33.39,48.75,56.54),
                   (-25.6,-33.55,-16.8,.62),(16.8,-33.55,25.6,.62),
                   (-25.6,28.8,-16.8,33.39),(16.8,28.8,25.6,33.39),
                   (-73.55,-20.55,-50.45,33.39)]:
        slab(ceiling,"Painted ceiling section",bounds,13.66,paint,.44)


def stairs():
    for x in (-21.2,21.2):
        stair_flight(hall,x,.62,20.55,BASE,9.95,15)
        slab(hall,"Intermediate stair landing",(x-4.27,20.55,x+4.27,22.02),9.95,maple,.57,(9.5,5.3))
        stair_flight(upper_flights,x,22.02,28.8,9.95,14,6)
        slab(upper_flights,"Upper landing stair threshold",(x-4.35,28.8,x+4.35,33.20),14,maple,.64,(9.5,5.3))


def stair_flight(c,x,y0,y1,z0,z1,n):
    run=(y1-y0)/n
    rise=(z1-z0)/n
    for step in range(n):
        y=y0+run*(step+.5)
        top=z0+(step+1)*rise
        box(c,"Oak joinery stair tread",(x,y,top-.72/2),(8.05,run,.72),oak,.027)
        box(c,"Garnet runner on stair tread",(x,y,+top+.029),(4.96,run-.022,.050),rug,uv=(1.54,1.28))
        box(c,"Garnet runner on stair riser",(x,y-run/2-.018,top-rise/2),
            (4.96,.032,rise-.013),rug,uv=(1.54,1.28))
    for side in (-1,1):
        xx=x+side*4.22
        section(c,"Ivory sloped stringer",(xx,y0,z0+.42),(xx,y1,z1+.36),.39,cream)
        section(c,"Stair dark wood handrail",(xx,y0,z0+3.40),(xx,y1,z1+3.35),.37,oak,.07)
        for i in range(n):
            t=(i+.45)/n
            y=y0+t*(y1-y0)
            z=z0+(z1-z0)*t
            box(c,"Ivory stair baluster",(xx,y,z+1.70),(.18,.18,2.94),cream,.048)
            ellipse(c,"Turned stair spindle",(xx,y,z+1.12),(.142,.142,.45),cream,8)
        for y,z in [(y0,z0),(y1,z1)]:
            box(c,"Squared ivory stair newel",(xx,y,z+1.70),(.62,.62,3.40),cream,.10)
            box(c,"Newel overhanging wood cap",(xx,y,z+3.45),(.78,.76,.18),oak,.05)
            ellipse(c,"Turned newel cap",(xx,y,z+3.61),(.24,.24,.23),oak,12)


def local_pos(obj):
    # Sculpted profiles start at world origin. Use their actual geometry to
    # classify repeated fixtures by room in the V7 artwork library.
    return sum((obj.matrix_world @ Vector(v) for v in obj.bound_box), Vector()) / (8*STUD)


def furnishings():
    transfer(garage,"Workbench and tool board",
             ("Workshop rear honey toolboard","Workshop rear workbench","Workshop mortised bench",
              "Workshop bench apron","Workshop bench lower shelf","Workshop colored storage","Workshop bin metal pull",
              "Workshop forged hanging tool","Workshop wood tool handle","Workshop mallet head","Workshop open wrench jaws",
              "Workshop circular tool head","Workshop bench vise","Workshop plain stool","Workshop pendant"),
             (-63.4,-15.6,.5),(-63.5,29.15,.5),(1.03,1,1))
    transfer(garage,"Workshop side shelving",("Workshop open side storage","Paper storage label"),
             (-80.4,-22,.5),(-72.55,12.4,.5),(1,1,1),
             where=lambda o: local_pos(o).x<-78.9)
    transfer(mud,"Oak entry bench and coats",
             ("Mudroom tongue and groove","Mudroom coat panel","Mudroom turned oak",
              "Mudroom bench foot","Mudroom coat hook","Mudroom brass peg","Mudroom wool","Mudroom dark coat buttons"),
             (-43.4,5.75,.5),(-40.9,25.25,.5),(.83,.90,.96))
    transfer(mud,"Sideboard lamp",("Mudroom oak lamp cabinet","Mudroom lamp brass","Mudroom lamp pleated","Mudroom lamp glass"),
             (-31.4,-4.5,.5),(-33.4,17.75,.5),(1.04,1,1))
    transfer(mud,"Patterned mudroom runner","Mudroom garnet runner",(-40,-22,.5),(-39.5,4.70,.5),(.69,.81,1))
    transfer(mud,"Small side cubby",("Mudroom left cubby","Paper storage label"),
             (-51.68,2.2,.5),(-47.75,20.8,.5),where=lambda o: -53<local_pos(o).x<-50 and abs(local_pos(o).y-2.2)<2.2)
    for x in (-44.7,-36.8):
        box(mud,"Coat recess oak return",(x,27.40,4.43),(.22,2.2,7.85),oak,.047)
    box(mud,"Coat recess rear casing",(-40.9,28.27,4.72),(7.91,.24,8.43),oak,.046)
    partition_wainscot(mud,-33.9,-30.65,21.46)

    transfer(hall,"Entrance rug","Foyer handwoven medallion",(0,-36,.5),(.55,1.90,.5),(.85,.83,1))
    transfer(hall,"Round pedestal and poinsettias",
             ("Foyer round pedestal","Foyer glazed flower","Poinsettia"),(0,-36,.5),(.42,6.25,.5),(1.27,1.23,1.13))
    transfer(hall,"Paired chests, pictures, lamps",
             ("Hall gilt winter picture","Hall side lamp chest","Foyer candle lamp"),
             (0,8.27,.5),(0,15.45,.5),(.80,1,1))
    transfer(hall,"Lighted classical crown chandelier",
             ("Foyer crown","Foyer chandelier","Foyer opal","Foyer warm candle","Foyer ceiling canopy"),
             (0,-34,10.5),(.25,11.9,9.97),(1.40,1.36,1))
    for a,b in [(-15.7,-9.85),(9.85,15.7)]:
        partition_wainscot(hall,a,b,15.52)

    # Anchor each kitchen section separately. The sink and reel windows now
    # share an axis. The return places the four burners on the left.
    rear_kitchen()
    transfer(kitchen,"Centered sink tap","Kitchen tap",
             (-42,50,.5),(-21.6,53.48,.5),(1,1,1))
    transfer(kitchen,"Left stove and sage return",
             ("Sage side base","Kitchen return counter","Kitchen return backsplash","Kitchen herb green upper return",
              "Kitchen cast iron cooktop","Cast iron burner","Kitchen left oven-side open kitchen rack"),
             (-50.0,44,.5),(-38.55,48.7,.5),(.92,1.02,1))
    transfer(kitchen,"Right tall pantry",
             ("Kitchen right tall open pantry","Kitchen pantry crown","Kitchen pantry plinth",
              "Kitchen pantry glazed jar","Kitchen pantry paper label"),
             (-16.35,50.7,.5),(-8.15,52.55,.5),(.81,1,1),where=lambda o: local_pos(o).x>-21)
    transfer(kitchen,"Left pantry crockery",("Kitchen pantry glazed jar","Kitchen pantry paper label"),
             (-51.2,36.4,.5),(-39.65,40.95,.5),(.92,1.02,1),where=lambda o: local_pos(o).x<-45)
    transfer(kitchen,"Three stools, island, fruit and pendant",
             ("Sage kitchen island","Cream island worktop","Island antique copper bowl","Island red winter fruit",
              "Kitchen centered island pendant"),(-30,33,.5),(-20.5,45.0,.5),(1.06,1.13,1))
    chair=("Upholstered dining chair","Dining chair leg","Dining chair finial","Curved top chair slat")
    transfer(kitchen,"Three island seats",chair,(-30,33,.5),(-20.5,45.0,.5),(1.06,1.13,1),
             where=lambda o: local_pos(o).x<-24 and 26<local_pos(o).y<31)
    transfer(kitchen,"Kitchen window curtains","Kitchen linen curtain",(-42,53.05,.5),(-21.6,56.35,2.0),(1.22,1,.92))

    transfer(dining,"Dining table, rug, six seats and chandelier",
             ("Dining oak dining table","Dining room woven border","Dining low flower","Dining bouquet",
              "Dining small red bouquet","Dining chandelier",*chair),
             (34.1,34.8,.5),(32.9,46.2,.5),(1.27,1.05,1),
             where=lambda o: local_pos(o).x>18)
    transfer(dining,"Walnut hutch and nine displayed plates",
             ("Dining paneled walnut buffet","Dining hutch ","Dining displayed","Dining platter inset"),
             (26,52.90,.5),(14.4,55.55,.5),(.96,1,1.07))
    transfer(dining,"Dining corner ficus","Dining corner", (50.5,47.2,.5),(44.5,53.05,.5),(1.10,1,1.30))
    transfer(dining,"Dining window curtains","Dining long cream drape",(42,53,.5),(30.5,56.30,.5),(1.65,1,1.03))
    transfer(dining,"Yard door potted foliage","Garden hall pot",(7.29,52.5,.5),(8.35,54.10,.5),(1.18,1.18,1.2))
    partition_wainscot(dining,18.7,47.5,56.52)

    transfer(living,"Low walnut bookshelf between arches",
             ("Lounge walnut room-divider","Lounge walnut bookcase","Lounge bookcase lamp",
              "Lounge bookcase small planter","Lounge planter wax leaf"),
             (39.95,1.30,.5),(44.8,8.42,.5),(1.20,1.00,1.04))
    transfer(living,"Lounge wall bookshelf","Wall bookcase",(51.35,-12.8,.5),(69.72,19.5,.5),(1,1,1.02))
    transfer(living,"Knee-height coffee table and decor",
             ("Pine coffee table","Lounge coffee service","Lounge coffee table book"),
             (44.9,-33.55,.5),(52.4,3.06,.5),(1.10,1.18,1))
    transfer(living,"Woven fireside rug","Living room woven border",(41.05,-32.3,.5),(58.5,3.5,.5),(1.28,1.48,1))
    transfer(living,"Fireplace surround, stockings and original garland",
             ("Fireplace chimney","Fireplace dark","Fireplace stone jamb","Mantel turned","Holiday stocking",
              "Mantel evergreen","Hearth split","Hearth amber","Fireplace outer","Fireplace cream mantel",
              "Fireplace dark hearth","Lounge mantel","Mantel scarlet stocking","Fireplace carved","Lounge stocking"),
             (52.29,-31.7,.5),(70.15,7.53,.5),(.99,1.29,1.21))
    transfer(living,"Lounge Christmas tree",("Fir trunk","Fir branch layer","Christmas light"),
             (47,-16,0),(64.65,18.6,BASE),(1.19,1.16,1.23),items=decor_sources,
             where=lambda o: abs(local_pos(o).x-47)<6 and abs(local_pos(o).y+16)<6.6)
    transfer(living,"Wrapped tree gifts","Living room wrapped gifts",(45,-21,.5),(62.2,19.1,.5))
    transfer(living,"Fireplace end table and linen lamp",("Living end table","Living linen lamp"),
             (48,-38,.5),(67.35,-7.15,.5),(1.13,1.12,1.15))
    sectional()


def partition_wainscot(c,lo,hi,y):
    n=max(2,round((hi-lo)/2.18))
    for i in range(n):
        x=lo+(hi-lo)*(i+.5)/n
        box(c,"Ivory wainscot recessed field",(x,y,1.72),((hi-lo)/n-.13,.21,2.32),paint,.08)
        box(c,"Ivory shaped panel molding",(x,y-.127,1.70),((hi-lo)/n-.55,.10,1.73),cream,.06)
    for z,h in ((.77,.54),(2.87,.17),(3.0,.12)):
        box(c,"Ivory continuous picture rail",((lo+hi)/2,y-.09,z),(hi-lo,.28,h),cream,.04)


def sectional():
    # The reference's back and right return form a shallow L beside the
    # coffee table, so the exposed seat reads in the frontal cutaway.
    for x,y,w,d in ((58.8,-2.2,15.1,3.58),(64.72,1.7,3.28,5.3)):
        box(living,"Sectional oak kick rail",(x,y,1.016),(w,d,1.02),oak,.19)
        box(living,"Sectional upholstered base",(x,y,1.55),(w,d,.85),cloth,.29,uv=(2.1,2.2))
    box(living,"Sectional shaped garnet back",(58.8,-3.65,2.92),(14.45,.88,1.92),cloth,.34,uv=(2.05,2.1))
    box(living,"Sectional shaped garnet right back",(66.05,1.74,2.94),(.81,5.60,1.89),cloth,.34,uv=(2.05,2.1))
    box(living,"Lounge rounded arm",(51.85,-2.12,2.12),(.84,3.60,1.38),cloth,.33,uv=(2.05,2.1))
    for x in (54.52,57.92,61.30):
        box(living,"Loose tartan seat cushion",(x,-1.98,2.01),(3.18,2.45,.81),cloth,.32,uv=(2.05,2.1))
    box(living,"Return separate seat cushion",(64.68,1.09,2.01),(2.42,2.95,.81),cloth,.30,uv=(2.05,2.1))
    linen=mat("Warm lamp linen")
    for x,y,a in ((53.12,-2.93,-.13),(62.88,-2.37,.11),(65.02,3.15,.30)):
        ob=box(living,"Loose embroidered throw pillow",(0,0,0),(1.03,.70,1.29),linen,.25)
        ob.location=Vector((x,y,2.96))*STUD
        ob.rotation_euler=(.10,-.22,a)


def doorway():
    # Panel leaves are independent objects, parented as intact groups so
    # they can be articulated for an eventual gameplay implementation.
    entry=group("Front paneled entry leaf")
    doors.children.link(entry)
    scene.collection.children.unlink(entry)
    box(entry,"Black walnut front door leaf",(0,-34.10,5.45),(8.12,.48,9.87),oak,.10)
    for x in (-1.91,1.91):
        for z in (2.58,7.65):
            box(entry,"Recessed front-door raised field",(x,-34.37,z),(3.23,.19,4.40),pine,.12)
    for x in (-4.27,4.27,-5.57,5.57):
        box(shell,"Entry ivory post and sidelight mullion",(x,-34.53,5.55),(.32,.65,10.27),cream,.04)
    for x in (-4.91,4.91):
        box(shell,"Entry warm narrow sidelight",(x,-34.35,5.46),(1.02,.16,9.25),lace)
        for z in (2.3,4.5,6.8,9):
            box(shell,"Sidelight brass glazing grille",(x,-34.45,z),(1.02,.12,.09),cream)
    ellipse(entry,"Front door brass turn knob",(2.92,-34.54,4.86),(.18,.19,.18),bronze)
    for i in range(30):
        a=math.tau*i/30
        x,z=1.44*math.cos(a),7.52+1.42*math.sin(a)
        ellipse(entry,"Wreath cedar cluster",(x,-34.65,z),(.33,.20,.31),green[i%3],8)
    for side in (-1,1):
        ellipse(entry,"Front wreath red velvet bow",(side*.31,-34.89,6.45),(.38,.18,.19),mat("Christmas fabric"),8)
    for x in (-7.0,7.0):
        box(shell,"Portico pale Tuscan column",(x,-38.12,5.38),(.71,.76,9.29),cream,.105)
        box(shell,"Portico limestone squared plinth",(x,-38.12,.93),(1.25,1.30,.70),limestone,.059)
        box(shell,"Portico classical column cap",(x,-38.12,10.10),(1.20,1.26,.40),cream,.060)
        for j in range(21):
            a=j*.71
            xx,yy=x+.34*math.cos(a),-38.12+.38*math.sin(a)
            ellipse(shell,"Portico spiral cedar ribbon",(xx,yy,1.3+j*.402),(.30,.24,.30),green[j%3],8)
            if j%2==0:
                ellipse(shell,"Portico fairy bulb",(xx,yy-.12,1.30+j*.402),(.095,.095,.095),bulb,8)
    box(shell,"Portico three fascia molding",(0,-36.4,10.52),(15.8,4.18,.59),cream,.113)
    mesh(shell,"Ivory portico triangular tympanum",[(-8,-38.65,10.75),(8,-38.65,10.75),(0,-38.65,13.93),
         (-8,-34.20,10.75),(8,-34.20,10.75),(0,-34.20,13.93)],[(0,1,2),(3,5,4),(0,3,4,1),(0,2,5,3),(1,4,5,2)],cream)
    for sign in (-1,1):
        section(shell,"Portico raking edge", (0,-38.75,14.01),(sign*8.14,-38.75,10.78),.42,limestone)
    for z,y,w in ((.32,-39.89,16.6),(.56,-38.80,15.9)):
        slab(shell,"Front chiseled stone step",(-w/2,y-1.0,w/2,y+1.0),z,limestone,.31)
    for x in (-9.75,9.75, -72.2, -51.65):
        y,z=(-35.05,7.55) if abs(x)<11 else (-21.88,7.45)
        street_lamp(x,y,z)
    # Garden French panel set matches the bright scene in its resting pose.
    for i,x in enumerate((-4.75,0,4.75)):
        w=4.25
        box(doors,"Back French door ivory wood", (x,56.88,5.39),(w,.18,9.65),cream,.095)
        box(doors,"Back French door inset glazing",(x,56.755,6.39),(w-.75,.075,6.43),glassblue,.04)
        for dx in (-.56,.56):
            box(doors,"Rear door divided light mullion",(x+dx,56.70,6.39),(.12,.12,6.43),cream)
        for z in (4.77,6.39,7.99):
            box(doors,"Rear door divided light cross rail",(x,56.69,z),(w-.50,.11,.13),cream)
        ellipse(doors,"Rear French brass pull",(x+.9,56.62,4.07),(.14,.14,.16),bronze,8)
    # Curved garage header and fanlight fit a rectangular structural opening
    # with the closed wooden door covering the remainder.
    box(doors,"Garage paneled sectional door",(-62,-21.13,5.43),(19.4,.53,9.83),cream,.085)
    for row in range(3):
        for i in range(6):
            x=-62+(i-2.5)*3.07
            box(doors,"Garage raised wood sections",(x,-21.42,1.79+row*2.08),(2.91,.14,1.87),limestone,.09)
    for i in range(7):
        w=2.50
        x=-62+(i-3)*2.69
        rise=1.32*math.sqrt(max(0,1-((x+62)/9.7)**2))
        box(doors,"Garage fanlight glazed lites",(x,-21.45,8.15+rise*.20),(w,.12,1.35+rise*.46),lace,.035)
        box(doors,"Garage fanlight lower mullion",(x,-21.49,8.10),(.10,.12,1.64),cream)
    arch(doors,"Arched carriage lintel",-62,-20.95,19.43,8.87,1.60,12.9,solid=False)


def street_lamp(x,y,z):
    box(shell,"Carriage lantern lens",(x,y,z),(.64,.58,1.13),lace,.08)
    for dx in (-.31,.31):
        box(shell,"Carriage lantern wrought edge",(x+dx,y-.29,z),(.079,.081,1.20),night,.014)
    box(shell,"Carriage lantern top cap",(x,y,z+.61),(.87,.79,.21),night,.045)
    box(shell,"Carriage lantern base trim",(x,y,z-.59),(.74,.68,.15),night,.034)
    point("Facade lantern glow",(x,y-.47,z),72,(1,.57,.25),1.35)


def rear_kitchen():
    sage=mat("Kitchen paneled sage")
    stained=pine
    for i in range(6):
        x=-35.20+i*4.26
        box(kitchen,"Rear sage lower cupboard joinery",(x,53.87,2.15),(4.24,2.80,3.30),sage,.09)
        box(kitchen,"Recessed standing shaker cupboard panel",(x,52.39,2.14),(3.72,.18,2.65),sage,.13)
        ellipse(kitchen,"Cupboard brass button",(x+1.24,52.235,2.55),(.115,.095,.115),bronze,8)
    a,b=-37.42,-11.66
    u,v=-23.24,-19.96
    z=3.96
    for x0,y0,x1,y1 in [(a,52.22,u,55.44),(v,52.22,b,55.44),
                         (u,52.22,v,52.63),(u,54.59,v,55.44)]:
        slab(kitchen,"Seamed cream worktop around sink",(x0,y0,x1,y1),z+.15,limestone,.24)
    box(kitchen,"Inset dark sink basin",(-21.60,53.61,3.77),(3.28,1.95,.15),mat("Warm brushed nickel"),.06)
    box(kitchen,"Rear stone splash course",(-24.54,55.47,4.47),(25.8,.14,.73),cream,.036)
    for x,w in [(-33.3,6.82),(-14.78,6.12)]:
        box(kitchen,"Framed upper cabinet",(x,55.95,8.19),(w,1.34,3.33),sage,.11)
        box(kitchen,"Upper cabinet cornice",(x,55.96,9.95),(w+.30,1.48,.23),stained,.07)
        for i in (-1,1):
            xx=x+i*w*.25
            box(kitchen,"Sage upper raised panel",(xx,55.21,8.19),(w*.43,.15,2.67),sage,.11)
            ellipse(kitchen,"Upper cabinet brass handle",(xx+i*w*.11,55.06,8.05),(.095,.08,.095),bronze,8)
    for i,x in enumerate((-36.1,-34.8,-32.0,-15.4,-13.8)):
        r=(.33,.37,.24,.34,.32)[i]
        box(kitchen,"Flour crock ceramic body",(x,54.63,4.41),(r*2,r*2,.65),
            cream if i%2 else mat("Brushed kitchen copper"),.12)
        ellipse(kitchen,"Crock rounded lid",(x,54.63,4.77),(r*.92,r*.92,.14),cream,10)


def winter_setting():
    slab(garden,"Winter foundation lot",(-142,-104,132,127),-.02,snow,.81)
    pavement=mat("Snow swept pavement")
    slab(garden,"Garage winter drive",(-74,-92,-49.9,-21.5),.045,pavement,.065)
    slab(garden,"Front herringbone approach",(-7.90,-83,7.90,-40.95),.06,limestone,.075)
    for row in range(15):
        for col in range(8):
            y=-71+row*1.98
            x=-6.95+col*1.97+(row%2)*.19
            box(garden,"Path individually laid brick",(x,y,.13),(1.90,1.88,.080),
                brick if (col+row)%4 else limestone,.035,uv=(7.8,3.05))
    slab(garden,"Raised rear stone terrace",(-69,34.35,-41.55,66.25),5.68,pavement,.45)
    for row in range(12):
        for col in range(9):
            x,y=-67.62+col*2.94,35.62+row*2.53
            box(garden,"Rear terrace dressed paver",(x,y,5.75),(2.84,2.43,.10),
                limestone if (row+col)%3!=1 else pavement,.032)
    for x in (-67.9,-43.2):
        box(garden,"Stone pier under terrace",(x,64.75,2.91),(1.37,1.35,5.49),limestone,.07)
    transfer(garden,"Rear terrace table",
             ("Terrace table","Upholstered dining chair","Dining chair leg","Dining chair finial","Curved top chair slat"),
             (-34,72,.14),(-54.5,47.8,5.81),items=yard_sources,where=lambda o:-45<local_pos(o).x<-24 and 67<local_pos(o).y<77)
    for n in range(9):
        for x,y in [(-72.07,35.25),(73.0,36.2)]:
            z=.63*(n+1)
            box(garden,"Garden ice-dusted stair",(x,y+1.09*n,z-.29),(6.0,1.08,.58),limestone,.072)
            for offset in (-2.83,2.83):
                if n%2==0:
                    box(garden,"Pale terrace stair spindle",(x+offset,y+1.09*n,z+1.4),(.23,.23,2.8),cream,.034)
    for i in range(34):
        x=-49+i*3.58
        if abs(x)<9:
            continue
        y=(-29.9 if abs(x)>30 else -37.2)+RNG.uniform(-.4,.45)
        shade=green[i%3]
        for j in range(3):
            xx=x+(j-1)*.8
            ellipse(garden,"Flanking low evergreen shrub",(xx,y,.83),(.95,.88,1.12),shade,8)
            ellipse(garden,"Soft snow clump on hedge",(xx+.13,y-.15,1.62),(.79,.68,.37),snow,8)
            if (i+j)%2==0:
                ellipse(garden,"Warm hedge fairy bulb",(xx,y-.78,.94),(.105,.105,.105),bulb,8)
    for i,(x,y,h) in enumerate([(-45,-32,6.2),(67.2,-32,8.8),(-88,10,15),(81,20,14),
                                (-84,45,16),(88,62,17),(-68,65,11),(66,64,14)]):
        box(garden,"Winter fir trunk",(x,y,h*.24),(.38,.39,h*.48),oak,.045)
        for j in range(7):
            z=h*(.25+j*.095)
            r=h*(.26-j*.03)
            pts=[(x+math.cos(a*math.tau/14)*r*RNG.uniform(.89,1.11),
                  y+math.sin(a*math.tau/14)*r*RNG.uniform(.89,1.11),z+RNG.uniform(-.1,.1)) for a in range(14)]
            pts.append((x,y,z+h*.30))
            mesh(garden,"Snowy fir tier",pts,[(a,(a+1)%14,14) for a in range(14)],green[(i+j)%3])
            for a in (1,4,7,10,13):
                p=Vector(pts[a]).lerp(Vector(pts[-1]),.22)
                ellipse(garden,"Catch of snow on bough",p,(r*.26,r*.22,.16),snow,8)


def lighting():
    global camera
    world=bpy.data.worlds.new("V8 blue winter evening")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(.09,.15,.40,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=.44
    scene.world=world
    for name,pos,target,power,c,size in [
        ("Winter key",(-62,-82,92),(0,-5,4),12700,(.56,.70,1),96),
        ("Snow fill",(43,65,132),(0,8,3),13700,(.42,.63,1),104),
        ("Porch warm wash",(0,-57,24),(0,-28,4),870,(1,.72,.39),32),
    ]:
        o=point(name,pos,power,c,size,True)
        o.rotation_euler=(Vector(target)*STUD-o.location).to_track_quat("-Z","Y").to_euler()
    for n,pos,power in [
        ("Tool bench pendant",(-63.5,26.8,9.5),240),("Coat niche light",(-41.0,24,7.5),110),
        ("Mudroom lamp",(-33.4,17.6,4.4),65),("Hall chandelier",(.25,11.9,9.48),465),
        ("Left hall lamp",(-14.6,14,4.5),96),("Right hall lamp",(14.6,14,4.5),96),
        ("Kitchen island pendant",(-20.5,45,9.8),300),("Kitchen sink downlight",(-22,52.5,7.2),140),
        ("Kitchen return downlight",(-38.5,47.4,7.2),130),("Dining chandelier",(32.9,46.2,9.5),426),
        ("Dining buffet fill",(14.2,52.5,7.2),135),("Lounge shelf lamp",(44.8,8.1,8.1),97),
        ("Christmas tree glimmer",(62.2,21.2,7.4),115),("Lounge side lamp",(67.35,-7.2,4.35),107),
        ("Fireplace flames",(67.8,7.53,2.6),170),
    ]:
        point(n,pos,power,(1,.69,.38) if n!="Fireplace flames" else (1,.45,.14),1.5)
    for x,y in [(-40,-26.5),(-17.6,-34),(18.6,-34),(41.3,-26.5),(57.9,-26.5)]:
        point("Warm light behind sash",(x,y+2.0,6.2),76,(1,.62,.24),1.5)
    cp=bpy.data.cameras.new("Reference camera")
    camera=bpy.data.objects.new("Reference camera",cp)
    lights.objects.link(camera)
    scene.camera=camera
    set_camera(CAMERA,TARGET,LENS)


def set_camera(pos,target,lens):
    camera.location=Vector(pos)*STUD
    camera.rotation_euler=(Vector(target)*STUD-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens=lens
    camera.data.clip_end=500


def reset_view():
    set_camera(CAMERA,TARGET,LENS)
    scene.render.resolution_x=W
    scene.render.resolution_y=H


def rendered(suffix,width,height,samples,output_name=NAME):
    scene.cycles.samples=samples
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.filepath=str(ROOT/"exports"/f"{output_name}_{suffix}.png")
    bpy.ops.render.render(write_still=True)


def export(groups=None, output_name=NAME):
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    out=group("Temporary glTF batches")
    report={}
    for c in (groups if groups is not None else (*model_groups,*doors.children)):
        batches={}
        for obj in c.objects:
            evaluated=obj.evaluated_get(deps)
            data=evaluated.to_mesh()
            if data is None:
                continue
            data.calc_loop_triangles()
            m=obj.data.materials[0]
            triangles=len(data.loop_triangles)
            assert 0<triangles<9300, obj.name
            assert all(math.isfinite(v) for p in data.vertices for v in p.co),obj.name
            assert all(p.area>1e-8 for p in data.polygons),obj.name
            lists=batches.setdefault(m,[])
            if not lists or lists[-1][0]+triangles>9300:
                lists.append([0,[],[],[],[]])
            record=lists[-1]
            offset=len(record[1])
            record[0]+=triangles
            record[1].extend(evaluated.matrix_world @ v.co / STUD for v in data.vertices)
            uv=data.uv_layers.active
            for p in data.polygons:
                record[2].append(tuple(i+offset for i in p.vertices))
                record[3].append(p.use_smooth)
                record[4].extend(tuple(uv.data[i].uv) if uv else (0,0) for i in p.loop_indices)
            evaluated.to_mesh_clear()
        counts=[]
        for m,items in batches.items():
            for triangles,vertices,faces,smooth,uvs in items:
                counts.append(triangles)
                ob=mesh(out,f"{c.name} {m.name} {len(counts):02d}",vertices,faces,m)
                if any(u!=0 or v!=0 for u,v in uvs):
                    layer=ob.data.uv_layers.new(name="Surface UV")
                    for i,uv in enumerate(uvs):
                        layer.data[i].uv=uv
                for p,s in zip(ob.data.polygons,smooth):
                    p.use_smooth=s
                ob.select_set(True)
        if counts:
            report[c.name]={"meshes":len(counts),"triangles":sum(counts),"max_triangles":max(counts)}
    bpy.ops.export_scene.gltf(filepath=str(ROOT/"exports"/f"{output_name}.glb"),use_selection=True,export_apply=True)
    bpy.data.batch_remove(ids=list(out.objects))
    bpy.data.collections.remove(out)
    return report


def verify_routes():
    # Moveable leaves sit in the reference's resting pose in the saved file.
    # Hide their model collection temporarily to test the actual masonry.
    excluded=[doors,*doors.children]
    for c in excluded:
        c.hide_viewport=True
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    def clear(a,b):
        p,q=Vector(a)*STUD,Vector(b)*STUD
        direction=q-p
        hit=scene.ray_cast(deps,p,direction.normalized(),distance=direction.length)
        assert not hit[0], (a,b,hit[4].name)
    for z in (2.7,4.6):
        for x in (-2.7,0,2.7):
            clear((x,13,z),(x,18.2,z))
            clear((x,53.8,z),(x,58.2,z))
            clear((x,-35.6,z),(x,-32.6,z))
        for x in (35.1,38.2,53.5,56.9):
            clear((x,12.25,z),(x,16.0,z))
        for x in (-54.8,-51.8,-48.8):
            clear((x,10.0,z),(x,12.9,z))
        for y in (-5.8,-3.97,-2.1):
            clear((-31.23,y,z),(-28.77,y,z))
        for y in (22.05,23.91,25.75):
            clear((47.95,y,z),(50.45,y,z))
    for x in (-21.2,21.2):
        for y,z in [(2.60,1.76),(9.25,4.91),(15.90,8.06),(20.95,9.95),(24.75,11.975),(31,14)]:
            a=Vector((x,y,z+5.8))*STUD
            hit=scene.ray_cast(deps,a,Vector((0,0,-1)),distance=5.9*STUD)
            assert hit[0] and hit[4].name.startswith(("Garnet runner on stair tread","Intermediate stair landing",
                                                       "Upper landing stair threshold")), (x,y,z,hit[4])
    for c in excluded:
        c.hide_viewport=False
    print("APERTURE_RAYS 44; WALKABLE_STAIR_SAMPLES 12; MAX_STEP_RISE 0.675; MIN_STEP_RUN 1.13",flush=True)



def build_base():
    floorplan()
    stairs()
    furnishings()
    doorway()
    winter_setting()
    lighting()
    bpy.data.scenes.remove(base_scene)
    scene.render.engine="CYCLES"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.cycles.use_denoising=True
    ceiling.hide_render=True
    upper_flights.hide_render=True
    reset_view()
    verify_routes()


if __name__ == "__main__":
    build_base()
    if not QUICK:
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"blender"/f"{NAME}.blend"))
        audit=export()
        (ROOT/"exports"/f"{NAME}_report.json").write_text(json.dumps({
            "metres_per_stud":STUD,"camera":{"eye":CAMERA,"target":TARGET,"lens":LENS,"image":[W,H]},
            "geometry":audit,"furniture_anchors_studs":placements,
        },indent=2)+"\n")
        print("EXPORT",json.dumps(audit),flush=True)
        rendered("ground_cutaway",W,H,29)
        ceiling.hide_render=False
        upper_flights.hide_render=False
        for n,p,t,l in [
            ("workshop",(-56,-11,6.85),(-65.5,28,5.2),29),
            ("mudroom",(-43.0,-15,6.7),(-41.1,22,5.5),27),
            ("foyer",(0,-29.5,6.7),(0,15,5.2),25),
            ("kitchen",(-11.5,28,6.65),(-25.2,51,5.0),23.5),
            ("dining",(9.6,33,6.72),(32,52,5.2),26),
            ("living",(34.9,-17,6.7),(57,10,5.6),24.5),
        ]:
            set_camera(p,t,l)
            rendered(n,1160,760,18)
    else:
        rendered("draft",1254,440,12)
