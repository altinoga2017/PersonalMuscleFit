"""Experimental clothed-surface MPFB elbow-motion preview, not a certified exercise."""
import bpy, math, os, json
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
out=Path(os.environ['MF_OUTPUT'])
bpy.ops.wm.open_mainfile(filepath=str(out/'defined.blend'))
body=next(o for o in bpy.context.scene.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers))
rig=next(m.object for m in body.modifiers if m.type=='ARMATURE')
# Local smoothing of skin weights around four joint families; retain top four.
groups={g.index:g for g in body.vertex_groups if g.name in {b.name for b in rig.data.bones if b.use_deform}}
adj=[set() for v in body.data.vertices]
for e in body.data.edges:
    a,b=e.vertices; adj[a].add(b); adj[b].add(a)
names=['upperarm01','lowerarm01','upperleg01','lowerleg01']
centers=[body.matrix_world.inverted() @ rig.matrix_world @ rig.data.bones[n+'.'+s].head_local for n in names for s in ['L','R']]
weights=[{g.group:g.weight for g in v.groups if g.group in groups and g.weight>0} for v in body.data.vertices]
for iteration in range(3):
    updated=[]
    for v in body.data.vertices:
        i=v.index; d=min((v.co-c).length for c in centers)
        blend=.24*max(0,1-d/.09)
        w={k:x*(1-blend) for k,x in weights[i].items()}
        if adj[i]:
            for j in adj[i]:
                for k,x in weights[j].items(): w[k]=w.get(k,0)+blend*x/len(adj[i])
        best=sorted(w.items(),key=lambda kv:-kv[1])[:4]
        total=sum(x for k,x in best)
        updated.append({k:x/total for k,x in best})
    weights=updated
for v in body.data.vertices:
    for g in list(v.groups):
        if g.group in groups: groups[g.group].remove([v.index])
    for k,w in weights[v.index].items(): groups[k].add([v.index],w,'REPLACE')
# Continuous clothing and regional muscle tint using vertex colors.
# Regional tint is an approximation, not anatomical segmentation.
def material(name):
    m=bpy.data.materials.new(name); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.65
    attr=m.node_tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name='StudioColor'
    m.node_tree.links.new(attr.outputs['Color'],p.inputs['Base Color'])
    return m
body.data.materials.clear()
body.data.materials.append(material('Studio surface'))
zs=[(body.matrix_world @ v.co).z for v in body.data.vertices]
lo,hi=min(zs),max(zs)
height=hi-lo
# Use spatial torso envelope and normalized height rather than pelvis bone names,
# which leave the central groin uncolored. Exclude hands by lateral position.
xs=[(body.matrix_world @ v.co).x for v in body.data.vertices]
mid=(min(xs)+max(xs))*.5
def smooth(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)
skin=(.38,.40,.43)
cloth=(.028,.047,.068)
colors=body.data.color_attributes.new(name='StudioColor',type='FLOAT_COLOR',domain='POINT')
body.data.color_attributes.active_color=colors
body.data.color_attributes.render_color_index=0
def paint(region=None):
    for v in body.data.vertices:
        p=body.matrix_world @ v.co
        h=(p.z-lo)/height
        x=abs(p.x-mid)/height
        # Continuous waistband and leg hems. The central pelvis is included.
        c=smooth(.345,.36,h)*(1-smooth(.585,.595,h))*(1-smooth(.15,.19,x))
        arm=sum(w for i,w in weights[v.index].items() if 'upperarm' in groups[i].name.lower())
        fore=sum(w for i,w in weights[v.index].items() if 'lowerarm' in groups[i].name.lower())
        leg=sum(w for i,w in weights[v.index].items() if 'upperleg' in groups[i].name.lower())
        mask={'curl':arm,'shoulder':arm*smooth(.73,.84,h),'squat':leg}.get(region,0)
        tint=min(.85,mask*.85)*(1-c)
        rgb=[(skin[k]*(1-c)+cloth[k]*c)*(1-tint)+(.65,.045,.025)[k]*tint for k in range(3)]
        colors.data[v.index].color=(*rgb,1)
    body.data.update()
paint()
for p in body.data.polygons:
    p.material_index=0; p.use_smooth=True
# Four independent motion studies. These remain previews, not validated exercise instruction.
scene=bpy.context.scene
scene.render.fps=30; scene.frame_start=1; scene.frame_end=91
def rotate_toward(pb, target, amount):
    rest=(pb.bone.tail_local-pb.bone.head_local).normalized()
    axis=rest.cross(Vector(target).normalized())
    if axis.length<1e-6: return Quaternion()
    local=pb.bone.matrix_local.to_3x3().inverted() @ axis.normalized()
    return Quaternion(local.normalized(),amount)
def export_motion(name, joints, duration=90, region=None, review=False):
    paint(region)
    scene.frame_end=duration+1
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=Quaternion()
    for frame in range(1,duration+2):
        t=(frame-1)/duration
        # cosine easing, identical initial/final pose and zero endpoint velocity
        phase=.5-.5*math.cos(2*math.pi*t)
        for bone,target,base,excursion in joints:
            pb=rig.pose.bones[bone]
            pb.rotation_quaternion=rotate_toward(pb,target,math.radians(base+excursion*phase))
            pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=bone)
    # Measure the deformed mesh across the entire clip, not the rest-pose rig.
    low=Vector((1e9,1e9,1e9)); high=-low
    for frame in range(1,duration+2,5):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        obj=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=obj.to_mesh()
        for v in mesh.vertices:
            p=obj.matrix_world @ v.co
            for k in range(3):
                low[k]=min(low[k],p[k]); high[k]=max(high[k],p[k])
        obj.to_mesh_clear()
    center=(low+high)*.5
    diameter=(high-low).length
    assert diameter>0 and math.isfinite(diameter)
    # Match the legacy viewer's proven conservative full-motion envelope.
    # Apply a common parent transform to body and rig without changing bind matrices.
    wrapper=bpy.data.objects.new('MuscleFitNormalizedRoot',None)
    scene.collection.objects.link(wrapper)
    roots=[o for o in (body,rig) if o.parent not in (body,rig)]
    saved=[(o,o.parent,o.matrix_world.copy(),o.matrix_parent_inverse.copy(),o.matrix_basis.copy()) for o in roots]
    for o,_,world,_,_ in saved:
        o.parent=wrapper; o.matrix_world=world
    scale=.78/diameter
    wrapper.matrix_world=Matrix.Translation(-center*scale) @ Matrix.Scale(scale,4)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); rig.select_set(True); wrapper.select_set(True)
    bpy.context.view_layer.objects.active=body
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',use_selection=True,export_animations=True,export_skins=True)
    (out/(name+'-bounds.json')).write_text(json.dumps({'min':list((low-center)*scale),'max':list((high-center)*scale),'diameter':diameter*scale,'frames':duration+1},indent=2))
    if review:
        # Render actual posed geometry from two directions with fixed framing.
        scene.render.engine='BLENDER_WORKBENCH'
        scene.render.resolution_x=600; scene.render.resolution_y=800
        scene.render.resolution_percentage=100
        scene.display.shading.light='STUDIO'
        scene.display.shading.color_type='VERTEX'
        scene.display.shading.show_shadows=True
        scene.display.shading.show_cavity=True
        scene.display.shading.cavity_type='BOTH'
        scene.display.shading.background_type='WORLD'
        scene.world.color=(.12,.12,.12)
        camdata=bpy.data.cameras.new('ReviewCamera')
        cam=bpy.data.objects.new('ReviewCamera',camdata)
        scene.collection.objects.link(cam); scene.camera=cam
        camdata.type='ORTHO'; camdata.ortho_scale=1.05
        for frame,label in [(1,'start'),(duration//2+1,'peak')]:
            scene.frame_set(frame)
            for az,angle in [('front',0),('threequarter',math.pi/4)]:
                cam.location=(math.sin(angle)*2,-math.cos(angle)*2,.12)
                cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
                scene.render.filepath=str(out/(name+'-'+label+'-'+az+'.png'))
                bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam,do_unlink=True)
        bpy.data.cameras.remove(camdata)
    wrapper.matrix_world=Matrix.Identity(4)
    for o,parent,world,inverse,basis in saved:
        o.parent=parent; o.matrix_parent_inverse=inverse; o.matrix_basis=basis
    bpy.data.objects.remove(wrapper,do_unlink=True)
    bpy.context.view_layer.update()
sides=['L','R']
# Bring upper arms toward the torso before elbow flexion.
neutral=[('upperarm01.'+s,(0,0,-1),35,0) for s in sides]
export_motion('mpfb-pilot',neutral+[('lowerarm01.'+s,(0,-.55,1),5,85) for s in sides],review=True)
export_motion('mpfb-curl-muscles',neutral+[('lowerarm01.'+s,(0,-.55,1),5,85) for s in sides],region='curl',review=True)
export_motion('mpfb-alternating',neutral+[('lowerarm01.L',(0,-.55,1),5,85),('lowerarm01.R',(0,-.55,1),90,-85)])
export_motion('mpfb-lateral',[('upperarm01.'+s,(0,0,-1),35,-35) for s in sides])
# Front raise uses a single shoulder rotation per arm.
export_motion('mpfb-front',[('upperarm01.'+s,(0,-1,0),0,70) for s in sides])
export_motion('mpfb-press',[('upperarm01.'+s,(0,0,1),25,45) for s in sides]+[('lowerarm01.'+s,(0,0,1),65,-55) for s in sides])
export_motion('mpfb-squat',[('upperleg01.'+s,(0,-1,0),0,55) for s in sides]+[('lowerleg01.'+s,(0,1,0),0,85) for s in sides])
export_motion('mpfb-curl-slow',neutral+[('lowerarm01.'+s,(0,-.55,1),5,85) for s in sides],duration=180)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'mpfb-pilot.blend'))
