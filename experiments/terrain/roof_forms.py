"""Display interpretations only. Surface compiler never edits walls, ground heights or walk products."""
from hashlib import sha256
import json
import numpy as np
import shapely as s


def triangles(poly):
    for part in s.get_parts(poly):
        if part.area>1e-7:
            for tri in s.get_parts(s.constrained_delaunay_triangles(part)):
                if tri.area>1e-8:yield np.array(tri.exterior.coords[:3])


def facets(poly):
    # A shallow hip inside the surveyed plan leaves the wall contact undisturbed.
    rect=poly.minimum_rotated_rectangle
    p=np.array(rect.exterior.coords[:4])
    u,v=p[1]-p[0],p[3]-p[0]
    if np.linalg.norm(v)>np.linalg.norm(u):u,v=v,u
    a,b=np.linalg.norm(u)/2,np.linalg.norm(v)/2
    u,v=u/(2*a),v/(2*b)
    center=np.mean(p,axis=0)
    for margin in (.25,.5,.8,1.2,1.6):
        x,y=a-margin,b-margin
        q=[center+i*x*u+j*y*v for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        inner=s.Polygon(q)
        if poly.contains(inner):break
    else:raise ValueError('no inset roof')
    f,g=center-(x-y)*u,center+(x-y)*u
    # Rise is symbolic. It never enters resolve() or the survey height.
    rise=min(1.6,y*.26)
    result=[]
    for plane in [[q[0],q[1],g,f],[q[1],q[2],g],[q[2],q[3],f,g],[q[3],q[0],f]]:
        result.append(s.Polygon(plane))
    def height(p):
        return np.clip(min(x-abs((p-center)@u),y-abs((p-center)@v))/y,0,1)*rise
    return inner,result,height


def attach(plan,buildings,records):
    if not records:return
    rows={r[0]:r[4] for r in buildings}
    footprint=s.union_all([s.Polygon(np.array(p)/10).buffer(0) for p in rows.values()
                           if -1200<p[0][0]<2000 and 4700<p[0][1]<7700])
    tones={'light':'d7d8cf','rust':'ad6d50','rose':'ad8372'}
    parts={}
    extra=[]
    for rec in records:
        way=rec['way']
        if sha256(json.dumps(rows[way]).encode()).hexdigest()!=rec['ring_hash']:raise ValueError('changed footprint')
        poly=s.Polygon(np.array(rows[way])/10)
        inner,planes,height=facets(poly)
        extension=s.Polygon()
        if rec['edge']:
            proposal=s.Polygon(rec['edge'])
            # At most 80 cm beyond an eave. Reject detached proposals.
            clipped=proposal.buffer(.15).intersection(poly.buffer(.8,join_style='mitre')).difference(footprint)
            extension=s.union_all([p for p in s.get_parts(clipped) if p.area>.25 and p.distance(poly)<1e-6])
        if extension.area:
            if any(q.intersection(extension).area>1e-6 for q in extra):raise ValueError('eave overlap')
            extra.append(extension)
        cells=[i for i,owners in enumerate(plan['owners']) if way in owners]
        for i in cells:
            domain=s.union_all([s.Polygon(np.array(t)/10) for t in plan['roofs'][i]])
            pieces=[domain.difference(inner)]+[domain.intersection(face) for face in planes]
            if i==cells[0]:pieces.append(extension)
            mesh=[]
            area=0
            for geom in pieces:
                for tri in triangles(geom):
                    area+=s.Polygon(tri).area
                    mesh.append([[round(x,5),round(float(height([x,z])),5),round(z,5)] for x,z in tri])
            expected=domain.area+(extension.area if i==cells[0] else 0)
            if abs(area-expected)>.001:raise ValueError('roof coverage')
            parts[str(i)]=dict(way=way,finish=tones[rec['finish']],faces=mesh)
    plan['aerialRoofs']=parts
    print('FAU roof extensions',round(sum(p.area for p in extra),1),'m²')


def ground(records,areas,paving,buildings,holes):
    if not records:return []
    near=[s.Polygon(np.array(row[4])/10).buffer(.2) for row in buildings
          if -1200<row[4][0][0]<2000 and 4700<row[4][0][1]<7700]
    used=s.union_all([paving,holes,*near]+[v for k,v in areas.items() if k not in ('park','land')])
    result=[]
    for kind,color in [('walk','ebd6b4'),('paving','bdb6a7'),('yard','ada699'),('plant','80a46d')]:
        polys=[s.Polygon(item['trace']) for item in records if item['kind']==kind]
        if not all(p.is_valid and s.box(-45,548,112,696).contains(p) for p in polys):raise ValueError('invalid FAU trace')
        geom=s.union_all(polys).difference(used)
        if geom.area:
            result.append((kind,color,geom))
            used=used.union(geom)
            print('FAU surface',kind,round(geom.area,1))
    return result
