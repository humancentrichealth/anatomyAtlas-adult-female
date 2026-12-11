# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
from author import *
from collections import Counter
d=RUN/'whole/raw'
ends=[]
m=max(x['triangles'] for x in json.loads((d/'topology.json').read_text())['shells'])
ends.append((0,m,'skin'))
for scope,entries in shape.negative_profiles().items():
    for k,p in [*entries.items(),*shapes_for_occupants()[scope].items()]:
        end=m+80*len(p)
        ends.append((m,end,k))
        m=end
def key(i):return next(k for lo,hi,k in ends if lo<=i<hi)
cross=json.loads((d/'intersection.json').read_text())['properNonAdjacentCrossings']
print(m,Counter(tuple(sorted((key(a),key(b)))) for a,b in cross))
vertices,faces=N.decode_geometry(d/'export/somatic-native.10d')
for (a,b) in cross[::60]:
    print(key(a),key(b),[(round(sum(vertices[v][k] for v in faces[a])/3,5),round(sum(vertices[v][k] for v in faces[b])/3,5)) for k in range(3)])
