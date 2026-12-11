"""Advisory paired kerb measurements on mapped pedestrian surfaces, in metres."""
from math import ceil, hypot
from shapely import LineString, STRtree, prepare, union_all
from .edge_quality import _lines
from .surface_quality import _sheets
from .walk_junctions import width_steps


def profiles(root, interval=.35):
    """Sample perpendicular sections, dropping branches and unmatched ends.

    Widths are centre-to-centre, not clearances or statutory minima. Local
    width_steps are review locations; a deliberate transition can trigger one.
    """
    if interval <= 0:
        raise ValueError("Sampling interval must be positive")
    edges = list(_lines(root))
    walk = union_all([s.shape for s in _sheets(root, []) if s.kind == 'walk']).buffer(.035)
    prepare(walk)
    tree = STRtree([line for _, line in edges])
    result = []
    for i, (key, line) in enumerate(edges):
        if line.length < 1.8:
            continue
        count = ceil(line.length / interval)
        for side in (-1, 1):
            runs = []
            for j in range(count):
                s = (j+.5)*line.length/count
                p = line.interpolate(s)
                a, b = line.interpolate(max(0,s-.1)), line.interpolate(s+.1)
                dx, dy = b.x-a.x, b.y-a.y
                length = hypot(dx,dy)
                if length < .08:
                    continue
                nx, ny = -side*dy/length, side*dx/length
                probe = LineString([p, (p.x+nx*5, p.y+ny*5)])
                hits = []
                for k in tree.query(probe, predicate='intersects'):
                    if k == i:
                        continue
                    other = edges[k][1]
                    q = probe.intersection(other)
                    if q.geom_type == 'Point':
                        hits.append((p.distance(q),int(k),q))
                if not hits:
                    continue
                width, k, q = min(hits, key=lambda item: item[0])
                other = edges[k][1]
                t = other.project(q)
                if width < .65 or min(t,other.length-t) < .08:
                    continue
                u,v = other.interpolate(t-.08), other.interpolate(t+.08)
                if abs(nx*(v.x-u.x)+ny*(v.y-u.y)) > .16*.20:
                    continue
                if not walk.covers(LineString([p,q])):
                    continue
                if not runs or runs[-1][-1][0] != j-1:
                    runs.append([])
                runs[-1].append((j,width,k,p,q))
            steps = width_steps(runs, edges)
            for run in runs:
                span = (len(run)-1)*line.length/count
                if span < 1.4:
                    continue
                widths = [x[1] for x in run]
                result.append(dict(edge=key, opposite=sorted({edges[x[2]][0] for x in run}),
                                   start=list(run[0][3].coords[0]), end=list(run[-1][3].coords[0]),
                                   span=round(span,3), samples=len(run), minimum=round(min(widths),3),
                                   maximum=round(max(widths),3), variation=round(max(widths)-min(widths),3),
                                   width_steps=[steps[x[0]] for x in run if x[0] in steps]))
    return sorted(result,key=lambda r:-r['variation'])
