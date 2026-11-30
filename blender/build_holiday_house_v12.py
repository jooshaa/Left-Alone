"""Finish interior wall heads and ceilings on the assembled holiday house."""

import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from holiday_house_geometry import STUD, export_batches, mesh
import build_holiday_house_v11 as previous

NAME = "left_alone_holiday_house_v12"
SOURCE = HERE / "left_alone_holiday_house_v11.blend"
QUICK = "--quick" in sys.argv

# All coordinates are in studs. The ceiling runs into the masonry centerline.
GROUND_CEILING = (
    (-74, -21, -50, 33.8), (-50, -26.5, 71, 33.8),
    (-27.6, -34, 30, -26.5), (-41.5, 33.8, 49.2, 57),
)
FIRST_STAIR_SHAFTS = (
    (-52.58, 20.55, -16.66, 27.74), (16.66, 20.55, 58.68, 27.74),
    (-52.58, 27.74, -43.42, 36.30), (49.52, 27.74, 58.68, 36.30),
    (-25.62, 13.73, -16.66, 20.55), (16.66, 13.73, 25.62, 20.55),
)
GROUND_UNDERSIDE = 13.22
UPPER_UNDERSIDE = 27.10

# Only the structure above each named room opening is extended. Arch trim,
# furniture, and lower wall vertices retain their original geometry.
LOWER_HEADS = {
    "01 Workshop": (
        "Workshop flat divider", "Workshop crosswise entry",
        "Workshop crosswise entry masonry arch above opening",
        "Workshop alcove west return", "Workshop alcove rear return", "Workshop rear divider",
    ),
    "02 Mudroom": (
        "Mudroom back partition", "Mudroom back partition masonry arch above opening",
        "Mudroom hall wall", "Mudroom to foyer arch masonry arch above opening",
    ),
    "03 Entrance hall": (
        "Foyer back arcade", "Foyer back arcade masonry arch above opening",
        "Rear passage short side return",
    ),
    "05 Dining": (
        "Rear reading bay to dining return", "Dining short return arch masonry arch above opening",
    ),
    "06 Fireplace lounge": (
        "Hall and lounge partition", "Side lounge access masonry arch above opening",
        "Paired lounge arches", "Paired lounge arches masonry arch above opening",
    ),
}
UPPER_HEADS = {
    name: (f"Arched passage {i} pier", f"Arched passage {i} masonry arch above opening")
    for i, name in enumerate(("II Blue bedroom", "II Green bedroom", "II Playroom"), 1)
}


def grid_solids(collection, name, included, removed, bottom, top, material, close_bottom=True):
    # Split at the authored boundaries. Emit outer vertical faces only,
    # so shared room and stair edges have no accumulated internal surfaces.
    xs = sorted({round(p[i], 5) for p in (*included, *removed) for i in (0, 2)})
    ys = sorted({round(p[i], 5) for p in (*included, *removed) for i in (1, 3)})
    cells = set()
    for i, (x, u) in enumerate(zip(xs, xs[1:])):
        for j, (y, v) in enumerate(zip(ys, ys[1:])):
            a, b = (x+u)/2, (y+v)/2
            if any(x0<a<x1 and y0<b<y1 for x0,y0,x1,y1 in included) and not any(
                x0<a<x1 and y0<b<y1 for x0,y0,x1,y1 in removed
            ):
                cells.add((i, j))
    if not cells:
        return None
    vertices, indices, faces = [], {}, []

    def face(points):
        row = []
        for p in points:
            if p not in indices:
                indices[p] = len(vertices)
                vertices.append(p)
            row.append(indices[p])
        faces.append(tuple(row))

    for i, j in sorted(cells):
        x0, x1, y0, y1 = xs[i], xs[i+1], ys[j], ys[j+1]
        corners = ((x0,y0), (x1,y0), (x1,y1), (x0,y1))
        base = tuple((*p,bottom) for p in corners)
        cap = tuple((*p,top) for p in corners)
        face(cap)
        if close_bottom:
            face(base[::-1])
        neighbors = ((i,j-1),(i+1,j),(i,j+1),(i-1,j))
        for k, neighbor in enumerate(neighbors):
            if neighbor not in cells:
                n = (k+1)%4
                face((base[k],base[n],cap[n],cap[k]))
    return mesh(collection,name,vertices,faces,material)


def bounds(obj):
    pts = [obj.matrix_world @ p.co / STUD for p in obj.data.vertices]
    return tuple(round(fn(p[i] for p in pts),5) for fn in (min,max) for i in range(3))


def base_name(obj):
    head, _, suffix = obj.name.rpartition(".")
    return head if suffix.isdigit() else obj.name


def fit_wall_heads(room_sets, ceiling_bottom, shafts):
    totals = {}
    for room, names in room_sets.items():
        collection = bpy.data.collections[room]
        room_walls = [o for o in collection.objects if o.type=="MESH" and base_name(o) in names]
        assert room_walls and {base_name(o) for o in room_walls}==set(names), room
        prefix = "II " if ceiling_bottom>20 else "I "
        fit = bpy.data.collections.new(prefix+room.removeprefix("II ")+" ceiling junctions")
        collection.children.link(fit)
        count = 0
        for obj in room_walls:
            a,b,_,d,e,z = bounds(obj)
            assert .20<ceiling_bottom-z<4.1,(obj.name,z)
            # Extend the same material to the ceiling; keep the stair well
            # free above crossovers that pass across this wall's plan.
            cut = tuple(
                (max(a,x),max(b,y),min(d,u),min(e,v)) for x,y,u,v in shafts
                if max(a,x)<min(d,u) and max(b,y)<min(e,v)
            )
            top = ceiling_bottom
            if base_name(obj).startswith("Mudroom back partition"):
                # The coat-niche wall runs along the edge of the crossover.
                # It already interrupts that strip below, so continue its
                # head vertically while leaving the crossover center clear.
                cut, top = (), 14.02
            cap = grid_solids(fit,"Fitted wall head - "+obj.name,
                              ((a,b,d,e),),cut,z,top,obj.data.materials[0],close_bottom=False)
            count += cap is not None
        totals[room] = count
    return totals


def close_lounge_arch_jambs():
    # The second arch was cut 0.05 stud narrower on both sides than the
    # slot in its partition. Fit the end slices into the adjacent piers.
    o = bpy.data.objects["Side lounge access masonry arch above opening.001"]
    a,left,_,d,right,z = bounds(o)
    assert (a,left,d,right,z)==(29.55,-3.47,30.45,5.53,11.7)
    local_up = o.matrix_world.inverted().to_3x3() @ Vector((0,STUD,0))
    for v in o.data.vertices:
        y = (o.matrix_world @ v.co).y/STUD
        if abs(y-left)<.0001:
            v.co -= local_up*.05
        elif abs(y-right)<.0001:
            v.co += local_up*.05
    o.data.update()


def scene_cast(scene):
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()

    def cast(a,b):
        p,q = Vector(a)*STUD, Vector(b)*STUD
        direction = q-p
        found, point, _, _, obj, _ = scene.ray_cast(deps,p,direction.normalized(),distance=direction.length)
        return (obj.name, point/STUD) if found else ("",None)
    return cast


WALL_TESTS = (
    ("workshop divider",(-45.5,-3),0,12.1),
    ("garage arch",(-51.8,11.45),1,12.9),
    ("coat niche arch",(-40.9,22),1,12.5),
    ("mudroom to foyer",(-30,-3.97),0,12.1),
    ("foyer central arch",(0,16),1,12.96),
    ("foyer arcade right pier",(28,16),1,12.96),
    ("rear passage wall",(8.65,24.5),0,12.0),
    ("west lounge partition",(30,-16.75),0,12.48),
    ("east lounge partition",(30,1.0),0,12.48),
    ("left lounge arch",(36.7,14.15),1,12.47),
    ("right lounge arch",(55.3,14.15),1,12.47),
    ("dining return beyond stairs",(49.2,30.7),0,12.36),
    ("upper left arch",(-30.9,42.25),1,26.05),
    ("upper central arch",(2.65,42.25),1,26.05),
    ("upper right arch",(35.5,42.25),1,26.05),
)


def trace_junctions(scene, expect_fixed):
    cast = scene_cast(scene)
    opened = 0
    for label, point, axis, z in WALL_TESTS:
        a,b = list(point), list(point)
        a[axis] -= .64
        b[axis] += .64
        hit,_ = cast((*a,z),(*b,z))
        if expect_fixed:
            assert hit.startswith("Fitted wall head"), (label,hit)
        opened += not hit
    return opened


def verify_rooms(scene):
    cast = scene_cast(scene)
    floor_probes = [
        (-62,-12),(-62,13),(-53.9,24),(-34,-17),(-35,14),(-41.1,29),(-25.4,-30),
        (-22,4),(-22,11),(0,-18),(0,9),(0,32),(22,-10),(22,6),(22,11),(27,-30),
        (35,10),(60,23),(62,5),(-39,41),(-24,49),(14,52),(46,49),
    ]
    for x,y in floor_probes:
        hit,point = cast((x,y,13.16),(x,y,13.48))
        assert hit.startswith("Fitted first-floor ceiling") and abs(point.z-GROUND_UNDERSIDE)<.001, (x,y,hit)
    for x in (-21.2,21.2):
        for y in (14.0,17.5,20.0):
            hit,_ = cast((x,y,13.18),(x,y,13.70))
            assert not hit, (x,y,hit)
        for i in range(15):
            y = .62+(20.55-.62)*(i+.5)/15
            z = .5+(9.95-.5)*(i+1)/15+.06
            hit,_ = cast((x,y,z+.10),(x,y,z+5.85))
            assert not hit, (x,y,z,hit)

    for a,b in [((-22,24,12.9),(-48,24,12.9)),((22,24,12.9),(54.1,24,12.9))]:
        hit,_ = cast(a,b)
        assert not hit,(a,b,hit)
    doorway_checks = 0
    for x,y,axis,w,z in [
        (-51.8,11.45,1,8.3,3.9),(-40.9,22,1,8.7,3.9),
        (-30,-3.97,0,7.1,3.9),(0,16,1,15.5,4.9),
        (30,-16.77,0,7.0,3.9),(30,1.03,0,7.0,3.9),
        (36.7,14.15,1,8.5,3.9),(55.3,14.15,1,8.5,3.9),
        (49.2,23.91,0,7.6,3.9),
        (-30.9,42.25,1,7.4,18.8),(2.65,42.25,1,7.4,18.8),(35.5,42.25,1,7.4,18.8),
    ]:
        for f in (-.43,0,.43):
            for h in (z,z+.8):
                a,b = [x,y],[x,y]
                a[axis] -= .83
                b[axis] += .83
                a[1-axis] += w*f
                b[1-axis] += w*f
                hit,_ = cast((*a,h),(*b,h))
                assert not hit,(a,b,h,hit)
                doorway_checks += 1
    return {"ceiling_samples":len(floor_probes),"stair_shaft_samples":6,"stair_headroom_samples":30,
            "room_opening_samples":doorway_checks,"crossover_samples":2}


SHOTS = (
    ("lounge_arches",(46,1.0,8.9),(28,-1.0,10.5),25),
    ("foyer_arch",(0,3.0,7.05),(0,25,9.0),25),
    ("upper_gallery",(2.6,30,20.0),(2.6,47,23.3),24),
    ("assembled",(149,-175,101),(0,11,23),43),
)


def shot(scene,destination,spec):
    name,eye,target,lens = spec
    camera = scene.camera
    camera.location = Vector(eye)*STUD
    camera.rotation_euler = (Vector(target)*STUD-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.lens = lens
    scene.cycles.samples = 12 if QUICK else 16
    scene.render.resolution_x,scene.render.resolution_y = (1024,640) if QUICK else (1280,800)
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(destination/f"{NAME}_{name}.png")
    bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    scene = bpy.context.scene
    out = Path("/tmp/left-alone-v12") if QUICK else ROOT/"exports"
    out.mkdir(parents=True,exist_ok=True)
    before = trace_junctions(scene,False)
    assert before>=12,before
    if QUICK and "--before" in sys.argv:
        for spec in SHOTS[:2]:
            shot(scene,out,("before_"+spec[0],*spec[1:]))
    ceiling = bpy.data.collections["Ceiling and stair head openings"]
    obsolete = [o for o in ceiling.objects if o.name.startswith("Ground ceiling under upper deck")]
    assert len(obsolete)==17,len(obsolete)
    bpy.data.batch_remove(ids=obsolete)
    material = bpy.data.materials["Foyer warm ivory paint"]
    grid_solids(ceiling,"Fitted first-floor ceiling",GROUND_CEILING,FIRST_STAIR_SHAFTS,GROUND_UNDERSIDE,13.643,material)
    close_lounge_arch_jambs()
    heads = fit_wall_heads(LOWER_HEADS,GROUND_UNDERSIDE,FIRST_STAIR_SHAFTS)
    heads.update(fit_wall_heads(UPPER_HEADS,UPPER_UNDERSIDE,()))
    assert trace_junctions(scene,True)==0
    checks=verify_rooms(scene)
    previous.SCENE = scene
    previous.JOINS = bpy.data.collections["Facade and wall junctions"]
    previous.EAVES = bpy.data.collections["Main roof eave joinery"]
    previous.EXTENSIONS = bpy.data.collections["Garage, rear and side roofs"]
    retained = previous.verify()
    checks.update({"previous_assembly_samples":sum(retained.values()),"wall_sections_checked":len(WALL_TESTS),
                   "open_wall_sections_before":before,"open_wall_sections_after":0})
    print("VERIFICATION",json.dumps(checks),flush=True)
    scene.name = "Left Alone V12 | Interior ceiling junctions"
    scene.cycles.use_denoising = True
    # Save the exterior view as the default. Inspection renders use the
    # interior camera positions in memory afterwards.
    if not QUICK:
        _,eye,target,lens = SHOTS[-1]
        scene.camera.location = Vector(eye)*STUD
        scene.camera.rotation_euler = (Vector(target)*STUD-scene.camera.location).to_track_quat("-Z","Y").to_euler()
        scene.camera.data.lens = lens
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/f"{NAME}.blend"))
        glb=out/f"{NAME}.glb"
        audit=export_batches(scene,previous.items(tuple(scene.collection.children)),glb)
        report={"scale_metres_per_stud":STUD,"source_blend_sha256":source_hash,
                "checks":checks,"fitted_wall_heads_by_room":heads,"geometry":audit,
                "bytes":glb.stat().st_size,"sha256":hashlib.sha256(glb.read_bytes()).hexdigest()}
        (out/f"{NAME}_report.json").write_text(json.dumps(report,indent=2)+"\n")
        print("GLB",report["bytes"],report["sha256"],flush=True)
    for spec in SHOTS if not QUICK else SHOTS[:3]:
        shot(scene,out,spec)
