"""Complete only precondition-skipped forward cases; retain all checked SHA evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import verify_routes as v

p = argparse.ArgumentParser()
for name in ["network", "source-geometry", "models", "map", "requirements", "initial", "output"]:
    p.add_argument("--"+name, required=True, type=Path)
a = p.parse_args()
b = v.Bundle.from_paths(a.network, a.models, a.map, a.source_geometry)
manifest_bytes = a.requirements.read_bytes()
m = json.loads(manifest_bytes)
first_bytes = a.initial.read_bytes()
first = json.loads(first_bytes)
v.check_bindings(m, b)
v.require(first["bindings"] == b.hashes, "input model changed since first replay")
old = {r["id"]: r for r in first["routes"]}
scenarios, scenario_hashes = {}, {}
for item in m["scenarios"]:
    path = Path(item.get("scenario_manifest", item.get("file")))
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    v.require(sha == item["sha256"], "scenario bytes changed")
    scenarios[item["id"]] = json.loads(data)
    scenario_hashes[item["id"]] = sha
reports, reused, repeated, file_hashes = [], [], [], {}
for req in m["required_routes"]:
    path = Path(req["file"])
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    v.require(sha == req["sha256"], "witness bytes changed")
    file_hashes[req["id"]] = sha
    previous = old[req["id"]]
    if previous["status"] == "PASS":
        result = {**previous, "geometry_check_origin": "unchanged48-first-pass",
                  "geometry_check_verifier_sha256": first["verifier_sha256"]}
        reused.append(req["id"])
    else:
        v.require(previous["errors"] == ["empty allowed reverse region"]
                  and not previous.get("poses_checked"), "not an affected precondition-only case")
        route = {**json.loads(data), "_input_file_sha256": sha}
        v.require(all(c["signed_distance_m"] > 0 for c in route["controls"]),
                  "skipped case contains actual reverse travel")
        result = v.verify_route(route, b, scenarios[route["scenario_id"]], req)
        result["geometry_check_origin"] = "completed-after-empty-region-semantics-fix"
        result["geometry_check_verifier_sha256"] = v.digest(Path(v.__file__))
        repeated.append(req["id"])
        print(json.dumps({"route": req["id"], "status": result["status"],
                          "poses": result.get("poses_checked"), "errors": result.get("errors")}), flush=True)
    reports.append(result)
by_id = {r["id"]: r for r in reports}
links = []
for link in m["required_links"]:
    left, right = link["from_route_id"], link["to_route_id"]
    result = {"from_route_id": left, "to_route_id": right, "status": "FAIL"}
    if all(by_id[k]["status"] == "PASS" for k in [left, right]):
        ep, ea = v.pose_errors(by_id[left]["end_pose_world"], by_id[right]["start_pose_world"])
        result.update({"position_gap_m": ep, "heading_gap_rad": ea})
        if ep <= 1e-6 and ea <= 1e-6 and by_id[left]["vehicle_id"] == by_id[right]["vehicle_id"]:
            result["status"] = "PASS"
    links.append(result)
result = {"schema_version": 1,
          "status": "PASS" if all(r["status"] == "PASS" for r in reports+links) else "FAIL",
          "verifier": "independent-f-rear-axle-polygon-v1",
          "verifier_sha256": v.digest(Path(v.__file__)), "completion_driver_sha256": v.digest(__file__),
          "bindings": b.hashes, "requirements_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
          "input_witness_sha256": file_hashes, "scenario_manifest_sha256": scenario_hashes,
          "initial_report_sha256": hashlib.sha256(first_bytes).hexdigest(),
          "semantic_fix": "An explicitly empty allowed_reverse_region prohibits all reverse movement. It does not invalidate forward-only travel. Both directions covered by regression test.",
          "unchanged_checked_case_ids": reused, "completed_case_ids": repeated,
          "routes": reports, "required_links": links, "missing_required_routes": [],
          "scope": first["scope"]}
a.output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")
print(json.dumps({"status": result["status"], "routes": len(reports), "links": len(links),
                  "poses": sum(r.get("poses_checked", 0) for r in reports),
                  "unchanged_reused": len(reused), "completed": len(repeated)}), flush=True)
