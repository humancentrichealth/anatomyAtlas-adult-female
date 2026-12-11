# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Direct metrically registered somatic surface and inner tissue profiles."""
from bisect import bisect_right
from math import cos, exp, pi, sin, sqrt
from inventory import W62

def arm():
    return ((.704,.009,.006,.297,.020),(.717,.021,.012,.302,.021),(.749,.027,.016,.300,.018),
            (.783,.024,.018,.289,.016),(.823,.025,.020,.285,.013),(.877,.027,.022,.281,.010),
            (.927,.036,.027,.276,.007),(.978,.039,.032,.267,.003),(1.031,.033,.029,.262,.002),
            (1.074,.036,.033,.256,-.002),(1.118,.043,.038,.243,-.003),(1.167,.048,.043,.229,-.006),
            (1.215,.051,.043,.217,-.007),(1.269,.055,.046,.202,-.009),(1.310,.054,.048,.192,-.011),
            (1.350,.050,.046,.183,-.016),(1.381,.042,.040,.175,-.018),(1.397,.019,.021,.161,-.020))

def leg():
    return ((.000,.012,.032,.086,.037),(.010,.036,.077,.087,.041),(.022,.042,.093,.088,.042),
            (.045,.037,.080,.086,.033),(.066,.032,.050,.083,.001),(.086,.032,.034,.081,-.020),
            (.117,.035,.037,.081,-.024),(.175,.040,.043,.081,-.025),(.234,.046,.052,.081,-.028),
            (.310,.053,.060,.082,-.029),(.368,.052,.055,.083,-.024),(.426,.045,.048,.084,-.013),
            (.469,.044,.047,.085,-.006),(.531,.057,.055,.086,-.007),(.641,.069,.067,.089,-.012),
            (.745,.072,.077,.092,-.019),(.807,.076,.080,.088,-.019),(.851,.070,.083,.080,-.020),
            (.877,.053,.063,.073,-.023),(.897,.028,.029,.070,-.023))

def row_at(rows,y):
    ax=[r[0] for r in rows]
    i=bisect_right(ax,y)-1
    if i<0:return rows[0],rows[0][0]-y
    if i>=len(rows)-1:return rows[-1],y-rows[-1][0]
    u,v=rows[i:i+2]
    t=(y-u[0])/(v[0]-u[0])
    return tuple(a+t*(b-a) for a,b in zip(u,v)),0.

def polar_warp(y,h):
    breast=.019*exp(-((y-1.259)/.053)**2)*max(0,h)**3
    posterior=-.010*exp(-((y-.883)/.065)**2)*max(0,-h)**3
    return breast+posterior

def source_distance(x,z,row,beyond,kind):
    y,rx,rz,cx,cz=row
    if beyond>.04:return beyond
    x=abs(x) if kind!='torso' else x
    dx=(x-cx)/rx
    dz=(z-cz)/rz
    if kind=='torso':
        if dz>=0:
            breast=.025*exp(-((y-1.262)/.056)**2)*exp(-((abs(dx)-.47)/.21)**2)
            nose=.021*exp(-((y-1.544)/.015)**2)*exp(-(abs(x)/.013)**2)
            jaw=-.009*exp(-((y-1.510)/.013)**2)*(1-exp(-(abs(x)/.048)**2))
            pupil=-.008*exp(-((y-1.567)/.012)**2)*exp(-((abs(x)-.033)/.017)**2)
            dz=(z-cz)/(rz+breast+nose+jaw+pupil)
        elif .81<y<1.0:
            dz=(z-cz)/(rz+.011*exp(-((y-.889)/.048)**2)*exp(-((abs(dx)-.47)/.24)**2))
    elif kind=='arm' and .72<y<.788:
        # Thenar contour, tapered palm and narrowed wrist in the resting hand.
        dx=(x-cx)/max(.006,rx+.004*exp(-((y-.761)/.013)**2)*max(0,-dz))
    d=(sqrt(dx*dx+dz*dz)-1)*min(rx,rz)
    return max(d,beyond) if beyond>0 else d

def union(a,b,r):
    h=max(0,r-abs(a-b))/r
    return min(a,b)-h*h*r*.25

CORNERS=((0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1))
TETS=((0,1,2,6),(0,2,3,6),(0,3,7,6),(0,7,4,6),(0,4,5,6),(0,5,1,6))

def outer_triangles():
    # Direct exterior implicit station chart and its deterministic coherent tetrahedra.
    origin=(-.3485,-.0127,-.1534)
    steps=(.019,.019,.019)
    dims=(38,90,20)
    nx,ny,nz=dims
    axes=[[o+d*i for i in range(n)] for o,d,n in zip(origin,steps,dims)]
    xs,ys,zs=axes
    data=[]
    charts=[('torso',W62.OUTER),('arm',arm()),('leg',leg())]
    for y in ys:
        stations=[(kind,*row_at(st,y)) for kind,st in charts]
        layers=[]
        for z in zs:
            for x in xs:
                a,b,c=[source_distance(x,z,row,offset,kind) for kind,row,offset in stations]
                d=union(union(a,b,.017),c,.013)
                layers.append(d if d!=0 else 1.e-9)
        data.append(layers)
    out=[]
    def vector(a,b):return tuple(y-x for x,y in zip(a,b))
    def cross(a,b):return(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    def point(p,q,u,v):
        t=u/(u-v)
        return tuple(round(a+t*(b-a),10) for a,b in zip(p,q))
    def tri(a,b,c,inner):
        if dot(cross(vector(a,b),vector(a,c)),vector(a,inner))>0:b,c=c,b
        out.append((a,b,c))
    for y in range(ny-1):
        low,high=data[y:y+2]
        for z in range(nz-1):
            l=z*nx
            for x in range(nx-1):
                k=l+x
                d=(low[k],low[k+1],high[k+1],high[k],low[k+nx],low[k+nx+1],high[k+nx+1],high[k+nx])
                if min(d)>0 or max(d)<0:continue
                p=[(xs[x+i],ys[y+j],zs[z+h]) for i,j,h in CORNERS]
                for tet in TETS:
                    ins=[i for i in tet if d[i]<0]
                    ext=[i for i in tet if d[i]>0]
                    if not ins or not ext:continue
                    def q(i,j):return point(p[i],p[j],d[i],d[j])
                    if len(ins)==1:
                        i=ins[0];tri(*(q(i,j) for j in ext),p[i])
                    elif len(ext)==1:
                        j=ext[0];tri(*(q(i,j) for i in ins),p[ins[0]])
                    else:
                        i,k=ins
                        j,m=ext
                        a,b,c,e=q(i,j),q(k,j),q(k,m),q(i,m)
                        tri(a,b,c,p[i]);tri(a,c,e,p[i])
    return out

# Independent potential spaces registered to the intact organs. Centres and dimensions are teaching coordinates.
def negative_profiles():
    # Reuse the real aperture course and case height from the canonical female frame.
    neural=[(y,rx,rz,x,z) for y,rx,rz,x,z in W62.NEURAL]
    left=[(1.164,.013,.020,.085,-.028),(1.178,.035,.046,.086,-.014),(1.199,.047,.066,.088,-.012),
          (1.225,.055,.071,.089,-.013),(1.260,.055,.075,.089,-.013),(1.291,.048,.073,.087,-.013),
          (1.323,.042,.067,.083,-.011),(1.352,.033,.052,.075,-.006),(1.378,.023,.034,.068,-.001),
          (1.395,.009,.016,.060,.002),(1.402,.004,.008,.055,.005)]
    heart=[(1.172,.012,.009,.020,.032),(1.188,.025,.018,.023,.032),(1.209,.037,.025,.020,.029),
           (1.233,.041,.030,.014,.024),(1.261,.040,.033,.008,.024),(1.294,.031,.029,.001,.020),
           (1.315,.019,.018,-.002,.020),(1.324,.006,.008,-.003,.019)]
    left=[(y,rx*.782,rz*.81,x-.002,z+.004) for y,rx,rz,x,z in left]
    heart=[(y,rx*.80,rz*.94,x*.63,z+.007) for y,rx,rz,x,z in heart]
    neural=[(y,rx*.95,rz*.92,x,z+.002) for y,rx,rz,x,z in neural]
    abd=[(y,rx,rz,x,z) for y,rx,rz,x,z in W62.PERITONEAL]
    return {'neural':{'meningeal-boundary':neural},
      'thoracic':{'left-pleural-boundary':left,'right-pleural-boundary':[(y,rx,rz,-x,z) for y,rx,rz,x,z in left],
                  'pericardial-boundary':heart},
      'pelvic':{'peritoneal-boundary':abd}}

def radial_rows(rows,count,reverse=False):
    out=[]
    for y,rx,rz,x,z in rows:
        ring=[]
        for n in range(count):
            t=2*pi*(n+.173)/count
            ring.append((round(x+rx*cos(t),9),round(y,9),round(z+rz*sin(t),9)))
        out.append(ring[::-1] if reverse else ring)
    return out
