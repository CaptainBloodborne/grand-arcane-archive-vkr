"""Run in Blender after raw GLB import into CelestialGlobe_Review.
Preserve original data; remove malformed pedestal ornaments between sun/moon medallions.
"""
import bpy, math, os, json
from mathutils import Vector
P=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
s=bpy.data.scenes['CelestialGlobe_Review']
bpy.context.window.scene=s
assert not bpy.data.objects.get('CelestialGlobe_Clean'), 'Clean globe already exists'
raw=next(o for o in s.objects if o.type=='MESH')
raw.name='CelestialGlobe_Raw'
clean=raw.copy(); clean.data=raw.data.copy(); clean.name='CelestialGlobe_Clean'
s.collection.objects.link(clean)
raw.hide_set(True); raw.hide_render=True
# Original material and its texture nodes remain untouched.
wood=bpy.data.materials.new('Globe_CleanWalnutBand'); wood.use_nodes=True
p=next(n for n in wood.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
p.inputs['Base Color'].default_value=(.072,.039,.019,1)
p.inputs['Roughness'].default_value=.43
clean.data.materials.append(wood)
new_index=len(clean.data.materials)-1

def angle_distance(a,b):
    return abs((a-b+math.pi)%(2*math.pi)-math.pi)

def protected(co,margin=0):
    # Six original medallions: sun centered front/back, flanked by crescent moons.
    a=math.atan2(co.x,-co.y)
    for center,width in [(0,12),(30,10),(-30,10),(180,12),(150,10),(-150,10)]:
        if angle_distance(a,math.radians(center))<math.radians(width+margin): return True
    return False

changed=0
for v in clean.data.vertices:
    co=v.co
    r=math.hypot(co.x,co.y)
    if .024<co.z<.086 and r>.19 and not protected(co,1):
        # Replace lumpy relief with the underlying tapered pedestal profile.
        target=.239-.28*co.z
        co.x*=target/r; co.y*=target/r
        changed+=1
for f in clean.data.polygons:
    center=sum((clean.data.vertices[i].co for i in f.vertices),Vector())/len(f.vertices)
    if .024<center.z<.086 and math.hypot(center.x,center.y)>.19 and not protected(center,1):
        f.material_index=new_index
    f.use_smooth=True
clean.data.update()
# Imported split normals otherwise retain the silhouette of removed ornaments.
normals=[tuple(n.vector) for n in clean.data.corner_normals]
for f in clean.data.polygons:
    if f.material_index==new_index:
        for li in f.loop_indices:
            co=clean.data.vertices[clean.data.loops[li].vertex_index].co
            radial=Vector((co.x,co.y,0)).normalized()
            normals[li]=tuple(Vector((radial.x,radial.y,.28)).normalized())
clean.data.normals_split_custom_set(normals)
clean.data.update()
assert changed>0
# Protected ornament vertices must remain exactly as imported before uniform scaling.
for before,after in zip(raw.data.vertices,clean.data.vertices):
    if protected(before.co,1):
        assert (before.co-after.co).length<1e-7
# Normalize 1 m source to a 45 cm tabletop prop, with geometry at bottom-center origin.
for v in clean.data.vertices: v.co*=.45
clean.data.update()
clean['source']='Tripo Studio user-provided GLB; raw file preserved'
clean['cleanup']='Removed intermediate base relief outside protected sun/moon sectors; new walnut band material'
clean['height_m']=.45
for o in bpy.context.selected_objects: o.select_set(False)
clean.select_set(True); bpy.context.view_layer.objects.active=clean
print('Clean copy created; changed vertices:',changed)
