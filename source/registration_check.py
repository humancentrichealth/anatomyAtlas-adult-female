# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Screen actual retained vertices against the anatomical body cross sections."""
import json
from pathlib import Path
from inventory import N,ROOT,W62
import shape
import assembly

def outer_sdf(p):
    x,y,z=p
    q=[shape.source_distance(x,z,r,d,k) for k,source in
        (('torso',W62.OUTER),('arm',shape.arm()),('leg',shape.leg())) for r,d in [shape.row_at(source,y)]]
    return shape.union(shape.union(*q[:2],.017),q[-1],.013)

def pocket_sdf(p,stations):
    x,y,z=p
    (h,rx,rz,cx,cz),d=shape.row_at(stations,y)
    v=(((x-cx)/rx)**2+((z-cz)/rz)**2)**.5
    return max(d,(v-1)*min(rx,rz)) if d>0 else (v-1)*min(rx,rz)

def check():
    inv=json.loads((ROOT/'admitted-component-inventory.json').read_bytes())['subjects']
    report={}
    for k in [n for s in assembly.SCENE_KEYS.values() for n in s]:
        item=assembly.admitted(k)
        local=tuple((a+b)/2 for a,b in zip(*item['boundsM']))
        target,scale=assembly.placement(k,local)
        motor,t,sign=assembly.transform(local,target,scale,k)
        points,_=N.decode_geometry(Path(item['leaf']['path']))
        n=len(points)
        samples=[tuple(sum(x*m for x,m in zip(p,r))*scale+v for r,v in zip(sign,t)) for p in points[::max(1,n//1400)]]
        values=[outer_sdf(p) for p in samples]
        inside=sum(x<0 for x in values)
        named={}
        for group,parts in shape.negative_profiles().items():
            for label,cavity in parts.items():
                depths=[pocket_sdf(p,cavity) for p in samples]
                c=sum(r<0 for r in depths)
                if c:named[label]={'inside':c,'sampled':len(samples),'extremeM':max(depths)}
        report[k]=dict(compartmentIncidence=named,transformM=t,sampleVertices=len(samples),insideSomaticChart=inside,
                      exteriorCount=len(samples)-inside,maximumSomaticExcessM=max(values),
                      exactSource=item['leaf'],maximumExcessPointM=samples[values.index(max(values))])
        print(k,len(samples),inside,round(1000*max(values),2),tuple(round(v,3) for v in report[k]['maximumExcessPointM']),flush=True)
    N.save(ROOT/'component-fit-diagnostic.json',report)
if __name__=='__main__':check()
