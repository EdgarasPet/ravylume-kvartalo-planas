"""Release checks using the current SVG, public quality report and F car model.

Run from the repository root after build_pages and audit_rendered_edges.
The shared edit and the two extension sections exist in memory only.
"""
from hashlib import sha256
import importlib.util
import json
from math import pi
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import shapely as S

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from map_engine import building_quality, patches
from map_engine.street_section import generate
from map_engine.topology import GROUND, Topology


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def tree_positions(source):
    """Catch future ground edits that strand a previously accepted tree."""
    from map_engine import tree_crowns, tree_support
    from map_engine.geometry import parse_transform

    root = ET.fromstring(source)
    bank = root.find(f'.//*[@id="{tree_crowns.BANK}"]')
    require(bank is not None, "Missing surveyed tree artwork")
    support = tree_support.build(root)
    keys, profiles = set(), set()
    for stand in bank.findall('./*[@data-stand]'):
        key = int(stand.get("data-stand"))
        require(len(stand) and key in support.canopies, f"Lost canopy {key}")
        for tree in stand:
            if "data-canopy-relief" in tree.attrib:
                require(tree.tag.endswith("}path") and tree.get("d", "").endswith("Z") and
                        tree.get("data-canopy-relief") in {"0", "1", "2"}, "Invalid relief")
                continue
            identity = tree.get("data-tree-key")
            profile = tree.get("data-tree-profile")
            require(identity and identity not in keys, f"Duplicate tree {identity}")
            require(profile and bank.find(f'./*[@id="rv-species-{profile}"]') is not None,
                    f"Missing material for {identity}")
            a, b, c, d, x, z = parse_transform(tree.get("transform"))
            hit = support.locate(x, z)
            # Coordinates are serialized in centimetres (up to 7.1 mm error).
            require((a, b, c, d) == (1, 0, 0, 1) and hit.key == key and hit.clearance >= .192,
                    f"Recheck tree {identity} in canopy {key} after ground edit")
            keys.add(identity)
            profiles.add(profile)
    require(keys, "No supported trees")
    return dict(crowns=len(keys), profiles=len(profiles))


def roof_patterns(svg, registry):
    definitions = {node.get("id"): node for node in ET.fromstring(svg).iter() if node.get("id")}
    materials = {m["id"]: m for m in registry["materials"]}
    checked = {m["definition_ids"][0]: key for key, m in materials.items()
               if key == "maxima-roof" or key.startswith("roof-")}
    finished = {k for k, tile in definitions.items()
                if tile.tag.endswith("}pattern") and tile.get("data-finish-note")}
    require({"maxima-roof", "roof-grain-main", "roof-grain-east"} <= set(checked.values()),
            "Missing registered roof materials")
    require(finished == set(checked), f"Roof inventory drift: {finished ^ set(checked)}")
    for key in checked.values():
        item = materials[key]
        props = item["properties"]
        tile = definitions[item["definition_ids"][0]]
        colors = {n.get(attr) for n in tile.iter() for attr in ("fill", "stroke")
                  if n.get(attr, "").startswith("#")}
        require(tile.get("patternUnits") == props["pattern_units"]
                and [float(tile.get(dim)) for dim in ("width", "height")] == props["repeat_m"]
                and tile.get("patternTransform") == props["pattern_transform"]
                and set(props["colors"]) == colors, f"Registry drift in {key}")


def shared_edit(svg, registry):
    graph = Topology(svg, registry)
    # This fixture is a known lawn, walk and double kerb junction in the actual drawing.
    start, end = [-20.697, 225.24], [-20.712, 225.24]
    owner = "76e19cff-90e4-46bd-85da-134c83015e1a"
    ops, impact = graph.expand([{"object_id": owner, "from": start, "to": end}])
    require(len(ops) == 4 and len(impact["objects"]) == 3, "Incomplete shared update")
    candidate, changes = patches._build(svg, dict(title="K55", reason="In-memory regression", operations=ops))
    require(len(changes) == len(ops), "Incomplete patch")
    after = Topology(candidate, registry)
    changed = [p for p in after.parts if p.owner in impact["objects"] and tuple(end) in p.points]
    require(sorted(p.role for p in changed) == ["kerb", "kerb", "lawn", "walk"]
            and len(graph.shared) == len(after.shared), "Lost shared boundary")
    require(impact["checked_parts"] < len(graph.parts), "Spatial query touched the entire plan")
    summary = graph.report()
    require(not summary["stray_walks"], f"Review narrow overlays: {summary['stray_walks']}")
    return dict(shared=summary["shared_segments"], objects=summary["linked_objects"],
                unsupported=summary["skipped"], local=impact["checked_parts"], indexed=len(graph.parts))


def extension():
    # The second section must continue the road and footway of the first.
    first, second = [Topology(generate(start=(x, 0), end=(x+40, 0)), {}) for x in (0, 40)]
    def ground(graph, roles):
        return [s for p, s in zip(graph.parts, graph.shapes) if p.role in roles]
    coverage = ground(first, GROUND) + ground(second, GROUND)
    require(S.coverage_is_valid(coverage, gap_width=.01), "Invalid adjacent section edges")
    for role, width in [("road", 6.5), ("walk", 2.)]:
        a, b = [S.union_all(ground(graph, {role})) for graph in (first, second)]
        require(abs(a.intersection(b).length-width) < 1e-8, f"Narrow seam in {role}")
    # Reuse the archived F car and K48 trajectory sampler, including its body allowance.
    path = ROOT / "map_engine/reviews/K48-2026-12-12/parking48-both-verify.py"
    spec = importlib.util.spec_from_file_location("trajectory", path)
    car = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(car)
    models = json.loads(car.archive()["f-review/vehicle-dimensions.json"])["models"]
    model = next(m for m in models if m["id"] == "CAR")
    radius = model["minimum_rear_axle_radius_m"]
    usable = S.union_all(ground(first, {"road", "drive"}))
    for kerb in ground(first, {"kerb"}):
        usable = usable.difference(kerb.buffer(.075))
    arc = car.path_data((27.5-radius-1.5, .1, 0),
                        [(1.5, 0), (pi*radius/2, -1/radius), (.25, 0)], radius)
    bodies = car.bodies(arc, model)
    require(S.covers(usable, bodies).all(), "Pilot turn leaves drivable pavement")
    require(ground(first, {"drive"})[0].covers(bodies[-1]), "Incomplete pilot turn")
    return dict(length=80, samples=len(bodies), radius=radius)


def main():
    public = ROOT / "public/planas"
    source = (ROOT / "planas/map.svg").read_bytes()
    registry = json.loads((ROOT / "map_engine/registry.json").read_bytes())
    digest = sha256(source).hexdigest()
    report = json.loads((public / f"quality.{digest}.json").read_bytes())
    rendered = json.loads((ROOT / ".map-work/rendered-edges.json").read_bytes())
    require(rendered["version"]["map_hash"] == report["map_hash"] == digest
            and not rendered["errors"], "Use a clean render of the current source")
    require(len(rendered["tactile_visibility"]) == 2*sum(
        "data-cycle-passage" in n.attrib for n in ET.fromstring(source).iter()) > 0, "Hidden cycle passage")
    roof_patterns(source, registry)
    buildings = building_quality.audit(source, registry["objects"], report)
    require(buildings["ok"], buildings["issues"])
    print(json.dumps(dict(map_hash=digest, topology=shared_edit(source, registry),
                          buildings=buildings["counts"], trees=tree_positions(source),
                          extension=extension())))


if __name__ == "__main__":
    main()
