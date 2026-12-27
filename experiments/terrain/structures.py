"""Non-solid structure forms and display meshes in the Centro survey."""
import numpy as np
import shapely as s

# OSM way versions. Relative level is evidence, dimensions are illustrative.
CANOPIES={156894813:3,447744084:6,447744085:6,736414392:1,
          1171096417:2,1187307065:1,1187307079:1}
SPANS={972319895:1,972319897:1}


def form(i,v,t,p):
    if i in CANOPIES:
        assert CANOPIES[i]==v and t.get('building')=='roof'
        return s.Polygon(p).buffer(0),3.5
    assert SPANS[i]==v and t.get('bridge')=='yes' and t.get('highway')=='footway'
    # Both traces double back around the outside of the walk. Buffering
    # the full way as a centreline would leave a slot down the middle.
    if i==972319897:
        assert len(p)==4 and t['layer']=='1'
        return s.Polygon(p),3.6
    assert len(p)==6 and t['layer']=='2'
    stem=s.LineString([p[0],p[-1]]).buffer(1.4,cap_style='flat')
    return s.Polygon(p[:5]).union(stem),6.1


def build(records,scene,extent,grade,surface,emit,vertices,side_faces,flat):
    solids=[s.Polygon(np.asarray(b[4])/10).buffer(0) for b in scene['buildings']]
    index=s.STRtree(solids)
    seen=set()
    for i,record in records.items():
        if i not in SPANS and i not in CANOPIES:continue
        shape=s.Polygon(record["slab"]["ring"])
        rise=record["slab"]["trialRise"]
        assert shape.is_valid
        cut=s.union_all([solids[j] for j in index.query(shape)])
        for poly in s.get_parts(shape.intersection(extent).difference(cut)):
            if poly.geom_type!='Polygon' or poly.area<1:continue
            xy=surface(poly)
            y=float(grade(xy).max())+rise
            deck=record["deck"] is not None
            kind='viaduct' if deck else 'canopy'
            bottom=y-(.36 if deck else .18)
            emit(kind,vertices(xy,flat(y)(xy)),'d9b684' if deck else '86afba')
            emit(kind,vertices(xy,flat(bottom)(xy)),'877f73')
            for ring in [poly.exterior,*poly.interiors]:
                side_faces(s.Polygon(ring),flat(y),flat(bottom),'girder' if deck else kind,'626e76')
            seen.add(i)
    assert seen==set(SPANS)|set(CANOPIES),seen
