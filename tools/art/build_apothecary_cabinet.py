"""Run inside Blender. Builds an isolated review scene; never clears existing scenes.
Source geometry uses metres, Z up, front -Y; GLB export converts to Y up.
"""
import bpy
import math
import os
import json
from mathutils import Vector

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = PROJECT + '/staging/containers/shared/apothecary_cabinet'
SOURCE = PROJECT + '/assets/source/containers/apothecary_cabinet'
os.makedirs(OUT, exist_ok=True)
os.makedirs(SOURCE, exist_ok=True)
if bpy.data.scenes.get('ApothecaryCabinet_Review'):
    raise RuntimeError('Review scene already exists; inspect it before rebuilding.')

scene = bpy.data.scenes.new('ApothecaryCabinet_Review')
bpy.context.window.scene = scene
asset = bpy.data.collections.new('ApothecaryCabinet_Asset')
scene.collection.children.link(asset)
studio = bpy.data.collections.new('ReviewStudio_NotExported')
scene.collection.children.link(studio)
root = bpy.data.objects.new('ApothecaryCabinet', None)
asset.objects.link(root)
root['asset_role'] = 'Empty apothecary cabinet; lower drawers decorative, not animated'
root['shelf_top_heights_m'] = [0.94, 1.44, 1.94]
root['front_axis_blender'] = '-Y'
root['status'] = 'visual prototype; gameplay integration pending'

bevel_type = next(i.identifier for i in bpy.types.Modifier.bl_rna.properties['type'].enum_items if i.identifier.lower() == 'bevel')
area_type = next(i.identifier for i in bpy.types.Light.bl_rna.properties['type'].enum_items if i.identifier.lower() == 'area')

def material(name, color, metallic=0.0, roughness=0.5, wood=False):
    m = bpy.data.materials.new('AC_' + name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Metallic'].default_value = metallic
    p.inputs['Roughness'].default_value = roughness
    m.diffuse_color = (*color, 1)
    if wood:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(PROJECT + '/assets/production/shared/textures/dark_wood/dark_wood_diff_1k.jpg', check_existing=True)
        m.node_tree.links.new(t.outputs['Color'], p.inputs['Base Color'])
    return m

wood = material('Walnut', (0.16, .065, .026), roughness=.48, wood=True)
edge = material('CarvedWarmWood', (.135, .054, .025), roughness=.42)
plum = material('AubergineInset', (.047, .023, .041), roughness=.7)
brass = material('AgedBrass', (.42, .245, .075), metallic=.78, roughness=.34)
dark = material('DrawerRecess', (.018, .009, .008), roughness=.8)

# All pieces are closed meshes. UVs use face projection with consistent metre scale.
def mesh(name, vertices, faces, mat, bevel=0.0, collection=None):
    me = bpy.data.meshes.new(name + '_Mesh')
    me.from_pydata(vertices, [], faces)
    me.update()
    me.validate()
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        axis = max(range(3), key=lambda a: abs(poly.normal[a]))
        axes = [a for a in range(3) if a != axis]
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v[axes[0]] * .8, v[axes[1]] * .8)
    ob = bpy.data.objects.new(name, me)
    (collection or asset).objects.link(ob)
    if collection is None:
        ob.parent = root
    ob.data.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new('Soft crafted edges', bevel_type)
        spans = [max(v[i] for v in vertices) - min(v[i] for v in vertices) for i in range(3)]
        mod.width = min(bevel, min(spans) * .2)
        mod.segments = 2
    return ob

def box(name, loc, size, mat=wood, bevel=.008, collection=None):
    x,y,z = loc
    a,b,c = (v/2 for v in size)
    vs = [(x+sx*a,y+sy*b,z+sz*c) for sx,sy,sz in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
    fs = [(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]
    return mesh(name,vs,fs,mat,bevel,collection)

def extrude_polygon(name, points, front, back, mat, bevel=.003):
    n = len(points)
    vs = [(x,front,z) for x,z in points] + [(x,back,z) for x,z in points]
    fs = [tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
    fs += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh(name,vs,fs,mat,bevel)

def band(name, rx, rz, spring, width, front, back, mat):
    steps=40
    outer=[(rx*math.cos(i*math.pi/steps),spring+rz*math.sin(i*math.pi/steps)) for i in range(steps+1)]
    inner=[((rx-width)*math.cos(i*math.pi/steps),spring+(rz-width)*math.sin(i*math.pi/steps)) for i in reversed(range(steps+1))]
    return extrude_polygon(name,outer+inner,front,back,mat,.003)

def rod(name, start, end, radius, mat=brass, sides=12):
    a,b=Vector(start),Vector(end)
    direction=(b-a).normalized()
    helper=Vector((0,0,1)) if abs(direction.z)<.9 else Vector((0,1,0))
    u=direction.cross(helper).normalized()*radius
    v=direction.cross(u).normalized()*radius
    vs=[tuple(p+math.cos(i*2*math.pi/sides)*u+math.sin(i*2*math.pi/sides)*v) for p in (a,b) for i in range(sides)]
    fs=[tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
    fs += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
    return mesh(name,vs,fs,mat,.002)

def star(name, x,z,r,y=-.354):
    points=[]
    for i in range(16):
        angle=math.pi/2+i*math.pi/8
        radius=r if i%4==0 else (r*.57 if i%2==0 else r*.2)
        points.append((x+radius*math.cos(angle),z+radius*math.sin(angle)))
    return extrude_polygon(name,points,y,y+.015,brass,.001)

# Solid lower carcass and recessed drawer fronts.
box('LowerCarcass',(0,0,.48),(2.2,.53,.78),dark)
box('PlinthFoot',(0,0,.07),(2.4,.65,.14),edge,.018)
box('PlinthMoulding',(0,-.005,.175),(2.32,.61,.07),wood,.012)
box('Countertop',(0,-.025,.89),(2.4,.68,.10),wood,.014)
box('CountertopBrassInlay',(0,-.368,.89),(2.25,.012,.014),brass,.002)
for row,z in enumerate((.36,.65)):
    for col,x in enumerate((-.72,0,.72)):
        stem=f'Drawer_{row+1}_{col+1}'
        box(stem,(x,-.292,z),(.68,.085,.245),wood,.012)
        box(stem+'_Inset',(x,-.338,z),(.54,.014,.16),edge,.009)
        for dx in (-.11,.11):
            rod(stem+'_HandleMount',(x+dx,-.35,z+.015),(x+dx,-.39,z+.015),.015)
        rod(stem+'_Handle',(x-.11,-.39,z+.015),(x+.11,-.39,z+.015),.014)
        box(stem+'_LabelPlate',(x,-.353,z-.055),(.13,.015,.033),brass,.004)

# Cabinet back and shallow barrel-arched pediment.
back_points=[(-1.12,.94),(1.12,.94),(1.12,2.4)]
back_points += [(1.12*math.cos(i*math.pi/40),2.4+.43*math.sin(i*math.pi/40)) for i in range(1,41)]
extrude_polygon('ArchedBack',back_points,.235,.295,wood,.005)
box('RecessedPlumBacking',(0,.222,1.65),(2.04,.02,1.4),plum,.003)
for x in (-.69,-.345,0,.345,.69):
    box('BackPanelBatten',(x,.205,1.65),(.012,.012,1.4),edge,.002)
for side,x in [('Left',-1.1),('Right',1.1)]:
    box(side+'Side',(x,.015,1.67),(.14,.56,1.56),wood,.009)
    box(side+'FrontPilaster',(x,-.302,1.65),(.18,.11,1.49),edge,.012)
    for dx in (-.052,0,.052):
        box(side+'Fluting',(x+dx,-.363,1.68),(.012,.016,1.14),wood,.004)
    box(side+'Capital',(x,-.3,2.39),(.24,.16,.12),wood,.014)
    box(side+'ColumnFoot',(x,-.3,1.0),(.22,.15,.12),wood,.012)
    star(side+'SmallStar',x,2.23,.053,-.373)

# Three usable levels, including countertop; front edges stay low for picking.
for i,z in enumerate((1.415,1.915),start=1):
    box(f'PotionShelf_{i}',(0,-.005,z),(2.06,.48,.05),wood,.006)
    box(f'Shelf_{i}_Lip',(0,-.25,z+.005),(2.07,.025,.065),edge,.005)
    box(f'Shelf_{i}_FineInlay',(0,-.266,z+.011),(1.96,.008,.009),brass,.001)
    # Wood brackets beneath the shelf, outside the central item placement space.
    for x in (-.93,.93):
        points=[(x-.035,z-.025),(x+.035,z-.025),(x+.035,z-.16),(x-.035,z-.11)]
        extrude_polygon(f'Shelf_{i}_Bracket',points,-.20,.19,edge,.006)

band('ArchedCrown',1.23,.54,2.38,.15,-.355,.31,wood)
band('ArchGoldOuterLine',1.207,.517,2.38,.012,-.368,-.353,brass)
band('ArchInnerMoulding',1.075,.385,2.38,.035,-.368,-.34,edge)
# Solid curved backing puts all three stars directly against wood.
crown_points=[(-1.10,2.34),(1.10,2.34),(1.10,2.38)]
crown_points += [(1.10*math.cos(i*math.pi/48),2.38+.42*math.sin(i*math.pi/48)) for i in range(1,49)]
extrude_polygon('CrownWoodBacking',crown_points,-.371,-.25,wood,.002)
# Central jewel-like ornament, deliberately non-emissive.
star('CrownCompass',0,2.65,.11,-.385)
for x in (-.44,.44):
    star('CrownSmallCompass',x,2.62,.045,-.385)
# Three blank brass sign plates; readable text will be supplied by Godot.
for x in (-.67,0,.67):
    box('ShelfCategoryPlate',(x,-.274,1.913),(.22,.025,.065),brass,.008)
    box('ShelfCategoryPlateInset',(x,-.289,1.913),(.18,.007,.043),plum,.004)

# Presentation only. Never exported as part of the cabinet.
floor=material('StudioFloor',(.065,.075,.079),roughness=.85)
box('ReviewGround',(0,0,-.055),(200,200,.1),floor,0,studio)
world=bpy.data.worlds.new('CabinetReviewWorld')
world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs['Color'].default_value=(.17,.20,.27,1)
bg.inputs['Strength'].default_value=.4
scene.world=world

def aim(ob,point):
    ob.rotation_euler=(Vector(point)-ob.location).to_track_quat('-Z','Y').to_euler()

def area(name,pos,power,color,size):
    data=bpy.data.lights.new(name,area_type)
    data.energy=power
    data.color=color
    data.size=size
    ob=bpy.data.objects.new(name,data)
    studio.objects.link(ob)
    ob.location=pos
    aim(ob,(0,0,1.45))

area('WarmKey',(-3,-4,5),650,(1,.79,.60),4)
area('CoolFill',(3,-2,3),450,(.67,.78,1),3)
area('TopRim',(1,2,4.5),850,(1,.75,.43),2.5)
data=bpy.data.cameras.new('CabinetReviewCamera')
cam=bpy.data.objects.new('CabinetReviewCamera',data)
studio.objects.link(cam)
cam.location=(3.5,-6.2,3.0)
aim(cam,(0,0,1.43))
data.lens=54
scene.camera=cam
scene.render.resolution_x=960
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.image_settings.file_format=next(i.identifier for i in scene.render.image_settings.bl_rna.properties['file_format'].enum_items if i.identifier.lower()=='png')
scene.render.filepath=OUT+'/apothecary_cabinet_preview.png'

# Export evaluated bevel geometry with only our asset selected.
for ob in bpy.context.view_layer.objects:
    ob.select_set(False)
for ob in asset.objects:
    ob.select_set(True)
bpy.context.view_layer.objects.active=root
export_props=bpy.ops.export_scene.gltf.get_rna_type().properties
# GLB is the exporter's default; no hard-coded enum assignment is necessary.
bpy.ops.export_scene.gltf(filepath=OUT+'/apothecary_cabinet.glb',use_selection=True,use_active_scene=True,export_apply=True,export_extras=True,export_cameras=False,export_lights=False)

# Save a separate copy; retain the user's original scene and do not take over its save path.
for image in bpy.data.images:
    if image.source == 'FILE' and image.filepath and 'dark_wood_diff' in image.filepath:
        image.pack()
bpy.ops.wm.save_as_mainfile(filepath=SOURCE+'/apothecary_cabinet.blend',copy=True)

# Geometry audit on evaluated render geometry.
import bmesh
stats={'mesh_objects':0,'triangles':0,'boundary_edges':0,'nonmanifold_edges':0,'degenerate_faces':0,'materials':set(),'shelf_top_heights_m':[.94,1.44,1.94]}
coords=[]
depsgraph=bpy.context.evaluated_depsgraph_get()
for ob in asset.objects:
    if ob.type!='MESH': continue
    stats['mesh_objects']+=1
    ev=ob.evaluated_get(depsgraph)
    me=ev.to_mesh()
    me.calc_loop_triangles()
    stats['triangles']+=len(me.loop_triangles)
    stats['materials'].update(m.name for m in me.materials if m)
    coords.extend(ob.matrix_world@v.co for v in me.vertices)
    bm=bmesh.new()
    bm.from_mesh(me)
    stats['boundary_edges']+=sum(e.is_boundary for e in bm.edges)
    stats['nonmanifold_edges']+=sum(not e.is_manifold for e in bm.edges)
    stats['degenerate_faces']+=sum(f.calc_area()<1e-10 for f in bm.faces)
    bm.free()
    ev.to_mesh_clear()
stats['materials']=sorted(stats['materials'])
stats['bounds_min']=[min(v[i] for v in coords) for i in range(3)]
stats['bounds_max']=[max(v[i] for v in coords) for i in range(3)]
stats['dimensions_m']=[stats['bounds_max'][i]-stats['bounds_min'][i] for i in range(3)]
stats['engine_validation']='pending'
stats['collision']='not exported; use simple furniture collision when integrating'
with open(OUT+'/geometry_audit.json','w') as f: json.dump(stats,f,indent=2)
print(json.dumps(stats,indent=2))
print('Created cabinet and exported GLB; original scene preserved. Rendering is a separate step.')
