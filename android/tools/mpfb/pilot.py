"""Experimental clothed-surface MPFB elbow-motion preview, not a certified exercise."""
import bpy, math, os, json, sys
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio_detail import shape_physique, create_dumbbells, grip_pose, matte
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
shape_physique(body, rig, weights, groups)
# Continuous clothing and regional muscle tint using vertex colors.
# Regional tint is an approximation, not anatomical segmentation.
def material(name):
    m=bpy.data.materials.new(name); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.91
    p.inputs['Specular IOR Level'].default_value=.18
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
skin=(.46,.255,.173)
cloth=(.017,.042,.061)
colors=body.data.color_attributes.new(name='StudioColor',type='FLOAT_COLOR',domain='POINT')
body.data.color_attributes.active_color=colors
body.data.color_attributes.render_color_index=0
# Rest-space biceps mask: only the anterior upper arm, faded clear of
# the shoulder cap and elbow. This is a muscle-region cue, not a muscle mesh.
arm_landmarks = {}
for side in ('L', 'R'):
    a = rig.matrix_world @ rig.data.bones['upperarm01.'+side].head_local
    b = rig.matrix_world @ rig.data.bones['lowerarm01.'+side].head_local
    arm_landmarks[side] = (a, b-a)

def paint(region=None):
    for v in body.data.vertices:
        p=body.matrix_world @ v.co
        h=(p.z-lo)/height
        x=abs(p.x-mid)/height
        # Continuous waistband and leg hems. The central pelvis is included.
        c=smooth(.345,.36,h)*(1-smooth(.585,.595,h))*(1-smooth(.15,.19,x))
        # A shaped hairline and short stubble soften the bare mannequin finish.
        hairline=.962-.061*smooth(-.055,.12,p.y)+.01*smooth(.048,.087,abs(p.x-mid))
        hair=smooth(hairline-.005,hairline+.007,h)
        cheek=math.exp(-((abs(p.x-mid)-.054)/.024)**2-((h-.929)/.02)**2)*smooth(.02,.07,-p.y)
        beard=.21*smooth(.881,.907,h)*(1-smooth(.921,.936,h))*smooth(.034,.077,-p.y)
        face=tuple(skin[k]*(1+(.054,-.05,-.05)[k]*cheek) for k in range(3))
        pigment=max(hair,beard)
        tone=tuple(face[k]*(1-pigment)+(.032,.022,.017)[k]*pigment for k in range(3))
        # Paint just the visible eye opening. Iris/sclera are small details,
        # not floating geometry in front of the eyelid.
        px=abs(p.x-mid)
        eye=((px-.029)/.012)**2+((p.z-1.6215)/.0039)**2
        opening=(1-smooth(.60,1.05,eye))*smooth(.132,.141,-p.y)
        pupil=1-smooth(.0022,.0048,math.hypot(px-.029,p.z-1.6215))
        brow=.76*(1-smooth(.40,1.1,((px-.035)/.022)**2+((p.z-1.636)/.0045)**2))*smooth(.13,.141,-p.y)
        lips=.33*(1-smooth(.30,1.1,(px/.027)**2+((p.z-1.547)/.0065)**2))*smooth(.144,.158,-p.y)
        tone=tuple((tone[k]*(1-opening)+(.54,.47,.39)[k]*opening*(1-.95*pupil))*(1-brow)
                   for k in range(3))
        tone=tuple(tone[k]*(1-lips)+(.32,.085,.069)[k]*lips for k in range(3))
        waist=smooth(.566,.574,h)*(1-smooth(.582,.587,h))
        trim=smooth(.098,.112,x)*(1-smooth(.118,.128,x))*.35
        fabric=tuple(cloth[k]+(.013,.048,.056)[k]*max(waist,trim) for k in range(3))
        mask=0
        if region=='curl':
            side='L' if p.x>mid else 'R'
            shoulder,axis=arm_landmarks[side]
            t=(p-shoulder).dot(axis)/axis.length_squared
            front=(shoulder+axis*t).y-p.y
            arm=sum(w for i,w in weights[v.index].items() if groups[i].name.startswith('upperarm'))
            mask=smooth(.30,.83,arm)*smooth(.14,.31,t)*(1-smooth(.77,.98,t))*smooth(.003,.035,front)
        tint=.88*mask*(1-c)
        rgb=[(tone[k]*(1-c)+fabric[k]*c)*(1-tint)+(.83,.09,.045)[k]*tint for k in range(3)]
        colors.data[v.index].color=(*rgb,1)
    body.data.update()
paint()
for p in body.data.polygons:
    p.material_index=0; p.use_smooth=True
# Posed motion studies; review exercise form separately before release.
scene=bpy.context.scene
scene.render.fps=30; scene.frame_start=1; scene.frame_end=91
sides=('L','R')
weights_props=create_dumbbells(rig)
# Floor disc is fixed in rig space: it anchors the figure without animating.
bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.43,depth=.022,location=(0,-.055,lo-.013))
stage=bpy.context.object
stage.name='StudioGround'
stage.data.materials.append(matte('Studio floor',(.05,.095,.103),.92))
# Local use can render one clip quickly; CI exercises the full list.
only=os.environ.get('MF_REVIEW_CLIP')


def point(bone):
    return rig.pose.bones[bone].head.copy()

def aim(bone, end, direction, palm_out=None):
    """Aim a whole limb segment, including its twist bones, in rig space."""
    pb=rig.pose.bones[bone]
    basis=pb.bone.matrix_local.to_quaternion()
    rest=rig.data.bones[end].head_local-pb.bone.head_local
    direction=Vector(direction).normalized()
    delta=rest.normalized().rotation_difference(direction)
    if palm_out is not None:
        side=bone[-1]
        rest_across=(rig.data.bones['finger2-1.'+side].head_local
                     -rig.data.bones['finger5-1.'+side].head_local)
        current=delta @ rest_across
        desired=Vector((palm_out,0,0))
        current=(current-direction*direction.dot(current)).normalized()
        desired=(desired-direction*direction.dot(desired)).normalized()
        roll=math.atan2(direction.dot(current.cross(desired)),current.dot(desired))
        delta=Quaternion(direction,roll) @ delta
    target=delta @ basis
    parent=pb.parent
    rel=(parent.bone.matrix_local.inverted() @ pb.bone.matrix_local).to_quaternion() if parent else basis
    inherited=parent.matrix.to_quaternion() @ rel if parent else rel
    pb.rotation_quaternion=inherited.inverted() @ target

def tempo(t):
    # Smooth lift and a slightly longer controlled lowering.
    if t<=.44:
        return .5-.5*math.cos(math.pi*t/.44)
    return .5+.5*math.cos(math.pi*(t-.44)/.56)

def pose_arms(mode, t):
    targets={}
    for side in sides:
        sign=1 if side=='L' else -1
        phase=tempo(t)
        if mode=='alternating':
            local=max(0,min(1,2*t-(side=='R')))
            phase=tempo(local)
        if mode in ('curl','alternating'):
            angle=math.radians(10+116*phase)
            upper=(sign*.12,-.045,-1)
            lower=(sign*.045,-math.sin(angle),-math.cos(angle))
        elif mode=='press':
            angle=math.radians(-22+106*phase)
            upper=(sign*math.cos(angle),-.18,math.sin(angle))
            lower=(sign*.06,-.06,1)
        else:
            angle=math.radians(7+82*phase)
            upper=(sign*math.sin(angle),-.15,-math.cos(angle)) if mode=='lateral' else (sign*.12,-math.sin(angle),-math.cos(angle))
            lower=(upper[0],upper[1]-.14,upper[2])
        aim('upperarm01.'+side,'lowerarm01.'+side,upper)
        targets[side]=lower
    bpy.context.view_layer.update()
    for side,lower in targets.items():
        sign=(1 if side=='L' else -1) if mode in ('curl','alternating') else None
        aim('lowerarm01.'+side,'wrist.'+side,lower,palm_out=sign)

def pose_squat(t):
    phase=.5-.5*math.cos(2*math.pi*t)
    root=rig.pose.bones['root']
    root.location=root.bone.matrix_local.to_quaternion().inverted() @ Vector((0,.19*phase,-.28*phase))
    bpy.context.view_layer.update()
    ankles={}
    for side in sides:
        upper,knee,foot=('upperleg01.'+side,'lowerleg01.'+side,'foot.'+side)
        hip=point(upper)
        rest=rig.data.bones
        ankle=rest[foot].head_local.copy()
        # Two-link leg solve; project forward onto the plane perpendicular to
        # the hip-to-ankle axis so knees bend forward, keeping ankles planted.
        v=ankle-hip
        l1=(rest[knee].head_local-rest[upper].head_local).length
        l2=(rest[foot].head_local-rest[knee].head_local).length
        dist=max(abs(l1-l2)+1e-6,min(v.length,l1+l2-1e-6))
        axis=v.normalized()
        pole=Vector((0,-1,0))
        pole=(pole-axis*pole.dot(axis)).normalized()
        along=(l1*l1-l2*l2+dist*dist)/(2*dist)
        k=hip+axis*along+pole*math.sqrt(max(0,l1*l1-along*along))
        aim(upper,knee,k-hip)
        ankles[side]=ankle
    bpy.context.view_layer.update()
    for side,ankle in ankles.items():
        knee='lowerleg01.'+side
        aim(knee,'foot.'+side,ankle-point(knee))
        aim('upperarm01.'+side,'lowerarm01.'+side,(.16 if side=='L' else -.16,-.4,-1))
    bpy.context.view_layer.update()
    for side in sides:
        fp=rig.pose.bones['foot.'+side]
        inherited=fp.parent.matrix.to_quaternion() @ (fp.parent.bone.matrix_local.inverted() @ fp.bone.matrix_local).to_quaternion()
        fp.rotation_quaternion=inherited.inverted() @ fp.bone.matrix_local.to_quaternion()
        aim('lowerarm01.'+side,'wrist.'+side,(.03 if side=='L' else -.03,-.8,.55))

def export_motion(name, mode, duration=90, region=None, review=False):
    if only and name!=only: return
    paint(region)
    weighted=mode!='squat'
    props=list(weights_props.values()) if weighted else []
    for o in weights_props.values():
        o.hide_render=not weighted
    scene.frame_end=duration+1
    rig.animation_data_clear()
    animated=[pb for pb in rig.pose.bones if pb.name.startswith(
        ('upperarm01.','lowerarm01.','upperleg01.','lowerleg01.','foot.'))]
    root=rig.pose.bones['root']
    root.location=(0,0,0)
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=Quaternion()
    grip_bones=[pb for pb in rig.pose.bones if pb.name.startswith('finger')]
    if weighted:
        grip_pose(rig)
    # Key the grip so later clips and glTF evaluation cannot restore open hands.
    for pb in grip_bones:
        for f in (1,duration+1):
            pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=pb.name)
    previous={}
    checks=[]
    for frame in range(1,duration+2):
        bpy.context.view_layer.update()
        t=(frame-1)/duration
        if mode=='squat':
            pose_squat(t)
            root.keyframe_insert(data_path='location',frame=frame,group=root.name)
        else:
            pose_arms(mode,t)
        for pb in animated:
            q=pb.rotation_quaternion.copy()
            if pb.name in previous and q.dot(previous[pb.name])<0:
                q.negate()
            pb.rotation_quaternion=q
            previous[pb.name]=q.copy()
            pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=pb.name)
        bpy.context.view_layer.update()
        if mode in ('curl','alternating'):
            assert all(abs(point('lowerarm01.'+side).x-point('upperarm01.'+side).x)<.045 for side in sides), 'Curl elbow drift'
        if mode=='squat':
            drift=max((point('foot.'+side)-rig.data.bones['foot.'+side].head_local).length for side in sides)
            checks.append(drift)
    if checks:
        assert max(checks)<.015, f'Squat feet drifted {max(checks):.4f} m'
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
        for o in [stage, *props]:
            for corner in o.bound_box:
                p=o.matrix_world @ Vector(corner)
                for k in range(3):
                    low[k]=min(low[k],p[k]); high[k]=max(high[k],p[k])
    center=(low+high)*.5
    diameter=(high-low).length
    assert diameter>0 and math.isfinite(diameter)
    # Match the legacy viewer's proven conservative full-motion envelope.
    # Apply a common parent transform to body and rig without changing bind matrices.
    wrapper=bpy.data.objects.new('MuscleFitNormalizedRoot',None)
    scene.collection.objects.link(wrapper)
    roots=[o for o in (body,rig,stage) if o.parent not in (body,rig)]
    saved=[(o,o.parent,o.matrix_world.copy(),o.matrix_parent_inverse.copy(),o.matrix_basis.copy()) for o in roots]
    for o,_,world,_,_ in saved:
        o.parent=wrapper; o.matrix_world=world
    scale=.78/diameter
    wrapper.matrix_world=Matrix.Translation(-center*scale) @ Matrix.Scale(scale,4)
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for o in [body,rig,wrapper,stage,*props]:
        o.select_set(True)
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
        # Add flat colors just for the stills. Leaving them on the rigid
        # props makes later GLBs export COLOR_0 and COLOR_1; the Android
        # Filament loader rejects those unused buffer slots.
        review_colors=[]
        camdata=None
        cam=None
        try:
            for o in [stage,*props]:
                layer=o.data.color_attributes.new(name='ReviewColor',type='FLOAT_COLOR',domain='POINT')
                review_colors.append((o.data,layer))
                rgba=o.data.materials[0].diffuse_color
                for value in layer.data: value.color=rgba
                o.data.color_attributes.active_color=layer
            scene.display.shading.show_shadows=False
            scene.display.shading.show_cavity=True
            scene.display.shading.cavity_type='BOTH'
            scene.display.shading.background_type='WORLD'
            scene.world.color=(.081,.095,.103)
            camdata=bpy.data.cameras.new('ReviewCamera')
            cam=bpy.data.objects.new('ReviewCamera',camdata)
            scene.collection.objects.link(cam); scene.camera=cam
            camdata.type='ORTHO'; camdata.ortho_scale=.91
            peak=round(duration*(.50 if mode=='squat' else .44))+1
            for frame,label in [(1,'start'),(peak,'peak')]:
                scene.frame_set(frame)
                for az,angle in [('front',0),('threequarter',math.pi/4)]:
                    cam.location=(math.sin(angle)*2,-math.cos(angle)*2,.12)
                    cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
                    scene.render.filepath=str(out/(name+'-'+label+'-'+az+'.png'))
                    bpy.ops.render.render(write_still=True)
        finally:
            if cam is not None:
                bpy.data.objects.remove(cam,do_unlink=True)
            if camdata is not None:
                bpy.data.cameras.remove(camdata)
            for mesh,layer in review_colors:
                mesh.color_attributes.remove(layer)
    wrapper.matrix_world=Matrix.Identity(4)
    for o,parent,world,inverse,basis in saved:
        o.parent=parent; o.matrix_parent_inverse=inverse; o.matrix_basis=basis
    bpy.data.objects.remove(wrapper,do_unlink=True)
    bpy.context.view_layer.update()
export_motion('mpfb-pilot','curl',review=True)
export_motion('mpfb-curl-muscles','curl',region='curl',review=True)
export_motion('mpfb-curl-muscles-slow','curl',duration=180,region='curl')
export_motion('mpfb-alternating','alternating',duration=150)
export_motion('mpfb-lateral','lateral')
export_motion('mpfb-front','front')
export_motion('mpfb-press','press',review=True)
export_motion('mpfb-squat','squat',review=True)
export_motion('mpfb-curl-slow','curl',duration=180)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'mpfb-pilot.blend'))
