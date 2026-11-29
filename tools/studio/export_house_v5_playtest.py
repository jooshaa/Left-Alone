"""Export playtest geometry from the saved v5 Blender source."""

import json
import struct
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[2]
STUD = 0.28

STRUCTURE = (
    "Snow covered lot", "Ground oak deck", "Gallery oak deck",
    "Upper oak extension", "Attic plank deck", "Upper finished ceiling",
    "Workshop stone floor", "Right garden balcony", "Stone entrance tread",
    "Masonry exterior", "Upper garden Masonry exterior", "Garage masonry",
    "Paneled overhead garage door", "Mudroom wall", "Living room wall",
    "Kitchen hall arcade", "Kitchen and dining returns", "Dining and hall returns",
    "Four-room gallery wall", "Connected bedroom wall", "Attic storage partition",
    "Street dormer floor", "Garden dormer floor", "Street dormer access tread",
    "Garden dormer access tread",
)
COVER = (
    "Settee shaped base", "Tartan settee back", "Turned bed oak frame",
    "Bedroom wardrobe carcass", "Freestanding living room cover back",
    "Open-backed gallery cover back", "Library tall back shelf back",
    "Library tall side shelf back", "Seasonal attic storage back",
    "Fireplace chimney breast", "Sage kitchen island carcass",
    "Sage kitchen base carcass", "Dining sideboard carcass",
)


def stud_point(vec):
    return [round(float(v), 5) for v in (vec[0] / STUD, vec[2] / STUD, -vec[1] / STUD)]


def is_box_match(name, prefixes):
    return any(name == key or (name.startswith(key + ".") and name[len(key) + 1:].isdigit())
               for key in prefixes)


def box_descriptor(obj):
    extent = Vector(tuple(max(v[i] for v in obj.bound_box) - min(v[i] for v in obj.bound_box)
                          for i in range(3))) / STUD
    return [obj.name, stud_point(obj.location), [round(v, 5) for v in (extent.x, extent.z, extent.y)],
            round(obj.rotation_euler.z, 6)]


def wall_sheet(obj):
    vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector(tuple(min(v[i] for v in vertices) for i in range(3)))
    hi = Vector(tuple(max(v[i] for v in vertices) for i in range(3)))
    x, y, z = (hi - lo) / STUD
    return [obj.name, stud_point((lo + hi) / 2), [round(max(.14, x), 5), round(z, 5),
                                                round(max(.14, y), 5)], 0]


def glb_specs():
    data = (ROOT / "exports/left_alone_holiday_house_v5.glb").read_bytes()
    length, kind = struct.unpack_from("<I4s", data, 12)
    assert kind == b"JSON"
    gltf = json.loads(data[20:20 + length])
    sample = {}
    appearance = {}
    for node in gltf["nodes"]:
        primitive = gltf["meshes"][node["mesh"]]["primitives"][0]
        bounds = gltf["accessors"][primitive["attributes"]["POSITION"]]
        assert all(key not in node for key in ("translation", "rotation", "scale", "matrix"))
        name = node["name"]
        material = gltf["materials"][primitive["material"]]
        surface = material["pbrMetallicRoughness"]
        appearance[name] = {
            "rgba": [round(c, 6) for c in surface.get("baseColorFactor", [1, 1, 1, 1])],
            "textured": "baseColorTexture" in surface,
            "emissive": any(material.get("emissiveFactor", [])),
        }
        if name.startswith(("Yard and snow Winter residential asphalt", "Yard and snow Snow swept pavement",
                            "House shell Hand-laid slate", "Ground floor Cream and sage checker",
                            "Upper facade Red brick and recessed mortar", "Ground facade Red brick and recessed mortar")):
            sample[name] = [round((lo + hi) / (2 * STUD), 5) for lo, hi in zip(bounds["min"], bounds["max"])]
    assert len(sample) >= 8
    return sample, appearance


def main():
    scene = bpy.context.scene
    assert scene and Path(bpy.data.filepath).name == "left_alone_holiday_house_v5.blend"
    boxes = []
    lamps = []
    for obj in sorted(scene.objects, key=lambda item: item.name):
        if obj.type == "MESH" and is_box_match(obj.name, STRUCTURE + COVER):
            assert len(obj.data.vertices) == 8
            boxes.append(box_descriptor(obj))
        elif obj.type == "MESH" and "transparent pane" in obj.name and not obj.name.startswith("Entrance sidelight"):
            boxes.append(wall_sheet(obj))
        elif obj.type == "MESH" and is_box_match(obj.name, ("Rail cap",)):
            name, center, size, angle = box_descriptor(obj)
            center[1] -= 1.55
            size[1] = 3.38
            boxes.append([name, center, size, angle])
        elif obj.type == "LIGHT" and obj.data.type == "POINT" and obj.data.energy >= 42:
            lamps.append([obj.name, stud_point(obj.location),
                          round(min(obj.data.energy / 145, 2.2), 2)])
    boxes += [
        ["Living room bookcase cover", [43, 4.075, 13.2], [9, 7.15, 1.36], 0],
        ["West gallery bookcase cover", [-43, 16.8, 7.5], [7, 5.6, 1.36], 0],
        ["East gallery bookcase cover", [43, 16.8, 7.5], [7, 5.6, 1.36], 0],
    ]
    ramps = [[label, [x, z0, -y0], [x, z1, -y1], width]
             for label, x, y0, y1, z0, z1, width in (
                 ("West foyer stair", -17, -44, -12, .5, 14, 10.2),
                 ("East foyer stair", 17, -44, -12, .5, 14, 10.2),
                 ("West loft stair", -30, -34, 0, 14, 27.5, 10),
                 ("East loft stair", 30, -34, 0, 14, 27.5, 10),
                 ("Right garden stair", 62.3, 9, 43, 14, 0, 9.6))]
    anchors, appearance = glb_specs()
    layout = {"anchors": anchors, "appearance": appearance, "boxes": boxes, "ramps": ramps, "lamps": lamps}
    destination = Path("/tmp/left-alone-v5-playtest.json")
    destination.write_text(json.dumps(layout, separators=(",", ":")) + "\n")
    print(f"{len(boxes)} boxes, {len(ramps)} ramps, {len(lamps)} lights")


main()
