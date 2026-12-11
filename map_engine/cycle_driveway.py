"""Keep a continuous pair of cycle edges through a driveway or an oblique map cut."""

import numpy as np
from shapely import LineString, Polygon
from shapely.ops import substring


def _unit(vector):
    return vector / np.linalg.norm(vector)


def _normal(vector):
    return np.array([-vector[1], vector[0]])


def _frame(axis, station):
    a = axis.interpolate(max(0, station - 0.06))
    b = axis.interpolate(min(axis.length, station + 0.06))
    return np.array(axis.interpolate(station).coords[0]), _unit(
        np.array(b.coords[0]) - a.coords[0]
    )


def tangent_cubic(p, u, q, v):
    distance = np.linalg.norm(q - p)
    t = np.linspace(0, 1, max(3, int(np.ceil(distance / 0.04)) + 1))[:, None]
    r = 1 - t
    a, b = p + distance * u / 3, q - distance * v / 3
    points = r**3 * p + 3 * r**2 * t * a + 3 * r * t**2 * b + t**3 * q
    tangent = r**2 * (a - p) + 2 * r * t * (b - a) + t**2 * (q - b)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    return points, tangent


def _strip(points, tangent, width):
    offsets = np.column_stack((-tangent[:, 1], tangent[:, 0])) * (width / 2)
    result = Polygon([*(points + offsets), *(points - offsets)[::-1]])
    if not result.is_valid:
        raise ValueError("The driveway radius cannot carry a full-width cycle surface")
    return result


def _half_plane(point, tangent, size):
    point = np.asarray(point)
    side = _normal(tangent) * size
    depth = tangent * size
    return Polygon(
        [point - side, point + side, point + side + depth, point - side + depth]
    )


def _gate_plane(port, downstream, size):
    p, q = map(np.asarray, port)
    tangent = _normal(_unit(q - p))
    direction = tangent if tangent @ downstream > 0 else -tangent
    return _half_plane((p + q) / 2, direction, size)


def _seam(surface, gate, size):
    p, q = map(np.asarray, gate)
    v = _unit(q - p)
    mid = (p + q) / 2
    hit = surface.intersection(LineString([mid - size * v, mid + size * v]))
    if hit.geom_type != "LineString" or hit.length < 1:
        raise ValueError("Ambiguous driveway landing")
    return hit.coords[0], hit.coords[-1]


def _replace_end(track, index, anchor, direction, patch, new_axis, port):
    _, current, ports = track
    size = 2 * (current.length + patch.length + 1)
    keep = current.intersection(_half_plane(anchor, direction, size))
    # Cut both polygons at the same normal. The surveyed strip is represented by
    # chord samples, so use a sub-millimetre overlap only along that internal seam.
    shape = keep.union(patch)
    if shape.geom_type != "Polygon":
        shape = keep.union(
            patch.buffer(0.00005).intersection(keep.buffer(0.0001))
        ).union(patch)
    if shape.geom_type != "Polygon" or not shape.is_valid:
        raise ValueError("Disconnected driveway tie-in")
    updated = list(ports)
    updated[index] = port
    return new_axis, shape, updated


def fit_driveway(middle, north, original, middle_lawn, north_lawn, width=2.5):
    """Fit the through stripe at constant width; return both tracks and original finish repairs."""
    entering, leaving = middle[0], north[0]
    reach = min(4.0, entering.length / 4, leaving.length / 4)
    start, incoming = _frame(entering, entering.length - reach)
    finish, outgoing = _frame(leaving, reach)
    p = np.array(entering.coords[-1])
    q = np.array(leaving.coords[0])
    through = _unit(q - p)
    side = _normal(through)
    keep_lawn = middle_lawn.union(north_lawn)
    if min(entering.length, leaving.length) < 4:
        raise ValueError("Short driveway approach needs a separate fit")
    ga, gb = middle[2][1], north[2][0]
    for gate in (ga, gb):
        if not original.boundary.buffer(0.001).covers(LineString(gate)):
            raise ValueError("Driveway seam missing from the source")
    for offset in np.arange(0, 0.301, 0.01):
        a, b = p + offset * side, q + offset * side
        left, t1 = tangent_cubic(start, incoming, a, through)
        right, t2 = tangent_cubic(b, through, finish, outgoing)
        patch = _strip(np.vstack([left, right]), np.vstack([t1, t2]), width)
        if patch.intersection(keep_lawn).area < 1e-10:
            break
    else:
        raise ValueError("The protected lawns constrain the full-width driveway")
    size = max(patch.length, original.length) * 2
    near = _gate_plane(ga, through, size)
    far = _gate_plane(gb, through, size)
    entry_port, exit_port = _seam(patch, ga, size), _seam(patch, gb, size)
    # The road boundary can be oblique to travel. After a lateral shift, the
    # axis meets the old gate a slightly different distance along its tangent.
    centerline = LineString([*left, *right])
    stations = [
        centerline.project(centerline.intersection(LineString(gate)))
        for gate in (entry_port, exit_port)
    ]
    c1 = substring(centerline, 0, stations[0])
    c2 = substring(centerline, stations[1], centerline.length)
    ma = LineString(
        [*substring(entering, 0, entering.length - reach).coords, *c1.coords[1:]]
    )
    na = LineString([*c2.coords, *substring(leaving, reach, leaving.length).coords[1:]])
    mid = _replace_end(
        middle, 1, start, -incoming, patch.difference(near), ma, entry_port
    )
    end = _replace_end(
        north, 0, finish, outgoing, patch.intersection(far), na, exit_port
    )
    bridge = patch.intersection(near).difference(far)
    left_side = _half_plane(a, side, size)
    # Subtract the continuous stripe before either end is clipped. Cutting it
    # twice on the same oblique gate can leave an almost zero-width spike.
    removed = original.difference(patch)
    masks = [
        (removed.intersection(left_side), "parking"),
        (removed.difference(left_side), "street"),
    ]
    return (
        mid,
        end,
        bridge,
        masks,
        {
            "width_m": width,
            "axis_shift_m": round(float(offset), 2),
            "old_area_m2": round(original.area, 4),
            "new_area_m2": round(bridge.area, 4),
        },
    )


def fit_boundary_end(track, index, width=2.5):
    """Continue both edges at full width to the same surveyed clipping line."""
    axis, original, ports = track
    reach = min(3.6, axis.length / 4)
    start = index == 0
    station = reach if start else axis.length - reach
    anchor, tangent = _frame(axis, station)
    endpoint, edge_tangent = _frame(axis, 0 if start else axis.length)
    forward = -1 if start else 1
    u, v = forward * tangent, forward * edge_tangent
    # Make the terminal straight long enough to contain both ends of the
    # oblique slice, including the side that reaches the boundary first.
    gate = ports[index]
    cut_depth = max(abs((np.array(p) - endpoint) @ v) for p in gate) + 0.10
    if reach <= cut_depth + 0.25:
        raise ValueError("No room to align the terminal at the clipping line")
    points, directions = tangent_cubic(anchor, u, endpoint - cut_depth * v, v)
    points = np.vstack([points, endpoint])
    directions = np.vstack([directions, v])
    extended = np.vstack([points, endpoint + 4 * width * v])
    # Match the existing side positions at the tie-in, including a wider
    # inland bend. Keep parallel sides throughout the last two metres.
    cut = _seam(original, (anchor - _normal(u), anchor + _normal(u)), width * 3)
    low, high = sorted((np.array(p) - anchor) @ _normal(u) for p in cut)
    stations = np.r_[0, np.cumsum(np.linalg.norm(np.diff(extended, axis=0), axis=1))]
    t = np.clip(1 - stations / max(0.1, reach - 2), 0, 1)
    blend = (t * t * (3 - 2 * t))[:, None]
    swept = np.vstack([directions, v])
    normals = np.column_stack((-swept[:, 1], swept[:, 0]))
    upper = extended + (width / 2 + blend * (high - width / 2)) * normals
    lower = extended + (-width / 2 + blend * (low + width / 2)) * normals
    patch = Polygon([*upper, *lower[::-1]])
    if not patch.is_valid:
        raise ValueError("Invalid transition to the map cut")
    size = 2 * (axis.length + patch.length)
    clip = _gate_plane(gate, -v, size)
    strip = patch.intersection(clip)
    port = _seam(patch, gate, size)
    if start:
        updated = LineString(
            [*points[::-1], *substring(axis, reach, axis.length).coords[1:]]
        )
    else:
        updated = LineString([*substring(axis, 0, station).coords, *points[1:]])
    track = _replace_end(track, index, anchor, -u, strip, updated, port)
    before = abs(np.subtract(*gate) @ _normal(v))
    # The centre line and sides can meet an oblique cut on the two adjoining
    # parts of a gentle curve. Check width immediately inside the model as well.
    return track, {
        "projected_before_m": round(float(before), 4),
        "projected_after_m": round(float(abs(np.subtract(*port) @ _normal(v))), 4),
    }
