"""Generate candidates after MPFB extension registration."""
import bpy, sys, json, math, os
from pathlib import Path
from mathutils import Vector, Quaternion
from importlib import import_module
module = os.environ['MF_MPFB_MODULE']
HumanService = import_module(module + '.services.humanservice').HumanService
TargetService = import_module(module + '.services.targetservice').TargetService
out = Path(os.environ["MF_OUTPUT"])
out.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for name, muscle, weight in [('athletic', .82, .38), ('defined', .95, .30)]:
    macro = TargetService.get_default_macro_info_dict()
    macro.update(gender=1.0, age=.5, muscle=muscle, weight=weight)
    body = HumanService.create_human(macro_detail_dict=macro, scale=.1)
    rig = HumanService.add_builtin_rig(body, 'default')
    if rig is None: raise RuntimeError('Missing rig')
    TargetService.bake_targets(body)
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    bpy.context.view_layer.objects.active=body
    for mod in list(body.modifiers):
        if mod.type=='MASK': bpy.ops.object.modifier_apply(modifier=mod.name)
    deform={b.name for b in rig.data.bones if b.use_deform}
    groups={g.index:g for g in body.vertex_groups if g.name in deform}
    for vert in body.data.vertices:
        weights=sorted([(g.group,g.weight) for g in vert.groups if g.group in groups and g.weight>0],key=lambda x:-x[1])
        if not weights: raise RuntimeError('Unweighted vertex '+str(vert.index))
        total=sum(w for _,w in weights[:4])
        for idx,w in weights: groups[idx].remove([vert.index])
        for idx,w in weights[:4]: groups[idx].add([vert.index],w/total,'REPLACE')
    for p in body.data.polygons: p.use_smooth=True
    body.data.materials.clear()
    mat=bpy.data.materials.new('Neutral athletic review')
    mat.diffuse_color=(.45,.49,.53,1)
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(.45,.49,.53,1)
    bsdf.inputs['Roughness'].default_value=.75
    body.data.materials.append(mat)
    for p in body.data.polygons: p.material_index=0
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True); rig.select_set(True)
    bpy.context.view_layer.objects.active=body
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',use_selection=True,export_animations=False,export_skins=True)
    report={'name':name,'vertices':len(body.data.vertices),'polygons':len(body.data.polygons),'bones':[{'name':b.name,'parent':b.parent.name if b.parent else None,'head':list(b.head_local),'tail':list(b.tail_local)} for b in rig.data.bones],'macro':macro,'source_commit':os.environ['MF_MPFB_REV'],'asset_license':'CC0-1.0'}
    (out/(name+'.json')).write_text(json.dumps(report,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')))
    # Standalone joint stress tests, not instructional exercise clips.
    from mathutils import Quaternion
    def pose_joint(bone_name, axis, angle):
        pb = rig.pose.bones[bone_name]
        local_axis = pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis)
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = Quaternion(local_axis.normalized(), math.radians(angle))
    def reset_pose():
        for pb in rig.pose.bones:
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion()
        bpy.context.view_layer.update()
    def vertices():
        bpy.context.view_layer.update()
        obj = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = obj.to_mesh()
        coords = [v.co.copy() for v in mesh.vertices]
        obj.to_mesh_clear()
        return coords
    reset_pose()
    rest = vertices()
    edges = [(e.vertices[0],e.vertices[1]) for e in body.data.edges]
    tests = {'elbow': ('lowerarm01.L',(0,1,0),85),
             'shoulder': ('upperarm01.L',(0,1,0),65),
             'hip': ('upperleg01.L',(1,0,0),70),
             'knee': ('lowerleg01.L',(1,0,0),90)}
    results = {}
    for label, (bone, axis, angle) in tests.items():
        reset_pose()
        pose_joint(bone,axis,angle)
        posed=vertices()
        if len(posed)!=len(rest): raise RuntimeError('Topology changed in '+label)
        if not all(math.isfinite(c) for v in posed for c in v): raise RuntimeError('Nonfinite pose '+label)
        ratios = sorted((posed[a]-posed[b]).length/(rest[a]-rest[b]).length for a,b in edges if (rest[a]-rest[b]).length>1e-5)
        results[label]={'bone':bone,'angle_degrees':angle,'edge_ratio_p01':ratios[len(ratios)//100],'edge_ratio_p99':ratios[len(ratios)*99//100],'max_ratio':ratios[-1],'min_ratio':ratios[0]}
        bpy.ops.export_scene.gltf(filepath=str(out/(name+'-'+label+'.glb')),export_format='GLB',use_selection=True,export_animations=False,export_skins=True)
    reset_pose()
    (out/(name+'-stress.json')).write_text(json.dumps(results,indent=2))
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
