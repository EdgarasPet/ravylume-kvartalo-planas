"""West approach, measured axes and design offsets. Inputs in map metres."""

from __future__ import annotations

import copy
import math
import xml.etree.ElementTree as ET

import numpy as np
from shapely import LineString, Point, Polygon, box, get_parts, line_merge, union_all
from shapely.ops import substring

from .cycle_corridor import glyph
from .surface_quality import IDENTITY, _shape

ET.register_namespace("", "http://www.w3.org/2000/svg")
WEST = "k58-centre-west-lawn"
PROMENADE = "3453c0fe-c9e8-46e5-bf61-d45e75abd9e8"
LAWN = "url(#site-finish-lawn-_23819a78)"
ROAD = "url(#site-finish-pavement-_2362717a)"
BIKE = "url(#site-finish-pavement-_23df846c)"
WALK = "url(#walkway-bond)"
PAINT = "#faf4df"
CROSS = (-39.61423, 243.5942)
SOURCE = (
    "Klaipėdos GIS, 2024 ortofoto ir 2026 m. dangų sluoksnis. "
    "K62. Kampų spinduliai, trinkelių ribos ir ženklinimas projektiniai."
)


def _path(c):
    return "M" + " L".join(f"{x:.5f} {y:.5f}" for x, y in c)


def _pieces(shape, kind):
    for p in get_parts(shape):
        if p.geom_type == kind and not p.is_empty:
            yield p
        elif p.geom_type in ("GeometryCollection", "MultiLineString", "MultiPolygon"):
            yield from _pieces(p, kind)


def _area(g, shape, colour, **meta):
    for p in _pieces(shape, "Polygon"):
        if p.area < 0.00004:
            continue
        d = " ".join(_path(r.coords[:-1]) + " Z" for r in (p.exterior, *p.interiors))
        ET.SubElement(
            g,
            "path",
            {"d": d, "fill": colour, "stroke": "none", "fill-rule": "evenodd", **meta},
        )


def _group(key, name, kind, note):
    return ET.Element(
        "g",
        {
            "data-object-id": key,
            "data-name": name,
            "data-kind": kind,
            "data-source-status": "proposal",
            "data-source": note + " " + SOURCE,
        },
    )


def _fillet(points, radius):
    """Tangent circular arc at each bend. Clamp both setbacks together."""
    pts = np.array(points, float)
    radii = [radius] * (len(pts) - 2) if np.isscalar(radius) else radius
    if len(radii) != len(pts) - 2:
        raise ValueError("One radius per interior point")
    output = [pts[0]]
    for a, b, c, r in zip(pts, pts[1:], pts[2:], radii):
        u, v = b - a, c - b
        first, second = map(np.linalg.norm, (u, v))
        if min(first, second) == 0:
            raise ValueError("Repeated alignment vertex")
        u, v = u / first, v / second
        angle = math.atan2(u[0] * v[1] - u[1] * v[0], u @ v)
        if abs(angle) < 1e-6 or not r:
            output.append(b)
            continue
        t = math.tan(abs(angle) / 2)
        d = min(r * t, 0.494 * min(first, second))
        n = np.array([-u[1], u[0]]) * math.copysign(d / t, angle)
        start = b - d * u + n
        for theta in np.linspace(0, angle, max(3, math.ceil(abs(angle) * 30) + 1)):
            co, si = math.cos(theta), math.sin(theta)
            output.append(start - n * co - np.array([-n[1], n[0]]) * si)
    return LineString(output + [pts[-1]])


def _strip(axis, width):
    return axis.buffer(width / 2, cap_style="flat", quad_segs=24)


def _curb(group, edge, area):
    for line in _pieces(line_merge(edge.intersection(area)), "LineString"):
        if line.length < 0.12:
            continue
        attrs = {
            "d": _path(line.simplify(0.0008).coords),
            "fill": "none",
            "stroke-linecap": "butt",
            "stroke-linejoin": "round",
        }
        ET.SubElement(
            group, "path", {**attrs, "stroke": "#74736c", "stroke-width": ".15"}
        )
        ET.SubElement(
            group,
            "path",
            {
                **attrs,
                "stroke": "#bcb9ae",
                "stroke-width": ".134",
                "stroke-dasharray": ".982 .018",
            },
        )


def _dashes(g, axis, length, pitch, width, margin=0.4):
    count = 1 + math.floor((axis.length - 2 * margin - length) / pitch)
    for i in range(count):
        d = (axis.length - length - (count - 1) * pitch) / 2 + i * pitch
        _area(g, _strip(substring(axis, d, d + length), width), PAINT)


def _crossing(g, a, b, span, count, block=0.5, spacing=1.0):
    """Two rows of complete squares on the same station grid."""
    a, b = np.array(a), np.array(b)
    u = (b - a) / np.linalg.norm(b - a)
    v = np.array([-u[1], u[0]])
    for side in (-1, 1):
        for i in range(count):
            mid = (
                (a + b) / 2
                + u * (i - (count - 1) * 0.5) * spacing
                + side * v * (span + block) / 2
            )
            _area(
                g,
                Polygon(
                    [
                        mid + (u * i + v * j) * block / 2
                        for i, j in [(-1, -1), (-1, 1), (1, 1), (1, -1)]
                    ]
                ),
                PAINT,
            )


def _extent():
    # Keep the old 100 m survey circle and expand the view only to the west.
    upper = _fillet(
        [(52.87912846, 118.07452327), (-106, 118.07452327), (-106, 274), (-30, 274)],
        [17, 35],
    )
    return Polygon([*upper.coords, (-10, 274), (40, 198)])


def _axes():
    # 248593. Clip off both caps only *after* offsetting the centreline.
    park = _fillet(
        [
            (-86, 106),
            (-96.24, 154.6),
            (-90.98, 161.90),
            (-77.23, 173.62),
            (-44.55, 221.95),
            (-46.12, 225.18),
            (-48.9, 228.18),
        ],
        [12, 16, 19, 4.4, 4],
    )
    # The crossing and the 338619 landing share a tangent with the old gate.
    turn = _fillet([(-47.63, 226.97), (-52.54, 231.84), CROSS], 3.05)
    south = LineString([(-39.7165, 250.833), (-72, 288.1825)])
    return park, turn, south


def _along(a, b, z):
    return (a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]), z)


def layout(root):
    """Derive K62 from the pre-extension survey, without mutating its XML."""
    if root.find('.//*[@data-object-id="k62-west-lawn"]') is not None:
        raise ValueError("This sector is already extended")
    objects = {
        e.get("data-object-id"): e for e in root.iter() if e.get("data-object-id")
    }
    island = _shape(objects[WEST][0], IDENTITY)
    apron = _shape(objects[PROMENADE][-1], IDENTITY)
    district = next(e[0] for e in root.iter() if e.get("id") == "district")
    center = Point(float(district.get("cx")), float(district.get("cy")))
    disk = center.buffer(float(district.get("r")), quad_segs=512)
    extent = _extent()
    # Subpixel bleed below the original SVG clip. The existing surfaces own
    # their full outlines. In particular no new mask clips the cycle crossing.
    extension = extent.difference(disk.buffer(-0.009))
    covered = extension.union(island)
    left = (-44.333, 225.565)
    right = (-31.132, 202.29)
    top_l = _along(left, (-40.838, 183.188), 102)
    top_r = _along(right, (-27.664, 158.804), 102)
    avenue = Polygon([top_l, top_r, right, left])
    west = LineString([top_l, left])
    east = LineString([top_r, right])
    # LM1795 with one fillet at the tie-in and a flared outer approach.
    branch = LineString([(-120, 179.75), (-91.1, 197.3), (-46.942, 224.052)])
    outer = _fillet(
        [
            (-120, 186.7),
            (-92, 203.08),
            (-57.8, 223.46),
            (-53.2, 225.92),
            (-46.70, 230.70),
            (-51.9, 236.7),
            (-76.7, 253.0),
            (-105, 282),
        ],
        [30, 18, 8, 2.1, 6, 24],
    )
    lower = LineString([(-42.90618, 246.79876), (-90, 295.46)])
    road = Polygon(
        [
            *branch.coords,
            (-44.333, 225.565),
            (-37, 232),
            (-42.90618, 246.79876),
            (-90, 295.46),
            (-105, 282),
            *reversed(list(outer.coords)[:-1]),
        ]
    )
    road = road.intersection(covered).difference(island)
    avenue = avenue.intersection(extension).difference(island).difference(road)
    # Two registered recesses, 404298/9. Round the returns to the promenade.
    pockets = []
    for lo, hi in [(187.78, 193.33), (198.72, 204.67)]:
        near, far = [np.array(_along(top_l, left, z)) for z in (lo, hi)]
        normal = np.array([-1, -0.08248])
        pockets.append(
            Polygon(
                [
                    near - normal * 0.25,
                    near + normal * 3.23,
                    far + normal * 3.23,
                    far - normal * 0.25,
                ]
            )
            .buffer(-0.28)
            .buffer(0.28)
        )
    park, turn, south = _axes()
    # The cycle track may enter the paver band at the turn. Share this
    # boundary with the apron rather than narrowing the strip at the gate.
    north_ground = covered.difference(union_all([road, avenue]))
    park_track = _strip(park, 2.50)
    landing = _strip(turn, 2.50)
    rear = _strip(south, 2.50)
    apron_tip = apron.intersection(park_track).intersection(box(-49, 215, -41, 225.55))
    north_ground = north_ground.union(apron_tip)
    apron = apron.difference(apron_tip)
    tracks = union_all([park_track, landing, rear]).intersection(north_ground)
    # Keep a paved shoulder at the shared entrance and a clear side footway
    # on both streets. The 338619 landing takes the whole turn at the corner.
    plaza = Polygon(
        [(-46.7, 215.4), (-42.8, 215.4), (-43.8, 226), (-47.5, 224.8), (-48.2, 220.3)]
    )
    western = union_all(
        [
            _strip(outer, 4.0),
            _strip(branch, 3.8),
            Polygon([(-72, 249.6), (-51.6, 227.4), (-46.8, 231), (-54, 239.7)]),
            _strip(park, 2.8),
            _strip(landing_axis(turn), 3.0),
            _strip(lower, 8.52),
            _strip(south, 5.38),
            plaza,
            *pockets,
        ]
    )
    western = western.buffer(0.8, quad_segs=20).buffer(-0.8, quad_segs=20)
    walk = western.intersection(north_ground).difference(tracks)
    lawn = north_ground.difference(walk).difference(tracks)
    tracks, walk, lawn = (
        union_all(list(_pieces(s, "Polygon"))) for s in (tracks, walk, lawn)
    )
    return {
        "lawn": lawn,
        "walk": walk,
        "road": road,
        "tracks": tracks,
        "apron": apron,
        "avenue": avenue,
        "island": island,
        "west": west,
        "east": east,
        "park": park,
        "turn": turn,
        "south": south,
        "extent": extent,
        "outer": outer,
        "branch": branch,
        "lower": lower,
        "objects": objects,
        "apron_tip": apron_tip,
        "disk": disk,
        "pockets": pockets,
        "extension": extension,
    }


def landing_axis(turn):
    return substring(turn, 0, 8.5)


def _trim(g, axis, limits, exclusions):
    _curb(g, axis.difference(exclusions), limits)


def _avenue(g, shape, front, west, east):
    # Lighter side strips on the same modular bond, centre in warm stone.
    frame = union_all(
        [_strip(west, 3.6), _strip(east, 3.6), front.buffer(1.8, quad_segs=36)]
    )
    _area(g, shape.difference(frame), "url(#court-bond)")
    _area(g, shape.intersection(frame), WALK)


def request(root, planting=None):
    """Build a CLI draft payload. No source or registry writes."""
    data = layout(root)
    groups = []
    ops = []

    def add(suffix, name, kind, note):
        g = _group("k62-west-" + suffix, name, kind, note)
        groups.append(g)
        return g

    def output(g, replace=False, internal=False):
        op = {
            "op": "replace_object" if replace else "add_object",
            "object_id": g.get("data-object-id"),
            "xml": ET.tostring(g, encoding="unicode"),
        }
        if not (replace or internal):
            op["before"] = "svg:map-drawing"
        ops.append(op)

    (
        lawn,
        walk,
        road,
        tracks,
        apron,
        avenue,
        island,
        west,
        east,
        park,
        turn,
        south,
        extent,
        outer,
        branch,
        lower,
    ) = (
        data[k]
        for k in (
            "lawn",
            "walk",
            "road",
            "tracks",
            "apron",
            "avenue",
            "island",
            "west",
            "east",
            "park",
            "turn",
            "south",
            "extent",
            "outer",
            "branch",
            "lower",
        )
    )
    note = "248593 · 2,50 m tarp lygiagrečių kraštų, taikant kvartalo profilį."
    # K16 restored the dark patch over both halves of an obsolete seam.
    # Retain exactly the asphalt half and all surveyed paint, freeing the apron.
    seam = copy.deepcopy(data["objects"]["f-west-mouth-source-restoration-20261209"])
    seam[0].set("d", seam[1].get("d"))
    seam.set(
        "data-source",
        seam.get("data-source") + " K62. Atkūrimas apribotas asfalto puse iki alėjos.",
    )
    output(seam, True)
    # Back the antialiased edge of the previous circular viewport. This is a
    # sublayer for raster blending only, never another routable ground sheet.
    backing = add(
        "join",
        "Seno ir naujo kadro sandūros fonas",
        "rendering",
        "Užpildo tik plonytį kraštą po kirpimo linija.",
    )
    rim = data["disk"].boundary.intersection(extent.buffer(-0.4))
    for line in _pieces(rim, "LineString"):
        ET.SubElement(
            backing,
            "path",
            {
                "d": _path(line.coords),
                "fill": "none",
                "stroke": "#86927c",
                "stroke-width": ".78",
            },
        )
    orig = _group(
        WEST,
        "Vakarinė veja prie trinkelių kišenių",
        "lawn",
        "404291. Esama veja iki prieigų.",
    )
    _area(orig, lawn.intersection(island), LAWN)
    output(orig, True)
    turf = add(
        "lawn",
        "Vasaros estrados prieigos · želdynai",
        "lawn",
        "404291, 404292, 404205, 404295.",
    )
    _area(turf, lawn.difference(island), LAWN)
    street = add(
        "streets",
        "Liepojos g. ir įvaža į P. Lideikio g. 2",
        "road",
        "472846 ir LM1795 / 248649.",
    )
    _area(street, road, ROAD)

    old = _group(
        "k62-west-entrance",
        "Vasaros estrados alėja · prieiga nuo Liepojos gatvės",
        "walkway",
        "445016. Išsaugotas esamas alėjos kontūras. Trinkelių danga yra pasiūlymas.",
    )
    top = add(
        "avenue",
        "Vasaros estrados alėja · šiaurinis tęsinys",
        "walkway",
        "445016. Pagal seną kontūrą pratęsta alėja su siūloma trinkelių danga.",
    )
    front = apron.exterior.intersection(box(-40, 202.289, -23.729, 207))
    _avenue(old, apron, front, west, east)
    _avenue(top, avenue, front, west, east)
    output(old, internal=True)
    paving = add(
        "paving",
        "Trinkelių šaligatviai ir nulipimai",
        "walkway",
        "338619, 404298, 404299. Projektinės atšakos ir kišenių užapvalinimas.",
    )
    _area(paving, walk, WALK)
    cycle = add(
        "cycle", "Dviračių takas į mišką ir tąsa palei Liepojos g.", "cycleway", note
    )
    # Use the same axis before and after the district clip. Only the small
    # entrance tip crosses the old lawn edge onto the former asphalt.
    _area(cycle, tracks.difference(data["island"].union(data["apron_tip"])), BIKE)
    threshold = _group(
        "k62-west-flush-gates",
        "Vienodo pločio perėjimas pro seną ribą",
        "cycleway",
        note,
    )
    _area(threshold, tracks.intersection(data["island"].union(data["apron_tip"])), BIKE)
    # End points 404330 are on the survey circle, but the original path was
    # cut along a chord. Bridge the circular segment with the same material.
    handoff = LineString([(-41.53806, 251.01869), (-40.51874, 253.68007)])
    joint = _strip(handoff, 0.28).intersection(_strip(south, 2.50))
    _area(threshold, joint.intersection(data["disk"]), BIKE)
    output(threshold, internal=True)
    kerb = add(
        "edges",
        "Liepojos ir prieigų ištisiniai bortai",
        "kerb",
        "0,15 m bortai nutraukti ties nuleistomis pervažomis.",
    )
    inside = _group(
        "k62-west-inner-edges", "Estrados prieigos šonai", "kerb", "445016 ir 404205."
    )
    disk = data["disk"]
    void = tracks.buffer(0.014)
    for line in (east, west):
        _curb(kerb, line, extent.difference(disk))
        _curb(inside, line, disk.intersection(box(-80, 110, 30, 215.4)))
    for line in (outer, branch, LineString([(-42.847, 246.781), lower.coords[-1]])):
        _trim(kerb, line, extent, void)
    _curb(kerb, walk.boundary, extent.buffer(-0.1).intersection(lawn.buffer(0.0001)))
    for axis in (park, turn, south):
        for side in (-1, 1):
            line = axis.offset_curve(1.265 * side, quad_segs=25)
            domain = extent.intersection(tracks.buffer(0.021)).difference(road)
            _curb(kerb, line, domain.difference(disk))
            _curb(inside, line, domain.intersection(disk))
    # Follow the full survey boundary between the pavers and carriageway.
    mouth = LineString([(-22.276, 207.302), (-28.787, 214.075), (-40.396, 224.922)])
    _curb(inside, mouth, disk)
    # Trim inherited return at the cycle gate. Keep the rest of the curve.
    key = "9a4323fa-6c5d-4d1a-9335-e5352f3bc4c9"
    lip = copy.deepcopy(data["objects"][key])
    old_apron = _shape(data["objects"][PROMENADE][-1], IDENTITY)
    # Only the street-facing arc, never the landward edge of the old polygon.
    arc = LineString(
        [p for p in list(old_apron.exterior.coords)[1:] if p[1] >= 224.921]
        + [p for p in list(island.exterior.coords)[1:] if p[1] >= 224.05]
    )
    entering = arc.intersection(_strip(park, 2.53))
    stop = min(
        arc.project(Point(p))
        for piece in _pieces(entering, "LineString")
        for p in piece.coords
    )
    trimmed = substring(arc, 0, stop)
    for path in lip:
        path.set("d", _path(trimmed.coords))
    output(lip, True)
    for i, pocket in enumerate(data["pockets"], 1):
        cx, cz = pocket.centroid.coords[0]
        bench = add(
            "seat-" + str(i),
            "Poilsio kišenė prie alėjos · " + str(i),
            "bench",
            "404299 ir 404298. Suolas iš esamo stotelės rinkinio. Vieta apytikslė.",
        )
        seat = copy.deepcopy(data["objects"]["k48-liepojos-bench"][0])
        seat.set(
            "transform", f"translate({cx - 1.10:.4f} {cz + 0.81:.4f}) rotate(-85.287)"
        )
        bench.append(seat)
    marks = add("markings", "Pervažų kvadratai ir ašinės linijos", "road-marking", note)
    _dashes(marks, substring(park, 12, park.length - 5), 0.8, 4.0, 0.1)
    _dashes(marks, substring(south, 2.1, 28.6), 0.8, 4, 0.1)
    for axis, station, side in (
        (park, park.length - 10, 1),
        (park, park.length - 14, -1),
        (south, 6, 1),
        (south, 10, -1),
    ):
        bike = glyph(axis, station, side).simplify(0.002)
        if not tracks.contains(bike):
            raise ValueError("Bicycle symbol lies outside its track")
        _area(marks, bike, PAINT)
    _crossing(marks, (-45.93, 224.82), (-49.40, 228.73), 2.5, 4, 0.45, 0.9)
    # Continue the double line and lane dividers on Liepojos only.
    axes = [
        LineString([(-50.5, 245.5), (-82.5, 278.55)]),
        LineString([(-52.83, 243.24), (-84.83, 276.29)]),
        LineString([(-48.17, 247.76), (-80.17, 280.81)]),
    ]
    for side in (-1, 1):
        _area(
            marks,
            _strip(axes[0].offset_curve(0.12 * side), 0.105).intersection(road),
            PAINT,
        )
    for axis in axes[1:]:
        _dashes(marks, axis.intersection(road), 1.85, 8, 0.12)
    for start in [(-44.3000, 237.74175), (-43.6808, 241.52077)]:
        u = np.array([-0.74, -0.672608])
        v = np.array([-u[1], u[0]])
        for i in range(1, 13):
            mid = np.asarray(start) + u * i
            block = Polygon(
                [
                    mid + (u * m + v * n) * 0.25
                    for m, n in [(-1, -1), (-1, 1), (1, 1), (1, -1)]
                ]
            )
            if (
                block.disjoint(union_all([walk, tracks, lawn]))
                and block.distance(tracks) > 0.2
            ):
                _area(marks, block, PAINT)
    # SVG painter order clips the first half of a square at the old disk.
    # Retain exactly one exposed half on each side, without a new station.
    tie = _group(
        "k62-west-crossing-in",
        "Lygus pervažų tęsinys per seną ribą",
        "road-marking",
        "Tos pačios pervažos vidinė projekcija.",
    )
    for part in marks:
        if _shape(part, IDENTITY).intersects(disk):
            tie.append(copy.deepcopy(part))
    output(tie, internal=True)
    for g in groups:
        output(g)
    output(inside, internal=True)
    stats = {}
    if planting is not None:
        trees, stats = planting(root, lawn)
        if trees is not None:
            output(trees)
    return {
        "title": "K62 · Vakarinė plėtra iki Vasaros estrados alėjos ir P. Lideikio g. 2",
        "reason": SOURCE
        + " Liepojos gatvė, šoninė įvaža, 2,5 m dviračių takas per želdynus, "
        "pervažos, alėjos trinkelės ir TOPO duomenimis paremta augalija.",
        "operations": ops,
    }, stats
