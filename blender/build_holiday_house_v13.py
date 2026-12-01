"""Fit three furnished rooms and a staggered passage to the V12 upper deck."""

import hashlib
import heapq
import json
import math
import struct
import sys
from pathlib import Path
from functools import lru_cache

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from holiday_house_geometry import STUD, box, color, ellipse, export_batches, mesh, section, slab
from build_holiday_house_v11 import items

NAME = "left_alone_holiday_house_v13"
SOURCE = HERE / "left_alone_holiday_house_v12.blend"
FLOOR, CEILING = 14.0, 27.10
THICKNESS, DOOR_HEAD = .74, 9.5
QUICK = "--quick" in sys.argv

# All coordinates are studs. Door intervals refer to distance along the wall.
# The right-hand return is inside the stair-opening edge at x=39.55.
WALLS = (
    ("Bathroom front", (-49.58, -9), (-23.37, -9), ((6.58, 13.58),), "blue", "plaster"),
    ("West turning wall", (-23, -26.08), (-23, -2), (), "plaster", "blue"),
    ("Guest west", (-15, -33.58), (-15, -15.37), (), "green", "plaster"),
    ("Guest front", (-15.37, -15), (14.37, -15), ((7.37, 14.37),), "green", "plaster"),
    ("Guest east", (14, -33.58), (14, -15.37), ((7.08, 14.08),), "plaster", "green"),
    ("Middle turning wall", (18, -7), (18, 5.24), (), "plaster", "plaster"),
    ("East turning wall", (38.8, -26.08), (38.8, -3), (), "plaster", "plaster"),
    ("Linen west", (49, -26.08), (49, -8.37), ((6.08, 13.08),), "linen", "plaster"),
    ("Linen front", (48.63, -8), (69.88, -8), ((6.37, 13.37),), "linen", "plaster"),
)

ROUTES = {
    "front corridor": ((-42.5, 10.5), (-35, 3.5), (-21, 2), (-9, -4), (0, -9.8),
                       (25, -10), (32, -9), (39, .3), (47, 5), (52.5, 10.5)),
    "guest shortcut": ((-5, -11), (-3.65, -15), (-3.65, -22.85), (0, -23.5),
                       (14, -23.35), (17.5, -23.35), (19, -13)),
    "linen shortcut": ((44, -16.4), (49, -16.4), (58.5, -15), (58.5, -8), (58.5, -5)),

}

REAR_ROUTES = (
    ("rear gallery", (-48.5,37.5), (54.5,37.5), (-60,35,63,45)),
    ("west attic approach", (-48.5,37.5), (-15.5,11.5), (-62,9,1,46)),
    ("east attic approach", (54.5,37.5), (14.5,11.5), (0,9,64,46)),
)

VIEWS = {
    "01_bathroom_turn": ((-40.0, 6.9, 18.6), (-30.6, -9.4, 18.0), 22),
    "02_guest_turn": ((27.6, -5.9, 18.6), (12.0, -19.2, 18.2), 23),
    "03_linen_turn": ((44, -4.55, 18.65), (52.2, -14.1, 18.4), 22),
    "04_guest_room": ((2.65, -32.3, 18.55), (6.5, -18.5, 18.25), 17),
    "second_floor": ((3, -151, 171), (3, 9, 14), 51),
}


def collection(parent, name):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def partition(group, name, start, end, openings, side_a, side_b, materials):
    origin = Vector(start)
    direction = Vector(end) - origin
    length = direction.length
    direction.normalize()
    normal = Vector((-direction.y, direction.x))
    angle = math.atan2(direction.y, direction.x)
    end_rise = CEILING - FLOOR
    points, indices, faces, face_materials = [], {}, [], []

    def face(coords, material):
        ids = []
        for u, v, z in coords:
            key = (u, v, z)
            if key not in indices:
                indices[key] = len(points)
                points.append((*(origin + u * direction + v * normal), FLOOR + z))
            ids.append(indices[key])
        faces.append(tuple(ids))
        face_materials.append(material)

    edges = sorted((0, length, *(u for gap in openings for u in gap)))
    spans = list(zip(edges, edges[1:]))
    filled = {(i, j) for i, (a, b) in enumerate(spans) for j in (0, 1)
              if j or not any(lo < (a + b) / 2 < hi for lo, hi in openings)}
    v, w = -THICKNESS / 2, THICKNESS / 2
    heights = (0, DOOR_HEAD, end_rise)
    for i, j in sorted(filled):
        a, b = spans[i]
        low, high = heights[j:j + 2]
        face(((a, v, low), (b, v, low), (b, v, high), (a, v, high)), 0)
        face(((b, w, low), (a, w, low), (a, w, high), (b, w, high)), 1)
        if (i - 1, j) not in filled:
            face(((a, w, low), (a, v, low), (a, v, high), (a, w, high)), 0)
        if (i + 1, j) not in filled:
            face(((b, v, low), (b, w, low), (b, w, high), (b, v, high)), 0)
        if (i, j - 1) not in filled:
            face(((a, w, low), (b, w, low), (b, v, low), (a, v, low)), 0)
        if (i, j + 1) not in filled:
            face(((a, v, high), (b, v, high), (b, w, high), (a, w, high)), 0)
    surface = mesh(group, "V13 " + name, points, faces, materials[side_a])
    surface.data.materials.append(materials[side_b])
    for poly, material in zip(surface.data.polygons, face_materials):
        poly.material_index = material

    def trim(label, u, offset, z, size, material, edge=.035):
        at = origin + u * direction + offset * normal
        return box(group, "V13 " + name + " " + label, (*at, FLOOR + z),
                   size, materials[material], edge, angle)

    for side in (-1, 1):
        for i, (a, b) in enumerate(spans):
            if (i, 0) not in filled:
                continue
            # Leave the casing footprint free on spans next to a doorway.
            low = a + (.28 if a else .09)
            high = b - (.28 if b != length else .09)
            span = high - low
            mid = (low + high) / 2
            trim("wainscot field", mid, side*.39, 1.61, (span,.065,2.59), "wainscot")
            trim("skirting", mid, side*.46, .24, (span,.16,.42), "trim")
            trim("chair rail", mid, side*.47, 2.99, (span,.19,.24), "trim", .064)
            n = max(1, round(span / 4.5))
            for k in range(1, n):
                trim("panel stile", low + span*k/n, side*.45, 1.65, (.17,.10,2.42), "trim")
        trim("crown", length/2, side*.47, 12.81, (length-.15,.22,.43), "trim", .069)
        for a, b in openings:
            for u in (a-.17, b+.17):
                trim("stepped casing jamb", u, side*.46, DOOR_HEAD/2,
                     (.34,.22,DOOR_HEAD), "trim", .065)
            trim("stepped casing lintel", (a+b)/2, side*.46, DOOR_HEAD+.17,
                 (b-a+.69,.23,.34), "trim", .069)


def room_details(groups, lights, materials):
    bath, guest, linen, trim = groups

    def add(group, name, xy, height, dims, mat, edge=.07):
        return box(group, "V13 " + name, (*xy, FLOOR+height), dims, materials[mat], edge)

    def round_part(group, name, xyz, dims, mat):
        return ellipse(group, "V13 " + name, (xyz[0], xyz[1], FLOOR+xyz[2]), dims, materials[mat], 12)

    def warm(name, xy, height, watts):
        lamp = bpy.data.lights.new("V13 " + name, "POINT")
        lamp.energy, lamp.color, lamp.shadow_soft_size = watts, (1,.72,.48), .24
        obj = bpy.data.objects.new(lamp.name, lamp)
        lights.objects.link(obj)
        obj.location = Vector((*xy, FLOOR+height))*STUD

    def tapered_shade(group,name,xy,height,radius):
        sides=20
        levels=((-.47,1.0),(-.38,.97),(.37,.63),(.43,.59))
        vertices=[(xy[0]+r*radius*math.cos(i*math.tau/sides),
                   xy[1]+r*radius*math.sin(i*math.tau/sides),FLOOR+height+z)
                  for z,r in levels for i in range(sides)]
        faces=[tuple(range(sides-1,-1,-1))]
        for row in range(len(levels)-1):
            start=row*sides
            faces.extend((start+i,start+(i+1)%sides,start+sides+(i+1)%sides,start+sides+i)
                         for i in range(sides))
        faces.append(tuple(range(len(vertices)-sides,len(vertices))))
        item=mesh(group,"V13 "+name,vertices,faces,materials["shade"])
        for face in list(item.data.polygons)[1:-1]:
            face.use_smooth=True

    def sconce(label, x, y, side):
        round_part(trim,label+" brass plate",(x+side*.40,y,6.27),(.13,.23,.38),"brass")
        points=[(x+side*a,y,FLOOR+b) for a,b in ((.45,6.25),(.68,6.16),(.88,6.25),(1.00,6.54))]
        for u,v in zip(points,points[1:]):
            section(trim,"V13 "+label+" curved arm",u,v,.12,materials["brass"])
        round_part(trim,label+" brass socket",(x+side*1.00,y,6.61),(.12,.12,.21),"brass")
        tapered_shade(trim,label+" linen shade",(x+side*1.00,y),7.02,.45)
        warm(label,(x+side*1.10,y),7.12,115)

    def rug(group, name, x, y, width, depth, angle=0):
        co, si = math.cos(angle), math.sin(angle)
        corners = [(-width/2,-depth/2),(width/2,-depth/2),(width/2,depth/2),(-width/2,depth/2)]
        vertices = [(x+u*co-v*si,y+u*si+v*co,FLOOR+.042) for u,v in corners]
        item = mesh(group,"V13 "+name,vertices,[(0,1,2,3)],materials["rug"])
        uv = item.data.uv_layers.new(name="Rug UV")
        for item_uv, coord in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):
            item_uv.uv = coord

    def picture(group,x,y,z,side):
        add(group,"Oak picture moulding",(x,y),z,(.23,2.92,2.06),"dark",.075)
        add(group,"Cream picture mount",(x+side*.11,y),z,(.11,2.61,1.78),"cotton",.055)
        add(group,"Sepia picture panel",(x+side*.18,y),z,(.073,2.12,1.32),"green",.036)

    def cabinet(group, name, x, y, width, depth, height):
        add(group,name+" carcass",(x,y),height/2,(width,depth,height),"oak",.13)
        add(group,name+" overhanging top",(x,y),height+.07,(width+.20,depth+.19,.19),"dark")
        for side in (-1,1):
            xx = x+side*width*.25
            add(group,name+" raised panel",(xx,y+depth/2+.045),height*.48,(width*.44,.16,height*.76),"oak")
            round_part(group,name+" brass pull",(xx,y+depth/2+.16,height*.65),(.095,.105,.095),"brass")

    slab(bath,"V13 bathroom square tile",(-49.50,-26.01,-23.39,-9.40),FLOOR+.026,
         materials["tile"],.026,(4.25,4.25))
    cabinet(bath,"Walnut vanity",-45.55,-23.95,5.4,2.7,3.15)
    add(bath,"Vanity glazed sink deck",(-45.55,-23.95),3.31,(5.5,2.84,.31),"porcelain",.14)
    round_part(bath,"White oval basin lip",(-45.55,-23.95,3.54),(1.24,.74,.23),"porcelain")
    round_part(bath,"Dark sink drain",(-45.55,-23.95,3.745),(.15,.15,.03),"dark")
    add(bath,"Vintage mirror oak frame",(-45.55,-25.75),6.37,(3.65,.25,4.32),"oak",.14)
    add(bath,"Mirror muted silver glass",(-45.55,-25.58),6.40,(3.28,.12,3.96),"silver",.12)
    # An open tub with a continuous rolled rim and inset inner basin.
    loops = []
    n = 32
    for rx,ry,z in ((4.05,1.89,.53),(4.55,2.11,2.46),(4.49,2.02,2.62),
                    (4.14,1.71,2.60),(3.72,1.38,.82)):
        loops.append([(-31+rx*math.cos(i*math.tau/n),-21.4+ry*math.sin(i*math.tau/n),FLOOR+z)
                      for i in range(n)])
    faces = [tuple(range(n-1,-1,-1))]
    faces += [(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
              for j in range(len(loops)-1) for i in range(n)]
    faces.append(tuple(range((len(loops)-1)*n,len(loops)*n)))
    tub = mesh(bath,"V13 Roll-top porcelain bath",sum(loops,[]),faces,materials["porcelain"])
    for face in list(tub.data.polygons)[1:-1]:
        face.use_smooth = True
    for x in (-33.85,-28.15):
        for y in (-22.45,-20.35):
            round_part(bath,"Brass tub foot",(x,y,.43),(.28,.27,.45),"brass")
    section(bath,"V13 Tub tap upright",(-26.75,-21.4,FLOOR+2.1),
            (-26.75,-21.4,FLOOR+3.13),.18,materials["brass"])
    section(bath,"V13 Tub tap spout",(-26.75,-21.4,FLOOR+3.13),
            (-27.32,-21.4,FLOOR+3.13),.17,materials["brass"])
    warm("Bathroom shade",(-38.5,-17.5),9.9,235)

    def open_leaf(name,axis,hinge):
        run=Vector(axis)
        normal=Vector((-run.y,run.x))
        pivot=Vector(hinge)
        angle=math.atan2(run.y,run.x)
        width,height=5.72,8.95
        def piece(label,u,v,z,dims,mat,edge=.045):
            point=pivot+u*run+v*normal
            return box(guest,"V13 "+name+" "+label,(*point,FLOOR+z),dims,
                       materials[mat],edge,angle)
        piece("open oak leaf",width/2,0,height/2+.10,(width,.22,height),"oak",.063)
        for sign in (-1,1):
            for z,h in ((2.29,3.22),(6.50,3.39)):
                piece("raised wood panel",width/2,sign*.124,z,(width-.68,.15,h),"dark",.069)
                piece("inset carved field",width/2,sign*.210,z,(width-.91,.080,h-.31),"oak",.052)
            handle=pivot+(width-.53)*run+sign*.235*normal
            round_part(guest,"Polished brass door handle",(*handle,3.83),(.16,.16,.17),"brass")

    open_leaf("Guest north door",(0,-1),(-.96,-15.38))
    open_leaf("Guest east door",(-1,0),(13.62,-26.55))

    # Keep the line between both guest doors clear, including the foot of the bed.
    bed_x, bed_y = -9.05, -26.05
    add(guest,"Guest carved timber bed frame",(bed_x,bed_y),.78,(6.65,10.45,1.18),"dark",.21)
    add(guest,"Guest upholstered mattress",(bed_x,bed_y),1.60,(6.38,10.22,.76),"cotton",.22)
    add(guest,"Guest raised oak headboard",(bed_x,-31.39),2.38,(6.70,.44,4.61),"oak",.23)
    add(guest,"Guest inset headboard panel",(bed_x,-31.10),2.77,(5.72,.23,2.99),"dark",.20)
    for x in (bed_x-1.53,bed_x+1.53):
        round_part(guest,"Cream pillow with rounded corners",(x,-29.30,2.29),(1.38,.85,.40),"cotton")
    add(guest,"Guest sage quilt",(bed_x,-24.85),2.09,(6.53,6.78,.43),"quilt",.20)
    add(guest,"Folded throw",(bed_x,-22.70),2.36,(6.53,1.43,.16),"cotton",.08)
    for x in (bed_x-3.25,bed_x+3.25):
        add(guest,"Quilt hanging seam",(x,-24.84),1.64,(.25,6.62,.90),"quilt",.095)
    cabinet(guest,"Guest nightstand",-2.85,-31.21,2.8,2.45,2.47)
    round_part(guest,"Guest brass lamp stem",(-2.85,-31.18,3.04),(.14,.14,.52),"brass")
    tapered_shade(guest,"Guest tapered linen shade",(-2.85,-31.17),3.72,.53)
    warm("Guest bedside lamp",(-2.85,-31.02),4.1,115)
    picture(guest,-14.50,-25.3,6.7,1)
    rug(guest,"Guest rug",-.9,-24.5,9.1,7.8)
    warm("Guest ceiling light",(1.5,-26),10.2,225)

    for x in (55,62):
        add(linen,"Appliance enamel cabinet",(x,-23.22),1.98,(4.45,3.96,3.91),"porcelain",.16)
        round_part(linen,"Appliance brushed steel door ring",(x,-21.17,1.85),(1.49,.22,1.49),"silver")
        round_part(linen,"Appliance smoked inset door",(x,-20.96,1.85),(1.22,.14,1.22),"dark")
        round_part(linen,"Laundry dial",(x+.96,-21.18,3.34),(.23,.22,.23),"brass")
    add(linen,"Laundry oak worktop",(58.5,-23.23),4.06,(12.01,4.22,.30),"oak",.07)
    for x in (52.54,58.53,64.52):
        add(linen,"Linen cabinet vertical stile",(x,-24.20),6.76,(.26,2.44,4.97),"oak")
    add(linen,"Linen cabinet backing",(58.55,-25.10),6.76,(11.98,.20,4.97),"dark")
    for z in (4.52,6.18,7.87,9.21):
        add(linen,"Linen cabinet shelf",(58.54,-24.17),z,(12.1,2.5,.20),"oak")
    for row,z in enumerate((4.69,6.36,8.01)):
        for x in (54.07,57.05,60.04,63.02):
            for j in range(3):
                add(linen,"Folded terrycloth towel",(x,-23.78),z+j*.21,
                    (2.03-(j%2)*.12,1.45,.22),"cotton" if row!=1 else "linen",.052)
    warm("Linen ceiling light",(59.5,-15.5),9.8,235)

    for label,x,y,side in (("West sconce",-23,-4.3,-1),("Middle sconce",18,-4.3,-1),
                           ("East sconce",38.8,-5.1,1)):
        sconce(label,x,y,side)
    rug(trim,"West carpet runner",-31,2.2,11.2,3.25)
    rug(trim,"Middle carpet runner",6.4,-10.2,17.1,3.55)
    rug(trim,"East carpet runner",27.6,-10.5,9.4,3.25)
    rug(trim,"Right carpet runner",47,4.0,11.9,3.45,math.radians(30))
    picture(trim,38.30,-10.1,6.7,-1)
    picture(trim,18.52,1.62,6.65,1)
    cabinet(trim,"Corridor end console",29.5,-23.7,4.6,1.65,2.65)
    tapered_shade(trim,"Console linen shade",(29.4,-23.75),4.0,.46)
    round_part(trim,"Console brass lamp stem",(29.4,-23.75,3.18),(.12,.12,.57),"brass")
    warm("Console reading lamp",(29.4,-23.6),4.28,100)
    for label,xy in (("West corridor fill",(-34,-2)),("Guest corridor fill",(4,-11)),
                     ("East corridor fill",(32,-6)),("Right wing fill",(51,3))):
        warm(label,xy,10.7,235)


def interior_window_trim(group, materials):
    # Recess the interior blue face within the existing masonry opening.
    # Keep the original exterior sash, glazing and silhouettes for review.
    for x,y,w in ((-40,-26.5,6.1),(-17.6,-34,6.7),(0,-34,6.7),(18.6,-34,6.7),
                  (41.3,-26.5,5.9),(57.9,-26.5,6.3)):
        name="V13 Interior front sash"
        lo,hi=17.2,23.80
        box(group,name+" blue inner glass",(x,y-.26,(lo+hi)/2),(w-.08,.04,hi-lo-.08),materials["glass"])
        for side in (-1,1):
            box(group,name+" molded side",(x+side*(w/2+.12),y+.465,(lo+hi)/2),
                (.34,.18,hi-lo+.38),materials["trim"],.048)
            box(group,name+" timber mullion",(x+side*w/6,y-.126,(lo+hi)/2),
                (.17,.16,hi-lo),materials["trim"],.022)
        for i in range(4):
            z=lo+(hi-lo)*i/3
            box(group,name+" horizontal muntin",(x,y-.10,z),(w,.15,.125),materials["trim"],.022)
        box(group,name+" projecting oak sill",(x,y+.54,lo-.13),(w+.68,.63,.25),materials["oak"],.065)
        box(group,name+" molded header",(x,y+.46,hi+.18),(w+.65,.18,.32),materials["trim"],.052)
        if x not in (0,18.6,41.3):
            continue
        section(group,name+" curtain rail",(x-w/2-.65,y+.70,hi+.50),
                (x+w/2+.65,y+.70,hi+.50),.11,materials["brass"])
        for side in (-1,1):
            points=[]
            for row,frac in enumerate((0,.29,.69,1)):
                width=1.38 if row!=2 else .91
                for j in range(17):
                    t=j/16
                    points.append((x+side*(w/2+.08-width*t),y+.80+.15*math.sin(j*math.tau/5),
                                   hi+.43-(hi-lo+.76)*frac+.10*frac*math.sin(j*math.tau/5)))
            faces=[(r*17+j,r*17+j+1,(r+1)*17+j+1,(r+1)*17+j)
                   for r in range(3) for j in range(16)]
            item=mesh(group,name+" folded linen curtain",points,faces,materials["cotton"])
            for poly in item.data.polygons:
                poly.use_smooth=True


def recess_rim_caps(group, prefixes, height):
    # In the assembled house the old section rim shares the finished deck
    # height. Move its cap below the deck so the two surfaces cannot flicker.
    names=[]
    for obj in group.objects:
        if not obj.name.startswith(prefixes):
            continue
        top=max(v.co.z for v in obj.data.vertices)
        if abs(top/STUD-height)>.006:
            continue
        for v in obj.data.vertices:
            if abs(v.co.z-top)<.00001:
                v.co.z-=.018*STUD
        obj.data.update()
        names.append(obj.name)
    return names


def geometry_bvh(scene):
    from mathutils.bvhtree import BVHTree

    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    vertices, polygons, names = [], [], []
    for obj in deps.objects:
        if obj.type != "MESH" or not obj.original.visible_get():
            continue
        geometry = obj.to_mesh()
        offset = len(vertices)
        vertices.extend((obj.matrix_world @ p.co)/STUD for p in geometry.vertices)
        polygons.extend(tuple(i+offset for i in p.vertices) for p in geometry.polygons)
        names.extend([obj.name]*len(geometry.polygons))
        obj.to_mesh_clear()
    tree = BVHTree.FromPolygons(vertices, polygons)

    def cast(a,b):
        delta = Vector(b)-Vector(a)
        point, _, i, _ = tree.ray_cast(a,delta.normalized(),delta.length)
        return (names[i],point) if point is not None else ("",None)
    return cast


def find_route(cast, start, end, bounds, floor):
    """Walk a stud grid and check each candidate step against visible geometry."""
    x0,y0,x1,y1=bounds
    @lru_cache(maxsize=None)
    def supported(p):
        hit, position = cast((*p,floor+.38),(*p,floor-.13))
        return bool(hit and abs(position.z-floor)<.12)

    queue=[(0.,0.,start)]
    costs={start:0.}
    while queue:
        _, cost, here=heapq.heappop(queue)
        if cost!=costs[here]:
            continue
        if here==end:
            return round(cost,2)
        for dx,dy in ((0,-1),(0,1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            nxt=here[0]+dx,here[1]+dy
            if not (x0<nxt[0]<x1 and y0<nxt[1]<y1):
                continue
            step=math.hypot(dx,dy)
            new_cost=cost+step
            if new_cost>=costs.get(nxt,math.inf) or not supported(nxt):
                continue
            for offset in (-1.45,0.,1.45):
                ox,oy=-dy*offset/step,dx*offset/step
                a,b=(here[0]+ox,here[1]+oy),(nxt[0]+ox,nxt[1]+oy)
                if not (supported(a) and supported(b)) or any(
                    cast((*a,floor+h),(*b,floor+h))[0] for h in (.8,2.8,4.85)
                ):
                    break
            else:
                costs[nxt]=new_cost
                heapq.heappush(queue,(new_cost+math.dist(nxt,end),new_cost,nxt))
    raise AssertionError(("No continuous route",start,end,bounds))


def verify(scene):
    cast = geometry_bvh(scene)
    openings = 0
    for label, start, end, gaps, _, _ in WALLS:
        direction = (Vector(end)-Vector(start)).normalized()
        normal = Vector((-direction.y,direction.x))
        for lo,hi in gaps:
            for side in (-2.7,0,2.7):
                p = Vector(start) + ((lo+hi)/2 + side)*direction
                for z in (15,17.5,19,22):
                    hit,_ = cast((*(p-normal*.84),z),(*(p+normal*.84),z))
                    assert not hit,(label,side,z,hit)
                    openings += 1
    for x,y,title in ((-23,-5,"West"),(18,-3,"Middle"),(38.8,-5,"East")):
        hit,_=cast((x-2,y,18.7),(x+2,y,18.7))
        assert hit == f"V13 {title} turning wall", (x,y,hit)
        roof, point = cast((x-.66,y,CEILING-.9),(x-.66,y,CEILING+.11))
        assert roof.startswith("II fitted ceiling") and abs(point.z-CEILING)<.01, (x,y,roof,point)
    hit,_=cast((-39.5,-7.5,18.7),(45.5,-7.5,18.7))
    assert hit.startswith("V13 West turning wall"),hit
    lengths={}
    for name,path in ROUTES.items():
        length=0.
        for a,b in zip(path,path[1:]):
            a,b=Vector(a),Vector(b)
            dist=(b-a).length
            length += dist
            tangent=(b-a)/dist
            normal=Vector((-tangent.y,tangent.x))
            for width in (-1.45,0,1.45):
                p,q=a+width*normal,b+width*normal
                for z in (14.8,16.8,18.85):
                    hit,_=cast((*p,z),(*q,z))
                    assert not hit,(name,tuple(a),tuple(b),width,z,hit)
                for i in range(math.ceil(dist)+1):
                    xy=p.lerp(q,i/math.ceil(dist))
                    hit,point=cast((*xy,14.47),(*xy,13.89))
                    assert hit and abs(point.z-FLOOR)<.12,(name,tuple(xy),hit,point)
        lengths[name]=round(length,2)
    for name, start, end, bounds in REAR_ROUTES:
        lengths[name]=find_route(cast,start,end,bounds,FLOOR)
    return {"door_clearance_rays":openings,"sightlines_blocked":4,"route_sample_radius_studs":1.45,
            "route_lengths_studs":lengths,"ceilings_at_turns":3}


def split_wall_materials(groups, destination):
    # The shared Blender exporter batches single-material meshes. Copy only
    # the partition surfaces as temporary material-specific meshes for glTF.
    of_interest = {f"V13 {row[0]}" for row in WALLS}
    exclude = set()
    for group in groups:
        for obj in group.objects:
            if obj.name not in of_interest or obj.data.materials[0] == obj.data.materials[1]:
                continue
            exclude.add(obj)
            for i, material in enumerate(obj.data.materials):
                faces = [tuple(p.vertices) for p in obj.data.polygons if p.material_index == i]
                used = sorted({v for p in faces for v in p})
                remap = {v:k for k,v in enumerate(used)}
                mesh(destination,obj.name+" "+str(i+1),[obj.data.vertices[v].co/STUD for v in used],
                     [tuple(remap[v] for v in face) for face in faces],material)
    return exclude


def save_export(scene, path, collection_names):
    originals=list(items(tuple(scene.collection.children)))
    intermediate=collection(scene.collection,"Temporary V13 partitions")
    excluded=split_wall_materials(originals,intermediate)
    architecture=bpy.data.collections.new("V13 architecture and trim")
    for obj in bpy.data.collections[collection_names[0]].objects:
        if obj not in excluded:
            architecture.objects.link(obj)
    for obj in intermediate.objects:
        architecture.objects.link(obj)
    groups=[c for c in originals if c.name!=collection_names[0]]+[architecture]
    bpy.ops.object.select_all(action="DESELECT")
    stats=export_batches(scene,groups,path)
    bpy.data.collections.remove(architecture)
    bpy.data.batch_remove(ids=list(intermediate.objects))
    bpy.data.collections.remove(intermediate)
    with path.open("rb") as stream:
        magic, version, length, size, kind = struct.unpack("<4sIII4s", stream.read(20))
        assert magic==b"glTF" and version==2 and length==path.stat().st_size and kind==b"JSON"
        gltf=json.loads(stream.read(size))
    triangles=[]
    accessors=gltf["accessors"]
    for gmesh in gltf["meshes"]:
        indices=[accessors[p["indices"]]["count"] for p in gmesh["primitives"]]
        assert all(count % 3 == 0 for count in indices),gmesh
        triangles.append(sum(indices)//3)
    assert len(triangles)==sum(c["meshes"] for c in stats.values())
    assert all(0<n<9300 for n in triangles)
    assert all("bufferView" in image for image in gltf.get("images",[]))
    return {"meshes":len(triangles),"triangles":sum(triangles),"max_triangles":max(triangles),
            "embedded_images":len(gltf.get("images",[])),"bytes":length,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"collections":stats}


def review_camera(lights, name, view):
    eye,target,lens=view
    camera=bpy.data.cameras.new(name)
    camera.lens=lens
    obj=bpy.data.objects.new(name,camera)
    lights.objects.link(obj)
    obj.location=Vector(eye)*STUD
    obj.rotation_euler=(Vector(target)*STUD-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj


def render_views(scene,cameras,output):
    scene.cycles.samples=10 if QUICK else 20
    scene.cycles.use_denoising=True
    scene.render.resolution_x=780 if QUICK else 1260
    scene.render.resolution_y=490 if QUICK else 780
    scene.render.resolution_percentage=100
    for key,cam in cameras.items():
        if key=="second_floor":
            for item in bpy.data.collections["V13 Corridor details"].objects:
                if item.name.startswith("V13 Interior front sash"):
                    item.hide_render=True
            for item in bpy.data.collections["Joined upper decks"].objects:
                if item.name.startswith("Plank finish toward attic eave"):
                    item.hide_render=True
            for group in scene.collection.children:
                if group.name.startswith("III ") or group.name in (
                    "II Ceiling","II Exterior shell","Main roof eave joinery",
                    "Garage, rear and side roofs","Facade and wall junctions",
                ):
                    group.hide_render=True
        scene.camera=cam
        scene.render.filepath=str(output/f"{NAME}_{key}.png")
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene=bpy.context.scene
    house_name="II Front rooms and winding passage"
    group_names=("V13 Passage walls","V13 Bathroom","V13 Guest room","V13 Linen room","V13 Corridor details")
    wing=collection(scene.collection,house_name)
    groups=tuple(collection(wing,name) for name in group_names)
    lights=bpy.data.collections["Lighting and cameras"]
    materials={key:bpy.data.materials[name] for key,name in {
        "plaster":"Foyer warm ivory paint","blue":"Blue bedroom walls","oak":"Oiled caramel oak",
        "brass":"Aged brass","dark":"Ground dark shellac oak","cotton":"II linen bedding",
        "quilt":"II sage quilt linen","tile":"Cream and sage checker","shade":"Warm lamp linen",
        "rug":"II long red side gallery runner","glass":"II deep blue rear window glass",
    }.items()}
    for key,name,rgb,rough,emission in (
        ("green","V13 Guest muted green",(.225,.259,.155),.70,0),
        ("linen","V13 Linen warm putty",(.60,.545,.435),.72,0),
        ("wainscot","V13 Almond painted panel",(.60,.49,.355),.58,0),
        ("trim","V13 Ivory millwork",(.77,.67,.51),.50,0),
        ("porcelain","V13 Glazed warm porcelain",(.87,.83,.722),.22,0),
        ("silver","V13 Brushed silver trim",(.52,.54,.55),.26,0),
    ):
        materials[key]=color(name,rgb,rough,emission)
    for row in WALLS:
        partition(groups[0],*row,materials)
    room_details((*groups[1:4],groups[4]),lights,materials)
    interior_window_trim(groups[4],materials)
    rims=recess_rim_caps(bpy.data.collections["II Deck"],
                         ("Deep gallery rim joist","Profiled stair-side gallery rim"),FLOOR)
    assert rims
    checks=verify(scene)
    checks["recessed_section_rim_caps"]=rims
    print("V13 CHECKS",json.dumps(checks),flush=True)
    cameras={key:review_camera(lights,"V13 "+key.replace("_"," "),view) for key,view in VIEWS.items()}
    scene.name="Left Alone V13 | Furnished second-floor passage"
    output=Path("/tmp/left-alone-v13-review") if QUICK else HERE.parent/"exports"
    output.mkdir(parents=True,exist_ok=True)
    scene.camera=cameras["02_guest_turn"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D" and area.spaces.active.region_3d is not None:
                area.spaces.active.region_3d.view_perspective="CAMERA"
    bpy.context.preferences.filepaths.save_version=0
    path=(output if QUICK else HERE)/(NAME+".blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    if not QUICK:
        report={"source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"checks":checks,
                "floor_studs":FLOOR,"ceiling_studs":CEILING,"walls":WALLS,
                "geometry":save_export(scene,output/(NAME+".glb"),group_names)}
        (output/(NAME+"_report.json")).write_text(json.dumps(report,indent=2)+"\n")
    render_views(scene,cameras,output)
