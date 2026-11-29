"""Build the editable Left Alone holiday house. Run with Blender -b -t 8 -P this file."""
import json
import math
import random
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
NAME = "left_alone_holiday_house_v1"
random.seed(23)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

def collection(name):
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group

shell = collection("01 House shell")
joinery = collection("02 Joinery and fixtures")
interior = collection("03 Interior and circulation")
yard = collection("04 Yard and snow")
decor = collection("05 Holiday decoration")
stage = collection("06 Render only")

def material(name, rgb, rough=.72, emission=0):
    value = bpy.data.materials.new(name)
    value.diffuse_color = (*rgb, 1)
    value.use_nodes = True
    shader = value.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Emission Color"].default_value = (*rgb, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return value

brick = material("Red brick and recessed mortar", (.25,.064,.038))
# Packed repeating color and normal textures keep the brick in the GLB.
# A tile covers eight courses with staggered joints and seeded substrate color.
import numpy as np

def brick_images():
    size=256
    yy,xx=np.mgrid[0:size,0:size]
    row=yy//32
    offset=xx+(row%2)*16
    col=offset//32
    joint=(yy%32<2)|(offset%32<2)
    rng=np.random.default_rng(67)
    variation=rng.uniform(.76,1.22,(8,9))[row,col]
    noise=rng.uniform(.92,1.08,(size,size))
    albedo=np.empty((size,size,4),dtype=np.float32)
    albedo[:,:,:3]=np.where(joint[:,:,None],np.array((.46,.37,.32)),
        (variation*noise)[:,:,None]*np.array((.55,.235,.163)))
    albedo[:,:,3]=1
    height=np.where(joint,.0,.23)+rng.uniform(0,.025,(size,size))
    dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))
    dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))
    normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1)[:,:,None]
    rgba=np.dstack((normal*.5+.5,np.ones((size,size)))).astype('float32')
    for name,pixels,space in (("Left Alone Brick Albedo",albedo,'sRGB'),
                              ("Left Alone Brick Normal",rgba,'Non-Color')):
        image=bpy.data.images.new(name,width=size,height=size)
        image.colorspace_settings.name=space
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        image.pack()
        yield image

nodes=brick.node_tree.nodes
links=brick.node_tree.links
color,normal=brick_images()
for image in (color,normal):
    texture=nodes.new("ShaderNodeTexImage")
    texture.image=image
    if image==color:
        links.new(texture.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
    else:
        normal_node=nodes.new("ShaderNodeNormalMap")
        normal_node.inputs["Strength"].default_value=.5
        links.new(texture.outputs["Color"],normal_node.inputs["Color"])
        links.new(normal_node.outputs[0],nodes.get("Principled BSDF").inputs["Normal"])

cream = material("Ivory painted wood", (.73,.60,.44))
black = material("Black painted shutters and steel", (.021,.024,.031))
blue = material("Midnight blue door", (.025,.07,.12))
slate = [material("Slate variant %02d"%i,(v,v*1.16,v*1.44)) for i,v in enumerate((.034,.043,.054,.066))]
snow = material("Snow", (.78,.86,.96))
stone = material("Paver stone", (.20,.16,.138))
wood = material("Walnut", (.19,.073,.033))
plaster = material("Warm plaster", (.48,.36,.25))
green = [material("Fir green %d"%i,(.022,v,.037)) for i,v in enumerate((.055,.082,.12))]
glass = [material("Window amber %d"%i,(1,v,.11),.34,.82) for i,v in enumerate((.34,.46,.60))]
bulb = material("Warm holiday lights", (1,.52,.13),.3,4)
red = material("Holiday red", (.40,.025,.025))

def mesh(group, name, vertices, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    group.objects.link(obj)
    data.materials.append(mat)
    if mat==brick:
        map_brick_uv(obj)
    return obj

def map_brick_uv(obj):
    data = obj.data
    uv = data.uv_layers.get("Brick UV") or data.uv_layers.new(name="Brick UV")
    rotation = obj.rotation_euler.to_matrix()
    for poly in data.polygons:
        normal = rotation @ poly.normal
        axis = 1 if abs(normal.x) > abs(normal.y) else 0
        for loop_index in poly.loop_indices:
            vertex = data.vertices[data.loops[loop_index].vertex_index]
            point = rotation @ vertex.co + obj.location
            uv.data[loop_index].uv = (point[axis] / 3.68, point.z / 1.2)


def box(group, name, position, size, mat, angle=0, bevel=0):
    a,b,c = (v*.5 for v in size)
    points = [(-a,-b,-c),(a,-b,-c),(a,b,-c),(-a,b,-c),
              (-a,-b,c),(a,-b,c),(a,b,c),(-a,b,c)]
    obj = mesh(group,name,points,[(3,2,1,0),(0,1,5,4),(1,2,6,5),
                                 (2,3,7,6),(3,0,4,7),(4,5,6,7)],mat)
    obj.location = position
    obj.rotation_euler.z = angle
    if mat == brick:
        map_brick_uv(obj)
    if bevel:
        mod = obj.modifiers.new("Edge radius", 'BEVEL')
        mod.width = min(bevel, min(size)*.28)
        mod.segments = 2
    return obj

def ball(group,name,position,radius,mat,scale=(1,1,1),segments=10):
    data=bpy.data.meshes.new(name)
    sphere=bmesh.new()
    bmesh.ops.create_uvsphere(sphere,u_segments=segments,v_segments=6,radius=radius)
    sphere.to_mesh(data)
    sphere.free()
    obj=bpy.data.objects.new(name,data)
    group.objects.link(obj)
    obj.location=position
    obj.scale=scale
    data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj

# Main building 16.8 x 19.6 m. Front faces negative Y.
# Longitudinal walls are built around actual apertures.
def wall(name, length, center, angle, low, high, holes, mat=brick, group=shell):
    def panel(left,right,bottom,top):
        if right-left < .001 or top-bottom < .001:
            return
        u = (left+right)*.5
        box(group,name,(center[0]+u*math.cos(angle),center[1]+u*math.sin(angle),(top+bottom)*.5),
            (right-left,.30,top-bottom),mat,angle)
    cursor = -length/2
    for u,w,bottom,top in sorted(holes):
        panel(cursor,u-w/2,low,high)
        panel(u-w/2,u+w/2,low,bottom)
        panel(u-w/2,u+w/2,top,high)
        cursor = u+w/2
    panel(cursor,length/2,low,high)

def window(name, x,y,z,w,h, angle=0, shutters=False):
    def piece(label,u,v,t,size,mat,bevel=0):
        return box(joinery,f"{name} {label}",(x+u*math.cos(angle)-v*math.sin(angle),
                   y+u*math.sin(angle)+v*math.cos(angle),z+t),size,mat,angle,bevel)
    piece("amber pane",0,.04,0,(w,.12,h),random.choice(glass))
    for side in (-1,1):
        piece("jamb",side*w*.5,-.09,0,(.09,.24,h+.15),cream,.012)
        if shutters:
            piece("shutter",side*(w*.5+.25),-.12,0,(.35,.10,h),black,.018)
            for index in range(11):
                piece("shutter louver",side*(w*.5+.25),-.18,(index-5)*h/12,(.28,.035,.035),black)
    piece("lintel",0,-.09,h*.5,(w+.20,.27,.12),cream,.02)
    piece("sill",0,-.14,-h*.5,(w+.28,.39,.14),cream,.022)
    for fraction in (-.17,.17):
        piece("mullion",w*fraction,-.10,0,(.035,.06,h),cream)
    for fraction in (-.20,.13):
        piece("crossbar",0,-.10,h*fraction,(w,.06,.035),cream)

front_x = [-6,-3,0,3,6]
for level in range(2):
    base = .48 + level*3.8
    holes = [(x,1.38,base+.90,base+2.89) for x in front_x if level or x]
    if not level:
        holes.append((0,1.95,.48,3.32))
    wall("Front brick",16.8,(0,-9.8),0,base,base+3.8,holes)
    for x,w,b,t in holes:
        if w<1.5:
            window("Front sash",x,-9.98,(b+t)/2,w,t-b,shutters=True)
    for sign in (-1,1):
        angle = sign*math.pi/2
        side_holes = [(p,1.20,base+.93,base+2.78) for p in (-6,-2,2,6)]
        if sign==1 and level==0:
            side_holes[0] = (-6,1.55,.48,3.10)
        if sign==-1 and not level:
            side_holes = [h for h in side_holes if h[0]!=6]
            side_holes.append((6,1.75,.48,3.1))
        wall("Side brick",19.3,(sign*8.25,0),angle,base,base+3.8,side_holes)
        for p,w,b,t in side_holes:
            if w<1.5:
                window("Side sash",sign*8.43,p*sign,(b+t)/2,w,t-b,angle)
    rear = [(p,1.38,base+.90,base+2.89) for p in (-5,0,5) if level or p]
    if not level:
        rear.append((0,2.1,.48,3.14))
    wall("Rear brick",16.8,(0,9.8),math.pi,base,base+3.8,rear)
    for p,w,b,t in rear:
        if w<1.5:
            window("Rear sash",-p,9.98,(b+t)/2,w,t-b,math.pi)

def roof(name,x,y,width,depth,z,rise, snow_cover=True):
    # Ridge runs left-right, with separate slate courses and gable infill.
    a=width/2
    b=depth/2
    vertices=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),
              (x-a,y,z+rise),(x+a,y,z+rise)]
    mesh(shell,name+" gables",vertices,[(0,4,3),(1,2,5),(3,2,1,0)],brick)
    mesh(shell,name+" slopes",vertices,[(0,1,5,4),(4,5,2,3)],slate[0])
    slope=math.atan2(rise,b)
    for sign in (-1,1):
        rows = max(4, int(b / .43))
        for row in range(rows):
            step = b / rows
            distance=b-(row+.5)*step
            ridge_clearance = .09 if row == rows - 1 else 0
            tile=box(shell,name+" slate course",(x,y+sign*distance,z+rise*(1-distance/b)+.024),
                     (width+.05,step/math.cos(slope)-ridge_clearance,.055),random.choice(slate))
            tile.rotation_euler.x=-sign*slope
        if snow_cover:
            # Irregular drifts run across courses. Keep exposed slate between them.
            for index in range(16):
                distance=b*random.uniform(.12,.98)
                center=x+width*random.uniform(-.39,.39)
                half_width=min(width*.11,(x+a)-center,center-(x-a))
                half_depth=min(.9,b*.16,distance-.02,b-distance+.14)
                points=[]
                for vertex in range(11):
                    theta=vertex*math.tau/11
                    edge=random.uniform(.72,1)
                    u=center+math.cos(theta)*half_width*edge
                    v=distance+math.sin(theta)*half_depth*edge
                    points.append((u,y+sign*v,z+rise*(1-v/b)+.098))
                points.append((center,y+sign*distance,z+rise*(1-distance/b)+.147))
                faces=[(vertex,(vertex+1)%11,11) if sign>0 else (vertex,11,(vertex+1)%11)
                       for vertex in range(11)]
                patch=mesh(decor,name+" snow drift",points,faces,snow)
                for face in patch.data.polygons:
                    face.use_smooth=True

roof("Main roof",0,0,17.55,20.35,8.10,4.0)
for x in (-3.8,3.8):
    y=-5.8
    z=10.10
    box(shell,"Dormer cheek",(x,y+.55,z+.32),(1.75,1.45,1.28),cream)
    window("Dormer sash",x,y-.22,z+.40,.84,1.02)
    roof("Dormer",x,y+.48,2.0,1.78,z+1.04,.62,False)

for x,y in ((-6.7,2.3),(6.8,2.0)):
    box(shell,"Chimney brick",(x,y,11.35),(1.05,1.18,4.0),brick)
    box(shell,"Chimney crown",(x,y,13.39),(1.23,1.34,.16),slate[0],bevel=.03)

for y in (-10.05,10.05):
    for h,thick in ((7.89,.13),(8.03,.15)):
        box(joinery,"Main cornice",(0,y,h),(17.15,.31,thick),cream)
    for index in range(30):
        box(joinery,"Cornice dentil",(-8.1+index*.56,y,h-.23),(.18,.34,.16),cream)

# Open entrances with leaves swung aside for circulation.
def open_door(x,y,z,angle,mat):
    leaf=box(joinery,"Open door leaf",(x,y,z),(1.25,.11,2.52),mat,angle,.022)
    ball(joinery,"Brass knob",(x+.42*math.cos(angle),y+.42*math.sin(angle),z),.065,bulb)
    return leaf

open_door(-1.01,-9.08,1.78,math.pi/2,cream)
open_door(8.02,-5.18,1.78,0,blue)
open_door(-1.06,9.09,1.78,math.pi/2,wood)
for side in (-1,1):
    box(joinery,"Front door casing",(side*1.04,-10.01,1.89),(.13,.22,2.82),cream,bevel=.024)
    box(joinery,"Portico pillar",(side*1.21,-11.08,1.94),(.21,.24,2.92),cream,bevel=.034)
    box(joinery,"Portico pillar plinth",(side*1.21,-11.08,.61),(.33,.35,.30),cream)
box(joinery,"Front door lintel",(0,-10.01,3.34),(2.23,.22,.13),cream,bevel=.022)
box(joinery,"Portico entablature",(0,-10.64,3.49),(3.10,1.39,.30),cream,bevel=.028)
mesh(joinery,"Portico pediment",[(-1.55,-11.35,3.63),(1.55,-11.35,3.63),(0,-11.35,4.38),
    (0,-9.77,4.38),(-1.55,-9.77,3.63),(1.55,-9.77,3.63)],
    [(0,1,2),(0,2,3,4),(2,1,5,3),(4,3,5),(0,4,5,1)],cream)
for step in range(3):
    box(shell,"Front masonry step",(0,-11.95+step*.32,.07+step*.065),
        (3.23,.58,.14+step*.13),brick,bevel=.02)

# Attached garage, linked to the west opening in the main shell.
box(shell,"Garage floor",(-11.65,-5.95,.23),(6.7,7.4,.46),stone)
wall("Garage front",6.65,(-11.725,-9.5),0,.45,3.79,[])
wall("Garage back",6.65,(-11.725,-2.37),0,.45,3.79,[(1.075,1.65,.46,2.92)])
wall("Garage west",6.83,(-14.9,-5.935),-math.pi/2,.45,3.79,[])
roof("Garage roof",-11.65,-5.95,6.94,7.63,3.80,1.73)
box(joinery,"Garage door",(-11.65,-9.68,1.70),(5.1,.15,2.51),cream,bevel=.03)
for row in range(4):
    for column in range(6):
        box(joinery,"Garage recessed panel",(-13.76+column*.845,-9.78,.78+row*.60),
            (.75,.07,.45),glass[1] if row==3 else cream,bevel=.035)

# Walkable decks, stair voids, and deliberately simple room partitions.
box(interior,"Ground floor",(0,0,.24),(16.15,19.35,.48),wood)
for x,y,w,d in [(0,0,10.1,19.25),(-6.55,-6.6125,3,6.025),(-6.55,5.5325,3,8.185),
                (6.55,-5.7125,3,7.825),(6.55,6.4125,3,6.425)]:
    box(interior,"Upper deck",(x,y,4.12),(w,d,.32),wood)
for x,start,direction in [(-6.54,-3.56,1),(6.54,3.2,-1)]:
    for i in range(20):
        height=.19*(i+1)
        box(interior,"Stair tread",(x,start+direction*(i+.5)*.25,.48+height/2),
            (2.18,.252,height),wood,bevel=.015)
for x,y,angle in [(8.64,-6,math.pi/2),(0,10.10,0),(-10.65,-2.14,0)]:
    for step in range(2):
        direction=-1 if y<0 and angle==0 else 1
        offset=step*.32*direction
        box(shell,"Service threshold step",(x+offset*math.sin(angle),y+offset*math.cos(angle),
             .17-step*.075),(2.04,.42,.34-step*.15),stone,angle,bevel=.018)
for z in (2.32,6.10):
    for x,y,w,d in [(-3.72,-6.9,.20,4.55),(3.72,-6.9,.20,4.55),
                    (-3.72,4.78,.20,4.65),(3.72,5.92,.20,5.52),
                    (-1.96,2.9,3.63,.20),(2.03,2.9,3.4,.20)]:
        box(interior,"Room partition",(x,y,z),(w,d,3.65),plaster)
for x,y,z,w,d in [(-5.8,-6.1,.49,3.2,3),(5.7,-6.3,.49,3.1,2.8),
                   (0,-1.5,.49,3.6,4.5),(-1.3,6.7,.49,3.8,2.8)]:
    box(interior,"Woven rug",(x,y,z),(w,d,.024),red,bevel=.012)

# Furniture provides readable room identities, with clear circulation around it.
for x in (-6.9,-5.8,-4.7):
    box(interior,"Kitchen base cabinet",(x,8.91,.97),(1.03,.83,.98),blue,bevel=.026)
    box(interior,"Kitchen stone countertop",(x,8.91,1.51),(1.10,.90,.12),stone,bevel=.023)
box(interior,"Dining table",(-5.85,5.30,1.22),(1.42,2.42,.12),wood,bevel=.035)
for x in (-6.38,-5.32):
    for y in (4.40,6.20):
        box(interior,"Dining table leg",(x,y,.84),(.15,.15,.72),wood,bevel=.023)
box(interior,"Living sofa base",(6.75,-7.35,.79),(2.55,1.02,.51),red,bevel=.095)
box(interior,"Living sofa back",(6.75,-7.78,1.26),(2.55,.28,.68),red,bevel=.086)
box(interior,"Living coffee table",(6.67,-5.87,.86),(1.55,.71,.18),wood,bevel=.034)
for x in (-6.45,6.45):
    box(interior,"Upstairs bed frame",(x,-7.8,4.56),(1.85,2.28,.55),wood,bevel=.042)
    box(interior,"Upstairs mattress",(x,-7.8,4.93),(1.78,2.24,.25),cream,bevel=.07)
    box(interior,"Upstairs blanket",(x,-7.5,5.067),(1.77,1.62,.06),blue,bevel=.02)

# Snowy approach, driveway, and connected yard.
box(yard,"Snow yard",(-1.5,0,-.21),(48,59,.40),snow,bevel=.08)
for index,(x,y,w,d) in enumerate([(0,-17,2.9,10),(-11.65,-15,5.35,10.7),(10.35,0,2.65,29),
                (3.4,11.7,16,3.1),(-11.55,10.1,3,7.01),(-11.55,2.25,3,9.1),(-7.5,11.7,5.8,3.1), (5.25,-14,7.8,1.55)]):
    box(yard,"Cleared walkway",(x,y,.015+index*.002),(w,d,.055),stone,bevel=.025)
for index in range(22):
    for col in range(4):
        box(yard,"Front paving joints",((col-1.5)*.70,-22+index*.46,.048),
            (.67,.43,.018),stone,bevel=.012)
for x in (-18,-13.5,-9,-4.5,-1.65,1.65,4.5,9,13.5,18):
    box(yard,"Fence brick pier",(x,-21.8,.66),(.71,.74,1.32),brick)
    box(yard,"Snow pier cap",(x,-21.8,1.36),(.85,.87,.15),snow,bevel=.045)
for start,end in [(-18,-1.65),(1.65,18)]:
    for z in (.32,.91):
        box(yard,"Iron fence rail",((start+end)/2,-21.8,z),(end-start,.055,.065),black)
    for i in range(int((end-start)/.25)):
        x=start+i*.25
        box(yard,"Iron picket",(x,-21.8,.65),(.036,.036,1.16),black)

def light(name,position,power,color=(1,.52,.22),size=.42, kind='POINT'):
    data=bpy.data.lights.new(name,kind)
    data.energy=power
    data.color=color
    if kind=='POINT':
        data.shadow_soft_size=size
    else:
        data.shape='DISK'
        data.size=size
    obj=bpy.data.objects.new(name,data)
    stage.objects.link(obj)
    obj.location=position
    return obj

for x,y in [(-1.65,-21.8),(1.65,-21.8),(9,-13),(11.95,-6),(11.95,1),(11.95,8),(-7,12)]:
    z=1.63 if y<-20 else .44
    box(decor,"Lantern base",(x,y,z-.26),(.20,.20,.38),black,bevel=.02)
    box(decor,"Lantern glass",(x,y,z),(.23,.23,.33),bulb,bevel=.026)
    box(decor,"Lantern cap",(x,y,z+.20),(.32,.32,.09),black,bevel=.025)
    light("Lantern spill",(x,y,z),30)
for x,y,z in [(-1.65,-10.2,2.87),(1.65,-10.2,2.87),(8.58,-6,3.34),(-14.44,-9.90,2.4),
              (-8.8,-9.90,2.4),(0,10.3,3.5)]:
    box(decor,"Wall lantern",(x,y,z),(.19,.20,.32),bulb,bevel=.025)
    light("Warm entry spill",(x,y,z),95)

light("Foyer lamp spill",(0,-7.9,2.9),115)
light("Back hall lamp spill",(0,8.1,2.75),80)

def tree(x,y,height,festive):
    box(decor,"Fir trunk",(x,y,height*.22),(.23,.23,height*.44),wood)
    for level in range(6):
        z=height*(.26+level*.12)
        radius=height*(.26-level*.032)
        vertices=[(x+math.cos(i*math.tau/15)*radius*random.uniform(.85,1.12),
                   y+math.sin(i*math.tau/15)*radius*random.uniform(.85,1.12),
                   z+random.uniform(-.07,.08)) for i in range(15)]
        vertices.append((x,y,z+height*.30))
        mesh(decor,"Fir branch layer",vertices,[(i,(i+1)%15,15) for i in range(15)],random.choice(green))
        snowy=[(x+(a-x)*.90,y+(b-y)*.90,c+.045+height*.025) for a,b,c in vertices]
        for i in range(0,15,3):
            a,b=snowy[i],snowy[(i+1)%15]
            for t in (.12,.42,.72):
                u=tuple(a[j]*(1-t)+b[j]*t for j in range(3))
                ball(decor,"Fir snow clump",u,radius*.13,snow,(1.1,1.1,.43),segments=6)
        if festive:
            for i in range(11):
                angle=i*math.tau/11+level*.68
                ball(decor,"Christmas light",(x+radius*.94*math.cos(angle),y+radius*.94*math.sin(angle),
                     z+.07),.056,bulb,segments=6)
for x,y,h,festive in [(-4.5,-13,3.25,True),(4.9,-13,3.56,True),(-7.2,-12,2.14,True),
                       (7.1,-11,2.25,True),(-17,2,6,False),(16,8,7.5,False),
                       (17,-7,6,False),(-18,-16,4.8,False),(17,-19,5.3,False)]:
    tree(x,y,h,festive)
for x in (-7.7,-6.8,-5.9,-4.6,-3.7,-2.85,2.9,3.75,4.62,5.9,6.8,7.65):
    y=-10.55
    ball(decor,"Front hedge",(x,y,.33),.47,random.choice(green),(1.15,.87,.77))
    ball(decor,"Hedge snow",(x+.05,y,.58),.30,snow,(1.16,.78,.28))
    for i in range(4):
        ball(decor,"Hedge fairy light",(x+(i-1.5)*.22,y-.4,.30+random.random()*.20),
             .035,bulb,segments=6)
for i in range(22):
    angle=i*math.tau/22
    ball(decor,"Portico wreath",(.42*math.cos(angle),-11.39,3.79+.37*math.sin(angle)),
         .106,green[i%3],(1,.45,1))
ball(decor,"Wreath bow",(0,-11.46,3.47),.15,red,(1,.55,.47))

# Merge small static objects by material and module region before export.
def batch(group, prefixes, label):
    sources=[obj for obj in group.objects if obj.name.startswith(prefixes)]
    by_module={}
    for obj in sources:
        quadrant=(obj.location.x>=0,obj.location.y>=0)
        key=(obj.data.materials[0].name,quadrant)
        by_module.setdefault(key,[]).append(obj)
    chunks=[objects[start:start+80] for objects in by_module.values()
            for start in range(0,len(objects),80)]
    for index, objects in enumerate(chunks,1):
        if len(objects)==1:
            continue
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:
            obj.select_set(True)
        bpy.context.view_layer.objects.active=objects[0]
        bpy.ops.object.join()
        objects[0].name=f"{label} {index:02}"

batch(decor,("Christmas light","Hedge fairy light","Front hedge","Hedge snow","Wreath bow","Portico wreath","Fir snow clump"),"Holiday detail")
batch(yard,("Iron fence rail","Iron picket","Front paving joints"),"Yard detail")

world=bpy.data.worlds.new("Christmas Eve")
scene.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(.13,.23,.49,1)
world.node_tree.nodes["Background"].inputs[1].default_value=.25
for position,target,power,color,size in [
        ((-12,-18,21),(0,0,0),3300,(.29,.48,1),20),
        ((12,7,16),(0,0,0),4400,(.43,.61,1),16),
        ((-1,-13,5),(0,-9,3),320,(1,.57,.31),7)]:
    obj=light("Architectural fill",position,power,color,size,'AREA')
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

camera_data=bpy.data.cameras.new("House review camera")
camera=bpy.data.objects.new("House review camera",camera_data)
stage.objects.link(camera)
scene.camera=camera
camera_data.lens=47

def view(position, target):
    camera.location=position
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()

scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=1200
scene.render.resolution_y=780
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'

view((29,-50,13.5),(-1,-3,4.2))
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"blender"/f"{NAME}.blend"))

depsgraph=bpy.context.evaluated_depsgraph_get()
report={}
for group in (shell,joinery,interior,yard,decor):
    triangles=[]
    export_batches={}
    for obj in list(group.objects):
        evaluated=obj.evaluated_get(depsgraph)
        geometry=evaluated.to_mesh()
        geometry.calc_loop_triangles()
        assert all(math.isfinite(float(c)) for vertex in geometry.vertices for c in vertex.co), obj.name
        assert all(p.area>0.00000001 for p in geometry.polygons), obj.name
        assert all((geometry.vertices[e.vertices[0]].co-geometry.vertices[e.vertices[1]].co).length>1e-7
                   for e in geometry.edges), obj.name
        count=len(geometry.loop_triangles)
        triangles.append(count)
        evaluated.to_mesh_clear()
        cell=tuple(math.floor(float(coord)/10) for coord in obj.location)
        key=(obj.data.materials[0].name,cell)
        batches=export_batches.setdefault(key,[[]])
        if sum(n for _,n in batches[-1])+count>9500:
            batches.append([])
        batches[-1].append((obj,count))
    module_counts=[]
    for batches in export_batches.values():
        for entries in batches:
            if not entries:
                continue
            module_counts.append(sum(n for _,n in entries))
            objects=[obj for obj,_ in entries]
            if len(objects)==1:
                continue
            bpy.ops.object.select_all(action='DESELECT')
            for obj in objects:
                obj.select_set(True)
                bpy.context.view_layer.objects.active=obj
                for modifier in list(obj.modifiers):
                    bpy.ops.object.modifier_apply(modifier=modifier.name)
            bpy.context.view_layer.objects.active=objects[0]
            bpy.ops.object.join()
            objects[0].name=f"{group.name[3:]} module {len(module_counts):03}"
    report[group.name]={"source_objects":len(triangles),"export_meshes":len(module_counts),
        "triangles":sum(triangles),"max_export_mesh_triangles":max(module_counts)}

bpy.ops.object.select_all(action='DESELECT')
for group in (shell,joinery,interior,yard,decor):
    for obj in group.objects:
        obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/"exports"/f"{NAME}.glb"),use_selection=True,export_apply=True)
(ROOT/"exports"/f"{NAME}_report.json").write_text(json.dumps(report,indent=2)+"\n")
print("HOUSE_MESH_AUDIT",json.dumps(report),flush=True)

for name,position,target in [
        ("hero",(29,-50,13.5),(-1,-3,4.2)),
        ("front",(0,-56,11),(-2,-4,4)),
        ("rear",(13,54,19),(-1,0,4)),
        ("garage",(-42,-38,18),(-2,-1,4))]:
    view(position,target)
    scene.render.resolution_percentage=100 if name=="hero" else 65
    scene.render.filepath=str(ROOT/"exports"/f"{NAME}_{name}.png")
    bpy.ops.render.render(write_still=True)
