"""Metric interpretations shared by districts. No site-specific exceptions here."""
import shapely as s
import numpy as np


def width(tags, kind):
    try:
        value=float(tags.get("width",0))
        if 2<=value<=35:
            return value,"width"
    except ValueError:
        pass
    lanes=tags.get("lanes","")
    if lanes.isdigit() and 1<=int(lanes)<=8:
        return 3.2*int(lanes),"lanes"
    return {"major":12,"bridge":11,"walk":2.3,"canal":7}.get(kind,7),"class"


def bars(line):
    for start in np.arange(0,line.length-0.2,0.85):
        a,b=[np.array(line.interpolate(t).coords[0]) for t in (start,min(start+0.42,line.length))]
        yield s.LineString([a,b]).buffer(1.15,cap_style="flat")


def partition(areas,base,landings):
    """Resolve only same-grade surfaces. Bridges and subsurface ways stay separate."""
    metrics=dict(avenue_local=areas["road"].intersection(areas["major"]).area,
                 landing_asphalt=landings.intersection(areas["road"].union(areas["major"])).area)
    areas["major"]=areas["major"].difference(landings)
    areas["road"]=areas["road"].difference(landings.union(areas["major"]))
    asphalt=areas["road"].union(areas["major"])
    metrics["path_asphalt"]=areas["walk"].intersection(asphalt).area
    areas["walk"]=areas["walk"].union(landings.intersection(base)).difference(asphalt)
    assert asphalt.intersection(landings).area<1e-6
    assert asphalt.intersection(areas["walk"]).area<1e-6
    assert areas["road"].intersection(areas["major"]).area<1e-6
    areas["zebra"]=areas["zebra"].intersection(asphalt)
    return {k:round(v,2) for k,v in metrics.items()}


def audit(scene,areas,metrics,decisions):
    """Review candidates only. Clip neither buildings nor roads to hide conflicts."""
    roads=areas["major"].union(areas["road"])
    s.prepare(roads)
    collisions=[]
    large=[]
    for i,_,mm,levels,ring,*_ in scene["buildings"]:
        poly=s.Polygon(np.array(ring)/10).buffer(0)
        if s.intersects(roads,poly):
            overlap=roads.intersection(poly).area
            if overlap>=1:collisions.append([i,round(overlap,2)])
        if mm and levels and abs(mm/1000-3.2*levels)>=10:
            large.append([i,mm,levels])
    return dict(release=scene["release"],origin=scene["origin"],resolved_overlap_m2=metrics,
                widths=decisions,building_asphalt_m2=collisions,height_mm_levels=large)
