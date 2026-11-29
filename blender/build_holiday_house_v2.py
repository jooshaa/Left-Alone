"""Build the editable Left Alone holiday house. Run with Blender -b -t 8 -P this file."""
import json
import math
import random
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
NAME = globals().get("OUTPUT_NAME", "left_alone_holiday_house_v2")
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
ground = collection("03 Ground floor")
upper = collection("04 Second floor")
attic = collection("05 Playable attic")
yard = collection("06 Yard and snow")
decor = collection("07 Holiday decoration")
stage = collection("08 Render only")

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
    bmesh.ops.create_uvsphere(sphere,u_segments=segments,v_segments=4 if segments<=7 else 6,radius=radius)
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
            (right-left,.28,top-bottom),mat,angle)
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
    bounds = (-w/2, -.17*w-.0175, -.17*w+.0175, .17*w-.0175, .17*w+.0175, w/2)
    for fraction in (-.20,.13):
        for lo,hi in zip(bounds[::2],bounds[1::2]):
            piece("crossbar",(lo+hi)/2,-.10,h*fraction,(hi-lo,.06,.035),cream)

def roof(name,x,y,width,depth,z,rise, snow_cover=True):
    # Ridge runs left-right, with separate slate courses and gable infill.
    a=width/2
    b=depth/2
    vertices=[(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),
              (x-a,y,z+rise),(x+a,y,z+rise)]
    mesh(shell,name+" gables",vertices,[(0,4,3),(1,2,5)],brick)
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
            for t in (.24,.66):
                u=tuple(a[j]*(1-t)+b[j]*t for j in range(3))
                ball(decor,"Fir snow clump",u,radius*.13,snow,(1.1,1.1,.43),segments=6)
        if festive:
            for i in range(11):
                angle=i*math.tau/11+level*.68
                ball(decor,"Christmas light",(x+radius*.94*math.cos(angle),y+radius*.94*math.sin(angle),
                     z+.07),.056,bulb,segments=6)
# Reference dimensions and verified layout were captured from the local Studio model.
S = .28
layout = json.loads((ROOT/"blender"/"holiday_house_v2_layout.json").read_text())
stone_light = material("Limestone trim", (.55,.47,.37))
sage = material("Sage cabinet paint", (.16,.24,.16))
teal = material("Bedroom slate blue", (.09,.18,.29))
ochre = material("Amber wall paper", (.53,.32,.12))
linen = material("Warm linen", (.71,.60,.45))
rug = material("Turkey red woven carpet", (.27,.041,.047))
coal = material("Fireplace interior", (.018,.014,.012))
gold = material("Aged brass", (.38,.20,.065), .37)
pine = material("Storage pine", (.30,.15,.074))
ice = material("Snow shadow blue", (.53,.65,.79))
slab = material("Floor boards", (.22,.105,.051))

def P(x,y,z):
    return (x*S,y*S,z*S)

def solid(group,name,pos,size,mat,bevel=.0):
    return box(group,name,P(*pos),P(*size),mat,bevel=bevel)

# Walls extracted from the blockout preserve room-to-room openings. Keep exterior
# art in a cutaway collection and add lintels only above the avatar clearance.
exterior_ground = collection("09 Ground facade")
exterior_upper = collection("10 Upper facade")
roof_group = shell
axis_swap = Matrix(((1,0,0),(0,0,1),(0,1,0)))
level_groups = {0:ground,1:upper,2:attic}
for tag,name,frame,size in layout:
    if name in {"Snow yard","Layout light","Attic light"} or name.startswith("Attic slot"):
        continue
    x,z,y = frame[:3]
    w,h,d = size
    floor = 2 if tag=="attic" else int(z>=13)
    group = level_groups[floor]
    if tag=="cover":
        solid(group,name, (x,y,z),(w,d,h),pine,.035)
        continue
    if "exterior" in name.lower():
        group = exterior_upper if name.startswith("Upper") else exterior_ground
        if y < -59:
            continue
        # Side and rear fenestration is cut through the tested shell segments.
        along_x = w>d
        length = w if along_x else d
        angle = 0 if along_x else (math.pi/2 if x>0 else -math.pi/2)
        if along_x and y>59:
            angle = math.pi
        window_sites = [(-length/2+(i+1)*length/(int(length/17)+1))
                        for i in range(int(length/17))] if length>=23 else []
        bottom,top=(z-h/2)*S,(z+h/2)*S
        holes=[(u*S,1.32,bottom+.90,bottom+2.49) for u in window_sites]
        wall(name,length*S,(x*S,y*S),angle,bottom,top,holes,brick,group)
        for u,ww,b,t in holes:
            wx=x*S+u*math.cos(angle)+.183*math.sin(angle)
            wy=y*S+u*math.sin(angle)-.183*math.cos(angle)
            window(name+" sash",wx,wy,(b+t)/2,ww,t-b,angle,False)
        continue
    if name in {"Attic end wall", "Attic side wall"}:
        h -= 2
        z -= 1
    # Stud axes are reflected into Blender's Z-up axes. Rotation is conjugated.
    transform = axis_swap @ Matrix((frame[3:6],frame[6:9],frame[9:12])) @ axis_swap
    is_stair = "staircase" in name.lower() and "rail" not in name.lower()
    if is_stair:
        run = transform @ Vector((0,1,0))
        if run.z<0:
            run.negate()
        midpoint=Vector(P(x,y,z))+transform@Vector((0,0,h*S/2))
        bottom=midpoint-run*d*S/2
        top=midpoint+run*d*S/2
        count=20
        if tag != "attic":
            slope = math.atan2((top-bottom).z, (top-bottom).y)
            for side in (-1,1):
                xoffset = (w/2-.45)*S*side
                center=(top+bottom)/2+Vector((xoffset,0,.77))
                handrail=box(group,name+" handrail",center,(.075,(top-bottom).length,.085),wood,bevel=.022)
                handrail.rotation_euler.x=slope
                for fraction in (.05,.22,.39,.56,.73,.90):
                    post=bottom.lerp(top,fraction)+Vector((xoffset,0,.39))
                    box(group,name+" baluster",post,(.082,.082,.78),cream,bevel=.014)
        for i in range(count):
            point=bottom.lerp(top,(i+.5)/count)
            depth=(top-bottom).xy.length/count
            solid(group,name+" timber tread",(point.x/S,point.y/S,(point.z-.085)/S),
                  (w,depth/S,.17/S),wood,.024)
            if i%2==0:
                solid(group,name+" runner",(point.x/S,point.y/S,(point.z+.009)/S),
                      (w*.40,depth/S*.98,.018/S),rug)
        continue
    mat = slab if ("floor" in name.lower() or "deck" in name.lower() or "landing" in name.lower() or "gallery" in name.lower() or "balcony" in name.lower()) else plaster
    if "rail" in name.lower():
        mat=wood
    if "Attic" in name and "wall" in name:
        mat=pine
    if name in {"Front crosswall","Rear crosswall","East rooms","West rooms"}:
        mat={0:plaster,1:teal if x<0 else sage,2:pine}[floor]
    obj=solid(group,name,(x,y,z),(w,d,h),mat)
    obj.rotation_euler=transform.to_euler()

# Front uses a clean masonry elevation with real window apertures. The only
# open ground-level facade crossing remains the central foyer doorway.
for level,group in enumerate((exterior_ground,exterior_upper)):
    bottom=(.5 if level==0 else 14)*S
    top=(14 if level==0 else 27)*S
    holes=[(x,1.34,bottom+.96,bottom+2.45) for x in (-11.1,-7.15,-3.3,3.3,7.15,11.1)]
    if level==0:
        holes.append((0,3.92,bottom,bottom+2.78))
    else:
        holes.append((0,1.55,bottom+.96,bottom+2.45))
    wall("Front masonry",109*S,(0,-60*S),0,bottom,top,holes,brick,group)
    for x,w,b,t in holes:
        if w<2:
            window("Front sash",x,-60*S-.18,(b+t)/2,w,t-b,shutters=True)
    box(group,"Limestone belt course",(0,-60*S-.17,top-.075),(30.55,.15,.15),stone_light)
for x in (-2.12,2.12):
    box(exterior_ground,"Portico column",(x,-18.07,1.51),(.25,.28,2.78),cream,bevel=.032)
    box(exterior_ground,"Portico base",(x,-18.07,.24),(.40,.42,.22),stone_light,bevel=.026)
box(exterior_ground,"Portico entablature",(0,-17.53,2.97),(4.85,1.45,.24),cream,bevel=.029)
mesh(exterior_ground,"Portico pediment",[(-2.43,-18.27,3.1),(2.43,-18.27,3.1),(0,-18.27,4.0),
    (-2.43,-16.96,3.1),(2.43,-16.96,3.1),(0,-16.96,4.0)],
    [(0,1,2),(0,2,5,3),(2,1,4,5),(3,5,4),(0,3,4,1)],cream)
for i in range(3):
    box(exterior_ground,"Entrance stone step",(0,-18.68+i*.29,.085+i*.045),
        (4.67,.27,.17+i*.09),stone_light,.0,.015)
for i in range(24):
    theta=i*math.tau/24
    ball(decor,"Portico wreath",(.47*math.cos(theta),-18.32,3.46+.39*math.sin(theta)),
         .103,green[i%3],(1,.6,1),segments=7)
ball(decor,"Wreath ribbon",(0,-18.40,3.09),.14,red,(1,.52,.43))

# Roof pitch keeps the actual 76 × 96 stud attic volume walkable.
for y in (-16.8,16.8):
    box(shell,"Rim masonry",(0,y,7.78),(30.52,.28,.44),brick)
for x in (-15.12,15.12):
    box(shell,"Rim masonry",(x,0,7.78),(.28,33.32,.44),brick)
roof("Main roof",0,0,31.75,34.55,8.0,6.60)
for x in (-10.3,10.8):
    box(shell,"Brick chimney",(x,2.7,13.85),(1.18,1.31,4.16),brick)
    box(shell,"Chimney cap",(x,2.7,15.98),(1.42,1.52,.14),slate[0],bevel=.02)
for x in (-8,0,8):
    y=-10.5
    zz=10.77
    box(shell,"Dormer boarding",(x,y+.78,zz),(2.02,2.1,1.33),cream)
    window("Attic dormer",x,y-.30,zz+.05,1.13,1.09)
    roof("Dormer roof",x,y+.58,2.33,2.45,zz+.65,.72,False)
for x in (-15.4,15.4):
    box(shell,"Eave timber",(x,0,7.89),(.23,34.0,.24),cream)
for y in (-17.10,17.10):
    box(shell,"Eave timber",(0,y,7.89),(30.56,.21,.28),cream)

# Garage wing uses its own front/back facade and a flat workshop ceiling.
# Its inner access is the existing west-side room opening at 16–28 studs.
gx,gy=-19.23,-2.17
garage_front, garage_rear = -13.99, 9.65
garage_depth = garage_rear - garage_front
wall("Garage outer flank",garage_depth-.28,(gx-4.03,gy),-math.pi/2,.13,3.64,[],brick,exterior_ground)
wall("Garage front flank",8.14,(gx-.10,garage_front),0,.13,3.64,[],brick,exterior_ground)
wall("Garage rear flank",8.14,(gx-.10,garage_rear),math.pi,.13,3.64,[(0,2.25,.13,2.4)],brick,exterior_ground)
box(ground,"Garage concrete floor",(gx,gy,.055),(7.85,garage_depth-.32,.11),stone)
before_roof = set(shell.objects) | set(decor.objects)
roof("Garage roof",0,0,garage_depth+.49,8.43,3.65,1.63)
bpy.context.view_layer.update()
roof_rotation = Matrix.Translation(Vector((gx,gy,0))) @ Matrix.Rotation(math.pi/2,4,"Z")
for obj in (set(shell.objects) | set(decor.objects)) - before_roof:
    obj.matrix_world = roof_rotation @ obj.matrix_world
    if obj.data.materials[0] == brick:
        map_brick_uv(obj)
box(exterior_ground,"Garage panel door",(gx,garage_front-.19,1.56),(5.56,.12,2.72),cream,bevel=.029)
for row in range(4):
    for col in range(8):
        box(exterior_ground,"Garage raised panel",(gx+(col-3.5)*.66,garage_front-.26,.62+row*.61),
            (.60,.03,.49),glass[1] if row==3 else cream,bevel=.009)
box(ground,"Garage workbench",(gx-2.62,gy+2.40,.86),(1.24,3.51,.16),pine,bevel=.024)
for y in (gy+.9,gy+3.8):
    box(ground,"Workbench leg",(gx-2.62,y,.46),(.95,.23,.76),wood,bevel=.015)
for i in range(8):
    box(ground,"Workshop tool cabinet",(gx-3.30,gy+.7+i*.46,1.59),(.24,.38,.75),blue,bevel=.01)

# Furnishing footprints leave tested door and staircase centers open. The
# freestanding cover from Studio remains as the core of cabinets and shelves.
def table(group,label,x,y,w,d,top=.86,mat=wood):
    box(group,label+" top",(x,y,top),(w,d,.13),mat,bevel=.026)
    for a in (-1,1):
        for b in (-1,1):
            box(group,label+" leg",(x+a*(w/2-.16),y+b*(d/2-.16),top/2),
                (.13,.13,top-.13),wood,bevel=.016)

def bookcase(group,label,x,y,z,w,angle=0,boxes=False):
    def local(u,v,h,dimensions,mat):
        return box(group,label,(x+u*math.cos(angle)-v*math.sin(angle),
                               y+u*math.sin(angle)+v*math.cos(angle),z+h),
                   dimensions,mat,angle,.014)
    for side in (-1,1):
        local(side*(w/2-.055),0,1.05,(.11,.41,2.10),pine)
    for index in range(5):
        height=.1+index*.48
        local(0,0,height,(w,.41,.10),pine)
        for item in range(max(2,int(w/.21))):
            if random.random()<.24:
                continue
            u=(item+.55)*w/max(2,int(w/.21))-w/2
            h=random.uniform(.17,.34)
            local(u,-.02,height+.05+h/2,(.16,.28,h),
                  random.choice((red,teal,sage,gold,pine) if boxes else (red,teal,sage,linen)))

def carpet(group,label,x,y,z,w,d,colors=(rug,cream)):
    box(group,label,(x,y,z+.012),(w,d,.024),colors[0],bevel=.007)
    for dx in (-1,1):
        box(group,label+" woven border",(x+dx*(w/2-.12),y,z+.026),
            (.04,d-.17,.014),colors[1])
    for dy in (-1,1):
        box(group,label+" woven border",(x,y+dy*(d/2-.12),z+.028),
            (w-.24,.04,.014),colors[1])

def sofa(group,x,y,z,angle=0):
    for label,offset,h,sz,mat in [
        ("Plaid sofa plinth",0,.27,(2.65,1.05,.43),wood),
        ("Plaid sofa cushions",0,.56,(2.63,.94,.23),rug),
        ("Plaid sofa back",.42,.88,(2.68,.21,.62),rug)]:
        box(group,label,(x-offset*math.sin(angle),y+offset*math.cos(angle),z+h),
            sz,mat,angle,.065)
    for u in (-1.21,1.21):
        box(group,"Upholstered arm",(x+u*math.cos(angle),y+u*math.sin(angle),z+.65),
            (.21,1.15,.37),rug,angle,.055)

def bed(group,x,y,z,mat):
    box(group,"Bed oak frame",(x,y,z+.29),(2.34,2.62,.54),wood,bevel=.05)
    box(group,"Bed headboard",(x,y+.99,z+.75),(2.38,.14,1.39),wood,bevel=.04)
    box(group,"Mattress",(x,y,z+.58),(2.22,2.48,.25),linen,bevel=.07)
    box(group,"Folded quilt",(x,y-.25,z+.75),(2.22,1.83,.10),mat,bevel=.035)
    for dx in (-.55,.55):
        box(group,"Pillow",(x+dx,y+.83,z+.77),(.85,.53,.16),cream,bevel=.055)

carpet(ground,"Foyer runner",0,-13.2,.14,3.2,4.25)
carpet(ground,"Living room carpet",12.3,-11.0,.14,4.0,3.8)
sofa(ground,13.05,-9.1,.14)
table(ground,"Living coffee table",12.2,-10.56,1.19,.8,.55)
bookcase(ground,"Living freestanding bookshelf",9.8,-11.65,.14,2.1)
box(ground,"Fireplace stone breast",(14.66,-11.92,1.36),(.62,2.45,2.42),stone_light,bevel=.023)
box(ground,"Firebox",(14.33,-11.92,.78),(.045,1.12,.98),coal,bevel=.017)
box(ground,"Walnut mantel",(14.30,-11.92,1.63),(.39,2.46,.12),wood,bevel=.022)
ball(ground,"Fire ember",(14.285,-11.92,.47),.24,bulb,(.17,1.6,.56),segments=8)
for i in range(6):
    x=-13.75+i*.92
    box(ground,"Kitchen sage cabinet",(x,15.78,.63),(.86,.64,.94),sage,bevel=.021)
    box(ground,"Cabinet inset front",(x,15.44,.66),(.69,.035,.63),teal,bevel=.011)
    box(ground,"Kitchen countertop",(x,15.78,1.16),(.90,.74,.14),stone_light,bevel=.015)
box(ground,"Kitchen island",(-11.38,12.0,.66),(2.27,1.13,1.03),sage,bevel=.035)
box(ground,"Kitchen island countertop",(-11.38,12.0,1.22),(2.43,1.30,.13),cream,bevel=.024)
bookcase(ground,"Pantry shelves",-10.0,12.0,.14,1.8,math.pi/2)
carpet(ground,"Dining rug",11.45,12.1,.14,4.55,3.7)
table(ground,"Dining room oak table",11.45,12.1,2.75,1.20,1.0)
for x in (10.5,11.45,12.4):
    for y in (11.18,13.02):
        box(ground,"Dining chair seat",(x,y,.59),(.48,.52,.09),wood,bevel=.023)
        box(ground,"Dining chair back",(x,y+.23*math.copysign(1,y-12.1),.80),(.48,.08,.68),wood,bevel=.014)
        for dx in (-.17,.17):
            for dy in (-.16,.16):
                box(ground,"Dining chair leg",(x+dx,y+dy,.34),(.07,.07,.44),wood)
table(ground,"Mudroom entry bench",-13.75,-11.0,.58,2.1,.61)
for x,y,mat in [(-12,-13.0,teal),(11.6,-13.0,sage)]:
    carpet(upper,"Bedroom woven rug",x,y,3.92,3.5,3.8,(mat,cream))
    bed(upper,x,y,3.92,mat)
    bookcase(upper,"Bedroom freestanding wardrobe",x-1.43,y+1.65,3.92,1.05)
carpet(upper,"Playroom round-color rug",-12.0,12.45,3.92,3.3,2.7,(ochre,cream))
bookcase(upper,"Open toy storage",-13.3,15.7,3.92,2.54,boxes=True)
table(upper,"Low play table",-11.6,12.22,1.05,.90,4.48,pine)
# Table heights are local to the room; the play table uses an explicit short base.
for obj in list(upper.objects):
    if obj.name.startswith("Low play table leg"):
        obj.dimensions.z=.50
        obj.location.z=4.17
carpet(upper,"Library carpet",11.65,12.85,3.92,3.75,3.42)
bookcase(upper,"Library wall shelves",11.65,15.86,3.92,5.15)
bookcase(upper,"Library room divider",9.4,12.9,3.92,2.05,math.pi/2)
for x,y in [(-6.7,-10.7),(6.7,10.55),(-8.9,7.75),(8.9,-8.2)]:
    bookcase(attic,"Attic seasonal storage",x,y,7.7,2.32,boxes=True)
carpet(attic,"Attic hobby rug",0,.1,7.7,4.65,2.75)
box(attic,"Hobby worktable top",(0,1.32,8.54),(2.85,1.15,.12),pine,bevel=.021)
for x in (-1.19,1.19):
    for y in (.9,1.73):
        box(attic,"Hobby worktable leg",(x,y,8.085),(.13,.13,.78),wood)
for x,y in [(-6.6,11.8),(7.55,-11.6),(-9.2,-4.2),(9.0,4.4)]:
    for index in range(3):
        box(attic,"Holiday crate",(x+index*.55,y,7.98+(.39 if index==1 else 0)),
            (.53,.49,.54),[pine,red,sage][index],bevel=.024)

# Ground, fence, formal path and the wraparound winter yard.
box(yard,"Snowy terrain",(-3,-7,-.27),(75,82,.53),snow,bevel=.095)
for x,y,w,d in [(0,-23.15,3.45,9.07),(-19.23,-21.0,5.88,14.02),
                (17.32,0,3.1,47),(-12.1,20.0,8.6,3.2),(8.75,20.0,14.0,3.2),
                (-18.95,15.45,3.10,10.5), (8.7475,-21.2,14.045,2.45),
                (-19.23,-30.8,5.79,5.57)]:
    box(yard,"Cleared stone route",(x,y,.013),(w,d,.032),stone,bevel=.007)
for i in range(19):
    for j in range(5):
        box(yard,"Entry path paver",((j-2)*.66,-27.35+i*.45,.043),
            (.635,.422,.026),stone_light if (i+j)%9==0 else stone,bevel=.011)
for x in (-26,-22.3,-16.1,-11,-6,-2,2,6,11,16,21,26):
    box(yard,"Brick fence pillar",(x,-27.85,.62),(.67,.72,1.24),brick)
    box(yard,"Snowy cap",(x,-27.85,1.285),(.82,.84,.09),snow,bevel=.017)
for a,b in [(-26,-22.3),(-16.1,-2),(2,26)]:
    for z in (.33,.86):
        box(yard,"Iron fence crossbar",((a+b)/2,-27.85,z),(b-a,.057,.063),black)
    for i in range(int((b-a)/.28)):
        box(yard,"Iron fence spear",(a+(i+.5)*.28,-27.85,.63),(.045,.046,1.1),black)
road = material("Winter asphalt", (.044,.057,.074))
box(yard,"Residential street",(-3,-37.3,.009),(74.8,8,.03),road,bevel=.011)
for x in (-27,-18,-9,0,9,18,27):
    box(yard,"Worn street marking",(x,-37.3,.029),(2.1,.07,.006),stone_light)
box(yard,"Snowy sidewalk",(-3,-30.55,.043),(74.5,1.51,.10),ice,bevel=.034)
# Rear patio and seating follow the lit garden exit.
box(yard,"Rear terrace",(-6.3,20.2,.075),(7.0,4.3,.16),stone,bevel=.035)
table(yard,"Garden table",-6.25,20.2,1.67,.92,.82,pine)
for x in (-8.32,-4.35):
    box(yard,"Garden bench seat",(x,20.2,.48),(.42,1.7,.13),wood,bevel=.024)
    box(yard,"Garden bench back",(x+math.copysign(.2,x+6.3),20.2,.75),(.14,1.70,.49),wood,bevel=.021)
for x in (-9.35,-3.25):
    for y in (18.26,22.1):
        box(yard,"Patio pergola post",(x,y,1.57),(.17,.17,3),pine,bevel=.022)
    box(yard,"Patio pergola long beam",(x,20.2,3.08),(.22,4.28,.22),pine,bevel=.012)
for y in (18.22,18.92,19.62,20.32,21.02,21.72,22.17):
    box(yard,"Patio pergola cross slat",(-6.3,y,3.23),(6.44,.12,.12),pine,bevel=.012)
    ball(decor,"Pergola fairy light",(-6.3,y,3.13),.065,bulb,segments=6)
for x,y,h,festive in [(-6,-21.2,3.55,True),(6,-21.25,4.1,True),(-10,-19.5,2.55,True),
        (10,-19.5,3.02,True),(-25,-7,7,False),(24,12,8.8,False),(24,-9,7.1,False),
        (-26,13,7.3,False),(-24,-24,6.2,False),(23,-25,5.8,False),(-13,26,6.3,False),(13,28,7.0,False)]:
    tree(x,y,h,festive)
for x in (-13,-12.1,-11.2,-10.3,-9.4,-8.5,-7.6,-6.7,-5.8,-4.9,-4,-3.1,
          3.1,4,4.9,5.8,6.7,7.6,8.5,9.4,10.3,11.2,12.1,13):
    y=-17.48
    ball(decor,"Evergreen hedge",(x,y,.35),.53,random.choice(green),(1.2,.72,.74))
    ball(decor,"Hedge snow",(x+.06,y,.62),.37,snow,(1,.72,.31),segments=8)
    for i in range(3):
        ball(decor,"Hedge light",(x+(i-1)*.29,y-.37,.33+random.uniform(0,.27)),.044,bulb,segments=6)
for x,y,z in [(-2,-27.85,1.52),(2,-27.85,1.52),(2.6,-18.0,2.11),(-2.6,-18.0,2.11),
              (16.7,-15,.55),(18,-5,.55),(18,9,.55),(14,19,.55),(-17,18,.55),(-22.6,-14.2,2.03),
              (-15.85,-14.2,2.03)]:
    box(decor,"Lantern body",(x,y,z),(.24,.25,.38),bulb,bevel=.023)
    box(decor,"Black lantern cap",(x,y,z+.235),(.32,.32,.09),black,bevel=.017)
    light("Outdoor warm spill",(x,y-.16,z),140 if z>1 else 44,size=.70)
for x,y,z,power in [(0,-11.4,3.1,370),(11.4,-11.2,2.85,255),(-11.4,11.0,2.85,255),
        (11.4,11.0,2.85,225),(-11.3,-12.0,6.58,190),(11.4,-11.2,6.55,190),
        (-11.3,11.0,6.58,200),(11.4,11.2,6.55,175),(0,0,7.0,240),
        (-7.5,7.1,10.3,115),(7.1,-7.65,10.3,115),(0,0,10.58,245),(-19.3,-4.8,2.65,240)]:
    light("Room warm pool",(x,y,z),power,size=1.0)
    group=attic if z>8 else upper if z>4 else ground
    box(group,"Amber pendant",(x,y,z+.09),(.26,.26,.16),bulb,bevel=.023)
tree(13.9,-14.1,2.65,True)

# Remove coplanar visible spans at the facade corners by reserving a common
# edge. Wall boxes and trim own separate surfaces; the Studio blockout owns physics.
export_groups=(shell,joinery,ground,upper,attic,yard,decor,exterior_ground,exterior_upper)
world=bpy.data.worlds.new("Winter evening")
scene.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(.11,.19,.37,1)
world.node_tree.nodes["Background"].inputs[1].default_value=.31
for loc,target,power,color,size in [((-21,-32,32),(0,0,4),9400,(.37,.54,1),29),
        ((18,16,30),(0,0,6),10500,(.48,.63,1),26),((0,-24,10),(0,-15,4),725,(1,.53,.24),12)]:
    obj=light("Evening fill",loc,power,color,size,'AREA')
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
camera_data=bpy.data.cameras.new("House review camera")
camera=bpy.data.objects.new("House review camera",camera_data)
stage.objects.link(camera)
scene.camera=camera
camera_data.lens=48

def view(position,target):
    camera.location=position
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()

scene.render.engine='CYCLES'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_x=1400
scene.render.resolution_y=900
scene.view_settings.view_transform='AgX'
if "BUILD_ART" in globals():
    BUILD_ART(globals())
view((40,-74,22),(-2,-5,6))
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"blender"/f"{NAME}.blend"))
depsgraph = bpy.context.evaluated_depsgraph_get()
modules = collection("Temporary export modules")
report = {}
for group in export_groups:
    batches = {}
    for obj in group.objects:
        evaluated = obj.evaluated_get(depsgraph)
        data = evaluated.to_mesh()
        data.calc_loop_triangles()
        count = len(data.loop_triangles)
        assert all(math.isfinite(float(c)) for v in data.vertices for c in v.co), obj.name
        assert all(face.area > 1e-8 for face in data.polygons), obj.name
        assert all((data.vertices[e.vertices[0]].co-data.vertices[e.vertices[1]].co).length > 1e-7
                   for e in data.edges), obj.name
        mat = obj.data.materials[0]
        anchor = obj.matrix_world @ Vector(obj.bound_box[0])
        cell = tuple(math.floor((coord + 12) / 24) for coord in anchor.xy)
        buckets = batches.setdefault((mat,cell),[])
        if not buckets or buckets[-1][0] + count > 9300:
            buckets.append([0,[],[],[],[]])
        bucket = buckets[-1]
        bucket[0] += count
        _, vertices, faces, smooth, texcoords = bucket
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in data.vertices)
        tex = data.uv_layers.active
        for face in data.polygons:
            faces.append(tuple(offset+i for i in face.vertices))
            smooth.append(face.use_smooth)
            if tex:
                texcoords.extend(tuple(tex.data[i].uv) for i in face.loop_indices)
            else:
                texcoords.extend([(0,0)] * len(face.loop_indices))
        evaluated.to_mesh_clear()
    counts = []
    for (mat,_), buckets in batches.items():
        for count,vertices,faces,smooth,texcoords in buckets:
            # The merged mesh uses existing world-space UVs and already evaluated
            # bevels. Disconnected shapes share a draw call without intersecting unions.
            name = f"{group.name[3:]} {mat.name} {len(counts)+1:03d}"
            obj = mesh(modules,name,vertices,faces,mat)
            for face,flag in zip(obj.data.polygons,smooth):
                face.use_smooth = flag
            if mat == brick or mat.get("house_detail_uv"):
                if not obj.data.uv_layers.active:
                    obj.data.uv_layers.new(name="Surface UV")
                for index,uv in enumerate(texcoords):
                    obj.data.uv_layers.active.data[index].uv=uv
            obj.select_set(True)
            counts.append(count)
    if counts:
        report[group.name]={"source_objects":len(group.objects),"export_meshes":len(counts),
                            "triangles":sum(counts),"max_export_mesh_triangles":max(counts)}

bpy.ops.export_scene.gltf(filepath=str(ROOT/"exports"/f"{NAME}.glb"),use_selection=True,export_apply=True)
(ROOT/"exports"/f"{NAME}_report.json").write_text(json.dumps(report,indent=2)+"\n")
print("HOUSE_MESH_AUDIT",json.dumps(report),flush=True)
modules.hide_render=True


def render(name,position,target,percentage):
    view(position,target)
    scene.render.resolution_percentage=percentage
    scene.render.filepath=str(ROOT/"exports"/f"{NAME}_{name}.png")
    bpy.ops.render.render(write_still=True)

if "RENDER_ART" in globals():
    RENDER_ART(globals())
else:
    render("hero",(40,-74,22),(-2,-5,6),100)
render("front",(0,-79,17),(-3,-5,6),70)
render("rear",(26,77,27),(-2,1,6),70)
render("garage",(-57,-57,24),(-6,0,6),70)

if "RENDER_CUTAWAY" in globals():
    RENDER_CUTAWAY(globals())
else:
    # Review render only: explode the slabs without modifying the saved scene.
    shell.hide_render=True
    exterior_upper.hide_render=True
    for obj in joinery.objects:
        obj.hide_render=True
    for obj in decor.objects:
        if "snow drift" in obj.name or "Roof crest snow" in obj.name:
            obj.hide_render=True
    for group,offset in [(upper,12.3),(attic,25.2)]:
        for obj in group.objects:
            obj.location.z+=offset
    for group,offset in [(upper,12.3),(attic,25.2)]:
        for loc,z in [((-9,-4),4 if group==upper else 8),((9,4),4 if group==upper else 8)]:
            light("Cutaway fill",(*loc,z+offset+4.5),430,(1,.72,.46),1.9)
    # Keep the entry wall in the image, and remove the remaining visual barriers
    # whose only purpose would be to obscure foreground rooms from this view.
    for obj in exterior_ground.objects:
        if "flank" in obj.name and "front" not in obj.name:
            obj.hide_render=True
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1280
    render("cutaway",(13,-106,51),(-3,-2,16),100)
