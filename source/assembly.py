# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Place exact retained organ archetypes in the common female body coordinates."""
from math import cos, sin, pi
from pathlib import Path
import json
import sys
import author as a

# Target centres are independently measured teaching stations. Scale remains uniform and positive.
# Source authors use +X anatomical left unless otherwise declared in the source receipt.
PLACEMENTS={
 'AX-CRANIUM':((0,1.570,-.023),.70),
 'AX-FACE':((0,1.536,.016),.65),
 'AX-CERVICAL':((0,1.470,-.054),.61),
 'AX-THORACIC':((0,1.303,-.062),.86),
 'AX-LUMBAR':((0,1.1025,-.042),.77),
 'AX-PELVIS-BASE':((0,.944,-.019),.80),
 'AX-RIBS':((0,1.288,-.004),.76),
 'LIMB-SHOULDER-JOINTS':((0,1.321,-.015),.72),
 'LIMB-FOREARM-BONES':((.275,.939,.008),.79),
 'LIMB-HAND-BONES':((0,.768,.02),.65),
 'LIMB-LOWER-BONES':((.085,.450,-.013),.80),
 'LIMB-FOOT-BONES':((0,.034,.03),.64),
 'MUSC-HEAD-NECK':((0,1.483,-.004),.65),
 'MUSC-TRUNK':((0,1.15,-.008),.70),
 'MUSC-UPPER':((0,1.094,-.001),.96),
 'MUSC-LOWER':((0,.469,.024),.72),
 'NEURO-BRAIN':((0,1.571,-.039),.65),
 'NEURO-SPINAL':((0,1.254,-.054),1.21),
 'CARD-HEART':((.012,1.242,.029),.42),
 'RESP-LUNGS':((0,1.286,-.012),.64),
 'RESP-AIRWAY':((0,1.472,.002),.59),
 'DIG-LIVER-BILE':((-.035,1.114,.021),.56),
 'DIG-STOMACH':((.065,1.089,.021),.49),
 'DIG-PANCREAS':((.012,1.065,-.019),.60),
 'DIG-INTESTINE':((0,1.006,.012),.62),
 'URO-KIDNEY':((0,1.048,-.050),.66),
 'URO-LOWER':((0,.858,.051),.64),
 'REPRO-FEMALE':((0,.915,.017),.65),
}

def admitted(kind):
    item=json.loads((a.ROOT/'admitted-component-inventory.json').read_bytes())['subjects']
    if kind in item:return item[kind]
    def pin(p):
        from paired import stat_leaf
        return stat_leaf(p)
    if kind in ('left-hand-bones','right-hand-bones'):
        return pin(a.RUN/'paired'/kind/'export/component.10d')
    if kind.startswith('cranial-bone-') or kind=='brain-vault-fitted':
        return pin(a.RUN/'paired'/kind/'export/component.10d')
    if kind.endswith('-humeral-shaft'):
        return pin(a.RUN/'paired/humeral-shafts/export'/(kind+'.10d'))
    if kind in ('left-lower-registered','right-lower-registered'):
        return pin(a.RUN/'paired'/kind/'export/component.10d')
    if kind in ('left-lung-registered','right-lung-registered','spinal-cord-registered','brain-registered'):
        return pin(a.RUN/'paired'/kind/'export/component.10d')
    if kind in ('right-forearm','left-lower-bones','right-lower-bones','bilateral-dorsal-and-plantar-foot-bones'):
        return pin(a.RUN/'paired'/kind/'export/component.10d')
    if kind[:5] in ('left-','right'):
        from paired import LOWER,UPPER
        if kind.endswith(('shoulder_arm','forearm-muscles','hand')):
            stem=kind.removesuffix('-muscles') if kind.endswith('-forearm-muscles') else kind
            return pin(UPPER/(stem.replace('-','_',1)+'.10d'))
        return pin(LOWER/(kind+'.10d'))
    raise ValueError(kind)

for side,sign in [('left',1),('right',-1)]:
    PLACEMENTS[side+'-hand-bones']=((sign*.289,.759,.02),.40)
    PLACEMENTS[side+'-shoulder_arm']=((sign*.203,1.234,-.006),.66)
    PLACEMENTS[side+'-forearm-muscles']=((sign*.277,.936,.010),.71)
    PLACEMENTS[side+'-hand']=((sign*.294,.760,.019),.61)
    for muscle,y,z,x,scale in [('gluteus-maximus',.841,-.050,.084,.55),
        ('rectus-femoris',.640,.016,.087,.53),('biceps-femoris-long-head',.641,-.046,.089,.54),
        ('tibialis-anterior',.270,-.017,.081,.53),('soleus',.252,-.033,.084,.59)]:
        PLACEMENTS[side+'-'+muscle]=((sign*x,y,z),scale)

PAIRED=('right-forearm','left-lower-bones','right-lower-bones','bilateral-dorsal-and-plantar-foot-bones','left-hand-bones','right-hand-bones')
SCENE_KEYS={
 'viscera':('brain-vault-fitted','spinal-cord-registered','CARD-HEART','left-lung-registered','right-lung-registered','RESP-AIRWAY','DIG-LIVER-BILE','DIG-STOMACH',
            'DIG-PANCREAS','DIG-INTESTINE','URO-KIDNEY','URO-LOWER','REPRO-FEMALE'),
 'axial':(*(f'cranial-bone-{b}' for b in ('frontal','left-parietal','right-parietal','left-temporal','right-temporal','occipital','sphenoid','ethmoid')),'AX-FACE','AX-CERVICAL','AX-THORACIC','AX-LUMBAR','AX-PELVIS-BASE','AX-RIBS','MUSC-HEAD-NECK','MUSC-TRUNK'),
 'limbs':('LIMB-SHOULDER-JOINTS','LIMB-FOREARM-BONES',*(k for k in PAIRED if k not in ('left-lower-bones','right-lower-bones')), 'left-lower-registered','right-lower-registered','left-humeral-shaft','right-humeral-shaft'),
 'muscles':tuple(side+'-'+muscle for side in ('left','right') for muscle in
      ('shoulder_arm','forearm-muscles','hand','gluteus-maximus','rectus-femoris','biceps-femoris-long-head','tibialis-anterior','soleus')),
}
for key in ('LIMB-HAND-BONES','LIMB-LOWER-BONES','LIMB-FOOT-BONES','MUSC-UPPER','MUSC-LOWER'):
    PLACEMENTS.pop(key)
def placement(kind,local):
    if kind.startswith('cranial-bone-') or kind=='brain-vault-fitted':
        return local,1.
    if kind.endswith('-humeral-shaft') or kind in ('left-lower-registered','right-lower-registered'):
        return local,1.
    if kind=='right-forearm':
        return ((local[0],local[1]-.011,local[2]),1.)
    if kind=='bilateral-dorsal-and-plantar-foot-bones':
        return ((local[0],local[1]+.001,local[2]-.002),.97)
    if kind in ('left-lung-registered','right-lung-registered','spinal-cord-registered','brain-registered'):
        return local,1.
    return (local,1.) if kind in PAIRED else PLACEMENTS[kind]
def quote(x):
    return json.dumps(x,separators=(',',':'))

def transform(local_center,target,scale,kind=''):
    theta=.043 if kind=='NEURO-SPINAL' else 0.
    matrix=((1,0,0),(0,cos(theta),-sin(theta)),(0,sin(theta),cos(theta)))
    q=(cos(theta/2),sin(theta/2),0.,0.)
    if kind.endswith('-hand-bones') and kind not in PAIRED:
        matrix=((-1,0,0),(0,-1,0),(0,0,1))
        q=(0.,0.,0.,1.)
    t=tuple(b-sum(x*m for x,m in zip(local_center,r))*scale for b,r in zip(target,matrix))
    w,x,y,z=q
    tx,ty,tz=t
    dw=-(tx*x+ty*y+tz*z)/2
    dx=(w*tx+ty*z-tz*y)/2
    dy=(w*ty+tz*x-tx*z)/2
    dz=(w*tz+tx*y-ty*x)/2
    return [w,x,y,z,-dx,-dy,-dz,dw],t,matrix

def compose(frame,candidate,scope):
    keys=('NEURO-BRAIN',) if scope=='probe' else tuple(x for part in SCENE_KEYS.values() for x in part) if scope=='whole-body' else SCENE_KEYS[scope]
    rows=a.header()
    resources={}
    files=[('root-frame','10d',frame)]
    archetypes=[]
    instances=[]
    measured={}
    for kind in keys:
        entry=admitted(kind)
        local=tuple((u+v)/2 for u,v in zip(*entry['boundsM']))
        target,scale=placement(kind,local)
        role=kind.lower()
        resource='source-'+role
        p=Path(entry['leaf']['path'])
        files.append((resource,'10d',p))
        if scope!='probe':
            resources['leaves/'+role+'.10d']=resource
        archetypes.append('{leaf_key:'+quote('outputs/leaves/'+role+'.10d')+',resource:'+quote(resource)+
                          ',taxon_or_class_iri:'+quote(entry['assetId'])+'}')
        motor,translation,sign=transform(local,target,scale,kind)
        entity=a.ASSET+'#placement-'+role
        instances.append('{leaf_key:'+quote('outputs/leaves/'+role+'.10d')+',entity_iri:'+quote(entity)+
                        ',local_pga_motor:'+quote(motor)+f',uniform_scale:{scale:.8f}'+'}')
        spatial_points=[tuple(sum(x*m for x,m in zip(q,r))*scale+b for r,b in zip(sign,translation)) for q in __import__('itertools').product(*(zip(*entry['boundsM'])))]
        measured[kind]=dict(archetype=entry['leaf'],archetypeIri=entry['assetId'],placementIri=entity,
                localPgaMotor=motor,positiveUniformScale=scale,determinant=scale**3,
                translationM=translation,targetCentroidM=target,sourceBoundsM=entry['boundsM'],
                fittedBoundsM=tuple(tuple(f(q[i] for q in spatial_points) for i in range(3)) for f in (min,max)))
    rows.append(a.N.invoke('scene','manifold.compose_assembly_10d','{assembly_frame:"root-frame",archetypes:['+
                          ','.join(archetypes)+'],instances:['+','.join(instances)+']}'))
    outs={'scene-'+scope+'.10d':'scene.assembly'}
    # AREF resolves digest-bound retained bytes inside this trial HMC.
    for name,key in resources.items():outs[name]=('input',key)
    if scope=='probe':
        outs['leaves/neuro-brain.10d']=('input','source-neuro-brain')
    keys=[f'{{key:"scene-{scope}.10d",resource:scene.assembly}}']
    keys.extend('{key:'+quote(x)+',input:'+quote(y[1])+',kind:"10d"}' for x,y in outs.items() if x.startswith('leaves/'))
    source='\n'.join(rows)+'\nlet mut asset={files:['+','.join(keys)+']};\n'
    a.N.execute_vibe(candidate,source,'scene.hmc',files)
    a.N.save(candidate/'registration.json',dict(frame=a.N.pin(frame),placements=measured,coordinateSystem='metres; +X patient left; +Y superior; +Z anterior'))

if __name__=='__main__':
    scope=sys.argv[1]
    frame=Path(sys.argv[2])
    compose(frame,a.RUN/('registered-medical-'+scope),scope)
