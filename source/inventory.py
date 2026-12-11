# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Reopen the admitted component surfaces before fitting the body frame."""
import importlib.util
import json
from pathlib import Path
import os

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent.parent
ANATOMY=Path('C:/github/anatomy')
os.environ['SYNTH_OUTPUT_ROOT']=str(ROOT)
os.environ['SYNTH_INPUT_ROOT']='C:/github'
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,file)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
prior=load('w76',BASE/'anatomy-wave76/dig-full-bowel-tract-r3/author.py')
N=prior.native
N.HERE=ROOT
W62=load('w62_female',BASE/'anatomy-wave62/adult-female-frame-r1/author.py')

REFERENCES=('ADULT-FEMALE','AX-CRANIUM','AX-FACE','AX-CRANIOVERTEBRAL','AX-CERVICAL','AX-THORACIC','AX-LUMBAR',
            'AX-RIBS','AX-PELVIS-BASE','AX-STERNUM-CAGE','LIMB-SHOULDER-BONES','LIMB-SHOULDER-JOINTS',
            'LIMB-FOREARM-BONES','LIMB-HAND-BONES','LIMB-LOWER-BONES','LIMB-FOOT-BONES','MUSC-UPPER','MUSC-LOWER',
            'MUSC-HEAD-NECK','MUSC-TRUNK','MUSC-PELVIC-FLOOR','NEURO-BRAIN','NEURO-SPINAL','CARD-HEART',
            'RESP-LUNGS','RESP-AIRWAY','DIG-LIVER-BILE','DIG-STOMACH','DIG-PANCREAS','DIG-INTESTINE','URO-KIDNEY','URO-LOWER','REPRO-FEMALE')

def scan():
    release=ANATOMY/'working/medical-atlas/production-wave-79/active-release.json'
    rows={x['job']:x for x in json.loads(release.read_text(encoding='utf-8'))['jobs']}
    hits={}
    for name in REFERENCES:
        if name not in rows:
            print('absent',name,flush=True)
            continue
        row=rows[name]
        file=row['files']['leaf']
        path=ANATOMY/file['path']
        if len(str(path))>=248:path=Path('\\\\?\\'+str(path))
        pinned=N.pin(path)
        assert pinned['sha256']==file['sha256'],name
        vertices,faces=N.decode_geometry(path)
        bounds=tuple(tuple(f(x[i] for x in vertices) for i in range(3)) for f in (min,max))
        hits[name]={'assetId':row['assetId'],'leaf':pinned,'members':row['files'],'boundsM':bounds,'faces':len(faces),
                    'scope':row.get('scope'),'openScope':row.get('openScope')}
        print(name,len(faces),[[round(v,4) for v in b] for b in bounds],flush=True)
    N.save(ROOT/'admitted-component-inventory.json',dict(source=N.pin(release),subjects=hits))

if __name__=='__main__':scan()
