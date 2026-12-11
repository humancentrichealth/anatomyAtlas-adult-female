# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Native primary and local somatic chart, adapted from the Wave 62 female frame."""
import os
import json
import sys
from math import dist
from inventory import ROOT,N,W62
import shape

ASSET='urn:qualia:anatomy:medical-atlas:body:adult-reference:adult-female-registered-whole-body-somatic-skeletal-muscular-cardiopulmonary-abdominopelvic-and-craniospinal-continuity-assembly-skl2:r2'
SLUG=ASSET.split(':')[-2]
JOB='ADULT-FEMALE'
PRODUCER='w80-p1-adult-female-integrated-body'
RIGHTS='Copyright (c) 2026 Timothy Charles Holborn'
LICENSE='https://creativecommons.org/licenses/by-nc-nd/4.0/'
WALL=ASSET+'#female-somatic-and-contained-tissue'
TARGETS={k:ASSET+'#'+v for k,v in (
 ('neural','female-craniospinal-meningeal-neural-cavity'),
 ('thoracic','female-thoracic-pleuropericardial-visceral-cavity'),
 ('pelvic','female-abdominopelvic-peritoneal-gynecoid-cavity'))}
RUN=ROOT/os.environ.get('W80_RUN','integrated-a')
N.SLUG=SLUG

def header():
    return [f'// {RIGHTS}\n// CC BY-NC-ND 4.0 {LICENSE}','requires [capability("capability.invoke")];']

def word_rows():
    rows=[(ASSET,None,None,0.)]
    nodes={}
    points={name:v for name,_,v in W62.ANCHORS}
    for label,parent,arg in W62.ANCHORS:
        nodes[label]=len(rows)
        length=dist(arg,points[parent]) if parent else None
        limit=.28 if label.endswith(('hip','knee','ankle','shoulder','elbow','wrist')) else .05
        rows.append((ASSET+'#'+label,nodes.get(parent,0),length,limit))
    for scope,parent in [('neural','occiput'),('thoracic','thoracic-spine'),('pelvic','pelvis')]:
        rows.append((TARGETS[scope],nodes[parent],None,0.))
    for scope,organs in shapes_for_occupants().items():
        parent=nodes[{'neural':'occiput','thoracic':'thoracic-spine','pelvic':'pelvis'}[scope]]
        rows.extend((ASSET+'#'+name,parent,None,0.) for name in organs)
    authored=[]
    for iri,parent,length,limit in rows:
        fields=['iri:'+json.dumps(iri)]
        if parent is not None:fields.append(f'parent:{parent}')
        if length is not None:fields.append(f'bone_length_m:{length:.8f}')
        fields+=['swing_twist_rad:'+json.dumps([limit,limit,-limit,limit]),'epistemic_tier:6','confidence_q8:165']
        authored.append('{'+','.join(fields)+'}')
    return '['+','.join(authored)+']'

def loft(key,rings,caps=True):
    return N.invoke(key,'manifold.loft',f'{{sections:{json.dumps(rings,separators=(",",":"))},caps:{str(caps).lower()},interpolation:"linear"}}')

def join(rows,key,parts):
    specs=['{key:'+json.dumps(name)+',semantic_id:'+json.dumps(ASSET+'#'+name)+',mesh:'+handle+
           ',color:'+json.dumps(color)+',shading:"smooth"}' for name,handle,color in parts]
    rows.append(N.invoke(key,'manifold.sweep_assembly_profile','{title:"Adult female somatic and visceral preparation",parts:['+','.join(specs)+']}'))

def exterior(rows):
    tris=shape.outer_triangles()
    panels=[]
    for i,ofs in enumerate(range(0,len(tris),720)):
        a,b=[],[]
        for x,y,z in tris[ofs:ofs+720]:
            a.extend([x,x,z,x,x])
            b.extend([x,y,z,x,x])
        tag=f'panel{i}'
        rows.append(loft(tag,[a,b],False))
        rows.append(N.invoke(tag+'w','manifold.realize_instances',f'{{instances:{{prototype:{tag},points:[[0,0,0]]}}}}'))
        panels.append((f'cutaneous-panel-{i}',tag+'w',[.79,.68,.62,1]))
    join(rows,'panels',panels)
    rows.append(N.invoke('skin','manifold.realize_instances','{instances:{prototype:panels.mesh,points:[[0,0,0]]}}'))
    return len(tris)

def shapes_for_occupants():
    cores=shape.negative_profiles()
    # Filling tissues retain precise same-frame counterparts. Organ detail is provided in the registered external scene.
    def fill(rows,sx,sz,ay=0):
        return [(y,rx*sx,rz*sz,x,z+ay) for y,rx,rz,x,z in rows[1:-1]]
    neural=fill(cores['neural']['meningeal-boundary'],.76,.70)
    return {'neural':{'brainstem-cord-and-cerebral-occupancy':neural},
            'thoracic':{'left-pulmonary-occupancy':fill(cores['thoracic']['left-pleural-boundary'],.78,.79),
                        'right-pulmonary-occupancy':fill(cores['thoracic']['right-pleural-boundary'],.78,.79),
                        'cardiac-occupancy':fill(cores['thoracic']['pericardial-boundary'],.76,.77)},
            'pelvic':{'abdominal-visceral-occupancy':fill([r for r in cores['pelvic']['peritoneal-boundary'] if r[0]>.974],.75,.72),
                      'uterine-occupancy':[(.877,.006,.006,0,.028),(.891,.010,.008,0,.027),
                       (.905,.015,.011,0,.023),(.920,.022,.013,0,.020),(.934,.028,.013,0,.017),
                       (.944,.025,.011,0,.018),(.950,.014,.006,0,.020)],
                      'bladder-occupancy':[(.866,.006,.005,0,.048),(.880,.018,.009,0,.049),
                       (.896,.021,.010,0,.051),(.909,.017,.007,0,.053),(.921,.009,.004,0,.054)],
                      'anorectal-occupancy':[(.882,.006,.005,0,.004),(.900,.008,.005,0,-.002),
                       (.925,.010,.007,0,-.006),(.946,.011,.008,0,-.008),(.960,.005,.005,0,-.008)]}}

def compile_primary(stage):
    rows=header()
    exterior(rows)
    parts=[('cutaneous-envelope','skin',[.80,.66,.59,1])]
    selections={}
    cavities=shape.negative_profiles()
    for scope,entries in cavities.items():
        for name,profile in entries.items():
            tag=name.replace('-','_')
            rows.append(loft(tag,shape.radial_rows(profile,40,reverse=True)))
            parts.append((name,tag,[.76,.60,.51,1.]))
        for name,profile in shapes_for_occupants()[scope].items():
            tag=name.replace('-','_')
            rows.append(loft(tag,shape.radial_rows(profile,40)))
            parts.append((name,tag,[.54,.36,.34,1.]))
    join(rows,'body',parts)
    selections['somatic-native.10d']='body.container_10d'
    selections['somatic-native.png']='body.turntable_png'
    if stage=='scene-frame':
        rows.append(N.invoke('frame','manifold.compile_10d',f'{{mesh:body.mesh,entity_iri:"{ASSET}#registered-anatomical-assembly"}}'))
        selections['scene-frame.10d']='frame'
    if stage=='field':
        rows.append(N.invoke('sealed','manifold.seal_sdf_brick_10d',
             f'{{mesh:body.mesh,entity_iri:"{ASSET}",wall_iri:"{WALL}",lumen_iri:"{ASSET}#unclassified-void",resolution:56,padding:0.004,narrow_band_voxels:4.0}}'))
        rows.append(N.invoke('rigged','kinetics.compile_skl2_rig',f'{{source:sealed.asset,joints:{word_rows()}}}'))
        selections[SLUG+'.10d']='rigged.container_10d'
        selections[SLUG+'.sdfb']='sealed.field'
        selections['whole-section-source.10d']='sealed.asset'
    folder=RUN/'whole'/stage
    N.execute_vibe(folder,N.source(rows,selections),'whole.hmc')
    return folder
if __name__=='__main__':
    d=compile_primary(sys.argv[1])
    if sys.argv[1]=='raw':
        path=d/'export/somatic-native.10d'
        N.save(d/'topology.json',N.inspect_leaf(path))
        N.save(d/'intersection.json',N.intersection_screen(N.decode_geometry(path)))
