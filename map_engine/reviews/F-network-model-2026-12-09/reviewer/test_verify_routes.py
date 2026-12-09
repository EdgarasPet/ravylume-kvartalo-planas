"""Adversarial and analytic tests, independent of the F search witnesses."""
import copy
import json
import math
import tempfile
import unittest
from pathlib import Path

import verify_routes as v
from shapely.geometry import Polygon, Point, box, mapping

HERE = Path(__file__).resolve().parent
MODELS = json.loads((HERE / "vehicle-dimensions.json").read_text())
HASHES = {"map_hash": "test-map", "geometry_sha256": "test-network",
          "vehicle_model_sha256": "test-models"}


def bundle(free=None, occupied=None):
    if free is None:
        free = box(-30, -30, 30, 30)
    occupied = occupied or []
    reserved = v.unary_union([v.shape(r["geometry"]) for r in occupied])
    data = {"units": "m", "curve_flattening_tolerance_m": 0.0005,
            "drivable_without_parked_vehicles": mapping(free),
            "all_parking_occupied_free_space": mapping(free.difference(reserved)),
            "occupied_parking": occupied, "physical_curbs": [],
            "non_driving_and_structural_obstacles": []}
    return v.Bundle(data, copy.deepcopy(MODELS), dict(HASHES))


def route(model="CAR", distance=1, curvature=0, start=(0, 0, 0)):
    end = v.advance(start, distance, curvature)
    return {**HASHES, "id": "analytic-witness", "vehicle_id": model,
            "scenario_id": "all-current-parking-occupied", "acceptance_route": False,
            "search_result": "witness_found",
            "start_pose_world": list(start),
            "controls": [{"signed_distance_m": distance,
                          "curvature_per_m": curvature, "stop_before": True}],
            "end_pose_world": list(end),
            "goal": {"pose_world": list(end), "position_tolerance_m": 1e-6,
                     "heading_tolerance_rad": 1e-6,
                     "required_final_gear": 1 if distance > 0 else -1}}


class IndependentVerifierTests(unittest.TestCase):
    def test_exact_quarter_circle_and_reverse(self):
        # A quarter turn around centre (0,R) has the independently known end (R,R).
        radius = 4.2
        end = v.advance((0, 0, 0), math.pi*radius/2, 1/radius)
        self.assertAlmostEqual(end[0], radius, places=12)
        self.assertAlmostEqual(end[1], radius, places=12)
        self.assertAlmostEqual(end[2], math.pi/2, places=12)
        back = v.advance(end, -math.pi*radius/2, 1/radius)
        self.assertLess(math.hypot(back[0], back[1]), 1e-12)
        self.assertLess(v.angle_error(back[2], 0), 1e-12)
        self.assertEqual(v.verify_route(route(distance=math.pi*radius/2, curvature=1/radius), bundle())["status"], "PASS")
        self.assertEqual(v.verify_route(route(distance=-3), bundle())["status"], "PASS")

    def test_corner_only_would_miss_internal_hole(self):
        hole = box(1, -.2, 1.2, .2)
        free = box(-10, -5, 15, 5).difference(hole)
        car = bundle().by_model["CAR"]
        rectangle = v.footprint((0, 0, 0), car, .112)
        self.assertTrue(all(free.covers(Point(p)) for p in list(rectangle.exterior.coords)[:-1]))
        report = v.verify_route(route(distance=.1), bundle(free))
        self.assertEqual(report["status"], "FAIL")
        self.assertGreater(report["bad_sample_count"], 0)

    def test_corner_only_would_miss_concave_notch(self):
        free = box(-10, -5, 15, 5).difference(box(1, -.2, 1.2, 6))
        car = bundle().by_model["CAR"]
        rectangle = v.footprint((0, 0, 0), car, .112)
        self.assertTrue(all(free.covers(Point(p)) for p in list(rectangle.exterior.coords)[:-1]))
        self.assertEqual(v.verify_route(route(distance=.1), bundle(free))["status"], "FAIL")

    def test_endpoint_only_would_miss_midroute_obstacle(self):
        obstacle = box(3.82, -.1, 3.88, .1)
        b = bundle(box(-10, -5, 15, 5).difference(obstacle))
        self.assertFalse(v.footprint((0, 0, 0), b.by_model["CAR"], .112).intersects(obstacle))
        self.assertFalse(v.footprint((5, 0, 0), b.by_model["CAR"], .112).intersects(obstacle))
        report = v.verify_route(route(distance=5), b)
        self.assertEqual(report["status"], "FAIL")
        self.assertGreater(report["first_bad_sample"]["sample"], 0)

    def test_minimum_radius_is_enforced(self):
        report = v.verify_route(route(curvature=1/4.0), bundle())
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("minimum radius", report["errors"][0])

    def test_opposite_goal_heading_rejected_but_full_turn_equivalent(self):
        r = route()
        r["goal"]["pose_world"][2] = math.pi
        report = v.verify_route(r, bundle())
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("goal heading", report["errors"][0])
        r["goal"]["pose_world"][2] = 2*math.pi
        self.assertEqual(v.verify_route(r, bundle())["status"], "PASS")

    def test_recorded_segment_jump_rejected(self):
        r = route()
        r["segment_end_poses_world"] = [[2, 0, 0]]
        report = v.verify_route(r, bundle())
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("recorded endpoint", report["errors"][0])

    def test_mirror_envelope_exceeds_body_width(self):
        narrow = box(-10, -1.25, 15, 1.25)
        b = bundle(narrow)
        self.assertLess(b.by_model["LCV"]["body_width_m"] + 2*.112, 2.5)
        self.assertEqual(v.verify_route(route(model="CAR"), b)["status"], "PASS")
        self.assertEqual(v.verify_route(route(model="LCV"), b)["status"], "FAIL")

    def test_long_rigid_rear_overhang_is_checked(self):
        b = bundle(box(-10, -5, 20, 5).difference(box(-2.3, -.3, -2.2, .3)))
        self.assertEqual(v.verify_route(route(model="CAR"), b)["status"], "PASS")
        self.assertEqual(v.verify_route(route(model="RIGID"), b)["status"], "FAIL")

    def test_stale_map_hash_rejected(self):
        r = route()
        r["map_hash"] = "old-map"
        report = v.verify_route(r, bundle())
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("map_hash", report["errors"][0])

    def test_parking_occupancy_and_named_exception(self):
        b = bundle(occupied=[{"id": "bay-1", "geometry": mapping(box(2, -.5, 3, .5))}])
        self.assertEqual(v.verify_route(route(), b)["status"], "FAIL")
        scenario = {"id": "all-current-parking-occupied", "vacant_parking_ids": ["bay-1"]}
        self.assertEqual(v.verify_route(route(), b, scenario)["status"], "PASS")
        scenario["vacant_parking_ids"] = ["missing-bay"]
        self.assertEqual(v.verify_route(route(), b, scenario)["status"], "FAIL")

    def test_steering_jump_requires_declared_stop(self):
        r = route()
        r["controls"].append({"signed_distance_m": 1, "curvature_per_m": .1, "stop_before": False})
        report = v.verify_route(r, bundle())
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("discontinuity", report["errors"][0])

    def test_continuity_enclosure_is_derived_for_all_three_models(self):
        for model in MODELS["models"]:
            r = route(model=model["id"], distance=.037,
                      curvature=1/model["minimum_rear_axle_radius_m"])
            report = v.verify_route(r, bundle())
            self.assertEqual(report["status"], "PASS", report)
            self.assertEqual(report["poses_checked"], 5)
            self.assertLessEqual(report["maximum_sample_step_m"], .01)
            self.assertLess(report["continuity_bound_m"], report["continuity_enclosure_m"])

    def test_unscoped_or_missing_routes_never_accept_stage(self):
        r = route()
        self.assertEqual(v.verify_set([r], bundle())["status"], "DIAGNOSTIC_ONLY")
        requirement = {"id": r["id"], "vehicle_id": "CAR", "scenario_id": r["scenario_id"],
                       "start_pose_world": r["start_pose_world"], "goal": r["goal"], "maneuver": "internal"}
        manifest = {**HASHES, "scenarios": [{"id": r["scenario_id"], "vacant_parking_ids": []}],
                    "required_routes": [requirement]}
        self.assertEqual(v.verify_set([r], bundle(), manifest)["status"], "FAIL")
        r["acceptance_route"] = True
        self.assertEqual(v.verify_set([r], bundle(), manifest)["status"], "PASS")
        manifest["required_routes"].append({**requirement, "id": "missing-second-entrance"})
        self.assertEqual(v.verify_set([r], bundle(), manifest)["status"], "FAIL")

    def test_right_turn_name_without_lane_constraint_is_not_accepted(self):
        r = route()
        r["acceptance_route"] = True
        requirement = {"id": r["id"], "vehicle_id": "CAR", "scenario_id": r["scenario_id"],
                       "start_pose_world": r["start_pose_world"], "goal": r["goal"], "maneuver": "right-in"}
        scenario = {"id": r["scenario_id"], "vacant_parking_ids": []}
        report = v.verify_route(r, bundle(), scenario, requirement)
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("traffic-side", report["errors"][0])

    def test_scenario_geometry_cannot_expand_parent_or_change_hash(self):
        b = bundle(box(-10, -5, 15, 5))
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            path = Path(directory) / "scenario.json"
            scenario = {"id": "all-current-parking-occupied", "vacant_bay_ids": [],
                        "occupied_bay_ids": [], "geometry_file": str(path)}
            path.write_text(json.dumps(mapping(box(-11, -5, 15, 5))))
            scenario["geometry_file_sha256"] = v.digest(path)
            with self.assertRaisesRegex(v.Rejected, "expands"):
                v.make_free_space(b, scenario)
            path.write_text(json.dumps(mapping(box(-9, -4, 14, 4))))
            with self.assertRaisesRegex(v.Rejected, "stale scenario geometry"):
                v.make_free_space(b, scenario)
            scenario["geometry_file_sha256"] = v.digest(path)
            free, _ = v.make_free_space(b, scenario)
            self.assertTrue(b.base.covers(free))

    def test_declared_occupied_list_cannot_omit_a_bay(self):
        b = bundle(occupied=[{"id": "bay-1", "geometry": mapping(box(2, -.5, 3, .5))}])
        scenario = {"id": "all-current-parking-occupied", "vacant_bay_ids": [], "occupied_bay_ids": []}
        with self.assertRaisesRegex(v.Rejected, "silently drops"):
            v.make_free_space(b, scenario)

    def test_route_link_gap_cannot_be_hidden_by_two_separate_passes(self):
        first = route()
        second = route(start=(1.03, 0, 0))
        second["id"] = "second-leg"
        first["acceptance_route"] = second["acceptance_route"] = True
        requirements = [{"id": r["id"], "vehicle_id": r["vehicle_id"], "scenario_id": r["scenario_id"],
                         "start_pose_world": r["start_pose_world"], "goal": r["goal"], "maneuver": "internal"}
                        for r in [first, second]]
        manifest = {**HASHES, "scenarios": [{"id": first["scenario_id"], "vacant_parking_ids": []}],
                    "required_routes": requirements,
                    "required_links": [{"from_route_id": first["id"], "to_route_id": second["id"]}]}
        report = v.verify_set([first, second], bundle(), manifest)
        self.assertTrue(all(r["status"] == "PASS" for r in report["routes"]))
        self.assertEqual(report["status"], "FAIL")
        self.assertAlmostEqual(report["required_links"][0]["position_gap_m"], .03)

    def test_failed_search_label_cannot_be_marked_accepted(self):
        r = route()
        r["acceptance_route"] = True
        r["search_result"] = "search_exhausted"
        report = v.verify_route(r, bundle())
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("failed or unverified", report["errors"][0])

    def test_reverse_region_contains_whole_vehicle_and_only_applies_in_reverse(self):
        scenario = {"id": "all-current-parking-occupied", "vacant_bay_ids": [],
                    "allowed_reverse_region": mapping(box(-.5, -4, 10, 4))}
        # Rear axle starts inside this region, but the car's rear overhang does not.
        report = v.verify_route(route(distance=-.1), bundle(), scenario)
        self.assertEqual(report["status"], "FAIL")
        self.assertGreater(report["reverse_region_violation_count"], 0)
        self.assertEqual(v.verify_route(route(distance=.1), bundle(), scenario)["status"], "PASS")
        scenario["allowed_reverse_region"] = mapping(box(-5, -4, 10, 4))
        already_reversing = route(distance=-.1)
        already_reversing["initial_gear"] = -1
        report = v.verify_route(already_reversing, bundle(), scenario)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["reverse_runs"], 1)
        self.assertEqual(report["gear_changes"], 0)

    def test_manifest_binds_actual_witness_file_bytes(self):
        r = route()
        requirement = {"id": r["id"], "vehicle_id": "CAR", "scenario_id": r["scenario_id"],
                       "start_pose_world": r["start_pose_world"], "goal": r["goal"],
                       "maneuver": "internal", "sha256": "expected-bytes"}
        r["_input_file_sha256"] = "different-file-bytes"
        report = v.verify_route(r, bundle(), requirement=requirement)
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("witness file bytes", report["errors"][0])
        r["_input_file_sha256"] = "expected-bytes"
        self.assertEqual(v.verify_route(r, bundle(), requirement=requirement)["status"], "PASS")

    def test_empty_reverse_region_allows_forward_but_rejects_even_tiny_reverse(self):
        scenario = {"id": "all-current-parking-occupied", "vacant_bay_ids": [],
                    "allowed_reverse_region": mapping(Polygon())}
        self.assertEqual(v.verify_route(route(distance=.1), bundle(), scenario)["status"], "PASS")
        report = v.verify_route(route(distance=-.0001), bundle(), scenario)
        self.assertEqual(report["status"], "FAIL")
        self.assertGreater(report["reverse_region_violation_count"], 0)
        self.assertIn("reverse full envelope", report["errors"][0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
