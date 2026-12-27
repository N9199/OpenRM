"""Can geometry recover withheld OSM classes? Counts are proxy tests only."""
from screen import data,s,np,Counter,zone

def run():
    solids=[]
    paths=[]
    examples=[]
    for i,v,t,p,n in data['ways']:
        if t.get('building','no') not in ('no','construction','ruins') and len(p)>3 and n[0]==n[-1]:
            g=s.Polygon(p).buffer(0)
            if g.area<1:continue
            if t['building']!='roof':solids.append(g)
            examples.append(('canopy' if t['building']=='roof' else 'body',g))
        if t.get('highway') and len(p)>1:
            g=s.LineString(p)
            if g.length<1:continue
            paths.append(g)
            if t['highway'] in ('footway','steps','path','pedestrian','cycleway','service'):
                if t.get('tunnel')=='building_passage':examples.append(('passage',g))
                elif t.get('bridge')=='yes':examples.append(('bridge',g))
    blocks=s.STRtree(solids)
    lines=s.STRtree(paths)
    stats=Counter()
    for label,g in examples:
        if not s.box(-1000,-1000,1000,1000).contains(g):continue
        if label in ('bridge','passage'):
            overlap=g.intersection(s.union_all([solids[j] for j in blocks.query(g)])).length/g.length
            guess='passage' if overlap>=.65 else 'bridge' if overlap<=.15 else 'unknown'
        else:
            w,h=sorted(np.linalg.norm(np.diff(np.asarray(g.minimum_rotated_rectangle.exterior.coords),axis=0),axis=1))[::2]
            crossed=any(g.buffer(-.25).intersection(paths[j]).length>=2 for j in lines.query(g))
            guess='review' if crossed or w<3 or h/w>4 else 'body'
        stats[label,guess]+=1
        if zone.contains(g.centroid) and label in ('bridge','passage'):print('local',label,guess)
    for key in sorted(stats):print(*key,stats[key])

if __name__=='__main__':run()
