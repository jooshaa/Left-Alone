"""Finish the remaining rooms of the assembled V19 Left Alone house."""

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
from build_holiday_house_v13 import collection, find_route, geometry_bvh, review_camera, save_export, verify as verify_upper
from build_holiday_house_v14 import verify_attic
from build_holiday_house_v17_foyer import check as verify_foyer
from build_holiday_house_v18_kitchen import verify_kitchen
from build_holiday_house_v19_dining import scene_checks as verify_dining, verify_open_doors
from holiday_house_geometry import STUD, box, color, ellipse, mesh, section, slab

NAME = "left_alone_holiday_house_v20_interiors"
SOURCE = HERE / "left_alone_holiday_house_v19_dining.blend"
DESTINATION = HERE / (NAME+".blend")
OUTPUT = HERE.parent / "exports"
FRENCH_FRAMES = ("Back French door ivory wood","Back French door ivory wood.001","Back French door ivory wood.002")
FRENCH_PANES = ("Back French door inset glazing","Back French door inset glazing.001","Back French door inset glazing.002")
OLD_FLAMES = ("V8 Hearth amber flame","V8 Hearth amber flame.001","V8 Hearth amber flame.002")

VIEWS = {
    "lounge": ((34.2,-15.3,7.35),(55.7,9.7,5.75),21.5),
    "fireplace": ((58.25,7.68,5.95),(69.0,8.3,5.68),21),
    "yard": ((17.0,79,12.0),(3.6,55.55,5.6),24),
    "blue_bedroom": ((-60.8,32.5,20.3),(-52,48.5,19.5),26),
    "green_bedroom": ((-19.7,32.7,20.2),(-13.3,48.89,18.9),26),
    "playroom": ((12.6,32.49,20.1),(18.9,47.2,18.5),26),
    "library": ((45.1,34.6,20.2),(58.0,46.7,19.0),26),
    "gallery": ((-17.5,-4.8,20.0),(5.8,-9.1,19.3),21),
    "bathroom": ((-34.7,-12.2,20.0),(-40,-23.0,18.6),20),
    "guest_room": ((-6.2,-17.6,19.55),(-7.9,-29.6,16.7),20.5),
    "linen_room": ((60.3,-11.3,19.4),(59,-24.35,18.46),22),
    "balcony": ((102,-10,35),(75.7,18,11.1),34),
    "attic_workshop": ((-4.6,12.25,35.4),(0,32,34.6),22.2),
    "attic_west_storage": ((-37,12.0,34.8),(-50,33.3,33.5),24),
    "attic_east_storage": ((38,12.0,34.8),(50,33.3,33.5),24),
    "attic_west_trunk": ((-33,-18,32.5),(-25.5,-10.2,31.2),19),
    "attic_east_trunk": ((25.4,-9.2,32.15),(33.8,-17.1,31.2),20),
    "attic_passage": ((-13.8,-9.5,32.5),(.35,1.1,31.66),22),
    "exterior": ((149,-175,101),(0,11,23),43),
}
WALKS = {
    "from_hall": ((27.5,1.5),(41.5,1.5),(25,-6,47,7)),
    "hall_side_of_lounge": ((34.5,-14.5),(34.5,17.5),(30,-18,40,21)),
    "into_left_arch": ((36.5,10.5),(36.5,22.5),(31,7,43,26)),
    "into_right_arch": ((55.5,10.5),(55.5,22.5),(49,7,61,26)),
    "around_room_divider": ((36.5,6.5),(54.5,6.5),(31,-3,59,12)),
    "from_dining": ((41.5,38.5),(54.5,23.5),(32,20,59,45)),
    "fireside": ((55.5,10.5),(65.5,9.5),(51,3,67,13)),
    "from_front_hall": ((26.5,-15.5),(34.5,-15.5),(23,-22,39,-9)),
}


def material_palette():
    mats={k:bpy.data.materials[n] for k,n in {
        "oak":"Walnut","dark":"Ground dark shellac oak","pine":"Oiled caramel oak",
        "ivory":"Ivory painted wood","stone":"Limestone trim","brass":"Aged brass",
        "linen":"II linen bedding","blue":"II blue cushions","sage":"II sage quilt linen",
        "wine":"Ground cranberry wool","cream":"Glazed cream stoneware","green":"Fir green 1",
        "lamp":"Warm holiday lights","iron":"Ground dark forged steel","card":"Warm lamp linen",
    }.items()}
    for key,title,rgb,rough in (
        ("snow","Winter landscape snow paint",(.61,.68,.78),.8),
        ("sky","Winter landscape dusk blue",(.23,.32,.45),.79),
        ("ink","Printed charcoal brown",(.10,.064,.038),.88),
        ("berry","Holly berry varnish",(.42,.028,.026),.34),
        ("warm","Firebox warm embers",(.67,.10,.018),.64),
        ("glaze","Soft celadon ceramic",(.16,.27,.19),.33),
        ("glass","Rear window lightly tinted glass",(.40,.56,.69),.19),
        ("flame","Firebox orange flame",(.94,.218,.017),.5),
        ("core","Firebox yellow flame core",(.98,.61,.093),.5),
    ):
        power={"warm":1.7,"flame":2.75,"core":4.1}.get(key,0)
        mats[key]=color("V20 "+title,rgb,rough,power)
    glass=mats["glass"].node_tree.nodes["Principled BSDF"]
    glass.inputs["Alpha"].default_value=.30
    return mats


class Finishes:
    def __init__(self):
        self.mats=material_palette()
        self.lighting=bpy.data.collections["Lighting and cameras"]
        self.groups={}

    def room(self, parent, label):
        root=bpy.data.collections[parent]
        group=collection(root,"V20 "+label)
        self.groups[label]=group
        return group

    def box(self,room,name,at,dims,mat,edge=.042,angle=0):
        return box(room,"V20 "+name,at,dims,self.mats[mat],edge,angle)

    def ellipse(self,room,name,at,radii,mat,segments=12):
        return ellipse(room,"V20 "+name,at,radii,self.mats[mat],segments)

    def beam(self,room,name,a,b,width,mat,edge=.019):
        return section(room,"V20 "+name,a,b,width,self.mats[mat],edge)

    def light(self,name,eye,target,power,tone,size):
        lamp=bpy.data.lights.new("V20 "+name,"AREA")
        lamp.energy,lamp.color,lamp.size=power,tone,size*STUD
        obj=bpy.data.objects.new(lamp.name,lamp)
        self.lighting.objects.link(obj)
        obj.location=Vector(eye)*STUD
        obj.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat("-Z","Y").to_euler()

    def book(self,g,at,dims,cover,angle=0):
        x,y,z=at
        w,d,h=dims
        self.box(g,"Inset paper block",at,(w*.94,d*.92,h*.66),"card",.016,angle)
        for side in (-1,1):
            self.box(g,"Cloth fabric cover",(x,y,z+side*h*.403),(w,d,h*.205),cover,.010,angle)
        dx,dy = -d*.465*math.sin(angle),d*.465*math.cos(angle)
        self.box(g,"Cloth covered book spine",(x+dx,y+dy,z),(w*.987,d*.074,h*.95),cover,.015,angle)

    def folded(self,g,at,w,d,colors):
        x,y,z=at
        for i,material in enumerate(colors):
            self.box(g,"Folded woven textile",(x+i*.045,y,z+.09+i*.161),
                     (w-i*.12,d-i*.06,.177),material,.077,.055*i)
            self.box(g,"Textile woven edge",(x+i*.042,y-d*.41,z+.168+i*.161),
                     (w*.88-i*.11,.044,.018),"linen",.007,.055*i)

    def label(self,g,x,y,z,width):
        self.box(g,"Inset paper stock label",(x,y,z),(width,.053,.241),"card",.017)
        for n in range(2):
            self.box(g,"Fine handwritten stock mark",(x-.03,y-.028,z+.033-.074*n),
                     (width*(.62-.13*n),.008,.017),"ink",.002)

    def vase(self,g,at,d):
        x,y,z=at
        self.ellipse(g,"Glazed porcelain vase",(x,y,z+d*.47),(d*.44,d*.44,d*.48),"glaze",16)
        self.ellipse(g,"Narrow glazed neck",(x,y,z+d*.92),(d*.23,d*.23,d*.13),"glaze",12)
        for i,(dx,dy) in enumerate(((-.19,.07),(.17,0),(.04,-.15))):
            tip=(x+d*dx,y+d*dy,z+d*(1.46+.10*i))
            self.beam(g,"Slender winter stem",(x,y,z+d),tip,.024,"green",.005)
            self.ellipse(g,"Waxed winter leaf",tip,(d*.13,d*.09,d*.039),"green")


def first_floor(f):
    g=f.room("06 Fireplace lounge","Fireplace lounge finishes")
    # Furniture profiles are attached to their existing faces.
    for y in (1.94,13.12):
        f.box(g,"Mantel fluted pilaster face",(68.844,y,3.9),(.13,.46,4.84),"ivory")
        for delta in (-.135,0,.135):
            f.box(g,"Limestone pilaster bead",(68.754,y+delta,3.96),(.053,.035,3.93),"stone",.009)
    f.box(g,"Fireplace mantle cornice",(67.975,7.53,7.083),(.119,11.32,.13),"ivory",.025)
    for y in (5.13,6.01,7.54,8.57,9.5,10.07):
        f.ellipse(g,"Hearth glowing ember",(68.913,y,1.10),(.13,.16,.078),"warm")
    for name in OLD_FLAMES:
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
    for y,height,bend in ((6.18,1.45,-.185),(7.09,2.06,.23),(8.06,1.69,-.175),(8.82,1.33,.135)):
        for mat,scale,x in (("flame",1,69.035),("core",.57,68.878)):
            rings=(0,.22,.56,.79)
            radii=(.15,.264,.171,.102)
            sides=9
            verts=[]
            for t,radius in zip(rings,radii):
                for n in range(sides):
                    theta=n*math.tau/sides
                    verts.append((x+.39*radius*math.cos(theta),y+bend*t*t+scale*radius*math.sin(theta),
                                  1.22+height*scale*t))
            verts.append((x+.051,y+bend,1.22+height*scale))
            faces=[tuple(range(sides-1,-1,-1))]
            faces += [(j*sides+n,j*sides+(n+1)%sides,(j+1)*sides+(n+1)%sides,(j+1)*sides+n)
                      for j in range(3) for n in range(sides)]
            faces += [(27+n,27+(n+1)%sides,36) for n in range(sides)]
            obj=mesh(g,"V20 Curved layered flame",verts,faces,f.mats[mat])
            for face in obj.data.polygons:
                face.use_smooth=True
    for y in (4.2,5.7,7.08,8.9,10.45,11.37):
        for i in range(3):
            f.ellipse(g,"Mantel holly berry",(68.47-.088*i,y+.092*i,7.18+.034*i),
                      (.079,.077,.078),"berry")
    for y in (5.26,9.80):
        f.box(g,"Overmantel walnut frame stile",(69.315,y,9.49),(.36,.22,3.54),"oak",.055)
    for z in (7.8,11.18):
        f.box(g,"Overmantel walnut frame rail",(69.315,7.53,z),(.36,4.76,.22),"oak",.055)
    f.box(g,"Winter landscape ivory mat",(69.453,7.53,9.49),(.196,4.32,3.18),"card",.016)
    f.box(g,"Winter landscape blue ground",(69.335,7.53,9.49),(.049,3.79,2.65),"sky",.006)
    ys=(5.66,6.3,6.96,7.58,8.33,8.95,9.38)
    for yslope,mat,x in (
        ((8.75,9.25,8.95,9.14,8.63,9.1,8.73),"snow",69.304),
        ((8.75,8.97,8.55,8.44,8.68,8.36,8.54),"ivory",69.292),
    ):
        points=[(x,y,z) for y,z in zip(ys,yslope)]+[(x,ys[-1],8.18),(x,ys[0],8.18)]
        mesh(g,"V20 Packed snow in fireside artwork",points,[tuple(range(len(points)))],f.mats[mat])
    for y,z,w in ((6.22,8.48,.32),(6.59,8.6,.38),(8.86,8.56,.32),(8.43,8.54,.23)):
        mesh(g,"V20 Painted fir in fireside artwork",
             [(69.278,y-w/2,z),(69.278,y,z+.77),(69.278,y+w/2,z)],[(0,1,2)],f.mats["green"])

    for x in (39.47,50.12):
        f.box(g,"Bookcase molded uprights",(x,7.669,4.30),(.205,.179,7.43),"pine",.038)
    for z in (.775,2.592,4.39,6.194,8.035):
        f.box(g,"Bookcase beaded shelf edges",(44.8,7.69,z),(10.32,.123,.095),"oak",.026)
    f.vase(g,(41.1,8.48,8.08),.48)
    f.book(g,(54.42,3.67,2.544),(.97,.69,.11),"wine",.24)
    f.ellipse(g,"Glazed coffee saucer",(53.71,2.38,2.526),(.338,.339,.039),"cream",18)
    f.ellipse(g,"Coffee cup",(53.72,2.37,2.676),(.211,.21,.126),"glaze",16)
    f.ellipse(g,"Coffee inset",(53.72,2.37,2.797),(.168,.168,.022),"dark",16)
    for y in (-19.1,-15.5,-11.9,-8.3,-4.7):
        f.box(g,"Fireside side wall raised panel",(70.36,y,1.78),(.19,3.10,2.41),"ivory")
    for z,h,w in ((.73,.47,.25),(2.94,.22,.285)):
        f.box(g,"Fireside continuous dado molding",(70.367,-11.9,z),(w,18.05,h),"ivory")
    f.light("Fireside soft bounce",(50,-7,12.47),(58,7,3.1),174,(1,.90,.78),9.5)
    f.light("Bookshelf and tree fill",(44.4,19.4,12.15),(53.5,11.4,4.8),130,(.79,.84,1),7.5)
    for name,energy,tone in (
        ("Lounge shelf lamp",78,(1,.82,.62)),("Lounge side lamp",93,(1,.83,.65)),
        ("Fireplace flames",143,(1,.47,.22)),
    ):
        lamp=f.lighting.objects[name].data
        lamp.energy,lamp.color=energy,tone

    yard=f.room("Winter setting","Garden doorway landing")
    slab(yard,"V20 Garden threshold shallow upper stone step",(-5.8,57.59,5.8,58.58),
         .321,f.mats["stone"],.34,(5.5,2))
    slab(yard,"V20 Garden threshold shallow lower stone step",(-6.08,58.58,6.08,59.45),
         .135,f.mats["stone"],.160,(5.5,2))
    glaze_rear_doors(f)


def glaze_rear_doors(f):
    group=f.room("Door leaves","Rear door exterior glazing and rails")
    doors=bpy.data.collections["Door leaves"]
    for center,frame_name,pane_name in zip((-4.75,0,4.75),FRENCH_FRAMES,FRENCH_PANES):
        frame=doors.objects[frame_name]
        pane=doors.objects[pane_name]
        x0,y0,z0,x1,y1,z1=bounds(frame)
        a,_,b,c,_,d=bounds(pane)
        outer=((x0,z0),(x1,z0),(x1,z1),(x0,z1))
        opening=((a,b),(c,b),(c,d),(a,d))
        points=[(x,y,z) for y in (y0,y1) for perimeter in (outer,opening) for x,z in perimeter]
        faces=[]
        for i in range(4):
            j=(i+1)%4
            faces.extend(((i,j,4+j,4+i),(8+i,12+i,12+j,8+j),
                          (i,8+i,8+j,j),(4+i,4+j,12+j,12+i)))
        bpy.data.objects.remove(frame,do_unlink=True)
        bpy.data.objects.remove(pane,do_unlink=True)
        mesh(doors,frame_name,points,faces,f.mats["ivory"])
        mesh(doors,pane_name,[(x,(y0+y1)/2,z) for x,z in opening],[(0,1,2,3)],f.mats["glass"])
        for dx in (-.56,.56):
            f.box(group,"Exterior French door glazing mullion",(center+dx,y1+.023,(b+d)/2),
                  (.128,.089,d-b+.045),"ivory",.017)
        for z in (4.77,6.39,7.99):
            f.box(group,"Exterior French door glazing rail",(center,y1+.025,z),
                  (c-a+.059,.087,.129),"ivory",.017)
        for x in (a,c):
            f.box(group,"Exterior French glazing side bead",(x,y1+.028,(b+d)/2),
                  (.127,.12,d-b+.11),"ivory",.022)
        for z in (b,d):
            f.box(group,"Exterior French glazing head and sill bead",(center,y1+.028,z),
                  (c-a+.13,.12,.133),"ivory",.021)
        f.ellipse(group,"Exterior French door brass handle",(center+.91,y1+.115,4.07),
                  (.132,.139,.145),"brass")


def verify_glazing(scene):
    cast=geometry_bvh(scene)
    for x,name in zip((-4.75,0,4.75),FRENCH_PANES):
        for dx in (-.31,.31):
            hit,p=cast((x+dx,57.15,5.51),(x+dx,56.59,5.51))
            assert hit==name and 56.84<p.y<56.92,(x,dx,hit,p)
    return 6


def second_floor(f):
    blue=f.room("II Blue bedroom","Blue bedroom textiles")
    f.folded(blue,(-49.88,42.2,16.45),1.46,3.44,("linen","blue"))
    f.book(blue,(-41.34,48.22,18.221),(1.23,.81,.14),"blue",-.16)

    green=f.room("II Green bedroom","Green bedroom textiles")
    f.box(green,"Muted sage quilt foot piping",(-18.17,45.27,16.445),(.082,6.18,.071),"sage",.025)
    f.vase(green,(-23.29,47.32,17.10),.54)

    play=f.room("II Playroom","Painted nursery details")
    for i,(x,y,mat) in enumerate(((18.47,41.18,"blue"),(18.8,41.67,"wine"),(18.35,42.04,"sage"))):
        f.box(play,"Painted wooden puzzle tile",(x,y,15.751),(.34,.35,.122),mat,.035,.31*i)
    f.book(play,(17.04,42.20,15.75),(1.05,.67,.12),"sage",-.21)

    library=f.room("II Library","Reading nook and shelving details")
    f.book(library,(54.0,42.69,16.08),(.77,.66,.13),"wine",.28)
    for z in (16.747,18.748):
        f.box(library,"Right reading shelf oak bead",(68.49,43.9,z),(.104,8.65,.077),"pine",.027)
    f.box(library,"Tartan lumbar cushion",(58.22,43.28,16.24),(1.24,.51,.72),"wine",.24,-.34)

    gallery=f.room("II Gallery","Gallery console objects")
    f.book(gallery,(-15.23,6.52,16.442),(1.42,.78,.127),"wine",.18)
    f.book(gallery,(23.52,6.51,16.441),(1.27,.74,.125),"blue",-.22)
    f.light("Gallery quiet raking fill",(6,-5,26.1),(3,2,17.7),85,(1,.88,.76),7)

    bath=f.room("V13 Bathroom","Bath accessories")
    f.ellipse(bath,"Porcelain soap dish",(-47.25,-23.56,17.492),(.43,.28,.043),"cream")
    f.box(bath,"Sage bath soap",(-47.25,-23.56,17.587),(.50,.29,.132),"sage",.065,.24)
    f.folded(bath,(-43.69,-23.87,17.47),1.12,.77,("linen","blue"))

    guest=f.room("V13 Guest room","Guest bedding and bedside details")
    f.book(guest,(-3.69,-30.49,16.70),(.75,.82,.115),"wine",-.17)
    f.folded(guest,(-9.1,-22.85,16.44),3.29,1.11,("linen","sage"))

    linen=f.room("V13 Linen room","Laundry cabinetry details")
    for z in (18.565,20.215,21.902):
        for x in (54.1,57.04,60.05,63.03):
            f.label(linen,x,-22.891,z,.43)
    for x in (54.05,61.02):
        f.ellipse(linen,"Small laundry cycle pilot",(x,-21.215,17.59),(.047,.025,.047),"glaze",8)

    balcony=f.room("II Side landing","Balcony door lamp details")
    for y in (18.42,27.89):
        f.box(balcony,"Balcony post inset bronze plate",(83.93,y,16.53),(.095,.263,.417),"brass",.026)
    f.light("Balcony warm threshold",(72.95,23.0,21.15),(75,23,14.4),58,(1,.78,.54),3.1)


def attic(f):
    work=f.room("III Model workshop","Attic miniature workshop fittings")
    for i,(x,y,w) in enumerate(((-17.8,35.9,1.62),(-17.63,35.93,1.54),(-17.73,36.0,1.48))):
        f.box(work,"Model plans on rear bench",(x,y,30.944+.024*i),(w,.87,.032),"card",.008,.065*i)
    for n in range(3):
        f.box(work,"Drawn model construction line",(-17.75,35.81+.107*n,31.015),
              (.87-.14*n,.027,.009),"ink",.002,.12)
    for x,mat in ((-13.0,"blue"),(-12.52,"wine"),(-12.08,"glaze")):
        f.ellipse(work,"Model paint pot",(x,36.45,31.068),(.167,.164,.155),mat)
        f.ellipse(work,"Model paint pot lid",(x,36.45,31.22),(.178,.175,.044),"brass")
    f.beam(work,"Brush on model bench",(-15.37,35.91,30.966),(-14.54,36.17,30.966),.048,"oak",.012)
    f.light("Attic model table soft key",(-9.2,16.5,38.4),(0,26,31.6),107,(1,.85,.68),6.5)

    for sign,parent in ((-1,"III Left storage"),(1,"III Right storage")):
        storage=f.room(parent,"West attic rack joinery" if sign<0 else "East attic rack joinery")
        for z in (27.94,30.65,33.36):
            f.box(storage,"Attic shelf carved front edge",(sign*45.19,27.878,z),(9.18,.118,.133),"pine",.024)
            for x in (42.32,45.2,48.02):
                f.label(storage,sign*x,27.794,z,.51)

    for x,parent in ((-34.7,"V14 West trunk room"),(33.8,"V14 East linen trunk room")):
        storage=f.room(parent,"West trunk room hardware" if x<0 else "East trunk room hardware")
        for dx in (-1.13,1.13):
            f.box(storage,"Attic trunk dark brace plate",(x+dx,-15.397,29.53),(.248,.053,.393),"iron",.024)
            f.ellipse(storage,"Trunk brass structural stud",(x+dx,-15.356,29.55),(.07,.028,.07),"brass",8)
        f.label(storage,x+.10,-15.512,30.72,.78)
        f.book(storage,(x+.42,-17.14,31.714),(.93,.66,.125),"wine",.24)

    passage=f.room("V14 Attic corridor furniture","Attic passage timber detailing")
    for y in (-3.3,1.5,6.8):
        f.box(passage,"Recessed brass cabinet label",(-.768,y,34.98),(.047,.51,.175),"brass",.016)
    f.light("Attic center passage shade fill",(6.5,4,36.6),(0,2,30.65),72,(1,.85,.68),6)


def verify_lounge(scene):
    cast=geometry_bvh(scene)
    result={name:find_route(cast,*path,.5) for name,path in WALKS.items()}
    samples=0
    for center in (36.7,55.3):
        for dx in (-3.15,0,3.15):
            for z in (1.4,3.4,5.2):
                hit,_=cast((center+dx,13.35,z),(center+dx,14.99,z))
                assert not hit,(center,dx,z,hit)
                samples+=1
    return {"paired_arch_rays":samples,"routes_studs":result}


def verify_steps(scene):
    cast=geometry_bvh(scene)
    samples=0
    for x in (-4,0,4):
        hz=[]
        for y in (57.46,58.1,59.12,60.02):
            hit,p=cast((x,y,.9),(x,y,-.13))
            assert hit,(x,y)
            hz.append(p.z)
            samples+=1
        assert all(.09<a-b<.25 for a,b in zip(hz,hz[1:])),hz
    return samples


def checks(scene):
    return {
        "lounge":verify_lounge(scene),"dining":verify_dining(scene),
        "kitchen":verify_kitchen(scene),"foyer":verify_foyer(scene),
        "upstairs":verify_upper(scene),"attic":verify_attic(scene),
    }


def render(scene, keys, output):
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=min(7,scene.cycles.max_bounces)
    scene.render.resolution_percentage=100
    for key in keys:
        scene.camera=bpy.data.objects["V20 "+key]
        main=key in ("lounge","exterior","attic_workshop")
        scene.cycles.samples=11 if main else 7
        scene.render.resolution_x,scene.render.resolution_y=(1080,660) if main else (760,475)
        scene.render.filepath=str(output/(NAME+"_"+key+".png"))
        bpy.ops.render.render(write_still=True)


def build():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene
    before=checks(scene)
    print("HOUSE_BASELINE",json.dumps(before),flush=True)
    finish=Finishes()
    first_floor(finish)
    second_floor(finish)
    attic(finish)
    after=checks(scene)
    assert before==after,(before,after)
    steps=verify_steps(scene)
    glass_samples=verify_glazing(scene)
    doors=verify_open_doors(scene,bpy.data.collections["Door leaves"])
    print("HOUSE_CHECKS",json.dumps(after),flush=True)
    scene.name="Left Alone V20 | Three-floor interior review"
    cameras={key:review_camera(finish.lighting,"V20 "+key,pose) for key,pose in VIEWS.items()}
    scene.camera=cameras["exterior"]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(DESTINATION))
    report={"source":SOURCE.name,"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            "rooms":{name:len(group.objects) for name,group in finish.groups.items()},
            "checks_before":before,"checks_after":after,"garden_stair_sample_count":steps,
            "open_door_clear_rays":doors,"rear_glazing_clear_rays":glass_samples,
            "geometry":save_export(scene,OUTPUT/(NAME+".glb"),
                                   ("V13 Passage walls",))}
    (OUTPUT/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    if "--render" in sys.argv:
        keys=sys.argv[sys.argv.index("--render")+1:]
        bpy.ops.wm.open_mainfile(filepath=str(DESTINATION))
        render(bpy.context.scene,keys or VIEWS,OUTPUT)
    else:
        build()
