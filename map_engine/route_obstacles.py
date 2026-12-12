"""Metric footprints supplementary to the ground sheets and kerb network.

Only the four solid roles exclude walking. The two positive roles describe
parts of a path, not evidence that the route is step-free or open to the public.
"""
from collections import defaultdict

from shapely import LineString, Point, shortest_line, union_all
from shapely.affinity import affine_transform

from .entrance_quality import SEAM
from .geometry import IDENTITY, compose, local_name, parse_transform, transform_point
from .surface_quality import _shape
from .zones import _linear_paths

_OVERHEAD = {"entrycanopy", "canopy", "roofmargin", "roofedge", "lowerroof",
             "schematicroofdetail", "roofdetail", "balcony", "overhead"}
_FIXTURES = {"lighting", "litter-bin", "bench", "bicycle-rack", "container", "fixture"}

# Survey relationships, not paths. Under the attached canopy the two
# landings at the wall are on different levels. Only the return end of
# the divider connects the runs. See K48 for evidence and limitations.
_RETURNS = (
    ("maxima-return-ramp-deck", "41b62e52-12ee-4018-a16f-fb15f6624cde",
     "auto-building-4425e20f-9a10-596f-b64f-b106df9a1b4f"),
)


def grade_limits(footprints, rules=_RETURNS):
    """Close the high/low seam at the wall end of a return ramp.

    Follow actual transformed footprints. Never project a boundary across
    arbitrary rail ends or mark the entire canopy as impassable.
    """
    parts = {(key, role): area for key, role, area in footprints}
    for deck_id, rail_id, wall_id in rules:
        deck = parts.get((deck_id, "ramp"))
        rail = parts.get((rail_id, "rail"))
        wall = parts.get((wall_id, "building"))
        if all(g is None for g in (deck, rail, wall)):
            continue
        if deck is None or rail is None or wall is None or not rail.intersects(deck):
            raise ValueError(f"Missing return ramp anchors: {deck_id}, {rail_id}, {wall_id}")
        if rail.intersects(wall):
            continue
        seam = shortest_line(rail, wall)
        if seam.length > 3 or deck.distance(Point(seam.coords[0])) > .15:
            raise ValueError(f"Detached return ramp: {deck_id}")
        yield seam.buffer(.04)


def _graphic(n, matrix):
    """Model the real outline in local coordinates before scaling the stroke."""
    tag = local_name(n.tag)
    if tag == "circle":
        geom = Point(float(n.get("cx", 0)), float(n.get("cy", 0))).buffer(float(n.get("r", 0)))
    elif tag in {"path", "line", "polyline"} and n.get("stroke", "none") != "none" and (
            n.get("fill") == "none" or tag != "path"):
        if n.get("vector-effect") == "non-scaling-stroke" or n.get("stroke-dasharray"):
            return None  # screen-only survey strokes and decorative posts
        width = float(n.get("stroke-width", "0").removesuffix("px"))
        if width <= 0:
            return None
        if tag == "line":
            pts = [(float(n.get("x"+s, 0)), float(n.get("y"+s, 0))) for s in ("1", "2")]
            runs = [(pts, False)]
        else:
            runs = _linear_paths("M"+n.get("points", "") if tag == "polyline" else n.get("d", ""))
        cap = {"square": "square", "round": "round"}.get(n.get("stroke-linecap"), "flat")
        geom = union_all([LineString(pts + pts[:int(closed)]).buffer(width/2, cap_style=cap)
                          for pts, closed in runs if len(pts) >= 2])
    else:
        return _shape(n, matrix)
    a, b, c, d, x, y = matrix
    return affine_transform(geom, [a, c, b, d, x, y])


def obstacles(root, registry=None):
    """Yield (object ID, role, geometry). Registry is the inner objects dict."""
    entries = registry or {}
    pieces = defaultdict(list)
    recesses, decks, arrows = [], [], []
    bins = defaultdict(list)

    def visit(n, matrix=IDENTITY, key=None, kind=None, context=None):
        tag = local_name(n.tag)
        if (tag in {"defs", "mask", "symbol", "clipPath", "pattern"} or n.get("display") == "none"
                or n.get("visibility") == "hidden" or n.get("opacity") == "0"):
            return
        matrix = compose(matrix, parse_transform(n.get("transform")))
        if n.get("data-object-id"):
            key = n.get("data-object-id")
            rec = entries.get(key, {})
            kind = n.get("data-kind") or rec.get("kind")
            source = rec.get("source")
            context = source.get("role") if isinstance(source, dict) else None
            if key.startswith("auto-building-"):
                kind = "building"
            if n.get("data-bin-count"):
                context = "binGroup"
        roles = (context, n.get("data-render-role"), n.get("data-physical-role"), n.get("data-role"))
        if ("data-entry-canopy" in n.attrib or n.get("data-physical-role") == "container-interior-decoration"
                or any((role or "").replace("-", "").replace("_", "").lower() in _OVERHEAD for role in roles)):
            return
        if "data-maxima-ramp" in n.attrib:
            arrows.append(Point(transform_point(matrix, (0, 0))))
            return
        if n.get("data-hidden-part") or n.get("data-yard-part"):
            context = n.get("data-hidden-part") or n.get("data-yard-part")
        if "data-flight-paving" in n.attrib or "data-court-stairs" in n.attrib:
            context = "staffStair"
        if "data-maxima-deck" in n.attrib:
            context = "rampDeck"

        role = None
        if context in {"coveredStair", "staffStair", "recess"} or kind in {"steps", "stairs"}:
            role = "recess" if context == "recess" else "steps"
        elif context in {"maximaRail", "rail"} or kind in {"rail", "handrail"}:
            role = "rail"
        elif kind in {"building", "wall"}:
            role = kind
        elif context == "rampDeck":
            role = "deck"
        elif kind == "ramp" and context != "maximaRamp":
            role = "ramp"
        elif kind in _FIXTURES or context == "container":
            role = "fixture"
        elif context == "binGroup" and tag in {"circle", "polygon"}:
            role = "bins"

        if key and role and tag in {"circle", "path", "rect", "polygon", "line", "polyline"}:
            # First deck/body only. Roof furniture, hatch marks and arrows
            # must not extend an exclusion or become an invented stair.
            if role in {"building", "steps", "ramp"} and (key, role) in pieces:
                return
            if role == "fixture" and n.get("data-part") not in {None, "housing", "base", "rail", "frame"}:
                return
            try:
                geom = (_shape(n, matrix) if role in {"building", "steps", "ramp", "recess", "deck"}
                        else _graphic(n, matrix))
            except ValueError:
                return
            if geom is None or geom.is_empty or geom.area <= 1e-8:
                return
            if context in {"coveredStair", "recess"}:
                recesses.append(geom)
            if role == "bins":
                bins[key].append(geom)
            elif role == "deck":
                decks.append((key, geom))
            elif role != "recess":
                pieces[key, role].append(geom)
        for child in n:
            visit(child, matrix, key, kind, context)

    visit(root)
    # Legacy patches share the deck material. Only a fitted slope arrow
    # inside a deck establishes ramp use, not the flat apron beneath a canopy.
    for point in arrows:
        # A broad older walk may also underlie the fitted deck.
        fitted = [(key, geom) for key, geom in decks if geom.contains(point)]
        if fitted:
            key, geom = min(fitted, key=lambda item: item[1].area)
            pieces[key, "ramp"].append(geom)
    for key, shapes in bins.items():
        # Ignore the paving pad, dividers and inner decoration. The old bin
        # symbols are nested closed rings on a separately labelled apron.
        rings = [s for s in shapes if any(s.contains(t) and t.area < s.area for t in shapes)]
        outer = [s for s in rings if not any(t.contains(s) and t.area > s.area for t in rings)]
        for pad in outer:
            pieces[key, "fixture"].extend(s for s in rings if pad.contains(s) and s.area < pad.area)
    # Two independent traces of the same edge have the seam allowance used
    # in the approach audit. Remove only such residual slivers at the recess.
    openings = union_all(recesses)
    for (key, role), shapes in pieces.items():
        footprint = union_all(shapes)
        if role == "building" and footprint.intersects(openings):
            footprint = footprint.difference(openings.buffer(2 * SEAM))
        if not footprint.is_empty:
            yield key, role, footprint
