"""Match the original first-floor cutaway while keeping a walkable assembly."""

import argparse
from pathlib import Path
import sys

import bmesh
import bpy
import random
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from holiday_house_geometry import STUD, box, color, ellipse, section
from build_holiday_house_v13 import collection, review_camera
from build_holiday_house_v20_interiors import verify_lounge, verify_steps
from build_holiday_house_v18_kitchen import verify_kitchen
from build_holiday_house_v21_straight_stairs import (
    ATTIC_END, ATTIC_START, ATTIC_Y, GROUND_END, GROUND_START, verify_flights,
)

NAME = 'left_alone_holiday_house_v22_reference_floor'
SOURCE = HERE / 'left_alone_holiday_house_v21_straight_stairs.blend'
OUTPUT = HERE.parent / 'exports'
Y_SECTION = 20.58
GROUND_COLLECTIONS = {
    'Architecture', 'Door leaves', 'Front paneled entry leaf',
    'Facade and wall junctions', 'Winter setting',
}
GROUND_PREFIXES = (
    '01 ', '02 ', '03 ', '04 ', '05 ', '06 ', 'V15 ', 'V16 ', 'V17 ',
    'V18 ', 'V19 ', 'V20 Fireplace', 'V20 Garden', 'V20 Rear door',
    'V22 Ground',
)
POSE = ((-1, -230, 115), (-1, -.5, 8), 55.5)


def bounds(obj):
    vertices = [obj.matrix_world @ Vector(point) / STUD for point in obj.bound_box]
    return tuple(f(v[i] for v in vertices) for f in (min, max) for i in range(3))


def front_windows(group):
    """Replace five painted panes with tinted glazing and interior reveals."""
    glaz = color('V22 Clear winter sash glass',(.75,.84,.91),.19)
    shader = glaz.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (.75, .84, .91, 1)
    shader.inputs['Roughness'].default_value = .19
    shader.inputs['Alpha'].default_value = .18
    glaz.diffuse_color = (.75, .84, .91, .18)
    ivory = bpy.data.materials['Ivory painted wood']
    fabric = bpy.data.materials['Warm lamp linen']
    for pane in [obj for obj in bpy.data.collections['Architecture'].objects
                 if obj.name.startswith('Front sash colored pane')]:
        lo, front, bottom, hi, rear, top = bounds(pane)
        width, height = hi-lo, top-bottom
        pane.data.materials[0] = glaz
        frame_y = rear + .83
        center = (lo+hi)/2
        for x in (lo-.11, hi+.11):
            box(group, 'V22 Interior sash casing', (x, frame_y, (bottom+top)/2),
                (.30,.19,height+.31), ivory, .035)
        for z in (bottom-.10, top+.10):
            box(group, 'V22 Interior sash casing head', (center, frame_y, z),
                (width+.25,.19,.26), ivory, .035)
        box(group, 'V22 Sash sill interior nose', (center,frame_y+.10,bottom-.19),
            (width+.65,.49,.20), ivory, .039)
        for side in (-1,1):
            for index in range(8):
                x = center+side*(width/2+.63-index*.135)
                y = frame_y+.23+(.060 if index%2 else 0)
                box(group, 'V22 Open linen curtain pleat',
                    (x,y,(bottom+top)/2+.11),
                    (.151,.115,height-.12),fabric,.042)
    return glaz


def finish_stair_aprons(group):
    """Close the visible edges of the runners against the painted stair trim."""
    oak = bpy.data.materials['Ground dark shellac oak']
    ivory = bpy.data.materials['Ivory painted wood']
    for sign in (-1, 1):
        x = sign*21.2
        for side in (-1, 1):
            edge = x+side*3.87
            for start,end,size,mat,description in (
                    ((.71,.64),(31.38,14.15),.166,ivory,'painted stair skirt'),
                    ((.71,.76),(31.37,14.27),.09,oak,'stair skirt bead')):
                y0,z0=start
                y1,z1=end
                section(group,'V22 '+description,(edge,y0,z0),(edge,y1,z1),size,mat,.025)


def light(group, label, position, target, energy, size, color):
    data = bpy.data.lights.new(label,'AREA')
    data.energy, data.size, data.color = energy,size,color
    obj = bpy.data.objects.new(label,data)
    group.objects.link(obj)
    obj.location = Vector(position)*STUD
    obj.rotation_euler = (Vector(target)*STUD-obj.location).to_track_quat('-Z','Y').to_euler()
    return obj


def move_bookcase():
    """Center the furnishing relative to the two living-room arch axes."""
    lounge = bpy.data.collections['06 Fireplace lounge']
    delta = Vector((1.12,0,0))*STUD
    groups = (lounge, bpy.data.collections['V20 Fireplace lounge finishes'])
    for group in groups:
        for obj in group.objects:
            if obj.name.startswith(('V8 Lounge walnut room-divider', 'V8 Lounge bookcase lamp',
                                    'V20 Bookcase molded', 'V20 Bookcase beaded')):
                obj.location += delta
    bpy.data.objects['Lounge shelf lamp'].location += delta


def ground_member(obj):
    names = {group.name for group in obj.users_collection}
    if obj.type == 'LIGHT':
        return (obj.location.z/STUD<14.1 or obj.name=='Porch warm wash'
                or obj.name.startswith(('Studio','Ground','V22')))
    if obj.type != 'MESH':
        return False
    if 'V21 Straight stairs and opening guards' in names:
        return 'hall stair' in obj.name and 'well' not in obj.name
    if not (GROUND_COLLECTIONS & names or any(name.startswith(GROUND_PREFIXES) for name in names)):
        return False
    if {'Architecture','Facade and wall junctions'} & names:
        if (bounds(obj)[2]>13.85 or obj.name.startswith(('Continuous support beam','Side return beam'))
                or any(word in obj.name.lower() for word in ('soffit','ceiling'))):
            return False
    return True


def linked_stair_cut(obj, group):
    """Show only the part of the stair below the reference section."""
    x0,y0,z0,x1,y1,z1 = bounds(obj)
    if y0 >= Y_SECTION:
        return
    if y1 <= Y_SECTION:
        group.objects.link(obj)
        return
    source = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    data = bpy.data.meshes.new_from_object(source)
    bm = bmesh.new()
    bm.from_mesh(data)
    inv = obj.matrix_world.inverted()
    plane_point = inv @ Vector((0,Y_SECTION*STUD,0))
    plane_normal = (obj.matrix_world.to_3x3().transposed() @ Vector((0,1,0))).normalized()
    bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],
                         dist=0.00001,plane_co=plane_point,plane_no=plane_normal,
                         clear_outer=True)
    rim = [edge for edge in bm.edges if edge.is_boundary and all(
        abs((vertex.co-plane_point).dot(plane_normal))<.00006 for vertex in edge.verts)]
    if rim:
        bmesh.ops.holes_fill(bm,edges=rim,sides=0)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    clone = bpy.data.objects.new('Section only | '+obj.name,data)
    group.objects.link(clone)
    clone.matrix_world = obj.matrix_world


def section_edges(scene):
    # Thin edges and snow are shared visual cues on the exposed rim in the reference.
    accents=collection(scene.collection,'Reference cut | Masonry rim')
    slate=bpy.data.materials['Black painted shutters and steel']
    snow=bpy.data.objects['Winter foundation lot'].data.materials[0]
    rng=random.Random(2261)
    for x0,x1,y in ((-73.95,-50.05,-21),(-49.95,-27.63,-26.5),
                    (-27.61,29.98,-34),(30.04,70.94,-26.5)):
        box(accents,'Reference section dark coping',((x0+x1)/2,y,13.53),
            (x1-x0,.91,.19),slate,.043)
        x=x0+1.10
        while x<x1-.75:
            d=min(rng.uniform(.56,1.73),x-x0,x1-x)
            ellipse(accents,'Snow on exposed masonry', (x,y-.06,13.64+rng.uniform(-.023,.035)),
                    (d,rng.uniform(.26,.41),rng.uniform(.08,.16)),snow,9)
            x+=rng.uniform(1.55,2.65)


def section_scene(assembly):
    scene = bpy.data.scenes.new('01 | Первый этаж — разрез')
    scene.world = assembly.world
    scene.render.engine = 'CYCLES'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_x, scene.render.resolution_y = 1710, 660
    scene.cycles.samples = 14
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.adaptive_threshold = .08
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    objects = collection(scene.collection,'First floor | Shared with assembled house')
    stair_cut = collection(scene.collection,'Reference cut | Stair sections')
    for obj in assembly.objects:
        if not ground_member(obj):
            continue
        if obj.name.startswith(('V21 West hall stair','V21 East hall stair','V22 painted stair skirt','V22 stair skirt bead')):
            linked_stair_cut(obj,stair_cut)
        else:
            objects.objects.link(obj)
    section_edges(scene)
    scene.camera = review_camera(scene.collection,'First-floor reference perspective',POSE)
    light(scene.collection,'Reference cut | cool sky fill',(-21,-102,91),(0,2,1),7150,24,(.77,.84,1))
    light(scene.collection,'Reference cut | rear fill',(28,50,76),(0,24,5),1640,12,(.66,.79,1))
    return scene


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-dir',type=Path,default=OUTPUT)
    parser.add_argument('--source',type=Path,default=SOURCE)
    parser.add_argument('--quick',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    args.output_dir.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.source))
    assembly=bpy.context.scene
    assembly.name='02 | Дом в сборе'
    group=collection(assembly.collection,'V22 Ground floor reference details')
    front_windows(group)
    move_bookcase()
    finish_stair_aprons(group)
    for x,y in [(-40,-26.5),(-17.6,-34),(18.6,-34),(41.3,-26.5),(57.9,-26.5)]:
        light(group,'V22 Warm light behind front window',(x,y+2.45,9.9),
              (x,y-2.8,5.1),156,1.55,(1,.68,.37))
    bpy.context.view_layer.update()
    floor_checks=(verify_kitchen(assembly),verify_lounge(assembly),verify_steps(assembly))
    assert len(floor_checks[0])==6 and len(floor_checks[1]['routes_studs'])==8
    print('Reference floor route checks',floor_checks,flush=True)
    flights = []
    for direction, sign in (('West',-1),('East',1)):
        x=sign*21.2
        flights.append(('V21 '+direction+' hall stair',Vector((x,GROUND_START)),
                        Vector((x,GROUND_END)),.5,14,22,7.96))
        flights.append(('V21 '+direction+' attic stair',Vector((sign*ATTIC_START,ATTIC_Y)),
                        Vector((sign*ATTIC_END,ATTIC_Y)),14,27.78,22,7.12))
    print('Stair checks',verify_flights(assembly,flights),flush=True)
    review=section_scene(assembly)
    if args.quick:
        review.render.resolution_percentage=72
        review.cycles.samples=8
    bpy.context.window.scene=review
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.overlay.show_overlays=False
            view.shading.type='SOLID'
            view.shading.color_type='MATERIAL'
            view.region_3d.view_perspective='CAMERA'
    bpy.ops.object.select_all(action='DESELECT')
    capture=args.output_dir/(NAME+'_cutaway.png')
    review.render.filepath='//'+capture.name
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output_dir/(NAME+'.blend')),compress=True)
    review.render.filepath=str(capture)
    bpy.ops.render.render(scene=review.name,write_still=True)


if __name__=='__main__':
    main()
