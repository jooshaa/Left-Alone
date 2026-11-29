"""Rebuild the Christmas house from the approved exploded cutaway."""
import json
import math
import random
import runpy
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
BLUEPRINT = HERE.parent / "docs/concepts/holiday_house_blueprint/geometry.json"
S = 0.28
REVIEW_LIGHTS = []

def point(x, y, z):
    return Vector((x*S,y*S,z*S))

def build(c):
    rng = random.Random(99)
    box, mesh, ball, material, light = [c[k] for k in ("box","mesh","ball","material","light")]
    shell, trim, ground, upper, attic, yard, decor = [
        c[k] for k in ("shell","joinery","ground","upper","attic","yard","decor")
    ]
    facade0, facade1, stage = [c[k] for k in ("exterior_ground","exterior_upper","stage")]
    # V2 is used as a library of primitive, UV and export helpers. Start the
    # reference build with empty model collections so its layout is independent.
    bpy.data.batch_remove(ids=[obj for group in (shell,trim,ground,upper,attic,yard,decor,facade0,facade1)
                               for obj in group.objects] +
                              [obj for obj in stage.objects if obj.type=='LIGHT'])
    blueprint = json.loads(BLUEPRINT.read_text())
    outline = blueprint["principal_floor_footprint_xy"]
    brick, ivory, iron, snow, oak, pine, stone, limestone, brass = [
        c[k] for k in ("brick","cream","black","snow","wood","pine","stone","stone_light","gold")
    ]
    greens, bulb = c["green"], c["bulb"]
    plaster = material("Ivory lime plaster",(.52,.38,.25))
    blue = material("Blue bedroom walls",(.097,.16,.255))
    sage = material("Sage bedroom walls",(.137,.196,.13))
    ochre = material("Golden playroom walls",(.37,.229,.117))
    library = material("Library walnut wall",(.23,.136,.081))
    green = material("Kitchen paneled sage",(.126,.178,.107))
    red = material("Christmas fabric",(.315,.046,.039))
    cream = material("Warm lamp linen",(.77,.61,.39))
    dark = material("Fireplace deep charcoal",(.034,.022,.019))
    slate = material("Cold slate shingles",(.049,.073,.111))
    asphalt = material("Winter residential asphalt",(.042,.051,.062),.88)
    ice = material("Snow swept pavement",(.31,.40,.49),.86)
    box_colors = [red,blue,green,cream,pine]
    glass = material("Cool clear window glass",(.48,.66,.83),.2)
    glass.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value=.112
    glass.diffuse_color=(.48,.66,.83,.112)

    # Small packed material tiles carry scale and pattern into the GLB.
    surface_map=runpy.run_path(str(HERE/"build_holiday_house_v3.py"))["surface_map"]
    y, x = np.mgrid[:256,:256]
    noise=np.random.default_rng(5).uniform(.88,1.12,(256,256))
    def texture(name,rgb,other,pattern,repeat):
        value=material(name,rgb)
        image=bpy.data.images.new(name+" albedo",256,256)
        image.colorspace_settings.name='sRGB'
        colors=np.where(pattern[:,:,None],other,rgb)*noise[:,:,None]
        image.pixels.foreach_set(np.dstack((np.clip(colors,0,1),np.ones((256,256)))).astype("float32").ravel())
        image.update()
        image.pack()
        node=value.node_tree.nodes.new("ShaderNodeTexImage")
        node.image=image
        value.node_tree.links.new(node.outputs["Color"],value.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
        value["house_detail_uv"]=True
        return value,repeat

    boards=texture("Old honey oak planks",(.53,.32,.18),(.205,.12,.066),
        (y%32<2)|((x+(y//32%2)*128)%256<1),(3.6,1.15))
    tiles=texture("Cream and sage checker",(.68,.64,.51),(.27,.34,.23),
        ((x//64+y//64)%2)==0,(1.34,1.34))
    plaid=texture("Deep garnet tartan",(.42,.075,.071),(.62,.23,.135),
        (x%64<9)|(y%64<9),(.66,.66))
    blue_plaid=texture("Blue and linen check",(.16,.27,.44),(.40,.53,.65),
        ((x//32+y//32)%2)==0,(.95,.95))
    carpet=texture("Crimson rug lattice",(.30,.061,.055),(.53,.28,.115),
        (abs((x+y)%64-32)<3)|(abs((x-y)%64-32)<3),(.47,.47))
    shingle=texture("Hand-laid slate courses",(.26,.33,.44),(.12,.18,.26),
        (y%32<2)|((x+(y//32%2)*16)%32<2),(2.4,1.52))

    def block(group,name,xyz,size,mat,bevel=0,angle=0):
        sampled = isinstance(mat,tuple)
        obj=box(group,name,point(*xyz),point(*size),mat[0] if sampled else mat,angle,bevel*S)
        if bevel and (bevel < .075 or min(size) < .32):
            obj.modifiers["Edge radius"].segments=1
        if sampled:
            surface_map(obj,mat[1])
        return obj

    def shape(group,name,vertices,faces,mat):
        obj=mesh(group,name,[point(*v) for v in vertices],faces,mat[0] if isinstance(mat,tuple) else mat)
        if isinstance(mat,tuple):
            surface_map(obj,mat[1])
        return obj

    def orb(group,name,xyz,r,mat,scale=(1,1,1),segments=8):
        return ball(group,name,point(*xyz),r*S,mat,scale,segments=segments)

    def lamp(group,name,xyz,power,color=(1,.72,.46),size=1.6):
        obj=light(name,point(*xyz),power,color,size*S)
        REVIEW_LIGHTS.append((obj,group))
        return obj

    def band(group,name,bounds,z,depth,mat):
        x0,y0,x1,y1=bounds
        obj=block(group,name,((x0+x1)/2,(y0+y1)/2,z-depth/2),
                  (x1-x0,y1-y0,depth),mat)
        if isinstance(mat,tuple):
            data=obj.data
            for face in data.polygons:
                axes=[i for i in range(3) if i!=max(range(3),key=lambda j:abs(face.normal[j]))]
                for index in face.loop_indices:
                    co=data.vertices[data.loops[index].vertex_index].co+obj.location
                    data.uv_layers.active.data[index].uv=tuple(co[i]/period for i,period in zip(axes,mat[1]))
        return obj

    def floor_regions(group,name,rects,z):
        for bounds in rects:
            band(group,name,bounds,z,1.0,boards)

    def slab_with_voids(group,name,base,holes,z):
        x0,y0,x1,y1=base
        xs=sorted({x0,x1}|{x for a,b,u,v in holes for x in (a,u)})
        ys=sorted({y0,y1}|{y for a,b,u,v in holes for y in (b,v)})
        for a,b in zip(xs,xs[1:]):
            for p,q in zip(ys,ys[1:]):
                x,y=(a+b)/2,(p+q)/2
                if not any(lo<x<hi and first<y<last for lo,first,hi,last in holes):
                    band(group,name,(a,p,b,q),z,1.0,boards)

    # Floor and wall pieces get actual openings, with single surfaces for glass.
    # Room wall spans leave the opposing partitions an open thickness at joints.
    def wall(group,name,a,b,z0,z1,mat,apertures=(),t=1):
        x,y=a
        ex,ey=b
        length=math.hypot(ex-x,ey-y)
        angle=math.atan2(ey-y,ex-x)
        def emit(u1,u2,lo,hi):
            if min(u2-u1,hi-lo)<.002:
                return
            mid=(u1+u2)/2
            block(group,name,(x+mid*math.cos(angle),y+mid*math.sin(angle),(lo+hi)/2),
                  (u2-u1,t,hi-lo),mat,angle=angle)
        cursor=0
        for u,w,low,high in sorted(apertures):
            assert u-w/2>=cursor-.001 and u+w/2<=length+.001,(name,u,w,length)
            emit(cursor,u-w/2,z0,z1)
            emit(u-w/2,u+w/2,z0,low)
            emit(u-w/2,u+w/2,high,z1)
            cursor=u+w/2
        emit(cursor,length,z0,z1)

    def sash(group,name,x,y,z,width,height,angle=0,shutters=False):
        ca,sa=math.cos(angle),math.sin(angle)
        def part(label,u,v,zz,size,m):
            return block(group,name+" "+label,(x+u*ca-v*sa,y+u*sa+v*ca,zz),size,m,.04,angle)
        v=-.015
        shape(group,name+" transparent pane",
              [(x+u*ca-v*sa,y+u*sa+v*ca,zz) for u,zz in
               [(-width/2,z),(width/2,z),(width/2,z+height),(-width/2,z+height)]],[(0,1,2,3)],glass)
        for side in (-1,1):
            part("jamb",side*(width/2+.09),-.12,z+height/2,(.22,.38,height+.22),ivory)
            if shutters:
                part("shutter",side*(width/2+.74),-.20,z+height/2,(1.12,.24,height+.06),iron)
        part("stone sill",0,-.21,z-.11,(width+.83,.67,.28),limestone)
        part("stone lintel",0,-.21,z+height+.12,(width+.60,.42,.30),limestone)
        positions=[-width/2,width/2]
        for frac in (-.167,.167):
            u=frac*width
            positions.extend((u-.047,u+.047))
            part("mullion",u,-.11,z+height/2,(.094,.13,height),ivory)
        positions.sort()
        for frac in (.33,.66):
            for lo,hi in zip(positions[::2],positions[1::2]):
                part("transom",(lo+hi)/2,-.11,z+height*frac,(hi-lo,.13,.094),ivory)

    def arch(group,a,b,base,top,width,wall_mat,prefix=""):
        # Use a closed curved loft, with plaster spandrels inset from the casing.
        x,y=a; ex,ey=b
        center=((x+ex)/2,(y+ey)/2)
        angle=math.atan2(ey-y,ex-x)
        clear_h=min(8.9,top-base-.35)
        rise=min(3.15,width*.255)
        spring=clear_h-rise
        count=20
        radius=width/2
        def profile(out):
            return [((radius+out)*math.cos(t),spring+(rise+out)*math.sin(t))
                    for t in [math.pi*(1-i/count) for i in range(count+1)]]
        inner=profile(0); outer=profile(.42)
        def section(name,pairs,d,mat):
            coords=[(center[0]+u*math.cos(angle)-v*math.sin(angle),
                     center[1]+u*math.sin(angle)+v*math.cos(angle),base+z)
                    for v in (-d/2,d/2) for u,z in pairs]
            n=len(pairs)
            faces=[(0,n,n+1,1),(n-2,n-1,2*n-1,2*n-2)]
            for i in range(0,n-2,2):
                faces.extend([(i,i+1,i+3,i+2),(n+i,n+i+2,n+i+3,n+i+1),
                              (i,n+i,n+i+2,i+2),(i+1,i+3,n+i+3,n+i+1)])
            shape(group,prefix+name,coords,faces,mat)
        section("Arched plaster crown",[q for u,z in inner for q in ((u,z),(u,top-base))],.92,wall_mat)
        section("Curved limestone arch",[q for pair in zip(inner,outer) for q in pair],1.20,ivory)
        for side in (-1,1):
            u=side*(radius+.22)
            xx=center[0]+u*math.cos(angle); yy=center[1]+u*math.sin(angle)
            block(group,prefix+"Arch pilaster",(xx,yy,base+spring/2),(.43,1.18,spring),ivory,.05,angle)
            block(group,prefix+"Arch plinth",(xx,yy,base+.31),(.43,1.24,.62),limestone,.045,angle)
        block(group,prefix+"Arch keystone",(*center,base+clear_h+.27),(.63,1.29,.64),limestone,.042,angle)

    def partition(group,name,a,b,base,top,mat,gaps):
        x,y=a; ex,ey=b
        length=math.hypot(ex-x,ey-y)
        ux,uy=(ex-x)/length,(ey-y)/length
        wall(group,name,a,b,base,top,mat,[(u,w,base,top) for u,w in gaps])
        for u,w in gaps:
            along=lambda d:(x+d*ux,y+d*uy)
            arch(group,along(u-w/2),along(u+w/2),base,top,w,mat,name+" ")

    # Envelope is one footprint on both levels. The hall advances to Y=-60;
    # the side wings and garage end at -52 and -45, respectively.
    main=(-54,-52,54,54)
    extensions=[(-26,-60,26,-52),(-25,54,25,60)]
    floor_regions(ground,"Ground oak deck",[main]+extensions,.5)
    stair_voids=[(x-5.7,-44,x+5.7,-12) for x in (-17,17)]
    slab_with_voids(upper,"Gallery oak deck",main,stair_voids,14)
    floor_regions(upper,"Upper oak extension",extensions,14)
    loft=[(-38,-46,38,46)]
    attic_voids=[(x-5.1,-34,x+5.1,0) for x in (-30,30)]
    slab_with_voids(attic,"Attic plank deck",loft[0],attic_voids,27.5)
    for bounds in [(-54,-46,-38,46),(38,-46,54,46),(-54,-52,54,-46),
                   (-54,46,54,54),*extensions]:
        band(shell,"Upper finished ceiling",bounds,27.5,1.0,plaster)
    garage=blueprint["garage_wing_xy"]
    band(ground,"Workshop stone floor",garage,.5,1.0,stone)

    for story,base,top,group,responses in [
        (0,.50,13.96,facade0,ground),(1,14,28.5,facade1,upper)
    ]:
        for a,b in zip(outline,outline[1:]+outline[:1]):
            x,y=a; ex,ey=b
            length=math.hypot(ex-x,ey-y)
            ux,uy=(ex-x)/length,(ey-y)/length
            # East-west walls cover the full width of each end joint.
            # North-south walls meet their inner faces without sharing an
            # outward-facing area.
            if x==ex:
                a=(x,y+.5*uy);b=(ex,ey-.5*uy)
                y=a[1]; length-=1.0
            else:
                a=(x-.5*ux,y);b=(ex+.5*ux,ey)
                x=a[0];ex=b[0];length+=1.0
            openings=[]; windows=[]
            east=x==ex==54; west=x==ex==-54
            if y==ey and y in (-60,-52,54,60):
                if y<0:
                    candidates=blueprint["windows"]["front_grid_x"]
                    if y==-60 and story==0:
                        openings.append(((0-x)/ux,13.5,base,base+10.2))
                elif y==60:
                    candidates=(-16,13) if story==1 else (-19,19)
                    if story==0:
                        openings.append(((0-x)/ux,11,base,base+9.3))
                else:
                    candidates=(-42,42)
                for wx in candidates:
                    u=(wx-x)/ux
                    if 4.5<u<length-4.5 and not (story==0 and y==-60 and abs(wx)<1):
                        windows.append((u,5.6,base+3.0,base+9.4))
            elif east or west:
                if east and story==1:
                    openings.append(((1-y)/uy,10.5,base,base+10))
                if east and story==0:
                    openings.append(((17-y)/uy,10.5,base,base+10))
                if west and story==0:
                    openings.extend([((-27-y)/uy,11,base,base+9.25),
                                     ((29-y)/uy,10,base,base+9.4)])
                for wy in (-40,-17,28,44):
                    if west and story==0 and wy<0:
                        continue
                    u=(wy-y)/uy
                    if 4.2<u<length-4.2 and not any(abs(u-p)<(w+5.3)/2+.50 for p,w,_,_ in openings):
                        windows.append((u,5.3,base+3.0,base+9.0))
            upper_rear=story==1 and y>=54 and ey>=54
            prefix="Upper garden " if upper_rear else ""
            wall(group,prefix+"Masonry exterior",a,b,base,top,brick,openings+windows)
            for u,w,low,high in windows:
                xx=x+u*ux+.57*uy;yy=y+u*uy-.57*ux
                sash(group,prefix+"Exterior sash",xx,yy,low,w,high-low,math.atan2(uy,ux),y in (-60,-52))
            if upper_rear and y==ey:
                # Color the bedroom side of the rear wall while sharing the
                # masonry window openings. The lining overlaps within the wall.
                for lo,hi,mat in [(-54,-27,blue),(-27,0,sage),(0,27,ochre),(27,54,library)]:
                    start,end=max(lo,min(x,ex)+.02),min(hi,max(x,ex)-.02)
                    if end<=start:
                        continue
                    holes=[((x+u*ux)-start,w,low,high) for u,w,low,high in windows
                           if start<=x+u*ux-w/2 and x+u*ux+w/2<=end]
                    wall(group,"Upper garden room lining",(start,y-.52),(end,y-.52),
                         base,top,mat,holes,t=.24)
            if y==ey and y<0 and length>10:
                block(group,"Limestone belt",((x+ex)/2,y-.61,top-.31),
                      (length,.31,.61),limestone,.045)

    # Ground floor circulation follows the cutaway's foyer, flanking stairs,
    # left service room, right living room, and kitchen/dining across the rear.
    partition(ground,"Mudroom wall",(-28,-51.5),(-28,8),.5,13,plaster,[(19.5,10),(45.5,10)])
    partition(ground,"Living room wall",(28,-51.5),(28,8),.5,13,plaster,[(18.5,10),(44,10)])
    partition(ground,"Kitchen hall arcade",(-53.5,9),(53.5,9),.5,13,plaster,
              [(20.5,10),(53.5,16),(86.5,10)])
    wall(ground,"Kitchen and dining returns",(-9,9.5),(-9,32),.5,13,plaster)
    wall(ground,"Dining and hall returns",(9,9.5),(9,32),.5,13,plaster)
    # Four distinct rooms share one wide gallery, with shortcuts along each
    # of the three room dividers.
    partition(upper,"Four-room gallery wall",(-53.5,8),(53.5,8),14,27,plaster,
              [(13.5,10),(39.5,10),(67.5,10),(93.5,10)])
    for x,mat in [(-27,sage),(0,ochre),(27,library)]:
        partition(upper,"Connected bedroom wall",(x,8.5),(x,48),14,27,mat,[(17.5,10),(33.5,10)])
    for x,mat in [(-16,pine),(16,pine)]:
        partition(attic,"Attic storage partition",(x,-44),(x,43),27.5,35.5,mat,[(7.5,10),(68,10)])

    def rail(group,a,b,z,mat=oak,prefix=""):
        x,y=a; ex,ey=b
        length=math.hypot(ex-x,ey-y)
        angle=math.atan2(ey-y,ex-x)
        block(group,prefix+"Rail cap",((x+ex)/2,(y+ey)/2,z+3.45),(length,.31,.28),mat,.07,angle)
        count=max(2,int(length/1.36))
        for i in range(count+1):
            t=i/count
            thick=.42 if i in (0,count) else .16
            block(group,prefix+"Turned rail spindle",(x+(ex-x)*t,y+(ey-y)*t,z+1.69),
                  (thick,thick,3.38),mat,.055)
        for xx,yy in (a,b):
            orb(group,prefix+"Newel cap",(xx,yy,z+3.64),.33,mat)

    def stairs(group,name,x,y0,y1,z0,z1,width):
        run=y1-y0
        rise=z1-z0
        count=max(10,int(abs(rise)/.66))
        start=Vector((x,y0,z0)); finish=Vector((x,y1,z1))
        for i in range(count):
            y=y0+run*(i+.5)/count
            top=z0+rise*(i+1)/count
            block(group,name+" tread",(x,y,top-.38),(width,abs(run)/count,.76),oak,.055)
            block(group,name+" woven runner",(x,y,top+.026),(width*.56,abs(run)/count*.92,.050),carpet,.017)
        dx=width/2+.16
        for side in (-1,1):
            top=(start+finish)/2+Vector((side*dx,0,3.24))
            bar=block(group,name+" handrail",top,(.30,math.hypot(run,rise),.30),oak,.066)
            bar.rotation_euler.x=math.atan2(rise,run)
            for i in range(10):
                t=i/9
                pt=start.lerp(finish,t)+Vector((side*dx,0,1.56))
                block(group,name+" stair spindle",pt,(.22,.22,3.10),oak,.05)
        for side in (-1,1):
            pt=finish+Vector((side*dx,0,3.45))
            orb(group,name+" newel",pt,.27,oak)
    for x in (-17,17):
        stairs(ground,"Foyer stair",x,-44,-12,.5,14,10.2)
        rail(upper,(x-5.85,-43.8),(x-5.85,-12),14)
        rail(upper,(x+5.85,-43.8),(x+5.85,-12),14)
        rail(upper,(x-5.8,-44),(x+5.56,-44),14)
    for x in (-30,30):
        stairs(attic,"Loft stair",x,-34,0,14,27.5,10)
        rail(attic,(x-5.16,-33.8),(x-5.16,0),27.5)
        rail(attic,(x+5.16,-33.8),(x+5.16,0),27.5)
    band(upper,"Right garden balcony",(54,-9,69,9),14,.8,boards)
    rail(upper,(54,-9),(69,-9),14,ivory)
    rail(upper,(69,-8.9),(69,8.8),14,ivory)
    for y in (-8,7):
        block(ground,"Balcony support post",(67.7,y,6.7),(.85,.85,13.45),ivory,.12)
    stairs(upper,"Right outdoor garden stair",62.3,9,43,14,0,9.6)

    # Workshop wing: covered volume, separate lower roof and a full-height
    # arch connecting to the left side of the foyer.
    for a,b,holes in [
        ((-82,-44.5),(-82,-2.5),[(26,5,3.9,9)]),
        ((-82.5,-45),(-54.5,-45),[(13.9,19,.5,10.55)]),
        ((-82.5,-2),(-54.5,-2),[(13.5,8.8,.5,10)]),
    ]:
        wall(facade0,"Garage masonry",a,b,.5,13,brick,holes)
    block(facade0,"Paneled overhead garage door",(-68.6,-45.045,5.55),(18.9,.40,10),ivory,.13)
    for r in range(4):
        for i in range(6):
            xx=-68.6+(i-2.5)*2.97
            zz=1.75+2.47*r
            block(facade0,"Garage inset panel",(xx,-45.28,zz),(2.69,.13,2.05),
                  cream if r==3 else limestone,.12)
    arch(ground,(-54,-32.5),(-54,-21.5),.5,13,11,plaster)
    c["roof"]("Garage snow roof",-68*S,-23.5*S,28.8*S,44.2*S,13*S,6.5*S)

    # Continuous main roof has different front and rear eaves across the
    # stepped footprint. A three-window cross gable sits on the center axis.
    roof=blueprint["main_roof"]
    def pitch_z(y):
        end=roof["front_eave_y"] if y<roof["ridge_y"] else roof["back_eave_y"]
        return roof["eave_z"]+(roof["ridge_z"]-roof["eave_z"])*(1-abs(y-roof["ridge_y"])/abs(end-roof["ridge_y"]))
    def hip_z(x):
        return 29+(56-abs(x))*24/18

    def roof_z(y,x=0):
        return min(pitch_z(y),hip_z(x))

    def slice_patch(polygon,signed_distance):
        output=[]
        previous=polygon[-1]
        last=signed_distance(*previous)
        for xy in polygon:
            value=signed_distance(*xy)
            if (last<0)!=(value<0):
                t=last/(last-value)
                cross=(previous[0]+t*(xy[0]-previous[0]),previous[1]+t*(xy[1]-previous[1]))
                if not output or math.dist(output[-1],cross)>1e-5:
                    output.append(cross)
            if value>=0 and (not output or math.dist(output[-1],xy)>1e-5):
                output.append(xy)
            previous,last=xy,value
        if len(output)>1 and math.dist(output[0],output[-1])<1e-5:
            output.pop()
        return output

    left,right,ridge=roof["xmin"],roof["xmax"],roof["ridge_y"]
    dormers={True:(-62,-1),False:(61,1)}
    def dormer_z(x):
        return 44-15*abs(x)/17

    for front in (True,False):
        edge=roof["front_eave_y"] if front else roof["back_eave_y"]
        wing=roof["outer_front_eave_y"] if front else roof["outer_rear_eave_y"]
        dormer_y,direction=dormers[front]
        step=26 if front else 25
        for lo,hi,y0 in [(left,-step,wing),(-step,step,edge),(step,right,wing)]:
            split=[lo]+([0] if lo<0<hi else [])+[hi]
            for a,b in zip(split,split[1:]):
                patch=[(a,y0),(b,y0),(b,ridge),(a,ridge)]
                distance=lambda x,y:hip_z(x)-pitch_z(y)
                for field,side in [(lambda x,y:pitch_z(y),1),(lambda x,y:hip_z(x),-1)]:
                    polygon=slice_patch(patch,lambda x,y:side*distance(x,y))
                    if len(polygon)<3:
                        continue
                    behind=slice_patch(polygon,lambda x,y:(dormer_y-y)*direction)
                    outside=slice_patch(polygon,lambda x,y:(y-dormer_y)*direction)
                    panels=[]
                    if len(behind)>=3:
                        panels.append(slice_patch(behind,lambda x,y:field(x,y)-dormer_z(x)))
                    panels.append(outside)
                    for panel in panels:
                        if len(panel)>=3:
                            indices=tuple(range(len(panel)))
                            shape(shell,"Hipped weathered slate roof",[(x,y,field(x,y)) for x,y in panel],
                                  [indices if front else indices[::-1]],shingle)
            hip_break=56-(pitch_z(y0)-29)*18/24
            cornice_edges=sorted({lo,hi}|{x for x in (-hip_break,hip_break) if lo<x<hi})
            for x0,x1 in zip(cornice_edges,cornice_edges[1:]):
                z0,z1=roof_z(y0,x0)-.28,roof_z(y0,x1)-.28
                crown=block(shell,"Roof cornice",((x0+x1)/2,y0,(z0+z1)/2),
                            (math.hypot(x1-x0,z1-z0),.24,.42),ivory,.025)
                crown.rotation_euler.y=-math.atan2(z1-z0,x1-x0)
            # Undulating eave snow is separated from the roof geometry.
            near=[];far=[]
            for i in range(13):
                xx=lo+(hi-lo)*i/12
                near.append((xx,y0,roof_z(y0,xx)+.19))
                yy=y0+(-1 if not front else 1)*(1.2+rng.random()*1.65)
                far.append((xx,yy,roof_z(yy,xx)+.24))
            shape(decor,"Roof crest snow",near+far,
                  [(i,i+1,14+i,13+i) for i in range(12)],snow)
    for side in (-1,1):
        xx=side*54
        # End gables plus the short eave strips on the square shoulders.
        vertices=[(xx,-52,28.5),(xx,-52,roof_z(-52,xx)),(xx,1,roof_z(1,xx)),
                  (xx,54,roof_z(54,xx)),(xx,54,28.5)]
        shape(shell,"Brick side gable",vertices,[(0,1,2,3,4) if side<0 else (4,3,2,1,0)],brick)
        for yy,s in [(-52,26),(54,25)]:
            x0,x1=sorted((side*54,side*s))
            breaks=sorted({x0,x1}|{v for v in (side*(56-(pitch_z(yy)-29)*18/24),) if x0<v<x1})
            for v,w in zip(breaks,breaks[1:]):
                shape(shell,"Brick wall to stepped eave",
                      [(v,yy,28.5),(w,yy,28.5),(w,yy,roof_z(yy,w)),(v,yy,roof_z(yy,v))],
                      [(0,1,2,3) if yy<0 else (3,2,1,0)],brick)
    for yy,half in [(-60,26),(60,25)]:
        block(shell,"Brick center to eave",(0,yy,(28.5+roof_z(yy))/2),
              (half*2,.89,roof_z(yy)-28.5),brick)
    for y0,y1,x in [(-60,-52,26),(54,60,25)]:
        for sign in (-1,1):
            xx=x*sign
            shape(shell,"Brick stepped roof return",
                  [(xx,y0,28.5),(xx,y1,28.5),(xx,y1,roof_z(y1)),(xx,y0,roof_z(y0))],
                  [(0,1,2,3) if sign>0 else (3,2,1,0)],brick)
    # The real gable walls have glazed openings, and the slopes end at the
    # intersection with the main hip. Neither roof carries a hidden face
    # across the dormer interior.
    wx=(-6.0,0,6.0)
    boundaries=[-17]+[q for p in wx for q in (p-2.25,p+2.25)]+[17]
    for gy,direction in dormers.values():
        prefix="Street dormer " if direction<0 else "Garden dormer "
        for i,(a,b) in enumerate(zip(boundaries,boundaries[1:])):
            p=[a]+([0] if a<0<b else [])+[b]
            top=[(x,gy,dormer_z(x)) for x in reversed(p)]
            bottom=36.2 if i%2 else 29
            polygon=list(dict.fromkeys([(a,gy,bottom),(b,gy,bottom)]+top))
            shape(shell,prefix+"weatherboard",polygon,[tuple(range(len(polygon)))],pine)
            if i%2:
                shape(shell,prefix+"apron",[(a,gy,29),(b,gy,29),(b,gy,30.7),(a,gy,30.7)],
                      [(0,1,2,3)],pine)
        for x in wx:
            sash(shell,prefix+"triple sash",x,gy+direction*.15,30.7,4.50,5.5,
                 0 if direction<0 else math.pi)
        for side in (-1,1):
            rake_y=gy+direction*.56
            patch=[(0,rake_y),(17*side,rake_y),(17*side,ridge),(0,ridge)]
            seam=slice_patch(patch,lambda x,y:dormer_z(x)-pitch_z(y))
            slope=shape(shell,prefix+"slate",
                        [(x,y,dormer_z(x)+.025) for x,y in seam],
                        [tuple(range(len(seam)))],shingle)
            if slope.data.polygons[0].normal.z<0:
                slope.data.polygons[0].flip()
                surface_map(slope,shingle[1])
            block(shell,prefix+"rake trim",(side*8.5,rake_y,36.55),
                  (22.67,.32,.35),ivory,.07).rotation_euler.y=side*math.atan2(15,17)
        near,far=sorted((direction*46.17,gy-direction*.25))
        band(attic,prefix+"floor",(-13,near,13,far),29.55,.82,boards)
        for i in range(4):
            top=27.5+(29.55-27.5)*(i+1)/4
            block(attic,prefix+"access tread",(0,direction*(44.91+i*.51),top-.27),
                  (11,.515,.54),oak,.036)
        for x in (-11.45,11.45):
            rail(attic,(x,near+.02),(x,far-.02),29.55,prefix=prefix)
    for x,y in ((36,19),(-39,22)):
        block(shell,"Brick chimney",(x,y,46.5),(3.6,4.4,12.0),brick)
        block(shell,"Chimney stone cap",(x,y,52.65),(4.15,4.95,.47),limestone,.07)

    for x in (-7.45,7.45):
        block(facade0,"Entrance column",(x,-64.1,5.0),(.81,.83,8.5),ivory,.15)
        block(facade0,"Entrance column base",(x,-64.1,1.1),(1.48,1.45,.64),limestone,.06)
        for n in range(15):
            z=1.75+n*.478
            xx=x+.35*math.sin(n*1.3)
            orb(decor,"Portico evergreen",(xx,-64.68,z),.33,greens[n%3],(1,.56,1),segments=6)
            if n%2==0:
                orb(decor,"Portico warm light",(xx,-64.90,z),.12,bulb,segments=6)
    block(facade0,"Entrance entablature",(0,-62.4,9.48),(17.6,4.48,.75),ivory,.15)
    shape(facade0,"Entry pediment",[(-8.9,-64.8,9.83),(8.9,-64.8,9.83),(0,-64.8,13.0),
                                   (-8.9,-60,9.83),(8.9,-60,9.83),(0,-60,13.0)],
          [(0,1,2),(0,2,5,3),(2,1,4,5),(3,5,4)],ivory)
    for y,z,w in [(-66.95,.25,17.5),(-65.65,.47,16.7)]:
        block(facade0,"Stone entrance tread",(0,y,z/2),(w,1.25,z),limestone,.07)
    for x in (-5.8,5.8):
        sash(facade0,"Entrance sidelight",x,-60.58,1.4,1.45,7.6)
    for x in (-4.89,4.89):
        block(facade0,"Entrance oak jamb",(x,-60.55,4.85),(.42,.63,8.7),oak,.075)
    block(facade0,"Open paneled entry leaf",(-4.58,-57.58,4.85),(.27,4.62,8.65),pine,.10)
    for y in (-58.79,-56.70):
        for z in (2.66,6.85):
            block(facade0,"Open entry leaf raised panel",(-4.41,y,z),(.12,1.83,3.52),oak,.09)
    for i in range(24):
        t=math.tau*i/24
        orb(decor,"Wreath evergreen",(1.55*math.cos(t),-65.0,8.75+1.48*math.sin(t)),.37,
            greens[i%3],(1,.57,1),segments=6)
    orb(decor,"Red wreath bow",(0,-65.3,7.36),.43,red,(1.5,.51,.65),segments=8)

    # Furnish all the outlined spaces with route clearance at floor level.
    def rug(group,label,x,y,z,w,d,spec=carpet):
        band(group,label,(x-w/2,y-d/2,x+w/2,y+d/2),z+.045,.04,spec)
        edges=[(x-w/2+.33,y,.075,d-.5),(x+w/2-.33,y,.075,d-.5),
               (x,y-d/2+.33,w-.65,.075),(x,y+d/2-.33,w-.65,.075)]
        for cx,cy,sx,sy in edges:
            block(group,label+" woven gold border",(cx,cy,z+.057),(sx,sy,.023),brass)

    def table(group,label,x,y,z,w,d,h,mat=oak):
        block(group,label+" apron",(x,y,z+h-.41),(w-.22,d-.22,.53),mat,.11)
        block(group,label+" top",(x,y,z+h),(w,d,.28),mat,.19)
        for a in (-1,1):
            for b in (-1,1):
                block(group,label+" turned leg",(x+a*(w/2-.38),y+b*(d/2-.38),z+(h-.55)/2),
                      (.34,.34,h-.57),mat,.08)

    def chair(group,x,y,z,rotation=0):
        ca,sa=math.cos(rotation),math.sin(rotation)
        def local(a,b,h): return x+a*ca-b*sa,y+a*sa+b*ca,z+h
        block(group,"Upholstered dining chair",local(0,0,1.85),(1.75,1.65,.26),red,.14,rotation)
        for a in (-.61,.61):
            for b in (-.58,.58):
                block(group,"Dining chair leg",local(a,b,.86),(.18,.18,1.72),oak,.043,rotation)
            block(group,"Dining chair finial",local(a,.71,2.75),(.13,.17,1.97),oak,.065,rotation)
        for h in (2.45,3.15):
            block(group,"Curved top chair slat",local(0,.73,h),(1.45,.16,.29),oak,.12,rotation)

    def cabinet(group,label,x,y,z,w,d,h,mat,angle=0,doors=2):
        ca,sa=math.cos(angle),math.sin(angle)
        def local(a,b,zz):return x+a*ca-b*sa,y+a*sa+b*ca,z+zz
        block(group,label+" carcass",local(0,0,h/2),(w,d,h),mat,.12,angle)
        block(group,label+" rim",local(0,0,h+.13),(w+.22,d+.18,.26),oak,.08,angle)
        for i in range(doors):
            q=(i+.5)*w/doors-w/2
            block(group,label+" raised oak panel",local(q,-d/2-.07,h*.50),
                  (w/doors*.85,.14,h*.72),mat,.14,angle)
            orb(group,label+" brass knob",local(q+w/doors*.27,-d/2-.27,h*.56),.105,brass,segments=6)

    def bookshelf(group,label,x,y,z,w,h,angle=0,open_back=False,boxes=False):
        ca,sa=math.cos(angle),math.sin(angle)
        def local(a,b,zz):return x+a*ca-b*sa,y+a*sa+b*ca,z+zz
        for side in (-1,1):
            block(group,label+" side",local(side*(w/2-.13),0,h/2),(.26,1.36,h),oak,.08,angle)
        if not open_back:
            block(group,label+" back",local(0,.62,h/2),(w-.52,.12,h),pine,.03,angle)
        for i in range(5):
            height=.23+i*(h-.28)/4
            block(group,label+" shelf",local(0,0,height),(w-.52,1.36,.17),oak,.07,angle)
            if i==4:
                continue
            count=max(5,int(w/.31)) if not boxes else max(3,int(w/1.15))
            for j in range(count):
                if rng.random()<(.22 if boxes else .14):
                    continue
                u=(j+.50)*(w-.56)/count-(w-.56)/2
                ht=rng.uniform(.58,1.27) if not boxes else rng.uniform(.65,1.0)
                width=(w-.56)/count*rng.uniform(.65,.94)
                block(group,label+(" labelled carton" if boxes else " clothbound book"),
                      local(u,-.09,height+.085+ht/2),(width,.92,ht),
                      rng.choice(box_colors),.024,angle)
                if boxes:
                    block(group,"Paper storage label",local(u,-.575,height+.3),
                          (width*.47,.035,.23),cream,.013,angle)

    def sofa(group,x,y,z,w,angle=0):
        ca,sa=math.cos(angle),math.sin(angle)
        def local(a,b,h):return x+a*ca-b*sa,y+a*sa+b*ca,z+h
        block(group,"Settee shaped base",local(0,0,.78),(w,3.05,1.15),oak,.20,angle)
        block(group,"Tartan settee back",local(0,1.12,2.55),(w,.82,2.25),plaid,.37,angle)
        for side in (-1,1):
            block(group,"Rounded upholstery arm",local(side*(w/2-.41),0,2.04),(.82,3.18,1.22),plaid,.27,angle)
        for i in range(3):
            xx=(i-1)*(w-1.45)/3
            block(group,"Separate cushion",local(xx,-.20,1.62),((w-1.58)/3,2.20,.74),plaid,.26,angle)
        for side in (-1,1):
            block(group,"Contrast throw pillow",local(side*(w/2-1.32),.60,2.62),
                  (.98,.63,1.17),cream,.20,angle).rotation_euler.y=side*.26

    def bed(group,x,y,z,cloth):
        block(group,"Turned bed oak frame",(x,y,z+.85),(7.6,8.25,1.48),oak,.22)
        block(group,"Tall rounded headboard",(x,y+3.98,z+2.35),(7.43,.43,3.75),oak,.19)
        block(group,"Linen mattress",(x,y,z+1.71),(7.2,7.78,.80),cream,.23)
        block(group,"Folded bedroom quilt",(x,y-1.15,z+2.21),(7.18,5.60,.34),cloth,.11)
        for dx in (-1.61,1.61):
            block(group,"Bed pillow",(x+dx,y+2.69,z+2.27),(2.57,1.67,.57),cream,.20)
        for dx in (-3.45,3.45):
            for dy in (-3.68,3.68):
                block(group,"Wooden bed post",(x+dx,y+dy,z+1.21),(.38,.38,2.42),oak,.095)

    def light_shade(group,name,x,y,z,power,static=False):
        block(group,name+" brass stem",(x,y,z-.48),(.12,.12,.92),brass,.02)
        lower=[]; upper_ring=[]
        for i in range(12):
            a=i*math.tau/12
            lower.append((x+.55*math.cos(a),y+.55*math.sin(a),z-.20))
            upper_ring.append((x+.34*math.cos(a),y+.34*math.sin(a),z+.37))
        shape(group,name+" pleated shade",lower+upper_ring,
              [(i,(i+1)%12,((i+1)%12)+12,i+12) for i in range(12)],cream)
        orb(group,name+" glass bulb",(x,y,z-.16),.24,bulb,segments=8)
        lamp(group,name+" warm light",(x,y,z-.32),power,size=1.05)

    def chandelier(group,label,x,y,z,power):
        block(group,label+" ceiling rod",(x,y,z+.83),(.12,.12,1.72),brass,.02)
        orb(group,label+" brass center",(x,y,z),.37,brass,segments=10)
        for i in range(5):
            a=i*math.tau/5
            xx=x+.83*math.cos(a);yy=y+.83*math.sin(a)
            bar=block(group,label+" chandelier arm",((xx+x)/2,(yy+y)/2,z),(.83,.11,.11),brass,.033,a)
            orb(group,label+" opal cup",(xx,yy,z+.05),.34,bulb,(1,1,.62),segments=7)
        lamp(group,label+" warm bounce",(x,y,z-.32),power,size=3.0)

    def parcels(group,label,x,y,z,count):
        for i in range(count):
            w=rng.uniform(.66,1.33);h=rng.uniform(.52,1.02)
            xx=x+i*1.41
            yy=y+rng.uniform(-.20,.20)
            block(group,label,(xx,yy,z+h/2),(w,w*.88,h),rng.choice(box_colors),.055)
            block(group,label+" flat ribbon",(xx,yy,z+h+.016),(.12,w*.85,.031),ivory)

    # Red rugs define the foyer and lounge, with main running strips left open.
    rug(ground,"Foyer oriental rug",0,-40,.5,19.2,23)
    table(ground,"Foyer round-table base",0,-33,.5,3.8,3.8,2.35)
    orb(ground,"Foyer floral urn",(0,-33,3.14),.41,red,(1,1,1.6))
    for i in range(8):
        a=i*math.tau/8
        orb(ground,"Foyer poinsettia",(math.cos(a)*.52,-33+math.sin(a)*.52,3.68),
            .28,red,(1.2,1.2,.58))
    for x in (-23.2,23.2):
        cabinet(ground,"Foyer console",x,-27,.5,3.5,1.62,2.30,oak)
        light_shade(ground,"Console lamp",x,-27,4.10,33)
    chandelier(ground,"Foyer crown",0,-34,10.5,410)
    cabinet(ground,"Boot room bench",-38,-23,.5,10,2.2,1.60,pine,doors=4)
    block(ground,"Boot room hook rack",(-38,-21.5,5.42),(10,.38,.69),oak,.14)
    for i in range(4):
        xx=-41.6+2.4*i
        block(ground,"Coat hanging on hook",(xx,-21.8,4.25),(1.17,.48,2.5),box_colors[i],.19)
        orb(ground,"Boot room brass hook",(xx,-21.83,5.51),.13,brass,segments=6)
    rug(ground,"Boot room runner",-40,-41,.5,10.2,11.2)
    table(ground,"Garage woodworking bench",-76,-17,.5,3.1,14,2.88,pine)
    bookshelf(ground,"Garage tool storage",-76,-6,.5,7,7,boxes=True)
    block(ground,"Tool pegboard",(-80.2,-21,5.7),(.34,10.5,4.1),pine,.09)
    for i in range(8):
        # Board detail stays part of the visual set.
        block(ground,"Workshop hand tool silhouette",(-79.96,-25.4+i*1.23,5.55),
              (.10,.23,1.71),iron,.041).rotation_euler.x=rng.uniform(-.16,.15)
    light_shade(ground,"Workshop hanging shade",-68,-18,10.5,205)
    rug(ground,"Living room red woven carpet",42,-33,.5,18.5,20)
    sofa(ground,41.7,-38,.5,10.2)
    table(ground,"Pine coffee table",42.0,-33.65,.5,5.3,3.3,1.85)
    table(ground,"Living end table",48,-38,.5,2.35,2.11,1.88)
    light_shade(ground,"Living linen lamp",48,-38,3.46,45)
    bookshelf(ground,"Freestanding living room cover",43,-13.2,.5,9,7.15,open_back=True)
    bookshelf(ground,"Wall bookcase",51.35,-12.8,.5,8.4,8.3,angle=-math.pi/2)
    block(ground,"Fireplace chimney breast",(52.29,-31.7,5.3),(1.25,8.25,9.6),brick)
    block(ground,"Fireplace dark firebox",(51.61,-31.7,2.59),(.092,4.29,3.6),dark,.15)
    for y in (-34.26,-29.14):
        block(ground,"Fireplace stone jamb",(51.47,y,2.96),(.68,1.17,4.4),limestone,.13)
    block(ground,"Mantel turned stone ledge",(51.26,-31.7,5.30),(1.62,8.4,.44),limestone,.16)
    for i in range(5):
        y=-34.15+i*1.22
        block(ground,"Holiday stocking",(50.49,y,4.57),(.28,.58,1.28),red,.13)
        orb(ground,"Mantel evergreen sprig",(50.76,y,5.63),.43,greens[i%3],(.83,1.55,.57),segments=7)
    for i in range(3):
        y=-32.54+i*.78
        block(ground,"Hearth split log",(51.47,y,1.03),(.38,.91,.29),pine,.10)
        orb(ground,"Hearth amber flame",(51.30,y,1.55),.34,bulb,(.40,.61,1.42),segments=6)
    lamp(ground,"Fireplace flicker",(50.1,-31.7,2.2),78,(1,.34,.14),1.25)
    parcels(ground,"Living room wrapped gifts",44,-21,.5,4)
    chandelier(ground,"Living room globe light",42,-31,10.5,247)

    band(ground,"Checker kitchen floor",(-48,17,-13,51),.545,.045,tiles)
    for i in range(7):
        cabinet(ground,"Sage kitchen base",-46+i*4.25,50,.5,4.19,2.55,3.15,green,doors=1)
    cabinet(ground,"Sage kitchen island",-30,33,.5,8.6,4.6,3.45,green,doors=3)
    block(ground,"Cream island worktop",(-30,33,4.23),(9.22,5.12,.32),limestone,.15)
    for x in (-33,-30,-27):
        chair(ground,x,29,.5,0)
    bookshelf(ground,"Pantry open shelves",-47.1,38,.5,9.1,7.8,angle=math.pi/2,boxes=True)
    for i in range(4):
        orb(ground,"Bowl fruit",(-29.7+.35*(i%2),32.78+.28*(i//2),4.54),.29,red,segments=7)
    light_shade(ground,"Kitchen island pendant",-31,33,10.6,215)
    rug(ground,"Dining carpet",30,36,.5,17.5,21.0)
    table(ground,"Dining oak dining table",30,36,.5,11.5,5.75,3.14)
    for x in (26.4,30,33.6):
        for yy in (31.7,40.2):
            chair(ground,x,yy,.5,0 if yy>36 else math.pi)
    cabinet(ground,"Dining sideboard",30,49,.5,11.3,2.50,3.65,oak,doors=4)
    for i in range(5):
        orb(ground,"Sideboard dinner plate",(25.7+i*2.14,48.52,4.56),.52,cream,(1,.22,1),segments=9)
    chandelier(ground,"Dining pendant",30,36,10.38,320)
    for x,y in [(0,28),(0,50),(-40,-13),(39,2)]:
        lamp(ground,"Ground floor soft fill",(x,y,10.5),148,size=4.4)

    # Bedrooms, playroom and library form the ordered rear row.
    room_specs=[(-40,blue,blue_plaid),(-13.5,sage,green)]
    for x,wall_color,cloth in room_specs:
        rug(upper,"Bedroom carpet",x,25,14,16,19,blue_plaid if wall_color==blue else carpet)
        bed(upper,x,31,14,cloth)
        for side in (-1,1):
            xx=x+side*6.7
            cabinet(upper,"Bedside chest",xx,33.6,14,2.7,2.11,2.21,oak)
            light_shade(upper,"Bedroom shade",xx,33.6,17.65,49)
        cabinet(upper,"Bedroom wardrobe",x+6.3,15.3,14,4.4,1.9,6.9,oak)
        chandelier(upper,"Bedroom ceiling light",x,24,24.9,122)
    rug(upper,"Playroom patterned rug",13.6,25,14,16.7,19)
    bookshelf(upper,"Toy cubbies",15,44,14,13.2,5.36,boxes=True)
    table(upper,"Playroom miniature table",12.4,26,14,4.28,3.66,1.55,pine)
    for i in range(7):
        block(upper,"Painted wooden play blocks",(11.05+i*.43,26,15.9),
              (.37,.42,.40),box_colors[i%len(box_colors)],.046)
    orb(upper,"Cranberry beanbag",(20.77,22.6,15.20),1.43,red,(1.18,1,.78),segments=12)
    chandelier(upper,"Playroom light",13,29,24.5,168)
    rug(upper,"Library burgundy runner",40.4,25,14,16.6,20.5)
    bookshelf(upper,"Library tall back shelf",41.6,46,14,19,9.2)
    bookshelf(upper,"Library tall side shelf",52,31,14,13,9.2,angle=-math.pi/2)
    sofa(upper,41,31,14,5.7,angle=-math.pi/2)
    table(upper,"Library end table",45.5,26.8,14,2.65,2.65,1.96)
    light_shade(upper,"Library table lamp",45.5,26.8,17.55,55)
    chandelier(upper,"Library globe light",42,25,24.5,134)
    rug(upper,"Gallery long woven rug",0,-28,14,16.2,24)
    for x in (-8,8):
        table(upper,"Gallery console",x,-48,14,4.0,1.75,2.18)
        light_shade(upper,"Gallery console lamp",x,-48,17.75,36)
    for side in (-1,1):
        x=side*43
        rug(upper,"Gallery alcove rug",x,-25,14,12.2,14.0)
        sofa(upper,x,-27,14,7.6,angle=side*math.pi/2)
        table(upper,"Gallery end table",x,-21,14,2.6,2.3,2.06)
        light_shade(upper,"Gallery alcove lamp",x,-21,17.45,53)
        bookshelf(upper,"Open-backed gallery cover",x,-7.5,14,7.0,5.6,open_back=True)
    for x in (-38,0,38):
        chandelier(upper,"Gallery pendant",x,-22,24.63,163)

    # The loft is one wide under-roof level, with opposing storage passages.
    rug(attic,"Attic front runner",0,-27,27.5,22,11)
    rug(attic,"Hobby workroom rug",0,22,27.5,24,17)
    for x in (-29,29):
        bookshelf(attic,"Seasonal attic storage",x,28.3,27.5,12.8,8.05,boxes=True)
        bookshelf(attic,"Attic shelving along eaves",x,-34.,27.5,10.0,7.06,boxes=True)
        parcels(attic,"Attic holiday crates",x-4,15,27.5,5)
    table(attic,"Central hobby workshop table",0,19,27.5,15.4,5.8,3.17,pine)
    for i in range(9):
        x=-5.82+i*1.42
        block(attic,"Tabletop miniature painted house",(x,19,31.25),(1.15,1.05,.93),box_colors[i%len(box_colors)],.07)
        yy=19
        shape(attic,"Miniature pitched roof",
              [(x-.64,yy-.61,31.69),(x+.64,yy-.61,31.69),(x,yy-.61,32.29),
               (x-.64,yy+.61,31.69),(x+.64,yy+.61,31.69),(x,yy+.61,32.29)],
              [(0,1,2),(0,2,5,3),(2,1,4,5),(3,5,4)],red)
    for x in (-4.8,4.8):
        chair(attic,x,14.7,27.5)
    bookshelf(attic,"Hobby workroom bookcase",7.8,36,27.5,7.2,6.3)
    for x in (-26,0,26):
        light_shade(attic,"Attic workbench warm lamp",x,15.8,38.7,173)
    for x in (-10,10):
        lamp(attic,"Attic front soft fill",(x,-19,35.2),86,size=3.6)
    # Roof-space timbers read clearly in the cutaway, below the roof pitches.
    for y in (-16,6,27):
        for x in (-35.5,35.5):
            block(attic,"Loft tapered post",(x,y,32.2),(.80,.82,9.40),oak,.10)
        block(attic,"Attic collar tie",(0,y,39.1),(72,.77,.94),oak,.09)

    # Snowy garden and street, with the driveway ending at the offset garage.
    band(yard,"Snow covered lot",(-142,-146,130,122),-.07,2.15,snow)
    band(yard,"Dark salted street",(-141,-138,129,-105),.05,.18,asphalt)
    band(yard,"Edge sidewalk",(-141,-104,129,-98),.14,.20,ice)
    band(yard,"Cleared entrance walk",(-6,-97,6,-67),.18,.22,stone)
    band(yard,"Left garage drive",(-79,-97,-57,-45.6),.15,.20,stone)
    band(yard,"Garden patio stone",(-52,62,-16,86),.14,.22,stone)
    band(yard,"Right illuminated side path",(57,-71,76,53),.145,.21,stone)
    band(yard,"Garden path behind middle",(-15,63,76,73),.148,.22,stone)
    for i in range(15):
        yy=-95+i*1.9
        for xx in (-4,-2,0,2,4):
            block(yard,"Entrance cobblestone",(xx,yy,.192),(1.89,1.77,.019),limestone if i%9==0 else stone,.009)
    for a,b in ((-121,-82),(-54,-8),(8,105)):
        y=-92
        for z in (1.35,3.18):
            block(yard,"Iron fence rail",((a+b)/2,y,z),(b-a,.15,.13),iron,.022)
        actual=int((b-a)/1.8)
        for i in range(1,actual):
            x=a+(b-a)*i/actual
            block(yard,"Fence picket",(x,y,2.16),(.15,.15,4.31),iron,.023)
            orb(yard,"Fence spear point",(x,y,4.38),.145,iron,(.60,.60,1.25),segments=6)
        for x in (a,b):
            block(yard,"Fence stone pillar",(x,y,2.20),(1.5,1.65,4.4),brick,.05)
            block(yard,"Fence pillar cap",(x,y,4.45),(2.05,2.0,.23),limestone,.045)
            if x in (-8,8):
                block(decor,"Warm pillar lantern",(x,y,5.04),(.69,.69,.84),bulb,.07)
                lamp(None,"Front fence lantern",(x,y,5.05),75,size=2.4)
    for x,y in [(-11,-72),(10,-75),(72,-31),(72,17),(72,52),(-22,68),(24,69),(-82,-49)]:
        block(yard,"Garden iron lantern base",(x,y,1.04),(.32,.32,2.0),iron,.075)
        block(decor,"Garden amber lamp",(x,y,2.18),(.55,.55,.62),bulb,.058)
        block(decor,"Garden wrought lantern cap",(x,y,2.57),(.79,.74,.18),iron,.047)
        lamp(None,"Garden path warm pool",(x,y,2.30),47,size=1.45)
    for x,y,h,festive in [(-20,-68,12,True),(25,-69,13,True),(-39,-59,8.8,True),
                           (40,-59,9.7,True),(47,-16,10.25,True),(-100,-54,21,False),
                           (-102,5,24,False),(-94,43,22,False),(-78,84,24,False),
                           (-25,97,22,False),(13,101,18,False),(80,86,20,False),
                           (94,62,23,False),(105,5,24,False),(102,-43,22,False),
                           (109,-80,23,False),(-127,-83,26,False)]:
        c["tree"](x*S,y*S,h*S,festive)
    bark=material("Winter tree bark",(.067,.045,.043))
    def winter_tree(x,y,h,seed):
        growth=random.Random(seed)
        def branch(start,end,radius,tip):
            # A tapered, low-sided stem with a flat cap, plus accumulated snow
            # along the upward-facing side of the larger boughs.
            a,b=Vector(start),Vector(end)
            direction=(b-a).normalized()
            u=direction.cross(Vector((0,1,0))).normalized()
            v=direction.cross(u)
            rings=[]
            for center,r in ((a,radius),(b,tip)):
                for i in range(6):
                    angle=i*math.tau/6
                    rings.append(tuple(center+r*(u*math.cos(angle)+v*math.sin(angle))))
            shape(yard,"Tapered winter bough",rings,[(5,4,3,2,1,0),(6,7,8,9,10,11)]+
                  [(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)],bark)
            if radius>.38 and direction.z<.9:
                mid=(a+b)/2+Vector((0,0,radius*.63))
                cap=orb(yard,"Bough snow cap",mid,(b-a).length*.48,snow,
                        (1,radius*.83/(b-a).length,radius*.47/(b-a).length),segments=8)
                cap.rotation_euler=direction.to_track_quat('X','Z').to_euler()
        root=(x,y,0)
        elbow=(x+.9,y+.5,h*.47)
        crown=(x-.9,y+1.1,h*.83)
        branch(root,elbow,1.7,1.18)
        branch(elbow,crown,1.18,.49)
        branch(crown,(x-2,y+2,h),.49,.09)
        for i in range(8):
            angle=i*2.39+growth.uniform(-.4,.4)
            t=.17+.075*i
            origin=Vector(elbow).lerp(Vector(crown),t)
            spread=(1-t)*h*.46
            tip=origin+Vector((math.cos(angle)*spread,math.sin(angle)*spread,8.0+4*t))
            branch(origin,tip,1-t,.22)
            for j in range(3):
                twig=origin.lerp(tip,.46+j*.16)
                th=angle+(-1)**j*.68
                end=twig+Vector((math.cos(th)*(5-j),math.sin(th)*(5-j),4.5))
                branch(twig,end,.30-j*.06,.055)
    for x,y,h,seed in [(-117,-28,41,17),(101,32,42,42),(-64,85,37,75),(55,92,41,18)]:
        winter_tree(x,y,h,seed)
    for i in range(27):
        x=-49+3.8*i
        if abs(x)<10:
            continue
        y=-56.4-rng.uniform(0,1.6)
        orb(decor,"Facade hedge evergreen",(x,y,.98),1.48,greens[i%3],(1.21,.77,.76),segments=8)
        orb(decor,"Hedge ash-white snow",(x+.12,y,.1+1.92),1.13,snow,(1.24,.78,.38),segments=8)
        if i%2==0:
            for j in range(3):
                orb(decor,"Hedge warm fairy light",(x+(j-1)*.61,y-1.12,1.25+.17*j),.11,bulb,segments=6)
    for i in range(37):
        x=-130+7.1*i
        for y in (-139,-106):
            orb(decor,"Plowed road edge snow",(x,y,.36),rng.uniform(.75,1.32),snow,(2.94,.76,.36),segments=8)
    table(yard,"Terrace table",-34,72,.14,8,4.5,3.14,pine)
    for x in (-36.9,-31.1):
        for y in (68.4,76):
            chair(yard,x,y,.14,0 if y>72 else math.pi)
    for x,y in [(-118,85),(107,74)]:
        block(yard,"Neighbor timber cottage",(x,y,5.7),(23,22,11.5),blue,.35)
        shape(yard,"Neighbor snow roof",
              [(x-12,y-12,11.45),(x+12,y-12,11.45),(x-12,y,17),(x+12,y,17),
               (x-12,y+12,11.45),(x+12,y+12,11.45)],[(0,1,3,2),(2,3,5,4)],snow)
        for dx in (-6,6):
            block(yard,"Neighbor warm window",(x+dx,y-11.12,7.55),(3.4,.19,4.1),c["glass"][1],.08)

    # Nearby camera-scale practical lights, and cold fill from the winter sky.
    for x,y,z,warmth in [(-73,-47,7,150),(-62,-47,7,150),(-9.8,-62,7.9,180),(9.8,-62,7.9,180),
                          (67.2,-8,16.7,110),(58,-9,16.5,102),(-31,56,6.0,95),(0,61,6.5,95)]:
        block(decor,"Wide carriage lantern lens",(x,y,z),(.63,.64,.95),bulb,.09)
        block(decor,"Carriage lamp dark cap",(x,y,z+.59),(.85,.85,.16),iron,.045)
        lamp(None,"Carriage light spill",(x,y-.31,z),warmth,size=2.3)
    for z in (7.8,21.8):
        for x,y in [(-44,-49),(-31,-49),(-13,-56),(0,-56),(13,-56),(31,-49),(44,-49)]:
            lamp(None,"Window room visible warm light",(x,y,z),105,size=2.5)
    lamp(None,"Central attic window bounce",(0,-52,36),168,size=4.0)
    for position,target,power,color,size in [
        ((-25,-36,32),(0,0,5),12500,(.35,.55,1),29),
        ((19,19,35),(0,0,6),13900,(.46,.62,1),32),
        ((-5,-26,12),(0,-12,3),1170,(1,.61,.31),14)
    ]:
        area=light("Evening area fill",position,power,color,size,'AREA')
        area.rotation_euler=(Vector(target)-area.location).to_track_quat('-Z','Y').to_euler()
    world=c["scene"].world
    world.node_tree.nodes["Background"].inputs[0].default_value=(.088,.138,.34,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=.39
    c["scene"].view_settings.look='AgX - Medium High Contrast'
    c["scene"].cycles.samples=18
    if "FINISH_GROUND_FLOOR" in globals():
        FINISH_GROUND_FLOOR(c, block=block, shape=shape, orb=orb, band=band, texture=texture,
                            lamp=lamp, cabinet=cabinet, light_shade=light_shade,
                            bookshelf=bookshelf)
    if "REFINE_GROUND_FLOOR" in globals():
        REFINE_GROUND_FLOOR(c, block=block, shape=shape, orb=orb, band=band, texture=texture,
                            lamp=lamp, cabinet=cabinet, light_shade=light_shade, bookshelf=bookshelf,
                            partition=partition, chair=chair, table=table)


def review(c):
    render,camera=c["render"],c["camera"]
    camera.data.lens=46
    render("hero",(26,-73,18),(-3.4,-2.2,6.2),100)
    camera.data.lens=31
    render("foyer",(0,-16.1,1.94),(-.31,-6.22,1.36),90)
    render("gallery",(12.4,-9.0,5.76),(1.6,4.6,5.26),90)
    camera.data.lens=48


def cutaway(c):
    """Render a staged separation of the same exported floor geometry."""
    render, camera, scene, light = (c[k] for k in ("render","camera","scene","light"))
    ground,upper,attic = (c[k] for k in ("ground","upper","attic"))
    shell, facade0, facade1 = (c[k] for k in ("shell","exterior_ground","exterior_upper"))
    offsets={ground:0.0, upper:13.8, attic:27.0}
    for obj in shell.objects:
        # Only the back dormer is visible in the attic section.
        obj.hide_render=not obj.name.startswith("Garden dormer")
        if not obj.hide_render:
            obj.location.z+=offsets[attic]
    for obj in facade1.objects:
        obj.hide_render=not obj.name.startswith("Upper garden")
        if not obj.hide_render:
            obj.location.z+=offsets[upper]
    for obj in c["decor"].objects:
        if "Roof crest snow" in obj.name or obj.name.startswith("Garage snow roof snow drift"):
            obj.hide_render=True
    for obj in upper.objects:
        if obj.name.startswith("Four-room gallery wall"):
            obj.hide_render=True
    for obj in ground.objects:
        if obj.name.startswith(("Kitchen hall arcade.", "Kitchen hall arcade Arched plaster crown")):
            obj.hide_render=True
    for obj in attic.objects:
        if obj.name.startswith("Street dormer"):
            obj.hide_render=True
    for group,offset in offsets.items():
        if offset:
            for obj in group.objects:
                obj.location.z+=offset
        height={ground:0,upper:3.92,attic:7.7}[group]
        for x in (-9,0,9):
            for y in (-7,6):
                light("Cutaway room detail fill",(x,y,height+offset+6.0),550,(1,.77,.51),4.0,'AREA')
    for obj,group in REVIEW_LIGHTS:
        if group in offsets:
            obj.location.z+=offsets[group]
    # The display section adds trim on the exposed cut line of the hip.
    roof_stage=c["stage"]
    z=offsets[attic]
    verts=[(-15.4,8.25,z+7.7),(-10.45,8.25,z+12.6),(-4.28,8.25,z+12.6),
           (0,8.25,z+14.15),(4.28,8.25,z+12.6),(10.45,8.25,z+12.6),(15.4,8.25,z+7.7)]
    slate=bpy.data.materials["Hand-laid slate courses"]
    for a,b in zip(verts,verts[1:]):
        a,b=Vector(a),Vector(b)
        frame=c["box"](roof_stage,"Exposed roof cross-section",(a+b)/2,
                      ((a-b).length,.68,.48),slate,bevel=.025)
        frame.rotation_euler.y=-math.atan2(b.z-a.z,b.x-a.x)
        c["box"](roof_stage,"Exposed oak roof trim",(a+b)/2-Vector((0,.37,.11)),
                 ((a-b).length,.14,.18),c["wood"],bevel=.022).rotation_euler.y=frame.rotation_euler.y
    # Expose the workshop and keep its left outline.
    for obj in facade0.objects:
        if obj.name.startswith("Garage masonry") and obj.location.x>-81*S and obj.location.y>-45*S+.011:
            obj.hide_render=True
    camera.data.type='ORTHO'
    camera.data.ortho_scale=58
    scene.render.resolution_x=1660
    scene.render.resolution_y=1500
    render("cutaway",(20,-118,69),(-2.9,0,20.0),100)


runpy.run_path(str(HERE/"build_holiday_house_v2.py"),init_globals={
    "OUTPUT_NAME":globals().get("OUTPUT_NAME","left_alone_holiday_house_v5"),
    "BUILD_ART":build,
    "RENDER_ART":globals().get("RENDER_ART",review),
    "RENDER_CUTAWAY":globals().get("RENDER_CUTAWAY",cutaway),
})
