"""Original equipment and localized physique shaping for the offline Studio."""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector

SIDES = ('L', 'R')

def fade(a, b, x):
    t=max(0., min(1., (x-a)/(b-a)))
    return t*t*(3-2*t)

def shape_physique(body, rig, weights, groups):
    """Add volume around muscle bellies without moving the skeleton or joints."""
    to_rig=rig.matrix_world.inverted() @ body.matrix_world
    to_body=to_rig.inverted()
    bones=rig.data.bones
    for v in body.data.vertices:
        p=to_rig @ v.co
        x,y,z=p
        side='L' if x>=0 else 'R'
        w={groups[i].name:w for i,w in weights[v.index].items()}
        for a_name,b_name,bias in [('upperarm01','lowerarm01',.45),
                                   ('lowerarm01','wrist',.18),
                                   ('upperleg01','lowerleg01',.13)]:
            family=a_name[:-2]
            influence=sum(value for name,value in w.items() if name.startswith(family))
            if influence<.03:
                continue
            a,b=[bones[name+'.'+side].head_local for name in (a_name,b_name)]
            axis=b-a
            t=(p-a).dot(axis)/axis.length_squared
            belly=fade(.04,.30,t)*(1-fade(.63,.95,t))
            p+=(p-(a+axis*t))*(bias*belly*fade(.1,.8,influence))
        # Expand chest and lats more than waist, preserving shoulder landmarks.
        torso=1-min(1,sum(value for name,value in w.items()
                         if name.startswith(('upperarm','lowerarm','shoulder','finger','wrist'))))
        rib=math.exp(-((z-1.27)/.145)**2)*torso
        p.x+=x*.13*rib*(1-fade(.17,.26,abs(x)))
        if y<-.035:
            pec=math.exp(-((z-1.315)/.066)**2-((abs(x)-.105)/.075)**2)
            p.y-=.032*pec*torso*fade(.035,.12,-y)
            ab=math.exp(-((z-1.10)/.115)**2-((abs(x)-.048)/.038)**2)
            p.y-=.009*ab*torso*fade(.035,.06,-y)
        v.co=to_body @ p
    body.data.update()

def matte(name, rgb, rough=.7, metallic=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metallic
    return m

def hand_frame(rig, side):
    bones=rig.data.bones
    wrist=bones['wrist.'+side].head_local
    index=bones['finger2-1.'+side].head_local
    little=bones['finger5-1.'+side].head_local
    knuckles=(index+little)*.5
    across=(index-little).normalized()
    forward=(knuckles-wrist).normalized()
    # This mirrored normal points inward into the palm grasp.
    inward=forward.cross(across).normalized()*(1 if side=='L' else -1)
    return wrist,knuckles,across,inward

def grip_pose(rig):
    # Establish a closed grip in the rest frame. The wrist carries that shape
    # alongside the implement, so the fingers do not open at either endpoint.
    for side in SIDES:
        _,_,across,inward=hand_frame(rig,side)
        for digit in (2,3,4,5):
            for joint,angle in ((1,49),(2,68),(3,38)):
                pb=rig.pose.bones.get(f'finger{digit}-{joint}.{side}')
                if not pb:
                    continue
                along=(pb.bone.tail_local-pb.bone.head_local).normalized()
                axis=across if across.cross(along).dot(inward)>0 else -across
                local=pb.bone.matrix_local.to_quaternion().inverted() @ axis
                pb.rotation_quaternion=Quaternion(local,math.radians(angle))
        thumb=rig.pose.bones.get('finger1-1.'+side)
        if thumb:
            along=(thumb.bone.tail_local-thumb.bone.head_local).normalized()
            target=(-across + inward*.25).normalized()
            axis=along.cross(target)
            if axis.length>1e-6:
                local=thumb.bone.matrix_local.to_quaternion().inverted() @ axis.normalized()
                thumb.rotation_quaternion=Quaternion(local,math.radians(23))

def create_dumbbells(rig):
    """Hex rubber heads and a steel shaft, bone-parented to the wrist."""
    rubber=matte('Graphite rubber',(.035,.05,.065),.65)
    steel=matte('Brushed steel shaft',(.42,.46,.50),.29,.72)
    stripe=matte('Teal end cap',(.055,.39,.34),.52)
    objects={}
    for side in SIDES:
        _,knuckle,across,inward=hand_frame(rig,side)
        center=knuckle+inward*.021
        segments=[('Handle',0,.014,.126,steel,24),
                  ('HeadA',-.084,.049,.047,rubber,6),
                  ('HeadB', .084,.049,.047,rubber,6),
                  ('CapA',-.108,.023,.003,stripe,24),
                  ('CapB', .108,.023,.003,stripe,24)]
        for role,distance,radius,depth,material,sides in segments:
            bpy.ops.mesh.primitive_cylinder_add(vertices=sides,radius=radius,depth=depth,
                                                location=rig.matrix_world @ (center+distance*across))
            obj=bpy.context.object
            obj.name=f'StudioDumbbell_{side}_{role}'
            obj.rotation_euler=across.to_track_quat('Z','Y').to_euler()
            obj.data.materials.append(material)
            bevel=obj.modifiers.new('Machined edges','BEVEL')
            bevel.width=.0025
            bevel.segments=2
            bpy.ops.object.modifier_apply(modifier=bevel.name)
            world=obj.matrix_world.copy()
            obj.parent=rig
            obj.parent_type='BONE'
            obj.parent_bone='wrist.'+side
            obj.matrix_world=world
            objects[obj.name]=obj
    return objects
