"""Build the reference-matched art pass on top of the furnished house layout."""
from pathlib import Path
import math
import random
import runpy

import bpy
import numpy as np
from mathutils import Vector


def surface_map(obj, repeat):
    data = obj.data
    uv = data.uv_layers.active or data.uv_layers.new(name="Surface UV")
    for face in data.polygons:
        axis = max(range(3), key=lambda index: abs(face.normal[index]))
        u, v = [index for index in range(3) if index != axis]
        for index in face.loop_indices:
            co = data.vertices[data.loops[index].vertex_index].co
            uv.data[index].uv = (co[u] / repeat[0], co[v] / repeat[1])


def art_pass(c):
    box, ball, mesh, mat = (c[key] for key in ("box", "ball", "mesh", "material"))
    shell, facade, yard, decor = (c[key] for key in ("shell", "exterior_ground", "yard", "decor"))
    ground, upper, attic = (c[key] for key in ("ground", "upper", "attic"))
    cream, wood, snow, brick = (c[key] for key in ("cream", "wood", "snow", "brick"))
    slate, green, bulb = (c[key] for key in ("slate", "green", "bulb"))
    light, window = c["light"], c["window"]
    rng = random.Random(187)
    pixels = 256
    y, x = np.mgrid[:pixels, :pixels]
    noise = np.random.default_rng(19).uniform(.89, 1.08, (pixels, pixels))

    def tiled_material(name, pattern, repeat):
        value = mat(name, (.27,.13,.075))
        image = bpy.data.images.new(name + " tile", pixels, pixels)
        image.colorspace_settings.name = 'sRGB'
        rgba = np.dstack((np.clip(pattern, 0, 1), np.ones((pixels, pixels)))).astype('float32')
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        image.pack()
        shader = value.node_tree.nodes.get("Principled BSDF")
        tex = value.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = image
        value.node_tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
        value["house_detail_uv"] = True
        return value, repeat

    grain = (.8 + .11*np.sin(y/3.2 + 2*np.sin(x/78)) + .08*np.cos(y*.96+x*.03))*noise
    board_variation = np.array([.93,1.09,.88,1.03,.82,1.0,1.12, .94])[y//32]
    seam = (y%32 < 1) | ((x+(y//32%2)*128)%256<1)
    oak = tiled_material("Honey oak tongue-and-groove",
        np.where(seam[:,:,None], (.19,.10,.058),
                 (grain*board_variation)[:,:,None]*np.array((.55,.32,.17))),(4.5,1.22))
    bands = ((x%64<11).astype(float)+(y%64<13).astype(float))*.09
    fine = ((x%128<3)|(y%128<3))*.10
    plaid = tiled_material("Cranberry woven tartan",
        noise[:,:,None]*(np.array((.44,.065,.077))+bands[:,:,None]*np.array((.6,.45,.23))
        +fine[:,:,None]*np.array((.6,.38,.24))),(.58,.58))
    diagonal = np.abs((x+y)%64-32)<3
    diamonds = diagonal | (np.abs((x-y)%64-32)<3)
    traditional = tiled_material("Crimson and ochre carpet pattern",
        noise[:,:,None]*np.where(diamonds[:,:,None],(.57,.345,.147),(.29,.047,.055)),(.44,.44))
    check = ((x//64+y//64)%2)==0
    tile = tiled_material("Cream and sage kitchen tile",
        noise[:,:,None]*np.where(check[:,:,None],(.61,.59,.45),(.23,.275,.20)),(1.15,1.15))
    courses = (y%32 < 2) | ((x+(y//32%2)*16)%32<2)
    roof_tile = tiled_material("Textured weathered slate",
        np.where(courses[:,:,None], (.08,.11,.15),
                 noise[:,:,None]*np.array((.22,.27,.33))), (2.38,1.38))

    def assign(obj, material_spec):
        material, repeat = material_spec
        obj.data.materials[0] = material
        surface_map(obj, repeat)

    for group in (ground, upper, attic):
        for obj in group.objects:
            name = obj.name.lower()
            if obj.data.materials[0] == c["slab"]:
                assign(obj, oak)
            elif "plaid sofa" in name and "plinth" not in name:
                assign(obj, plaid)
            elif "carpet" in name and "border" not in name:
                assign(obj, traditional)
    # Each slope has its own UV lattice. Leave the ridge edges trimmed in the
    # base layout and texture the actual slate courses.
    for obj in shell.objects:
        if "slate course" in obj.name:
            assign(obj, roof_tile)

    kitchen = box(ground,"Kitchen checkerboard inset",(-11.45,13.1,.152),
                  (5.8,4.1,.018),tile[0],bevel=.004)
    surface_map(kitchen,tile[1])
    # The larger central roof dormer and projecting stone entrance give the
    # tall elevation the same focal point as the approved Christmas cutaway.
    vy=-16.72
    ridge_y=-10.2
    eave=9.08
    ridge=12.18
    half=4.13
    vertices=[(-half,vy,eave),(half,vy,eave),(0,vy,ridge),
              (-half,ridge_y,eave),(half,ridge_y,eave),(0,ridge_y,ridge)]
    mesh(shell,"Central gable timber",vertices,
             [(0,1,2),(0,2,5,3),(1,4,5,2),(3,5,4)],cream)
    box(shell,"Gable lower fascia panel",(0,vy+.08,8.659),(8.26,.16,.84),cream,bevel=.017)
    box(shell,"Central gable sill band",(0,vy-.04,8.28),(8.29,.135,.10),cream,bevel=.015)
    window("Central attic picture window",0,vy-.11,10.22,1.75,1.53,shutters=False)
    roof_face=mesh(shell,"Central slate cross gable",
        [(-4.35,vy-.14,eave+.08),(0,vy-.14,ridge+.18),(4.35,vy-.14,eave+.08),
         (-4.35,ridge_y,eave+.08),(0,ridge_y,ridge+.18),(4.35,ridge_y,eave+.08)],
        [(0,3,4,1),(1,4,5,2)],roof_tile[0])
    surface_map(roof_face,roof_tile[1])
    for sign in (-1,1):
        fascia=box(shell,"Cross gable rake moulding",
            (sign*2.14,vy-.19,(eave+ridge)/2+.1),
            (math.hypot(4.35,ridge-eave),.16,.16),cream,bevel=.025)
        fascia.rotation_euler.y=sign*math.atan2(ridge-eave,4.35)
    for group in (shell,c["joinery"]):
        for obj in group.objects:
            if obj.name.startswith(("Attic dormer","Dormer boarding","Dormer roof")):
                # Remove the original center dormer where the new cross gable sits.
                xs = [v.co.x for v in obj.data.vertices]
                if abs(obj.location.x) < 3 and max(map(abs,xs)) < 3:
                    obj.hide_render=True
                    obj.hide_set(True)
    # The central dormer removal is for both the editable scene and export.
    for group in (shell,c["joinery"]):
        for obj in list(group.objects):
            if obj.hide_get() and obj.name.startswith(("Attic dormer","Dormer boarding","Dormer roof")):
                bpy.data.objects.remove(obj,do_unlink=True)

    for side in (-1,1):
        x=side*2.58
        box(facade,"Entry pilaster",(x,-16.98,1.66),(.30,.25,2.96),cream,bevel=.024)
        box(facade,"Entry plinth",(x,-17.02,.22),(.38,.34,.35),c["stone_light"],bevel=.017)
        for n in range(17):
            z=.43+n*.155
            u=x+(n%2-.5)*.14
            ball(decor,"Door evergreen sprig",(u,-17.20,z),.116,green[n%3],(1,.44,1),segments=6)
            if n%2==0:
                ball(decor,"Door garland light",(u,-17.27,z),.038,bulb,segments=5)
    for x in (-11.1,-7.15,-3.3,3.3,7.15,11.1):
        box(decor,"Front windowsill snow",(x,-17.13,1.105),(1.65,.16,.075),snow,bevel=.028)
    for sign in (-1,1):
        points=[]
        for i in range(46):
            x=-15.4+i*.68
            for row in (0,1):
                y=sign*(17.17-row*(.51+rng.random()*.46))
                z=8.07+(17.275-abs(y))*6.6/17.275
                points.append((x,y,z+.09+row*.007))
        faces=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(45)]
        mesh(decor,"Roof crest snow",points,faces,snow)

    # Finish the house with specific silhouettes at avatar scale.
    for group,level in ((ground,.14),(upper,3.92)):
        for wall in list(group.objects):
            if wall.name.split('.')[0] not in {"Front crosswall","Rear crosswall","West rooms","East rooms"}:
                continue
            p=wall.location
            sx=max(v.co.x for v in wall.data.vertices)*2
            sy=max(v.co.y for v in wall.data.vertices)*2
            if max(sx,sy)<.55:
                continue
            along_x=sx>sy
            for side in (-1,1):
                for dz,spec in ((.15,(.06,.16)),(.81,(.035,.065))):
                    gap=.010+spec[0]/2
                    x=p.x+(0 if along_x else side*(sx/2+gap))
                    y=p.y+(side*(sy/2+gap) if along_x else 0)
                    dims=(sx-.08,spec[0],spec[1]) if along_x else (spec[0],sy-.08,spec[1])
                    box(group,"Painted wainscot rail",(x,y,level+dz),dims,cream,bevel=.008)

    # Layer cloth, lamp fixtures and holiday objects while keeping furnishing
    # coordinates on the edges of the tested circulation.
    for x,y,z in [(14.0,-9.4,.93),(12.5,-9.4,.93)]:
        pillow=box(ground,"Checked throw pillow",(x,y,z),(.46,.29,.42),plaid[0],bevel=.075)
        pillow.rotation_euler.y=.18
        surface_map(pillow,plaid[1])
    for x,y,z in [(13.7,-8.8,.78),(9.25,-10.0,.59),(10.6,14.5,4.7),(-13.1,-14.4,4.55),
                  (13.32,-14.3,4.55),(-8.0,7.45,8.05),(4.3,1.2,8.41)]:
        group=attic if z>8 else upper if z>4 else ground
        box(group,"Brass lamp base",(x,y,z+.04),(.24,.24,.08),c["gold"],bevel=.018)
        box(group,"Brass lamp stem",(x,y,z+.22),(.06,.06,.34),c["gold"])
        ball(group,"Linen lamp shade",(x,y,z+.41),.16,c["linen"],(1,1,.77),segments=10)
        light("Warm shade pool",(x,y,z+.40),23,(1,.65,.34),.25)
    for x,y,z in [(13,-12,.14),(-13,-14.7,3.92),(12.9,14.4,3.92),(-8.55,10.7,7.7)]:
        group=attic if z>7 else upper if z>3 else ground
        for i in range(5):
            size=(.32+rng.random()*.2,.26+rng.random()*.14,.25+rng.random()*.17)
            pos=(x+i*.40,y+rng.uniform(-.14,.16),z+size[2]/2)
            box(group,"Wrapped holiday present",pos,size,
                rng.choice((c["red"],c["teal"],c["sage"],c["gold"])),bevel=.014)
            box(group,"Present ribbon",(pos[0],pos[1],pos[2]+size[2]/2+.007),
                (.045,size[1]*.99,.013),cream)
    for u in (-.72,-.37,0,.38,.72):
        ball(ground,"Mantel garland",(14.12,-11.92+u,1.73),.13,green[1],(.36,1,.44),segments=7)
        box(ground,"Mantel stocking",(14.075,-11.92+u,1.43),(.10,.17,.37),c["red"],bevel=.019)
    ember = next((obj for obj in ground.objects if obj.name == "Fire ember"), None)
    if ember:
        bpy.data.objects.remove(ember,do_unlink=True)
    flame_glow = mat("Fire amber glass", (1,.18,.025),.4,2.20)
    for i,y in enumerate((-12.16,-11.91,-11.66)):
        box(ground,"Firebox split wood",(14.26,y,.36),(.15,.29,.09),wood,bevel=.02)
        flame = ball(ground,"Firebox flame",(14.235,y,.48),.10+.018*(i%2),
                     flame_glow,(.23,.55,1.60),segments=7)
        flame.rotation_euler.x=(i-1)*.30
    for y in (-12.59,-11.25):
        box(ground,"Fireplace limestone jamb",(14.25,y,.90),(.135,.16,1.04),
            c["stone_light"],bevel=.027)
    box(ground,"Fireplace stone mantel cap",(14.27,-11.92,1.70),(.53,2.55,.13),
        c["stone_light"],bevel=.029)
    light("Fireplace amber flicker color",(13.9,-11.92,.81),45,(1,.32,.12),.26)

    # Street as a neighborhood scene. These two low-detail houses and their
    # snow lots are part of the exported outdoor set.
    muted = [mat("Neighbor moss siding",(.116,.17,.148)),mat("Neighbor slate siding",(.167,.19,.24))]
    for side,x,y in [(-1,-36.8,15),(1,31.0,19)]:
        m=muted[(side+1)//2]
        box(yard,"Neighbor foundation",(x,y,.14),(8.9,8.65,.28),c["stone"])
        box(yard,"Neighbor siding",(x,y,1.99),(8.75,8.4,3.43),m,bevel=.045)
        verts=[(x-4.6,y-4.43,3.72),(x+4.6,y-4.43,3.72),
               (x-4.6,y,5.47),(x+4.6,y,5.47),(x-4.6,y+4.43,3.72),(x+4.6,y+4.43,3.72)]
        mesh(yard,"Neighbor roof",verts,[(0,1,3,2),(2,3,5,4)],slate[1])
        mesh(yard,"Neighbor front gable",verts,[(0,2,4),(1,5,3)],m)
        for xx in (x-2.35,x+2.35):
            box(yard,"Neighbor warm window",(xx,y-4.22,2.17),(1.18,.06,1.42),c["glass"][0],bevel=.017)
        for i in range(3):
            ball(decor,"Neighbor snow hedge",(x+(i-1)*2.05,y-5.05,.37),.55,green[i],(1.4,1,.70),segments=8)
    for x in range(-35,33,3):
        for lane_y in (-41.35,-33.22):
            ball(decor,"Plowed snow bank",(x,lane_y,.10),.33+rng.random()*.23,snow,(2.3,.55,.35),segments=7)
    for x in (-26,-12,10,24):
        box(yard,"Street lamp stem",(x,-29.57,1.46),(.10,.10,2.84),c["black"])
        box(decor,"Street lamp warm lens",(x,-29.57,2.91),(.24,.24,.22),bulb,bevel=.022)
        light("Street lamp falloff",(x,-29.6,2.91),57,(1,.67,.38),.62)

    c["scene"].view_settings.look = 'AgX - Medium High Contrast'
    c["scene"].world.node_tree.nodes["Background"].inputs[0].default_value=(.085,.14,.33,1)


def render_art(c):
    render, camera = c["render"], c["camera"]
    camera.data.lens=43
    render("hero",(30,-67,15),(-1,-5,5.9),100)
    camera.data.lens=29
    render("living",(10.45,-14.68,1.66),(13.45,-10.92,1.27),87)
    render("kitchen",(-7.90,14.69,2.16),(-12.30,12.19,1.15),87)
    camera.data.lens=48


if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("build_holiday_house_v2.py")), init_globals={
        "OUTPUT_NAME": "left_alone_holiday_house_v3",
        "BUILD_ART": art_pass,
        "RENDER_ART": render_art,
    })
