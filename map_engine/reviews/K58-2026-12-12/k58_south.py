"""Build the K58 south proposal from a reviewed SVG, never modify its source."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from shapely import Polygon, union_all

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from map_engine.zones import _linear_paths


def narrow_voids(path):
    """Only independent internal slivers, no inferred repair of external contours."""
    parts = _linear_paths(path)
    if not parts or not all(closed for _, closed in parts):
        return []
    outside = Polygon(parts[0][0])
    islands = [Polygon(pts) for pts, closed in parts[1:]]
    return [p for p in islands if p.is_valid and 0 < p.area < .02 and p.length < 3
            and p.buffer(-.015).is_empty and outside.contains(p)
            and all(b is p or p.intersection(b).area == 0 for b in islands)]


def path_for(points):
    return "M" + " L".join(f"{x:.7f} {y:.7f}" for x, y in points) + " Z"


def request(svg):
    objects = {n.get("data-object-id"): n for n in ET.fromstring(svg).iter() if n.get("data-object-id")}
    operations = []

    def key(prefix):
        matches = [k for k in objects if k.startswith(prefix)]
        if len(matches) != 1:
            raise ValueError(f"Ambiguous source {prefix}")
        return matches[0]

    def edit(prefix, old, new, i=0):
        k = key(prefix)
        d = objects[k][i].get("d")
        if d.count(old) != 1:
            raise ValueError(f"Recheck support of {k}")
        operations.append(dict(op="set_attributes", object_id=k, target=[i], attributes={"d": d.replace(old, new)}))

    def underlay(name, title, source, before, fill, d):
        k = "k58-south-" + name
        node = ET.Element("g", {"xmlns": "http://www.w3.org/2000/svg", "data-object-id": k,
            "data-kind": "graphic-detail", "data-name": title, "data-source": source,
            "data-source-status": "proposal"})
        ET.SubElement(node, "path", fill=fill, d=d, stroke="none")
        operations.append(dict(op="add_object", object_id=k, before=before, xml=ET.tostring(node, encoding="unicode")))

    # The tangent spike in the old offset followed an acute 27 cm projection
    # instead of the west edge of TOPO 493314. Keep the actual roof contour.
    edit("15674957", "L32.313 305.674 L32.21 306.901 L32.29 306.908 L32.156 307.641 L30.316 306.911 "
         "L31.82 309.159 L31.885 309.115 L31.753 309.832", "L31.793 305.63024 L31.546 309.82068")
    edit("facade-edge-63bff", "L32.4 305.601 L32.29 306.906 L32.29 306.908 L32.21 306.901 L32.313 305.674",
         "L31.878 305.557 L31.793 305.63024")
    edit("facade-edge-b197", objects[key("facade-edge-b197")][0].get("d"),
         "M31.793 305.63024 L31.878 305.557 L31.626 309.825 L31.546 309.82068 Z")
    edit("facade-paving-3b83", objects[key("facade-paving-3b83")][0].get("d"),
         "M31.878 305.557 L32.4 305.601 L32.29 306.906 L32.049 308.222 L31.834 308.137 L32.015 308.408 "
         "L31.885 309.113 L31.885 309.115 L31.753 309.832 L31.626 309.825 Z")
    for i in range(2):
        edit("88ed6140", "L32.33 309.864", "L31.586 309.82284", i)
    # svg:liepojos6-survey-seam already closes the paving on the south side.
    # Keep both independently surveyed roof outlines and the district clip.
    underlay("flashing", "Kretingos g. 51 stogų sandūra",
             "2024 m. ortofotografijoje matoma šviesi stogo briauna. Tiksli sandūros konstrukcija nežinoma.",
             key("74f21f99"), "#a8ada8",
             "M105.794 302.925 L106.069 302.752 L106.225 300.915 L108.467 301.105 L109.128 293.318 "
             "L117.839 294.058 L117.836 294.102 L118.267 293.731 L118.345 292.88 L118.203 293.537 "
             "L108.626 292.723 L107.965 300.511 L105.961 300.341 Z")

    road = "267159c3-5fa7-4ecb-9237-4b5a52f8a1cf"
    asphalt = objects[road][0]
    holes = narrow_voids(asphalt.get("d"))
    if len(holes) != 6 or abs(sum(p.area for p in holes) - .038586) > .00001:
        raise ValueError("Recheck asphalt apertures")
    # Underlap the original paint by 12 mm to avoid antialiasing voids.
    strips = union_all([p.buffer(.012, quad_segs=3) for p in holes])
    underlay("asphalt", "Gatvės dangos sujungimai",
             "Šešios siauros vidinės tos pačios dangos siūlės. Išorinis gatvės kontūras nepakeistas.",
             road, asphalt.get("fill"), " ".join(path_for(p.exterior.coords) for p in strips.geoms))
    return dict(title="K58 · Pietinių pastatų nuogrindos ir dangų siūlės",
                reason="Atkurti tiesią vejos ribą pagal TOPO 493314 ir panaikinti neuždažytas siūles.",
                operations=operations)


if __name__ == "__main__":
    proposal = request(Path("planas/map.svg").read_bytes())
    Path(".map-work/south58.json").write_text(json.dumps(proposal, indent=2, ensure_ascii=False), encoding="utf-8")
