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
# Material-only sportswear preview. Actual garment mesh is a separate task.
def material(name,color):
    m=bpy.data.materials.new(name); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=.78
    return m
body.data.materials.clear()
for name,col in [('Neutral',(.38,.40,.42)),('Sportswear surface',(.035,.055,.075)),('Upper arm preview',(.52,.035,.028))]:
    body.data.materials.append(material(name,col))
zs=[(body.matrix_world @ v.co).z for v in body.data.vertices]
lo,hi=min(zs),max(zs)
for p in body.data.polygons:
    xyz=body.matrix_world @ p.center
    h=(xyz.z-lo)/(hi-lo)
    # Restrict shorts to pelvis and upper legs; height alone also colors hands.
    pelvis_leg = 0.0
    for vi in p.vertices:
        pelvis_leg += sum(w for idx,w in weights[vi].items()
            if any(token in groups[idx].name.lower() for token in ('pelvis','hip','upperleg','lowerleg','spine01')))
    pelvis_leg /= len(p.vertices)
    p.material_index=1 if .36<h<.585 and pelvis_leg>.45 else 0
    p.use_smooth=True
# Intentionally omit anatomical highlight until masks are validated.
# Four independent motion studies. These remain previews, not validated exercise instruction.
scene=bpy.context.scene
scene.render.fps=30; scene.frame_start=1; scene.frame_end=91
def rotate_toward(pb, target, amount):
    rest=(pb.bone.tail_local-pb.bone.head_local).normalized()
    axis=rest.cross(Vector(target).normalized())
    if axis.length<1e-6: return Quaternion()
    local=pb.bone.matrix_local.to_3x3().inverted() @ axis.normalized()
    return Quaternion(local.normalized(),amount)
def export_motion(name, joints, duration=90):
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
    scale=.68/diameter
    wrapper.matrix_world=Matrix.Translation(-center*scale) @ Matrix.Scale(scale,4)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); rig.select_set(True); wrapper.select_set(True)
    bpy.context.view_layer.objects.active=body
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',use_selection=True,export_animations=True,export_skins=True)
    (out/(name+'-bounds.json')).write_text(json.dumps({'min':list((low-center)*scale),'max':list((high-center)*scale),'diameter':diameter*scale,'frames':duration+1},indent=2))
    wrapper.matrix_world=Matrix.Identity(4)
    for o,parent,world,inverse,basis in saved:
        o.parent=parent; o.matrix_parent_inverse=inverse; o.matrix_basis=basis
    bpy.data.objects.remove(wrapper,do_unlink=True)
    bpy.context.view_layer.update()
sides=['L','R']
# Bring upper arms toward the torso before elbow flexion.
neutral=[('upperarm01.'+s,(0,0,-1),20,0) for s in sides]
export_motion('mpfb-pilot',neutral+[('lowerarm01.'+s,(0,-.55,1),5,85) for s in sides])
export_motion('mpfb-alternating',neutral+[('lowerarm01.L',(0,-.55,1),5,85),('lowerarm01.R',(0,-.55,1),90,-85)])
export_motion('mpfb-lateral',[('upperarm01.'+s,(0,0,-1),35,-35) for s in sides])
# Front raise uses a single shoulder rotation per arm.
export_motion('mpfb-front',[('upperarm01.'+s,(0,-1,0),0,70) for s in sides])
export_motion('mpfb-press',[('upperarm01.'+s,(0,0,1),25,45) for s in sides]+[('lowerarm01.'+s,(0,0,1),65,-55) for s in sides])
export_motion('mpfb-squat',[('upperleg01.'+s,(0,-1,0),0,55) for s in sides]+[('lowerleg01.'+s,(0,1,0),0,85) for s in sides])
export_motion('mpfb-curl-slow',neutral+[('lowerarm01.'+s,(0,-.55,1),5,85) for s in sides],duration=180)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'mpfb-pilot.blend'))
