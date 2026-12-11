# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from collections import defaultdict
from inventory import N
from pathlib import Path
import sys

def groups(path):
    pts,faces=N.decode_geometry(path)
    parent=list(range(len(pts)))
    def root(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    seen={}
    for i,v in enumerate(pts):
        if v in seen:parent[i]=seen[v]
        else:seen[v]=i
    for a,b,c in faces:
        parent[root(b)]=root(a)
        parent[root(c)]=root(a)
    cohorts=defaultdict(list)
    for face in faces:cohorts[root(face[0])].append(face)
    return pts,list(cohorts.values())
if __name__=='__main__':
    for name in sys.argv[1:]:
        pts,parts=groups(Path(name))
        print(name)
        for tri in sorted(parts,key=len,reverse=True)[:15]:
            v=[pts[i] for f in tri for i in f]
            print(len(tri),[[round(min(p[k] for p in v),5),round(max(p[k] for p in v),5)] for k in range(3)])
