# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Confirm actual intracranial cortical clearance and medullary passage from native world meshes."""
from collections import defaultdict
from math import dist,sin
from pathlib import Path
import json
import author as a
import replay

def rays(points,faces,axis):
    y,z=[k for k in range(3) if k!=axis]
    cells=defaultdict(list)
    step=.007
    for t in faces:
        p,q,r=[points[j] for j in t]
        d=(q[y]-p[y],q[z]-p[z])
        e=(r[y]-p[y],r[z]-p[z])
        determinant=d[0]*e[1]-e[0]*d[1]
        if abs(determinant)<1e-15:continue
        k=((p[axis],q[axis]-p[axis],r[axis]-p[axis]),p[y],p[z],d,e,determinant)
        lo0,hi0=sorted((min(p[y],q[y],r[y]),max(p[y],q[y],r[y])))
        lo1,hi1=sorted((min(p[z],q[z],r[z]),max(p[z],q[z],r[z])))
        for sy in range(int(lo0/step)-1,int(hi0/step)+2):
            for sz in range(int(lo1/step)-1,int(hi1/step)+2):cells[sy,sz].append(k)
    def cast(point):
        p=point[y];q=point[z]
        values=[]
        for (a,b,c),v,w,d,e,det in cells[int(p/step),int(q/step)]:
            u=((p-v)*e[1]-e[0]*(q-w))/det
            t=(d[0]*(q-w)-(p-v)*d[1])/det
            if min(u,t,1-u-t)>=-1e-8:values.append(a+u*b+t*c-point[axis])
        return sorted(set(round(v,7) for v in values if abs(v)>1.e-7))
    return cast

def checked():
    hmc=a.RUN/'registered-medical-whole-body/scene.hmc'
    data=replay.actual_scene(hmc)
    p,f=replay.world_geometry(data['brain-vault-fitted'])
    q,g=[],[]
    pair_counts={}
    for key in sorted(k for k in data if k.startswith('cranial-bone-')):
        w,v=replay.world_geometry(data[key])
        limit=len(f)
        result=a.N.intersection_screen((p+w,f+[tuple(i+len(p) for i in t) for t in v]))
        actual=sum((i<limit)!=(j<limit) for i,j in result['properNonAdjacentCrossings'])
        pair_counts[key]={'crossGroupProperPairs':actual,'screenedAabbPairs':result['testedAabbOverlaps']}
        assert not actual,(key,actual)
        g.extend(tuple(len(q)+i for i in row) for row in v)
        q.extend(w)
    lateral,superior=rays(q,g,0),rays(q,g,1)
    grey=[v for v in p if v[1]>1.562 and abs(v[0])>.009]
    sample=grey[::max(1,len(grey)//750)]
    enclosed=[]
    distances=[]
    for v in sample:
        side=lateral(v)
        high=[h for h in superior(v) if h>0]
        right=[r for r in side if r>0]
        left=[-r for r in side if r<0]
        if right and left and high:
            enclosed.append(v)
            distances.append(min(min(right),min(left),min(high)))
    predecessor=Path('C:/github/synth/production/anatomy-wave79/ax-cranium-fossae-foramina-r5/canonical-final/export/evidence/whole-support-registration.json')
    path=json.loads(predecessor.read_bytes())['guides']['foramen-magnum']['guideMm']
    converted=[(.00078*x,1.5582+.00078*z,.0088+.00078*y) for x,y,z in path]
    loaded=json.loads((a.RUN/'verified-placement-medical/scene-component-replay.json').read_bytes())['continuity']
    medullary=loaded['brainstemDistalCutM']
    error=min(map(lambda z:dist(z,medullary),converted))
    assert error<.004
    from registration_check import pocket_sdf
    import shape
    nerve,nerve_faces=replay.world_geometry(data['spinal-cord-registered'])
    cross_neural=rays(nerve,nerve_faces,0)
    route=[]
    neural=shape.negative_profiles()['neural']['meningeal-boundary']
    for i in range(472):
        sheet=1.055+i*.001
        row,_=shape.row_at(neural,sheet)
        station=168.+298.*(sheet-1.054)/(1.5275-1.054)
        bend=.00086*(1.20*sin((station-81.)/61.)+.62*sin(station/108.))
        point=(.000031,sheet,row[4]+bend)
        ticks=cross_neural(point)
        pos=[u for u in ticks if u>0]
        neg=[u for u in ticks if u<0]
        if not(pos and neg):raise ValueError(('cord-axis-open',sheet,point,ticks))
        assert len(pos)%2==len(neg)%2==1,(sheet,ticks)
        route.append({'axisPointM':point,'measuredNativeLateralClearanceM':min(min(pos),abs(max(neg)))})
    brain_cross=rays(p,f,0)
    bridge=[]
    for bridge_point in ((.00005,1.52735,-.03715),(.00005,1.52765,-.03715)):
        locs=(cross_neural if bridge_point[1]<1.5275 else brain_cross)(bridge_point)
        assert any(x<0 for x in locs) and any(x>0 for x in locs),(bridge_point,locs)
        bridge.append({'pointM':bridge_point,'exactCrossingDistancesM':locs})
    a.N.save(a.RUN/'native-world-cranial-clearance.json',dict(scene=a.N.pin(hmc),pairCounts=pair_counts,
      cortexVolumeWitness={'sampledVertices':len(sample),'raysReachBoneBilaterallyAndSuperior':len(enclosed),
        'minimumPositiveNormalizedAxisSeparationM':min(distances),'measure':'actual axial peripheral ray hits; exact all-face proper crossing screen reported separately'},
      nativeCraniospinalTissueRoute=dict(checkedCenters=len(route),segmentMinimumClearanceM=min(r['measuredNativeLateralClearanceM'] for r in route),allCenterlineSteps=route,capAdjacentNativeWitnesses=bridge),
      medullaryRim=dict(brainstem=medullary,cervicalCord=loaded['spinalProximalCutM'],
            nativeAxialGapM=loaded['nativeSignedAxialGapM'],nearestRegisteredOsseousGuideDistanceM=error,
            sourceForamenM=converted,source=a.N.pin(predecessor))))
    print(len(enclosed),len(sample),min(distances),error,flush=True)

if __name__=='__main__':checked()
