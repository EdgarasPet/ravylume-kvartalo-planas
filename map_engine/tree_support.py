"""Conservative support for surveyed tree points, in plan metres (x, z).

A LAZ path number identifies a historical canopy group, not a trunk. Never
snap a point to grass, infer a trunk from a polygon centroid or carry a
pattern across an unregistered copy of the ground tile.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from math import hypot, inf, isfinite
import re
from xml.etree import ElementTree as ET

from shapely import STRtree, Point, Polygon, box, union_all
from shapely.geometry.base import BaseGeometry

from .edge_quality import _lines
from .geometry import IDENTITY, compose, local_name, parse_transform
from .route_obstacles import obstacles
from .surface_quality import _polygons, _shape, _sheets
from .zones import _linear_paths

_TILE = "surveyed-turf-819a78"
_FRAME = ("x", "y", "width", "height")


@dataclass(frozen=True)
class Hit:
    kind: str
    key: int | None
    region: Polygon
    clearance: float
    gap: float


@dataclass(frozen=True)
class Support:
    district: Polygon
    lawn: BaseGeometry
    surveyed: BaseGeometry
    raw: dict[int, BaseGeometry]
    visible: dict[int, BaseGeometry]
    canopies: dict[int, BaseGeometry]

    def locate(self, x, z):
        """Only the connected patch at the original point can support art."""
        if not (isfinite(x) and isfinite(z)):
            raise ValueError("Non-finite plan coordinates")
        point = Point(x, z)
        gap = min((point.distance(g) for g in self.visible.values()), default=inf)
        keys = [k for k, g in self.canopies.items() if g.contains(point)]
        if not self.district.contains(point):
            kind = "outside"
        elif not self.lawn.contains(point):
            kind = "blocked"
        elif len(keys) > 1:
            kind = "ambiguous"
        else:
            key = keys[0] if keys else None
            support = self.canopies[key] if key else self.lawn
            region = next(p for p in _polygons(support) if p.contains(point))
            return Hit("canopy" if key else "lawn", key, region,
                       point.distance(region.boundary), gap)
        return Hit(kind, None, Polygon(), 0., gap)


def _crown(node, raw):
    """Mirror prepareTurf's 1.8 m rounded artwork, including every hole."""
    reach = 1.8

    def along(a, b):
        dx, dz = b[0]-a[0], b[1]-a[1]
        f = min(.5, reach/(hypot(dx, dz) or 1.))
        return f"{a[0]+f*dx:.4f} {a[1]+f*dz:.4f}"

    commands = []
    for vertices, closed in _linear_paths(node.get("d")):
        if len(vertices) < 4 or not closed:
            return raw
        points = []
        for i, (x, z) in enumerate(vertices):
            a, b = vertices[i-1], vertices[(i+1) % len(vertices)]
            dx, dz = (a[0]+b[0])/2-x, (a[1]+b[1])/2-z
            f = min(.48, reach*.24/(hypot(dx, dz) or 1.))
            points.append((x+f*dx, z+f*dz))
        commands.append("M"+along(points[0], points[-1]))
        for i, (x, z) in enumerate(points):
            a, b = points[i], points[(i+1) % len(points)]
            end, start = along(a, b), along(b, a)
            commands.append(f"Q{x:.4f} {z:.4f} {end}")
            if end != start:
                commands.append("L"+start)
        commands.append("Z")
    rounded = ET.Element("path", {"d": "".join(commands), "fill-rule": node.get("fill-rule", "nonzero")})
    return _shape(rounded, IDENTITY, sample_curves=True)


def _survey(root):
    clip = root.find(".//*[@id='district']")
    if (clip is None or local_name(clip.tag) != "clipPath" or len(clip) != 1
            or local_name(clip[0].tag) != "circle"
            or clip.get("transform") or clip[0].get("transform")
            or clip.get("clipPathUnits", "userSpaceOnUse") != "userSpaceOnUse"):
        raise ValueError("Expected a metric district circle")
    cx, cz, radius = (float(clip[0].get(k, 0)) for k in ("cx", "cy", "r"))
    if not all(map(isfinite, (cx, cz, radius))) or radius <= 0:
        raise ValueError("Invalid district circle")
    disk = Point(cx, cz).buffer(radius, quad_segs=256)
    tile = root.find(f".//*[@id='{_TILE}']")
    if (tile is None or local_name(tile.tag) != "pattern" or not len(tile)
            or tile.get("patternUnits") != "userSpaceOnUse"
            or "patternTransform" in tile.attrib or local_name(tile[0].tag) != "rect"
            or tile[0].get("fill") != "url(#site-finish-lawn-_23819a78)"):
        raise ValueError("Unregistered turf pattern")
    frame = [float(tile.get(k, "nan")) for k in _FRAME]
    x, z, w, h = frame
    if (not all(map(isfinite, frame)) or min(w, h) <= 0
            or tile.get("viewBox") != " ".join(str(int(n)) if n.is_integer() else str(n) for n in frame)):
        raise ValueError("Turf pattern and world coordinates do not match")
    raw, rounded = {}, {}
    for key, node in enumerate(tile[1:], 1):
        if (local_name(node.tag) != "path" or "transform" in node.attrib
                or not re.fullmatch(r"(?:\s*M[\d.,\s-]+(?:L[\d.,\s-]+)+Z\s*)+", node.get("d", ""))):
            raise ValueError(f"Unregistered canopy {key}")
        raw[key] = _shape(node, IDENTITY)
        if raw[key] is None or raw[key].is_empty:
            raise ValueError(f"Empty canopy {key}")
        rounded[key] = _crown(node, raw[key])
    return disk, box(x, z, x+w, z+h), raw, rounded


def _ground(root, tile):
    # Tag a private copy per paint operation. The same owner can contain
    # several fills, and a plain lawn drawn later hides the LAZ texture.
    def mark(n, matrix=IDENTITY):
        if local_name(n.tag) in {"defs", "mask", "symbol", "clipPath", "pattern"}:
            return
        matrix = compose(matrix, parse_transform(n.get("transform")))
        if local_name(n.tag) == "path" and n.get("fill") == f"url(#{_TILE})":
            if matrix == IDENTITY and re.fullmatch(r"[MLZ\d.\s,-]+", n.get("d", "")):
                shape = _shape(n, matrix)
                if shape is not None and tile.covers(shape):
                    n.set("data-object-id", _TILE)
        for child in n:
            mark(child, matrix)

    ground = deepcopy(root)
    mark(ground)
    masks = []
    sheets = list(_sheets(ground, masks, routing=True))
    tree = STRtree([s.shape for s in sheets])
    surveyed, plain = [], []
    for i, s in enumerate(sheets):
        if s.kind != "lawn":
            continue
        backed = s.key == _TILE
        above = [sheets[j].shape for j in tree.query(s.shape, predicate="intersects")
                 if j > i and (sheets[j].kind != "lawn" or (sheets[j].key == _TILE) != backed)]
        (surveyed if backed else plain).append(s.shape.difference(union_all(above)))
    return surveyed, plain, masks


def _cuts(intersections):
    result = {}
    for key, shape in intersections:
        cut = union_all(list(_polygons(shape)))
        if not cut.is_empty:
            result[key] = cut
    return result


def build(root, barriers=(), registry=None):
    """Use the source SVG, optional new ground footprints and registry objects.

    visible is the rounded viewer cut. canopies additionally requires the
    historical footprint. Keys use the viewer's one-based tile path numbers.
    """
    if isinstance(root, ET.ElementTree):
        root = root.getroot()
    disk, tile, raw, rounded = _survey(root)
    surveyed, plain, masks = _ground(root, tile)
    for barrier in barriers:
        if (not isinstance(barrier, BaseGeometry) or barrier.geom_type not in {"Polygon", "MultiPolygon"}
                or not barrier.is_valid or barrier.is_empty):
            raise ValueError("Expected a valid survey footprint")
        masks.append(barrier)
    masks.extend(line.buffer(.075, cap_style="flat") for _, line in _lines(root))
    masks.extend(g for _, _, g in obstacles(root, registry))
    clear = disk.difference(union_all(masks))
    # The order of cascaded unions can change when a distant lawn is
    # added. Reconcile only the lawn edges at 10 nm so microscopic cracks
    # cannot truncate a crown. Apply actual barriers at full precision.
    lawn = union_all(surveyed + plain, grid_size=1e-8).intersection(clear)
    backed = union_all(surveyed, grid_size=1e-8).intersection(clear)
    visible = _cuts((k, g.intersection(backed)) for k, g in rounded.items())
    supported = _cuts((k, g.intersection(raw[k])) for k, g in visible.items())
    return Support(disk, lawn, backed, raw, visible, supported)
