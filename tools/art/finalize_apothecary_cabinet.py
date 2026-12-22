"""Run after the builder in Blender. Repairs thin bevels and exports a joined runtime mesh."""
import bpy, bmesh, json, os
from mathutils import Vector
P=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
O=P+'/staging/containers/shared/apothecary_cabinet'
s=bpy.data.scenes['ApothecaryCabinet_Review']
bpy.context.window.scene=s
collection=bpy.data.collections['ApothecaryCabinet_Asset']
root=bpy.data.objects['ApothecaryCabinet']
for ob in collection.objects:
    if ob.type!='MESH': continue
    for mod in ob.modifiers:
        if mod.type=='BEVEL':
            mod.width=min(mod.width,min(ob.dimensions)*.2)
# Evaluate into one runtime object; retain source pieces in the editable scene.
s.view_layers.update()
dg=bpy.context.evaluated_depsgraph_get()
verts=[]; faces=[]; mats=[]; mat_ids=[]; uvs=[]
stats={'source_mesh_objects':0,'boundary_edges':0,'nonmanifold_edges':0,'degenerate_faces':0}
for ob in collection.objects:
    if ob.type!='MESH': continue
    stats['source_mesh_objects']+=1
    ev=ob.evaluated_get(dg); me=ev.to_mesh()
    bm=bmesh.new(); bm.from_mesh(me)
    stats['boundary_edges']+=sum(e.is_boundary for e in bm.edges)
    stats['nonmanifold_edges']+=sum(not e.is_manifold for e in bm.edges)
    stats['degenerate_faces']+=sum(f.calc_area()<1e-10 for f in bm.faces)
    bm.free()
    offset=len(verts)
    verts.extend(tuple(ob.matrix_world@v.co) for v in me.vertices)
    for p in me.polygons:
        faces.append(tuple(offset+i for i in p.vertices))
        material=me.materials[p.material_index]
        if material not in mats: mats.append(material)
        mat_ids.append(mats.index(material))
        uvs.extend(tuple(me.uv_layers.active.data[i].uv) for i in p.loop_indices)
    ev.to_mesh_clear()
assert stats['degenerate_faces']==0,stats
assert stats['nonmanifold_edges']==0,stats
runtime=bpy.data.collections.new('RuntimeExport_Temporary')
s.collection.children.link(runtime)
me=bpy.data.meshes.new('CabinetRuntimeMesh')
me.from_pydata(verts,[],faces); me.update()
for mat in mats: me.materials.append(mat)
uv=me.uv_layers.new(name='UVMap')
for i,coord in enumerate(uvs): uv.data[i].uv=coord
for poly,mi in zip(me.polygons,mat_ids): poly.material_index=mi
ob=bpy.data.objects.new('ApothecaryCabinet_Runtime',me)
runtime.objects.link(ob)
ob['shelf_top_heights_m']=[.94,1.44,1.94]
for item in bpy.context.view_layer.objects: item.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active=ob
bpy.ops.export_scene.gltf(filepath=O+'/apothecary_cabinet.glb',use_selection=True,use_active_scene=True,export_apply=True,export_extras=True,export_cameras=False,export_lights=False)
me.calc_loop_triangles()
stats.update({'runtime_mesh_objects':1,'triangles':len(me.loop_triangles),'materials':[m.name for m in mats],'shelf_top_heights_m':[.94,1.44,1.94],'engine_validation':'pending','collision':'not included; gameplay wrapper pending'})
stats['bounds_min']=[min(v[i] for v in verts) for i in range(3)]
stats['bounds_max']=[max(v[i] for v in verts) for i in range(3)]
stats['dimensions_m']=[stats['bounds_max'][i]-stats['bounds_min'][i] for i in range(3)]
bpy.data.objects.remove(ob,do_unlink=True)
bpy.data.meshes.remove(me)
bpy.data.collections.remove(runtime)
for item in collection.objects: item.select_set(True)
bpy.context.view_layer.objects.active=root
# Exclude DCC source files from Godot import.
with open(P+'/assets/source/.gdignore','a'): pass
bpy.ops.wm.save_as_mainfile(filepath=P+'/assets/source/containers/apothecary_cabinet/apothecary_cabinet.blend',copy=True)
with open(O+'/geometry_audit.json','w') as f: json.dump(stats,f,indent=2)
print(json.dumps(stats,indent=2))
