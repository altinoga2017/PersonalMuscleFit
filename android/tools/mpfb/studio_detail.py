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
    limbs = {}
    for side in SIDES:
        for start, end in (('upperarm01','lowerarm01'), ('lowerarm01','wrist'),
                           ('upperleg01','lowerleg01')):
            a, b = (bones[name+'.'+side].head_local for name in (start,end))
            axis=b-a
            along=axis.normalized()
            forward=Vector((0,-1,0))
            forward=(forward-along*forward.dot(along)).normalized()
            limbs[side,start]=(a,axis,forward)
    for v in body.data.vertices:
        p=to_rig @ v.co
        x,y,z=p
        ax=abs(x)
        side='L' if x>=0 else 'R'
        w={groups[i].name:value for i,value in weights[v.index].items()}
        for name, bias in (('upperarm01',.21),('lowerarm01',.12),('upperleg01',.09)):
            influence=sum(value for bone,value in w.items() if bone.startswith(name[:-2]))
            if influence<.03:
                continue
            a,axis,front=limbs[side,name]
            t=(p-a).dot(axis)/axis.length_squared
            radial=p-(a+axis*t)
            if radial.length<1e-5:
                continue
            facing=radial.normalized().dot(front)
            weight=fade(.1,.8,influence)
            belly=fade(.04,.30,t)*(1-fade(.63,.95,t))
            p+=radial*(bias*belly*weight)
            if name=='upperarm01':
                # Separate the shoulder cap from the biceps and triceps. Broad
                # directional lobes keep the silhouette continuous at the elbow.
                cap=math.exp(-((t-.13)/.14)**2)
                biceps=math.exp(-((t-.44)/.20)**2)*fade(.04,.92,facing)
                triceps=math.exp(-((t-.38)/.24)**2)*fade(.05,.97,-facing)
                side_seam=math.exp(-((t-.31)/.077)**2)*(1-abs(facing))**2
                offset=.009*cap+.012*biceps+.010*triceps-.006*side_seam
                p+=radial.normalized()*(offset*weight*fade(-.10,.08,t)*(1-fade(.79,.97,t)))
            elif name=='lowerarm01':
                taper=math.exp(-((t-.25)/.19)**2)*fade(-.20,.82,facing)
                p+=radial.normalized()*(.006*taper*weight)
            elif name=='upperleg01':
                # Offset the inner and outer quadriceps peaks along the femur.
                outside=radial.normalized().x*(1 if side=='L' else -1)
                lateral=math.exp(-((t-.48)/.23)**2)*fade(.05,.90,outside)
                medial=math.exp(-((t-.73)/.13)**2)*fade(.05,.85,-outside)
                quad=(.009*lateral+.008*medial)*fade(-.32,.48,facing)
                p+=radial.normalized()*(quad*weight*fade(.10,.25,t)*(1-fade(.79,.94,t)))
        # Seed sculpted contours in mesh geometry (not drawn-on shadows).
        torso=1-min(1,sum(value for name,value in w.items()
                         if name.startswith(('upperarm','lowerarm','shoulder','finger','wrist'))))
        rib=math.exp(-((z-1.27)/.145)**2)*torso
        p.x+=x*.13*rib*(1-fade(.17,.26,ax))
        if y>.025:
            # Taper the lats towards the waist and preserve the spinal groove.
            lat=math.exp(-((ax-.118-.28*(z-1.23))/.055)**2-((z-1.23)/.120)**2)
            scapula=math.exp(-((ax-.096)/.063)**2-((z-1.335)/.054)**2)
            erector=math.exp(-((ax-.035)/.027)**2-((z-1.15)/.14)**2)
            p.y+=torso*fade(.025,.105,y)*(.013*lat+.008*scapula+.006*erector)
        elif y<-.035:
            pec_z=1.314+.14*(ax-.105)
            pec=math.exp(-((z-pec_z)/.060)**2-((ax-.105)/.072)**2)
            lower_edge=math.exp(-((z-(pec_z-.058))/.021)**2-((ax-.102)/.076)**2)
            abs_shape=sum(gain*math.exp(-((z-center)/width)**2-((ax-.047)/.036)**2)
                          for center,width,gain in ((1.193,.029,1.),(1.126,.029,.90),(1.063,.032,.73)))
            oblique=math.exp(-((ax-.123)/.049)**2-((z-1.135-.29*(ax-.11))/.118)**2)
            p.y-=torso*fade(.04,.125,-y)*(.032*pec-.007*lower_edge+.013*abs_shape+.007*oblique)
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
