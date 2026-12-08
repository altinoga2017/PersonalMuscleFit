"""Experimental clothed-surface MPFB elbow-motion preview, not a certified exercise."""
import bpy, math, os, json
from pathlib import Path
from mathutils import Vector, Quaternion
out=Path(os.environ['MF_OUTPUT'])
bpy.ops.wm.open_mainfile(filepath=str(out/'athletic.blend'))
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
        blend=.38*max(0,1-d/.11)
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
for name,col in [('Neutral',(.26,.30,.34)),('Sportswear surface',(.025,.045,.06)),('Upper arm preview',(.52,.035,.028))]:
    body.data.materials.append(material(name,col))
zs=[(body.matrix_world @ v.co).z for v in body.data.vertices]
lo,hi=min(zs),max(zs)
for p in body.data.polygons:
    xyz=body.matrix_world @ p.center
    h=(xyz.z-lo)/(hi-lo)
    p.material_index=1 if .32<h<.60 else 0
    p.use_smooth=True
# Intentionally omit anatomical highlight until masks are validated.
scene=bpy.context.scene; scene.render.fps=30; scene.frame_start=1; scene.frame_end=61
for pb in rig.pose.bones:
    pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=Quaternion()
for side in ['L','R']:
    pb=rig.pose.bones['lowerarm01.'+side]
    # Derive flexion axis from forearm rest direction and upward/front target.
    rest=pb.bone.tail_local-pb.bone.head_local
    target=Vector((0,-.55,1))
    axis=rest.normalized().cross(target.normalized()).normalized()
    local=pb.bone.matrix_local.to_3x3().inverted() @ axis
    for frame in [1,16,31,46,61]:
        amount=math.radians(65)*(.5-.5*math.cos(2*math.pi*(frame-1)/60))
        pb.rotation_quaternion=Quaternion(local.normalized(),amount)
        pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=pb.name)
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); rig.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(out/'mpfb-pilot.glb'),export_format='GLB',use_selection=True,export_animations=True,export_skins=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'mpfb-pilot.blend'))
