"""Rebuild pedestrian corridors from the current drawing, in metres.

The 60 cm strip is the project's geometric continuity probe. A trace ends
on the approach, never in traffic. It does not assert step-free access.
"""
import itertools
from heapq import heappop, heappush
from math import dist

from shapely import (
    LineString,
    Point,
    STRtree,
    constrained_delaunay_triangles,
    get_parts,
    prepare,
    union_all,
)

from . import crossing_ports, cycle_passages, edge_quality, route_obstacles
from .surface_quality import _polygons, _sheets

RADIUS = .30
MARGIN = .01


def ground(root, registry=None, *, layers=None):
    """Topmost ground material wins. A canopy is not a walking surface."""
    if layers is None:
        masks = []
        sheets = list(_sheets(root, masks, routing=True))
    else:
        sheets, masks = layers
    tree = STRtree([s.shape for s in sheets])
    walk = []
    for i, sheet in enumerate(sheets):
        if sheet.kind != "walk":
            continue
        above = [sheets[j].shape for j in tree.query(sheet.shape, predicate="intersects")
                 if j > i and sheets[j].kind != "walk"]
        geom = sheet.shape.difference(union_all(above)) if above else sheet.shape
        if not geom.is_empty:
            walk.append((sheet.key, geom))
    features, barriers = [], []
    footprints = list(route_obstacles.obstacles(root, registry))
    barriers.extend(route_obstacles.grade_limits(footprints))
    for key, role, geom in footprints:
        if role in {"ramp", "steps"}:
            features.append((role, geom))
        else:
            barriers.append(geom)
    decks = union_all([g for role, g in features if role == "ramp"])
    for _, role, geom in footprints:
        if role == "rail" and geom.intersects(decks):
            features.append(("ramp_rail", geom))
    fixed = union_all(barriers, grid_size=.0001)
    links, masks = cycle_passages.connect(root, sheets, masks, fixed)
    kerbs = union_all(masks + [line.buffer(.075, cap_style="flat") for _, line in edge_quality._lines(root)])
    free = union_all([g for _, g in walk] + links, grid_size=.0001)
    free = free.difference(fixed.union(kerbs))
    # A verified raised flight can pass above a ground-level kerb. It
    # cannot bypass a fixture or a railing, even on the first step.
    flights = union_all([g for role, g in features if role == "steps"])
    features.extend([("barrier", fixed), ("kerb", kerbs), ("ground_kerb", kerbs.difference(flights))])
    return free, walk, features


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])


def _string_pull(start, end, gates):
    """Funnel a taut line through oriented triangle gates (left, right).

    Track the limits of the visible wedge. If a new edge shuts it, its
    opposite limit is the next bend. Restart there, strictly advancing.
    """
    path = [start]
    gates = [*gates, (end, end)]
    first = 0
    while first < len(gates):
        apex = path[-1]
        limits = [apex, apex]
        indices = [first, first]
        for i in range(first, len(gates)):
            turn = None
            for side, sign in ((0, 1), (1, -1)):
                p = gates[i][side]
                if p == apex or sign * _cross(apex, limits[side], p) > 0:
                    continue
                other = 1-side
                if sign * _cross(apex, limits[other], p) < 0:
                    turn = other
                    break
                limits[side], indices[side] = p, i
            if turn is not None:
                path.append(limits[turn])
                first = indices[turn]+1
                break
        else:
            break
    if path[-1] != end:
        path.append(end)
    return path


def _shorten(vertices, area):
    """Remove redundant turns only when the entire shortcut stays inside."""
    if len(vertices) < 3:
        return vertices
    result = [vertices[0]]
    i = 0
    while i < len(vertices)-1:
        # Exponential search followed by local refinement. A longer visible
        # chord might exist beyond a bend, but never accept an untested chord.
        low, high = i+1, min(i+2, len(vertices)-1)
        while high > low and area.covers(LineString([vertices[i], vertices[high]])):
            low, high = high, min(i + 2*(high-i), len(vertices)-1)
        while high-low > 1:
            middle = (low+high)//2
            if area.covers(LineString([vertices[i], vertices[middle]])):
                low = middle
            else:
                high = middle
        result.append(vertices[low])
        i = low
    return result


class Mesh:
    """One cache per walk component. Adjacent triangles must share an edge."""

    def __init__(self, area):
        self.area = area
        prepare(area)
        self.index = None

    def _build(self):
        triangles = get_parts(constrained_delaunay_triangles(self.area))
        self.index = STRtree(triangles)
        self.links = [[] for _ in triangles]
        self.centres = []
        seen = {}
        for i, tri in enumerate(triangles):
            self.centres.append(tri.centroid.coords[0])
            ring = list(tri.exterior.coords)
            for p, q in itertools.pairwise(ring):
                edge = tuple(sorted((p, q)))
                if edge not in seen:
                    seen[edge] = i
                    continue
                j = seen.pop(edge)
                mid = ((p[0]+q[0])/2, (p[1]+q[1])/2)
                cost = dist(self.centres[i], mid) + dist(mid, self.centres[j])
                gate = (p, q) if _cross(self.centres[i], p, q) < 0 else (q, p)
                self.links[i].append((j, gate, cost))
                self.links[j].append((i, gate[::-1], cost))

    def path(self, start, end):
        if self.area.covers(LineString([start, end])):
            return [start, end]
        if self.index is None:
            self._build()

        def locate(point):
            return min(self.index.query(Point(point), predicate="intersects"), default=None)

        source, target = locate(start), locate(end)
        if source is None or target is None:
            return []
        queue = [(0., 0., source)]
        best, prev = {source: 0.}, {}
        while queue:
            _, cost, i = heappop(queue)
            if cost > best[i]:
                continue
            if i == target:
                gates = []
                while i != source:
                    i, gate = prev[i]
                    gates.append(gate)
                gates.reverse()
                path = _string_pull(start, end, gates)
                if len(path) >= 2 and self.area.covers(LineString(path)):
                    return path
                # Conservative interior fallback for coincident corners.
                mids = [((a[0]+b[0])/2, (a[1]+b[1])/2) for a, b in gates]
                return _shorten([start, *mids, end], self.area)
            for j, gate, step in self.links[i]:
                total = cost + step
                if total < best.get(j, float("inf")):
                    best[j], prev[j] = total, (i, gate)
                    heappush(queue, (total + dist(self.centres[j], end), total, j))
        return []


def _components(free):
    # Keep a 1 cm search margin for arc chords and rounding. The final
    # sweep is always checked against the unsimplified floor.
    inner = free.buffer(-RADIUS-MARGIN, quad_segs=12)
    for piece in _polygons(inner):
        if piece.area > .01:
            yield Mesh(piece.simplify(.003))


def _local_goals(mesh, walk, origin):
    """On an island without a zebra, look for a distinct joined footway."""
    point = Point(origin)
    for key, surface in walk:
        if key.startswith("facade-paving-") or surface.area < 5 or surface.distance(point) < 2:
            continue
        for part in _polygons(surface.intersection(mesh.area)):
            if part.area >= 1:
                yield key, part.representative_point().coords[0]


def _courtyard_goals(root, sheets):
    """A reviewed door may open directly onto its named courtyard.

    Choose the interior point on the original paving, before subtracting
    obstacles. Clipping to the reachable side of a new barrier would move
    that destination and hide a broken connection. A missing or ambiguous
    reference leaves no local goal. It never creates a crossing landing.
    """
    goals = {}
    for door in root.iter():
        if "data-local-walk" not in door.attrib or not door.get("data-door-axis"):
            continue
        key, target = door.get("data-object-id"), door.get("data-local-walk")
        goals[key] = ()
        parts = [s.shape for s in sheets if s.key == target and s.kind == "walk"]
        if len(parts) == 1 and parts[0].area >= 5 and not target.startswith("facade-paving-"):
            goals[key] = ((target, parts[0].representative_point().coords[0]),)
    return goals


def _trace(mesh, free, start, goals):
    best = None
    for key, target in sorted(goals, key=lambda g: (dist(start, g[1]), g[0])):
        if best and dist(start, target) >= best[0]:
            break
        if not mesh.area.covers(Point(target)):
            continue
        points = mesh.path(start, target)
        if not points:
            continue
        line = LineString([(round(x, 5), round(y, 5)) for x, y in points])
        if line.length and (not best or line.length < best[0]) and free.covers(line.buffer(RADIUS, quad_segs=16)):
            best = (line.length, key, points)
    return best


def routes(free, walk, features, approaches, goals, courtyard_goals=None):
    """Only join a verified threshold lead to a path inside its component."""
    meshes = list(_components(free))
    prepare(free)
    output = {}
    for access in approaches:
        if access.profile == "loading":
            continue
        route = output[access.key] = {"status": "unresolved", "points": [], "via": []}
        if len(access.lead) < 2 or access.status != "ok":
            continue
        lead = LineString(access.lead).buffer(RADIUS, cap_style="flat")
        blocks = {"barrier", "ground_kerb" if access.via == "steps" else "kerb"}
        if any(lead.intersection(area).area > 1e-6 for role, area in features if role in blocks):
            continue
        start = access.lead[-1]
        mesh = next((m for m in meshes if m.area.covers(Point(start))), None)
        if mesh is None:
            continue
        result = _trace(mesh, free, start, goals.items())
        status = "crossing"
        if result is None:
            if courtyard_goals and access.key in courtyard_goals:
                # The local destination must still be a distinct point on
                # visible paving, in this very mesh and clear of all barriers.
                local = ((k, p) for k, p in courtyard_goals[access.key]
                         if dist(start, p) >= 2 and any(
                             k == key and shape.covers(Point(p)) for key, shape in walk))
            else:
                local = _local_goals(mesh, walk, start)
            result = _trace(mesh, free, start, local)
            status = "local"
        if result is None:
            continue
        _, target, points = result
        line = LineString([*access.lead[:-1], *points])
        via = {role for role, area in features
               if role in {"ramp", "steps"} and line.intersection(area).length > .10}
        if access.via in {"steps", "recess"}:
            via.add(access.via)
        route.update(status=status, target=target, via=sorted(via), length=round(line.length, 2),
                     points=[[round(x, 5), round(y, 5)] for x, y in line.coords],
                     lead_points=len(access.lead))
    return output


def _centre_turns(free, walk, features, pedestrians, landings, paths, courtyard_goals):
    """Prefer a wider arc around ramp posts. Keep the original solution
    on narrow runs and never change destination to gain clearance.
    """
    affected = [a for a in pedestrians if "ramp" in paths[a.key]["via"]]
    rails = [g for role, g in features if role == "ramp_rail"]
    if not affected or not rails:
        return
    room = free.difference(union_all(rails).buffer(.25))
    for key, other in routes(room, walk, features, affected, landings, courtyard_goals).items():
        path = paths[key]
        if ("ramp" in other["via"] and path["via"] == other["via"]
                and path["target"] == other["target"] and other["length"] <= path["length"] + 3):
            paths[key] = other


def profiles(free, walk, features, pedestrians, landings, courtyard_goals=None):
    """Compare two meshes. A flight at a doorway is part of the trip even
    if the route after that flight uses a ramp instead of further steps.
    """
    direct = routes(free, walk, features, pedestrians, landings, courtyard_goals)
    flights = union_all([g for role, g in features if role == "steps"])
    level = free.difference(flights) if not flights.is_empty else free
    bypass = (routes(level, walk, features, pedestrians, landings, courtyard_goals)
              if not flights.is_empty else direct)
    _centre_turns(level, walk, features, pedestrians, landings, bypass, courtyard_goals)
    no_steps, stairs = {}, {}
    for access in pedestrians:
        key = access.key
        alternate = bypass[key]
        lead_steps = access.via == "steps" or (
            len(access.lead) >= 2 and
            LineString(access.lead).buffer(RADIUS, cap_style="flat").intersects(flights))
        if lead_steps or "steps" in alternate["via"]:
            no_steps[key] = {"status": "unresolved", "points": [], "via": [],
                             "reason": "threshold_steps" if lead_steps else "steps_on_path"}
        else:
            no_steps[key] = alternate
        original = direct[key]
        if (original["status"] == alternate["status"] == "crossing"
                and alternate["target"] == original["target"]
                and "ramp" in alternate["via"] and "ramp" not in original["via"]
                and "steps" in original["via"]
                and LineString(original["points"][original["lead_points"]-1:]).intersects(flights)):
            stairs[key], direct[key] = original, alternate
    return direct, no_steps, stairs


def scan(root, approaches, openings, registry, emit):
    pedestrians = [a for a in approaches if a.profile != "loading"]
    landings, traces, no_steps = {}, {}, {}
    if pedestrians:
        masks = []
        sheets = list(_sheets(root, masks, routing=True))
        floor = ground(root, registry, layers=(sheets, masks))
        ports = crossing_ports.ports(root, sheets=sheets)
        landings = crossing_ports.landings(ports, floor[0])
        for port in ports:
            if port.key not in landings:
                emit("access.landing_unresolved", [port.owner], *port.point,
                     "Prie pažymėtos perėjos nepavyko patvirtinti pėsčiųjų tako. Patikrinkite dangų sandūrą.")
        traces, no_steps, stairs = profiles(*floor, pedestrians, landings, _courtyard_goals(root, sheets))
        # A continuous 2D floor cannot resolve a possible change in level
        # at a surveyed threshold. Keep the ordinary walking trace intact.
        unknown = {n.get("data-object-id") for n in root.iter()
                   if n.get("data-threshold-level") == "unknown" and n.get("data-door-axis")}
        for a in pedestrians:
            trace = traces[a.key]
            if a.key in unknown:
                no_steps[a.key] = {"status": "unresolved", "points": [], "via": [],
                                   "reason": "threshold_unknown"}
            if a.key in openings:
                if a.key in unknown:
                    openings[a.key]["threshold_level"] = "unknown"
                openings[a.key]["route"] = trace
                openings[a.key]["route_no_steps"] = no_steps[a.key]
                if a.key in stairs:
                    openings[a.key]["route_stairs"] = stairs[a.key]
            if a.status == "ok" and trace["status"] == "unresolved":
                emit("access.route_unresolved", [a.key], a.x, a.y,
                     "Nuo slenksčio nepavyko atsekti vientiso tako. Patikrinkite dangų jungtis ir kliūtis.")
    def counts(paths):
        return {
            "pedestrian_starts": len(pedestrians),
            "landings": len(landings),
            "linked": sum(r["status"] != "unresolved" for r in paths.values()),
            "to_crossing": sum(r["status"] == "crossing" for r in paths.values()),
        }

    return counts(traces), counts(no_steps), {
        k: [round(x, 5), round(y, 5)] for k, (x, y) in landings.items()}
