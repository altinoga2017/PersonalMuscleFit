"""Validate the generated GLB skin attributes without external dependencies."""
import json, struct, math, sys
from pathlib import Path
def validate(path):
    data=path.read_bytes()
    magic,version,length=struct.unpack_from('<4sII',data)
    assert (magic,version,length)==(b'glTF',2,len(data)),path
    size,kind=struct.unpack_from('<I4s',data,12)
    assert kind==b'JSON'
    j=json.loads(data[20:20+size])
    binary=data[28+size:]
    def read(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]
        typ={5126:'f',5123:'H',5121:'B',5125:'I'}[a['componentType']]
        n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        fmt='<'+typ*n; stride=v.get('byteStride',struct.calcsize(fmt))
        offset=v.get('byteOffset',0)+a.get('byteOffset',0)
        return [struct.unpack_from(fmt,binary,offset+k*stride) for k in range(a['count'])]
    for node in j['nodes']:
        if 'skin' not in node: continue
        skin=j['skins'][node['skin']]
        assert all(0<=i<len(j['nodes']) for i in skin['joints'])
        for p in j['meshes'][node['mesh']]['primitives']:
            a=p['attributes']; weights=read(a['WEIGHTS_0']); joints=read(a['JOINTS_0']); positions=read(a['POSITION']); normals=read(a['NORMAL'])
            assert len(weights)==len(joints)==len(positions)==len(normals)
            assert all(math.isfinite(x) for row in positions for x in row)
            assert all(abs(sum(x*x for x in row)-1)<.001 for row in normals)
            assert all(all(math.isfinite(x) and x>=0 for x in row) and abs(sum(row)-1)<.001 for row in weights)
            assert all(all(0<=x<len(skin['joints']) for x in row) for row in joints)
    if path.name.startswith('mpfb-'):
        bounds=json.loads(path.with_name(path.stem+'-bounds.json').read_text())
        assert abs(bounds['diameter']-.78)<1e-5
        assert all(abs(a+b)<1e-5 and -0.391<=a<=b<=.391 for a,b in zip(bounds['min'],bounds['max'])), 'Framing envelope invalid'
        assert any('COLOR_0' in p['attributes'] for m in j['meshes'] for p in m['primitives']), 'Missing studio vertex colors'
        assert j.get('skins'), 'Missing skin'
        assert j.get('animations'), 'Missing animation'
        nodes={n.get('name'): (i,n) for i,n in enumerate(j['nodes'])}
        parent={child:i for i,n in enumerate(j['nodes']) for child in n.get('children',[])}
        assert 'StudioGround' in nodes, 'Missing studio floor'
        for name,(_,node) in nodes.items():
            if 'mesh' not in node:
                continue
            for primitive in j['meshes'][node['mesh']]['primitives']:
                attrs=primitive['attributes']
                colors={key for key in attrs if key.startswith('COLOR_')}
                if name=='StudioGround' or (name or '').startswith('StudioDumbbell_'):
                    assert not colors, (path.name, name, 'preview-only color leaked into GLB', colors)
                elif 'skin' in node:
                    assert colors=={'COLOR_0'}, (path.name, name, 'unexpected skin color attributes', colors)
                else:
                    assert colors.issubset({'COLOR_0'}), (path.name, name, colors)
        if path.stem=='mpfb-squat':
            assert not any((name or '').startswith('StudioDumbbell_') for name in nodes), 'Unexpected squat equipment'
        else:
            for side in ('L','R'):
                for part in ('Handle','HeadA','HeadB','CapA','CapB'):
                    prop,n=nodes['StudioDumbbell_'+side+'_'+part]
                    assert parent.get(prop)==nodes['wrist.'+side][0], 'Dumbbell not attached to wrist'
                    assert 'mesh' in n and all(math.isfinite(c) for c in n.get('translation',[])), 'Invalid prop mesh'
                assert math.sqrt(sum(c*c for c in nodes['StudioDumbbell_'+side+'_Handle'][1]['translation']))<.14, 'Grip offset too large'

        assert all(a.get('channels') and a.get('samplers') for a in j['animations'])
        for animation in j['animations']:
            for channel in animation['channels']:
                sampler=animation['samplers'][channel['sampler']]
                times=[row[0] for row in read(sampler['input'])]
                assert len(times)>1 and all(a<b for a,b in zip(times,times[1:])), 'Invalid key times'
                keys=read(sampler['output'])
                assert all(math.isfinite(x) for row in keys for x in row), 'Nonfinite animation'
                if channel['target']['path']=='rotation':
                    assert abs(abs(sum(a*b for a,b in zip(keys[0],keys[-1])))-1)<.001, 'Rotation loop jumps'
                if channel['target']['path']=='translation':
                    assert all(abs(a-b)<.001 for a,b in zip(keys[0],keys[-1])), 'Translation loop jumps'
    print(path.name, 'PASS')
out=Path(sys.argv[1])
expected={'pilot','curl-slow','curl-muscles','curl-muscles-slow',
          'alternating','lateral','front','press','squat'}
actual={path.stem.removeprefix('mpfb-') for path in out.glob('mpfb-*.glb')}
assert actual==expected, ('Missing or unexpected Studio clips', expected-actual, actual-expected)
for path in sorted(out.glob('*.glb')):
    validate(path)
