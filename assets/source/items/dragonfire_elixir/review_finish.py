"""Render review views from finish copy. Temporary grid never saved."""
from pathlib import Path
import bpy

s = bpy.context.scene
out = Path(bpy.data.filepath).parent / 'finish'
root = bpy.data.objects['DE_Root']
assert root['stage'].startswith('Satin')
assert all(o.data.uv_layers.active for o in root.children if o.type == 'MESH')
assert [o.data.body for o in root.children if o.type == 'FONT'] == ['FIRE']
assert all(n.image.packed_file for o in root.children for n in o.active_material.node_tree.nodes if n.type == 'TEX_IMAGE')

def view(camera, name, w=800, h=960):
    s.camera = bpy.data.objects['DE_Cam_'+camera]
    s.render.resolution_x, s.render.resolution_y = w,h
    s.render.filepath = str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)

view('Front','front')
view('Front','thumbnail',128,128)
view('Back','back')
view('Side','side')
cam = bpy.data.objects['DE_Cam_ThreeQuarter']
lens = cam.data.lens
cam.data.lens = 164
view('ThreeQuarter','hero')
cam.data.lens = lens
checker = bpy.data.images.new('Review only',1024,1024)
checker.generated_type = 'UV_GRID'
saved = []
try:
    for mat in {o.active_material for o in root.children if o.type=='MESH'}:
        tree = mat.node_tree
        bsdf = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        color = bsdf.inputs['Base Color']
        prev = color.links[0].from_socket if color.links else None
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = checker
        saved.append((tree,tex,color,prev))
        tree.links.new(tex.outputs[0],color)
    view('Front','grid_front',600,720)
    view('Back','grid_back',600,720)
finally:
    for tree,tex,color,prev in saved:
        tree.nodes.remove(tex)
        if prev: tree.links.new(prev,color)
    bpy.data.images.remove(checker)
    s.camera = bpy.data.objects['DE_Cam_Front']
    s.render.resolution_x,s.render.resolution_y = 800,960
    s.render.filepath = '//finish/front.png'
print('REVIEW PASS')
