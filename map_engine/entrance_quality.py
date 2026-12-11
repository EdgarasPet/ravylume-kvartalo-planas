"""Local continuity at mapped openings. Metres are review probes, not code limits.

The axis audit owns malformed symbols and wall mounting. This check uses the
same metric axis to test actual ground on the exterior side, without inferring
new openings, step heights or the accessibility of an entire route.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from math import hypot, isfinite

from shapely import LineString, Point, Polygon, STRtree, get_coordinates, union_all
from shapely.ops import nearest_points

from .geometry import IDENTITY, compose, local_name, parse_transform, transform_point
from .surface_quality import Sheet, _shape, _sheets


SEAM = .012  # same tolerance as the jamb-to-wall audit
WALK_DEPTH = 1.15
GATE_DEPTH = 3.5
CLEAR_FRACTION = .85  # omit the jambs at either edge
SLIDING_HALF_FRAME = .10  # drawOpenings centres a 0.20 m frame on the axis


@dataclass(frozen=True)
class Approach:
    key: str
    profile: str
    status: str
    x: float
    y: float
    surfaces: tuple[str, ...]
    detail: str
    reversed_arrows: bool = False


def _visible_support(strip, sheets, tree, allowed):
    """Take the top surface of every part of the strip, in SVG paint order."""
    remaining = strip
    support, keys = [], []
    for i in sorted(tree.query(strip, predicate="intersects"), reverse=True):
        sheet = sheets[i]
        part = remaining.intersection(sheet.shape)
        if part.area <= 1e-8:
            continue
        keys.append(sheet.key)
        if sheet.kind in allowed:
            support.append(part)
        remaining = remaining.difference(part)
        if remaining.is_empty:
            break
    # Buffer only the small clipped polygons, never the whole district.
    missing = strip.difference(union_all(support).buffer(SEAM))
    return missing, keys


def _world(node, parents):
    value = IDENTITY
    while node is not None:
        value = compose(parse_transform(node.get("transform")), value)
        node = parents.get(node)
    return value


def _yard_parts(root, parents, roles):
    for node in root.iter():
        part = node.get("data-yard-part")
        if part not in roles:
            continue
        parent, key = node, None
        while parent is not None:
            if (parent.get("display") == "none" or parent.get("visibility") == "hidden"
                    or parent.get("opacity") == "0" or local_name(parent.tag) in {"defs", "mask", "symbol"}):
                key = None
                break
            key = key or parent.get("data-object-id")
            parent = parents.get(parent)
        if not key:
            continue
        try:
            shape = _shape(node, _world(node, parents))
        except ValueError:
            continue
        if shape is not None and shape.area > 1e-8:
            yield Sheet(key, part, shape)


def scan_rails(root, emit):
    """Pair adjacent guard and stair rails only at a recognised deck seam."""
    parents = {child: parent for parent in root.iter() for child in parent}
    parts = list(_yard_parts(root, parents, {"staffLanding", "staffStair", "rail"}))
    rails = [p for p in parts if p.kind == "rail"]
    counts = dict(rails=len(rails), joints=0, joined=0)
    for stairs in (p.shape for p in parts if p.kind == "staffStair"):
        for landing in (p.shape for p in parts if p.kind == "staffLanding"):
            seam = stairs.boundary.intersection(landing.boundary.buffer(SEAM))
            if seam.length < .20:
                continue
            near = [r for r in rails if r.shape.distance(seam) < .10]
            # Classify by actual support, independent of names or orientation.
            runs = [r for r in near if r.shape.intersection(stairs).area > .70 * r.shape.area]
            guards = [r for r in near if r.shape.intersection(landing).area > .70 * r.shape.area]
            for run in runs:
                matches = [g for g in guards if g is not run and g.shape.distance(run.shape) < .10]
                if len(matches) != 1:
                    continue
                guard = matches[0]
                a, b = run.shape, guard.shape
                counts["joints"] += 1
                # Either member may continue past the other. Require a face
                # contact across the narrower member, with 1 mm CAD tolerance.
                width = min(p.minimum_rotated_rectangle.minimum_clearance for p in (a, b))
                contact = a.boundary.intersection(b.boundary.buffer(.001))
                if contact.length >= .85 * width:
                    counts["joined"] += 1
                    continue
                p, q = nearest_points(a, b)
                emit("access.rail_joint", [run.key, guard.key], (p.x+q.x)/2, (p.y+q.y)/2,
                     "Laiptų ir aikštelės turėklai nesusijungia visu profilio pločiu.")
    return counts


def inspect_approaches(root):
    groups = {g.get("data-object-id"): g for g in root.iter() if g.get("data-object-id")}
    doors = [g for g in groups.values() if g.get("data-door-axis") is not None]
    if not doors:
        return []
    parents = {child: parent for parent in root.iter() for child in parent}
    sheets = list(_sheets(root, []))
    tree = STRtree([sheet.shape for sheet in sheets])
    # The yard deck is elevated. Ground below cannot fill a broken landing.
    decks = list(_yard_parts(root, parents, {"staffLanding", "staffStair"}))

    def inspect(door):
        key = door.get("data-object-id")
        profile = door.get("data-door-profile", "")
        x = y = 0.
        ids = []
        reversed_arrows = False

        def result(status, text):
            return Approach(key, profile, status, x, y, tuple(dict.fromkeys(ids)), text, reversed_arrows)

        try:
            x1, y1, x2, y2 = map(float, door.get("data-door-axis").split())
            m = _world(door, parents)
            ax, ay = transform_point(m, (x1, y1))
            bx, by = transform_point(m, (x2, y2))
        except ValueError:
            return result("unsupported", "Nepavyko nustatyti angos ašies.")
        x, y = ax/2+bx/2, ay/2+by/2
        width = hypot(bx-ax, by-ay)
        if not width or not isfinite(width) or profile not in {"plain", "sliding", "covered", "loading"}:
            return result("unsupported", "Nepavyko nustatyti angos tipo arba pločio.")
        covered = profile == "covered"
        host = groups.get(door.get("data-host-building"))
        if covered:
            link = next((p.get("data-opening") for p in door.iter() if p.get("data-opening")), None)
            host = next((p for p in groups[link].iter() if p.get("data-hidden-part")
                         in {"recess", "coveredStair"}), None) if link in groups else None
        outline = next((p for p in host if local_name(p.tag) == "path"), None) if host is not None else None
        try:
            wall = _shape(outline, _world(outline, parents)) if outline is not None else None
        except ValueError:
            wall = None
        if wall is None:
            return result("unsupported", "Nėra tinkamo sienos ar įdubos kontūro.")

        ux, uy = (bx-ax)/width, (by-ay)/width
        side = 1

        def at(depth, offset=0.):
            return x + ux*offset - uy*depth*side, y + uy*offset + ux*depth*side

        inside = [wall.contains(Point(at(d))) for d in (.05, -.05)]
        if inside[0] == inside[1]:
            if not sheets:
                return result("unsupported", "Brėžinyje nėra atpažintų dangų.")
            return result("ambiguous", "Nepavyko vienareikšmiškai nustatyti išorinės angos pusės.")
        # A recess is the accessible area, while a building is the obstacle.
        side = 1 if inside[0] == covered else -1
        start = 0.
        if profile == "sliding":
            # The sign of a local normal flips under a reflected transform.
            local = door.get("data-door-arrow-side", "1")
            determinant = m[0]*m[3] - m[1]*m[2]
            if not determinant or not isfinite(determinant):
                return result("unsupported", "Negalima nustatyti slankiųjų durų staktos storio.")
            # Normal spacing scales by area scale / tangent scale under skew.
            tangent_scale = width / hypot(x2-x1, y2-y1)
            start = SLIDING_HALF_FRAME * abs(determinant) / tangent_scale
            if local in {"1", "-1"} and determinant:
                reversed_arrows = int(local) * (1 if determinant > 0 else -1) != side
        if not sheets:
            return result("unsupported", "Brėžinyje nėra atpažintų dangų.")
        half = width * CLEAR_FRACTION / 2

        def band(start, end):
            return Polygon([at(start, -half), at(start, half), at(end, half), at(end, -half)])

        if covered:
            # Only the connected recess directly at this threshold counts.
            ray = LineString([at(0), at(wall.length)])
            section = ray.intersection(wall)
            if section.geom_type != "LineString" or section.is_empty:
                return result("ambiguous", "Neaiški įėjimo įdubos išorinė riba.")
            start = section.length
            ids.append(link)
            if band(0, start).difference(wall.buffer(SEAM)).area > 1e-6:
                return result("gap", "Įėjimo įduboje susiaurėja praėjimas.")
        depth = GATE_DEPTH if profile == "loading" else WALK_DEPTH
        raised = any(n.get("data-yard-part") == "threshold" for n in door.iter())
        if raised:
            run = band(0, GATE_DEPTH)
            parts = [d for d in decks if d.shape.intersection(run).area > 1e-8]
            ids.extend(p.key for p in parts)
            if {p.kind for p in parts} != {"staffLanding", "staffStair"}:
                return result("gap", "Prie tarnybinių durų trūksta laiptų arba aikštelės.")
            axis = LineString([at(0), at(GATE_DEPTH)])
            for kind in ("staffLanding", "staffStair"):
                deck = union_all([p.shape for p in parts if p.kind == kind])
                section = deck.intersection(axis)
                if section.is_empty or section.length <= SEAM:
                    return result("gap", "Laiptų arba aikštelės vidurys nesiekia durų ašies.")
                end = max(axis.project(Point(p)) for p in get_coordinates(section))
                if end <= start or band(start, end).difference(deck.buffer(SEAM)).area > 1e-6:
                    return result("gap", "Tarp slenksčio, aikštelės ir laiptų nutrūksta praėjimas.")
                start = end
            depth = .4
        # Two measured edges can each be off by one SEAM at a join.
        strip = band(start + SEAM, start+depth)
        allowed = {"drive", "road"} if profile == "loading" else {"walk"}
        missing, visible = _visible_support(strip, sheets, tree, allowed)
        ids.extend(visible)
        if missing.area > 1e-6:
            if not visible:
                return result("unsupported", "Prie angos nėra atpažintos dangos.")
            if profile == "loading":
                return result("gap", "Vartų prieigoje nutrūksta įvažos danga.")
            return result("gap", "Ties įėjimu nutrūksta pėsčiųjų danga.")
        if raised:
            return result("ok", "Aikštelė, laiptai ir takas sujungti.")
        if profile == "loading":
            return result("ok", "Įvažos danga siekia vartus.")
        if covered:
            return result("ok", "Takas susijungia su įėjimo įduba.")
        return result("ok", "Tako danga siekia slenkstį.")

    return [inspect(g) for g in doors]


def scan(root, emit, records=None):
    items = inspect_approaches(root)
    if records is not None:
        records.extend(items)
    counts = Counter(item.status for item in items)
    for item in items:
        if item.reversed_arrows:
            emit("access.arrow_side", [item.key], item.x, item.y,
                 "Slankiųjų durų rodyklės nukreiptos į pastato vidų.")
        if item.status in {"gap", "ambiguous"}:
            emit("access.approach_" + item.status, [item.key, *item.surfaces],
                 item.x, item.y, item.detail)
    return {"axes": len(items), "checked": counts["ok"]+counts["gap"], "connected": counts["ok"],
            "gaps": counts["gap"], "ambiguous": counts["ambiguous"], "unsupported": counts["unsupported"]}
