"""Read-only inventory of drawn pedestrian doors and places to review.

A roof footprint is not an occupancy unit. Even a mapped door cannot establish
the real number of entrances. Never propose geometry from a missing symbol.
"""

from hashlib import sha256
from xml.etree import ElementTree as ET

from shapely import LineString, Point, box

from .catalog import _view_box
from .entrance_quality import SEAM, _world
from .geometry import local_name
from .patches import _safe_text
from .quality import check_opening_axes
from .route_obstacles import obstacles
from .surface_quality import MIN_RUN, _shape


def _visible(node):
    if (
        local_name(node.tag) in {"defs", "symbol", "mask", "clipPath", "pattern"}
        or node.get("display") == "none"
        or node.get("visibility") == "hidden"
        or node.get("opacity") == "0"
    ):
        return
    yield node
    for child in node:
        yield from _visible(child)


def _position(shape):
    p = shape.representative_point()
    x, y, xx, yy = shape.bounds
    return {
        "x": round(p.x, 4),
        "y": round(p.y, 4),
        "view": f"#view={x - 3:.4f},{y - 3:.4f},{xx - x + 6:.4f},{yy - y + 6:.4f}",
    }


def _clip_check(root, parents):
    # A contour may already have been cut at the historical district circle.
    # Check only its descendants. New extensions need not use that clip.
    frame = _view_box(root)
    if frame:
        x, y, w, h = frame
        frame = box(x, y, x + w, y + h).buffer(-SEAM)
    circle = root.find(".//*[@id='district']/{*}circle")
    district = None
    if circle is not None:
        district = Point(float(circle.get("cx", 0)), float(circle.get("cy", 0))).buffer(
            float(circle.get("r")) - SEAM, quad_segs=256
        )

    def clipped(node, area):
        if frame is not None and not frame.covers(area):
            return True
        while node is not None:
            clip = node.get("clip-path")
            if clip not in {None, "none"} and (
                clip != "url(#district)" or district is None or not district.covers(area)
            ):
                return True
            node = parents.get(node)
        return False

    return clipped


def _cues(groups, records, steps, parents):
    """Only labelled entrance features and stairs at an actual wall qualify."""
    for key, group in groups.items():
        source = records.get(key, {}).get("source")
        role = source.get("role") if isinstance(source, dict) else None
        kind = group.get("data-kind", records.get(key, {}).get("kind"))
        for part in _visible(group):
            tag = part.get("data-hidden-part") or part.get("data-yard-part") or role
            if "data-entry-canopy" in part.attrib or tag == "entryCanopy":
                cue = "canopy"
            elif tag in {"recess", "coveredStair"}:
                cue = "recess"
            elif "data-entry-landing" in part.attrib or tag == "staffLanding" or kind == "landing":
                cue = "landing"
            else:
                continue
            body = next((p for p in _visible(part) if local_name(p.tag) in {"path", "polygon", "rect"}), None)
            if body is not None:
                area = _shape(body, _world(body, parents), sample_curves=True)
                if area is not None and area.area > 0:
                    yield key, cue, area
            break
        else:
            if key in steps:
                yield key, "steps", steps[key]


def inventory(data: bytes, registry: dict) -> dict:
    """Return all main footprints, mounted opening IDs and advisory reviews."""
    _safe_text(data)
    root = ET.fromstring(data)
    records = registry.get("objects", registry)
    groups = {g.get("data-object-id"): g for g in _visible(root) if g.get("data-object-id")}
    parents = {child: parent for parent in root.iter() for child in parent}
    clipped = _clip_check(root, parents)
    roofs, steps, rows = {}, {}, {}
    for key, role, obstacle in obstacles(root, records):
        if role == "steps":
            steps[key] = obstacle
        if role != "building":
            continue
        # Restore the complete roof over any recess subtracted for routing.
        group = groups[key]
        body = next((p for p in _visible(group) if local_name(p.tag) in {"path", "polygon", "rect"}), None)
        area = _shape(body, _world(body, parents), sample_curves=True) if body is not None else None
        roof = roofs[key] = obstacle if area is None else area
        rows[key] = dict(
            id=key,
            name=group.get("data-name") or records.get(key, {}).get("name", key),
            **_position(roof),
            doors=[],
            loading_gates=[],
            expected_doors=None,
            clipped=clipped(body if body is not None else group, roof),
            shared_walls=[],
            unmatched_cues=[],
        )
    for key, roof in roofs.items():
        rows[key]["shared_walls"] = sorted(
            other
            for other, shape in roofs.items()
            if key != other and roof.boundary.intersection(shape.boundary.buffer(SEAM)).length >= MIN_RUN
        )

    # Covered doors mount to a recess, not to the perimeter. Resolve the
    # whole porch to one roof. Never pick the nearest roof at an ambiguous join.
    cues, recesses = [], {}
    for key, role, area in _cues(groups, records, steps, parents):
        if role == "recess":
            hosts = [k for k, roof in roofs.items() if roof.buffer(SEAM).covers(area)]
            if len(hosts) == 1:
                recesses[key] = hosts[0]
        else:
            hosts = [
                k
                for k, roof in roofs.items()
                if roof.boundary.intersection(area.buffer(SEAM)).length >= MIN_RUN
            ]
            if not hosts and role in {"steps", "landing"}:
                continue  # yard stairs or changes in level away from a wall
        cues.append((key, role, area, hosts))

    axes, unassigned, openings, profiles = {}, [], {}, {}
    check_opening_axes(root, lambda *_: None, openings)
    for key, group in groups.items():
        kind = group.get("data-kind", records.get(key, {}).get("kind"))
        if kind == "annotation" or group.get("data-render-role") == "editor-annotation":
            continue
        if (
            kind not in {"door", "entrance"}
            and "data-door-axis" not in group.attrib
            and "data-door-profile" not in group.attrib
        ):
            continue
        item = openings.get(key, {})
        host = item.get("host")
        if item.get("profile") == "covered":
            host = recesses.get(host)
        if not item.get("mounted") or host not in rows:
            unassigned.append(key)
            continue
        profiles[key] = item["profile"]
        if item["profile"] == "loading":
            rows[host]["loading_gates"].append(key)
        else:
            rows[host]["doors"].append(key)
            a, b, c, d = item["axis"]
            axes[key] = LineString([(a, b), (c, d)])

    review, evidence = [], []
    for key, role, area, hosts in cues:
        support = area.buffer(SEAM)
        matched = [
            door
            for host in hosts
            for door in rows[host]["doors"]
            if support.covers(axes[door]) and (role != "recess" or openings[door]["host"] == key)
        ]
        evidence.append(dict(id=key, role=role, hosts=hosts, doors=matched, **_position(area)))
        if not matched:
            for host in hosts:
                rows[host]["unmatched_cues"].append(key)
            review.append(
                dict(
                    id=key,
                    objects=[key, *hosts],
                    code="access.unmatched_cue",
                    reason="Prie įėjimo elemento nerasta atitinkančių durų. Patikrinti vietą pagal šaltinį.",
                    **_position(area),
                )
            )

    for key, row in rows.items():
        row["status"] = "review_unmatched_cue" if row["unmatched_cues"] else "mapped"
        if not row["doors"]:
            row["status"] = "review_no_door"
            note = "Kontūre nepažymėtos pėsčiųjų durys. Patikrinti pastato paskirtį ir įėjimus pagal šaltinį."
            if row["shared_walls"]:
                note += " Yra bendra siena, galimas bendras įėjimas."
            if row["clipped"]:
                note += " Kontūras ties brėžinio riba."
            review.append(
                dict(
                    id=key, objects=[key], code="access.no_mapped_door", reason=note, **_position(roofs[key])
                )
            )
    for key in unassigned:
        item = openings.get(key)
        position = _position(Point(item["x"], item["y"])) if item else {}
        review.append(
            dict(
                id=key,
                objects=[key],
                code="access.unassigned_opening",
                reason="Nepavyko vienareikšmiškai susieti angos su pastato kontūru.",
                **position,
            )
        )

    covered = sum(bool(row["doors"]) for row in rows.values())
    counts = {
        "footprints": len(rows),
        "with_doors": covered,
        "without_doors": len(rows) - covered,
        "pedestrian_doors": len(axes),
        "loading_gates": sum(len(r["loading_gates"]) for r in rows.values()),
        "cues": len(evidence),
        "unmatched_cues": sum(not c["doors"] for c in evidence),
        "unassigned_openings": len(unassigned),
    }
    return {
        "map_hash": sha256(data).hexdigest(),
        "counts": counts,
        "profiles": profiles,
        "footprints": list(rows.values()),
        "cues": evidence,
        "unassigned_openings": unassigned,
        "review": review,
    }
