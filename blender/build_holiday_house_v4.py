"""Build the winter house with an articulated exterior and finished rooms."""
from pathlib import Path
import math
import runpy

import bpy
from mathutils import Vector

art_pass = runpy.run_path(str(Path(__file__).with_name("build_holiday_house_v3.py")))["art_pass"]


def extruded_strip(mesh, group, name, section, position, angle, depth, material):
    """Extrude a sampled section consisting of paired lower and upper points."""
    x, y, z = position
    cosine, sine = math.cos(angle), math.sin(angle)
    vertices = [
        (x+u*cosine-v*sine, y+u*sine+v*cosine, z+h)
        for v in (-depth/2,depth/2)
        for u,h in section
    ]
    n = len(section)
    faces = [(0,n,n+1,1),(n-2,n-1,2*n-1,2*n-2)]
    for i in range(0,n-2,2):
        faces.extend([
            (i,i+1,i+3,i+2),(n+i,n+i+2,n+i+3,n+i+1),
            (i,n+i,n+i+2,i+2),(i+1,i+3,n+i+3,n+i+1),
        ])
    return mesh(group,name,vertices,faces,material)


def architecture(c):
    art_pass(c)
    box, ball, mesh, mat, light = (c[key] for key in ("box","ball","mesh","material","light"))
    shell, joinery, ground, upper, attic, yard, decor = (
        c[key] for key in ("shell","joinery","ground","upper","attic","yard","decor")
    )
    brick, cream, wood, snow = (c[key] for key in ("brick","cream","wood","snow"))
    stone, limestone, gold = (c[key] for key in ("stone","stone_light","gold"))
    blue, sage, linen = (c[key] for key in ("teal","sage","linen"))
    scale=.28

    def arch(group,name,x,y,z,angle,width,rise,spring,wall_height,material):
        segments=24
        radius=width/2
        def profile(spread, lift):
            return [
                ((radius+spread)*math.cos(theta),
                 spring+(rise+lift)*math.sin(theta))
                for theta in (math.pi*(1-index/segments) for index in range(segments+1))
            ]
        inner=profile(0,0)
        outer=profile(.13,.13)
        if wall_height is not None:
            filler=[point for u,h in inner for point in ((u,h),(u,wall_height))]
            extruded_strip(mesh,group,name+" plaster crown",filler,(x,y,z),angle,.25,material)
        ring=[point for pair in zip(inner,outer) for point in pair]
        frame=extruded_strip(mesh,group,name+" curved casing",ring,(x,y,z),angle,.41,cream)
        bevel=frame.modifiers.new("Rounded limestone edge","BEVEL")
        bevel.width=.018
        bevel.segments=2
        for sign in (-1,1):
            u=sign*(radius+.08)
            px,py=x+u*math.cos(angle),y+u*math.sin(angle)
            box(group,name+" pilaster",(px,py,z+spring/2),(.13,.41,spring),cream,angle,.018)
            box(group,name+" foot block",(px,py,z+.10),(.15,.46,.20),limestone,angle,.013)
        key_spring=z+spring+rise+.072
        box(group,name+" keystone",(x,y,key_spring),(.19,.435,.19),limestone,angle,.022)

    # Use the exact width and center of each tested shortcut. The spring
    # starts above head level and adds no collision across the walking plane.
    for group,z,height in ((ground,.14,3.64),(upper,3.92,3.64)):
        for x in (-19,19):
            for y in (-45,45):
                arch(group,"Room shortcut arch",x*scale,y*scale,z,math.pi/2,
                     2.80,.49,2.23,height,c["plaster"] if group==ground else (blue if x<0 else sage))
    for x,y,width in ((-4.5,-22,13),(4.5,23,13)):
        arch(ground,"Foyer gallery arch",x*scale,y*scale,.14,0,width*scale,.54,2.28,3.64,c["plaster"])
    for x,y in ((-20.5,-17),(17.5,-17),(-16.5,17),(20.5,17)):
        arch(attic,"Attic storage arch",x*scale,y*scale,7.7,0,3.08,.43,1.74,2.24,c["pine"])

    # Project the two brick bays around the existing window openings. Window
    # assemblies are moved into them, and the old masonry remains the interior
    # face of each reveal. Independent stone blocks cap their clean edges.
    for story,group in enumerate((c["exterior_ground"],c["exterior_upper"])):
        z0=.14 if story==0 else 3.92
        z1=3.92 if story==0 else 7.56
        for side in (-1,1):
            center=side*11.78
            window_x=side*11.10
            bay_y=-18.07
            half=3.48
            lo,hi=window_x-.67,window_x+.67
            for left,right,low,high in [
                (center-half,lo,z0,z1),(hi,center+half,z0,z1),
                (lo,hi,z0,z0+.96),(lo,hi,z0+2.45,z1),
            ]:
                box(group,"Projecting face brick",((left+right)/2,bay_y,(low+high)/2),
                    (right-left,.28,high-low),brick)
            for x in (center-half+.14,center+half-.14):
                box(group,"Brick bay return",(x,(-17.93-16.94)/2,(z0+z1)/2),
                    (.28,.99,z1-z0),brick)
                for i in range(5 if story==0 else 4):
                    z=z0+.32+i*.72
                    box(group,"Limestone corner quoin",(x,bay_y-.17,z),
                        (.53,.095,.26),limestone,bevel=.016)
            for x in (lo-.06,hi+.06):
                box(group,"Bay window plaster jamb",(x,-17.43,z0+1.705),
                    (.11,1.0,1.49),cream)
            box(group,"Bay interior window seat",(window_x,-17.43,z0+.94),
                (1.36,1.0,.06),wood,bevel=.009)
            box(group,"Bay upper stone belt",(center,bay_y-.18,z1-.08),
                (half*2+.07,.17,.16),limestone,bevel=.023)
            for obj in joinery.objects:
                if obj.name.startswith("Front sash") and abs(obj.location.x-window_x)<1.1                         and z0<obj.location.z<z1:
                    obj.location.y-=1.27
            arch(group,"Segmental window surround",window_x,bay_y-.23,z0+.93,0,
                 1.39,.23,1.52,None,brick)
    # Hipped caps keep the wing volumes continuous with the main roof.
    for center in (-11.78,11.78):
        vertices=[
            (center-3.63,-18.28,7.57),(center+3.63,-18.28,7.57),
            (center+3.63,-16.56,7.57),(center-3.63,-16.56,7.57),
            (center-2.72,-16.89,8.48),(center+2.72,-16.89,8.48),
        ]
        mesh(shell,"Hipped bay canopy",vertices,[(0,1,5,4),(0,4,3),(1,2,5),(3,4,5,2)],c["slate"][1])
        drift=[(center-3.42,-18.23,7.65),(center+3.42,-18.23,7.65),
               (center+2.93,-17.66,8.02),(center-2.95,-17.77,7.94)]
        mesh(decor,"Roof crest snow above bay",drift,[(0,1,2,3)],snow)

    # Shade glass with real alpha and retain the white muntins. A single
    # sheet per aperture avoids the two parallel interfaces of the old block.
    glass=mat("Window glass clear cool tint",(.48,.68,.84),.17)
    bsdf=glass.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Alpha"].default_value=.105
    glass.diffuse_color=(.48,.68,.84,.105)
    for original in list(joinery.objects):
        if "amber pane" not in original.name:
            continue
        x,y,z=original.location
        width=max(v.co.x for v in original.data.vertices)*2
        height=max(v.co.z for v in original.data.vertices)*2
        angle=original.rotation_euler.z
        pane=mesh(joinery,original.name.replace("amber pane","clear glass"),
              [(-width/2,0,-height/2),(width/2,0,-height/2),
               (width/2,0,height/2),(-width/2,0,height/2)],[(0,1,2,3)],glass)
        pane.location=(x,y,z)
        pane.rotation_euler.z=angle
        bpy.data.objects.remove(original,do_unlink=True)

        if "Front sash" in pane.name:
            # Curtains are behind the masonry line, so the view remains open
            # in the center and reveals a room rather than a colored panel.
            group=ground if z<3.92 else upper
            curtain_y=-16.50
            box(group,"Curtain bronze rod",(x,curtain_y,z+height*.59),
                (width+.19,.045,.045),gold,bevel=.012)
            for side in (-1,1):
                for fold in range(5):
                    fx=x+side*(width*.34+fold*.053)
                    fy=curtain_y+.038*math.cos(fold*math.pi)
                    box(group,"Cream curtain fold",(fx,fy,z),(.075,.076,height*1.14),linen,bevel=.018)

    # Brighten objects seen through the glass with real light inside each bay.
    # These fixtures are above head height and have no decoration in the paths.
    for z in (2.56,6.36):
        for x in (-14,-10.1,-6,-2.8,2.8,6,10.1,14):
            light("Warm window reveal bounce",(x,-15.55,z),38,(1,.72,.44),.55)

    existing_sofa_lights = [obj for obj in bpy.data.objects if
        obj.name.startswith(("Brass lamp base","Brass lamp stem","Linen lamp shade","Warm shade pool"))
        and abs(obj.location.x-13.7)<.01 and abs(obj.location.y+8.8)<.01]
    assert len(existing_sofa_lights)==4
    for obj in existing_sofa_lights:
        obj.location.x += 1.13
        obj.location.y -= .72
    box(ground,"Walnut end table top",(14.83,-9.52,.76),(.61,.56,.10),wood,bevel=.026)
    for x in (14.63,15.03):
        for y in (-9.69,-9.35):
            box(ground,"Walnut end table leg",(x,y,.43),(.065,.065,.60),wood,bevel=.013)

    # Practical fixtures and broad room fill reveal the windows and interiors.
    # Ceiling accents are narrow and separated from the deck's visible underside.
    warm_glass=mat("Warm opal lamp glass",(1,.64,.26),.4,2.9)
    ceiling=mat("Ivory ceiling plaster",(.64,.51,.36))
    slat_y=-10.6
    for x in (-13.0,-8,0,8,13):
        box(ground,"Ceiling coffer trim",(x,slat_y,3.605),(.13,8.50,.12),ceiling,bevel=.019)
    for group,level,items in [
        (ground,0,[(0,-10.7),(-11.7,12.6),(11.65,11.8),(12.6,-11.1),(-9.6,-12.4)]),
        (upper,3.78,[(-12,-12.7),(11.3,-12.5),(-11.8,12.3),(11.75,13.3)]),
        (attic,7.56,[(0,1.3),(-6.5,-9.6),(6.5,9.6)]),
    ]:
        for x,y in items:
            z=level+2.83
            box(group,"Pendant bronze stem",(x,y,z+.29),(.045,.045,.52),gold)
            for i in range(5):
                theta=i*math.tau/5
                xx,yy=x+.23*math.cos(theta),y+.23*math.sin(theta)
                ball(group,"Milk-glass chandelier cup",(xx,yy,z),.118,warm_glass,(1,1,.54),segments=8)
            light("Open room warm bounce",(x,y,z-.29),165,(1,.78,.51),1.05)

    for level in (0,3.78):
        for y in (-2.8,3.4):
            light("Gallery bounce",(-1.28,y,level+3.10),100,(1,.77,.50),1.10)

    # Add props at the furnishing positions, clear of the chase strips.
    for x,y,z in [(12.2,-10.56,.64), (11.45,12.1,1.073),(-11.38,12.0,1.288), (0,1.32,8.605)]:
        group=attic if z>7 else ground
        box(group,"Book with cloth cover",(x-.28,y+.04,z+.022),(.34,.235,.041),blue,bevel=.012)
        box(group,"Table centerpiece base",(x+.30,y-.09,z+.024),(.32,.28,.046),limestone,bevel=.016)
        for i in range(4):
            ball(group,"Seasonal fruit",(x+.24+(i%2)*.113,y-.13+(i//2)*.093,z+.095),.065,c["red"],segments=8)
    for px,py,pz in [(-12,-13,3.92),(11.6,-13,3.92)]:
        for side in (-1,1):
            x=px+side*1.61
            box(upper,"Bedside cabinet base",(x,py+.72,pz+.39),(.60,.56,.73),wood,bevel=.028)
            for h in (.32,.57):
                box(upper,"Bedside inset drawer",(x,py+.43,pz+h),(.48,.035,.19),c["pine"],bevel=.015)
                ball(upper,"Bedside brass knob",(x,py+.405,pz+h),.033,gold,segments=6)
    for x,y,z in [(2.3,-14.15,.14),(-14.0,13.9,.14),(13.4,14.85,3.92),(-7.5,8.4,7.70)]:
        group=attic if z>7 else upper if z>3 else ground
        box(group,"Terracotta planter",(x,y,z+.24),(.30,.30,.48),mat("Terra cotta",(.38,.155,.080)),bevel=.048)
        for i in range(5):
            theta=i*math.tau/5
            leaf=ball(group,"Potted evergreen branch",
                (x+.15*math.cos(theta),y+.15*math.sin(theta),z+.55+.035*i),.22,c["green"][i%3],
                (.30,.51,1.16),segments=7)
            leaf.rotation_euler=(.28*math.sin(theta),.33*math.cos(theta),theta)

    # Low berms and gravel appear on the snow without sharing its surface.
    for sign in (-1,1):
        range_start=5 if sign>0 else 4
        for i in range(range_start,17):
            x=sign*i*.84
            y=-18.72+.18*math.sin(i*1.61)
            ball(decor,"Soft snow around beds",(x,y,.04),.51,snow,(1.70,.72,.31),segments=8)
    c["scene"].view_settings.look='AgX - Medium High Contrast'


def review(c):
    render, camera = c["render"],c["camera"]
    camera.data.lens=48
    render("hero",(27,-67,14),(-1.5,-5.0,5.6),100)
    camera.data.lens=27
    render("living",(10.15,-14.76,1.73),(13.22,-10.76,1.38),87)
    render("kitchen",(-7.4,10.65,2.38),(-12.10,14.16,1.23),87)
    render("arches",(-2.2,-10.9,1.97),(-1.23,-4.63,1.65),87)
    camera.data.lens=48


runpy.run_path(str(Path(__file__).with_name("build_holiday_house_v2.py")), init_globals={
    "OUTPUT_NAME": "left_alone_holiday_house_v4",
    "BUILD_ART": architecture,
    "RENDER_ART": review,
})
