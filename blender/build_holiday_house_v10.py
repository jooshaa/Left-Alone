"""Construct the reference attic on the saved V9 model, without rewriting V9."""

import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from holiday_house_geometry import STUD as S, box, color, ellipse, export_batches, mesh, section, slab

NAME = "left_alone_holiday_house_v10"
SOURCE = HERE / "left_alone_holiday_house_v9.blend"
QUICK = "--quick" in sys.argv
SOURCE_HASH = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
SCENE = bpy.context.scene
EXISTING = tuple(SCENE.collection.children)
SOURCE_RENDER_FLAGS={c:c.hide_render for c in EXISTING}
C2 = bpy.data.collections["II Ceiling"]
LIGHTS = bpy.data.collections["Lighting and cameras"]
RNG = random.Random(23062)
Z = 27.78
W, H = 1504, 349
EYE, AIM, LENS = (.65, -234, 113), (.65, 25, 33.7), 57.0
XSTAIRS = (-43.5, 43.5)
LAND_Y = 11.44
ENTRY_X = (-17.20, 17.2)
TURN_Z = 21.28
WIDTH = 7.12
STAIR_Y = (7.86, -6.05)
SLOTS = [(x-3.95, STAIR_Y[1], x+3.95, STAIR_Y[0]+.085) for x in XSTAIRS]
DECK_REGIONS = [(-69,17.25,70.3,51.85),(-50,-1,70.3,17.25),(-49.8,-11.45,50,-1)]
CEILING_REGIONS = [(-69,17.25,70.3,51.85),(-50,-26.5,70.3,17.25),(-27.6,-34,30,-26.5)]
ROOF_REGIONS = [(-70.35,16.20,72.0,53.20),(-51.35,-27.75,72.0,16.20),(-28.8,-35.35,31.12,-27.75)]
CUT_Y = 12.0
GABLE_FRONT = -12.1
GABLE_REAR = 40.5


def group(name):
    c=bpy.data.collections.new("III "+name)
    SCENE.collection.children.link(c)
    return c


DECK,STAIRS,FRAMING,LEFT,WORK,RIGHT,FRONT_ROOF,REAR_ROOF,FRONT_FACE,GA,REVIEW = [
    group(n) for n in ("Attic deck and gallery","Stairs from the second floor","Supports and arches","Left storage",
                       "Model workshop","Right storage","Front roof","Rear roof","Front dormer","Rear dormer","Section detail")
]
NEW=(DECK,STAIRS,FRAMING,LEFT,WORK,RIGHT,FRONT_ROOF,REAR_ROOF,FRONT_FACE,GA)
mat=bpy.data.materials.__getitem__
OAK=mat("Walnut")
DARK=mat("Ground dark shellac oak")
PINE=mat("Oiled caramel oak")
CREAM=mat("Ivory painted wood")
BRASS=mat("Aged brass")
ALABASTER=mat("Foyer warm ivory paint")
PLANK=mat("Old honey oak planks")
BRICK=mat("Red brick and recessed mortar")
BLACK=mat("Black painted shutters and steel")
RED=mat("Christmas fabric")
BULB=mat("Warm holiday lights")
LINEN=mat("Warm lamp linen")
SNOW=mat("Snow")
SLATE=mat("Hand-laid slate courses") if "Hand-laid slate courses" in bpy.data.materials else None
WINDOW=color("III frozen blue divided window",(.048,.151,.38),.38,.15)
WOOD=color("III aged honey fir lining",(.36,.182,.075),.72)
RAFT=color("III warm fir rafters",(.29,.132,.047),.62)
CLAY=color("III tan storage cardboard",(.42,.277,.143),.82)
SAGE=mat("Sage bedroom walls")
GREY=color("III galvanized shelf frame",(.15,.162,.160),.54)
OCHRE=mat("Golden playroom walls")
BLUE=mat("Blue bedroom walls")
STONE=color("III gray model railway path",(.14,.155,.163),.85)


def point(name,at,power,size=2.0,kind="POINT",rgb=(1,.67,.34)):
    data=bpy.data.lights.new(name,kind)
    data.energy=power
    data.color=rgb
    if kind=="POINT":
        data.shadow_soft_size=size*S
    else:
        data.shape="DISK"
        data.size=size*S
    a=bpy.data.objects.new(name,data)
    LIGHTS.objects.link(a)
    a.location=Vector(at)*S
    return a


def subtract(c,name,region,holes,z,depth,material,uv=None):
    a,b,d,e=region
    clips=[(max(a,x),max(b,y),min(d,u),min(e,v)) for x,y,u,v in holes if x<d and u>a and y<e and v>b]
    xs=sorted({a,d}|{k for x,_,u,_ in clips for k in (x,u)})
    ys=sorted({b,e}|{k for _,y,_,v in clips for k in (y,v)})
    for x,u in zip(xs,xs[1:]):
        for y,v in zip(ys,ys[1:]):
            if not any(x1<(x+u)/2<x2 and y1<(y+v)/2<y2 for x1,y1,x2,y2 in clips):
                slab(c,name,(x,y,u,v),z,material,depth,uv)


def baluster(c,name,x,y,z,material=OAK):
    box(c,name+" straight timber spindle",(x,y,z+1.47),(.19,.19,2.57),material,.049)
    ellipse(c,name+" lathed bead",(x,y,z+1.53),(.145,.145,.41),material,10)


def post(c,name,x,y,z,material=OAK):
    box(c,name+" square chamfered newel",(x,y,z+1.71),(.57,.57,3.40),material,.093)
    box(c,name+" moulded collar",(x,y,z+3.35),(.73,.73,.24),material,.062)
    ellipse(c,name+" rounded newel cap",(x,y,z+3.57),(.28,.28,.277),material,12)


def rail(c,name,a,b,z,material=OAK,two_posts=True):
    a,b=Vector((*a,z)),Vector((*b,z))
    d=b-a
    mid=(a+b)/2
    angle=math.atan2(d.y,d.x)
    box(c,name+" rounded handrail",mid+Vector((0,0,3.10)),(d.length,.34,.27),material,.073,angle)
    box(c,name+" low rail",mid+Vector((0,0,.31)),(d.length,.30,.19),material,.048,angle)
    n=max(2,round(d.length/.94))
    for i in range(1,n):
        p=a+d*(i/n)
        baluster(c,name,*p,material)
    if two_posts:
        post(c,name,*a,material)
        post(c,name,*b,material)


def flight(c,name,a,b,z0,z1,n,top_posts=True):
    a,b=Vector(a),Vector(b)
    delta=b-a
    across=Vector((-delta.y,delta.x)).normalized()
    step=delta.length/n
    rise=(z1-z0)/n
    # Local X is the width perpendicular to the direction of walking.
    angle=math.atan2(across.y,across.x)
    cloth=mat("Crimson rug lattice")
    for i in range(n):
        p=a+delta*((i+.5)/n)
        top=z0+(i+1)*rise
        depth=max(.64,rise+.025)
        box(c,name+" timber tread",(*p,top-depth/2),(WIDTH,step,depth),OAK,.044,angle)
        box(c,name+" burgundy fabric tread",(*p,top+.027),(WIDTH*.65,step-.017,.045),
            cloth,.012,angle,uv=(1.80,1.42))
        p=a+delta*(i/n)-delta.normalized()*.018
        box(c,name+" burgundy riser textile",(*p,top-rise/2),(WIDTH*.65,.028,rise-.014),
            cloth,.012,angle,uv=(1.80,1.42))
    for side in (-1,1):
        offset=across*side*(WIDTH/2+.20)
        low,high=a+offset,b+offset
        section(c,name+" inclined handrail",(*low,z0+3.11),(*high,z1+3.11),.30,DARK,.065)
        section(c,name+" oak stair stringer",(*low,z0-.26),(*high,z1-.26),.41,OAK,.061)
        for i in range(n):
            t=(i+.48)/n
            p=low+(high-low)*t
            baluster(c,name,*p,z0+rise*n*t)
        post(c,name,*low,z0)
        if top_posts:
            post(c,name,*high,z1)


def install_vertical_connections():
    bpy.data.batch_remove(ids=list(C2.objects))
    for bounds in CEILING_REGIONS:
        subtract(C2,"II fitted ceiling below attic",bounds,SLOTS,27.40,.30,ALABASTER)
        subtract(C2,"II surface beyond the attic deck",bounds,[*DECK_REGIONS,*SLOTS],27.78,.38,ALABASTER)
    for bounds in DECK_REGIONS:
        subtract(DECK,"III jointed attic plank deck",bounds,SLOTS,Z,.38,PLANK,(9.40,5.3))
    for i,(x,entry) in enumerate(zip(XSTAIRS,ENTRY_X)):
        direct=1 if x>entry else -1
        corner=x-direct*WIDTH/2
        flight(STAIRS,f"Attic lower flight {i+1}",(entry,LAND_Y),(corner,LAND_Y),14,TURN_Z,12)
        slab(STAIRS,"Attic elbow landing",(x-WIDTH/2,STAIR_Y[0],x+WIDTH/2,15.0),TURN_Z,PLANK,.47,(9.4,5.3))
        rail(STAIRS,"Elbow far edge rail",(x-WIDTH/2+.06,14.94),(x+WIDTH/2-.06,14.94),TURN_Z)
        outer=x+direct*(WIDTH/2-.06)
        rail(STAIRS,"Elbow outer edge rail",(outer,STAIR_Y[0]+.13),(outer,14.83),TURN_Z)
        flight(STAIRS,f"Attic last flight {i+1}",(x,STAIR_Y[0]),(x,STAIR_Y[1]),TURN_Z,Z,10)
        # Upper rail returns stand beside the hole, with a clear arrival at
        # the front landing. Suppress duplicate caps at the common corners.
        a,b=x-4.05,x+4.05
        for xx in (a,b):
            rail(DECK,"Attic open stair side balustrade",(xx,STAIR_Y[1]+.015),(xx,8.01),Z,two_posts=False)
        rail(DECK,"Attic opening rear rail",(a,8.02),(b,8.02),Z)
        for xx in (a,b):
            post(DECK,"Attic landing balustrade end",xx,-5.79,Z)
    rail(DECK,"Central gallery oak balustrade",(-22.66,9.21),(22.66,9.21),Z)
    for a,b,y in [(-49.8,50,-11.45),(-50,-49.8,-1),(50,70.3,-1),(-69,-50,17.25)]:
        box(DECK,"Deep exposed gallery rim",((a+b)/2,y-.04,27.41),(b-a,.32,.74),DARK,.052)
    for x in (-49.8,50):
        box(DECK,"Dark stair gallery return rim",(x,-6.2,27.41),(.30,10.45,.74),DARK,.042)


# A roof surface is the lower of four planar hip fields. Broad cross gables
# each replace only the portions above the base slope. Splitting at those
# analytical intersections keeps the slate and lining flush at the valleys.
EAVE = 28.16
RIDGE = 52.85
FRONT_Y, BACK_Y = -35.35, 53.20
XLEFT, XRIGHT = -70.35, 72.0
P_FRONT = (0,(RIDGE-EAVE)/(CUT_Y-FRONT_Y),EAVE-(RIDGE-EAVE)*FRONT_Y/(CUT_Y-FRONT_Y))
P_REAR = (0,-(RIDGE-EAVE)/(BACK_Y-CUT_Y),EAVE+(RIDGE-EAVE)*BACK_Y/(BACK_Y-CUT_Y))
P_LEFT = (.999,0,EAVE-.999*XLEFT)
P_RIGHT = (-.999,0,EAVE+.999*XRIGHT)
HIP = (P_FRONT,P_REAR,P_LEFT,P_RIGHT)


def height(plane,x,y):
    return plane[0]*x+plane[1]*y+plane[2]


def gable_plane(x,y):
    sign=1 if x>=0 else -1
    base=54.5
    slope=.084
    if GABLE_FRONT-.0001<=y<=CUT_Y:
        return (-.89*sign,-slope,base+slope*GABLE_FRONT)
    if CUT_Y<=y<=GABLE_REAR+.0001:
        return (-.89*sign,slope,base-slope*GABLE_REAR)
    return None


def roof_h(x,y):
    base=min(height(p,x,y) for p in HIP)
    g= gable_plane(x,y)
    return max(base,height(g,x,y)) if g is not None else base


def clipped(poly,fn):
    if not poly:
        return []
    result=[]
    a=poly[-1]
    da=fn(*a)
    for b in poly:
        db=fn(*b)
        if (da>=0)!=(db>=0):
            t=da/(da-db)
            result.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
        if db>=0:
            result.append(b)
        a,da=b,db
    clean=[]
    for p in result:
        if not clean or math.dist(p,clean[-1])>1e-5:
            clean.append(p)
    if len(clean)>1 and math.dist(clean[0],clean[-1])<1e-5:
        clean.pop()
    if len(clean)<3:
        return []
    area=sum(x*v-u*y for (x,y),(u,v) in zip(clean,clean[1:]+clean[:1]))*.5
    return clean if abs(area)>1e-4 else []


def roof_tile_material():
    if SLATE:
        return SLATE
    return bpy.data.materials.get("III blue gray staggered slate") or patterned(
        "III blue gray staggered slate",(.106,.154,.239),(.040,.060,.101),"slate")


def pitch_mesh(c,poly,p,title,slate,gable):
    z=[height(p,x,y) for x,y in poly]
    tops=[(x,y,h+.065) for (x,y),h in zip(poly,z)]
    bottoms=[(x,y,h-.35) for (x,y),h in zip(poly,z)]
    n=len(poly)
    obj=mesh(c,title+" slate",tops,[tuple(range(n))],slate)
    uv=obj.data.uv_layers.new()
    # On the hips, use Y along the eave. Keep consecutive facets on a common
    # UV origin so thin strips don't restart the slate pattern.
    hip=abs(p[0])>.94 or gable
    for i,(x,y,h) in enumerate(tops):
        uv.data[i].uv=(y/11.1,(h-EAVE)/5.05) if hip else (x/11.1,(h-EAVE)/5.05)
    obj=mesh(c,title+" wooden underside",bottoms,[tuple(reversed(range(n)))],WOOD)
    uv=obj.data.uv_layers.new()
    for i,(x,y,h) in enumerate(bottoms[::-1]):
        uv.data[i].uv=(x/9.4,y/4.85)
    # Join the outer exposed perimeter without putting a second visible
    # surface in the common plane of the adjoining roof facets.
    for i,((x,y),(u,v)) in enumerate(zip(poly,poly[1:]+poly[:1])):
        edge_x,edge_y=(x+u)/2,(y+v)/2
        dx,dy=Vector((y-v,u-x)).normalized()*.015
        inside=lambda xx,yy: any(a<xx<b and q<yy<r for a,q,b,r in ROOF_REGIONS)
        if inside(edge_x+dx,edge_y+dy)!=inside(edge_x-dx,edge_y-dy):
            j=(i+1)%n
            mesh(c,title+" exposed timber edge",[tops[i],tops[j],bottoms[j],bottoms[i]],
                 [(0,1,2,3)],RAFT)


def build_roof():
    slate=roof_tile_material()
    for x0,y0,x1,y1 in ROOF_REGIONS:
        xs=[x0,*([0] if x0<0<x1 else []),x1]
        ys=[y0,*[y for y in (GABLE_FRONT,CUT_Y,GABLE_REAR) if y0<y<y1],y1]
        for x,u in zip(xs,xs[1:]):
            for y,v in zip(ys,ys[1:]):
                g=gable_plane((x+u)/2,(y+v)/2)
                start=[(x,y),(u,y),(u,v),(x,v)]
                c=REAR_ROOF if y>=CUT_Y else FRONT_ROOF
                for i,p in enumerate(HIP):
                    poly=start
                    for other in HIP:
                        if other!=p:
                            poly=clipped(poly,lambda xx,yy: height(other,xx,yy)-height(p,xx,yy))
                    if g and poly:
                        main=clipped(poly,lambda xx,yy: height(p,xx,yy)-height(g,xx,yy))
                        cross=clipped(poly,lambda xx,yy: height(g,xx,yy)-height(p,xx,yy))
                        if main:
                            pitch_mesh(c,main,p,"Main pitch",slate,False)
                        if cross:
                            pitch_mesh(c,cross,g,"Cross-gable pitch",slate,True)
                    elif poly:
                        pitch_mesh(c,poly,p,"Main pitch",slate,False)
    dormer(FRONT_FACE,GABLE_FRONT,front=True)
    dormer(GA,GABLE_REAR,front=False)
    roof_base()
    snow_trim()


def profile(c,name,low,high,y,matl,flip=False,tex=None):
    pts=[(x,y,z) for x,z in low]+[(x,y,z) for x,z in high[::-1]]
    unique=[]
    for point1 in pts:
        if point1 not in unique:
            unique.append(point1)
    if len(unique)<3:
        return
    order=tuple(range(len(unique)))
    mesh(c,name,unique,[order[::-1] if flip else order],matl,tex)


def dormer(c,y,front):
    slope=.89
    base=min(height(p,0,y) for p in HIP)
    edge=(54.5-base)/slope
    sill=base+.55
    direction=-1 if front else 1
    windows=[(-10.55,-5.06,sill,min(sill+5.65,54.5-10.55*slope-.45),sill+7.07),
             (-4.42,4.42,sill,sill+7.07,sill+7.07),
             (5.06,10.55,sill,sill+7.07,min(sill+5.65,54.5-10.55*slope-.45))]
    def boundary(x):
        return 54.5-slope*abs(x)
    def piece(a,b,a0,a1,b0,b1):
        if b-a<.01 or max(a1-a0,b1-b0)<.015:
            return
        if a<0<b:
            t=(0-a)/(b-a)
            middle_lo=a0+t*(b0-a0)
            middle_hi=boundary(0) if a1==boundary(a) and b1==boundary(b) else a1+t*(b1-a1)
            piece(a,0,a0,a1,middle_lo,middle_hi)
            piece(0,b,middle_lo,middle_hi,b0,b1)
            return
        profile(c,"Dormer joined front fir board",[(a,a0),(b,b0)],[(a,a1),(b,b1)],
                y+direction*.086,WOOD,flip=not front,tex=(8.0,4.95))
        profile(c,"Dormer interior board lining",[(a,a0),(b,b0)],[(a,a1),(b,b1)],
                y-direction*.082,WOOD,flip=front,tex=(8.0,4.95))
    intervals=sorted({-edge,edge,0}|{x for a,b,_,_,_ in windows for x in (a,b)})
    for a,b in zip(intervals,intervals[1:]):
        if not any(abs(a-lo)<.001 and abs(b-hi)<.001 for lo,hi,_,_,_ in windows) and not (-4.423<a<4.422 and -4.423<b<4.422):
            piece(a,b,base,boundary(a),base,boundary(b))
    for a,b,lo,left,right in windows:
        piece(a,b,base,lo,base,lo)
        piece(a,b,left,boundary(a),right,boundary(b))
        p=[(a,y,lo),(b,y,lo),(b,y,right),(a,y,left)]
        mesh(c,"Triple divided deep-blue window pane",p,[(0,1,2,3)],WINDOW)
        for face in (-1,1):
            q=y+face*.18
            for j in range(4):
                x=a+j*(b-a)/3
                z=left+(right-left)*j/3
                box(c,"Angled dormer vertical sash bar",(x,q,(lo+z)/2),
                    (.14,.14,z-lo),CREAM,.035)
            for u in (.26,.49,.72):
                z=lo+(min(left,right)-lo)*u
                box(c,"Dormer transverse glazing bar",((a+b)/2,q,z),(b-a,.147,.115),CREAM,.029)
            section(c,"Chamfered wooden window cap",(a,q,left),(b,q,right),.30,CREAM,.048)
        box(c,"Deep wooden window sill",((a+b)/2,y,lo-.117),(b-a+.36,.62,.22),CREAM,.057)
    for side in (-1,1):
        section(c,"Gable raked outer board",(0,y+direction*.23,54.49),
                (side*edge,y+direction*.23,base+.04),.40,RAFT,.06)
    for side in (-1,1):
        x0,x1=sorted((side*edge,side*(edge-1.50)))
        z0,z1=boundary(x0)-.25,boundary(x1)-.25
        mesh(c,"Dormer valley timber closing strip",
             [(x0,y-.225,z0),(x1,y-.225,z1),(x1,y+.225,z1),(x0,y+.225,z0)],[(0,1,2,3)],RAFT)
    if not front:
        box(c,"Rear wall timber sill under triple window",(0,y-.18,base-.19),(22.4,.53,.27),OAK,.058)


def roof_base():
    # Continue the brick enclosure to the actual wooden underside. Each
    # strip is subdivided at the same hip intersections as the roof above.
    outline=[(-50,-26.5),(-27.6,-26.5),(-27.6,-34),(30,-34),(30,-26.5),
             (70.3,-26.5),(70.3,51.85),(-69,51.85),(-69,17.25),(-50,17.25)]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        count=max(1,math.ceil(math.dist(a,b)/3.2))
        for i in range(count):
            p=[(a[0]+(b[0]-a[0])*t/count,a[1]+(b[1]-a[1])*t/count) for t in (i,i+1)]
            c=FRONT_ROOF if (p[0][1]+p[1][1])/2<CUT_Y else REAR_ROOF
            top=[max(27.62,roof_h(x,y)-.357) for x,y in p]
            points=[(*p[0],27.45),(*p[1],27.45),(*p[1],top[1]),(*p[0],top[0])]
            mesh(c,"Brick and timber eave closure",points,[(0,1,2,3)],BRICK,(7.8,3.05))


def patterned(name,base,accent,style):
    y,x=np.mgrid[:256,:256]
    if style=="slate":
        shifted=x+(y//38%2)*27
        body=((y%38)<3)|((shifted%55)<2)
    else:
        nx=(x-127.5)/127.5
        ny=(y-127.5)/127.5
        d=np.maximum(abs(nx),abs(ny))
        r=np.hypot(nx,ny)
        a=np.arctan2(ny,nx)
        body=(abs(d-.91)<.018)|(abs(d-.77)<.013)|(abs(r-.47-.054*np.cos(12*a))<.015)
        body|=(np.sin(x*.35)*np.cos(y*.39)>.87)
    m=color(name,base,.82 if style!="slate" else .69)
    im=bpy.data.images.new(name+" packed color",256,256)
    shade=np.random.default_rng(20).uniform(.87,1.09,(256,256))
    rgb=np.where(body[...,None],accent,base)*shade[...,None]
    rgba=np.dstack((np.clip(rgb,0,1),np.ones((256,256)))).astype("float32")
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.pack()
    nodes=m.node_tree.nodes
    tex=nodes.new("ShaderNodeTexImage")
    tex.image=im
    m.node_tree.links.new(tex.outputs["Color"],nodes["Principled BSDF"].inputs["Base Color"])
    return m


def snow_ribbon(c,name,a,b,width,count):
    a,b=Vector(a),Vector(b)
    d=b-a
    normal=Vector((-d.y,d.x)).normalized()
    pts=[]
    for i in range(count+1):
        t=i/count
        u=a+d*t
        w=width*(.74+.24*math.sin(17*t)+.17*math.sin(43*t+1.2))
        row=[(u+normal*w*s,h) for s,h in [(-.5,.13),(-.27,.30),(0,.42),(.27,.29),(.5,.13)]]
        pts.extend((p.x,p.y,roof_h(*p)+offset) for p,offset in row)
    faces=[(i*5+j,(i+1)*5+j,(i+1)*5+j+1,i*5+j+1)
           for i in range(count) for j in range(4)]
    obj=mesh(c,name,pts,faces,SNOW)
    for p in obj.data.polygons:
        p.use_smooth=True


def snow_trim():
    snow_ribbon(REAR_ROOF,"Settled snow along upper ridge",(-44.3,12.52),(45.6,12.52),2.21,80)
    snow_ribbon(REAR_ROOF,"Loose snow over rear left hip",(-68.95,18),(-49.65,38.5),2.2,29)
    snow_ribbon(REAR_ROOF,"Loose snow over rear right hip",(70.76,17.1),(50.15,39.5),2.3,29)
    for c,a,b,w,n in [
        (FRONT_ROOF,(-50.50,-26.65),(-50.50,15.80),1.32,36),
        (FRONT_ROOF,(70.91,-26.6),(70.91,15.80),1.60,36),
        (FRONT_ROOF,(-27.7,-34.42),(30.16,-34.42),2.21,49),
        (FRONT_ROOF,(-49.73,-26.82),(-29.13,-26.82),1.60,19),
        (FRONT_ROOF,(31.42,-26.84),(70.65,-26.84),1.75,35),
        (REAR_ROOF,(-68.88,52.32),(70.65,52.32),2.21,100),
    ]:
        snow_ribbon(c,"Wind-packed snow at roof eave",a,b,w,n)



def wooden_back():
    # The timber lining goes up to the dormer sill without covering any
    # of the three windows. It also closes the spaces under the rear hips.
    y=40.31
    xs=[-66+i*1.65 for i in range(82)]
    for a,b in zip(xs,xs[1:]):
        c0=min(roof_h(a,y)-.40,min(height(p,a,y) for p in HIP)-.08)
        c1=min(roof_h(b,y)-.40,min(height(p,b,y) for p in HIP)-.08)
        profile(FRAMING,"Fitted tongue and groove rear lining",[(a,Z),(b-.019,Z)],
                [(a,c0),(b-.019,c1)],y,WOOD,tex=(4.65,4.95))
        box(FRAMING,"Trim at fir board foot",((a+b)/2,y-.14,Z+.29),(b-a-.020,.23,.45),RAFT,.051)
    for x in (-27.7,27.7):
        for y in (24.7,36.2):
            h=roof_h(x,y)-.40
            box(FRAMING,"Exposed thick fir king post",(x,y,(h+Z)/2),(1.03,.88,h-Z),RAFT,.12)
            box(FRAMING,"Dark king post shoe",(x,y,Z+.52),(1.18,1.00,.55),DARK,.079)
            for side in (-1,1):
                q=x+side*4.85
                top=roof_h(q,y)-.46
                section(FRAMING,"Traditional knee timber brace",(x,y,h-4.70),(q,y,top),.68,RAFT,.09)
    for y in (20.85,33.1):
        for x in (-46.8,46.8):
            h=roof_h(x,y)-.46
            box(FRAMING,"Outer sloped attic supporting post",(x,y,(h+Z)/2),(.81,.77,h-Z),RAFT,.11)
            section(FRAMING,"Eave diagonal timber brace",(x,y,h-3.6),
                    (x+math.copysign(4.3,x),y,roof_h(x+math.copysign(4.3,x),y)-.45),.50,RAFT,.08)
    for x in (-27.7,27.7):
        h=min(roof_h(x,21.0),roof_h(x,36.2))-.66
        section(FRAMING,"Lengthwise fir framing tie",(x,21.0,h),(x,36.2,h),.53,RAFT,.07)


ARCHES=[(-58.9,25.42,7.45),(-35.7,31.50,8.05),(36.25,31.22,8.00),(58.6,25.62,7.46)]


def storage_arch(c,x,y,w):
    spring=Z+5.02
    rise=min(3.04,w*.36)
    roof_limit=roof_h(x,y)-.50
    assert spring+rise+.25<roof_limit,(x,y,spring+rise,roof_limit)
    n=26
    for sign in (-1,1):
        def curve(theta,extra):
            return (x+(w/2+extra)*math.cos(theta),spring+(rise+extra)*math.sin(theta))
        ring=[(u,y+sign*depth,z) for i in range(n+1)
              for extra,depth in [(0,.41),(.11,.53),(.23,.59),(.34,.53),(.51,.43)]
              for u,z in [curve(math.pi*i/n,extra)]]
        fs=[(j*5+i,j*5+i+1,(j+1)*5+i+1,(j+1)*5+i) for j in range(n) for i in range(4)]
        mesh(c,"Multi-step arched oak moulding",ring,[f[::-1] for f in fs] if sign>0 else fs,CREAM)
        for side in (-1,1):
            u=x+side*(w/2+.248)
            box(c,"Arched passage recessed jamb",(u,y+sign*.42,(spring+Z)/2),(.49,.29,spring-Z),CREAM,.075)
            box(c,"Arched passage stressed plinth",(u,y+sign*.53,Z+.35),(.62,.36,.70),OAK,.06)
    # The crown above the arch occupies the roof profile. Side returns lead
    # around the lit rear lining and are open to the storage area.
    curve_points=[(x+w/2*math.cos(math.pi*i/n),spring+rise*math.sin(math.pi*i/n)) for i in range(n+1)]
    floorline=curve_points[::-1]
    topline=[(u,min(roof_h(u,y)-.36,spring+rise+.80)) for u,_ in floorline]
    profile(c,"Arched gap shaped wood spandrel",floorline,topline,y-.405,WOOD,tex=(5.3,5.0))
    profile(c,"Back of curved wood spandrel",floorline,topline,y+.405,WOOD,flip=True,tex=(5.3,5.0))
    for side in (-1,1):
        u=x+side*(w/2+.87)
        h=min(roof_h(u,y)-Z-.49,spring+rise-Z+.71)
        box(c,"Rose fir storage arch pier",(u,y,Z+h/2),(1.39,.86,h),WOOD,.061)
    pane_h=min(roof_h(x,y+5.47)-Z-.52,6.4)
    if pane_h>2:
        box(c,"Rear of visible storage recess",(x,y+5.52,Z+pane_h/2),(w+.5,.28,pane_h),OAK,.051)
        for side in (-1,1):
            for dz in (1.55,3.33,4.78):
                if dz<pane_h-.43:
                    box(c,"Shelf visible inside arched storage recess",(x+side*w*.37,y+3.04,Z+dz),
                        (w*.21,2.93,.19),PINE,.031)
                    box(c,"Stored box beyond arched opening",(x+side*w*.37,y+3.52,Z+dz+.34),
                        (w*.16,1.17,.56),CLAY,.07)
            section(c,"Timber recess corner stile",(x+side*w*.48,y+5.31,Z+.14),
                    (x+side*w*.48,y+5.31,Z+pane_h-.06),.223,PINE)
        point("Warm point inside oak arch",(x,y+3.18,Z+5.43),39,1.15)


def hanging(c,x,y,bottom,power):
    h=roof_h(x,y)-.47
    if h>bottom+.30:
        section(c,"Fine brass pendant drop",(x,y,bottom+.61),(x,y,h),.118,BRASS,.025)
    pts=[]
    n=18
    for r,z in [(1.02,bottom),(.83,bottom+.20),(.32,bottom+.75),(.24,bottom+.99)]:
        pts.extend((x+r*math.cos(math.tau*i/n),y+r*math.sin(math.tau*i/n),z) for i in range(n))
    fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)]
    obj=mesh(c,"Warm scalloped brass attic pendant",pts,fs,LINEN)
    for p in obj.data.polygons:
        p.use_smooth=True
    ellipse(c,"Frosted golden globe",(x,y,bottom+.042),(.55,.55,.23),BULB,12)
    point("Golden pendant pool",(x,y,bottom-.44),power,1.5)


def bench(c,name,x,y,w,d,h,large=False):
    box(c,name+" thick turned wooden top",(x,y,Z+h),(w,d,.36),PINE,.15)
    box(c,name+" dark mortised apron",(x,y,Z+h-.36),(w-.35,d-.23,.40),OAK,.056)
    for sign in (-1,1):
        for end in (-1,1):
            xx,yy=x+sign*(w/2-.39),y+end*(d/2-.35)
            box(c,name+" framed timber leg",(xx,yy,Z+h*.44),(.47,.46,h*.89),OAK,.08)
    if large:
        box(c,"Workshop drawer pedestal below worktop",(x,y+.31,Z+1.53),(5.51,d-.61,3.00),OAK,.11)
        for i in range(3):
            zz=Z+.62+.89*i
            box(c,"Recessed wide model drawer",(x,y-d/2+.61,zz),(5.24,.24,.69),PINE,.072)
            ellipse(c,"Small aged iron pull",(x,y-d/2+.447,zz),(.23,.123,.107),GREY,8)
    else:
        box(c,name+" tool shelf below",(x,y+.22,Z+.72),(w-.65,d-.67,.23),OAK,.061)
    return Z+h+.19


def stool(c,x,y,matl):
    box(c,"Small eight-sided wooden stool",(x,y,Z+1.93),(2.11,1.81,.30),matl,.15)
    for a in (-1,1):
        for b in (-1,1):
            section(c,"Splayed stool leg",(x+a*.74,y+b*.57,Z+.06),
                    (x+a*.61,y+b*.49,Z+1.80),.21,OAK,.052)
    for d in (-1,1):
        section(c,"Stool cross brace",(x-.65,y+d*.51,Z+.69),(x+.64,y+d*.51,Z+.69),.11,OAK,.025)


def carpet_rect(c,title,x,y,w,d,m):
    p=[(x-w/2,y-d/2,Z+.042),(x+w/2,y-d/2,Z+.042),
       (x+w/2,y+d/2,Z+.042),(x-w/2,y+d/2,Z+.042)]
    obj=mesh(c,title,p,[(0,1,2,3)],m)
    uv=obj.data.uv_layers.new()
    for i,a in enumerate([(0,0),(1,0),(1,1),(0,1)]):
        uv.data[i].uv=a


def oval_carpet():
    base=color("III deep wine gallery rug",(.375,.065,.051))
    cream=color("III faded linen gallery rug trim",(.64,.48,.31))
    x,y,w,d=.1,-4.14,15.6,3.23
    n=72
    lower=[]
    for factor,m in [(.70,base),(.728,cream),(.80,base),(.826,cream),(.919,base),(1,cream)]:
        pts=[(x+factor*w*math.cos(i*math.tau/n),y+factor*d*math.sin(i*math.tau/n),Z+.049) for i in range(n)]
        if lower:
            mesh(DECK,"Oval red carpet woven edge",lower+pts,
                 [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m)
        else:
            mesh(DECK,"Oval gallery red field",pts,[tuple(range(n))],m)
        lower=pts


def miniature(x,y,z,w,d,h,shade,roof):
    box(WORK,"Painted model house block",(x,y,z+h/2),(w,d,h),shade,.044)
    roof_points=[(x-w*.60,y-d*.59,z+h),(x+w*.60,y-d*.59,z+h),(x,y-d*.59,z+h+.65),
                 (x-w*.60,y+d*.59,z+h),(x+w*.60,y+d*.59,z+h),(x,y+d*.59,z+h+.65)]
    mesh(WORK,"Miniature peaked holiday roof",roof_points,
         [(0,1,2),(3,5,4),(0,3,4,1),(0,2,5,3),(2,1,4,5)],roof)
    for ox in (-.25,.25):
        for zz in (z+h*.35,z+h*.74):
            box(WORK,"Toy house little bright window",(x+ox*w,y-d/2-.022,zz),
                (.16*w,.046,.18*h),CREAM,.019)
    box(WORK,"Painted miniature door",(x,y-d/2-.042,z+h*.19),(.15*w,.048,.37*h),OAK,.020)


def tall_drawer(c,x,y,h,w=3.21,d=1.53):
    box(c,"Walnut drawer cabinet",(x,y,Z+h/2),(w,d,h),OAK,.09)
    box(c,"Rounded drawer-case top",(x,y,Z+h+.075),(w+.24,d+.25,.21),PINE,.07)
    for i in range(3):
        zz=Z+.45+(h-.59)*(i+.50)/3
        box(c,"Exposed recessed walnut drawer",(x,y-d/2-.08,zz),(w-.30,.15,(h-.80)/3),PINE,.054)
        ellipse(c,"Small drawer knob",(x,y-d/2-.20,zz),(.13,.118,.11),BRASS,8)
    return Z+h+.18


def bookcase(c,x,y,w,h):
    box(c,"Attic wall bookcase fir back",(x,y+.60,Z+h*.5),(w,.12,h),DARK,.045)
    for s in (-1,1):
        box(c,"Bookcase sturdy upright",(x+s*(w/2-.105),y,Z+h*.50),(.25,1.35,h),OAK,.061)
    box(c,"Bookcase rolled upper shelf",(x,y,Z+h),(w+.18,1.47,.20),PINE,.062)
    for j in range(3):
        z=Z+.27+j*(h-.27)/3
        box(c,"Attic cut book shelf",(x,y,z),(w-.26,1.42,.15),OAK,.034)
        n=max(4,round(w/.37))
        for i in range(n):
            if RNG.random()<.17:
                continue
            u=(i+.5)*(w-.41)/n-w/2+.205
            a=RNG.uniform(.58,.91)*(h-.50)/3
            box(c,"Colored clothbound book",(x+u,y-.05,z+.08+a*.5),
                ((w-.41)/n*.85,1.02,a),RNG.choice((RED,BLUE,SAGE,LINEN,PINE,OCHRE)),.031)
            if i%4==0:
                box(c,"Gold rule on book spine",(x+u,y-.576,z+a*.59),
                    ((w-.42)/n*.66,.018,.053),BRASS,.011)


def model_workshop():
    tx,ty=0,25.66
    top=bench(WORK,"Central model hobby worktable",tx,ty,21.55,5.45,3.46,large=True)
    for sign in (-1,1):
        stool(WORK,tx+sign*5.93,22.84,SAGE if sign<0 else OAK)
    carpet_rect(WORK,"Long blue carpet beneath model table",0,25.17,23.65,7.06,
                patterned("III workshop faded border carpet",(.19,.24,.31),(.59,.48,.31),"rug"))
    box(WORK,"Substrate for tabletop holiday street miniature",(0,ty,top+.080),(18.4,4.53,.14),CREAM,.036)
    box(WORK,"Miniature street inset dark path",(0,ty-1.44,top+.16),(16.9,.36,.075),STONE,.014)
    for i,(x,yy,w,d,h) in enumerate([(-7.6,.18,1.57,1.36,1.73),(-5.03,.68,1.38,1.14,1.23),
                                      (-2.8,.37,1.22,.98,1.24),(2.38,.63,1.46,1.28,1.9),
                                      (4.92,.56,1.40,1.19,1.62),(7.05,.24,1.59,1.22,1.67)]):
        miniature(x,ty+yy,top+.15,w,d,h,(BLUE,CREAM,CLAY,POTTERY,RED,OCHRE)[i],
                  (SLATE or GREY,DEEP_BLUE,BRICK,BLUE,RAFT,GREY)[i])
    for i in range(10):
        x=-8.15+i*1.81
        box(WORK,"Miniature tree trunk",(x,ty+.95,top+.27),(.12,.12,.28),RAFT,.026)
        ellipse(WORK,"Miniature green tree behind model house",(x,ty+.95,top+.65),
                (.24,.21,.43),SAGE if i%2==0 else mat("Fir green 1"),9)
    for i in range(11):
        x=-7.9+i*1.56
        box(WORK,"Small architectural model loose piece",(x,ty-1.82,top+.211),(.40,.22,.109),
            (BLUE,RAFT,CREAM)[i%3],.024)
    left_x,left_y=-17.67,36.62
    h=bench(WORK,"Rear wall blueprint workbench",left_x,left_y,12.62,2.9,2.96)
    stool(WORK,-19.84,34.34,OAK)
    box(WORK,"Prepared timber pinboard",(-17.33,39.84,Z+7.10),(10.14,.29,3.80),OAK,.069)
    box(WORK,"Inset pinboard cork",(-17.33,39.64,Z+7.10),(9.45,.14,3.35),CLAY,.037)
    for i in range(3):
        x=-20.32+i*2.94
        box(WORK,"Clipped vellum drawing posted above bench",(x,39.521,Z+7.15),(2.24,.066,2.59),CREAM,.029)
        for j in range(4):
            z=Z+6.43+j*.36
            box(WORK,"Fine graphite lines on displayed paper",(x-.14,39.477,z),(1.17+.22*((i+j)%2),.018,.028),
                OAK,.006)
        ellipse(WORK,"Brass paper tack",(x,39.452,Z+8.23),(.084,.057,.092),BRASS,8)
    for i in range(6):
        box(WORK,"Drawer tools on workbench",(-20.05+i*1.22,36.28,h+.085),(.49,.31,.14),(BRASS,LINEN,BLUE)[i%3],.035)
    lamp_x=-21.9
    box(WORK,"Small workbench lamp foot",(lamp_x,36.5,h+.15),(.71,.63,.26),BRASS,.06)
    section(WORK,"Small lamp neck",(lamp_x,36.5,h+.10),(lamp_x,36.50,h+1.11),.114,BRASS)
    ellipse(WORK,"Small bench lamp rounded linen shade",(lamp_x,36.5,h+1.19),(.66,.62,.36),LINEN,14)
    point("Desk light over pinned work", (lamp_x,36.46,h+.94),59,1.16)
    ht=tall_drawer(WORK,14.48,37.34,5.55,3.34)
    ellipse(WORK,"Warm wood globe support disk",(14.48,37.35,ht+.098),(.57,.56,.13),BRASS,12)
    ellipse(WORK,"Blue study globe",(14.48,37.35,ht+1.12),(1.03,1.03,1.0),DEEP_BLUE,18)
    for i in range(7):
        a=i*2.39996
        ellipse(WORK,"Globe shaped stand-in continent",(14.48+.73*math.cos(a),37.35+.75*math.sin(a),
                ht+.96+.37*(i%3)),(.27,.26,.16),SAGE,9)
    bookcase(WORK,20.52,36.99,6.92,5.53)
    ship_x,ship_y,deck_z=20.54,36.98,Z+5.66
    hull=[(ship_x-2.08,ship_y-.39,deck_z+.19),(ship_x+2.08,ship_y-.39,deck_z+.26),
          (ship_x+1.20,ship_y+.34,deck_z+.28),(ship_x-1.47,ship_y+.36,deck_z+.24),
          (ship_x-.77,ship_y,deck_z-.08),(ship_x+.94,ship_y,deck_z-.08)]
    mesh(WORK,"Bowed wooden toy sailboat hull",hull,[(0,1,2,3),(0,4,5,1),(1,5,2),(2,5,4,3),(3,4,0)],DARK)
    section(WORK,"Toy sailing mast",(ship_x,ship_y,deck_z+.24),(ship_x,ship_y,deck_z+3.05),.102,OAK)
    for side,h,w in [(-1,2.74,1.62),(1,2.38,1.68)]:
        p=[(ship_x+side*.1,ship_y-.05,deck_z+.46),(ship_x+side*w,ship_y-.03,deck_z+.56),
           (ship_x+side*.08,ship_y-.05,deck_z+h)]
        mesh(WORK,"Off-white miniature boat sail",p+[(x,y+.024,z) for x,y,z in p],
             [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],LINEN)


def storage_box(c,x,y,z,w,d,h,m):
    box(c,"Storage colored container base",(x,y,z+h/2),(w,d,h),m,.090)
    box(c,"Seated storage bin lid",(x,y,z+h+.043),(w+.13,d+.134,.12),m,.058)
    box(c,"Small storage box label",(x,y-d/2-.053,z+h*.52),(.42,.044,.22),LINEN,.023)
    if m==CLAY:
        box(c,"Crumpled tan tape strip",(x,y,z+h+.112),(.20,d-.08,.033),POTTERY,.014)


def cubby(c,x,y,w,h,big):
    n=3
    d=1.77 if big else 1.42
    stage=(h-.22)/n
    nose=GREY if big else RAFT
    for side in (-1,1):
        for end in (-1,1):
            box(c,"Storage rack edge upright",(x+side*(w/2-.067),y+end*(d/2-.06),Z+h/2),
                (.118,.16,h),nose,.032)
    for j in range(n+1):
        zz=Z+.14+j*stage
        box(c,"Storage rack broad pine shelf",(x,y,zz),(w,d,.163),PINE,.043)
        box(c,"Crossbar in storage rack",(x,y-d/2,zz-.055),(w+.07,.115,.15),nose,.027)
        if j==n:
            continue
        for i in (-1,1):
            xx=x+i*w*.235
            m=(SAGE,RED,CLAY,GREY)[(j+(i>0))%4]
            storage_box(c,xx,y-.08,zz+.091,w*.41,d*.76,stage*.77,m)
        box(c,"Central cubby separator",(x,y,zz+stage/2),(.124,d,stage-.135),nose,.028)
    if big:
        z=Z+.14+n*stage+.09
        for i,fac in [(-1,.83),(1,.75)]:
            storage_box(c,x+i*w*.251,y-.01,z,w*.40,d*.82,1.27*fac,CLAY)
        # Angled bracket at the side of the shelf catches light.
        section(c,"Steel diagonal shelf brace",(x-w/2,y+d/2,Z+.37),(x+w/2,y+d/2,Z+h-.29),.11,nose,.033)


def crate(c,x,y,z,w,d,h):
    box(c,"Solid antique crate boards",(x,y,z+h/2),(w,d,h),PINE,.088)
    for j in (-1,1):
        box(c,"Timber box side raised framing",(x+j*(w*.5-.12),y-d/2-.068,z+h*.5),
            (.23,.14,h),OAK,.035)
    for zz in (z+.10,z+h-.12):
        box(c,"Wooden box horizontal band",(x,y-d/2-.073,zz),(w,.14,.24),OAK,.045)
    for s in (-1,1):
        section(c,"Dovetailed diagonal X crate brace",(x-s*(w/2-.25),y-d/2-.13,z+.22),
                (x+s*(w/2-.25),y-d/2-.13,z+h-.18),.17,RAFT,.035)


def storage_art():
    for c,sign in ((LEFT,-1),(RIGHT,1)):
        for x,y,w in ARCHES:
            if sign*x>0:
                storage_arch(c,x,y,w)
        cubby(c,sign*45.19,28.79,9.20,8.35,True)
        cubby(c,sign*63.08,18.79,4.45,5.01,False)
        for y,w in [(34.05,3.04),(36.15,3.52)]:
            storage_box(c,sign*54.04,y,Z,w,1.35,1.60,CLAY)
        box(c,"Golden square lantern on attic floor",(sign*64.13,17.58,Z+.47),
            (.71,.71,.85),BULB,.13)
        point("Warm cube beside storage", (sign*64.04,17.31,Z+.65),28,.51)
    for x,y,z,w,d,h in [(52.12,29.45,Z,3.24,2.13,2.18),(52.22,29.55,Z+2.18,2.74,1.83,1.91),
                        (50.83,33.55,Z,3.15,2.03,2.01),(50.96,33.55,Z+2.00,2.72,1.73,1.65),
                        (50.95,33.55,Z+3.65,2.42,1.51,1.50)]:
        crate(RIGHT,x,y,z,w,d,h)
    for x,y,z,w,d,h in [(-64.7,19.75,Z,2.45,1.81,1.06),(-64.6,19.73,Z+1.04,2.19,1.63,.99),
                        (-64.67,19.64,Z+2.0,1.64,1.42,.83)]:
        storage_box(LEFT,x,y,z,w,d,h,SAGE if h> .95 else CLAY)
    runner=patterned("III red amber side gallery runner",(.39,.124,.091),(.63,.43,.24),"rug")
    for x in (-31.07,31.43):
        carpet_rect(DECK,"Long side gallery runner beneath the loft supports",x,11.43,4.71,24.53,runner)
    oval_carpet()


POTTERY=color("III terracotta hobby table accent",(.61,.276,.086),.70)
DEEP_BLUE=color("III dark blue painted miniatures",(.058,.14,.29),.63)


def review_edge():
    # Give the sectional illustration a retained strip of roof ahead of the
    # cut. The full hips are saved in the assembled house and export.
    slate=roof_tile_material()
    xs=sorted({-72,-48.65,-18.2,0,18.2,49.7,73.5}
              |{float(i) for i in range(-71,74,2)})
    def ledge(x):
        return min(51.65,28.14+1.012*(x+72),28.14+1.012*(73.5-x))+max(0,3.87-.213*abs(x))
    def crown(x):
        return ledge(x)+.49
    count=len(xs)
    lower=[(x,7.62,ledge(x)) for x in xs]
    upper=[(x,19.80-6*max(0,1-abs(x)/18.2),crown(x)) for x in xs]
    obj=mesh(REVIEW,"Complete slate outline of section",lower+upper,
             [(i,i+1,i+1+count,i+count) for i in range(count-1)],slate)
    uv=obj.data.uv_layers.new()
    for pol in obj.data.polygons:
        for idx in pol.loop_indices:
            x,y,z=(lower+upper)[obj.data.loops[idx].vertex_index]
            uv.data[idx].uv=(x/11.1,y/7.5)
    # The rear roof blocks the sky behind the finished attic. In the cut,
    # reproduce its visible ceiling at the projection of the retained strip.
    yback=40.74
    t=(yback-EYE[1])/(lower[0][1]-EYE[1])
    backing=[(EYE[0]+(x-EYE[0])*t,EYE[2]+(z-EYE[2])*t+.18) for x,_,z in lower]
    for (a,h),(b,j) in zip(backing,backing[1:]):
        if max(h,j)>Z:
            if h<Z:
                a+=(b-a)*(Z-h)/(j-h)
                h=Z
            if j<Z:
                b=a+(b-a)*(Z-h)/(j-h)
                j=Z
            profile(REVIEW,"Timber lining behind the cut roof",[(a,Z-.055),(b,Z-.055)],
                    [(a,h),(b,j)],yback,RAFT,tex=(5.3,4.95))
    for (a,h),(b,j) in zip(backing,backing[1:]):
        if min(h,j)>Z+.63:
            section(REVIEW,"Dark rear structural roof beam",(a,yback-.195,h-.56),
                    (b,yback-.195,j-.56),.54,RAFT,.047)
    for start,end in [(-76,-25),(25,76)]:
        for x in range(start,end,3):
            for (a,h),(b,j) in zip(backing,backing[1:]):
                if a<=x<b:
                    top=h+(j-h)*(x-a)/(b-a)-.76
                    if top>Z+.85:
                        bottom=max(Z+.10,min(top-.30,min(height(p,x,40.31) for p in HIP)-.11))
                        if top>bottom:
                            section(REVIEW,"Fir joints visible between truss bays",(x,yback-.14,bottom),
                                    (x,yback-.14,top),.094,WOOD,.012)
                    break
    for a,b in zip(lower,lower[1:]):
        section(REVIEW,"Light timber at exposed section",a,b,.34,PINE,.046)
    for i,(a,b) in enumerate(zip(upper,upper[1:])):
        for h in (.03,.16):
            t=math.sin(i*1.71+h*3)*.18
            p=(a[0],a[1]+.04,a[2]+h+t)
            q=(b[0],b[1]+.04,b[2]+h+math.sin((i+1)*1.71+h*3)*.18)
            section(REVIEW,"Snow outline over section roof",p,q,.36,SNOW,.115)

    for x in XSTAIRS:
        box(REVIEW,"Section backing under upper staircase",(x,9.42,24.2),(7.83,.33,6.6),WOOD)
        slab(REVIEW,"Section detail at stairwell elbow",(x-3.86,-.2,x+3.86,9.51),21.57,PINE,.28)
        lamp=point("Warm fill inside the illustrated stairwell",(x,5.4,24.55),63,.59)
        LIGHTS.objects.unlink(lamp)
        REVIEW.objects.link(lamp)
    for x,y,z,power,size in [(0,-9,44,590,28),(-49,10,38,285,15),(49,10,38,285,15)]:
        lamp=point("Studio fill for sectional comparison",(x,y,z),power,size,"AREA",(1,.76,.51))
        LIGHTS.objects.unlink(lamp)
        REVIEW.objects.link(lamp)
        lamp.rotation_euler=(Vector((x*.78,29,30))*S-lamp.location).to_track_quat("-Z","Y").to_euler()


def install_lights():
    for c,x,y,bottom,power in [
        (WORK,0,36.6,44.4,277),
        (WORK,-15.7,31.2,roof_h(-15.7,31.2)-3.0,207),
        (WORK,15.7,31.2,roof_h(15.7,31.2)-3.0,207),
        (LEFT,-45.4,28.65,roof_h(-45.4,28.65)-2.75,175),
        (RIGHT,45.4,28.65,roof_h(45.4,28.65)-2.75,175),
    ]:
        hanging(c,x,y,bottom,power)


def set_camera(eye,target,lens):
    camera=SCENE.camera
    camera.location=Vector(eye)*S
    camera.rotation_euler=(Vector(target)*S-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens=lens
    camera.data.clip_end=500


def set_cut(enabled):
    for c in EXISTING:
        c.hide_render=SOURCE_RENDER_FLAGS[c] or (enabled and c not in (LIGHTS,bpy.data.collections["Winter setting"]))
    for c in (FRONT_ROOF,FRONT_FACE):
        c.hide_render=enabled
    for obj in STAIRS.objects:
        if not obj.name.startswith("Attic last flight"):
            obj.hide_render=enabled
    REAR_ROOF.hide_render=enabled
    for obj in GA.objects:
        if obj.name.startswith("Gable raked outer board"):
            obj.hide_render=enabled
    REVIEW.hide_render=not enabled
    REVIEW.hide_viewport=not enabled


def shot(suffix,eye,target,lens,w,h,samples):
    set_camera(eye,target,lens)
    SCENE.render.resolution_x=w
    SCENE.render.resolution_y=h
    SCENE.render.resolution_percentage=100
    SCENE.render.image_settings.file_format="PNG"
    SCENE.cycles.samples=samples
    out=Path("/tmp/left-alone-third-floor") if QUICK else ROOT/"exports"
    out.mkdir(parents=True,exist_ok=True)
    SCENE.render.filepath=str(out/f"{NAME}_{suffix}.png")
    bpy.ops.render.render(write_still=True)


def verify():
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()

    def cast(a,b):
        p,q=Vector(a)*S,Vector(b)*S
        d=q-p
        h=SCENE.ray_cast(deps,p,d.normalized(),distance=d.length)
        return h[4].name if h[0] else ""

    count=0
    for x,y,w in ARCHES:
        for dx in (-w*.29,0,w*.29):
            for dz in (2.65,4.1):
                hit=cast((x+dx,y-1.15,Z+dz),(x+dx,y+1.15,Z+dz))
                assert not hit,(x,y,dx,dz,hit)
                count+=1
    stair_count=0
    for x,entry in zip(XSTAIRS,ENTRY_X):
        corner=x-math.copysign(WIDTH/2,x-entry)
        for name,steps,begin,end in (
            ("Attic lower flight",12,(entry,LAND_Y,14),(corner,LAND_Y,TURN_Z)),
            ("Attic last flight",10,(x,STAIR_Y[0],TURN_Z),(x,STAIR_Y[1],Z)),
        ):
            for i in (0,steps//3,2*steps//3,steps-1):
                t=(i+.48)/steps
                xx=begin[0]+(end[0]-begin[0])*t
                yy=begin[1]+(end[1]-begin[1])*t
                zz=begin[2]+(end[2]-begin[2])*(i+1)/steps
                hit=cast((xx,yy,zz+5.55),(xx,yy,zz-.28))
                assert hit.startswith(name),(name,xx,yy,zz,hit)
                stair_count+=1
        assert cast((x,11.5,TURN_Z+5.54),(x,11.5,TURN_Z-.12)).startswith("Attic elbow landing")
        assert cast((x,-7.2,Z+5.55),(x,-7.2,Z-.12)).startswith("III jointed attic plank deck")
        stair_count+=2

    approach_count=0
    for x,entry in zip(XSTAIRS,ENTRY_X):
        direction=math.copysign(1,x)
        for offset in (-2.1,0,2.1):
            hit=cast((entry-direction*3,LAND_Y+offset,17.9),(entry-direction*.12,LAND_Y+offset,17.9))
            assert not hit,(entry,offset,hit)
            hit=cast((x+offset,-6.25,Z+4.1),(x+offset,-9.8,Z+4.1))
            assert not hit,(x,offset,hit)
            approach_count+=2

    roof_count=0
    for x,y in [(8,16),(-34,25),(39,25),(14,34),(-9,5),(45,-10),(58,24),(-19.6,39.8),(19.6,39.8)]:
        hit=cast((x,y,Z+5.9),(x,y,58))
        assert "wooden underside" in hit,(x,y,hit)
        roof_count+=1
    result={"arch_clearance_rays":count,"stair_samples":stair_count,"landing_approach_rays":approach_count,
            "roof_underside_rays":roof_count,
            "max_stair_rise_studs":.65,
            "min_stair_run_studs":min((STAIR_Y[0]-STAIR_Y[1])/10,
                                      (XSTAIRS[1]-WIDTH/2-ENTRY_X[1])/12)}
    print("VERIFICATION",json.dumps(result),flush=True)
    return result


def groups_for_export(groups):
    for collection in groups:
        if collection!=LIGHTS:
            yield collection
            yield from groups_for_export(collection.children)


if __name__=="__main__":
    install_vertical_connections()
    build_roof()
    wooden_back()
    model_workshop()
    storage_art()
    install_lights()
    review_edge()
    set_cut(False)
    SCENE.render.engine="CYCLES"
    SCENE.cycles.use_denoising=True
    checks=verify()
    exterior=((149,-175,101),(0,11,24),43)
    if not QUICK:
        set_camera(*exterior)
        SCENE.render.resolution_x=1440
        SCENE.render.resolution_y=850
        SCENE.cycles.samples=24
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f"{NAME}.blend"))
        audit=export_batches(SCENE,groups_for_export((*EXISTING,*NEW)),ROOT/"exports"/f"{NAME}.glb")
        (ROOT/"exports"/f"{NAME}_report.json").write_text(json.dumps({
            "metres_per_stud":S,"source_blend_sha256":SOURCE_HASH,
            "checks":checks,"geometry":audit,
        },indent=2)+"\n")
        print("EXPORT",json.dumps(audit),flush=True)
    set_cut(True)
    shot("attic_cutaway",EYE,AIM,LENS,1254 if QUICK else W,291 if QUICK else H,10 if QUICK else 32)
    if not QUICK:
        set_cut(False)
        shot("exterior",*exterior,1440,850,26)
        for name,eye,aim,lens in [
            ("workshop",(0,1.4,35.4),(0,34,35.2),26),
            ("left_storage",(-37,12.0,34.8),(-50,33.3,33.5),24),
            ("right_storage",(38,12.0,34.8),(50,33.3,33.5),24),
        ]:
            shot(name,eye,aim,lens,1130,760,23)
