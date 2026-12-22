"""Run on a fresh Save As copy of the approved shape, never on the blank."""
import bpy
import math
import numpy as np
from pathlib import Path

file = Path(bpy.data.filepath)
assert file.name == 'dragonfire_elixir_finish.blend'
out = file.parent / 'finish'
out.mkdir(exist_ok=True)
s = bpy.context.scene
root = bpy.data.objects['DE_Root']
meshes = [o for o in root.children if o.type == 'MESH']
assert len(meshes) == 12 and [o.data.body for o in root.children if o.type == 'FONT'] == ['FIRE']
tau = math.tau

def unwrap(o):
    m = o.data
    uv = (m.uv_layers.active or m.uv_layers.new()).data
    vs = m.vertices
    label = o.name.startswith(('Label_Parch', 'Label_Flame'))
    lathe = o.name.startswith(('Closure_Cork', 'Vessel_Body'))
    ring = o.name.startswith(('Closure_Brass','Vessel_Foot','Vessel_FriezeBand'))
    if lathe:
        n, top = (64, 36) if o.name.startswith('Closure') else (128, 232)
        # Conformal cylinder: integrate profile length / radius, not height.
        t = [0.0]
        for i in range(top):
            a,b = (vs[1+n*j].co for j in (i,i+1))
            t.append(t[-1]+(b-a).length/((a.x+b.x)*math.pi))
        t = [.06 + v*.98 for v in t]
        assert t[-1] < .82
    elif ring:
        n, stride, inside = (96,15,12) if o.name.startswith('Closure') else (128,20,10)
        t = [0.0]
        for j in range(stride):
            a,b = (vs[(inside+j+k)%stride].co for k in (0,1))
            t.append(t[-1]+(b-a).length/((a.x+b.x)*math.pi))
    elif not label:
        # Swept ribs: split down buried edge; repeated frieze modules share grain.
        count = 41 if 'Arcade' in o.name else len(vs)//7
        path = [vs[i*7+3].co for i in range(count)]
        lengths = [0.0]
        for a,b in zip(path,path[1:]+path[:1]):
            lengths.append(lengths[-1]+(b-a).length)
        xsec = [0.0]
        for j in range(7):
            xsec.append(xsec[-1]+(vs[j].co-vs[(j+1)%7].co).length)
    edges = {}
    for f in m.polygons:
        ids = list(f.vertices)
        if label:
            coords = []
            for i in ids:
                x,y,z = vs[i].co
                coords.append((.5+math.atan2(x,.00080674-y)*.061/.08,.5+(z+(.0275 if 'Parch' in o.name else -.006))/.08))
        elif lathe:
            rows = [(i-1)//n for i in ids]
            if min(rows)<0 or min(rows)>=top:
                cx = .23 if min(rows)<0 else .72
                coords = [(cx+vs[i].co.x/.38,.89+(vs[i].co.y-.00080674)/.38) for i in ids]
            else:
                cols = [(i-1-n//4)%n for i in ids]
                coords = [(.01+.98*((c or n) if max(cols)==n-1 else c)/n,t[r]) for c,r in zip(cols,rows)]
        elif ring:
            cols = [(i//stride-n//4)%n for i in ids]
            rows = [(i-inside)%stride for i in ids]
            coords = [(((c or n) if max(cols)==n-1 else c)/n,t[(r or stride) if max(rows)==stride-1 else r]) for c,r in zip(cols,rows)]
        elif len(ids)==7:
            coords = [(.5+.09*math.cos(i*tau/7),.8+.09*math.sin(i*tau/7)) for i in ids]
        else:
            cols = [(i//7)%count for i in ids]
            rows = [i%7 for i in ids]
            scale = lengths[count if 'Border' in o.name else count-1]
            coords = [(lengths[(c or count) if max(cols)==count-1 and min(cols)==0 else c]/scale,xsec[(r or 7) if max(rows)==6 else r]/scale) for c,r in zip(cols,rows)]
        for l,p in zip(f.loop_indices,coords):
            uv[l].uv = p
            edge = m.loops[l].edge_index
            ends = dict(zip(ids,coords))
            pair = tuple(ends[i] for i in m.edges[edge].vertices)
            m.edges[edge].use_seam = edges.setdefault(edge,pair)!=pair
    m.update()

for obj in meshes:
    unwrap(obj)
    if 'Flame' in obj.name:
        # Seat paint against ceramic, keeping original split outline.
        obj.modifiers[0].offset = -1
        for v in obj.data.vertices:
            v.co.y += .00053
        obj.modifiers[0].thickness = .00032
for obj in root.children:
    obj['untextured_shape_preview'] = False

# Periodic, multiscale grain. Same seed and tile edges for every rebuild.
rng = np.random.default_rng(143)
N = 1024

def grain(rows,cols):
    a = rng.normal(size=(rows,cols))
    for axis,n in enumerate((rows,cols)):
        x = np.arange(N)*n/N
        ix = x.astype(int)
        u = (x-ix).reshape((-1,1) if axis==0 else (1,-1))
        a = a.take(ix,axis)*(1-u)+a.take((ix+1)%n,axis)*u
    return a

fine = grain(768,768)
cloud = grain(32,32)*.45+grain(90,90)*.35+fine*.2
pores = grain(110,64)*.6+grain(320,180)*.4
maps = {'Glaze': .53+.14*cloud+.07*fine-.21*(fine>2.2),
        'Cork': .59+.19*pores+.08*fine-.36*(pores<-.6),
        'Paper': .55+.14*cloud+.08*grain(680,128)+.06*fine,
        'Brass': .5+.12*cloud+.085*grain(520,28)+.15*(fine>2)}
images = {}
for key,a in maps.items():
    img = bpy.data.images.new('DE_'+key,N,N,alpha=False)
    img.colorspace_settings.name = 'Non-Color'
    rgba = np.ones((N,N,4),dtype=np.float32)
    rgba[:,:,:3] = a.clip(0,1)[:,:,None]
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    img.pack()
    images[key] = img

for mat in {o.active_material for o in root.children}:
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    mat.name = mat.name.replace('Shape','Finish')
    mat['final_finish_applied'] = True
    mat['asset_role'] = 'shop display'
    def node(kind,x,y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = x,y
        return n
    link = tree.links.new
    if 'Ink' in mat.name:
        shader.inputs['Roughness'].default_value = .74
        continue
    key = next((k for k in ('Cork','Brass') if k in mat.name),'Paper' if 'Label' in mat.name else 'Glaze')
    tex = node('TexImage',-1070,220)
    tex.image = images[key]
    base = mat.diffuse_color[:3]
    strength,rough,bump = {'Glaze':(.32,.33,.000032),'Cork':(.85,.78,.00026),'Brass':(.51,.34,.000072),'Paper':(.26,.71,.000044)}[key]
    if 'Flame' in mat.name:
        strength,rough,bump = .17,.52,.000016
    ramp = node('ValToRGB',-685,330)
    for el,mult in zip(ramp.color_ramp.elements,(1-strength,1+strength)):
        el.color = (*(c*mult for c in base),1)
    link(tex.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],shader.inputs['Base Color'])
    relief = node('Bump',-385,-310)
    relief.inputs['Strength'].default_value = .38
    relief.inputs['Distance'].default_value = bump
    link(tex.outputs[0],relief.inputs['Height'])
    link(relief.outputs[0],shader.inputs['Normal'])
    gloss = node('MapRange',-660,-80)
    gloss.inputs[3].default_value = rough+.16
    gloss.inputs[4].default_value = rough-.14
    link(tex.outputs[0],gloss.inputs[0])
    link(gloss.outputs[0],shader.inputs['Roughness'])
    shader.inputs['Metallic'].default_value = .88 if key=='Brass' else 0
    if key=='Glaze':
        shader.inputs['Coat Weight'].default_value = .26
        shader.inputs['Coat Roughness'].default_value = .30
        shader.inputs['Transmission Weight'].default_value = 0
        shader.inputs['Alpha'].default_value = 1

root['stage'] = 'Satin display finish — pending review'
root['finish'] = 'Opaque satin ceramic, brass, cork, painted amber mark, parchment'
s.cycles.samples = 28
s.render.resolution_x,s.render.resolution_y = 800,960
s.view_settings.exposure = -.18
s.camera = bpy.data.objects['DE_Cam_Front']
s.render.filepath = '//finish/front.png'
for o in bpy.data.collections['DE_PreviewStudio'].objects:
    o.hide_set(True)
    if o.type=='MESH': o.hide_render=True
# Match the approved orthographic review background without rerendering shape files.
world = s.world.node_tree
if not any(n.type=='MIX_SHADER' for n in world.nodes):
    ambient = next(n for n in world.nodes if n.type=='BACKGROUND')
    output = next(n for n in world.nodes if n.type=='OUTPUT_WORLD')
    camera = world.nodes.new('ShaderNodeBackground')
    camera.inputs[0].default_value = (*(((v/255+.055)/1.055)**2.4 for v in (234,212,181)),1)
    camera.inputs[1].default_value = 3.8
    mix = world.nodes.new('ShaderNodeMixShader')
    world.links.new(world.nodes.new('ShaderNodeLightPath').outputs[0],mix.inputs[0])
    world.links.new(ambient.outputs[0],mix.inputs[1])
    world.links.new(camera.outputs[0],mix.inputs[2])
    world.links.new(mix.outputs[0],output.inputs[0])
assert all(i.packed_file for i in images.values())
print('FINISH_READY')
