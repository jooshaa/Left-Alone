"""Mesh and GLB utilities shared by the editable Left Alone house builds."""

import math

import bpy
from mathutils import Matrix, Vector

STUD = .28

CUBE = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
        (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
FACES = [(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]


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


def slab(c,name,bounds,z,m,depth=.72,uv=None):
    x0,y0,x1,y1=bounds
    return box(c,name,((x0+x1)/2,(y0+y1)/2,z-depth/2),(x1-x0,y1-y0,depth),m,uv=uv)


def section(c,name,xyz0,xyz1,thick,m,edge=.025):
    a,b=Vector(xyz0),Vector(xyz1)
    obj=box(c,name,(0,0,0),(thick,thick,(b-a).length),m,edge)
    obj.location=(a+b)*.5*STUD
    obj.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
    return obj


def export_batches(scene, groups, path):
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    out=bpy.data.collections.new("Temporary glTF batches")
    scene.collection.children.link(out)
    report={}
    for c in groups:
        batches={}
        for obj in c.objects:
            if obj.type!="MESH":
                continue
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
    bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_apply=True)
    bpy.data.batch_remove(ids=list(out.objects))
    bpy.data.collections.remove(out)
    return report
