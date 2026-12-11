# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Freeze the integrated body, exact retained assembly, and occupied interfaces."""
from pathlib import Path
import json
import os
import re
import sys
import subprocess
import author as a
import sections as s
import replay

N=a.N
C=a.ROOT/'canonical-occupied'
E=C/'export'
H=C/(a.SLUG+'.hmc')
LEAF=E/(a.SLUG+'.10d')
NS='urn:qualia:anatomy:atlas:'
RDFS='http://www.w3.org/2000/01/rdf-schema#'
DCT='http://purl.org/dc/terms/'
FMA='http://purl.org/sig/ont/fma/fma'
UB='http://purl.obolibrary.org/obo/UBERON_'
HOLDER='Timothy Charles Holborn'
OPEN='Adult female regional and systemic teaching geometry in a common metric body chart. Inline native tissue keeps craniospinal, pulmonary, cardiac, abdominal, uterine, bladder and anorectal occupancy. Separately authored site-fit and byte-identical retained anatomical leaves provide the detailed internal scene. Cuts identify registered teaching interfaces for occupied compartments. System registration uses measured geometry, not an individual physiological contact simulation. Peripheral nerve routing, perfusion, respiratory motion, global contact mechanics, clinical validation, privacy and population-specific fit remain open.'
SCOPE='Registered female whole-body somatic envelope including head, hands and feet, skeletal and muscular internal systems, bilateral lungs and mediastinal heart, abdominopelvic viscera and female reproductive organ assembly, and continuous craniospinal axis.'
OLD='urn:qualia:anatomy:medical-atlas:body:adult-reference:adult-female-registered-axial-pelvic-thoracic-and-limb-reference-envelope:r1'
SCENE=a.ASSET+'#registered-anatomical-assembly'
ASSEMBLY=a.RUN/'registered-medical-whole-body'
REPLAY=a.RUN/'verified-placement-medical'
CUTS=a.RUN/'sections-axial-registration/export'
PRIMARY=a.RUN/'whole/field/export'
CARRIER=a.RUN/'whole/raw'
TERMS={
 '':{FMA+'67812':'female adult human body'},
 'placement-brain-vault-fitted':{FMA+'50801':'brain',UB+'0000955':'brain'},
 'placement-spinal-cord-registered':{FMA+'7647':'spinal cord',UB+'0002240':'spinal cord'},
 'placement-left-lung-registered':{FMA+'7310':'left lung'},
 'placement-right-lung-registered':{FMA+'7309':'right lung'},
 'placement-card-heart':{FMA+'7088':'heart'},
 'placement-dig-liver-bile':{FMA+'7197':'liver',UB+'0002107':'liver'},
 'placement-dig-stomach':{FMA+'7148':'stomach'},
 'placement-dig-pancreas':{FMA+'7198':'pancreas',UB+'0001264':'pancreas'},
 'placement-uro-kidney':{FMA+'7203':'kidney',UB+'0002113':'kidney'},
 'bladder-occupancy':{FMA+'15900':'urinary bladder'},
 'uterine-occupancy':{FMA+'17558':'uterus',UB+'0000995':'uterus'},
}
TYPE='tissue-occupied-dissection-interface'

def save(name,value):
    N.save(C/name,value)
def write(name,data):
    (C/name).write_text(data,encoding='utf-8',newline='\n')
def loc(iri,term):
    return f'<{iri}> <{term[0]}> {term[1]} .'
def term(v):return '<'+v+'>'
def qs(vault,subject,predicate,log):
    return N.sparql(vault,f'SELECT ?id WHERE {{ <{subject}> <{predicate}> ?id . }}',C/log)

def semantic():
    C.mkdir(exist_ok=True)
    report=json.loads((REPLAY/'scene-component-replay.json').read_bytes())
    reg=json.loads((ASSEMBLY/'registration.json').read_bytes())['placements']
    graph=[f'# {a.RIGHTS}',f'# CC BY-NC-ND 4.0 {a.LICENSE}']
    def lit(s,p,value):graph.append(loc(s,(p,json.dumps(value))))
    def rel(s,p,value):graph.append(loc(s,(p,term(value))))
    lit(a.ASSET,RDFS+'label','Adult female registered somatic and visceral body')
    lit(a.ASSET,NS+'scope',SCOPE)
    lit(a.ASSET,NS+'openScope',OPEN)
    for pred in ('creator','rightsHolder'):lit(a.ASSET,DCT+pred,HOLDER)
    lit(a.ASSET,DCT+'rights',a.RIGHTS)
    rel(a.ASSET,DCT+'license',a.LICENSE)
    rel(a.ASSET,DCT+'relation',OLD)
    rel(a.ASSET,NS+'hasRegisteredAssembly',SCENE)
    lit(SCENE,NS+'nativeHmcMember',report['assemblyMember'])
    lit(SCENE,NS+'visibilityMode','separate resolved interior anatomy layer with exterior hidden')
    for kind,row in reg.items():
        rr=report['verifiedAREFIOVRINST'][kind.lower()]
        ent=row['placementIri']
        rel(SCENE,NS+'hasPlacedComponent',ent)
        rel(ent,NS+'hasConstituentSource',row['archetypeIri'])
        lit(ent,NS+'nativeHmcMember',rr['member'])
        lit(ent,NS+'sourceSha256',rr['sha256'])
    for target in a.TARGETS.values():
        rel(a.ASSET,NS+'hasCompartment',target)
        lit(target,'urn:qualia:compartmentOccupancy',TYPE)
    for name,(family,_,occupant,_,_) in s.CASE.items():
        query=a.ASSET+'#'+name+'-dissection-section'
        rel(a.ASSET,NS+'hasSection',query)
        rel(query,NS+'sectionOf',a.TARGETS[family])
        rel(query,NS+'retainsIntactOccupancy',a.ASSET+'#'+occupant)
    for kind,refs in TERMS.items():
        for iri in refs:
            pred=NS+'broaderAnatomicalReference' if kind in ('placement-dig-liver-bile','placement-uro-kidney') else NS+'anatomicalReference'
            rel(a.ASSET+('#'+kind if kind else ''),pred,iri)
    txt='\n'.join(graph)+'\n'
    for title in ('element',a.SLUG):write(title+'.n3',txt)
    write('authorship.n3','\n'.join(r for r in graph if r.startswith('#') or '<'+DCT in r)+'\n')
    write('element.shacl.ttl',f'# {a.RIGHTS}\n# CC BY-NC-ND 4.0 {a.LICENSE}\n@prefix sh: <http://www.w3.org/ns/shacl#> .\n<{a.ASSET}#Shape> a sh:NodeShape ; sh:targetNode <{a.ASSET}> ; sh:nodeKind sh:IRI .\n')
    write('element.shex',f'# {a.RIGHTS}\n# CC BY-NC-ND 4.0 {a.LICENSE}\nPREFIX a: <{NS}>\n<Body> {{ a:hasCompartment IRI {{3}} ; a:hasRegisteredAssembly IRI }}\n')
    write('partonomy-rules.n3',f'# {a.RIGHTS}\n# CC BY-NC-ND 4.0 {a.LICENSE}\n@prefix a: <{NS}> .\n{{ ?x a:hasRegisteredAssembly ?s . ?s a:hasPlacedComponent ?v . }} => {{ ?x a:hasRegisteredComponent ?v . }} .\n')
    layers=('Body and filled compartment mechanics','Skeletal parent hierarchy','Unmodeled','Unmodeled','Visceral and neural gross anatomy','Unmodeled','L6QuantumPhysics')
    write('manifest.q42.yaml',f'# {a.RIGHTS}\n# CC BY-NC-ND 4.0 {a.LICENSE}\nschema: yaml-ld-q42\nversion: 2\nentity_iri: "{a.ASSET}"\nstrata:\n'+''.join(f'  L{i}: {n}\n' for i,n in enumerate(layers))+'  L6QuantumPhysics: Unmodeled\n')
    write('species.md',f'# {a.RIGHTS}\n# CC BY-NC-ND 4.0 {a.LICENSE}\n\n{SCOPE}\n\n{OPEN}\n')
    ont={}
    by_iri={iri:label for subset in TERMS.values() for iri,label in subset.items()}
    for key,label in sorted(by_iri.items()):
        native=Path('C:/github/ontology/biomedical')/('FMA/fma.q42' if key.startswith(FMA) else 'uberon/uberon.q42')
        rows=qs(native,key,RDFS+'label',key.rsplit('/',1)[-1]+'-native-label.log')
        assert label in {x['?id'].split('@')[0].casefold() for x in rows},(key,label,rows)
        ont[key]=dict(expected=label,vault=N.pin(native),nativeRows=rows)
    save('ontology-readback.json',ont)
    parity={}
    for title in ('element',a.SLUG):
        path=C/(title+'.q42')
        if not path.exists():N.native(['compile','--source',C/(title+'.n3'),'--out',path,'--format','n3'],C/(title+'-compile.log'))
        expected=[(a.ASSET,NS+'hasRegisteredAssembly',{SCENE}),(SCENE,NS+'nativeHmcMember',{'outputs/scene-whole-body.10d'}),
                  (a.ASSET,NS+'hasCompartment',set(a.TARGETS.values())),(a.ASSET,DCT+'license',{a.LICENSE}),
                  (a.ASSET,DCT+'rightsHolder',{HOLDER})]
        expected.extend((target,'urn:qualia:compartmentOccupancy',{TYPE}) for target in a.TARGETS.values())
        observations=[]
        for j,(iri,pred,truth) in enumerate(expected):
            values=qs(path,iri,pred,title+f'-q42-{j}.log')
            real={x['?id'].strip('<>"') for x in values}
            assert real==truth,(iri,pred,real,truth)
            observations.append(dict(subject=iri,predicate=pred,objects=sorted(real)))
        parity[title]=dict(vault=N.pin(path),nativeReadback=observations)
    save('semantic-parity.json',parity)

def sections():
    data={}
    for name in s.CASE:
        p=a.RUN/'regional'/name/'interface-probe.json'
        row=json.loads(p.read_bytes())
        assert row['trueRemovedOccupantCentroidCount']>=350 and row['qualifiedIntactTissueTriangles']>=200
        row['wholeNativeAnchorSource']=N.pin(CARRIER/'export/somatic-native.10d')
        row['nativeOccupancyInterpretation']=TYPE
        row['registeredInnerBoundaryCapTriangles']=row['genuineLumenTriangles']
        row['excludedNativeBoundaryTriangles']=row['excludedBoundaryTriangles']
        row['preexistingClearanceTriangles']=row['registeredInnerBoundaryCapTriangles']-row['trueRemovedOccupantCentroidCount']
        row['genuineLumenTriangles']=row['trueRemovedOccupantCentroidCount']
        row['excludedBoundaryTriangles']=row['rawNativeLumenTriangles']-row['genuineLumenTriangles']
        row['boundaryComparison']='Exact f32 emitted centroid in the same-coordinate original occupant and physical dissection contour. Existing clearance and raster fringes are excluded and separately measured.'
        data[name]=row
    save('occupied-interface-matrix.json',data)
    return data

def pack_body():
    report=sections()
    files={}
    def add(member,kind,source):
        assert source.is_file(),source
        files[member]=(f'resource{len(files)}',kind,source)
    for ext in ('10d','sdfb'):
        name=a.SLUG+'.'+ext
        add(name,ext,PRIMARY/name)
    add('whole-section-source.10d','10d',PRIMARY/'whole-section-source.10d')
    for child in sorted((ASSEMBLY/'export/leaves').glob('*.10d')):
        add('leaves/'+child.name,'10d',child)
    add('scene-whole-body.10d','10d',ASSEMBLY/'export/scene-whole-body.10d')
    for name in ('registered-internal-anterior.png','registered-internal-three-quarter.png'):
        add('internal-views/'+name,'png',REPLAY/name)
    for key in ('registration.json','scene-component-replay.json'):
        add('verification/'+key,'json',(ASSEMBLY if key=='registration.json' else REPLAY)/key)
    add('verification/admitted-component-inventory.json','json',a.ROOT/'admitted-component-inventory.json')
    add('verification/component-fit-diagnostic.json','json',a.ROOT/'component-fit-diagnostic.json')
    add('verification/cranial-contact-native.json','json',a.RUN/'brain-vault-fitted-cranial-crossings.json')
    add('verification/whole-topology.json','json',CARRIER/'topology.json')
    add('verification/whole-intersections.json','json',CARRIER/'intersection.json')
    add('authoring/whole-native.vibe','vibe',a.RUN/'whole/field/source.vibe')
    add('authoring/occupied-cuts.vibe','vibe',a.RUN/'sections-axial-registration/source.vibe')
    add('authoring/assembly.vibe','vibe',ASSEMBLY/'source.vibe')
    for key,proof in report.items():
        add('sections/'+key+'-intact.json','json',Path(proof['intactDescriptor']['path']))
        add('sections/'+key+'-dissection.json','json',Path(proof['dissectionDescriptor']['path']))
        for member,kind,file in [('intact','10d','intact'),('dissection','10d','dissection'),('occupant','10d','occupant'),
                                 ('dissection','sdfb','field'),('intact','sdfb','intactField')]:
            add(f'registered/{key}-{member}.{kind}',kind,Path(proof[file]['path']))
        add('authoring/registered-'+key+'.vibe','vibe',a.RUN/'regional'/key/'source.vibe')
    for key in s.CONTROLS:
        add('diagnostics/'+key+'.json','json',CUTS/(key+'.json'))
    for p in sorted((a.RUN/'paired').rglob('coordinate-derivation.json')):
        add('verification/'+p.parent.name+'-native-derivation.json','json',p)
        add('authoring/'+p.parent.name+'-derived.vibe','vibe',p.parent/'source.vibe')
    for file in ('inventory','author','shape','sections','assembly','paired','registration_check','replay','package','components','cranial_audit'):
        add('authoring/'+file+'.py','text',a.ROOT/(file+'.py'))
    for name,ext in ((a.SLUG+'.q42','q42'),('element.q42','q42'),(a.SLUG+'.n3','n3'),('element.n3','n3'),('authorship.n3','n3'),
        ('element.shacl.ttl','ttl'),('element.shex','text'),('partonomy-rules.n3','n3'),('manifest.q42.yaml','yaml'),('species.md','text'),
        ('semantic-parity.json','json'),('ontology-readback.json','json'),('occupied-interface-matrix.json','json')):
        add(name,ext,C/name)
    body=','.join(f'{{key:"{member}",input:"{key}",kind:"{kind}"}}' for member,(key,kind,_) in files.items())
    source=f'// {a.RIGHTS}\n// CC BY-NC-ND 4.0 {a.LICENSE}\nlet mut asset={{files:[{body}]}};\n'
    N.execute_vibe(C,source,H.name,files.values())

def verify():
    raw=CARRIER/'export/somatic-native.10d'
    item=N.inspect_leaf(LEAF)
    assert item['meshTriangles']>=6000 and all(item[k] for k in ('hasHolo','hasSdfb','hasCbld','hasSkl2'))
    assert N.decode_geometry(LEAF)==N.decode_geometry(raw)
    b=a.prior.binary_sections(LEAF) if hasattr(a,'prior') else replay.parts(LEAF.read_bytes())[0]
    assert b[24]==(E/(a.SLUG+'.sdfb')).read_bytes()
    assert b[16][:4]==b'SKL2'
    joint={}
    for iri in a.TARGETS.values():
        q=replay.qhash(iri).to_bytes(8,'little')
        joint[iri]=b[16].index(q,32)
    twin=N.reopen_overlay(C)
    N.native(['preview','--asset',LEAF,'--out',C/'preview'],C/'preview.log')
    save('preview-source.json',dict(nativePrimary=N.pin(LEAF),matchingCanonicalHmcMember='outputs/'+a.SLUG+'.10d',
          scope='Pinned native standalone optics on the byte-identical HMC primary. The larger referenced scene is reviewed by independent world-coordinate raster.'))
    verify=N.verify_overlay(C)
    parity=N.verify_hmc_members(H,E,[a.SLUG+'.10d',a.SLUG+'.sdfb','element.q42',a.SLUG+'.q42'])
    registered=replay.actual_scene(H)
    assert len(registered)>=44 and all(x['determinant']>0 for x in registered.values())
    save('native-verification.json',dict(native=item,strict=N.pin(twin),source=N.pin(raw),outputValidation=verify,
          actualHmcMemberParity=parity,rigTargetOffsets=joint,assemblyMember='outputs/scene-whole-body.10d',nativeReferenceLeafSlots=len(registered)))

def validate_model():
    pts,_=N.decode_geometry(LEAF)
    length=max(p[1] for p in pts)-min(p[1] for p in pts)
    records=[('height_or_length_m',length,'Derived'),
              ('kinematic_solver_regime','Bilateral metric skeletal reference rig','ModelAssumption'),
              ('body_mass_kg',None,'Unknown'),('cortical_bmd_g_cm3',None,'Unknown'),
              ('joint_swing_twist_limits',[.28,.28,-.28,.28],'ModelAssumption'),
              ('musculotendon_actuation_pathways',None,'Unknown'),
              ('multiscale_strata_l0_l6',['L0','L1','L2','L3','L4','L5','L6QuantumPhysics'],'Derived')]
    inputs=dict(subject_class='HumanAnatomy',asset_10d_path=str(LEAF),
         fields=[dict(name=k,value=v,claim_basis=b) for k,v,b in records],
         data_ttl=(C/'element.n3').read_text(encoding='utf-8'),
         shapes_ttl=(C/'element.shacl.ttl').read_text(encoding='utf-8'))
    init=dict(jsonrpc='2.0',id=1,method='initialize',params=dict(protocolVersion='2025-03-26',capabilities={},
                     clientInfo=dict(name=a.PRODUCER,version='1')))
    call=dict(jsonrpc='2.0',id=2,method='tools/call',params=dict(name='synth_validate_model',arguments=inputs))
    cmd=subprocess.run([str(N.SYNTH),'mcp'],cwd=a.ROOT,env=os.environ.copy(),capture_output=True,
         input='\n'.join(map(json.dumps,[init,dict(jsonrpc='2.0',method='notifications/initialized'),call]))+'\n',encoding='utf-8',timeout=180,check=True)
    response=next(m['result'] for m in map(json.loads,cmd.stdout.splitlines()) if m.get('id')==2)
    report=response.get('structuredContent') or json.loads(response['content'][0]['text'])
    assert report['status']=='pass' and report['shacl_extension_validation']['conforms']
    save('model-validation.json',report)

def handoff():
    reviewed=json.loads((C/'occupied-interface-matrix.json').read_bytes())
    checked=json.loads((C/'native-verification.json').read_bytes())
    twin=C/'strict'/H.name
    files={k:N.pin(p) for k,p in {'leaf':LEAF,'field':E/(a.SLUG+'.sdfb'),'bundle':H,'elementVault':E/'element.q42',
         'structureVault':E/(a.SLUG+'.q42')}.items()}
    views={k:N.pin(C/'preview'/f'{v}-view-assumed.png') for k,v in [('front','front'),('side','side'),('threeQuarter','three-quarter')]}
    receipt=N.pin(C/'occupied-interface-matrix.json')
    verification=N.pin(E/'verification/scene-component-replay.json')
    proof=N.pin(E/'verification/component-fit-diagnostic.json')
    evidence=[receipt,verification,proof,N.pin(C/'native-verification.json'),N.pin(C/'ontology-readback.json'),N.pin(C/'preview-source.json'),
        N.pin(E/'internal-views/registered-internal-anterior.png'),N.pin(E/'internal-views/registered-internal-three-quarter.png'),N.pin(a.RUN/'native-world-cranial-clearance.json'),N.pin(C/'model-validation.json')]
    def access(name):
        x={k:v for k,v in reviewed[name].items() if k in ('mode','member','sourceSha256','genuineLumenTriangles',
          'rawNativeLumenTriangles','tissueTriangles','offTargetComponents','excludedBoundaryTriangles','boundaryComparison',
          'intactTissueSection','intactTissueIri','intactTissueSourceSha256','qualifiedIntactTissueTriangles','radialDepth')}
        x.update(intactPrimarySha256=files['leaf']['sha256'],cutawayReceipt=receipt,
                 intactRegistrationEvidence=proof,sameCoordinateInterfaceProof=receipt,
                 trueRemovedOccupantCentroidCount=reviewed[name]['trueRemovedOccupantCentroidCount'])
        return x
    targets={}
    for sysname,main,peers in [('neural','cranial',()),('thoracic','left-pleural',('right-pleural','pericardial')),('pelvic','gynecoid',('peritoneal',))]:
        x=access(main)
        x['artifacts']=evidence
        x['counterparts']=[access(peer) for peer in peers]
        targets[a.TARGETS[sysname]]=x
    planes={}
    for k,v in s.CONTROLS.items():
        p=CUTS/(k+'.json')
        planes[k]=dict(member='outputs/diagnostics/'+p.name,planeAbcd=v,
                       reason='Exact whole source morphological plane; separately registered occupancy and dissection comparisons supply scored sections.')
    sel=a.ROOT/'selection.json'
    N.save(sel,dict(job=a.JOB,producer=a.PRODUCER,assetId=a.ASSET,scope=SCOPE,openScope=OPEN,mode='repaired',packageRoot=a.ROOT.as_posix(),
         files=files,threeViews=views,strictHmc=N.pin(twin),reviewEvidence=evidence))
    pins={sel,twin,*[Path(x['path']) for x in [*files.values(),*views.values(),*evidence]]}
    pins.update(p for p in C.rglob('*') if p.is_file() and 'strict' not in p.relative_to(C).parts and p.suffix!='.lock')
    def pin(p):
        q=str(p.resolve())
        return N.pin(Path('\\\\?\\'+q)) if len(q)>=249 else N.pin(p)
    N.save(a.ROOT/'producer-handoff.json',dict(schema='qualia.anatomy.producer-handoff/v1',wave=80,job=a.JOB,producer=a.PRODUCER,
         assetId=a.ASSET,scope=SCOPE,openScope=OPEN,candidateRun=C.name,packageRoot=a.ROOT.as_posix(),candidateMember='outputs/'+a.SLUG+'.10d',
         selection=N.pin(sel),hmc=N.pin(H),nativeLeaf=N.pin(LEAF),strictHmc=N.pin(twin),reopenMatch=True,
         sections=reviewed,targetReviews=targets,planeReviews=planes,meshTriangleCount=checked['native']['meshTriangles'],
         assemblyReview=verification,artifacts=list(map(pin,sorted(pins)))))

if __name__=='__main__':
    {'semantic':semantic,'pack':pack_body,'verify':verify,'handoff':handoff,'validate':validate_model}[sys.argv[1]]()
