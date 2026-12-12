"""Shared metric edges, derived from the SVG at each draft. Never snap by proximity."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from math import isfinite
from xml.etree import ElementTree as ET

from shapely import STRtree, union_all
from shapely.geometry import LineString, Polygon

from .surface_quality import _kind
from .zones import _linear_paths

GROUND = {"walk", "lawn", "drive", "cycleway", "road", "parking"}


@dataclass
class Part:
    owner: str
    index: int
    role: str
    points: list
    closed: bool
    attribute: str

    def shape(self, points):
        return Polygon(points) if self.closed else LineString(points)

    def edges(self):
        for i in range(len(self.points) if self.closed else len(self.points)-1):
            a, b = self.points[i], self.points[(i+1) % len(self.points)]
            if a != b:
                yield min(a, b), max(a, b)

    def change(self, points):
        coords = [" ".join(format(n, ".12f").rstrip("0").rstrip(".") for n in p) for p in points]
        value = " ".join(coords) if self.attribute == "points" else "M"+" L".join(coords)+(" Z" if self.closed else "")
        return dict(op="set_attributes", object_id=self.owner, target=[self.index],
                    attributes={self.attribute: value})


def _coordinate(value):
    if (not isinstance(value, (list, tuple)) or len(value) != 2 or
            any(type(n) not in (int, float) or not isfinite(n) or abs(n) > 1e6 for n in value)):
        raise ValueError("Expected two finite map coordinates")
    return tuple(value)


def _parts(svg, registry, skipped, locked):
    """Only direct linear metric children. Leave symbol and projected geometry alone."""
    def visit(node, transformed=False):
        transformed = transformed or "transform" in node.attrib
        owner = node.get("data-object-id")
        if not owner:
            if node.tag.rsplit("}", 1)[-1] not in ("defs", "clipPath", "mask", "symbol"):
                for child in node:
                    yield from visit(child, transformed)
            return
        kind = node.get("data-kind", registry.get("objects", {}).get(owner, {}).get("kind"))
        if node.get("data-door-axis") or node.get("data-physical-role") or node.get("data-cycle-passage") or node.get("data-render-role") in (
                "surface-restoration", "projection", "shadow"):
            locked.add(owner)
        for index, child in enumerate(node):
            tag = child.tag.rsplit("}", 1)[-1]
            if tag in ("title", "desc"):
                continue
            fill = child.get("fill", "none")
            role = _kind(fill, kind, child.get("data-part"))
            if child.get("stroke") in ("#74736c", "#bcb9ae"):
                role = "kerb"
            elif "#faf4df" in (fill, child.get("stroke")):
                role = "paint"
            if role not in GROUND | {"kerb", "paint"}:
                locked.add(owner)
                continue
            attr = {"polygon": "points", "polyline": "points", "path": "d"}.get(tag)
            if transformed or not attr or "transform" in child.attrib or "clip-path" in child.attrib:
                skipped["transformed_or_other"] += 1
                locked.add(owner)
                continue
            raw = child.get(attr, "")
            try:
                paths = _linear_paths(raw if attr == "d" else "M"+raw+(" Z" if tag == "polygon" else ""))
            except ValueError:
                paths = []
            if len(paths) != 1:
                skipped["curve_or_compound"] += 1
                locked.add(owner)
                continue
            points, closed = paths[0]
            if closed and points and points[0] == points[-1]:
                points.pop()
            if len(points) < (3 if closed else 2) or (role in GROUND and not closed):
                skipped["open_or_short"] += 1
                locked.add(owner)
                continue
            yield Part(owner, index, role, points, closed, attr)
    yield from visit(ET.fromstring(svg))


class Topology:
    """Exact common segments form a graph. A point contact alone never joins two owners."""

    def __init__(self, svg, registry):
        self.locked = {key for zone in registry.get("zones", []) if zone.get("enforcement") == "required"
                       for field in ("protected_object_ids", "protected_footprint_ids") for key in zone.get(field, [])}
        self.skipped = Counter()
        self.parts = list(_parts(svg, registry, self.skipped, self.locked))
        self.owners = defaultdict(list)
        self.edges = defaultdict(list)
        self.joints = defaultdict(set)
        for i, part in enumerate(self.parts):
            self.owners[part.owner].append(i)
            if part.role == "paint":
                continue
            for edge in part.edges():
                self.edges[edge].append(i)
        self.shared = {}
        for edge, ids in self.edges.items():
            if len(set(ids)) < 2:
                continue
            if len({self.parts[i].owner for i in ids}) > 1:
                self.shared[edge] = ids
            for point in edge:
                for i in ids:
                    self.joints[i, point].update(ids)
        self.shapes = [p.shape(p.points) for p in self.parts]
        self.tree = STRtree(self.shapes)

    def report(self):
        return dict(parts=dict(Counter(p.role for p in self.parts)), shared_segments=len(self.shared),
                    linked_objects=len({self.parts[i].owner for group in self.shared.values() for i in group}),
                    skipped=dict(self.skipped), stray_walks=self.stray_walks(), groups=[
                        dict(edge=edge, owners=sorted({self.parts[i].owner for i in ids}))
                        for edge, ids in sorted(self.shared.items())])

    def stray_walks(self):
        """Only isolated linear walk slivers entirely on a vehicle surface.

        For a triangle, twice area divided by its longest side is its altitude.
        No automatic removal of lawns, corner inlays, doors or adjoining walks.
        """
        candidates = []
        for i, part in enumerate(self.parts):
            if (part.role != "walk" or len(part.points) != 3 or part.owner in self.locked
                    or len(self.owners[part.owner]) != 1):
                continue
            shape = self.shapes[i]
            if not shape.is_valid:
                continue
            length = max(LineString(edge).length for edge in part.edges())
            width = 2*shape.area/length
            if length < .6 or width > .02:
                continue
            nearby = list(map(int, self.tree.query(shape)))
            if any(j != i and self.parts[j].role in {"walk", "kerb"} and
                   self.shapes[j].is_valid and shape.intersection(self.shapes[j]).length > .05
                   for j in nearby):
                continue
            under = sorted(self.parts[j].owner for j in nearby if j < i and
                           self.parts[j].role in {"drive", "road"} and self.shapes[j].is_valid
                           and self.shapes[j].covers(shape))
            if under:
                candidates.append(dict(object_id=part.owner, width_m=width, area_m2=shape.area,
                                       bounds=shape.bounds, vehicle_surfaces=under))
        return candidates

    def expand(self, moves):
        if not isinstance(moves, list) or not 1 <= len(moves) <= 100:
            raise ValueError("Expected 1–100 shared vertex moves")
        updates = defaultdict(dict)
        for move in moves:
            if not isinstance(move, dict) or set(move) != {"object_id", "from", "to"} or not isinstance(move["object_id"], str):
                raise ValueError("Expected object_id, from and to")
            a, b = _coordinate(move["from"]), _coordinate(move["to"])
            todo = [i for i in self.owners.get(move["object_id"], ())
                    if any(self.parts[j].owner != move["object_id"] for j in self.joints.get((i, a), ()))]
            if not todo:
                raise ValueError(f"No exact shared edge at {a} for {move['object_id']}")
            if len(todo) > 1 and not all(j in self.joints[todo[0], a] for j in todo):
                raise ValueError(f"Ambiguous shared point at {a}")
            if a == b:
                continue
            while todo:
                i = todo.pop()
                if a in updates[i]:
                    if updates[i][a] != b:
                        raise ValueError("Conflicting moves at a shared vertex")
                    continue
                if self.parts[i].owner in self.locked:
                    raise ValueError(f"Protected or composite owner {self.parts[i].owner}")
                updates[i][a] = b
                todo.extend(self.joints[i, a])
        if not updates:
            return [], {}
        # A stall row and its embedded paint are one rigid unit, never stretch a single bay.
        for i in list(updates):
            part = self.parts[i]
            if part.role != "parking":
                continue
            offsets = {(round(updates[i].get(p, p)[0]-p[0], 10), round(updates[i].get(p, p)[1]-p[1], 10))
                       for p in part.points}
            if len(offsets) != 1:
                raise ValueError("Move an entire parking row or regenerate the row from its axis")
            dx, dy = offsets.pop()
            for j in self.owners[part.owner]:
                if self.parts[j].role == "parking" and j != i:
                    raise ValueError("Regenerate multi-row parking as a unit")
                if self.parts[j].role == "paint":
                    for x, y in self.parts[j].points:
                        updates[j][x, y] = (x+dx, y+dy)
        shapes, ops = {}, []
        for i in sorted(updates):
            part = self.parts[i]
            points = [updates[i].get(p, p) for p in part.points]
            shape, old = part.shape(points), self.shapes[i]
            if (not shape.is_valid or not shape.is_simple or len(set(points)) != len(set(part.points))
                    or not old.is_valid or (part.closed and shape.exterior.is_ccw != old.exterior.is_ccw)):
                raise ValueError(f"Collapsed or reversed geometry at {part.owner}")
            ops.append(part.change(points))
            shapes[i] = shape
        dirty = union_all([s.envelope for i in shapes for s in (self.shapes[i], shapes[i])]).envelope
        local = set(map(int, self.tree.query(dirty.buffer(.2))))
        for i, changed in shapes.items():
            if self.parts[i].role == "paint":
                continue
            for j in local:
                if i == j:
                    continue
                other = self.shapes[j]
                if not other.is_valid:
                    raise ValueError(f"Repair neighbour {self.parts[j].owner} first")
                if self.parts[j].role == "paint" and j not in shapes and self.shapes[i].covers(other) and not changed.covers(other):
                    raise ValueError("The change would strand an independent marking")
                if self.parts[j].role not in GROUND or self.parts[i].role not in GROUND:
                    continue
                before = self.shapes[i].intersection(other).area
                if changed.intersection(shapes.get(j, other)).area > before+1e-8:
                    raise ValueError(f"New surface overlap at {self.parts[j].owner}")
            # Refuse to detach an unmatched split edge even if neither area overlaps.
            for a, b in self.parts[i].edges():
                if a not in updates[i] and b not in updates[i]:
                    continue
                edge = LineString([a, b])
                target = LineString([updates[i].get(p, p) for p in (a, b)])
                for j in local:
                    if i == j or self.parts[j].role == "paint":
                        continue
                    old, new = self.shapes[j], shapes.get(j, self.shapes[j])
                    if self.parts[j].closed:
                        old, new = old.boundary, new.boundary
                    if edge.intersection(old).length > 1e-7 and target.intersection(new).length < 1e-7:
                        raise ValueError(f"Unmatched subdivision at {self.parts[j].owner}")
        return ops, dict(objects=sorted({self.parts[i].owner for i in shapes}), bounds=dirty.bounds,
                         neighbours=sorted({self.parts[i].owner for i in local}),
                         checked_parts=len(local), total_parts=len(self.parts))


def expand_request(svg, registry, request):
    if "operations" in request or "shared_impact" in request:
        raise ValueError("Shared moves must be reviewed separately from raw operations")
    operations, impact = Topology(svg, registry).expand(request["shared_moves"])
    return dict(request, operations=operations, shared_impact=impact)
