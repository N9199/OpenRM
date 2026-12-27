"""Measure visible roof recall independently of assumed ground obstruction."""
from screen import s,json,Path,sys,np,ROOT
sys.path.insert(0,str(ROOT/'experiments/terrain'))
from sections import hypothesis


def compare(folder,k,proposals,ways,scope,valid,base,transform):
    from rasterio.features import rasterize
    records=[hypothesis(r) for r in proposals]
    assert all(r['enclosure'] is None and r['deck'] is None and r['below'] is None for r in records)
    (folder/(k+'-hypotheses.json')).write_text(json.dumps(records))
    # Counterfactual only. How much previously open route would a solid
    # extrusion of every roof proposal obstruct? Count coincident lines once.
    route=s.union_all([p.intersection(scope) for _,_,p in ways if p.intersects(scope)])
    shapes=[s.Polygon(r['roof']['ring']) for r in records]
    if not shapes or route.is_empty:return 0.
    from rasterio.features import shapes as vectorize
    new=valid & ~base & rasterize(shapes,out_shape=valid.shape,transform=transform).astype(bool)
    patches=s.union_all([s.geometry.shape(g).buffer(0) for g,_ in vectorize(new.astype('uint8'),mask=new,transform=transform)])
    return round(route.intersection(patches).length,1)


if __name__=='__main__':
    from validate import run
    from screen import evidence,zone,scene
    folder=Path(sys.argv[1])
    candidates=json.loads((folder/'Blist.json').read_text())
    records=[hypothesis(r) for r in candidates]
    (folder/'borja-hypotheses.json').write_text(json.dumps(records))
    existing=s.union_all([s.Polygon(np.array(r[4])/10).buffer(0) for r in scene['buildings']])
    gaps=s.union_all([s.Polygon(r['roof']['ring']) for r in records]).intersection(zone).difference(existing)
    print('local proposals',len(records),'new projection m2',round(gaps.area,1))
    for kind in ('path','street','deck','covered','tunnel'):
        lines=s.union_all([p for i,m,p in evidence() if m==kind and zone.intersects(p)])
        print(kind,'overlap m',round(gaps.intersection(lines).length,1))
    run(folder,compare)
