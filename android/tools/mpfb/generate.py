"""Generate candidates after MPFB extension registration."""
import bpy, sys, json, math, os
from pathlib import Path
from mathutils import Vector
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
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
