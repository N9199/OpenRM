"""Node the plan once. Resolve heights later so local trials can change the skyline."""
import json
from pathlib import Path
import shapely as s


def compile_plan(scene):
    shapes = {}
    for way, _, _, _, ring, *_ in scene["buildings"]:
        valid = s.make_valid(s.Polygon(ring))
        polys = [p for p in s.get_parts(valid) if p.area]
        if polys:
            shapes[way] = s.union_all(polys)
    ids = sorted(shapes)
    polygons = [shapes[k] for k in ids]
    tree = s.STRtree(polygons)
    network = s.union_all(s.boundary(polygons))
    cells = s.get_parts(s.polygonize(s.get_parts(network)))
    owners, roofs, edges = [], [], {}
    area = 0
    for cell in cells:
        indices = tree.query(cell.representative_point(), predicate="within")
        if not len(indices):
            continue
        index = len(owners)
        owners.append(sorted(ids[i] for i in indices))
        triangles = s.constrained_delaunay_triangles(cell)
        area += triangles.area
        roofs.append([[list(point) for point in tri.exterior.coords[:3]]
                      for tri in triangles.geoms])
        for ring in [cell.exterior, *cell.interiors]:
            for a, b in zip(ring.coords, ring.coords[1:]):
                edges.setdefault(tuple(sorted((a, b))), []).append(index)
    assert abs(area - s.union_all(polygons).area) < 0.01
    assert all(len(v) <= 2 for v in edges.values())
    # Equivalent polygons can have different vertex order or extra collinear nodes.
    aliases = {}
    for i, poly in enumerate(polygons):
        for j in tree.query(poly):
            if j < i and poly.equals(polygons[j]):
                aliases[ids[i]] = aliases.get(ids[j], ids[j])
                break
    print(scene["release"], len(owners), "cells,", sum(len(group)>1 for group in owners),
          "overlaps,", len(edges), "unique edges,", len(aliases), "duplicate plans")
    return dict(release=scene["release"], owners=owners, roofs=roofs, aliases=aliases,
                edges=[[a,b,*pair] for (a,b),pair in edges.items()])


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    out = root/"experiments/terrain/generated"
    out.mkdir(exist_ok=True)
    for suffix in ("", "2024/"):
        scene = json.loads((root/"data/costanera"/suffix/"scene.json").read_text())
        (out/("shell-"+scene["release"]+".json")).write_text(
            json.dumps(compile_plan(scene),separators=(",",":")))
