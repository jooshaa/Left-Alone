"""Ground-floor art pass against the approved holiday house section."""

import math
import runpy
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector


HERE = Path(__file__).resolve().parent


def finish(c, *, block, shape, orb, band, texture, lamp, cabinet, light_shade, bookshelf):
    floor = c["ground"]
    material = c["material"]
    brass, cream, oak, pine, bulb, iron, brick = (c[k] for k in
        ("gold", "cream", "wood", "pine", "bulb", "black", "brick"))
    red = bpy.data.materials["Christmas fabric"]
    sage = bpy.data.materials["Kitchen paneled sage"]
    linen = bpy.data.materials["Warm lamp linen"]
    limestone = c["stone_light"]
    greens = c["green"]
    paint = material("Foyer warm ivory paint", (.68, .53, .36))
    inset = material("Cream paneled wall inset", (.60, .456, .307))
    warm_wood = material("Oiled caramel oak", (.32, .15, .068))
    burgundy = material("Aged wine velvet", (.31, .049, .04), .86)
    porcelain = material("Glazed cream stoneware", (.76, .65, .48), .28)
    copper = material("Brushed kitchen copper", (.51, .197, .068), .33)
    steel = material("Warm brushed nickel", (.36, .33, .28), .32)
    wall_green = material("Kitchen pale olive splashback", (.33, .38, .235))
    coal = material("Blackened cast iron hob", (.044, .040, .034), .38)
    glass = bpy.data.materials["Cool clear window glass"]

    def b(name, xyz, dimensions, mat=paint, edge=0, angle=0):
        return block(floor, name, xyz, dimensions, mat, edge, angle)

    def o(name, xyz, radius, mat, scale=(1, 1, 1), segments=8):
        return orb(floor, name, xyz, radius, mat, scale, segments=segments)

    def tube(name, start, end, thickness, mat):
        a, end = Vector(start), Vector(end)
        obj = b(name, (a + end) / 2, (thickness, thickness, (end - a).length),
                mat, thickness*.3)
        obj.rotation_euler = (end-a).to_track_quat("Z","Y").to_euler()

    def turned(name, x, y, z, profile, mat, sides=20):
        vertices = [(x+r*math.cos(i*math.tau/sides), y+r*math.sin(i*math.tau/sides), z+h)
                    for r,h in profile for i in range(sides)]
        faces = [tuple(reversed(range(sides)))]
        for ring in range(len(profile)-1):
            a=ring*sides
            faces.extend((a+i, a+(i+1)%sides, a+sides+(i+1)%sides, a+sides+i)
                         for i in range(sides))
        cap=(len(profile)-1)*sides
        faces.append(tuple(range(cap,cap+sides)))
        return shape(floor,name,vertices,faces,mat)

    def framed(name, x, y, z, w, h, palette):
        b(name+" outer", (x,y,z), (w,.18,h), oak,.07)
        b(name+" matboard",(x,y-.104,z),(w-.28,.045,h-.28),linen,.035)
        b(name+" print",(x,y-.142,z),(w-.54,.023,h-.54),palette)
        for i,color in enumerate((porcelain,pine,warm_wood,burgundy)):
            o(name+" painted motif",(x+(i-1.5)*w*.096,y-.156,z+(.18-.11*i)*h),
              h*.11,color,(1.64,.045,.65),segments=7)

    def vase(name,x,y,z,scale=1,mat=porcelain):
        turned(name,x,y,z,[(r*scale,h*scale) for r,h in
            ((.23,0),(.25,.06),(.34,.25),(.37,.46),(.29,.66),(.17,.79),(.19,.86))],mat,14)

    def plant(name,x,y,z,scale):
        turned(name+" crock",x,y,z,[(r*scale,h*scale) for r,h in
            ((.42,0),(.48,.09),(.64,.70),(.67,.84),(.61,.92))],copper,14)
        for i in range(11):
            a=i*2.39996
            spread=(.48+.44*((i%4)/3))*scale
            zz=z+(.80+(i%5)*.23)*scale
            tip=(x+spread*math.cos(a),y+spread*math.sin(a),zz+.78*scale)
            tube(name+" twig",(x,y,z+.86*scale),tip,.041*scale,pine)
            leaf=o(name+" leaf",tip,.34*scale,greens[i%3],(1.45,.68,.16),segments=7)
            leaf.rotation_euler=(.42*math.sin(a),.41*math.cos(a),a)

    def curtain(name,x,y,width,top,sill):
        tube(name+" rod",(x-width/2-.22,y,top+.12),(x+width/2+.22,y,top+.12),.10,brass)
        for side in (-1,1):
            center=x+side*(width/2-.32)
            for i in range(7):
                dx=(i-3)*.15
                d=.075+.075*(i%2)
                b(name+" fabric fold",(center+dx,y-d,(top+sill)/2),
                  (.19,.20,top-sill),linen if i%3 else porcelain,.08)
            b(name+" brass tieback",(center,y-.18,sill+.32),(.94,.18,.14),brass,.045)

    def paneled_run(name, start, end, height=2.38, divisions=5):
        a,finish=Vector(start),Vector(end)
        delta=finish-a
        angle=math.atan2(delta.y,delta.x)
        inward=Vector((math.sin(angle),-math.cos(angle),0))
        length=delta.length
        for i in range(divisions):
            center=a+delta*((i+.5)/divisions)
            b(name+" tall panel",center+Vector((0,0,height/2)),(length/divisions-.07,.18,height),
              paint,.06,angle)
            b(name+" molded inset",center+.115*inward+Vector((0,0,height/2)),
              (length/divisions-.47,.10,height-.59),inset,.052,angle)
        for z,thick in ((.13,.24),(height,.24),(height+.17,.11)):
            b(name+" continuous trim",(a+finish)/2+.05*inward+Vector((0,0,z)),
              (length,.26,thick),paint,.04,angle)

    def remove(*prefixes):
        bpy.data.batch_remove(ids=[obj for obj in floor.objects if obj.name.startswith(prefixes)])

    # Copy the existing slab outline, including the stair holes, into a thin
    # first-floor finish layer. No exported slab or stair opening is changed.
    for deck in c["upper"].objects:
        if not deck.name.startswith(("Gallery oak deck","Upper oak extension")):
            continue
        footprint=[((deck.location.x+v.co.x)/.28,(deck.location.y+v.co.y)/.28,12.965)
                   for v in list(deck.data.vertices)[:4]]
        shape(floor,"Ground painted ceiling",footprint,[(3,2,1,0)],paint)

    # Follow each masonry segment and its existing windows and doors.
    dining_walls=material("Dining cream linen plaster",(.62,.50,.365))
    kitchen_walls=material("Kitchen warm cream plaster",(.55,.48,.31))
    for wall in c["exterior_ground"].objects:
        if wall.name.split(".",1)[0]!="Masonry exterior":
            continue
        zrot=wall.rotation_euler.z
        x,y,z=wall.location/.28
        dimensions=[(max(v.co[i] for v in wall.data.vertices)-min(v.co[i] for v in wall.data.vertices))/.28
                    for i in (0,2)]
        lining=kitchen_walls if x<-10 and y>9 else dining_walls if x>9 and y>9 else paint
        b("Interior plaster facing",(x-.56*math.sin(zrot),y+.56*math.cos(zrot),z),
          (dimensions[0],.15,dimensions[1]),lining,angle=zrot)

    # The main routes use the existing V5 openings and flight geometry.
    for obj in floor.objects:
        if obj.name.startswith("Foyer stair stair spindle"):
            obj.data.materials[0]=paint
    for x in (-17,17):
        for sign in (-1,1):
            xx=x+sign*5.37
            for y,z in ((-44,.50),(-12,14)):
                b("Stair boxed ivory newel",(xx,y,z+1.48),(.69,.70,2.96),paint,.084)
                b("Stair newel walnut cap",(xx,y,z+3.26),(.88,.88,.24),oak,.08)
    for a,end in [((-26.8,-31,.5),(-26.8,-12,.5)),
                  ((26.8,-12,.5),(26.8,-31,.5)),
                  ((-25,8.34,.5),(-8.45,8.34,.5)),
                  ((8.45,8.34,.5),(25,8.34,.5))]:
        paneled_run("Foyer wainscot",a,end,2.65,5)
    # Finish the existing central arch with an exterior molding band and plinths.
    inner=[];outer=[]
    for i in range(25):
        a=math.pi*i/24
        inner.append((8.40*math.cos(a),8.26,6.25+3.18*math.sin(a)))
        outer.append((8.78*math.cos(a),8.20,6.25+3.56*math.sin(a)))
    shape(floor,"Raised foyer arch molding",inner+outer,
          [(i,i+25,i+26,i+1) for i in range(24)],paint)
    for x in (-8.66,8.66):
        b("Foyer tall reeded pilaster",(x,8.24,3.43),(.47,.34,5.83),paint,.07)
        b("Foyer pilaster collar",(x,8.12,6.18),(.72,.45,.36),cream,.05)
        b("Foyer pilaster base",(x,8.14,.79),(.82,.49,.51),paint,.06)
    for x in (-18.3,18.3):
        framed("Hall gilt winter picture",x,8.36,5.55,2.60,2.04,warm_wood)
        cabinet(floor,"Hall side lamp chest",x,6.42,.5,3.6,1.63,2.29,oak)
        light_shade(floor,"Foyer candle lamp",x,6.42,3.96,48)
    for x in (-23.2,23.2):
        framed("Stair side family picture",x,-26.10,5.57,1.68,1.54,burgundy)

    # One layered textile is shared between the large carpet and room runners.
    tex_y,tex_x=np.mgrid[:256,:256]
    y,x=tex_y,tex_x
    u=np.minimum(x,255-x);v=np.minimum(y,255-y)
    edge=np.minimum(u,v)
    nx=(x-127.5)/108; ny=(y-127.5)/108
    angle=np.arctan2(ny,nx); radius=np.hypot(nx,ny)
    diamond=abs(nx)+abs(ny)
    motif=radius-.47-.037*np.cos(8*angle)
    medallion=(abs(motif)<.021)|((abs(diamond-.78)<.025)&(radius<.49))
    filigree=(np.sin(x*.39)*np.sin(y*.41)>.83)&(edge>25)&(radius>.33)
    borders=(edge==5)|(edge==8)|(edge==22)|(edge==24)
    wreath=(edge>=11)&(edge<=20)&((x+y)%8<3)&((x-y)%8<4)
    tapestry=texture("Garnet and antique gold woven carpet",(.35,.081,.060),(.77,.50,.252),
                     medallion|filigree|borders|wreath,(1.0,1.0))
    remove("Foyer oriental rug","Foyer round-table base","Foyer floral urn","Foyer poinsettia",
           "Boot room runner","Dining carpet","Living room red woven carpet")
    # Use local UVs so the central medallion is centered once per rug.
    def carpet(name,x,y,width,depth):
        tile, _ = tapestry
        obj=b(name,(x,y,.549),(width,depth,.055),(tile,(width*.28,depth*.28)))
        for corner in obj.data.uv_layers.active.data:
            corner.uv += Vector((.5,.5))
        return obj
    carpet("Foyer handwoven medallion",0,-40,19.2,23)
    carpet("Mudroom garnet runner",-40,-41,10.2,11.2)
    carpet("Dining room woven border",30,36,17.5,21.0)
    carpet("Living room woven border",42,-33,18.5,20)
    turned("Foyer round pedestal table",0,-33,.5,
           [(1.54,0),(1.56,.14),(1.11,.25),(.46,.39),(.39,1.15),(.53,1.66),(.29,1.89),
            (1.95,2.06),(2.01,2.18),(1.98,2.37)],oak,28)
    vase("Foyer glazed flower urn",0,-33,2.87,.85,porcelain)
    for i in range(17):
        a=i*2.39996
        spread=.44+.27*(i%4)/3
        x,y=spread*math.cos(a),-33+spread*math.sin(a)
        z=3.63+.36*(i%6)/5
        tube("Poinsettia stalk",(0,-33,3.48),(x,y,z),.036,greens[2])
        o("Poinsettia scarlet foliage",(x,y,z),.21,red,(1.28,1,.62),segments=7)
    for i in range(6):
        a=i*math.tau/6
        x,y=1.32*math.cos(a),-34+1.32*math.sin(a)
        tube("Foyer chandelier curling arm",(x*.45,-34+(y+34)*.45,10.5),(x,y,10.10),.082,brass)
        turned("Foyer opal candle cup",x,y,10.08,[(.18,0),(.26,.13),(.22,.26),(.24,.33)],porcelain,12)
        o("Foyer warm candle lens",(x,y,10.49),.24,bulb,(.68,.68,1.06),segments=8)
    lamp(floor,"Foyer soft wall bounce",(-21,1,8.5),130,(1,.78,.56),2.9)
    lamp(floor,"Foyer soft wall bounce",(21,1,8.5),130,(1,.78,.56),2.9)
    lamp(floor,"Foyer low soft fill",(0,-45,7.8),112,(1,.82,.64),4.0)

    # Workshop work surface and mudroom coat panel are readable separately.
    checker=((tex_x//32+tex_y//32)%2)==0
    joints=(tex_x%32==0)|(tex_y%32==0)
    workshop_tile=texture("Workshop aged greige stone tiles",(.36,.32,.29),(.30,.273,.242),
                          checker|joints,(3.3,3.3))
    band(floor,"Workshop tiled interior",(-81.45,-44.44,-54.54,-2.55),.547,.048,workshop_tile)
    panel_material=material("Workshop warm blue-gray painted plaster",(.32,.316,.265))
    for y0,y1,lo,hi in ((-44.48,-21.0,.5,11.8),(-16,-2.51,.5,11.8),
                         (-21,-16,.5,3.9),(-21,-16,9,11.8)):
        b("Workshop wall finish",(-81.37,(y0+y1)/2,(lo+hi)/2),
          (.15,y1-y0,hi-lo),panel_material)
    b("Workshop oiled bench top",(-76,-17,3.56),(3.2,14.3,.26),warm_wood,.11)
    for y in (-21.5,-18.5,-15.5,-12.5):
        b("Workshop bench drawer",(-74.40,y,2.74),(.21,2.67,.62),oak,.06)
        b("Workshop drawer pull",(-74.24,y,2.77),(.11,.72,.12),steel,.041)
    for i in range(12):
        y=-25.4+.79*i
        z=5.04+.48*(i%3)
        tube("Workshop tool shaft",(-79.71,y,z-.50),(-79.68,y+.21,z+.53),.115,steel)
        o("Workshop tool walnut grip",(-79.66,y,z-.52),.14,warm_wood,(.65,.69,1.43),segments=7)
        if i%2==0:
            b("Workshop spanner jaw",(-79.65,y+.22,z+.60),(.18,.31,.21),steel,.038)
    for i in range(3):
        x=-40.6+i*2.35
        for dx in (-.32,.32):
            b("Mudroom folded coat sleeve",(x+dx,-21.82,4.07),(.47,.56,1.91),
              (burgundy,sage,warm_wood)[i],.20).rotation_euler.y=dx*.55
    for x in (-43.7,-35.2):
        vase("Mudroom glove crock",x,-22.4,2.37,.54,copper)
    b("Mudroom common footboard",(-38,-23.0,2.22),(10.1,2.27,.19),warm_wood,.083)
    b("Mudroom hall tree beadboard",(-38,-21.30,3.45),(10.12,.22,5.81),oak,.09)
    for x in (-42.2,-40.1,-38,-35.9,-33.8):
        b("Hall tree vertical bead",(x,-21.43,3.45),(.11,.10,5.36),warm_wood,.028)
    b("Mudroom top shelf",(-38,-21.70,6.18),(10.4,1.0,.24),warm_wood,.075)
    lamp(floor,"Workshop reflected bench light",(-74,-20,8.05),115,(1,.75,.49),2.8)
    lamp(floor,"Mudroom soft interior",(-39,-23,7.9),100,(1,.80,.60),2.7)

    # Window elevation of the kitchen plus the worktop appliances and details.
    remove("Pantry open shelves","Bowl fruit")
    bpy.data.batch_remove(ids=[obj for obj in floor.objects
                               if obj.name.startswith("Paper storage label")
                               and abs(obj.location.x/.28+46.525)<.08
                               and 33.4<obj.location.y/.28<42.6])
    b("Kitchen cream worktop",(-33.0,50,3.93),(30.25,3.10,.25),limestone,.09)
    b("Kitchen olive splashback",(-32.2,52.87,4.72),(30.5,.15,1.17),wall_green,.04)
    cabinet(floor,"Sage side base cabinets",-49.97,42.96,.5,12.25,3.02,3.15,
            sage,angle=math.pi/2,doors=3)
    b("Kitchen return counter",(-49.97,42.96,3.93),(3.38,12.54,.25),limestone,.094)
    for x,width in ((-48.0,3.3),(-34.6,6.2),(-27.8,6.5)):
        cabinet(floor,"Sage shaker wall cabinet",x,51.07,6.2,width,1.73,3.12,sage,doors=2)
    bookshelf(floor,"Kitchen tall pantry shelves",-49.13,32,.5,5.7,8,angle=math.pi/2,boxes=True)
    bookshelf(floor,"Kitchen alcove spice shelves",-14.05,56.6,.5,3.9,8.1,boxes=True)
    for x in (-43,-36,-27,-19):
        lamp(floor,"Kitchen cabinet light strip",(x,49.28,6.15),36,(1,.76,.48),1.11)
    turned("Island antique copper bowl",-30,33,4.40,
           [(.41,0),(.62,.07),(.81,.26),(.93,.38),(.92,.46)],copper,17)
    for i in range(8):
        a=math.tau*i/8
        o("Island red winter fruit",(-30+.49*math.cos(a),33+.49*math.sin(a),4.91+.12*(i%2)),
          .24,red,(1,1,.94),segments=8)
    b("Kitchen cast iron cooktop",(-49.96,42,4.09),(2.27,4.33,.085),coal,.05)
    for x,y in [(-50.47,41.03),(-49.48,41.03),(-50.47,42.96),(-49.48,42.96)]:
        turned("Cast iron burner",x,y,4.15,[(.32,0),(.40,.04),(.37,.095)],iron,10)
    for x in (-46.6,-45.65,-24.1,-23.15,-20.5):
        vase("Kitchen flour and spice crock",x,50.47,4.06,.59,porcelain if x<-30 else copper)
    # One authored sink bowl and tap above the rear base units.
    b("Kitchen dark sink basin",(-42,49.96,4.075),(3.18,1.65,.085),steel,.085)
    tube("Kitchen tap neck",(-42,50.66,4.12),(-42,50.66,4.78),.12,brass)
    tube("Kitchen tap spout",(-42,50.66,4.78),(-42,50.04,4.78),.12,brass)
    curtain("Kitchen linen curtain",-42,53.05,5.9,10.13,6.71)

    # Dining display and bright rear garden opening.
    bookshelf(floor,"Dining walnut display hutch",30,50.37,4.02,9.8,5.6,boxes=True)
    for x in [27.6,29.9,32.1]:
        for z in (5.06,6.58,7.68):
            o("Hutch standing porcelain plate",(x,49.59,z),.53,porcelain,(1,.21,1),segments=12)
    curtain("Dining long cream drape",42,53.0,8.2,10.73,3.38)
    plant("Dining floor ficus",49.7,47.7,.5,1.60)
    plant("Garden hall pot",7.29,52.5,.5,1.41)
    for x in (27.1,32.9):
        vase("Dining lit taper holder",x,36,3.81,.55,brass)
        b("Dining wax taper",(x,36,4.62),(.10,.10,.76),porcelain,.025)
        o("Dining candle flame",(x,36,5.045),.13,bulb,(.43,.43,1.36),segments=7)
    b("French door plaster lintel",(0,59.49,10.39),(12.45,.70,.37),paint,.075)
    for side in (-1,1):
        xx=side*5.42
        b("French door frame jamb",(xx,59.67,5.1),(.32,.57,9.36),paint,.08)
        b("Open garden door hinge stile",(xx,58.75,5.07),(.25,.27,8.99),paint,.06)
        b("Open garden door far stile",(xx,55.72,5.07),(.25,.27,8.99),paint,.06)
        for z in (1.0,3.73,6.36,9.12):
            b("French door crossbar",(xx,57.235,z),(.25,2.80,.19),paint,.055)
        shape(floor,"French door single glazing",
              [(xx,55.86,1.12),(xx,58.60,1.12),(xx,58.60,9.03),(xx,55.86,9.03)],
              [(0,1,2,3) if side>0 else (3,2,1,0)],glass)
        o("French door brass handle",(xx-.18*side,55.96,4.40),.14,brass,segments=8)
    lamp(floor,"Dining glass door warm reflection",(0,56.4,8.73),84,(1,.81,.57),3.1)

    # Fireplace surround, tree and freestanding shelving create the lounge's
    # silhouette. Decor stays within the existing lounge furniture envelope.
    for y in (-35.9,-27.5):
        b("Fireplace outer pilaster",(51.41,y,3.08),(.81,.48,5.09),paint,.085)
    b("Fireplace cream mantel top",(50.80,-31.7,5.92),(1.34,8.83,.29),paint,.12)
    b("Fireplace dark hearth lip",(50.88,-31.7,.81),(2.40,8.63,.28),limestone,.08)
    for i in range(18):
        y=-35.59+i*.46
        o("Lounge mantel garland",(50.11,y,5.81+.22*math.sin(i*.4)),.25,greens[i%3],(.95,1.57,.7),segments=7)
        if i%3==0:
            o("Lounge mantel warm bulb",(49.95,y,5.90+.19*math.sin(i*.4)),.09,bulb,segments=6)
    for side in (-1,1):
        for i in range(3):
            z=4.4+i*.20
            yy=-31.7+side*(1.0+.22*i)
            o("Mantel scarlet stocking cuff",(50.10,yy,z),.19,linen,(.33,1.34,.45),segments=7)
    vase("Lounge coffee service cup",42.65,-33.70,2.53,.48,porcelain)
    b("Lounge coffee table book",(41.25,-33.90,2.47),(1.24,.84,.105),burgundy,.045,-.18)
    plant("Bookshelf trailing plant",40.2,-13.31,7.76,.70)
    light_shade(floor,"Bookshelf vintage light",44.5,-13.35,8.84,56)
    lamp(floor,"Firelight bounce",(48.4,-31.5,2.38),111,(1,.43,.15),2.1)
    lamp(floor,"Lounge ambient fill",(39,-29,9.2),125,(1,.76,.53),3.3)
    for x in (34.8,47.28):
        framed("Lounge gilt landscape",x,8.36,10.44,1.94,1.28,sage)


def room_views(c):
    render,camera,scene = (c[k] for k in ("render","camera","scene"))
    scene.render.resolution_x=1280
    scene.render.resolution_y=820
    scene.cycles.samples=22
    specs = [
        ("foyer",(0,-16.1,1.95),(0,-3.4,1.55),24),
        ("workshop",(-18.4,-9.2,2.16),(-22.4,-4.7,1.55),29),
        ("mudroom",(-10.0,-13.8,2.05),(-11.0,-6.1,1.48),25),
        ("kitchen",(-3.5,4.0,2.33),(-9.5,12.8,1.45),24),
        ("dining",(4.5,4.5,2.2),(9.45,13.2,1.45),25),
        ("living",(8.8,-13.3,2.28),(12.9,-5.8,1.55),24),
    ]
    for name,position,target,lens in specs:
        camera.data.lens=lens
        render(name,position,target,92)
    camera.data.lens=48


def ground_cutaway(c):
    render,camera,scene,light = (c[k] for k in ("render","camera","scene","light"))
    for name in ("shell","exterior_upper","upper","attic"):
        c[name].hide_render=True
    for obj in c["decor"].objects:
        if "Garage snow roof snow drift" in obj.name or obj.name.startswith("Roof crest snow"):
            obj.hide_render=True
    for obj in c["ground"].objects:
        if obj.name.startswith(("Kitchen hall arcade Arched plaster crown", "Ground painted ceiling")):
            obj.hide_render=True
        if obj.name.split(".",1)[0]=="Kitchen hall arcade":
            height=obj.dimensions.z*.64
            obj.scale.z*=.64
            obj.location.z=.50*.28+height/2
    for obj in c["exterior_ground"].objects:
        if obj.name.startswith("Garage masonry") and obj.location.x>-81*.28 and obj.location.y>-44.9*.28:
            obj.hide_render=True
    for x,y,power in [(-20,-5,320),(-12,4,400),(0,-7,470),(11,3,425),(10,-8,420)]:
        light("Ground section softbox",(x,y,8.4),power,(1,.81,.62),5.4,'AREA')
    camera.data.type="ORTHO"
    camera.data.ortho_scale=46
    scene.render.resolution_x=1700
    scene.render.resolution_y=980
    render("ground_cutaway",(3.1,-68,46),(-4.2,-.6,1.27),100)


if __name__ == "__main__":
    runpy.run_path(str(HERE/"build_holiday_house_v5.py"),init_globals={
        "OUTPUT_NAME":"left_alone_holiday_house_v6",
        "FINISH_GROUND_FLOOR":finish,
        "RENDER_ART":room_views,
        "RENDER_CUTAWAY":ground_cutaway,
    })
