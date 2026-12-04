"""Extend the existing V22 garden passage on the ground floor."""

from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import build_holiday_house_v13 as millwork
from build_holiday_house_v12 import GROUND_UNDERSIDE
from build_holiday_house_v13 import collection, find_route, geometry_bvh, review_camera
from build_holiday_house_v22_reference_floor import light
from holiday_house_geometry import STUD, box, ellipse

NAME = 'left_alone_holiday_house_v23_garden_hall'
SOURCE = HERE / 'left_alone_holiday_house_v22_reference_floor.blend'
DESTINATION = HERE / (NAME + '.blend')
OUTPUT = HERE.parent / 'exports'
FLOOR, FRONT, REAR = .5, 16.47, 56.50
WALL_X, WALL_THICKNESS, DOOR_HEIGHT = 8.65, .72, 8.65
DOORS = (('Kitchen', -1, 31.8, 40.25), ('Dining', 1, 39.55, 48.0))


def door_leaf(group, name, side, start, end, materials):
    # A panel attached to a hinge empty, open into the adjoining room.
    x, y = side*(WALL_X + WALL_THICKNESS/2 + .36), end-.13
    pivot = bpy.data.objects.new('V23 '+name+' door hinge', None)
    group.objects.link(pivot)
    pivot.location = (x*STUD, y*STUD, FLOOR*STUD)
    pivot.empty_display_size = .15*STUD
    width, height = end-start-.40, DOOR_HEIGHT-.18

    def part(label, point, size, material, edge=.042):
        item = box(group,'V23 '+name+' door '+label,point,size,materials[material],edge)
        item.parent=pivot
        return item

    part('timber leaf',(0,-width/2,height/2+.08),(.22,width,height),'oak')
    for face in (-1,1):
        for u in (-width*.27,-width*.73):
            for z,h in ((2.24,2.94),(6.02,3.53)):
                part('raised panel',(face*.145,u,z),(.094,width*.39,h),'dark')
                part('inset field',(face*.201,u,z),(.039,width*.31,h-.32),'oak',.017)
        knob=ellipse(group,'V23 '+name+' door brass knob',
                     (face*.28,-width+.66,3.83),(.123,.145,.147),materials['brass'],12)
        knob.parent=pivot
    for rise in (1.10,2.55,7.14):
        part('hinge knuckle',(0,-.11,rise),(.39,.13,.31),'brass',.023)
    pivot.rotation_euler.z=side*2.70
    return pivot


def fit_kitchen_tile():
    """Bring the existing tile edge to the kitchen jamb without stretching the grid."""
    slab=bpy.data.objects['Kitchen olive and cream diamond grid']
    keep=-WALL_X*STUD
    bm=bmesh.new()
    bm.from_mesh(slab.data)
    bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],
                         dist=.000001,plane_co=(keep,0,0),plane_no=(1,0,0),
                         clear_outer=True)
    rim=[edge for edge in bm.edges if edge.is_boundary and all(
        abs(v.co.x-keep)<.00001 for v in edge.verts)]
    assert len(rim)==4,len(rim)
    bmesh.ops.holes_fill(bm,edges=rim,sides=4)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(edge.is_manifold for edge in bm.edges)
    bm.to_mesh(slab.data)
    bm.free()


def move_hall_furnishings():
    # The existing pantry straddled the proposed west wall, so fit it between
    # the kitchen counter and the wall. Keep its jars, labels and shelf trim.
    room=bpy.data.collections['04 Kitchen']
    pantry=[]
    for obj in room.all_objects:
        if obj.type!='MESH':
            continue
        corners=[obj.matrix_world@Vector(v)/STUD for v in obj.bound_box]
        center=sum(corners,Vector())/len(corners)
        if -10.4<center.x<-5.93 and 51.62<center.y<53.42 and .5<center.z<10:
            pantry.append(obj)
    assert any('right tall open pantry' in obj.name for obj in pantry)
    assert any('glazed jar' in obj.name for obj in pantry)
    fit=(Matrix.Translation((-10.45*STUD,0,0))
         @ Matrix.Diagonal((.51,1,1,1))
         @ Matrix.Translation((8.15*STUD,0,0)))
    for obj in pantry:
        obj.matrix_world=fit@obj.matrix_world
    plant=[obj for obj in bpy.data.collections['05 Dining'].objects
           if obj.name.startswith('V8 Garden hall pot')]
    assert plant
    for obj in plant:
        obj.location.x+=12.5*STUD
    return pantry+plant


def build(assembly, cutaway):
    bpy.context.window.scene=assembly
    old_name='Rear passage short side return'
    old=[o for o in assembly.objects if o.name.startswith((old_name,'Fitted wall head - '+old_name))]
    assert len(old)==4,[o.name for o in old]
    bpy.data.batch_remove(ids=old)
    fit_kitchen_tile()
    moved=move_hall_furnishings()

    group=collection(bpy.data.collections['03 Entrance hall'],'V23 Garden hall walls and doors')
    cutaway.collection.children.link(group)
    palette={key:bpy.data.materials[name] for key,name in {
        'plaster':'Foyer warm ivory paint','kitchen':'V8 ochre limewash',
        'dining':'Foyer warm ivory paint','wainscot':'V13 Almond painted panel',
        'trim':'Ivory painted wood','oak':'Oiled caramel oak',
        'dark':'Ground dark shellac oak','brass':'Aged brass',
    }.items()}
    millwork.FLOOR, millwork.CEILING=FLOOR, GROUND_UNDERSIDE
    millwork.THICKNESS, millwork.DOOR_HEAD=WALL_THICKNESS, DOOR_HEIGHT
    for name, side, start, end in DOORS:
        x=side*WALL_X
        a,b=('plaster','kitchen') if side<0 else ('dining','plaster')
        body_prefix='V13 Garden hall '+name
        millwork.partition(group,'Garden hall '+name,(x,FRONT),(x,REAR),
                           ((start-FRONT,end-FRONT),),a,b,palette)
        for item in group.objects:
            if item.name.startswith(body_prefix):
                item.name=item.name.replace('V13','V23',1)
                if ' crown' in item.name:
                    item.location.z-=.32*STUD
        bpy.context.view_layer.update()
        door_leaf(group,name,side,start,end,palette)

    _,_,start,end=DOORS[0]
    box(group,'V23 Kitchen oak threshold',(-WALL_X,(start+end)/2,.524),
        (.60,end-start-.26,.060),palette['oak'],.028)
    light(group,'V23 Garden passage ceiling bounce',(1,34.5,12.67),(0,40,4),
          122,2.0,(1,.81,.61))
    light(group,'V23 Garden door fill',(-2,51.6,11.3),(0,54,4),
          106,2.3,(1,.84,.67))
    return moved


def verify(assembly,moved):
    cast=geometry_bvh(assembly)
    for obj in moved:
        points=[obj.matrix_world@Vector(v)/STUD for v in obj.bound_box]
        assert (max(p.x for p in points)<-9.02 or min(p.x for p in points)>9.02),obj.name
    for y in (29.5,36,45,53):
        for x in (-7.90,-4.0,0,4.0,7.90):
            hit,p=cast((x,y,.68),(x,y,.39))
            assert hit.startswith('Tongue and groove main floor'),(x,y,hit)
    clear=0
    for name,side,start,end in DOORS:
        center=(start+end)/2
        leaf=bpy.data.objects['V23 '+name+' door timber leaf']
        corners=[leaf.matrix_world@Vector(v)/STUD for v in leaf.bound_box]
        assert min(side*p.x for p in corners)>WALL_X+.25,(name,'leaf clips the passage')
        assert 2.5 < max(side*p.x for p in corners)-WALL_X < 4.45,(name,'leaf is not against the side wall')
        for offset in (-3.20,0,3.20):
            y=center+offset
            for height in (.9,2.8,4.9,7.8):
                hit,_=cast((side*(WALL_X-1.25),y,FLOOR+height),
                           (side*(WALL_X+1.25),y,FLOOR+height))
                assert not hit,(name,y,height,hit)
                clear+=1
        for y in (25,52.5,55.7):
            hit,_=cast((side*(WALL_X-1.1),y,5),(side*(WALL_X+1.1),y,5))
            assert hit.startswith('V23 Garden hall '+name),(name,y,hit)

    # Connect each actual room to the central arch and to the landing in
    # front of the existing closed exterior leaves.
    paths=(
        ('front arch to garden doors',(.5,12.5),(.5,54.5),(-6,11,6,55.25)),
        ('kitchen to garden hall',(-26.5,35.5),(.5,36.5),(-29,31,6,43)),
        ('dining to garden hall',(23.5,43.5),(.5,43.5),(-1,33,27,47.5)),
        ('kitchen to dining',(-24.5,35.5),(22.5,42.5),(-29,31,25,47.5)),
    )
    print('Doorway clearance rays',clear,'wall continuity rays',6,flush=True)
    print('Garden hall paths',{name:find_route(cast,a,b,bounds,FLOOR)
                              for name,a,b,bounds in paths},flush=True)
    for x in (-8.65,8.65):
        for y in (28.9,49.3,55.85):
            hit,p=cast((x,y,12.75),(x,y,13.65))
            assert p.z>=13.21,(x,y,hit,p.z)


def write_image(scene, camera, suffix, width, height, samples):
    scene.camera=camera
    scene.render.engine='CYCLES'
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_percentage=100
    scene.render.resolution_x, scene.render.resolution_y=width,height
    scene.cycles.samples=samples
    scene.cycles.adaptive_threshold=.09
    scene.cycles.max_bounces=6
    scene.cycles.use_denoising=True
    scene.render.filepath=str(OUTPUT/(NAME+'_'+suffix+'.png'))
    bpy.ops.render.render(scene=scene.name,write_still=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    assembly=bpy.data.scenes['02 | Дом в сборе']
    cutaway=bpy.data.scenes['01 | Первый этаж — разрез']
    moved=build(assembly,cutaway)
    verify(assembly,moved)
    camera_group=assembly.collection
    eye=review_camera(camera_group,'V23 | Из холла к саду',
                      ((.2,22.0,6.6),(.3,48,6.4),17.5))
    angle=review_camera(cutaway.collection,'V23 | Стены и два боковых входа',
                        ((9,-6,43),(0,38,6),31))
    assembly.camera=eye
    cutaway.camera=angle
    bpy.context.window.scene=assembly
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.overlay.show_overlays=False
            view.shading.type='SOLID'
            view.shading.color_type='MATERIAL'
            view.region_3d.view_perspective='PERSP'
            view.region_3d.view_rotation=eye.rotation_euler.to_quaternion()
            view.region_3d.view_distance=2.8
            view.region_3d.view_location=eye.location+eye.rotation_euler.to_quaternion()@Vector((0,0,-2.8))
            view.clip_start=.025
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(DESTINATION),compress=True)
    write_image(cutaway,angle,'overview',1320,900,12)
    write_image(assembly,eye,'inside',1340,800,15)


if __name__=='__main__':
    main()
