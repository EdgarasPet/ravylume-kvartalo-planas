"""Explicit pedestrian links across a cycle track, in drawing metres.

A proposal models a flush connection. It conveys neither traffic priority
nor surveyed slopes. Pavement decorations alone never open a crossing.
"""

from shapely import LineString, Polygon, union_all

from .zones import ZoneError, _linear_paths


def _bands(node):
    # The tag contains absolute coordinates. Reject hidden and transformed
    # subtrees rather than applying a stale exception at their old position.
    if (
        node.get("transform")
        or node.get("display") == "none"
        or node.get("visibility") == "hidden"
        or node.get("opacity") == "0"
        or node.tag.split("}")[-1] in {"defs", "mask", "symbol", "clipPath", "pattern"}
    ):
        return
    if node.get("data-cycle-passage") and node.get("data-object-id"):
        try:
            [(points, closed)] = _linear_paths(node.get("data-cycle-passage"))
            if closed and len(points) == 4:
                yield Polygon(points)
        except (ValueError, ZoneError):
            pass
    for child in node:
        yield from _bands(child)


def _track(band, sheets):
    """Require one transverse crossing between two paved ends."""
    if not band.is_valid or band.is_empty:
        return
    a, b, c, d, _ = band.exterior.coords
    first, last = LineString([a, b]), LineString([c, d])
    if not (0.61 <= first.length <= 3 and 1 <= first.distance(last) <= 7):
        return
    if band.symmetric_difference(band.minimum_rotated_rectangle).area > 0.001:
        return
    # Only the topmost material counts. Do not recover a walkable polygon
    # from underneath the road, or from beneath the cycle profile itself.
    remaining = band
    track = []
    for layer in reversed(sheets):
        if not remaining.intersects(layer.shape):
            continue
        overlap = remaining.intersection(layer.shape)
        if overlap.area <= 1e-9:
            continue
        if layer.kind == "cycleway":
            track.append(overlap)
        elif layer.kind != "walk":
            return
        remaining = remaining.difference(layer.shape)
        if remaining.is_empty:
            break
    if remaining.area > 1e-7 or not track:
        return
    surface = union_all(track)
    if surface.geom_type != "Polygon" or surface.interiors:
        return
    if surface.distance(first) < 0.15 or surface.distance(last) < 0.15:
        return
    for side in [LineString([a, d]), LineString([b, c])]:
        if side.intersection(surface.buffer(0.00001)).length < 1:
            return
    return surface


def connect(root, sheets, masks, fixed):
    """Return additional walking bands and a copy of the trimmed masks.

    In the dual-layer profile a full concrete bed sits under the red sheet.
    Only this bed and up to 10 cm of its own rim may be lowered. Ordinary
    lines, kerbs, rails and other obstacles remain active.
    """
    links = []
    retained = list(masks)
    for band in _bands(root):
        if fixed.intersects(band):
            continue
        surface = _track(band, sheets)
        if surface is None:
            continue
        bed = surface.buffer(0.10)
        owners = []
        for i, mask in enumerate(retained):
            if not mask.intersects(band):
                continue
            here = mask.intersection(band)
            if here.area < 1e-8:
                continue
            if surface.difference(here).area > 1e-6 or here.difference(bed).area > 1e-6:
                break
            owners.append(i)
        else:
            if len(owners) <= 1:
                for i in owners:
                    retained[i] = retained[i].difference(band)
                links.append(band)
    return links, retained
