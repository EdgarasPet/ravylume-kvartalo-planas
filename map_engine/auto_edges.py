"""Conservative, whole-plan metric kerb proposals. Never edits the live SVG."""

import re
from collections import defaultdict
from copy import deepcopy
from math import dist
from xml.etree import ElementTree as ET

from shapely import Point, STRtree, box

from . import edge_quality as edges
from . import kerb_repair
from .geometry import IDENTITY, compose, element_bounds, parse_transform

# Use the original detector's thresholds. A forced snap across an access,
# a coloured surface seam or an unrelated third line is never a repair.
_ACCESS = re.compile(
    r"opening|passage|crossing|gate|driveway|entrance|protected|anchor"
)
# The existing kerb token replacer accepts only decimals with an integer part.
# Do not let it read ".04" as "04" by starting a match at the second character.
_NUMBER = r"-?\d+(?:\.\d+)?"
_STRAIGHT = re.compile(rf"M *{_NUMBER} +{_NUMBER} *L *{_NUMBER} +{_NUMBER} *")


def _constraints(root, protected):
    locked = set(protected)
    clipped, hazards = set(), []

    def walk(node, matrix, blocked=False, disk=False, owner=None):
        if node.tag.rsplit("}", 1)[-1] in {
            "defs",
            "clipPath",
            "metadata",
            "symbol",
            "pattern",
        }:
            return
        owner = node.get("data-object-id", owner)
        clip = node.get("clip-path")
        disk = disk or clip == "url(#district)"
        kind = node.get("data-kind", "")
        role = node.get("data-physical-role", "")
        sensitive = (
            owner in protected
            or kind
            in {
                "walkway",
                "cycleway",
                "ramp",
                "steps",
                "door",
                "drive",
                "walk",
                "cycle",
            }
            or node.get("id") in protected
            or (node.get("id") and "svg:" + node.get("id") in protected)
            or _ACCESS.search(kind + " " + role)
            or any(_ACCESS.search(k) for k in node.attrib if k.startswith("data-"))
        )
        if sensitive:
            bounds = element_bounds(node, matrix)
            if bounds:
                hazards.append(box(*bounds))
        blocked = (
            blocked
            or sensitive
            or node.get("data-proposal-profile")
            or node.get("transform")
            or node.get("mask")
            or node.get("style")
            or (clip and clip != "url(#district)")
        )
        if owner and blocked:
            locked.add(owner)
        if owner and disk:
            clipped.add(owner)
        if node.get("transform"):
            matrix = compose(matrix, parse_transform(node.get("transform")))
        for child in node:
            walk(child, matrix, blocked, disk, owner)

    walk(root, IDENTITY)
    return locked, clipped, STRtree(hazards)


def _straight(group):
    if (
        len(group) != 2
        or group.get("data-kind") not in {None, "kerb", "curb"}
        or group.get("data-physical-role")
        or group.get("clip-path")
        or group[0].get("stroke", "").lower().replace(" ", "") not in edges.RIMS
        or group[1].get("stroke", "").lower().replace(" ", "")
        not in {"#bcb9ae", "rgb(188,185,174)"}
    ):
        return None
    # Keep both concrete faces on the same axis. Canonicalize width spelling
    # only in the temporary pair passed to the existing repair algorithm.
    group = deepcopy(group)
    for node, width in zip(group, ("0.15", "0.134")):
        if (
            node.get("stroke-width", "").removesuffix("px") not in {width, width[1:]}
            or node.get("display") == "none"
            or node.get("visibility") == "hidden"
            or node.get("opacity") == "0"
            or not _STRAIGHT.fullmatch(node.get("d", ""))
        ):
            return None
        node.set("stroke-width", width)
    pair = kerb_repair._pair(group)
    if not pair or dist(pair[1][0][1], pair[1][1][1]) < 2 * edges.LIMIT:
        return None
    return group


def _joint(code, ids, groups, xy):
    """Retain the two bearings at corners, even if a midpoint is closer."""
    local = {key: _straight(groups[key]) for key in ids}
    if not all(g is not None for g in local.values()):
        return []
    if code == "edge_gap":
        tips = [
            sorted(kerb_repair._pair(local[key])[1], key=lambda v: dist(v[1], xy))
            for key in ids
        ]
        ((m, p), (_, a)), ((n, q), (_, b)) = tips
        if not edges.JOINT < dist(p, q) <= 0.075:
            return []
        u = (complex(*p) - complex(*a)) / dist(p, a)
        v = (complex(*q) - complex(*b)) / dist(q, b)
        # Shared straight: at most 1 mm cross-axis error at either tip.
        if (u / v).real < -0.99999:
            gap = complex(*q) - complex(*p)
            if (gap / u).real > 0 and max(abs((gap / t).imag) for t in (u, v)) <= 0.001:
                return [(ids[0], m, xy), (ids[1], n, xy)]
            return []
        xy = p
    if code not in {"edge_gap", "edge_overrun", "edge_corner"}:
        return []
    changes = kerb_repair._junction(code, ids, local, xy)
    limit = 0.15 if code == "edge_overrun" else 0.075
    if any(dist(tuple(map(float, m.groups())), pt) > limit for _, m, pt in changes):
        return []
    return changes


def propose(data: bytes, protected=()):
    """Return atomic rim/face moves and reasons for withheld repairs, in metres."""
    root = ET.fromstring(data)
    groups = {
        g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")
    }
    locked, clipped, hazards = _constraints(root, set(protected))
    physical = list(edges._lines(root))
    index = STRtree([line for _, line in physical])
    # The original clip applies to descendants only. Keep the new surfaces
    # outside it in the scan, including the seam with their inner halves.
    district = root.find(".//*[@id='district']")
    circle = None
    if district is not None:
        circle = next(
            (n for n in district if n.tag.rsplit("}", 1)[-1] == "circle"), None
        )
        district.attrib.pop("id")
    findings = []

    def collect(code, ids, x, y, message, *_):
        if circle is not None and clipped.intersection(ids):
            centre = float(circle.get("cx", 0)), float(circle.get("cy", 0))
            margin = float(circle.get("r")) - dist(centre, (x, y))
            if margin < 2 * edges.LIMIT:
                if (
                    margin <= edges.JOINT
                    and clipped.issuperset(ids)
                    and code != "edge.pair_geometry"
                ):
                    return
                locked.update(ids)
        findings.append(
            {
                "id": ids[0],
                "objects": ids,
                "code": code,
                "x": x,
                "y": y,
                "reason": message,
            }
        )

    stats = edges.scan(root, collect)
    pending = defaultdict(dict)
    linked = []
    review = []
    for item in findings:
        ids = item["objects"]
        xy = item["x"], item["y"]
        point = Point(xy)
        near = index.query(point, predicate="dwithin", distance=edges.LIMIT + 0.075)
        if (
            len(ids) != 2
            or locked.intersection(ids)
            or len(near) != 2
            or {physical[i][0] for i in near} != set(ids)
            or len(hazards.query(point, predicate="dwithin", distance=edges.LIMIT))
        ):
            review.append(item)
            continue
        joint = _joint(item["code"], ids, groups, xy)
        if not joint:
            review.append(item)
            continue
        moved = sorted(
            {
                key
                for key, match, pt in joint
                if dist(tuple(map(float, match.groups())), pt) > 1e-8
            }
        )
        if len(moved) > 1:
            linked.append(moved)
        for key, match, pt in joint:
            if dist(tuple(map(float, match.groups())), pt) > 1e-8:
                pending[key][match.span()] = f"{pt[0]:.8f} {pt[1]:.8f}"
    operations = []
    for key, changes in sorted(pending.items()):
        d = groups[key][0].get("d")
        for (start, end), text in sorted(changes.items(), reverse=True):
            d = d[:start] + text + d[end:]
        if d != groups[key][0].get("d"):
            for face in (0, 1):
                groups[key][face].set("d", d)
                operations.append(
                    {
                        "op": "set_attributes",
                        "object_id": key,
                        "target": [face],
                        "attributes": {"d": d},
                    }
                )
    if operations:
        # A nearby change can invalidate a second junction. Re-scan the exact
        # paired paths and reject the batch if any edited issue survives or a
        # new one appears. Documents used here are local, never the source.
        original, findings = findings, []
        edges.scan(root, collect)
        if any(f not in review for f in findings):
            return {"operations": [], "review": original, "checked": stats["lines"]}
    return {
        "operations": operations,
        "review": review,
        "checked": stats["lines"],
        "linked": linked,
    }
