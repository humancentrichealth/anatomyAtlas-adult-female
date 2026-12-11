# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Authenticate native assembly members, then render the resolved world-coordinate surfaces."""
from hashlib import sha256
from io import BytesIO
import json
from math import cos,sin,sqrt
from pathlib import Path
from struct import pack,unpack_from
from zlib import compress,crc32
import author as a
import shape

def qhash(s):
    h=0xcbf29ce484222325
    for c in s.encode('utf-8'):h=((h^c)*0x100000001b3)&0xffffffffffffffff
    return h&0x0fffffffffffffff

def parts(raw):
    offset,count=unpack_from('<II',raw,56)
    sections={}
    for i in range(count):
        o=offset+24*i
        p,n=unpack_from('<II',raw,o+4)
        sections[raw[o]]=raw[p:p+n]
    mid=sections[15]
    fs={}
    for j in range(112,len(mid),48):
        k=unpack_from('<H',mid,j+8)[0]
        slot=unpack_from('<I',mid,j+20)[0]
        p,n=unpack_from('<QQ',mid,j+28)
        fs.setdefault(k,[]).append(sections[slot][p:p+n])
    return sections,fs

def actual_scene(path):
    with path.open('rb') as reader:
        ix,sz=unpack_from('<QQ',reader.read(64),12)
        reader.seek(ix)
        entries={x['key']:x for x in a.N.read_cbor(BytesIO(reader.read(sz)))}
        def get(key):
            row=entries[key]
            reader.seek(row['offset'])
            return reader.read(row['length'])
        scene=get('outputs/scene-whole-body.10d')
        _,f=parts(scene)
        aref,iovr,inst=f[0x301],f[0x302],f[0x303][0]
        keys={qhash('urn:qualia:hmc:entry:'+key):key for key in entries if key.startswith('outputs/leaves/')}
        basis=json.loads((a.RUN/'registered-medical-whole-body/registration.json').read_bytes())['placements']
        by_key={kind.lower():item for kind,item in basis.items()}
        rows={}
        for index,(ar,io) in enumerate(zip(aref,iovr)):
            assert ar[:4]==b'AREF' and io[:4]==b'IOVR'
            selector=unpack_from('<Q',ar,72)[0]
            name=keys[selector]
            resource=get(name)
            assert sha256(resource).digest()==ar[16:48]
            data,_=parts(resource)
            carrier=data[15]
            assert ar[48:64] in carrier[:112]
            kind=name.rsplit('/',1)[-1].removesuffix('.10d')
            authored=by_key[kind]
            scale=unpack_from('<f',io,12)[0]
            motor=unpack_from('<8f',io,16)
            scale2=unpack_from('<f',inst,16+index*64+20)[0]
            assert scale>0 and abs(scale-scale2)<2e-7
            assert all(abs(v-w)<1e-7 for v,w in zip(motor,authored['localPgaMotor']))
            row_path=Path(authored['archetype']['path'])
            assert row_path.read_bytes()==resource
            rows[kind]=dict(member=name,sha256=ar[16:48].hex(),entityId=ar[48:64].hex(),nativeScale=scale,determinant=scale**3,
              motor=motor,placement=a.ASSET+'#placement-'+kind,exactSource=row_path.as_posix())
        assert len(rows)==len(keys)==len(basis)
    return rows

def qmul(a,b):
    w,x,y,z=a
    u,v,s,t=b
    return (w*u-x*v-y*s-z*t,w*v+x*u+y*t-z*s,w*s-x*t+y*u+z*v,w*t+x*s-y*v+z*u)

def world_geometry(row):
    s,x,y,z,x2,y2,z2,w2=row['motor']
    q=(s,x,y,z)
    r=(s,-x,-y,-z)
    trans=tuple(v*2 for v in qmul((w2,-x2,-y2,-z2),r)[1:])
    points,faces=a.N.decode_geometry(Path(row['exactSource']))
    scale=row['nativeScale']
    out=[]
    for p in points:
        vals=qmul(qmul(q,(0,*p)),r)[1:]
        out.append(tuple(v*scale+d for v,d in zip(vals,trans)))
    return out,faces

def color(k):
    if k.startswith(('ax-','cranial-bone-')) or 'bones' in k or k.startswith('limb-') or k=='right-forearm' or 'lower-registered' in k or k.endswith('-shaft'):return (209,196,160)
    if k=='brain-vault-fitted' or k=='spinal-cord-registered':return (229,165,120)
    if k=='resp-airway':return (223,217,181)
    if 'lung-' in k:return (182,108,120)
    if k=='card-heart':return (181,67,68)
    if 'liver' in k:return (128,55,56)
    if k=='uro-kidney':return (156,80,103)
    if k=='uro-lower':return (208,163,107)
    if k=='repro-female':return (190,101,144)
    if k.startswith('dig-'):return (203,142,95)
    return (138,67,68)

def png(path,width,height,pixels):
    def chunk(t,b):
        return pack('>I',len(b))+t+b+pack('>I',crc32(t+b))
    data=b''.join(b'\0'+bytes(pixels[i*width*3:(i+1)*width*3]) for i in range(height))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',compress(data,8))+chunk(b'IEND',b''))

def optical(path,geometries,angle,viscera):
    w,h=640,1060
    c,s=cos(angle),sin(angle)
    factor=600
    depth=[-1.e9]*(w*h)
    color_bytes=bytearray((25,33,47)*(w*h))
    def draw(key,verts,faces):
        projected=[(w/2-(x*c-z*s)*factor,h-34-y*factor,z*c+x*s) for x,y,z in verts]
        palette=color(key)
        for i,j,k in faces:
            (x0,y0,z0),(x1,y1,z1),(x2,y2,z2)=(projected[i],projected[j],projected[k])
            dx,dy=x1-x0,y1-y0
            dz,ddx,ddy,ddz=z1-z0,x2-x0,y2-y0,z2-z0
            det=dx*ddy-ddx*dy
            if abs(det)<1.e-9:continue
            ax=dy*ddz-dz*ddy
            ay=dz*ddx-dx*ddz
            norm=sqrt(det*det+(ax*factor)**2+(ay*factor)**2)
            light=.48+.48*abs(det)/norm
            shaded=bytes(round(x*light) for x in palette)
            xlo=max(0,int(min(x0,x1,x2))); xhi=min(w-1,int(max(x0,x1,x2))+1)
            ylo=max(0,int(min(y0,y1,y2))); yhi=min(h-1,int(max(y0,y1,y2))+1)
            for yy in range(ylo,yhi+1):
                py=yy+.5-y0
                p=yy*w
                for xx in range(xlo,xhi+1):
                    px=xx+.5-x0
                    u=(px*ddy-ddx*py)/det
                    v=(dx*py-px*dy)/det
                    if min(u,v,1-u-v)<0:continue
                    z=z0+u*dz+v*ddz
                    at=p+xx
                    if z<=depth[at]:continue
                    depth[at]=z
                    color_bytes[3*at:3*at+3]=shaded
    for k,(pts,faces) in geometries.items():
        if viscera and not (k in ('spinal-cord-registered','brain-vault-fitted','card-heart','left-lung-registered','right-lung-registered','resp-airway','repro-female') or k.startswith(('dig-','uro-','ax-cervical','ax-thoracic','ax-lumbar','ax-pelvis'))):
            continue
        draw(k,pts,faces)
    png(path,w,h,color_bytes)

def run(final=None,scene_hmc=None):
    source=Path(scene_hmc) if scene_hmc else a.RUN/'registered-medical-whole-body/scene.hmc'
    output=Path(final) if final else a.RUN/'verified-placement-medical'
    output.mkdir(exist_ok=True)
    rows=actual_scene(source)
    decoded={k:world_geometry(v) for k,v in rows.items()}
    from registration_check import outer_sdf,pocket_sdf
    bounds={}
    for k,(p,f) in decoded.items():
        selected=p[::max(1,len(p)//1700)]
        dark=[outer_sdf(q) for q in selected]
        bounds[k]=dict(worldBoundsM=[[f(q[i] for q in p) for i in range(3)] for f in (min,max)],
                       measuredExteriorVertices=sum(x>0 for x in dark),measuredVertexCount=len(selected),maxExteriorM=max(0,max(dark)))
    brain=decoded['brain-vault-fitted'][0]; cord=decoded['spinal-cord-registered'][0]
    lo=min(p[1] for p in brain);hi=max(p[1] for p in cord)
    def ring(bits,y):return [p for p in bits if abs(p[1]-y)<.00045]
    pb,pc=ring(brain,lo),ring(cord,hi)
    def c(part):return tuple(sum(p[i] for p in part)/len(part) for i in range(3))
    collared=shape.negative_profiles()['neural']['meningeal-boundary']
    central_routes=[]
    for y,rx,rz,x,z in collared:
        central_routes.append({'centerM':[x,y,z],'minimumAxisClearanceM':min(rx,rz)})
    report=dict(source=a.N.pin(source),assemblyMember='outputs/scene-whole-body.10d',verifiedAREFIOVRINST=rows,
       measuredWorldBounds=bounds,pairedFootPlantarMinM=bounds['bilateral-dorsal-and-plantar-foot-bones']['worldBoundsM'][0][1],
       brachialAndHandBoundsM={k:bounds[k] for k in ('limb-forearm-bones','right-forearm','left-hand-bones','right-hand-bones')},
       continuity={'brainstemDistalCutM':c(pb),'spinalProximalCutM':c(pc),'nativeSignedAxialGapM':lo-hi,
         'medianPathM':central_routes,'scope':'Whole sheath and neural occupancy are independently continuous direct native station solids. External cut rims are measured in their resolved same-coordinate positions.'})
    a.N.save(output/'scene-component-replay.json',report)
    optical(output/'registered-internal-anterior.png',decoded,.057,True)
    optical(output/'registered-internal-three-quarter.png',decoded,.43,False)

if __name__=='__main__':run()
