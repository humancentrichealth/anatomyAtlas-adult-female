# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Re-author anatomical chart axes and bilateral appendicular placement from native sources."""
import json
from pathlib import Path
import sys
import author as a
from inventory import BASE

INV=json.loads((a.ROOT/'admitted-component-inventory.json').read_bytes())['subjects']
W77=BASE/'anatomy-wave77'
HANDS=W77/'limb-hand-bones-bilateral-r3/canonical-osteological/export/anatomy'
UPPER=W77/'musc-upper-complete-hand-r3/canonical/export/regions'
LOWER=W77/'musc-lower-complete-foot-r3/canonical/export/constituents'

def bounds(verts):
    return tuple(tuple(f(p[i] for p in verts) for i in range(3)) for f in (min,max))

def midpoint(v):
    return tuple((x+y)/2 for x,y in zip(*bounds(v)))

def stat_leaf(path):
    pts,faces=a.N.decode_geometry(path)
    return {'assetId':'urn:qualia:anatomy:medical-atlas:source:' + path.stem,
           'leaf':a.N.pin(path),'boundsM':bounds(pts),'faces':len(faces)}

def decode_source(path):
    v,f=a.N.decode_geometry(path)
    return v, f

def convert(dst,asset,subparts):
    rows=a.header()
    selectors=[]
    source_manifest=[]
    for idx,(name,source,points,faces,ugly) in enumerate(subparts):
        did=[]
        for i,start in enumerate(range(0,len(faces),660)):
            tag=f'tri{idx}_{i}'
            lo,hi=[],[]
            for face in faces[start:start+660]:
                va,vb,vc=(points[k] for k in face)
                if ugly:vb,vc=vc,vb
                lo.extend((va,va,vc,va,va))
                hi.extend((va,vb,vc,va,va))
            rows.append(a.loft(tag,[lo,hi],False))
            rows.append(a.N.invoke(tag+'w','manifold.realize_instances',f'{{instances:{{prototype:{tag},points:[[0,0,0]]}}}}'))
            did.append((name+f'-{i}',tag+'w',[.80,.69,.55,1]))
        cluster=f'cluster{idx}'
        a.join(rows,cluster,did)
        rows.append(a.N.invoke(cluster+'m','manifold.realize_instances',f'{{instances:{{prototype:{cluster}.mesh,points:[[0,0,0]]}}}}'))
        selectors.append((name,cluster+'m',[.82,.71,.56,1]))
        source_manifest.append({'source':a.N.pin(source),'nativeSourceFaces':len(faces),'chartBoundsM':bounds(points),
                                'basisHandednessCorrection':bool(ugly),'role':name})
    a.join(rows,'fitted',selectors)
    rows.append(a.N.invoke('leaf','manifold.compile_10d',f'{{mesh:fitted.mesh,entity_iri:"{asset}"}}'))
    a.N.execute_vibe(dst,a.N.source(rows,{'component.10d':'leaf'}),'component.hmc')
    a.N.save(dst/'coordinate-derivation.json',{'assetId':asset,'sources':source_manifest,
                                             'nativeLeaf':a.N.pin(dst/'export/component.10d')})

def humeri():
    from inventory import load
    import shape
    m=load('shoulder_bones',BASE/'anatomy-wave73/limb-shoulder-girdle-humerus-r2/bones.py')
    rows=a.header()
    outputs={}
    for side,sgn in (('left',1),('right',-1)):
        native=m.humerus(count=44)
        profiles=[]
        for band in native:
            y=band[0][1]
            if y>-.027:continue
            height=1.037+(1.277-1.037)*(y+.204)/(.177)
            station,_=shape.row_at(shape.arm(),height)
            c=[sum(p[i] for p in band)/len(band) for i in range(3)]
            section=[(round(sgn*(station[3]+.70*(x-c[0])),9),round(height+.5*(q-y),9),round(station[4]+.70*(z-c[2]),9)) for x,q,z in band]
            profiles.append(section if sgn>0 else section[::-1])
        tag=side+'_bone'
        rows.append(a.loft(tag,profiles))
        rows.append(a.N.invoke(tag+'p','manifold.compile_10d',f'{{mesh:{tag},entity_iri:"{a.ASSET}#{side}-humeral-shaft-to-condyles"}}'))
        outputs[side+'-humeral-shaft.10d']=tag+'p'
    a.N.execute_vibe(a.RUN/'paired/humeral-shafts',a.N.source(rows,outputs),'humeral-shafts.hmc')

def assembly_part(name):
    path=Path()
    if name=='right-forearm':
        path=Path(INV['LIMB-FOREARM-BONES']['leaf']['path'])
        v,f=decode_source(path)
        c=midpoint(v)
        v=[(round(-.275-(x-c[0])*.76,9),round(.950+(y-c[1])*.79,9),round(.008+(z-c[2])*.77,9)) for x,y,z in v]
        subparts=[(name,path,v,f,True)]
    elif name in ('left-lower-bones','right-lower-bones','left-lower-registered','right-lower-registered'):
        path=Path(INV['LIMB-LOWER-BONES']['leaf']['path'])
        v,f=decode_source(path)
        c=midpoint(v)
        sign=1 if name.startswith('left') else -1
        def ymap(y):
            if y<.465:return .061+(.475-.061)*(y-.017)/(.465-.017)
            return .475+(.889-.475)*(y-.465)/(.914-.465)
        v=[(round(sign*(.083+(x-c[0])*.54),9),round(ymap(y),9),round(-.010+(z-c[2])*.60,9)) for x,y,z in v]
        subparts=[(name,path,v,f,sign<0)]
    elif name in ('left-hand-bones','right-hand-bones'):
        import shape
        path=HANDS/(name.removesuffix('-bones')+'.10d')
        v,f=decode_source(path)
        c=midpoint(v)
        sign=1 if name.startswith('left') else -1
        placed=[]
        for x,y,z in v:
            height=.774-(y-c[1])*.535
            band,_=shape.row_at(shape.arm(),height)
            placed.append((round(sign*band[3]-(x-c[0])*.30,9),round(height,9),round(band[4]+(z-c[2])*.44,9)))
        subparts=[(name,path,placed,f,False)]
    elif name in ('left-lung-registered','right-lung-registered'):
        import shape
        from components import groups
        sign=1 if name.startswith('left') else -1
        path=Path(INV['RESP-LUNGS']['leaf']['path'])
        v,groups_=groups(path)
        qualified=[]
        for block in groups_:
            unique={i for q in block for i in q}
            coords=[v[i][0] for i in unique]
            if len(block)>2000 and min(sign*x for x in coords)>.019:
                qualified.extend(block)
        ins=sorted({i for q in qualified for i in q})
        remap={v:i for i,v in enumerate(ins)}
        pts=[v[i] for i in ins]
        (x0,y0,z0),(x1,y1,z1)=bounds(pts)
        ys=[y0+(y1-y0)*i/32 for i in range(33)]
        envelope=[]
        for y in ys:
            local=[q for q in pts if abs(q[1]-y)<.013]
            xlo,ylo,zlo=bounds(local)[0]
            xhi,yhi,zhi=bounds(local)[1]
            envelope.append((y,max(.008,(xhi-xlo)/2),max(.008,(zhi-zlo)/2),(xlo+xhi)/2,(zlo+zhi)/2))
        chart=shape.negative_profiles()['thoracic'][('left' if sign>0 else 'right')+'-pleural-boundary']
        warped=[]
        for x,y,z in pts:
            target_y=1.173+(1.393-1.173)*(y-y0)/(y1-y0)
            r,_=shape.row_at(envelope,y)
            t,_=shape.row_at(chart,target_y)
            warped.append(tuple(round(xx,9) for xx in (t[3]+.61*t[1]*(x-r[3])/r[1],target_y,t[4]+.61*t[2]*(z-r[4])/r[2])))
        subparts=[(name,path,warped,[tuple(remap[i] for i in f) for f in qualified],False)]
    elif name.startswith('cranial-bone-'):
        role=name.removeprefix('cranial-bone-')
        path=BASE/'anatomy-wave79/ax-cranium-fossae-foramina-r5/canonical-final/export/constituents'/(role+'.10d')
        v,f=decode_source(path)
        placed=[(round(.78*x,9),round(1.5582+.78*z,9),round(.0088+.78*y,9)) for x,y,z in v]
        subparts=[(name,path,placed,f,True)]
    elif name in ('brain-registered','brain-vault-fitted'):
        import shape
        path=Path(INV['NEURO-BRAIN']['leaf']['path'])
        v,f=decode_source(path)
        c=midpoint(v)
        neural=shape.negative_profiles()['neural']['meningeal-boundary']
        bins=[]
        for n in range(35):
            y=-.055+(.078551+.055)*n/34
            nearby=[(x,z) for x,q,z in v if abs(q-y)<=.005]
            top=1.5275+(y+.055)*.69
            row,_=shape.row_at(neural,top)
            radial=max(((x/row[1])**2+((z-c[2])/row[2])**2)**.5 for x,z in nearby)
            factor=min(.66,.82/radial)
            bins.append((y,factor,1.,0.,0.))
        placed=[]
        for x,y,z in v:
            top=1.5275+(y+.055)*(.60 if name=='brain-vault-fitted' else .69)
            row,_=shape.row_at(neural,top)
            t,_=shape.row_at(bins,y)
            mix=max(0,min(1,(y+.055)/.020))
            source_z=(1-mix)*-.017+mix*c[2]
            fit=1-.37*mix if name=='brain-vault-fitted' else 1.
            datum=row[4] if name!='brain-vault-fitted' else (1-mix)*row[4]+mix*(-.029)
            placed.append((round(fit*t[1]*x,9),round(top,9),round(datum+fit*t[1]*(z-source_z),9)))
        subparts=[(name,path,placed,f,False)]
    elif name=='spinal-cord-registered':
        from components import groups
        import shape
        path=Path(INV['NEURO-SPINAL']['leaf']['path'])
        v,groups_=groups(path)
        f=next(g for g in groups_ if len(g)==4704)
        indices=sorted({i for q in f for i in q})
        ids={k:i for i,k in enumerate(indices)}
        pts=[v[i] for i in indices]
        neural=shape.negative_profiles()['neural']['meningeal-boundary']
        placed=[]
        for x,y,z in pts:
            target_y=1.054+(1.5275-1.054)*(y-.168)/(.466-.168)
            datum,_=shape.row_at(neural,target_y)
            placed.append((round(.86*x,9),round(target_y,9),round(datum[4]+.86*z,9)))
        subparts=[(name,path,placed,[tuple(ids[i] for i in q) for q in f],False)]
    elif name=='bilateral-dorsal-and-plantar-foot-bones':
        path=Path(INV['LIMB-FOOT-BONES']['leaf']['path'])
        v,f=decode_source(path)
        subparts=[]
        for sign in (1,-1):
            chosen=[q for q in f if sign*sum(v[i][0] for i in q)>0]
            indices={i for q in chosen for i in q}
            c=midpoint([v[i] for i in indices])
            vals=[(round(sign*.087+(x-c[0])*.63,9),round(.035+(z-c[2])*.56,9),round(.044+(y-c[1])*.60,9)) for x,y,z in v]
            select='left-foot-bones' if sign>0 else 'right-foot-bones'
            ids={k:i for i,k in enumerate(sorted(indices))}
            subparts.append((select,path,[vals[i] for i in sorted(indices)],[tuple(ids[i] for i in q) for q in chosen],True))
    else:
        raise ValueError(name)
    output=a.RUN/'paired'/name
    convert(output,a.ASSET+'#'+name,subparts)

if __name__=='__main__':
    if sys.argv[1]=='humeri':humeri()
    else:assembly_part(sys.argv[1])
