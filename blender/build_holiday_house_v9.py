"""Build the second floor of Left Alone over the approved V8 ground floor."""

import json
import math
import random
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[1]
NAME = "left_alone_holiday_house_v9"
QUICK = "--quick" in sys.argv
V8 = runpy.run_path(str(ROOT / "blender/build_holiday_house_v8.py"))
V8["build_base"]()
group, box, mesh, ellipse, wall, slab, arch, section = (
    V8[n] for n in ("group", "box", "mesh", "ellipse", "wall", "slab", "arch", "section")
)
point, mat, color, window = (V8[n] for n in ("point", "mat", "color", "window"))
S = V8["STUD"]
Z, TOP = 14.0, 27.45
OAK, CREAM, BRICK, DARK, PLANKS, STONE = (
    V8[n] for n in ("oak", "cream", "brick", "night", "maple", "limestone")
)
SCENE = V8["scene"]
RNG = random.Random(20261130)
W, H = 1634, 336
EYE, AIM, LENS = (7.5, -205, 117), (7.5, 32.5, 17.2), 54
CUT_LIGHTS = []
UPPER = [group(f"II {n}") for n in ("Deck","Gallery", "Blue bedroom", "Green bedroom", "Playroom",
                                    "Library", "Side landing", "Exterior shell", "Ceiling","Door leaves")]
DECK,GALLERY,BLUE,SAGE,PLAY,LIBRARY,BALCONY,CLOSURE,ROOF,LEAVES = UPPER
TRANSITION = V8["upper_flights"]
BASE_CEILING = V8["ceiling"]
ALABASTER=mat("Foyer warm ivory paint")
LINEN=mat("Warm lamp linen")
BRASS=mat("Aged brass")
AMBER=mat("Warm holiday lights")
BURGUNDY=mat("Christmas fabric")
BLUE_WALL=mat("Blue bedroom walls")
GREEN_WALL=mat("Sage bedroom walls")
PLAY_WALL=mat("Golden playroom walls")
LIBRARY_WALL=mat("Library walnut wall")
WINTER_GLASS=color("II deep blue rear window glass",(.067,.177,.385),.40,.10)
DEEP=mat("Ground dark shellac oak")
PLAID=mat("Blue and linen check")
TARTAN=mat("Deep garnet tartan")
WINE=mat("Ground cranberry wool")
SAGE_WOOL=color("II sage quilt linen",(.21,.25,.16),.85)
BLUE_COTTON=color("II blue cushions",(.15,.24,.39),.87)
CREAM_COTTON=color("II linen bedding",(.71,.63,.48),.90)
TOY_COLORS=[BURGUNDY,BLUE_COTTON,SAGE_WOOL,color("II ochre toy paint",(.49,.26,.05),.65)]
POT=color("II fired terracotta",(.38,.19,.095),.64)
LEAF=[mat(f"Fir green {i}") for i in range(3)]
STAIR_X=(-48.0,54.1)
ENTRY_X=(-21.2,21.2)
CONNECT_Y=(20.55,27.74)
RISE_Y=(27.74,36.30)
HEAD_SLOT=13.73
ARCH_Y, REAR = 42.25, 51.85

# Landings spread towards the sides under the gallery cut. Each tapered
# stair slot is cut through both the new deck and the V8 ceiling beneath it.
HOLES=[
    (-52.58,20.55,-16.66,27.74),(16.66,20.55,58.68,27.74),
    (-52.58,27.74,-43.42,36.30),(49.52,27.74,58.68,36.30),
    (-25.62,HEAD_SLOT,-16.66,20.55),(16.66,HEAD_SLOT,25.62,20.55),
]
FOOTPRINT=[(-69,17.25,70.3,REAR),(-52.7,5.0,58.8,17.25)]


def tile_slab(c,name,region,holes,z,depth,m,uv=None):
    a,b,d,e=region
    contained=[(max(a,x),max(b,y),min(d,u),min(e,v))
               for x,y,u,v in holes if x<d and u>a and y<e and v>b]
    xs=sorted({a,d}|{edge for x,_,u,_ in contained for edge in (x,u)})
    ys=sorted({b,e}|{edge for _,y,_,v in contained for edge in (y,v)})
    for x,u in zip(xs,xs[1:]):
        for y,v in zip(ys,ys[1:]):
            p,q=(x+u)/2,(y+v)/2
            if not any(a0<p<a1 and b0<q<b1 for a0,b0,a1,b1 in contained):
                slab(c,name,(x,y,u,v),z,m,depth,uv)


def rail(c,name,a,b,z,m=OAK,top=3.0,posts=True):
    ax,ay=a
    bx,by=b
    d=math.hypot(bx-ax,by-ay)
    angle=math.atan2(by-ay,bx-ax)
    box(c,name+" handrail",((ax+bx)/2,(ay+by)/2,z+top),(d,.31,.23),m,.064,angle)
    box(c,name+" sill",((ax+bx)/2,(ay+by)/2,z+.27),(d,.29,.19),m,.038,angle)
    n=max(2,round(d/.98))
    for i in range(1,n):
        x=ax+(bx-ax)*i/n
        y=ay+(by-ay)*i/n
        box(c,name+" lathed baluster",(x,y,z+top/2),(.19,.19,top-.43),m,.045)
        ellipse(c,name+" baluster bead",(x,y,z+top*.46),(.142,.142,.31),m,8)
    if posts:
        for x,y in (a,b):
            box(c,name+" chamfered newel",(x,y,z+top*.5),(.50,.50,top+.22),m,.077)
            box(c,name+" turned cap plinth",(x,y,z+top+.15),(.64,.64,.16),m,.047)
            ellipse(c,name+" polished finial",(x,y,z+top+.36),(.23,.23,.24),m,10)


def stair(c,name,x,y0,y1,z0,z1,n,width=8.0,material=OAK,indoor=True):
    rise=(z1-z0)/n
    run=(y1-y0)/n
    direction=math.copysign(1,run)
    for i in range(n):
        y=y0+(i+.5)*run
        surface=z0+(i+1)*rise
        t=.65 if indoor else .54
        box(c,name+" tread",(x,y,surface-t/2),(width,abs(run),t),material,.046)
        if indoor:
            carpet=mat("Crimson rug lattice")
            box(c,name+" garnet tread runner",(x,y,surface+.029),(width*.59,abs(run)-.016,.051),
                carpet,.013,uv=(1.86,1.33))
            box(c,name+" garnet riser runner",(x,y-run/2-.020*direction,surface-rise/2),
                (width*.59,.034,rise-.018),carpet,.012,uv=(1.86,1.33))
    guard=OAK if indoor else CREAM
    for side in (-1,1):
        xx=x+side*(width/2+.29)
        section(c,name+" sloped handrail",(xx,y0,z0+3.28),(xx,y1,z1+3.28),.29,guard,.061)
        section(c,name+" lower stringer",(xx,y0,z0-.17),(xx,y1,z1-.17),.36,material,.062)
        for i in range(n):
            t=(i+.38)/n
            y=y0+(y1-y0)*t
            z=z0+(z1-z0)*t
            box(c,name+" upright spindle",(xx,y,z+1.66),(.185,.185,2.84),guard,.037)
        for y,z in [(y0,z0),(y1,z1)]:
            box(c,name+" heavy post",(xx,y,z+1.71),(.58,.58,3.49),guard,.081)
            ellipse(c,name+" shaped post cap",(xx,y,z+3.55),(.258,.258,.22),guard,10)


def install_stairs():
    bpy.data.batch_remove(ids=list(TRANSITION.objects)+list(BASE_CEILING.objects))
    TRANSITION.hide_render=False
    BASE_CEILING.hide_render=False
    for bounds in [(-50,-26,-25.62,33.39),(-16.66,-33.55,16.66,33.39),
                   (25.62,-26,70.55,33.39),(-41.05,33.39,48.75,56.54),
                   (-25.62,-33.55,-16.66,.62),(16.66,-33.55,25.62,.62),
                   (-73.55,-20.55,-50,33.39)]:
        tile_slab(BASE_CEILING,"Ground ceiling under upper deck",bounds,HOLES,13.66,.44,ALABASTER)
    for x,end in zip(ENTRY_X,STAIR_X):
        left,right=sorted((x,end))
        a,b=left-4.36,right+4.36
        y0,y1=CONNECT_Y
        slab(TRANSITION,"Lateral stair crossover", (a,y0,b,y1),9.95,PLANKS,.59,(9.5,5.3))
        direction=1 if end>x else -1
        inside=x+direction*4.42
        rail(TRANSITION,"Crossover inner-side guard",(inside,y0+.13),(end,y0+.13),9.95,top=2.89)
        out=end-direction*4.50
        rail(TRANSITION,"Crossover rear guard",(x,y1-.10),(out,y1-.10),9.95,top=2.89)
        for edge in (a+.10,b-.10):
            rail(TRANSITION,"Crossover end guard",(edge,y0+.13),(edge,y1-.13),9.95,top=2.89)
        stair(GALLERY,"Side indoor flight",end,*RISE_Y,9.95,14,7)
        # Rim boards on the near face conceal the exposed slab edge while
        # leaving the V8 flight throat and lateral path behind open.
        if end<x:
            lo,hi=a+.08,x-4.42
        else:
            lo,hi=x+4.42,b-.08
        box(TRANSITION,"Crossover dark boxed rim",((lo+hi)/2,y0-.035,11.83),
            (hi-lo,.25,3.62),DEEP,.045)
    for i,region in enumerate(FOOTPRINT):
        tile_slab(DECK,f"Sectioned plank floor {i+1}",region,HOLES,Z,.34,PLANKS,(9.5,5.3))
    fascia=DEEP
    for x0,x1,y in [(-69,-52.7,17.25),(-52.7,58.8,5.0),(58.8,70.3,17.25)]:
        box(DECK,"Deep gallery rim joist",((x0+x1)/2,y-.051,13.51),(x1-x0,.37,.98),fascia,.045)
    for x,y0,y1 in [(-52.7,5.0,17.25),(58.8,5.0,17.25)]:
        box(DECK,"Profiled stair-side gallery rim",(x,(y0+y1)/2,13.51),(.35,y1-y0,.98),fascia,.042)


def painted_wall(c,name,x0,x1,y,material,opening=None):
    apertures=[(opening[0]-x0,opening[1],18.4,24.9)] if opening else ()
    wall(c,name,(x1,y),(x0,y),TOP,BRICK,
         [(x1-x0-u,w,l,h) for u,w,l,h in apertures],bottom=Z,thickness=.84,lining=material)
    for lo,hi in ([(x0,opening[0]-opening[1]/2),(opening[0]+opening[1]/2,x1)] if opening else [(x0,x1)]):
        for j in range(max(1,int((hi-lo)/2.0))):
            n=max(1,int((hi-lo)/2.0))
            x=lo+(hi-lo)*(j+.5)/n
            box(c,name+" inset panel stile",(x,y-.510,20.75),(.135,.110,12.2),material,.025)
    box(c,name+" skirting board",((x0+x1)/2,y-.54,14.44),(x1-x0,.18,.43),OAK,.039)
    box(c,name+" small ceiling cornice",((x0+x1)/2,y-.545,26.95),(x1-x0,.28,.27),CREAM,.053)
    if opening:
        x,w=opening
        window(c,name+" winter sash",x,y-.438,w,18.4,6.5)
        for obj in c.objects:
            if obj.name.startswith(name+" winter sash colored pane"):
                obj.data.materials[0]=WINTER_GLASS


def shells():
    for c,(x0,x1,paint,x,w) in zip((BLUE,SAGE,PLAY,LIBRARY),[
        (-68.6,-33.1,BLUE_WALL,-49.1,7.35),
        (-33.1,1.65,GREEN_WALL,-14.6,7.50),
        (1.65,35.9,PLAY_WALL,19.2,7.70),
        (35.9,69.88,LIBRARY_WALL,0,0),
    ]):
        painted_wall(c,"Recessed rear wall",x0,x1,REAR,paint,(x,w) if w else None)
    # Join the rear wall at its inside face. The two walls at the sides own
    # the external joints and remain in the photographic cutaway.
    for c,x in [(BLUE,-69),(LIBRARY,70.3)]:
        a,b=((x,17.25),(x,51.41)) if x>0 else ((x,51.41),(x,17.25))
        holes=[(7.3,5.45,Z,23.88)] if x>0 else [(26.0,5.25,Z,23.45)]
        wall(c,"Brick side wall with framed door",a,b,TOP,BRICK,holes,
             bottom=Z,lining=ALABASTER)
        angle=math.pi/2 if x>0 else -math.pi/2
        door(c,x,24.55 if x>0 else 25.41,5.45 if x>0 else 5.25,angle,exterior=x>0)
    # The photographic section stops at the gallery fascia. The enclosure
    # continues forward to the approved V8 street wall so the room deck
    # and the street façade can use the same assembled model.
    for x,a,b in [(-50,17.25,-26.08),(70.3,-26.08,17.25),
                  (-27.6,-26.92,-33.58),(30,-33.58,-26.92)]:
        wall(CLOSURE,"Upper side enclosure",(x,a),(x,b),TOP,BRICK,bottom=Z,lining=ALABASTER)
    for a,b,windows in [
        ((-69,17.25),(-50,17.25),[(-61.8,6.1)]),
        ((-50,-26.5),(-27.6,-26.5),[(-40,6.1)]),
        ((-27.6,-34),(30,-34),[(-17.6,6.7),(0,6.7),(18.6,6.7)]),
        ((30,-26.5),(70.3,-26.5),[(41.3,5.9),(57.9,6.3)]),
    ]:
        wall(CLOSURE,"Upper red brick street facade",a,b,TOP,BRICK,
             [(x-a[0],w,17.2,23.8) for x,w in windows],bottom=Z,lining=ALABASTER)
        for x,w in windows:
            window(CLOSURE,"Upper front window",x,a[1]-.431,w,17.2,6.60,front=True)
    for bounds in [(-69,17.25,70.3,REAR),(-50,-26.5,70.3,17.25),(-27.6,-34,30,-26.5)]:
        slab(ROOF,"Second-floor plaster ceiling",bounds,27.78,ALABASTER,.34)

    # Three front-facing arches frame shallow passages which connect sideways
    # between adjacent rooms. The wall behind each is the lit rear face of
    # the bay visible in the reference, with both return routes open in plan.
    for i,(c,x) in enumerate(zip((BLUE,SAGE,PLAY),(-30.9,2.65,35.50)),1):
        left,right=x-4.66,x+4.66
        for a,b in ((left-.63,left),(right,right+.63)):
            wall(c,f"Arched passage {i} pier",(a,ARCH_Y),(b,ARCH_Y),24.95,ALABASTER,bottom=Z,thickness=.90)
        arch(c,f"Arched passage {i}",x,ARCH_Y,9.32,20.15,3.68,24.95,base=Z)
        wall(c,f"Arched passage {i} oak rear panel",(left-.12,49.15),(right+.12,49.15),TOP,DEEP,
             bottom=Z,thickness=.35)
        for j in range(9):
            panel=left+.53+j*1.03
            box(c,"Vertical oak seam at passage back",(panel,48.947,19.34),
                (.091,.14,10.43),OAK,.027)
        box(c,"Arched passage warm wall sconce backplate",(x,48.91,20.6),(.48,.23,.91),BRASS,.07)
        ellipse(c,"Arched passage amber globe",(x,48.72,20.9),(.22,.22,.32),AMBER,10)
        point(f"Arch {i} light pool",(x,47.88,21.36),125,(1,.62,.31),1.20)
        for side in (-1,1):
            xx=x+side*5.28
            # A narrow angled jamb accent joins the alcove to the adjacent
            # colored panel without closing the sideways opening.
            box(c,"Cream rounded alcove edge",(xx,42.38,19.42),(.35,.46,10.83),CREAM,.075)
    for x in (-30.9,2.65,35.5):
        wall(DECK,"Rear division beyond side opening",(x,49.35),(x,51.41),TOP,ALABASTER,bottom=Z,thickness=.52)


def door(c,x,y,w,angle,exterior=False):
    ca,sa=math.cos(angle),math.sin(angle)
    def part(group,name,u,v,z,size,m,edge=0):
        return box(group,name,(x+u*ca-v*sa,y+u*sa+v*ca,z),size,m,edge,angle)
    for side in (-1,1):
        part(c,"Door molded jamb",side*(w/2+.12),0,18.9,(.39,.78,9.8),CREAM,.063)
    part(c,"Door stepped head trim",0,0,23.80,(w+.67,.78,.38),CREAM,.067)
    part(LEAVES,"Wooden door leaf",0,0,18.8,(w-.31,.25,9.57),DEEP,.092)
    for z in (16.5,20.62):
        part(LEAVES,"Inset lower door panel",0,-.15,z,(w-1.03,.10,2.81),OAK,.08)
    glazed=V8["glassblue"]
    for i in (-1,1):
        for z in (20.12,21.78):
            part(LEAVES,"Door divided light",i*.58,-.218,z,(1.04,.09,1.36),glazed,.04)
    part(LEAVES,"Brass door knob",w/2-.85,-.235,18.29,(.24,.14,.22),BRASS,.06)
    if exterior:
        box(BALCONY,"Bronze outdoor sconce",(70.91,y-3.8,21.37),(.58,.70,.96),BRASS,.073)
        ellipse(BALCONY,"Outdoor amber light lens",(71.22,y-3.8,21.32),(.27,.24,.43),AMBER,10)
        point("Balcony door warm light",(72.16,y-3.8,21.4),140,(1,.69,.42),1.35)


def balcony():
    slab(BALCONY,"Right side timber landing",(70.75,17.25,84.7,29.1),14,STONE,.57,(7.2,6.2))
    rail(BALCONY,"Pale balcony outer rail",(84.45,17.25),(84.45,28.88),Z,CREAM)
    rail(BALCONY,"Pale balcony rear rail",(71.12,28.87),(84.04,28.87),Z,CREAM)
    rail(BALCONY,"Pale balcony short front rail",(71.06,17.52),(76.43,17.52),Z,CREAM)
    for x in (72.6,83.91):
        for y in (18.05,27.9):
            box(BALCONY,"Footed balcony support post",(x,y,6.83),(.92,.90,13.63),DEEP,.091)
    stair(BALCONY,"Exterior limestone stair",80.55,-7.15,17.25,.46,14,22,7.36,STONE,indoor=False)
    slab(BALCONY,"Lower stair patio stone",(75.65,-11.1,85.45,-7.15),.46,STONE,.44,(6.5,4.0))
    plant(BALCONY,73.28,18.79,Z,.86,conifer=True)


def lamp(c,name,x,y,z,power=65):
    ellipse(c,name+" turned foot",(x,y,z+.115),(.35,.35,.135),BRASS,12)
    box(c,name+" narrow stem",(x,y,z+.55),(.115,.115,.94),BRASS,.032)
    lower,upper=[],[]
    for i in range(22):
        a=i*math.tau/22
        r=1.00+(.048 if i%2 else -.035)
        lower.append((x+r*math.cos(a),y+r*math.sin(a),z+1.05))
        upper.append((x+r*.56*math.cos(a),y+r*.56*math.sin(a),z+2.02))
    mesh(c,name+" pleated linen shade",lower+upper,
         [(i,(i+1)%22,(i+1)%22+22,i+22) for i in range(22)],LINEN)
    ellipse(c,name+" glowing globe",(x,y,z+1.32),(.45,.45,.38),AMBER,10)
    point(name+" warm lamp pool",(x,y-.33,z+1.25),power,(1,.73,.46),1.45)


def curtains(c,x,y,w):
    box(c,"Curtain aged brass rod",(x,y-.19,25.46),(w+1.65,.104,.104),BRASS,.04)
    for s in (-1,1):
        ellipse(c,"Rod carved finial",(x+s*(w+1.88)/2,y-.19,25.46),(.21,.13,.13),BRASS,10)
        center=x+s*(w/2+.06)
        for j in range(8):
            xx=center+(j-3.5)*.18
            depth=.19+.10*(j%2)
            box(c,"Pale linen curtain gathered fold",(xx,y-depth-.09,21.93),
                (.215,.23,6.70-.10*(j%3)),CREAM_COTTON,.080)
        box(c,"Curtain draped bottom edge",(center,y-.32,18.61),(1.43,.25,.18),CREAM_COTTON,.043)


def wood_chest(c,name,x,y,w,d,h,drawers=3):
    box(c,name+" carcass",(x,y,Z+h/2),(w,d,h),DEEP,.081)
    box(c,name+" rolled top",(x,y,Z+h+.08),(w+.32,d+.34,.25),OAK,.093)
    for side in (-1,1):
        for end in (-1,1):
            box(c,name+" carved foot",(x+side*(w/2-.22),y+end*(d/2-.22),Z+.22),
                (.36,.39,.46),OAK,.056)
    for j in range(drawers):
        z=Z+.50+(h-.66)*(j+.5)/drawers
        box(c,name+" recessed drawer",(x,y-d/2-.065,z),(w-.35,.18,(h-.77)/drawers),OAK,.061)
        for side in (-1,1):
            ellipse(c,name+" brass drawer pull",(x+side*w*.22,y-d/2-.23,z),
                    (.12,.105,.095),BRASS,8)
    return Z+h+.21


def small_table(c,name,x,y,w,d,h,roundtop=False):
    if roundtop:
        ellipse(c,name+" rounded solid top",(x,y,Z+h),(w/2,d/2,.15),OAK,18)
        box(c,name+" pedestal stem",(x,y,Z+h*.49),(.40,.39,h-.22),DEEP,.10)
        ellipse(c,name+" turned pedestal base",(x,y,Z+.20),(w*.33,d*.33,.15),OAK,14)
    else:
        box(c,name+" rounded tabletop",(x,y,Z+h),(w,d,.22),OAK,.087)
        box(c,name+" carved apron",(x,y,Z+h-.23),(w-.18,d-.21,.28),DEEP,.053)
        for a in (-1,1):
            for b in (-1,1):
                xx,yy=x+a*(w/2-.21),y+b*(d/2-.20)
                box(c,name+" tapered leg",(xx,yy,Z+(h-.22)/2),(.22,.22,h-.22),OAK,.055)
                ellipse(c,name+" turned leg detail",(xx,yy,Z+.66),(.15,.15,.22),DEEP,8)
    return Z+h+.14


def plants(c,x,y,z,size=1,red=False):
    for i in range(14):
        a=i*2.39996
        r=size*(.30+.37*(i%5)/4)
        leaf=(x+math.cos(a)*r,y+math.sin(a)*r,z+size*(.73+.48*((i%7)/6)))
        section(c,"Potted leaf stem",(x,y,z+.32*size),leaf,.039*size,LEAF[1],.01)
        ob=ellipse(c,"Potted wax leaf",(0,0,0),(.29*size,.14*size,.073*size),LEAF[i%3],9)
        ob.location=Vector(leaf)*S
        ob.rotation_euler=(math.cos(a)*.38,math.sin(a)*.39,a)
        if red and i%2==0:
            ellipse(c,"Poinsettia crimson crown",(leaf[0],leaf[1],leaf[2]+.14),(.20*size,.19*size,.105*size),
                    BURGUNDY,9)


def plant(c,x,y,z,size=1,conifer=False,red=False):
    ellipse(c,"Handmade orange clay pot",(x,y,z+.32*size),(.43*size,.40*size,.34*size),POT,13)
    ellipse(c,"Round rolled clay pot brim",(x,y,z+.56*size),(.45*size,.42*size,.088*size),POT,12)
    if conifer:
        box(c,"Fir sapling trunk",(x,y,z+.98*size),(.15*size,.13*size,.95*size),OAK,.030)
        for j in range(7):
            r=(.87-.091*j)*size
            h=z+(1.02+j*.38)*size
            pts=[(x+r*math.cos(i*math.tau/13),y+r*math.sin(i*math.tau/13),h)
                 for i in range(13)]+[(x,y,h+1.23*size)]
            mesh(c,"Bough of potted spruce",pts,[(i,(i+1)%13,13) for i in range(13)],LEAF[j%3])
    else:
        plants(c,x,y,z+.48*size,size,red)


def rug_material(name,bg,mid,light):
    y,x=np.mgrid[-1:1:256j,-1:1:256j]
    r=np.hypot(x,y)
    a=np.arctan2(y,x)
    d=np.maximum(np.abs(x),np.abs(y))
    small=(np.sin(51*x)*np.sin(42*y)>.83)
    ornamental=(np.abs(r-(.44+.068*np.cos(10*a)))<.016) | ((d>.77) & (d<.91) & small)
    outline=(np.abs(d-.94)<.012)|(np.abs(d-.75)<.009)|(np.abs(d-.68)<.012)
    floral=(np.cos(8*a)> .62)&(r<.37)&(r>.16)
    variations=np.random.default_rng(20).uniform(.91,1.10,(256,256))
    rgb=np.where((outline|ornamental)[...,None],light,np.where((floral|small)[...,None],mid,bg))
    rgba=np.dstack((np.clip(rgb*variations[...,None],0,1),np.ones((256,256)))).astype("float32")
    m=color(name,bg,.87)
    image=bpy.data.images.new(name+" albedo",width=256,height=256)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    nodes=m.node_tree.nodes
    tex=nodes.new("ShaderNodeTexImage")
    tex.image=image
    m.node_tree.links.new(tex.outputs["Color"],nodes["Principled BSDF"].inputs["Base Color"])
    return m


def rectangle_rug(c,name,x,y,w,d,m):
    pts=[(x-w/2,y-d/2,Z+.037),(x+w/2,y-d/2,Z+.037),
         (x+w/2,y+d/2,Z+.037),(x-w/2,y+d/2,Z+.037)]
    o=mesh(c,name,pts,[(0,1,2,3)],m)
    layer=o.data.uv_layers.new()
    for i,(a,b) in enumerate([(0,0),(1,0),(1,1),(0,1)]):
        layer.data[i].uv=(a,b)


def circular_rug(x,y,w,d):
    rings=[(.167,TOY_COLORS[3]),(.225,CREAM_COTTON),(.404,BURGUNDY),(.55,CREAM_COTTON),
           (.70,TOY_COLORS[3]),(.77,CREAM_COTTON),(.93,BLUE_COTTON),(1,PLANKS)]
    n=56
    lower=[]
    for j,(r,m) in enumerate(rings):
        vertices=[(x+w*r*math.cos(i*math.tau/n),y+d*r*math.sin(i*math.tau/n),Z+.058) for i in range(n)]
        if lower:
            pts=lower+vertices
            faces=[(i,(i+1)%n,(i+1)%n+n,i+n)[::-1] for i in range(n)]
        else:
            pts=vertices
            faces=[tuple(range(n))]
        mesh(PLAY,"Concentric nursery carpet band",pts,faces,m)
        lower=vertices


def picture(c,name,x,y,z,w,h):
    box(c,name+" carved frame",(x,y,z),(w,.19,h),DEEP,.084)
    box(c,name+" cream matboard",(x,y-.118,z),(w-.30,.11,h-.27),CREAM_COTTON,.052)
    box(c,name+" sepia picture",(x,y-.190,z),(w-.58,.054,h-.62),POT,.041)
    for i in (-1,0,1):
        ellipse(c,name+" painted ridge motif",(x+i*w*.095,y-.224,z-.13+i*.043),
                (.19*w,.017,.13*h),OAK if i else CREAM,8)


def bed(c,x,y,angle,blanket,blue=False):
    ca,sa=math.cos(angle),math.sin(angle)
    def piece(name,u,v,z,size,m,edge=.09,uv=None):
        # For textile meshes, keep the texture at real scale on the bed.
        longer=1.16
        w,d,h=size
        return box(c,"Bed "+name,(x+u*ca-v*sa*longer,y+u*sa+v*ca*longer,Z+z),
                   (w,d*longer,h),m,edge,angle,uv)
    piece("mortise timber rails",0,0,1.00,(6.75,10.6,1.22),DEEP,.16)
    piece("ivory mattress quilting",0,0,1.78,(6.41,10.1,.89),CREAM_COTTON,.22)
    piece("curving wood headboard",0,4.95,2.91,(6.7,.52,4.28),OAK,.23)
    piece("raised headboard inner panel",0,4.64,2.88,(5.85,.19,2.81),DEEP,.17)
    for a in (-1,1):
        for v,h in [(4.89,5.04),(-5.01,2.62)]:
            piece("turned column",a*3.19,v,h/2,(.42,.46,h),OAK,.09)
        piece("long creased linen pillow",a*1.49,3.46,2.47,(2.63,1.58,.53),CREAM_COTTON,.21)
        piece("rolled contrast pillow",a*1.43,2.84,2.74,(1.57,.76,.62),
              BLUE_COTTON if blue else SAGE_WOOL,.23)
        piece("folded quilt drape",a*3.22,-1.12,1.42,(.27,6.82,1.62),blanket,.105,(2.21,2.32))
    piece("top quilt with soft boxed edge",0,-1.22,2.24,(6.63,6.78,.42),blanket,.15,(2.21,2.32))
    if not blue:
        piece("light throw folded over timber side",-.08,-.83,2.49,(6.78,1.91,.21),CREAM_COTTON,.076)
        for i in range(9):
            piece("pale throw vertical fold",-3.41,-.83+(i-4)*.195,1.66,(.16,.23,1.58),CREAM_COTTON,.062)


def shelf(c,name,x,y,w,h,angle=0,mode="books",row_count=4):
    ca,sa=math.cos(angle),math.sin(angle)
    def block(name,u,v,z,size,m,edge=.035):
        return box(c,name,(x+u*ca-v*sa,y+u*sa+v*ca,Z+z),size,m,edge,angle)
    block(name+" rich oak backing",0,.64,h/2,(w,.16,h),DEEP,.06)
    for side in (-1,1):
        block(name+" side pilaster",side*(w/2-.12),0,h/2,(.24,1.48,h),OAK,.060)
    block(name+" carved upper trim",0,0,h+.10,(w+.30,1.64,.22),OAK,.078)
    block(name+" bottom plinth",0,0,.20,(w,1.54,.37),DEEP,.054)
    bottom=2.72 if mode=="books" else .35
    if mode=="books":
        for side in (-1,1):
            block(name+" lower raised door",side*w*.235,-.73,1.48,(w*.43,.18,1.96),OAK,.064)
            block(name+" cabinet pull",side*.46,-.86,1.59,(.13,.102,.14),BRASS,.028)
    step=(h-bottom-.12)/row_count
    spacing=1.45 if mode=="boxes" else .45
    count=max(3,round(w/spacing))
    for j in range(row_count):
        z=bottom+j*step
        block(name+" shelf",0,0,z,(w-.38,1.44,.18),OAK)
        for i in range(count):
            if mode=="books" and RNG.random()<.14:
                continue
            u=-w/2+.23+(w-.46)*(i+.5)/count
            ww=(w-.49)/count*(.85 if mode=="books" else .72)
            hh=RNG.uniform(.53,1.03)*min(1.40,step-.12)
            if mode=="boxes":
                hh=step*.77
            material=TOY_COLORS[(i+j)%4] if mode=="boxes" else RNG.choice(
                (TOY_COLORS[0],TOY_COLORS[1],TOY_COLORS[2],LINEN,POT,DEEP))
            block(name+(" colorful bin" if mode=="boxes" else " clothbound volume"),u,-.02,z+.09+hh/2,
                  (ww,1.08,hh),material,.041)
            if mode=="books" and i%3==0:
                block(name+" spine gilt stamp",u,-.59,z+.18+hh*.69,(ww*.72,.029,.072),BRASS,.012)


def bedroom_art():
    blue_carpet=rug_material("II blue floral bedside rug",(.29,.33,.39),(.50,.54,.59),(.64,.54,.41))
    sage_carpet=rug_material("II sage border bedroom rug",(.33,.35,.22),(.47,.45,.29),(.70,.53,.30))
    rectangle_rug(BLUE,"Blue border bedroom carpet",-53.4,41.5,17.8,14,blue_carpet)
    bed(BLUE,-54,42.15,math.pi/2,PLAID,blue=True)
    curtains(BLUE,-49.1,REAR-.59,7.35)
    surface=wood_chest(BLUE,"Back wall small chest",-54.72,49.51,3.26,1.97,2.87)
    lamp(BLUE,"Blue bedroom lamp",-54.72,49.40,surface,93)
    surface=wood_chest(BLUE,"Walnut globe drawer chest",-39.84,48.98,4.40,2.17,3.94,4)
    ellipse(BLUE,"Polar blue desktop globe",(-39.84,48.95,surface+1.14),(1.05,1.05,1.02),BLUE_COTTON,16)
    for i in range(8):
        a=i*2.39996
        ellipse(BLUE,"Globe green continent patch",
                (-39.84+math.cos(a)*.67,48.90+math.sin(a)*.67,surface+1.19+((i%3)-1)*.30),
                (.325,.31,.138),SAGE_WOOL,10)
    ellipse(BLUE,"Globe turned brass base",(-39.84,48.86,surface+.13),(.65,.57,.14),BRASS,12)
    picture(BLUE,"Landscape left of blue window",-58.05,REAR-.66,21.93,3.60,3.12)

    rectangle_rug(SAGE,"Green rectangular bed carpet",-14.7,42.47,17.4,12.2,sage_carpet)
    bed(SAGE,-12.8,45.24,-math.pi/2,SAGE_WOOL)
    curtains(SAGE,-14.6,REAR-.56,7.5)
    surface=wood_chest(SAGE,"Green bedroom bedside drawer",-22.4,47.94,3.25,2.0,2.90)
    lamp(SAGE,"Green bedroom table lamp",-22.4,47.90,surface,105)
    plant(SAGE,-26.8,48.56,Z,1.66)
    shelf(SAGE,"Green bedroom narrow shelf",-4.79,49.21,4.7,7.45,row_count=3)


def dollhouse():
    x,y=29.2,46.63
    wood=color("II dollhouse pale painted wood",(.64,.45,.25),.56)
    roof=color("II dollhouse painted blue roof",(.06,.155,.295),.71)
    box(PLAY,"Dollhouse low base",(x,y,14.48),(4.95,2.76,.25),OAK,.08)
    box(PLAY,"Dollhouse cream two-story volume",(x,y,16.28),(4.20,2.38,3.45),wood,.08)
    mesh(PLAY,"Dollhouse blue peaked roof",[(x-2.32,y-1.44,18.01),(x+2.32,y-1.44,18.01),
         (x,y-1.44,19.85),(x-2.32,y+1.44,18.01),(x+2.32,y+1.44,18.01),(x,y+1.44,19.85)],
         [(0,1,2),(5,4,3),(0,3,4,1),(0,2,5,3),(1,4,5,2)],roof)
    for z in (15.63,17.15):
        for a in (-1,1):
            xx=x+1.11*a
            box(PLAY,"Dollhouse light window casing",(xx,y-1.23,z),(.61,.14,.76),CREAM,.05)
            box(PLAY,"Dollhouse inset dark window",(xx,y-1.32,z),(.39,.085,.54),roof,.033)
    box(PLAY,"Dollhouse shallow paneled entry",(x,y-1.33,15.27),(.62,.13,1.22),DEEP,.053)
    box(PLAY,"Dollhouse little chimney",(x+.97,y+.18,19.26),(.46,.55,1.16),BURGUNDY,.042)


def horse():
    x,y=24.72,42.37
    for s in (-1,1):
        yy=y+.49*s
        for j in range(15):
            t0=-1.37+2.74*j/15
            t1=-1.37+2.74*(j+1)/15
            section(PLAY,"Carved rocker curve",(x+t0,yy,Z+.19+.26*t0*t0),
                    (x+t1,yy,Z+.19+.26*t1*t1),.177,OAK)
        for s2 in (-1,1):
            section(PLAY,"Rocking horse sloping leg",(x+s2*.68,yy,Z+.46),
                    (x+s2*.47,y+.15*s,Z+1.44),.24,OAK)
    ellipse(PLAY,"Rocking horse rounded barrel",(x,y,Z+1.56),(1.03,.39,.44),mat("Oiled caramel oak"),14)
    ellipse(PLAY,"Rocking horse curved neck",(x+.66,y,Z+2.04),(.28,.26,.62),OAK,12)
    ellipse(PLAY,"Rocking horse rounded muzzle",(x+.89,y-.02,Z+2.43),(.50,.27,.25),OAK,12)
    ellipse(PLAY,"Rocking horse red saddle",(x-.30,y,Z+1.94),(.47,.38,.13),WINE,10)
    section(PLAY,"Rocking horse handle",(x+.67,y-.44,Z+2.36),(x+.67,y+.44,Z+2.36),.12,BRASS)


def playroom_art():
    circular_rug(17.53,41.30,8.15,6.54)
    surface=small_table(PLAY,"Low round play table",17.5,41.40,4.85,4.43,1.54,roundtop=True)
    for i in range(8):
        x=16.52+(i%4)*.66
        y=40.97+(i//4)*.63
        box(PLAY,"Painted toy blocks on round table",(x,y,surface+.22),
            (.43,.43,.43),TOY_COLORS[i%4],.059,i*.28)
    shelf(PLAY,"Six-cell color cubby",8.96,49.57,6.0,5.56,mode="boxes",row_count=3)
    for i in range(5):
        x=7.02+i*.92
        ellipse(PLAY,"Small painted shelf toy",(x,49.52,19.94+(i%2)*.16),(.31,.27,.39),TOY_COLORS[(i+1)%4],10)
    curtains(PLAY,19.2,REAR-.55,7.70)
    dollhouse()
    horse()
    ellipse(PLAY,"Red beanbag rumpled seat",(31.06,39.69,Z+1.1),(2.25,1.84,1.1),BURGUNDY,18)
    ellipse(PLAY,"Red beanbag raised back crease",(31.48,40.43,Z+1.91),(1.65,1.19,.86),WINE,16)


def library_art():
    carpet=rug_material("II library floral wine and copper carpet",(.30,.115,.077),(.52,.30,.15),(.67,.45,.27))
    rectangle_rug(LIBRARY,"Rectangular library carpet",54.1,42.7,20.6,14.7,carpet)
    for x,w in [(42.24,5.65),(49.10,7.95),(56.68,6.91),(64.27,7.55)]:
        shelf(LIBRARY,"Back wall tobacco oak bookcase",x,50.57,w,10.98)
    for y,w in [(43.9,9.18),(33.31,9.13)]:
        shelf(LIBRARY,"Right-facing wall bookcase",69.22,y,w,10.74,angle=-math.pi/2)
    tartan=TARTAN
    x,y=58.42,42.96
    ca,sa=math.cos(-.32),math.sin(-.32)
    def part(name,u,v,z,size,m,edge):
        return box(LIBRARY,name,(x+u*ca-v*sa,y+u*sa+v*ca,Z+z),size,m,edge,-.32,uv=(2.55,1.82) if m==tartan else None)
    for a in (-1,1):
        for b in (-1,1):
            part("Armchair dark turned foot",a*1.55,b*1.31,.3,(.28,.28,.60),DEEP,.07)
        part("Armchair thick roll-trim arm",a*1.75,-.01,1.75,(.72,3.23,1.21),tartan,.32)
    part("Armchair upholstered plinth",0,0,.83,(4.26,3.44,1.00),tartan,.34)
    part("Armchair separate velvet cushion",0,-.26,1.42,(2.84,2.21,.75),tartan,.28)
    part("Armchair buttoned upper back",0,1.25,2.68,(3.46,.84,2.41),tartan,.33)
    for a in (-1,0,1):
        for z in (2.5,3.05):
            part("Armchair button in tartan chest",a*.73,.79,z,(.12,.096,.11),WINE,.027)
    h=small_table(LIBRARY,"Low lamp table beside armchair",54.53,43.38,2.91,2.89,1.88,roundtop=True)
    lamp(LIBRARY,"Reading lamp beside chair",54.53,43.41,h,98)


def gallery_art():
    woven=rug_material("II crimson gallery medallion carpet",(.32,.067,.045),(.54,.25,.11),(.74,.50,.28))
    runner=rug_material("II long red side gallery runner",(.37,.14,.104),(.52,.31,.24),(.68,.47,.34))
    rectangle_rug(GALLERY,"Long central scarlet gallery medallion",.26,14.75,30.20,7.04,woven)
    for x in (-35.3,41.1):
        rectangle_rug(GALLERY,"Short side runner beside stair",x,13.76,4.09,12.95,runner)
    rail(GALLERY,"Long front oak guard",(-22.35,5.36),(31.9,5.36),14,top=3.03)
    for a,b in [((-52.54,20.47),(-43.8,20.47)),((-33.3,20.47),(-25.71,20.47)),
                ((-16.58,20.47),(-15.97,20.47)),((16.00,20.47),(16.59,20.47)),
                ((25.71,20.47),(39.54,20.47)),((49.35,20.47),(58.66,20.47)),
                ((-43.30,27.83),(-16.57,27.83)),((16.57,27.83),(49.42,27.83)),
                ((-16.53,20.56),(-16.53,27.68)),((16.53,20.56),(16.53,27.68)),
                ((-52.70,20.52),(-52.70,36.19)),((58.80,20.52),(58.80,36.19)),
                ((-43.29,27.83),(-43.29,36.19)),((49.40,27.83),(49.40,36.19)),
                ((-25.70,HEAD_SLOT-.08),(-25.70,20.44)),((-16.53,HEAD_SLOT-.08),(-16.53,20.44)),
                ((16.53,HEAD_SLOT-.08),(16.53,20.44)),((25.70,HEAD_SLOT-.08),(25.70,20.44))]:
        rail(GALLERY,"Oak stair aperture guard",a,b,14,top=2.76)
    for x in (-21.10,21.11):
        rail(GALLERY,"Small returning stair head guard",(x-4.53,HEAD_SLOT-.079),(x+4.53,HEAD_SLOT-.079),14,top=2.76)
    for i,x in enumerate((-16.75,25.32)):
        top=small_table(GALLERY,"Slender wooden gallery console",x,6.52,5.67,1.53,2.27)
        lamp(GALLERY,"Gallery console linen lamp",x+(-1.71 if i==0 else 1.61),6.46,top,86)
        plant(GALLERY,x+(1.08 if i==0 else -1.08),6.62,top,.85,red=i==0)
    # Short faced stair cheeks hold the paired pictures shown in the crop.
    for lo,hi in [(-43.8,-33.3),(39.54,49.35)]:
        x=(lo+hi)/2
        box(GALLERY,"Ivory stair cheek wall",(x,20.43,15.47),(hi-lo,.48,2.94),ALABASTER,.067)
        box(GALLERY,"Plain ebony stair cheek coping",(x,20.43,16.97),(hi-lo+.10,.60,.18),DEEP,.05)
        picture(GALLERY,"Sepia picture on stair cheek",x,20.09,15.63,1.60,1.44)


def illuminate():
    for name,loc, watts, color1, width in [
        ("Window bounce over plaid bed",(-50,48,23.4),135,(1,.78,.52),2.35),
        ("Green bed soft fill",(-13,45,23.2),116,(1,.77,.51),2.65),
        ("Play room reading light",(19.5,43,23.1),158,(1,.71,.42),2.72),
        ("Golden bookshelf aisle",(53.1,47,23.58),175,(1,.67,.35),2.75),
        ("Left stair hall glow",(-45,21.9,20.6),82,(1,.65,.40),2.46),
        ("Right stair hall glow",(55,21.9,20.6),92,(1,.65,.40),2.46),
        ("Upper gallery oak bounce",(2,18,24),140,(1,.68,.39),2.60),
    ]:
        point(name,loc,watts,color1,width)
    for x,y,z,w in [(-48,43,33,490),(-12,43,33,440),(19,43,33,520),(56,43,33,535),(4,13,35,590)]:
        CUT_LIGHTS.append(point("Cutaway golden softbox",(x,y,z),w*.74,(1,.72,.48),14,area=True))
    for o in CUT_LIGHTS:
        o.hide_render=True


def verify():
    SCENE.view_layers[0].update()
    deps=bpy.context.evaluated_depsgraph_get()
    n=0
    h=0
    def line(a,b):
        nonlocal n
        start=Vector(a)*S
        d=Vector(b)*S-start
        hit=SCENE.ray_cast(deps,start,d.normalized(),distance=d.length)
        assert not hit[0],(a,b,hit[4].name)
        n+=1
    def down(x,y,z,name):
        nonlocal h
        hit=SCENE.ray_cast(deps,Vector((x,y,z+5.66))*S,Vector((0,0,-1)),distance=5.9*S)
        assert hit[0] and hit[4].name.startswith(name),(x,y,z,hit[4])
        assert abs(hit[1].z/S-z)<.38,(x,y,z,hit[1].z/S)
        h+=1
    LEAVES.hide_viewport=True
    SCENE.view_layers[0].update()
    deps=bpy.context.evaluated_depsgraph_get()
    for z in (16.85,18.4):
        for x in (-30.9,2.65,35.5):
            for shift in (-2.51,0,2.51):
                line((x+shift,40.60,z),(x+shift,44.10,z))
            line((x-6.60,44.61,z),(x+6.60,44.61,z))
        for y in (22.93,24.55,26.12):
            line((68.79,y,z),(72.13,y,z))
        for x in (-10,3,10):
            line((x,17.0,z),(x,30.0,z))
    LEAVES.hide_viewport=False
    SCENE.view_layers[0].update()
    deps=bpy.context.evaluated_depsgraph_get()
    for start,end in zip(ENTRY_X,STAIR_X):
        for x in (start,end,(start+end)/2):
            down(x,24.0,9.95,"Lateral stair crossover")
        for i in (0,3,6):
            y=RISE_Y[0]+(RISE_Y[1]-RISE_Y[0])*(i+.5)/7
            z=9.95+4.05*(i+1)/7+.058
            down(end,y,z,"Side indoor flight garnet tread runner")
        down(end,37.33,14,("Sectioned plank floor","Blue border bedroom carpet","Rectangular library carpet"))
        for step in (0,5,9,10,11,12,14):
            y=.62+(20.55-.62)*(step+.5)/15
            z=.5+(9.95-.5)*(step+1)/15+.054
            down(start,y,z,"Garnet runner on stair tread")
    for i in (1,7,12,17,21):
        y=-7.15+(17.25+7.15)*(i+.5)/22
        z=.46+(14-.46)*(i+1)/22
        down(80.55,y,z,"Exterior limestone stair tread")
    down(80.55,18.4,14,"Right side timber landing")
    print(f"UPPER_APERTURE_RAYS {n}; STAIR_AND_LANDING_SAMPLES {h}",flush=True)
    return {"clear_opening_rays":n,"stair_and_floor_samples":h}


def art_render(suffix,pos,target,lens,length,height,samples):
    V8["set_camera"](pos,target,lens)
    V8["rendered"](suffix,length,height,samples,NAME)


def for_cutaway(enabled):
    c=(V8["shell"],V8["garage"],V8["mud"],V8["hall"],V8["kitchen"],V8["dining"],
       V8["living"],V8["doors"],V8["ceiling"],CLOSURE,ROOF)
    for group1 in c:
        group1.hide_render=enabled
    for o in CUT_LIGHTS:
        o.hide_render=not enabled
    for o in V8["garden"].objects:
        if o.name.startswith(("Garden ice-dusted stair","Pale terrace stair spindle")):
            o.hide_render=enabled


install_stairs()
shells()
balcony()
slab(BALCONY,"Oak and stone exterior door threshold",(70.23,21.83,70.76,27.28),14,STONE,.31,(7,5))
bedroom_art()
playroom_art()
library_art()
gallery_art()
illuminate()
SCENE.name="Left Alone V9 | Assembled ground and second floor"
result=verify()
if QUICK:
    for_cutaway(True)
    art_render("draft",EYE,AIM,LENS,1325,272,14)
else:
    V8["set_camera"]((143,-159,88),(3,26,11),44)
    SCENE.render.resolution_x=1540
    SCENE.render.resolution_y=890
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"blender"/f"{NAME}.blend"))
    groups=(*V8["model_groups"],*V8["doors"].children,*UPPER)
    audit=V8["export"](groups,NAME)
    print("EXPORT",json.dumps(audit),flush=True)
    report={
        "metres_per_stud":S, "floor_height_studs":Z,
        "camera":{"eye":EYE,"target":AIM,"lens":LENS,"image_size":[W,H]},
        "stair_landings_x":STAIR_X, "crossover_y":CONNECT_Y, "stair_y":RISE_Y,
        "verification":result, "meshes":audit,
    }
    (ROOT/"exports"/f"{NAME}_report.json").write_text(json.dumps(report,indent=2)+"\n")
    art_render("assembled",(143,-159,88),(3,26,10.5),49,1440,830,18)
    for_cutaway(True)
    art_render("second_cutaway",EYE,AIM,LENS,W,H,28)
    for_cutaway(False)
    for n,p,t,l in [
        ("blue_bedroom",(-60.8,32.5,20.3),(-52,48.5,19.5),26),
        ("green_bedroom",(-19.7,32.7,20.2),(-13.3,48.89,18.9),26),
        ("playroom",(12.6,32.49,20.1),(18.9,47.2,18.5),26),
        ("library",(45.1,34.6,20.2),(58.0,46.7,19.0),26),
        ("gallery",(6.52,9.2,20.45),(2.85,46,19.6),18.5),
        ("balcony",(102,-10,35),(75.7,18,11.1),34),
    ]:
        art_render(n,p,t,l,1180,750,17)
