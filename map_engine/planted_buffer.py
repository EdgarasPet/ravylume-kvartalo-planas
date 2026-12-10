"""Check narrow planted buffers and derive a shared boundary with their path."""
from shapely.geometry import Polygon


def straighten(grass, walk):
    """Try each winding and corner because clipping can reorder an SVG ring."""
    corners = list(grass.exterior.coords)[:-1]
    if len(corners) != 4 or grass.interiors:
        return
    for ring in (corners, corners[::-1]):
        for i in range(4):
            result = _aligned(Polygon(ring[i:] + ring[:i]), walk)
            if result is not None:
                return result


def _aligned(grass, walk):
    """A,B define the width, A,D the fixed side. Preserve the terminal cut."""
    if not grass.is_valid or not walk.is_valid or grass.interiors or walk.interiors:
        return
    pts = list(grass.exterior.coords)
    if len(pts) != 5:
        return
    a, b, c, d = map(lambda p: complex(*p), pts[:4])
    width = abs(b-a)
    if not .5 <= width <= 3 or abs(d-a) < 3*width:
        return
    unit = (b-a)/width
    end, left = (c-a)/unit, (d-a)/unit
    if abs(left.real) > .002 or abs(end.real-width) > .10 or abs(left.imag-end.imag) > .2*width:
        return
    target = d + (c-d)*width/(end.real-left.real)
    outline = Polygon([(z.real,z.imag) for z in (a,b,target,d)])
    if not outline.is_valid or outline.difference(grass).area > .001:
        return
    # Cut only a shallow intrusion at the head, with a long straight
    # continuation already on the desired alignment.
    overlap = outline.intersection(walk)
    if not .002 < overlap.area < .25:
        return
    coords = list(walk.exterior.coords)[:-1]
    local = [(complex(*p)-a)/unit for p in coords]
    fixed = [i for i,z in enumerate(local) if abs(z.real-width)<.00001
             and abs(z.imag) > .8*abs(left.imag) and abs(z.imag-left.imag)<.25]
    head = [i for i,z in enumerate(local) if abs(z.imag)<.00001 and 0 < width-z.real <= .20]
    if len(fixed)!=1 or len(head)!=1:
        return
    for step in (1,-1):
        chain = [coords[(head[0]+i*step)%len(coords)] for i in range(len(coords))]
        n = chain.index(coords[fixed[0]])
        if not all(width-.20 <= z.real <= width+.00001 and 0 <= z.imag/left.imag <= 1
                   for z in [(complex(*p)-a)/unit for p in chain[1:n]]):
            continue
        path = [chain[0],pts[1]] + chain[n:]
        if step < 0:
            path.reverse()
        result = Polygon(path)
        if (result.is_valid and result.symmetric_difference(walk.difference(outline)).area < .00001
                and result.intersection(outline).area < .00001):
            return outline, result


def check(sheets, tree, emit):
    for sheet in sheets:
        if sheet.kind != "lawn":
            continue
        for j in tree.query(sheet.shape):
            path = sheets[j]
            if path.kind != "walk":
                continue
            repair = straighten(sheet.shape, path.shape)
            if repair is None:
                continue
            pin = repair[0].intersection(path.shape).representative_point()
            emit("surface_buffer_intrusion", [sheet.key, path.key], pin.x, pin.y,
                 "Takas uždengia siauros vejos pradžią. Patikrinkite bendrą tiesią kraštinę.")
