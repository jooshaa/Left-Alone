"""Model the six ground-floor sheets of the approved Left Alone blueprint."""

import math
import random
import runpy
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
S = .28
V6 = runpy.run_path(str(HERE / "build_holiday_house_v6.py"))


class GroundFloor:
    def __init__(self, context, tools):
        self.context = context
        self.floor = context["ground"]
        self.rng = random.Random(7142026)
        self.paint = bpy.data.materials["Foyer warm ivory paint"]
        self.plaster = bpy.data.materials["Ivory lime plaster"]
        self.oak = context["wood"]
        self.pine = context["pine"]
        self.brass = context["gold"]
        self.stone = context["stone_light"]
        self.green = context["green"]
        self.bulb = context["bulb"]
        self.black = context["black"]
        self.red = bpy.data.materials["Christmas fabric"]
        material = context["material"]
        self.linen = material("Ground woven warm ivory linen", (.78,.62,.39), .81)
        self.dark_oak = material("Ground dark shellac oak", (.178,.072,.026), .37)
        self.glazed = material("Ground glazed cream earthenware", (.83,.73,.55), .31)
        self.steel = material("Ground dark forged steel", (.13,.137,.131), .43)
        self.wine = material("Ground cranberry wool", (.26,.042,.033), .91)
        self.sage = bpy.data.materials["Kitchen paneled sage"]
        self.coats = [
            self.sage,
            material("Mudroom indigo wool", (.047,.095,.135), .90),
            self.wine,
            material("Mudroom ochre twill", (.36,.164,.038), .86),
        ]
        self.block, self.shape, self.orb = (tools[name] for name in ("block", "shape", "orb"))
        self.band, self.texture, self.lamp = (tools[name] for name in ("band", "texture", "lamp"))
        self.cabinet, self.lamp_shade, self.shelves = (
            tools[name] for name in ("cabinet", "light_shade", "bookshelf")
        )
        self.partition, self.chair, self.table = (tools[name] for name in ("partition", "chair", "table"))

    def b(self, name, xyz, dimensions, material, edge=0, angle=0):
        return self.block(self.floor, name, xyz, dimensions, material, edge, angle)

    def o(self, name, xyz, radius, material, scale=(1,1,1), sides=10):
        return self.orb(self.floor, name, xyz, radius, material, scale, segments=sides)

    def room_art(self):
        return (*self.floor.objects, *(o for o in self.context["stage"].objects if o.type=="LIGHT"))

    def delete(self, *prefixes, inside=None):
        inside = inside or (lambda x,y,z: True)
        targets = [o for o in self.room_art() if o.name.startswith(prefixes)
                   and inside(*(o.location / S))]
        bpy.data.batch_remove(ids=targets)

    def translate(self, prefixes, delta, inside=None):
        inside = inside or (lambda x,y,z: True)
        for obj in self.room_art():
            if obj.name.startswith(prefixes) and inside(*(obj.location / S)):
                obj.location += Vector(delta) * S

    def tube(self, name, a, b, width, mat, edge=.03):
        a,b=Vector(a),Vector(b)
        obj=self.b(name,(a+b)/2,(width,width,(b-a).length),mat,edge)
        obj.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
        return obj

    def spun(self, name, x, y, z, rings, mat, sides=14):
        vertices=[(x+r*math.cos(i*math.tau/sides),y+r*math.sin(i*math.tau/sides),z+h)
                  for r,h in rings for i in range(sides)]
        faces=[tuple(reversed(range(sides)))]
        for i in range(len(rings)-1):
            first=i*sides
            for j in range(sides):
                a,b=first+j,first+(j+1)%sides
                faces.append((a,b,b+sides,a+sides))
        faces.append(tuple(range(len(vertices)-sides,len(vertices))))
        obj=self.shape(self.floor,name,vertices,faces,mat)
        for face in obj.data.polygons:
            face.use_smooth=len(face.vertices)==4
        return obj

    def trim(self, name, center, width, spring, rise, angle=0, mat=None):
        """A relief molding on the near face of an existing wall or niche."""
        mat = mat or self.paint
        x,y=center
        ca,sa=math.cos(angle),math.sin(angle)
        profiles=[(0,0),(.09,.11),(.22,.16),(.30,.07),(.50,0)]
        verts=[]
        count=24
        def coords(u,v,z):
            return (x+u*ca-v*sa,y+u*sa+v*ca,z)
        for i in range(count+1):
            a=math.pi*i/count
            verts.extend(coords((width*.5+e)*math.cos(a),-face,spring+(rise+e)*math.sin(a))
                         for e,face in profiles)
        n=len(profiles)
        faces=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(count) for j in range(n-1)]
        self.shape(self.floor,name+" stepped archivolt",verts,faces,mat)
        for side in (-1,1):
            u=side*(width/2+.24)
            self.b(name+" casing",coords(u,-.035,(spring+.5)/2),(.51,.25,spring-.5),mat,.09,angle)
            self.b(name+" plinth",coords(u,-.07,.82),(.69,.36,.64),mat,.075,angle)
            self.b(name+" spring molding",coords(u,-.065,spring),(.69,.34,.24),mat,.043,angle)

    def dado(self, label, a, b, divisions, mat=None):
        a,b=Vector((*a,0)),Vector((*b,0))
        d=b-a
        angle=math.atan2(d.y,d.x)
        inward=Vector((math.sin(angle),-math.cos(angle),0))
        mat=mat or self.paint
        for i in range(divisions):
            center=a+d*((i+.5)/divisions)
            self.b(label+" frame",center+Vector((0,0,1.60)),(d.length/divisions-.075,.17,2.20),mat,.035,angle)
            self.b(label+" inset",center+inward*.10+Vector((0,0,1.68)),
                   (d.length/divisions-.47,.05,1.58),mat,.022,angle)
        for z,h in ((.79,.42),(2.73,.13),(2.88,.17)):
            self.b(label+" continuous molding",(a+b)/2+inward*.055+Vector((0,0,z)),
                   (d.length,.23,h),mat,.035,angle)

    def practical(self, name, x, y, z, power):
        self.spun(name+" brass ceiling rose",x,y,12.70,[(.37,0),(.37,.15),(.25,.25)],self.brass)
        self.spun(name+" pendant stem",x,y,z-.12,[(.07,0),(.07,12.83-z)],self.brass)
        self.spun(name+" faceted shade",x,y,z-.62,
                  [(.96,0),(.96,.10),(.83,.19),(.43,.39),(.24,.64)],self.linen,16)
        self.spun(name+" brass rim",x,y,z-.65,[(.97,0),(.97,.06)],self.brass,16)
        self.o(name+" lamp globe",(x,y,z-.616),.29,self.bulb,(1,1,.38))
        self.lamp(self.floor,name+" local pool",(x,y,z-.93),power,(1,.74,.46),1.4)

    def workshop(self):
        self.delete("Garage woodworking bench","Garage tool storage","Tool pegboard",
                    "Workshop hand tool silhouette","Workshop tool ","Workshop spanner jaw",
                    "Workshop oiled bench","Workshop bench drawer","Workshop drawer pull",
                    "Workshop hanging shade","Workshop reflected bench","Workshop tiled interior")
        self.delete("Paper storage label",inside=lambda x,y,z:x<-70)
        yy,xx=np.mgrid[:256,:256]
        pattern=(xx%128<3)|(yy%128<3)
        tile=self.texture("Workshop limestone square pavers",(.47,.40,.33),(.27,.234,.20),pattern,(1.30,1.30))
        self.band(self.floor,"Workshop square stone floor",(-81.45,-44.44,-54.54,-2.55),.553,.041,tile)

        # The toolboard faces the facade. The workbench group ends up one
        # circulation lane forward of the rear exit.
        self.b("Workshop rear honey toolboard",(-64.75,-2.76,6.60),(15.5,.20,4.35),self.oak,.12)
        self.b("Workshop rear workbench top",(-64.70,-5.00,3.52),(14.9,3.86,.31),self.oak,.125)
        for x in (-71.5,-57.91):
            for y in (-6.69,-3.30):
                self.b("Workshop mortised bench leg",(x,y,1.97),(.35,.39,2.94),self.dark_oak,.065)
        self.b("Workshop bench apron",(-64.70,-6.64,3.07),(14.1,.25,.54),self.dark_oak,.065)
        self.b("Workshop bench lower shelf",(-64.70,-4.92,1.04),(13.8,3.25,.20),self.dark_oak,.066)
        for x,mat in zip((-69.0,-65.8,-62.6,-59.4),(self.sage,self.coats[1],self.wine,self.sage)):
            self.b("Workshop colored storage cubby",(x,-4.86,1.57),(2.05,2.70,.86),mat,.08)
            self.b("Workshop bin metal pull",(x,-6.27,1.69),(.73,.15,.12),self.steel,.042)
        for i in range(11):
            x=-71.35+1.3*i
            z=6.2+(.07,.40,-.18)[i%3]
            self.tube("Workshop forged hanging tool",(x,-2.96,z-.90),(x+.13,-3.00,z+.75),.098,self.steel)
            self.o("Workshop wood tool handle",(x,-3.03,z-.75),.22,self.dark_oak,(.70,.77,1.97))
            if i%3==0:
                self.b("Workshop mallet head",(x+.12,-3.045,z+.68),(.78,.25,.33),self.steel,.07)
            elif i%3==1:
                for offset in (-.19,.19):
                    self.b("Workshop open wrench jaws",(x+.10+offset,-3.03,z+.77),(.13,.15,.34),self.steel,.04)
            else:
                self.o("Workshop circular tool head",(x+.12,-3.09,z+.58),.32,self.steel,(1,.28,1.16))
        self.b("Workshop bench vise jaw",(-59.2,-6.40,3.86),(1.07,.65,.39),self.steel,.036)
        self.tube("Workshop bench vise handle",(-59.9,-6.72,3.71),(-58.55,-6.72,3.71),.11,self.steel)
        self.table(self.floor,"Workshop plain stool",-67.65,-9.05,.55,2.1,1.8,1.83,self.pine)
        for y,width in ((-35.5,10.0),(-12.6,7.1)):
            self.shelves(self.floor,"Workshop open side storage",-80.4,y,.55,width,8.45,
                         angle=math.pi/2,boxes=True)
        self.practical("Workshop pendant",-64.4,-7.46,10.86,250)
        self.lamp(self.floor,"Workshop rear worktop bounce",(-64.5,-6.5,7.8),136,(1,.77,.50),2.3)
        self.translate(("Workshop rear honey toolboard","Workshop rear workbench","Workshop mortised bench",
                        "Workshop bench apron","Workshop bench lower shelf","Workshop colored storage",
                        "Workshop bin metal pull","Workshop forged hanging tool","Workshop wood tool handle",
                        "Workshop mallet head","Workshop open wrench jaws","Workshop circular tool head",
                        "Workshop bench vise","Workshop plain stool","Workshop pendant","Workshop rear worktop"),
                       (1.30,-10.6,0))
        # A framed timber service screen supports the toolboard and hides the
        # exterior light behind the bench. The rear route runs around it.
        self.b("Workshop framed recess vertical panel",(-63.45,-13.22,6.71),
               (15.83,.22,12.42),self.dark_oak,.060)
        for x in (-71.33,-55.57):
            self.b("Workshop timber screen post",(x,-13.51,6.72),(.47,.54,12.40),self.oak,.08)
        for z in (3.57,9.09,12.48):
            self.b("Workshop timber screen rail",(-63.45,-13.58,z),(15.39,.46,.36),self.oak,.062)
        self.shape(self.floor,"Workshop ceiling pale underside",
                   [(-81.46,-44.46,12.955),(-54.52,-44.46,12.955),
                    (-54.52,-2.54,12.955),(-81.46,-2.54,12.955)],[(3,2,1,0)],self.plaster)
        self.lamp(self.floor,"Workshop gentle cool wall fill",(-74,-24,10.8),145,(.77,.85,1),3.2)
        self.trim("Workshop interior rounded arch",(-54.70,-27),11.85,6.59,2.81,-math.pi/2)

    def mudroom(self):
        self.delete("Boot room bench","Boot room hook rack","Coat hanging on hook","Boot room brass hook",
                    "Mudroom folded coat sleeve","Mudroom glove crock","Mudroom common footboard",
                    "Mudroom hall tree beadboard","Hall tree vertical bead","Mudroom top shelf","Mudroom soft interior")
        self.translate(("Mudroom garnet runner",),(0,19,0))
        for obj in self.floor.objects:
            if obj.name.startswith("Mudroom garnet runner"):
                obj.scale.y*=1.72
        self.trim("Mudroom rounded niche",(-43.4,8.16),9.2,6.00,2.55)
        self.b("Mudroom tongue and groove coat backing",(-43.4,8.24,4.17),(8.82,.18,5.86),self.dark_oak,.035)
        for i in range(12):
            self.b("Mudroom coat panel bead",(-47.45+i*.73,8.10,4.16),(.10,.11,5.76),self.oak,.03)
        self.b("Mudroom turned oak bench seat",(-43.4,5.75,1.85),(8.46,3.1,.38),self.oak,.13)
        for x in (-46.72,-40.09):
            for y in (4.52,7.02):
                self.spun("Mudroom bench foot",x,y,.53,[(.20,0),(.21,.22),(.14,.37),(.18,1.12)],self.oak)
        self.b("Mudroom coat hook rail",(-43.4,7.85,5.56),(8.62,.27,.38),self.oak,.065)
        for i,mat in enumerate(self.coats):
            x=-46.42+i*1.99
            self.o("Mudroom brass peg",(x,7.59,5.63),.16,self.brass,(.78,1.38,1))
            self.b("Mudroom wool coat body",(x,7.30,4.06),(1.20,.53,2.71),mat,.26)
            for side in (-1,1):
                sleeve=self.b("Mudroom wool coat sleeve",(x+side*.50,7.15,4.10),(.50,.51,1.81),mat,.18)
                sleeve.rotation_euler.y=side*.23
            for z in (3.65,4.19,4.73):
                self.o("Mudroom dark coat buttons",(x+.16,6.98,z),.062,self.dark_oak,sides=7)
        self.cabinet(self.floor,"Mudroom oak lamp cabinet",-31.4,-4.5,.5,3.15,1.67,2.70,self.oak)
        self.lamp_shade(self.floor,"Mudroom lamp",-31.4,-4.58,4.44,72)
        self.dado("Mudroom left wall dado",(-53.42,-49.0),(-53.42,-31),5)
        self.dado("Mudroom right wall dado",(-28.57,-14),(-28.57,-24.0),3)
        self.b("Mudroom coat niche upper crown",(-43.4,8.22,8.86),(9.38,.34,.24),self.paint,.064)
        self.shelves(self.floor,"Mudroom left cubby bookend",-51.68,2.2,.52,3.51,6.26,
                     angle=math.pi/2,boxes=True)
        self.lamp(self.floor,"Mudroom niche lighting",(-43.1,4.52,7.82),94,(1,.74,.48),2.10)

    def foyer(self):
        self.delete("Raised foyer arch molding","Foyer tall reeded pilaster","Foyer pilaster collar",
                    "Foyer pilaster base","Foyer low soft fill")
        self.translate(("Foyer handwoven medallion",),(0,4,0))
        self.translate(("Foyer round pedestal table","Foyer glazed flower urn","Poinsettia stalk",
                        "Poinsettia scarlet foliage"),(0,-3,0))
        self.trim("Foyer broad classical arch",(0,8.28),16.83,6.27,3.15)
        self.b("Foyer arch central key",(0,8.08,9.75),(.67,.38,.50),self.paint,.055)
        for x in (-11.2,11.2):
            self.b("Foyer shallow wall pilaster",(x,8.29,5.39),(.74,.34,9.82),self.paint,.075)
            self.b("Foyer wall pilaster capital",(x,8.14,10.28),(1.01,.43,.29),self.paint,.054)
        runner=(bpy.data.materials["Crimson rug lattice"],(.47,.47))
        for x in (-17,17):
            for step in range(20):
                y=-44+1.6*step-.018
                top=.50+13.50*(step+1)/20
                self.b("Foyer stair garnet riser textile",(x,y,top-.328),
                       (5.704,.029,.652),runner,.008)
            for side in (-1,1):
                xx=x+side*5.31
                self.tube("Ivory staircase sloping skirt",(xx,-43.7,1.23),(xx,-12.2,14.55),.38,self.paint,.055)
                for i in range(18):
                    if i in (0,17):
                        continue
                    t=i/17
                    yy=-43.86+31.72*t
                    if any(abs(yy-(-44+32*j/9))<.35 for j in range(10)):
                        continue
                    zz=.50+13.5*t+.58
                    self.spun("Turned ivory foyer baluster",xx,yy,zz,
                              [(.14,0),(.15,.20),(.105,.33),(.155,.79),(.15,.99),
                               (.08,1.19),(.08,2.27),(.123,2.56),(.13,2.66)],
                              self.paint,sides=10)
        self.dado("Foyer entry left paneling",(-8.0,-59.40),(-24.4,-59.40),5)
        self.dado("Foyer entry right paneling",(24.43,-59.40),(8.0,-59.40),5)
        self.spun("Foyer chandelier ceiling chain",0,-34,11.30,[(.065,0),(.065,1.48)],self.brass)
        self.spun("Foyer ceiling canopy",0,-34,12.73,[(.32,0),(.39,.09),(.39,.21)],self.brass)
        self.lamp(self.floor,"Warm foyer table bounce",(0,-37.5,8.0),120,(1,.79,.55),2.6)

    def kitchen(self):
        self.delete("Sage shaker wall cabinet","Kitchen tall pantry shelves","Kitchen alcove spice shelves",
                    "Kitchen island pendant","Kitchen reflected","Kitchen olive splashback")
        self.delete("Paper storage label",inside=lambda x,y,z:-51<x<-47 and 28<y<36 or -17<x<-11 and 55<y<58)
        self.b("Kitchen continuous cream tile backsplash",(-32.7,51.48,4.78),(30.7,.13,1.53),self.linen,.022)
        self.b("Kitchen return backsplash",(-51.66,44.40,4.73),(.15,12.8,1.54),self.linen,.025)
        for y in (41.9,47.0):
            self.cabinet(self.floor,"Kitchen herb green upper return",-51.82,y,6.32,4.84,1.62,3.06,self.sage,
                         angle=math.pi/2,doors=2)
        for x,width in ((-47.8,3.5),(-34.2,6.34),(-27.6,6.46)):
            self.cabinet(self.floor,"Kitchen rear sage upper",x,51.3,6.24,width,1.63,3.26,self.sage,doors=2)
        # Tall open dressers frame the counter run without occupying the route.
        self.shelves(self.floor,"Kitchen left oven-side open kitchen rack",-51.2,36.4,.51,5.1,9.03,angle=math.pi/2)
        self.shelves(self.floor,"Kitchen right tall open pantry",-16.35,50.7,.51,4.9,9.03)
        for x,y,angle in ((-51.2,36.4,math.pi/2),(-16.35,50.7,0)):
            self.b("Kitchen pantry crown molding",(x,y,9.66),(5.34,1.65,.24),self.oak,.082,angle)
            self.b("Kitchen pantry plinth",(x,y,.75),(5.13,1.43,.29),self.dark_oak,.042,angle)
        for x,y,z,scale in [(-47.3,50.3,4.075,.74),(-44.3,50.9,4.075,.84),(-27.2,50.65,4.075,1),
                            (-24.8,50.65,4.075,.97),(-18.0,47.77,4.075,.65)]:
            self.spun("Kitchen glazed crocks",x,y,z,[(.30*scale,0),(.40*scale,.10),(.38*scale,.67),
                        (.25*scale,.81),(.26*scale,.94)],self.glazed,sides=12)
        self.delete("Kitchen left oven-side open kitchen rack clothbound book",
                    "Kitchen right tall open pantry clothbound book")
        for x,y,side in [(-51.2,36.4,True),(-16.35,50.7,False)]:
            for row in range(4):
                z=.825+row*(9.03-.28)/4
                for i in range(6):
                    delta=(i-2.5)*.60
                    xx,yy=(x+.02,y+delta) if side else (x+delta,y-.12)
                    mat=(self.wine,self.glazed,self.sage,self.linen)[(i+row)%4]
                    h=.59+.26*((i+2*row)%4)/3
                    self.spun("Kitchen pantry glazed jar",xx,yy,z,
                              [(.20,0),(.24,.08),(.23,h*.78),(.153,h*.89),
                               (.163,h),(.158,h+.095)],mat,sides=9)
                    self.b("Kitchen pantry paper label",
                           (xx+.22,yy,z+.26) if side else (xx,yy-.226,z+.26),
                           (.045,.22,.19) if side else (.22,.045,.19),
                           self.linen,.014)
        self.delete("Upholstered dining chair","Dining chair leg","Dining chair finial","Curved top chair slat",
                    inside=lambda x,y,z:-36<x<-24 and 26<y<31)
        for x in (-33,-30,-27):
            self.chair(self.floor,x,29,.5,math.pi)
        self.practical("Kitchen centered island pendant",-30,33,10.83,298)
        self.lamp(self.floor,"Warm kitchen under-cabinet side",(-50.50,44,6.23),106,(1,.76,.46),1.4)

    def dining(self):
        self.delete("Dining walnut display hutch","Dining sideboard","Sideboard dinner plate",
                    "Hutch standing porcelain plate","Dining pendant","Dining lit taper holder",
                    "Dining wax taper","Dining candle flame","Dining floor ficus")
        self.delete("Paper storage label",inside=lambda x,y,z:25<x<35 and 49<y<51)
        self.delete("Upholstered dining chair","Dining chair leg","Dining chair finial","Curved top chair slat",
                    inside=lambda x,y,z:20<x<40 and 29<y<42)
        self.translate(("Dining oak dining table","Dining room woven border"),(4.1,-1.2,0))
        for x,y,angle in [(31.1,30.35,math.pi),(37.25,30.35,math.pi),
                          (31.1,39.3,0),(37.25,39.3,0),
                          (26.76,34.8,math.pi/2),(41.45,34.8,-math.pi/2)]:
            self.chair(self.floor,x,y,.5,angle)
        self.cabinet(self.floor,"Dining paneled walnut buffet",21.3,53.30,.50,8.55,2.0,3.37,self.dark_oak)
        self.b("Dining hutch walnut back",(21.3,53.90,6.70),(8.31,.17,5.32),self.dark_oak,.046)
        for x in (17.21,25.39):
            self.b("Dining hutch raised side",(x,53.25,6.69),(.30,1.56,5.32),self.oak,.083)
        for z in (4.05,5.64,7.18):
            self.b("Dining hutch display shelf",(21.3,53.17,z),(8.10,1.54,.15),self.oak,.049)
            for x in (18.83,21.33,23.81):
                self.o("Dining displayed white platter",(x,52.81,z+.68),.68,self.glazed,(1,.145,1),sides=16)
                self.o("Dining platter inset relief",(x,52.705,z+.68),.52,self.linen,(1,.095,1),sides=16)
        self.b("Dining hutch crown",(21.3,53.06,9.40),(8.73,2.0,.46),self.oak,.14)
        self.translate(("Dining paneled walnut buffet","Dining hutch ","Dining displayed white platter",
                        "Dining platter inset relief"),(4.7,-.40,0))
        self.dado("Dining rear ivory dado",(26.3,53.37),(52.8,53.37),7)
        self.dado("Dining east ivory dado",(53.28,49),(53.28,25.1),6)
        self.spun("Dining chandelier brass collar",34.1,34.8,10.39,
                  [(.15,0),(.17,2.25),(.44,2.42),(.43,2.56)],self.brass)
        self.o("Dining chandelier heavy finial",(34.1,34.8,10.19),.41,self.brass,(.83,.83,1.14))
        for i in range(6):
            a=i*math.tau/6
            dx,dy=math.cos(a),math.sin(a)
            tip=(34.1+1.25*dx,34.8+1.25*dy,10.09)
            self.tube("Dining chandelier curved lower arm",(34.1+.24*dx,34.8+.24*dy,10.17),
                      (34.1+.80*dx,34.8+.80*dy,9.84),.105,self.brass)
            self.tube("Dining chandelier rise",(34.1+.80*dx,34.8+.80*dy,9.84),tip,.105,self.brass)
            self.spun("Dining chandelier cream cup",tip[0],tip[1],tip[2],
                      [(.15,0),(.24,.14),(.31,.33)],self.glazed,sides=10)
            self.o("Dining chandelier candle",(tip[0],tip[1],tip[2]+.42),.23,self.bulb,(.78,.78,1.23))
        self.lamp(self.floor,"Dining warm chandelier pool",(34.1,34.8,9.63),326,(1,.74,.44),1.77)
        self.spun("Dining low flower vase",34.1,34.8,3.80,[(.32,0),(.42,.15),(.35,.49),(.20,.72)],self.glazed)
        for i in range(9):
            dx=(self.rng.random()-.5)*1.44
            dy=(self.rng.random()-.5)*.78
            tip=(34.1+dx,34.8+dy,4.62+.34*self.rng.random())
            self.tube("Dining bouquet stem",(34.1,34.8,4.21),tip,.05,self.green[1])
            self.o("Dining small red bouquet",tip,.21,self.red,(1.15,.89,.75))
        self.spun("Dining corner planter",50.5,47.2,.5,[(.74,0),(.97,.18),(1.11,1.15),(1.10,1.41)],self.oak)
        for i in range(16):
            a=i*2.39996
            tip=(50.5+1.36*math.cos(a),47.2+1.24*math.sin(a),2.9+.18*i)
            self.tube("Dining corner ficus limb",(50.5,47.2,1.84),tip,.06,self.oak)
            leaf=self.o("Dining corner fig leaf",tip,.53,self.green[i%3],(1.44,.72,.17))
            leaf.rotation_euler=(.40*math.sin(a),.27*math.cos(a),a)

    def garden_doors(self):
        self.delete("Open garden door hinge stile","Open garden door far stile",
                    "French door crossbar","French door single glazing","French door brass handle")
        glass=bpy.data.materials["Cool clear window glass"]
        # Angle the leaves enough to show their divisions from the hall while
        # holding the central opening clear across its walkable depth.
        for side in (-1,1):
            angle=-side*.43
            dx,dy=math.sin(angle),-math.cos(angle)
            along=lambda u,z:(side*5.42+u*dx,58.82+u*dy,z)
            for u in (0,1.47,2.95):
                self.b("French leaf ivory vertical sash",along(u,5.03),
                       (.17,.22,8.72),self.paint,.045,angle)
            for z in (1.0,3.70,6.36,9.18):
                self.b("French leaf ivory cross sash",along(1.48,z),
                       (.24,2.95,.18),self.paint,.045,angle)
            self.shape(self.floor,"French leaf clear window",
                       [along(0,1.10),along(2.95,1.10),along(2.95,9.09),along(0,9.09)],
                       [(0,1,2,3) if side>0 else (3,2,1,0)],glass)
            self.o("French garden lever knob",along(2.80,4.52),.15,self.brass,sides=8)

    def lounge(self):
        # Keep the original left route. The new visible right opening arrives
        # in the same rear circulation band as the existing dining entrance.
        self.delete("Kitchen hall arcade","Raised foyer arch molding","Lounge gilt landscape")
        gaps=[(20.5,10),(53.5,16),(86.5,10),(100.1,7.7)]
        self.partition(self.floor,"Kitchen hall arcade",(-53.5,9),(53.5,9),.5,13,self.plaster,gaps)
        for name,x,width in (("Lounge left rounded opening",33,10),("Lounge right rounded opening",46.6,7.7),
                             ("Left kitchen rounded opening",-33,10)):
            rise=min(3.15,width*.255)
            self.trim(name,(x,8.27),width+.17,9.40-rise,rise)
        self.delete("Freestanding living room cover","Bookshelf trailing plant","Bookshelf vintage light",
                    "Living room globe light","Lounge ambient fill")
        self.shelves(self.floor,"Lounge walnut room-divider books",39.95,1.30,.5,9.10,7.25)
        self.b("Lounge walnut bookcase crown",(39.95,1.21,7.88),(9.62,1.75,.37),self.dark_oak,.104)
        self.b("Lounge walnut bookcase plinth",(39.95,1.24,.67),(9.26,1.56,.31),self.dark_oak,.073)
        self.lamp_shade(self.floor,"Lounge bookcase lamp",40.0,1.20,8.87,83)
        self.spun("Lounge bookcase small planter",42.5,1.22,8.08,
                  [(.30,0),(.38,.12),(.44,.54),(.44,.63)],self.glazed)
        for i in range(10):
            a=i*2.39996
            at=(42.5+.57*math.cos(a),1.22+.54*math.sin(a),8.82+.26*(i%3))
            petal=self.o("Lounge planter wax leaf",at,.30,self.green[i%3],(1.5,.64,.22))
            petal.rotation_euler.z=a
        sofa_parts=("Settee shaped base","Tartan settee back","Rounded upholstery arm",
                    "Separate cushion","Contrast throw pillow")
        facing=Matrix.Rotation(math.pi/2,3,"Z")
        for obj in self.floor.objects:
            if obj.name.startswith(sofa_parts):
                x,y,z=obj.location/S
                obj.location=Vector((40.0-(y+38),-34+(x-41.7),z))*S
                obj.rotation_euler=(facing@obj.rotation_euler.to_matrix()).to_euler()
        self.translate(("Pine coffee table","Lounge coffee service cup","Lounge coffee table book"),
                       (2.9,.1,0))
        self.translate(("Living room woven border",),(-.95,.7,0))
        self.dado("Lounge front timber dado",(53,-51.30),(31,-51.30),6)
        self.dado("Lounge outer timber dado",(53.31,-3.0),(53.31,-22.8),5)
        # Distinct projections give the masonry firebox, hearth and stocking
        # hems separate depth surfaces.
        self.b("Fireplace carved limestone frieze",(50.70,-31.68,5.58),(.43,7.9,.36),self.stone,.09)
        for i in range(5):
            y=-34.15+i*1.22
            self.o("Lounge stocking cream cuff",(50.27,y,5.07),.23,self.linen,(.45,1.54,.57),sides=9)
            self.o("Lounge stocking round toe",(50.32,y-.22,4.00),.35,self.wine,(.42,1.31,.66),sides=9)
        for x,y in ((47.0,-15.0),(34.1,-43.5)):
            self.spun("Lounge old brass side lamp pedestal",x,y,2.73,
                      [(.51,0),(.52,.12),(.25,.24),(.15,.77),(.24,.97)],self.brass)
            self.lamp_shade(self.floor,"Lounge shaded accent lamp",x,y,4.02,60)
            self.cabinet(self.floor,"Lounge dark timber accent table",x,y,.5,2.3,1.66,2.21,self.dark_oak)
        self.lamp(self.floor,"Lounge fire and lamp fill",(41,-28,8.88),72,(1,.70,.41),2.42)

    def finish(self):
        self.workshop()
        self.mudroom()
        self.foyer()
        self.kitchen()
        self.dining()
        self.garden_doors()
        self.lounge()


def refine(context, **tools):
    GroundFloor(context, tools).finish()


def room_views(context):
    scene=context["scene"]
    camera=context["camera"]
    scene.render.resolution_x=1280
    scene.render.resolution_y=840
    scene.cycles.samples=20
    specs=[
        ("workshop",(-18.15,-10.8,2.16),(-19.35,-3.1,1.51),28),
        ("mudroom",(-11.55,-10.1,2.07),(-11.44,1.0,1.56),26),
        ("foyer",(0,-16.1,2.03),(0,-2.2,1.63),24),
        ("kitchen",(-7.68,4.56,2.12),(-10.6,13.4,1.54),23),
        ("dining",(4.30,4.1,2.18),(9.95,13.5,1.45),26),
        ("living",(12.85,-12.85,2.15),(11.70,-3.88,1.63),21.5),
    ]
    for name,pos,target,lens in specs:
        camera.data.lens=lens
        context["render"](name,pos,target,100)
    camera.data.lens=48
    context["render"]("right_front",(51,-63,23),(-2,-3,5.4),70)


def ground_cutaway(context):
    render,camera,scene,light=(context[k] for k in ("render","camera","scene","light"))
    for group in ("shell","exterior_upper","upper","attic"):
        context[group].hide_render=True
    for obj in context["decor"].objects:
        if "Garage snow roof snow drift" in obj.name or obj.name.startswith("Roof crest snow"):
            obj.hide_render=True
    for obj in context["ground"].objects:
        # Remove ceiling and the invisible portions of internal spandrels in
        # the review section only. The exported house retains full walls.
        if obj.name.startswith(("Kitchen hall arcade Arched plaster crown","Ground painted ceiling",
                                "Workshop ceiling")):
            obj.hide_render=True
        if obj.name.split(".",1)[0]=="Kitchen hall arcade":
            height=obj.dimensions.z*.76
            obj.scale.z*=.76
            obj.location.z=.50*S+height/2
        if obj.name.startswith(("Kitchen and dining returns","Dining and hall returns")):
            height=obj.dimensions.z*.46
            obj.scale.z*=.46
            obj.location.z=.50*S+height/2
    scene.cycles.samples=30
    for x,y,power,size in [(-19,-7,239,3.5),(-11,-2,265,4),(0,-8,330,5),
                           (-9,11,239,4.0),(10,10,243,4.0),(12,-6,265,4.0)]:
        light("Section warm bounce",(x,y,7),power,(1,.80,.57),size,'AREA')
    camera.data.type="PERSP"
    camera.data.lens=73
    scene.render.resolution_x=1900
    scene.render.resolution_y=1060
    render("ground_cutaway",(-3.4,-78,57.5),(-3.4,-1.15,1.25),100)


if __name__=="__main__":
    runpy.run_path(str(HERE/"build_holiday_house_v5.py"),init_globals={
        "OUTPUT_NAME":"left_alone_holiday_house_v7",
        "FINISH_GROUND_FLOOR":V6["finish"],
        "REFINE_GROUND_FLOOR":refine,
        "RENDER_ART":room_views,
        "RENDER_CUTAWAY":ground_cutaway,
    })
