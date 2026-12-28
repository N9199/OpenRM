"""Centro vertical interpretations. All input paths remain unmodified, in metres."""
import numpy as np
import shapely as s

# Shared OSM junctions give connectivity. These relative deck elevations are
# trial clearances, not observed heights. PUC is explicitly private.
BORJA={1180651098,1180651103,1180651105,1180651106}
PUC={1171264964,287979534}
UPPER=BORJA|PUC|{29213269,987546539,1180651099,1180651102,1180651104,1180651107,1180651092,
                      1180651091,1180651126,1359370519,1190175785}
TUNNELS={162513730,1180651139,23321627,1181253233}


def build(data,scene,nav,grade,emit,vertices,surface,records,asphalt):
    ways={i:p for i,v,t,p,n in data["ways"]}
    nodes={i:n for i,v,t,p,n in data["ways"]}
    entrances={i:t for i,v,t,p in data["points"] if t.get("railway")=="subway_entrance"}
    footprints=s.union_all([s.Polygon(np.array(row[4])/10).buffer(0) for row in scene["buildings"]])
    s.prepare(footprints)
    batch={}
    cuts=[]
    routes=nav["routes"]=[]
    def height(p):
        return float(grade(np.array([p]))[0])

    def quad(kind,a,b,c,d):
        batch.setdefault(kind,[]).extend([a,b,c,a,c,d])

    def pt(p,y):
        return [p[0],y,p[1]]

    def strip(path,width):
        # Bisect adjacent normals so neighbouring treads share exact vertices.
        xy=np.array(path)
        vec=np.diff(xy,axis=0)
        norms=vec[:,::-1]*[-1,1]/np.linalg.norm(vec,axis=1)[:,None]
        sides=[norms[0]]
        for a,b in zip(norms,norms[1:]):
            sides.append((a+b)/max(0.4,1+a@b))
        delta=np.array([*sides,norms[-1]])*(width/2)
        return xy+delta,xy-delta

    def record(i,path,ys,w,mode,group="",ends=()):
        routes.append(dict(way=i,path=path,y=ys,width=w,mode=mode,group=group,ends=ends))

    def flight(i,path,ys,w,mode,group="",ends=()):
        left,right=strip(path,w)
        hole=s.Polygon(np.vstack([left,right[::-1]]))
        if not hole.is_valid:return False
        if mode in ("hill","metro"):cuts.append(hole)
        if mode!="metro":record(i,path,ys,w,mode,group,ends)
        for j,(a,b) in enumerate(zip(path,path[1:])):
            rise=ys[j+1]-ys[j]
            if abs(rise)<1e-7:
                h=ys[j]+.17
                quad("tread",pt(left[j],h),pt(right[j],h),pt(right[j+1],h),pt(left[j+1],h))
                continue
            count=max(1,round(abs(rise)/0.165))
            l=np.linspace(left[j],left[j+1],count+1)
            r=np.linspace(right[j],right[j+1],count+1)
            y=np.linspace(ys[j],ys[j+1],count+1)+0.17
            for k in range(count):
                h=y[k+1]
                u,v=l[k]*.86+l[k+1]*.14,r[k]*.86+r[k+1]*.14
                quad("nosing" if mode=="metro" else "lip",pt(l[k],h),pt(r[k],h),pt(v,h),pt(u,h))
                quad("metro" if mode=="metro" else "tread",pt(u,h),pt(v,h),pt(r[k+1],h),pt(l[k+1],h))
                quad("riser",pt(l[k],y[k]),pt(r[k],y[k]),pt(r[k],y[k+1]),pt(l[k],y[k+1]))
                for edge in (l,r):
                    x,z=edge[k:k+2]
                    top=lambda p,t: height(p)+0.85 if mode=="metro" else (height(p) if mode=="hill" else t-0.28)
                    quad("lining" if mode=="metro" else "cheek",pt(x,h),pt(z,h),pt(z,top(z,y[k+1])),pt(x,top(x,y[k])))
                    if mode=="hill":
                        # Close the cut up to the adjacent path on cross-slopes.
                        quad("cheek",pt(x,height(x)),pt(z,height(z)),pt(z,height(z)+.18),pt(x,height(x)+.18))
                    if mode!="hill" and i not in (1180651099,1180651102):
                        rail=lambda p,t:height(p)+0.85 if mode=="metro" else t+0.9
                        ha,hb=rail(x,y[k]),rail(z,y[k+1])
                        quad("handrail",pt(x,ha),pt(z,hb),pt(z,hb+.1),pt(x,ha+.1))
                        if k%5==0 or k==count-1:
                            q=x*.86+z*.14 if k!=count-1 else z*.86+x*.14
                            if k==count-1:x,ha=z,hb
                            quad("handrail",pt(x,h),pt(q,h),pt(q,ha),pt(x,ha))
        if mode=="metro":
            a,b=left[-1],right[-1]
            quad("lining",pt(a,ys[-1]),pt(b,ys[-1]),pt(b,height(b)+.85),pt(a,height(a)+.85))
        for idx in ([0] if mode=="metro" else [0,-1] if mode=="hill" else []):
            a,b=left[idx],right[idx]
            # The two sides of a landing can straddle the tread elevation.
            # Cover both terrain and path heights across the full width.
            edge=np.linspace(a,b,9)
            for x,z in zip(edge,edge[1:]):
                lo=lambda q:min(ys[idx]+.17,height(q))-.015
                hi=lambda q:max(ys[idx]+.17,height(q)+.18)
                quad("cheek",pt(x,lo(x)),pt(z,lo(z)),pt(z,hi(z)),pt(x,hi(x)))
        return True

    for i,v,t,p,refs in data["ways"]:
        if t.get("highway")!="steps" or i in UPPER or t.get("indoor")=="yes" or "tunnel" in t:continue
        if max(map(abs,np.array(p).ravel()))>998:continue
        line=s.LineString(p)
        if refs[0] in entrances or refs[-1] in entrances:
            if refs[0] in entrances:p=p[::-1];refs=refs[::-1]
            end=refs[-1]
            w=min(2.3,2*(line.distance(footprints)-.03))
            if w<1.0:continue
            depth=min(3.2,line.length*.45)
            y=height(p[0])
            d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
            if flight(i,p,(y-depth*d/line.length).tolist(),w,"metro"):
                nav["metro"].append(dict(node=end,way=i,path=p,width=w,y=y,depth=depth,
                    inferred=True,ref=entrances[end].get("ref","Metro")))
        elif line.length>1.8 and t.get("bridge","no")=="no":
            # A shared road node is a network link, not a surveyed stair foot.
            # Trim the entire 2.3 m strip, including both corners, before cutting.
            if line.intersects(asphalt):
                spans=list(s.get_parts(line.difference(asphalt.buffer(1.16))))
                if len(spans)!=1 or spans[0].length<2:continue
                line=spans[0]
                p=list(line.coords)
            ys=[height(q) for q in p]
            rise=ys[-1]-ys[0]
            if abs(rise)<.44 or abs(rise)>line.length*.72:continue
            if (rise<0 and t.get("incline")=="up") or (rise>0 and t.get("incline")=="down"):continue
            if s.intersects(footprints,line.buffer(.8)):continue
            if not any(line.intersects(c) for c in cuts):
                flight(i,p,ys,2.3,"hill")

    # Trial stairwell. The mapped 3 m run alone cannot accommodate the
    # entire deck rise. Use part of the short connecting spur for a return.
    foot,head=np.array(ways[1180651102][::-1])
    unit=(head-foot)/np.linalg.norm(head-foot)
    landing=foot+unit*5.18
    well=s.LineString([foot,landing]).buffer(1.07,cap_style="flat")
    def deck(ids,y,name,w,openings=(),private=False,fit=False):
        parts=[s.LineString(ways[i]).buffer(w/2,cap_style="flat",join_style="round") for i in sorted(ids)]
        poly=s.union_all(parts)
        if ids==BORJA:
            extension=s.LineString([landing,landing+unit*1.5]).buffer(1.07,cap_style='flat')
            poly=poly.union(extension).difference(well)
            assert poly.intersection(well).area<1e-6
        xy=surface(poly)
        slope=np.zeros(2)
        if fit:
            # One continuous plane per connected landing. Limit the longitudinal
            # and transverse gradient together, then lift the entire slab.
            terrain=grade(xy)
            if ids==BORJA:
                slope=np.linalg.lstsq(xy-xy.mean(0),terrain-terrain.mean(),rcond=None)[0]
                slope*=min(1,.06/max(np.linalg.norm(slope),1e-9))
            slope=np.round(slope,8)
            # 15 cm soffit offset, 23 cm ground overlays, 2.1 m trial headroom.
            baseline=15.35 if ids=={1180651107} else y
            before=float(np.min(baseline-.38-terrain))
            y=max(y,float(np.ceil((np.max(terrain-xy@slope)+2.48)*1000)/1000))
            after=float(np.min(y+xy@slope-.38-terrain))
            assert after>=2.1-1e-6
            for i in ids:
                records[i]['deck'].update(plane=[*slope,y],width=w)
            print('headroom',sorted(ids),round(before,3),round(after,3),slope)
        def at(p):return float(y+np.dot(p,slope))
        for i in sorted(ids):
            path=ways[i]
            if i in records:
                assert records[i]["deck"]["route"] == (not private)
            if i==1180651103:
                path=[path[0],(landing+.36*unit).tolist()]
            if not private:record(i,path,list(map(at,path)),w,"deck",name)
        emit("viaduct",vertices(xy,y+xy@slope+.17),"b6b4a3")
        emit("girder",vertices(xy,y+xy@slope-.15),"716f69")
        rim=poly.boundary
        for p in openings:rim=rim.difference(s.Point(p).buffer(w/2+.42))
        if ids==BORJA:
            rim=rim.difference(well.buffer(.08))
        for line in s.get_parts(rim):
            for a,b in zip(line.coords,line.coords[1:]):
                u,v=at(a),at(b)
                quad("girder",pt(a,u-.15),pt(b,v-.15),pt(b,v+.17),pt(a,u+.17))
                quad("parapet",pt(a,u+.17),pt(b,v+.17),pt(b,v+1.1),pt(a,u+1.1))
        return at

    # Racamalac passes over Andrés Bello. Use a sloping deck, estimated
    # south clearance and a terrain tie at the north end. Enter from either end.
    assert nodes[987546539][-1]==nodes[29213269][0]
    span=ways[29213269][::-1]
    stair=ways[987546539]
    crossing=s.LineString(span).intersection(s.LineString(ways[346376353]))
    assert crossing.geom_type=="Point" and not crossing.is_empty
    north=height(span[0])
    fraction=s.LineString(span).project(crossing,normalized=True)
    south=north+(height(crossing.coords[0])+5.5-north)/fraction
    record(29213269,span,[north,south],3,"deck","racamalac",[0])
    flight(987546539,stair,[height(stair[0]),south],3,"flight","racamalac",[0])
    l,r=strip(span,3)
    for offset,kind in [(.17,"viaduct"),(-.2,"girder")]:
        quad(kind,pt(l[0],north+offset),pt(r[0],north+offset),pt(r[1],south+offset),pt(l[1],south+offset))
    for a,b in (l,r):
        quad("parapet",pt(a,north-.2),pt(b,south-.2),pt(b,south+1.05),pt(a,north+1.05))

    assert nodes[1180651099][-1]==nodes[1180651105][0]
    assert nodes[1180651104][-1]==nodes[1180651107][0]
    main=deck(BORJA,14.7,"borja",2.5,[ways[i][j] for i,j in [(1180651099,-1),(1180651102,0),(1180651104,0)]],fit=True)
    p=ways[1180651104]
    south=deck({1180651107},main(p[0])+.65,"borja",2.5,[p[-1]],fit=True)
    flight(1180651104,p,[main(p[0]),south(p[-1])],2.2,"flight","borja")
    east=deck({1180651092},14.7,"east",2.3,[ways[1180651091][0]],fit=True)
    assert nodes[1359370519][-1]==nodes[1180651140][0]
    west=deck({1359370519},12.5,"carabineros",2.3,ways[1359370519],fit=True)
    # Meet the first shared junction of the spiral path. Anchor the end
    # cross-section to the deck normal so the angled join has no seam.
    assert nodes[1180651140][2]==nodes[1180651125][0]
    approach_path=ways[1180651140][:3][::-1]
    left,right=strip(approach_path,2.3)
    l,r=strip(ways[1359370519],2.3)
    left[-1],right[-1]=r[-1],l[-1]
    distances=np.r_[0,np.cumsum(np.linalg.norm(np.diff(approach_path,axis=0),axis=1))]
    low=height(approach_path[0])
    ys=low+(west(approach_path[-1])-low)*distances/distances[-1]
    record(1180651140,approach_path,ys.tolist(),2.3,"ramp","carabineros",[0])
    for j,(u,v) in enumerate(zip(ys,ys[1:])):
        quad('ramp',pt(left[j],u+.17),pt(right[j],u+.17),pt(right[j+1],v+.17),pt(left[j+1],v+.17))
        for edge in (left,right):
            a,b=edge[j:j+2]
            quad('cheek',pt(a,height(a)-.1),pt(b,height(b)-.1),pt(b,v+.17),pt(a,u+.17))
            quad('parapet',pt(a,u+.17),pt(b,v+.17),pt(b,v+1.1),pt(a,u+1.1))
    mid=height(foot)+(main(landing)-height(foot))*.55
    path=[foot,foot+2.62*unit,foot+3.32*unit,landing]
    flight(1180651102,np.array(path).tolist(),[height(foot),mid,mid,main(landing)],1.8,"flight","borja",[0])
    for i,reverse,plane,group in [(1180651099,False,main,"borja"),
                                  (1180651091,True,east,"east"),(1180651126,False,west,"carabineros")]:
        p=ways[i][::-1] if reverse else ways[i]
        flight(i,p,np.linspace(height(p[0]),plane(p[-1]),len(p)).tolist(),2.2,"flight",group,[0])
    puc=max(height(q) for q in ways[1171264964])+5
    deck({1171264964},puc,"puc",2.1,[ways[287979534][0]],private=True)
    p=ways[287979534]
    flight(287979534,p,np.linspace(puc,height(p[-1]),len(p)).tolist(),1.9,"private")

    def approach(i,p,y,w,group,portal=None):
        start=height(p[0])
        record(i,p,[start,y],w,"portal" if portal else "ramp",group,[0])
        left,right=strip(p,w)
        if portal:
            left[-1],right[-1]=portal
            cuts.append(s.Polygon(np.vstack([left,right[::-1]])))
        quad("portal" if portal else "ramp",pt(left[0],start+.18),pt(right[0],start+.18),pt(right[1],y+.17),pt(left[1],y+.17))
        for edge in (left,right):
            a,b=edge
            quad("cheek",pt(a,start+.18),pt(b,y+.17),pt(b,height(b)+.2),pt(a,start+.2))
            if not portal:
                quad("parapet",pt(a,start+.18),pt(b,y+.17),pt(b,y+1),pt(a,start+1))

    i=1190175785
    p=ways[i]
    deck({i},14.25,"road",7.0,p)
    for end,near in zip(p,[ways[1190175784][-2],ways[442129507][1]]):
        approach(i,[near,end],14.25,7,"road")

    # Keep the original terrain as the roof. Only the two inferred approaches
    # pierce the surface. Passage profiles are independent of street elevation.
    for ids,a,b,w,drop in [([162513730],ways[162513728][0],ways[1095455725][0],2.3,3.2),
                            ([1180651139],ways[297475576][-4],ways[1180651138][-1],9,5),
                            ([23321627,1181253233],ways[448564072][2],ways[41203238][2],8,5)]:
        group="under"+str(ids[0])
        path=ways[ids[0]][:]
        for i in ids[1:]:
            assert path[-1]==ways[i][0]
            path.extend(ways[i][1:])
        # Shared corner mitres at both mouths avoid cracks on oblique entries.
        l,r=strip([a,*path,b],w)
        l,r=l[1:-1],r[1:-1]
        # Bound the *whole* tunnel, including oblique outer corners. Each
        # clipped terrain fragment is planar and attains its minimum at a
        # vertex. Bound both ends of each roof panel by this minimum.
        caps=[]
        for j in range(len(path)-1):
            footprint=s.Polygon([l[j],r[j],r[j+1],l[j+1]])
            caps.append(float(grade(surface(footprint)).min())-drop)
        ys=[caps[0],*map(min,caps,caps[1:]),caps[-1]]
        # A trial longitudinal grade limit preserves cover by only lowering.
        for order in (range(1,len(path)),range(len(path)-2,-1,-1)):
            for j in order:
                k=j-order.step
                ys[j]=min(ys[j],ys[k]+.10*np.linalg.norm(np.subtract(path[j],path[k])))
        approach(ids[0],[a,path[0]],ys[0],w,group,(l[0],r[0]))
        approach(ids[0],[b,path[-1]],ys[-1],w,group,(r[-1],l[-1]))
        for j in (0,-1):
            quad("cheek",pt(l[j],ys[j]+drop-.3),pt(r[j],ys[j]+drop-.3),
                 pt(r[j],height(r[j])+.15),pt(l[j],height(l[j])+.15))
        record(ids[0],path,ys,w,"passage",group)
        for j,cap in enumerate(caps):
            y,u=ys[j:j+2]
            assert max(y,u)<=cap+1e-8
            for h,kind in [(.17,"passage"),(drop-.3,"cheek")]:
                quad(kind,pt(l[j],y+h),pt(r[j],y+h),pt(r[j+1],u+h),pt(l[j+1],u+h))
            for edge in (l,r):
                a,b=edge[j:j+2]
                quad("cheek",pt(a,y),pt(b,u),pt(b,u+drop-.3),pt(a,y+drop-.3))
    colors=dict(viaduct="b6b4a3",portal="909a9d",lip="f6ecd0",tread="dbcaac",nosing="f6ecd0",riser="97754c",metro="baaa90",lining="54676a",
                cheek="a79b88",handrail="41555b",girder="827f75",parapet="7b888a",ramp="909a9d",passage="777f82")
    for k,points in batch.items():emit(k,np.array(points),colors[k])
    return s.union_all(cuts)
