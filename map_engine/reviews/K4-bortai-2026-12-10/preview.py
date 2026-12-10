"""Read-only preflight for the specific K3b to K4 kerb proposal, with no policy changes.

Run from the repository root. This computes a trial in memory. It does not
create or approve a draft, write a map or grant a zone exception.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from map_engine import patches
from map_engine import zones as z

SOURCE = "55c94cebe6d90a1dbbadf59699814c1fce87b1a5b2df0f0fe1ad76542c3e05c6"
CANDIDATE = "0b574b03cf71185163452ae96b1b27f03b0c5ec6dede38418e1c1e61caee8b2e"
PROPOSAL = "07bcdcf84aa2c7c922c39a3be6117814fada811bf70da7681ab3bc9e2fb8d142"


def require(value, message):
    if not value:
        raise ValueError(message)


def compare():
    src = Path("planas/map.svg").read_bytes()
    raw = Path(__file__).with_name("proposal.json").read_bytes()
    require(sha256(src).hexdigest() == SOURCE, "Review in the documented K3b revision")
    require(sha256(raw).hexdigest() == PROPOSAL, "Unexpected proposal")
    meta = json.loads(Path("map_engine/registry.json").read_bytes())
    request = json.loads(raw)
    ops = request["operations"]
    trial, changes = patches._build(src, request)
    require(len(ops) == len(changes) == 83 and sha256(trial).hexdigest() == CANDIDATE, "K4 trial")
    old, new = z._Document(src), z._Document(trial)
    before, after = patches._Document(src), patches._Document(trial)
    zones = [s for s in meta["zones"] if s.get("enforcement") == "required"]
    locked = {i for s in zones for i in s["protected_object_ids"] + s["protected_footprint_ids"]}
    refs = [c["geometry_ref"] for s in zones for c in s["connections"]]
    require(len(zones) == 2 and len(refs) == 7, "Unexpected work areas")
    polygons = [z._boundary(old,s) for s in zones]
    require(polygons == [z._boundary(new,s) for s in zones], "Boundaries")
    for ref in refs:
        require(old.reference_geometry_signature(ref) == new.reference_geometry_signature(ref), "Connection")
    for ref in locked:
        a,b = before.resolve(ref), after.resolve(ref)
        require(src[a.start:a.end] == trial[b.start:b.end], "Protected object")
    leaves = {node for s in zones for key in s["protected_footprint_ids"] for node in new.resolve(key).iter()}
    anchors = [z._shape(r) for r in new.records if r.visible and r.element in leaves]
    legacy = {r.owner for r in old.records if r.visible and
              r.style.get("vector-effect") == "non-scaling-stroke" and r.style.get("stroke-width") == "5.4px"
              and old.objects[r.owner].get("data-kind",meta["objects"].get(r.owner,{}).get("kind")) == "kerb"}
    touched = {op["object_id"] for op in ops}
    require(len(legacy) == 86 and len(touched) == 83 and touched == legacy - locked, "Selection")
    replacement = {b' vector-effect="non-scaling-stroke"': b'', b' stroke-opacity="0.8"': b'',
        b' stroke-width="5.4px"': b' stroke-width="0.15"', b' stroke-width="3.1px"': b' stroke-width="0.134"',
        b'stroke="rgb(24, 38, 33)"': b'stroke="#74736c"', b'stroke="rgb(225, 207, 173)"': b'stroke="#bcb9ae"'}
    reverse = []
    for op in ops:
        owner = op["object_id"]
        a,b = before.resolve(owner),after.resolve(owner)
        fragment, result = src[a.start:a.end],trial[b.start:b.end]
        require(op["op"] == "replace_object" and result == op["xml"].encode(), owner)
        expected = fragment
        for x,y in replacement.items():
            expected = expected.replace(x,y)
        base, front = expected.split(b'/>',1)
        front = front.replace(b'stroke-linecap="round"', b'stroke-linecap="butt"')
        front = front.replace(b'/>', b' stroke-dasharray="0.982 0.018"/>',1)
        require(base+b'/>'+front == result, owner + " changed extra bytes")
        reverse.append((b.start,b.end,fragment))
    restored = trial
    for i,j,raw in sorted(reverse,reverse=True):
        restored = restored[:i] + raw + restored[j:]
    require(restored == src, "Exact inverse")
    paths = [r for r in new.records if r.owner in touched]
    require(len(paths) == 166, "Path count")
    for r in paths:
        shape = z._shape(r)
        require(shape and not any(z._shape_intersects(shape,p) for p in polygons), "Trial zone overlap")
        require(not any(z._shapes_overlap(shape,a) for a in anchors), "Trial anchor overlap")
    report = z.validate_zone_change(src,trial,meta,request)
    return dict(source=SOURCE, candidate=CANDIDATE, proposal=PROPOSAL, protected=len(locked),
                omitted_kerbs=sorted(legacy & locked), connections=len(refs), paths=len(paths),
                inverse_bytes_exact=True, metric_trial_clear=True, old_screen_envelope_proved=False,
                ordinary_validation_ok=report["ok"],
                errors=sorted({e["code"] for e in report["errors"]}))


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
