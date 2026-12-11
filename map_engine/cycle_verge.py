"""Close small paving wedges along a surveyed cycle-track/grass boundary."""

from shapely import LineString, Point, Polygon, get_parts, line_merge, union_all


def verge_returns(lawn, former_track, cycle_surface, kerbs, *, width=0.15):
    """Keep the incoming footway kerb intact through a changed verge edge.

    Only paired concrete edges coincident with an entire retired bank segment
    and ending at its terminal can be retired. A crossing edge or a return
    sharing just the end point must stay in the plan.
    """
    bank = line_merge(lawn.boundary.intersection(former_track.boundary))
    if bank.is_empty:
        return Polygon(), Polygon(), []
    tolerance = bank.buffer(0.012)
    ends = bank.boundary
    retired = [
        key for key, edge in kerbs
        if ends.distance(edge.boundary) < 0.002 and tolerance.covers(edge)
    ]
    returns = line_merge(lawn.boundary.difference(bank))
    # Continue the final tangent through the flat dividing strip. Limit the
    # extension to the former cycle surface and to one concrete unit width.
    extensions = []
    for line in get_parts(returns):
        for side in (line, line.reverse()):
            end = Point(side.coords[-1])
            if ends.distance(end) > 0.002:
                continue
            start = side.interpolate(-min(width, side.length))
            dx, dy = end.x - start.x, end.y - start.y
            tip = LineString([end, (end.x + dx, end.y + dy)])
            if tip.distance(cycle_surface) <= 0.085:
                extensions.append(tip.buffer(width / 2, cap_style="flat"))
    return (
        returns.buffer(width / 2, cap_style="flat"),
        union_all(extensions).intersection(former_track),
        retired,
    )


def lawn_infill(lawn, former_track, cycle_surface, footway, road, *, limit=0.45):
    """Continue grass across retired cycle paving up to the new dividing strip.

    The SVG draws this turf patch above the old kerb and below the new edge.
    Only the bank shared by the two original source polygons is eligible.
    """
    shared = former_track.boundary.intersection(lawn.boundary)
    lines = [
        part
        for part in get_parts(shared)
        if isinstance(part, LineString) and not part.is_empty
    ]
    if not lines:
        return Polygon()

    bank = line_merge(union_all(lines))
    if not cycle_surface.buffer(limit).covers(bank):
        raise ValueError("Check the survey before extending the lawn across this gap")

    # Flat ends keep the approach paving at either end of the grass island.
    # Merging collinear pieces first avoids tiny gaps at original survey vertices.
    bank_side = bank.buffer(limit, cap_style="flat")
    retired = former_track.intersection(bank_side).difference(cycle_surface)
    # The original concrete edging is 15 cm wide. Restore its grass-facing
    # half with the same turf, without painting over paths or the road.
    old_edge = lawn.intersection(bank.buffer(0.08, cap_style="flat"))
    # Keep the concrete return where the shared edge meets the transverse
    # footway border. The former longitudinal kerb alone is replaced.
    returns = lawn.boundary.difference(bank).buffer(0.075, cap_style="flat")
    return retired.union(old_edge).difference(
        union_all([footway, road, cycle_surface, returns])
    )
