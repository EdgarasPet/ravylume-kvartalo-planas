"""Fit a cycle approach of measured width to the actual roadway edge."""

from math import ceil

import numpy as np
from shapely import LineString, Point, Polygon, get_parts, line_merge


def _unit(vector):
    return vector / np.linalg.norm(vector)


def _oriented_approach(axis, port):
    middle = Point(np.mean(port, axis=0))
    if Point(axis.coords[0]).distance(middle) < Point(axis.coords[-1]).distance(middle):
        axis = axis.reverse()
    if Point(axis.coords[-1]).distance(middle) > 0.05:
        raise ValueError("Cycle approach must terminate at its surveyed gate")
    return axis


def _section(axis, station):
    p = lambda s: np.asarray(axis.interpolate(s).coords[0])
    tangent = _unit(p(min(station + 0.04, axis.length)) - p(max(station - 0.04, 0)))
    return p(station), tangent, np.array([-tangent[1], tangent[0]])


def full_width_mouth(
    strip, port, road, approach, *, lawn=None, paint=None, kerb_width=0.15, width=2.5
):
    """Continue both parallel edges through the flush kerb to the roadway.

    The survey gate locates the crossing, and the incoming perpendicular
    section defines its width. The oblique road boundary trims the extension.
    """
    approach = _oriented_approach(approach, port)
    reach = min(2.35, approach.length * 0.65)
    start = approach.length - reach
    p, _, normal = _section(approach, start)
    ray = LineString([p - 3.5 * normal, p + 3.5 * normal])
    sections = [
        q for q in get_parts(strip.intersection(ray)) if q.distance(Point(p)) < 0.0001
    ]
    if len(sections) != 1:
        raise ValueError("Cannot identify the incoming cycle section")
    section = sections[0]
    # At a fork the other branch can already share a part of this cross-section.
    # Preserve the measured width of a single run, otherwise retain its design width.
    if width - 0.03 <= section.length <= width + 0.36:
        width = max(width, section.length)
    rings = [
        ring
        for ring in get_parts(road.boundary)
        if max(ring.distance(Point(a)) for a in port) < 0.003
    ]
    if len(rings) != 1:
        raise ValueError("Cannot locate a unique crossing kerb")
    kerb = rings[0]
    inner_road = road.buffer(-kerb_width / 2, quad_segs=12)
    _, tangent, normal = _section(approach, approach.length)
    positions = np.linspace(start, approach.length, ceil(reach / 0.06) + 1)
    frames = [_section(approach, s) for s in positions]
    # Placement follows the incoming axis. Shift only where a fixed lawn or
    # existing road marking constrains the exit, with a smooth upstream blend.
    for shift in [0.0] + [q * i * 0.025 for i in range(1, 25) for q in [-1, 1]]:
        points = []
        for s, (point, _, cross) in zip(positions, frames):
            t = (s - start) / reach
            points.append(point + cross * shift * t * t * (3 - 2 * t))
        guide = LineString([*points, points[-1] + tangent * 3.0])
        body = guide.buffer(width / 2, cap_style="flat", quad_segs=24)
        seam = line_merge(kerb.intersection(body))
        if seam.geom_type != "LineString" or seam.is_empty:
            continue
        limits = np.array(seam.coords)[[0, -1]]
        exit_span = abs((limits[1] - limits[0]) @ normal)
        face = line_merge(inner_road.boundary.intersection(body))
        if face.geom_type != "LineString" or face.is_empty:
            continue
        face_limits = np.array(face.coords)[[0, -1]]
        face_span = abs((face_limits[1] - face_limits[0]) @ normal)
        if max(abs(exit_span - width), abs(face_span - width)) > 0.012:
            continue
        pavement = body.difference(inner_road)
        if lawn is not None and pavement.intersection(lawn).area > 1e-8:
            continue
        if paint is not None and pavement.intersection(paint).area > 1e-8:
            continue
        retained = strip
        if shift and section.length < width + 0.01:
            # Remove the old centred ribbon after the two runs have met.
            # Union alone leaves a small flare on the side opposite the shift.
            anchor, tang, cross = _section(approach, start + 0.10)
            lateral = cross * (width / 2 + 0.75)
            depth = tang * (reach + 3.0)
            local_end = Polygon(
                [
                    anchor - lateral,
                    anchor + lateral,
                    anchor + depth + lateral,
                    anchor + depth - lateral,
                ]
            )
            retained = strip.difference(local_end)
        result = retained.union(pavement).difference(inner_road)
        if result.geom_type != "Polygon" or not result.is_valid:
            continue
        if not result.buffer(0.00001).covers(seam):
            continue
        # For a slanted kerb a section close to zero can already be partly
        # on the carriageway. Record both lengths so the road cut is explicit.
        distances = [
            d for d in (2.0, 1.5, 1.0, 0.75, 0.5, 0.25, 0.10, 0.0) if d <= reach
        ]
        samples = []
        for distance in distances:
            station = reach - distance
            point, _, cross = _section(
                guide, guide.project(approach.interpolate(start + station))
            )
            line = LineString([point - 1.65 * cross, point + 1.65 * cross])
            expected = line.intersection(body)
            measured = result.intersection(expected).length
            cutoff = inner_road.intersection(expected).length
            if abs(measured + cutoff - width) > 0.012:
                raise ValueError("Cycle terminal narrows before reaching the road")
            samples.append(
                {
                    "to_gate_m": distance,
                    "paved_m": round(float(measured), 4),
                    "paved_with_fork_m": round(
                        float(line.intersection(result).length), 4
                    ),
                    "across_road_cut_m": round(float(cutoff), 4),
                }
            )
        old_width = abs(np.subtract(port[0], port[1]) @ normal)
        return (
            result,
            seam,
            {
                "sections": samples,
                "face_width_m": round(float(face_span), 4),
                "previous_width_m": round(float(old_width), 4),
                "approach_width_m": round(float(width), 4),
                "mouth_width_m": round(float(exit_span), 4),
                "side_shift_m": round(float(shift), 4),
                "edge_chord_gap_m": round(
                    seam.hausdorff_distance(
                        LineString([seam.coords[0], seam.coords[-1]])
                    ),
                    4,
                ),
            },
        )
    raise ValueError("Full-width cycle exit conflicts with its adjoining road or lawn")
