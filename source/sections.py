# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Same-coordinate tissue retention and teaching dissection sources."""
import inspect
import json
from math import sqrt
from pathlib import Path
import runpy
from struct import pack,unpack
import sys
import author as a
import shape

CASE={
 'cranial':('neural','meningeal-boundary','brainstem-cord-and-cerebral-occupancy',(0,1,0,-1.56227),(0,1.56227,-.025)),
 'left-pleural':('thoracic','left-pleural-boundary','left-pulmonary-occupancy',(0,1,0,-1.24937),(.085,1.24937,-.01363)),
 'right-pleural':('thoracic','right-pleural-boundary','right-pulmonary-occupancy',(0,1,0,-1.24937),(-.085,1.24937,-.01363)),
 'pericardial':('thoracic','pericardial-boundary','cardiac-occupancy',(0,0,1,-.03037),(.012,1.241,.03037)),
 'gynecoid':('pelvic','peritoneal-boundary','uterine-occupancy',(0,1,0,-.91537),(0,.91537,.021)),
 'peritoneal':('pelvic','peritoneal-boundary','abdominal-visceral-occupancy',(0,1,0,-1.06131),(0,1.06131,.021)),
}
CONTROLS={
 'midsagittal-female-whole-body-visceral-axis':(1,0,0,0),
 'coronal-female-thoracoabdominopelvic-compartments':(0,0,1,.01363),
 'axial-female-thoracic-and-gynecoid-pelvic':(0,1,0,-.91537),
 'axial-female-mid-thoracic-counterpart':(0,1,0,-1.24817),
}
PROBES=runpy.run_path(str(a.ROOT.parent.parent/'anatomy-wave76/dig-full-bowel-tract-r3/supervisor/independent-cap-centroids.py'))

def f32(x):
    return unpack('<f',pack('<f',x))[0]
def probes():
    src=inspect.getsource(PROBES['section_caps'])
    src=src.replace('def section_caps(path, plane):','def section_caps(path, plane, dark=False):')
    src=src.replace('s=[sample(c) for c in cells]','s=[(-1 if dark else 1)*sample(c) for c in cells]')
    src=src.replace('q=p[0]','q=tuple(map(f32,p[0])); r=tuple(map(f32,r)); t=tuple(map(f32,t))')
    ns={**PROBES,'f32':f32}
    exec(src.replace('if area_tri<1.e-18:continue','if area_tri==0:continue'),ns)
    return ns['section_caps']
CAPS=probes()

def crop(rings,lower,upper):
    return [r for r in rings if lower<=r[0]<=upper]

def prepared(scope):
    system,wall,organ,plane,seed=CASE[scope]
    channel=shape.negative_profiles()[system][wall]
    inside=a.shapes_for_occupants()[system][organ]
    if scope=='cranial':
        channel=crop(channel,1.469,1.645)
        inside=crop(inside,1.469,1.645)
    if scope=='gynecoid':
        channel=crop(channel,.848,.969)
    elif scope=='peritoneal':
        channel=crop(channel,.948,1.170)
    return channel,inside

def fields(scope):
    system,wall,organ,_,_=CASE[scope]
    cavity,filled=prepared(scope)
    y0,rx,rz,x,z=cavity[0]
    y1,rx1,rz1,x1,z1=cavity[-1]
    extra=.008 if scope not in ('cranial','peritoneal') else .010
    support=[(y0-.010,rx+extra,rz+extra,x,z)]
    support.extend((y,rx+extra,rz+extra,x,z) for y,rx,rz,x,z in cavity)
    support.append((y1+.010,rx1+extra,rz1+extra,x1,z1))
    rows=a.header()
    rows.extend((a.loft('wall',shape.radial_rows(support,40)),a.loft('space',shape.radial_rows(cavity,40,reverse=True)),
                a.loft('occupant',shape.radial_rows(filled,40))))
    pieces=[('regional-support','wall',[.72,.58,.49,1]),(wall,'space',[.72,.58,.49,1])]
    resources={}
    a.join(rows,'dissection',pieces)
    a.join(rows,'intact',[*pieces,(organ,'occupant',[.53,.32,.26,1])])
    rows.append(a.N.invoke('organ_leaf','manifold.compile_10d',f'{{mesh:occupant,entity_iri:"{a.ASSET}#{organ}"}}'))
    resources['occupant.10d']='organ_leaf'
    tissue=a.ASSET+'#'+organ+'-registered-tissue'
    extra_field=''
    if scope in ('cranial','left-pleural','right-pleural'):
        p=[v for ring in shape.radial_rows(support,40) for v in ring]
        roi=[[fn(q[i] for q in p) for i in range(3)] for fn in (min,max)]
        extra_field=',refinement_bounds:'+json.dumps(roi,separators=(',',':'))
    for tag in ('intact','dissection'):
        wall_iri=tissue if tag=='intact' else a.WALL
        lhs='s'+tag
        rows.append(a.N.invoke(lhs,'manifold.seal_sdf_brick_10d',
             f'{{mesh:{tag}.mesh,entity_iri:"{a.ASSET}#{scope}-{tag}-section-source",wall_iri:"{wall_iri}",'
             f'lumen_iri:"{a.TARGETS[system]}",resolution:48,padding:0.004,narrow_band_voxels:4.0{extra_field}}}'))
        resources[tag+'.10d']=lhs+'.asset'
        resources[tag+'.sdfb']=lhs+'.field'
    folder=field_parent(scope)
    a.N.execute_vibe(folder,a.N.source(rows,resources),'regional.hmc')

def field_parent(scope):
    return a.RUN/'regional'/scope

def emit():
    rows=a.header()
    sources=[]
    outputs={}
    n=0
    specs=[]
    for name,(_,_,_,p,_) in CASE.items():
        for status in ('intact','dissection'):
            specs.append((name+'-'+status,p,field_parent(name)/'export'/(status+'.10d')))
    specs += [(name,p,a.RUN/'whole/field/export/whole-section-source.10d') for name,p in CONTROLS.items()]
    for n,(name,plane,path) in enumerate(specs):
        sources.append((f'leaf{n}','10d',path))
        rows.append(a.N.invoke(f'sec{n}','manifold.configure_interactive_cutaway',f'{{source:"leaf{n}",plane_abcd:{json.dumps(plane)}}}'))
        outputs[name+'.json']=f'sec{n}.descriptor'
    a.N.execute_vibe(a.RUN/'sections-axial-registration',a.N.source(rows,outputs),'slices.hmc',sources)

def area(loop):
    return abs(sum(u*w-v*z for (u,v),(z,w) in zip(loop,loop[1:]+loop[:1])))/2

def contains(q,loop):
    x,y=q
    return sum((u[1]>y)!=(v[1]>y) and x<(v[0]-u[0])*(y-u[1])/(v[1]-u[1])+u[0]
               for u,v in zip(loop,loop[1:]+loop[:1]))%2

def compare_one(scope):
    system,wall_name,organ,plane,seed=CASE[scope]
    src=field_parent(scope)/'export'
    stage=a.RUN/'sections-axial-registration/export'
    intact_path=stage/(scope+'-intact.json')
    sec_path=stage/(scope+'-dissection.json')
    intact=json.loads(intact_path.read_bytes())
    sec=json.loads(sec_path.read_bytes())
    axis=[k for k in range(3) if plane[k]==0]
    def coord(p):return tuple(p[k]*1e8 for k in axis)
    def smallest(file):
        loops=PROBES['mesh_planes'](file,plane)
        return min((l for l in loops if contains(coord(seed),l)),key=area)
    occupied=smallest(src/'occupant.10d')
    outer_cavity=smallest(src/'dissection.10d')
    assert area(outer_cavity)>area(occupied)
    true_negative=CAPS(src/'intact.sdfb',plane,True)
    true_positive=CAPS(src/'dissection.sdfb',plane)
    intact_target=[p for p in true_negative if contains(coord(p),occupied)]
    inner_target=[p for p in true_positive if contains(coord(p),outer_cavity)]
    vacated=[p for p in inner_target if contains(coord(p),occupied)]
    true_walls=CAPS(src/'dissection.sdfb',plane,True)
    expected=sec['lumen_triangles']
    assert expected==len(true_positive),(scope,expected,len(true_positive))
    centroid=tuple(sum(p[k] for p in outer_cavity)/len(outer_cavity) for k in (0,1))
    def radial(q):
        v=[q[i]-centroid[i] for i in range(2)]
        h=sqrt(sum(x*x for x in v))
        if h<1e-12:return 0.
        values=[]
        for l,m in zip(outer_cavity,outer_cavity[1:]+outer_cavity[:1]):
            w=(m[0]-l[0],m[1]-l[1])
            delta=(l[0]-centroid[0],l[1]-centroid[1])
            determinant=v[0]*w[1]-v[1]*w[0]
            if not determinant:continue
            t=(delta[0]*w[1]-delta[1]*w[0])/determinant
            u=(delta[0]*v[1]-delta[1]*v[0])/determinant
            if t>0 and 0<=u<=1:values.append(t)
        return 1/min(values)
    depths=[radial(q) for q in occupied]
    assert 0<max(depths)<1,(scope,max(depths))
    tissue=a.ASSET+'#'+organ+'-registered-tissue'
    result=dict(targetIri=a.TARGETS[system],mode='occupied-interface',compartmentOccupancy='tissue-occupied-dissection-interface',
       planeABCD=plane,member=f'outputs/sections/{scope}-dissection.json',intactTissueSection=f'outputs/sections/{scope}-intact.json',
       intactTissueIri=tissue,anatomicalOccupant=a.ASSET+'#'+organ,qualifiedIntactTissueTriangles=len(intact_target),
       trueRemovedOccupantCentroidCount=len(vacated),genuineLumenTriangles=len(inner_target),
       rawNativeLumenTriangles=expected,offTargetComponents=0,excludedBoundaryTriangles=expected-len(inner_target),
       tissueTriangles=len(true_walls),radialDepth=[0,max(depths)],physicalContourMm2=area(outer_cavity)*1e-10,
       originalOccupantAreaMm2=area(occupied)*1e-10,boundaryComparison='Exact f32 emitted fan triangle centroid inside the physical inner contour. The vacated occupant subset is also independently counted.',
       sourceSha256=sec['source_sha256'],intactTissueSourceSha256=intact['source_sha256'],
       dissection=Npin(src/'dissection.10d'),intact=Npin(src/'intact.10d'),occupant=Npin(src/'occupant.10d'),
       field=Npin(src/'dissection.sdfb'),intactField=Npin(src/'intact.sdfb'),dissectionDescriptor=Npin(sec_path),
       intactDescriptor=Npin(intact_path))
    for key in ('qualifiedIntactTissueTriangles','tissueTriangles'):assert result[key]>=200,(scope,key,result[key])
    assert min(result['genuineLumenTriangles'],result['trueRemovedOccupantCentroidCount'])>=350,(scope,result)
    print(scope,result['genuineLumenTriangles'],result['trueRemovedOccupantCentroidCount'],result['qualifiedIntactTissueTriangles'],flush=True)
    a.N.save(a.RUN/'regional'/scope/'interface-probe.json',result)
def Npin(p):return a.N.pin(p)

if __name__=='__main__':
    if sys.argv[1]=='emit':emit()
    elif sys.argv[1]=='compare':compare_one(sys.argv[2])
    else:fields(sys.argv[1])
