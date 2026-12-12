"""Geometric QA for metre-based parking rows, including legacy paint polygons.

Only infer a missing division inside a marked row's surface, never from vacant asphalt.
Tolerances are drawing consistency checks, not traffic regulations.
"""
from collections import defaultdict
from cmath import rect
from math import cos, radians, isfinite
from statistics import median

from .zones import ZoneError, _linear_paths


def _number(value):
    try:
        x = float(value)
        if isfinite(x) and x > 0:
            return x
    except (ValueError, TypeError):
        pass
    return None


def _groups(node):
    # Synthetic resources and transformed geometry have no direct metric location.
    if (node.tag.rsplit("}", 1)[-1] in {"defs", "clipPath", "mask", "symbol", "pattern"}
            or node.get("transform") or node.get("clip-path") not in (None, "url(#district)") or node.get("display") == "none"):
        return
    if node.get("data-object-id"):
        yield node
    for child in node:
        if len(child):
            yield from _groups(child)


def _rect(poly):
    coords = list(poly.minimum_rotated_rectangle.exterior.coords)
    a, b, c = map(lambda p: complex(*p), coords[:3])
    long, short = sorted((a-b, b-c), key=abs, reverse=True)
    return long / abs(long), abs(long), abs(short)


def _parts(node):
    from shapely.geometry import LineString, Polygon

    if node.get("transform") or node.get("clip-path") not in (None, "url(#district)") or node.get("display") == "none":
        return
    try:
        path = node.get("d", "")
        if node.tag.rsplit("}", 1)[-1] == "polygon":
            path = "M" + node.get("points", "") + "Z"
        pieces = _linear_paths(path)
    except ZoneError:
        return
    for pts, closed in pieces:
        if len(pts) >= 3 and closed:
            poly = Polygon(pts)
        elif len(pts) == 2 and node.get("vector-effect") != "non-scaling-stroke":
            width = _number(node.get("stroke-width", "").removesuffix("px"))
            if not width:
                continue
            poly = LineString(pts).buffer(width/2, cap_style="flat")
        else:
            continue
        if poly.is_valid and poly.area > .001:
            yield poly


def _check_terminal_bays(row, aligned, direction, typical, dimensions, emit):
    """Measure terminal bays in the local paint frame, including open row ends."""
    from shapely.geometry import LineString

    key, surface, count = row
    width, depth = dimensions
    if len(aligned) < 2:
        return

    def minimum_depth(start, delta, span):
        # Sample across a bay, not at a painted edge or a rounded tip. Only
        # count the contiguous surface under the centre of each section.
        values = []
        for fraction in (.2, .5, .8):
            point = (start + delta * fraction) * direction
            a, b = point - direction * span, point + direction * span
            ray = LineString([(a.real, a.imag), (b.real, b.imag)])
            cut = surface.intersection(ray)
            parts = getattr(cut, "geoms", (cut,))
            center = ray.centroid
            values.append(max((p.length for p in parts if p.distance(center) < 1e-6), default=0))
        return min(values)

    if count and width and depth and len(aligned) == count + 1:
        # A parallel space has short transverse bars. Use the actual bar
        # direction to distinguish it from a perpendicular space. Measure
        # to outer edges at the ends, centre lines at shared separators.
        bar = median(mark[4] for mark in aligned)
        expected, span = min(((width, depth), (depth, width)), key=lambda pair: abs(pair[1]-bar))
        for i, (a, b) in enumerate(zip(aligned, aligned[1:])):
            left = a[0] - (a[5]/2 if i == 0 else 0)
            right = b[0] + (b[5]/2 if i == count - 1 else 0)
            pitch = right - left
            start = complex((a[1]+b[1])/2, left)
            measured = minimum_depth(start, 1j*pitch, span)
            # Some legacy outer bars are centred on the pitch grid.
            if abs(pitch - expected) > .06 + 1e-6 or measured < span - .06:
                pos = (start + .5j*pitch) * direction
                emit("parking.dimensions", [key], pos.real, pos.imag,
                     f"Žingsnis {pitch:.2f} m, skersinis matmuo {measured:.2f} m. "
                     f"Įrašyta {expected:.2f} × {span:.2f} m.")
        return

    if len(typical) < 2:
        return
    pitch = median(typical)
    span = depth or median(mark[4] for mark in aligned)
    for sign, edge, adjacent in ((-1, aligned[0], aligned[1]), (1, aligned[-1], aligned[-2])):
        start = complex(edge[1], edge[0])
        step = sign * pitch * 1j
        measured = minimum_depth(start, step, span)
        # An end stripe may bound the whole row. In that case the terminal
        # bay is on the inside. Ignore short aprons and nonstandard gaps.
        if not measured:
            if abs(abs(edge[0] - adjacent[0]) - pitch) > .15:
                continue
            step = -step
            measured = minimum_depth(start, step, span)
        elif measured >= span - .20 and minimum_depth(start + step, step, span) >= span - .20:
            pos = (start + step) * direction
            emit("parking.end_gap", sorted({key, edge[2]}), pos.real, pos.imag,
                 f"Už kraštinės linijos telpa dvi {pitch:.2f} m vietos. Patikrinkite skiriamąją liniją.")
        if measured < span - .20:
            pos = (start + step/2) * direction
            emit("parking.end_depth", sorted({key, edge[2]}), pos.real, pos.imag,
                 f"Kraštinės vietos gylis {measured:.2f} m, eilėje tikimasi {span:.2f} m.")


def _inspect_row(row, marks, emit, dimensions=(None, None), closed=False):
    """Compare parallel paint locally, invariant to rotation and SVG winding."""
    row_id, surface, expected = row
    if expected and (len(marks) != expected + 1 if closed else len(marks) < expected - 1):
        emit("parking.count", [row_id], surface.centroid.x, surface.centroid.y,
             f"{expected:g} vietų eilėje rasta {len(marks)} skiriamųjų linijų.")
    if len(marks) < 2:
        return
    axis = marks[0][2]
    # Estimate undirected median heading from the row, not a single end line.
    dirs = [v if (v / axis).real >= 0 else -v for _, _, v, _, _ in marks]
    direction = complex(median(v.real for v in dirs), median(v.imag for v in dirs))
    if abs(direction) < .5:
        return
    direction /= abs(direction)
    aligned = []
    for key, poly, v, length, width in marks:
        loc = complex(poly.centroid.x, poly.centroid.y) / direction
        if abs((v / direction).real) < cos(radians(2)):
            if closed or len(marks) >= 4:
                emit("parking.angle", [row_id, key], poly.centroid.x, poly.centroid.y,
                     "Linijos kryptis nuo eilės skiriasi daugiau kaip 2°.")
            continue
        aligned.append((loc.imag, loc.real, key, poly, length, width))
    aligned.sort(key=lambda item: item[0])
    gaps = [b[0] - a[0] for a, b in zip(aligned, aligned[1:])]
    typical = [gap for gap in gaps if 2.1 <= gap <= 3.1]
    _check_terminal_bays(row, aligned, direction, typical, dimensions, emit)
    for a, b, gap in zip(aligned, aligned[1:], gaps):
        p, q = a[3], b[3]
        ids = sorted({row_id, a[2], b[2]})
        center = p.centroid.union(q.centroid).centroid
        if gap < .10 and p.intersection(q).area > .7 * min(p.area, q.area):
            emit("parking.duplicate", ids, center.x, center.y,
                 "Dvi tos pačios eilės linijos dengia viena kitą.")
        elif len(typical) >= 2 and gap > 1.65 * median(typical):
            emit("parking.gap", ids, center.x, center.y,
                 f"Tarpas tarp linijų {gap:.2f} m, įprastas žingsnis {median(typical):.2f} m. Patikrinti praėjimą.")
        elif len(typical) >= 2 and gap < .82 * median(typical):
            emit("parking.narrow", ids, center.x, center.y,
                 f"Vietos plotis {gap:.2f} m, eilės žingsnis {median(typical):.2f} m.")
    if len(aligned) < 4:
        return
    length = median(item[4] for item in aligned)
    width = median(item[5] for item in aligned)
    for _, _, key, poly, size, thickness in aligned:
        if abs(size-length) > .20 or abs(thickness-width) > .035:
            emit("parking.paint", [row_id, key], poly.centroid.x, poly.centroid.y,
                 f"Linija {size:.2f} × {thickness:.2f} m, eilėje {length:.2f} × {width:.2f} m.")


def _check_end_strips(rows, buildings, drives, paving, emit):
    """Flag a narrow drive remnant between a full row end and a parallel wall."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union

    if not buildings or not drives:
        return
    exposed = unary_union(drives).difference(unary_union(paving))
    for key, row, count in rows:
        if count == 1 or row.area < 15:
            continue
        axis, length, depth = _rect(row)
        if length < depth * 1.25 or not 3.5 <= depth <= 6.5 or row.area < .99 * length * depth:
            continue
        center = complex(row.centroid.x, row.centroid.y)
        for sign in (-1, 1):
            end = center + sign * axis * length / 2
            for owner, wall in buildings:
                if row.distance(wall) > .75:
                    continue
                distances = []
                for offset in (-.35, 0, .35):
                    start = end + offset * depth * axis * 1j
                    stop = start + sign * axis * .75
                    ray = LineString([(start.real, start.imag), (stop.real, stop.imag)])
                    hit = ray.intersection(wall)
                    if hit.is_empty:
                        break
                    gap = hit.distance(ray.boundary.geoms[0])
                    if gap < .08 or ray.intersection(exposed).length < .65 * gap:
                        break
                    distances.append(gap)
                if len(distances) == 3 and max(distances) - min(distances) < .12:
                    pos = end + sign * axis * distances[1] / 2
                    emit("parking.end_strip", [key, owner], pos.real, pos.imag,
                         f"Tarp eilės ir sienos liko apie {distances[1]:.2f} m važiuojamosios dangos. Patikrinkite nuogrindą.")




def scan(root, emit):
    """Audit row footprints, declared bays and local spacing, ignoring access hatching."""
    from shapely import STRtree
    from .surface_quality import court_bond_use

    rows, paint, bays = [], [], []
    dimensions = {}
    closed_rows = set()
    buildings, drives, paving = [], [], []
    for group in _groups(root):
        key = group.get("data-object-id")
        if group.get("data-use") == "accessible-reservation":
            continue
        count = _number(group.get("data-bay-count") or group.get("data-proposal-count"))
        generated = group.get("data-proposal-profile") == "parking-row-v1"
        if generated:
            # The drawing tool also paints a transverse rear stripe, which
            # can be as short as a divider on one- and two-space proposals.
            rear = rect(1, radians(_number(group.get("data-proposal-angle")) or 0))
        declared = []
        raw_count = sum(node.get("data-part") == "bay-surface" for node in group)
        for node in group:
            role = node.get("data-part")
            colour = node.get("fill") if node.get("fill") != "none" else node.get("stroke")
            bonded = node.get("fill") == "url(#court-bond)"
            bonded_use = court_bond_use(group.get("data-kind"), role) if bonded else None
            if role == "court-footprint" or colour == "url(#court-weave)":
                drives.extend(_parts(node))
            elif (colour == "url(#walkway-bond)" or bonded_use == "walk") and node.get("fill-rule") != "evenodd":
                paving.extend(_parts(node))
            elif (key.startswith("auto-building-") or group.get("data-kind") == "building") and node is group[0]:
                buildings.extend((key, poly) for poly in _parts(node))
            surface = role == "parking-surface" or (not role and bonded_use == "parking")
            stripe = role == "separator" or colour in {"#faf4df", "rgb(250, 244, 223)"}
            if not surface and not stripe and role != "bay-surface":
                continue
            for poly in _parts(node):
                if role == "bay-surface":
                    declared.append(poly)
                    bays.append((key, poly))
                elif surface and poly.area > 6:
                    rows.append((key, poly, count))
                    dimensions[key] = tuple(_number(group.get(f"data-bay-{name}-m") or
                                                   group.get(f"data-proposal-bay-{name}"))
                                            for name in ("width", "depth"))
                    if generated or (group.get("data-proposal-count") and all(dimensions[key])):
                        closed_rows.add(key)
                elif stripe and .04 <= poly.area <= 2:
                    axis, length, width = _rect(poly)
                    if generated and abs((axis/rear).real) > cos(radians(2)):
                        continue
                    if 1.8 <= length <= 6.8 and .035 <= width <= .28 and poly.area > .95*length*width:
                        paint.append((key, poly, axis, length, width))
        if declared:
            if count and raw_count == len(declared) and count != len(declared):
                p = declared[0].centroid
                emit("parking.capacity", [key], p.x, p.y,
                     f"Įrašyta {count:g} vietų, bet nubrėžta {len(declared)}.", severity="error")
            width, depth = (_number(group.get(f"data-bay-{name}-m")) for name in ("width", "depth"))
            for bay in declared:
                _, long, short = _rect(bay)
                if width and depth and (abs(long-max(depth,width)) > .04 or abs(short-min(depth,width)) > .04):
                    emit("parking.dimensions", [key], bay.centroid.x, bay.centroid.y,
                         f"Vieta {short:.2f} × {long:.2f} m, įrašyta {width:g} × {depth:g} m.")
    _check_end_strips(rows, buildings, drives, paving, emit)
    tree = STRtree([p for _, p in bays])
    for i, (key, bay) in enumerate(bays):
        for j in tree.query(bay):
            if j <= i:
                continue
            other, cell = bays[j]
            shared = cell.intersection(bay)
            if shared.area > .02:
                emit("parking.overlap", sorted({key, other}), shared.centroid.x, shared.centroid.y,
                     f"Dvi vietos persidengia {shared.area:.2f} m².", severity="error")

    tree = STRtree([p for _, p, _ in rows])
    assigned = defaultdict(list)
    for mark in paint:
        key, poly = mark[:2]
        candidates = tree.query(poly)
        if len(candidates):
            i = max(candidates, key=lambda j: rows[j][1].intersection(poly).area)
            fraction = rows[i][1].intersection(poly).area / poly.area
            if fraction >= .4:
                assigned[i].append(mark)
            elif fraction > .1 and key.startswith(("paint-row", "paint-east-paver", "paint-service-row")):
                emit("parking.outside", [rows[i][0], key], poly.centroid.x, poly.centroid.y,
                     "Didesnė skiriamosios linijos dalis yra už aikštelės dangos.")
    for i, row in enumerate(rows):
        _inspect_row(row, assigned.get(i, []), emit, dimensions[row[0]], row[0] in closed_rows)
    return {"row_surfaces": len(rows), "marked_rows": len(assigned),
            "separators": sum(map(len, assigned.values())), "explicit_bays": len(bays)}
