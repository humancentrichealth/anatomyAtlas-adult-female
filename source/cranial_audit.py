# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Direct intersection checks on all true native re-authored cranial constituents."""
import sys
import author as a
import replay

def examine():
    p=a.RUN/'paired'
    brain=p/sys.argv[1]/'export/component.10d'
    cases={}
    for d in sorted(p.glob('cranial-bone-*')):
        path=d/'export/component.10d'
        if not path.exists():continue
        q,b=a.N.decode_geometry(brain)
        r,f=a.N.decode_geometry(path)
        n=len(b)
        checks=a.N.intersection_screen((q+r,b+[tuple(i+len(q) for i in t) for t in f]))
        c=[pair for pair in checks['properNonAdjacentCrossings'] if (pair[0]<n)!=(pair[1]<n)]
        cases[d.name]={'nativeBone':a.N.pin(path),'resolvedDirectPairs':len(c),'broadPhaseTests':checks['testedAabbOverlaps']}
        print(d.name,len(c),flush=True)
    a.N.save(a.RUN/(sys.argv[1]+'-cranial-crossings.json'),dict(measuredBrain=a.N.pin(brain),boneChecks=cases))

if __name__=='__main__':examine()
