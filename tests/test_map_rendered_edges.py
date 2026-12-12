import unittest
from xml.etree import ElementTree as ET

from scripts.audit_rendered_edges import release_errors, summarize


class BrowserAuditTests(unittest.TestCase):
    def setUp(self):
        self.expected = dict(fits={'profile': ['a']}, required_pairs=['b'],
                             scanner_only=[], viewer_only=[], filled_outside_both=[])
        self.data = dict(groups=2, ribbons=[], errors=[], lines=[
            dict(id='a', ends=[[0, 0, -1, 0], [-1, 0, 1, 0]], fit='profile'),
            dict(id='b', ends=[[0, 0, 1, 0], [1, 0, -1, 0]], fit=None)])

    def report(self):
        return summarize(self.data, {'a', 'b'}, self.expected)

    def test_straight_and_t_junction_are_not_turns(self):
        self.assertFalse(self.report()['review_turns'])
        self.data['lines'][1]['ends'][0][3] = .4
        self.assertEqual(len(self.report()['review_turns']), 1)
        self.data['lines'].append(dict(id='c', ends=[[0, 0, 0, 1]], fit=None))
        self.assertFalse(self.report()['review_turns'])

    def test_same_count_cannot_hide_lost_rule_or_new_ribbon(self):
        self.data['lines'][0]['fit'] = None
        self.data['lines'][1]['fit'] = 'profile'
        self.data['ribbons'].append(dict(id='new'))
        errors = self.report()['errors']
        self.assertIn(['a', 'missing-profile'], errors)
        self.assertIn(['new', 'unclassified-filled_outside_both'], errors)

    def test_mobile_joint_must_move_both_arms_without_closing_a_nearby_opening(self):
        for line in self.data['lines']:
            line['original'] = [p[:2] for p in line['ends']]
            line['ends'][0][0] += .35
        self.assertEqual(self.report()['junctions'], 1)
        self.assertFalse(self.report()['errors'])
        self.data['lines'][1]['ends'][0][0] += .02
        self.assertIn(['b', 'split-junction'], self.report()['errors'])
        self.data['lines'][1]['original'][0][0] += .02
        self.assertFalse(self.report()['errors'])

    def test_return_must_exit_tangentially_and_review_link_is_at_camera_scale(self):
        self.expected['fits'] = {'return': ['a']}
        self.data['lines'][0]['fit'] = 'return'
        self.data['lines'][1]['ends'][0][3] = .25
        report = self.report()
        self.assertIn(['a', 'return-tangent'], report['errors'])
        self.assertEqual(report['review_turns'][0]['view'], [-3,-2.5,6,5])

    def test_check_new_tangent_only_at_the_adjusted_end(self):
        self.expected['fits'] = {'splice': ['a','b']}
        for line in self.data['lines']:
            line['fit'] = 'splice'
            line['original'] = [p[:2] for p in line['ends']]
        self.data['lines'][0]['ends'][0][3] = .25
        self.assertFalse(self.report()['errors'])
        for line in self.data['lines']:
            line['ends'][0][1] += .04
        self.assertIn(['a','splice-tangent'], self.report()['errors'])

    def test_loss_of_pair_and_explicit_review(self):
        self.data['lines'].pop()
        self.assertIn(['b', 'lost-pair'], self.report()['errors'])
        self.expected.update(required_pairs=[], scanner_only=['b'])
        self.assertFalse(self.report()['errors'])

    def test_release_checks_real_frames_even_when_door_counts_match(self):
        door = dict(id='a', profile='plain', axis=[10, 4, 12, 4], depth=.2)
        manifest = dict(map_hash='ok')
        quality = dict(manifest, ok=True, openings=[dict(door, mounted=True, status='ok')])
        def check(*items):
            return release_errors(dict(openings=items), quality, manifest, {})
        self.assertEqual(check(door), [])
        self.assertIn(['a','missing-door'], check())
        self.assertIn(['a','unexpected-door'], check(door, door))
        for change in (dict(profile='covered'), dict(axis=[10, 4, 11.99, 4]), dict(axis=[10,4,12,None])):
            self.assertIn(['a','door-frame-mismatch'], check(dict(door, **change)))
        self.assertIn(['a','door-frame-depth'], check(dict(door, depth=.15)))
        quality['openings'][0]['status'] = 'unsupported'
        self.assertIn(['a','door-approach-unchecked'], check(door))

    def test_covered_frame_projection_is_checked_separately_from_route_axis(self):
        manifest = dict(map_hash="ok")
        door = dict(id='a', profile='covered', axis=[10,4,12,4], depth=.2)
        ref = dict(door, mounted=True, status='ok', surfaces=['recess', 'landing', 'stairs'])
        quality = dict(manifest, ok=True, openings=[ref])
        attrs = {'data-door-projection':'1.5', 'data-flight-ref':'stairs', 'data-landing-ref':'landing'}

        def check(axis, **changes):
            return release_errors(dict(openings=[dict(door, axis=axis)]), quality, manifest, {},
                                  door_sources={'a':ET.Element('g', dict(attrs, **changes))})

        self.assertEqual(check([10,2.5,12,2.5]), [])
        self.assertEqual(ref['axis'], [10,4,12,4])
        for bad in ([10,4,12,4], [10,5.5,12,5.5], [10.01,2.5,12,2.5]):
            self.assertIn(['a','door-frame-mismatch'], check(bad))
        for changed in ({'data-flight-ref':'other'}, {'data-door-projection':'nan'},
                        {'data-door-projection':'-1.5'}, {'data-door-projection':'bad'}):
            self.assertIn(['a','door-frame-mismatch'], check([10,2.5,12,2.5], **changed))

    def test_release_requires_matching_notes_and_measurement_coverage(self):
        manifest = dict(map_hash="v1")
        note = dict(id="a", code="edge_gap", severity="review", note="Reviewed")
        quality = dict(manifest, ok=True, issues=[note], coverage={"edge":{"pairs":3}})
        minima = {"viewer.junctions":2, "quality.edge.pairs":3}
        check = lambda: release_errors({"junctions":2},quality,manifest,minima)
        self.assertEqual(check(), [])
        quality["map_hash"] = "stale"
        note["note"] = " "
        quality["coverage"]["edge"].clear()
        self.assertEqual(len(check()), 3)
        note.update(note="Reviewed",severity="error")
        self.assertEqual(len(check()), 3)


class RouteReleaseTests(unittest.TestCase):
    def setUp(self):
        self.manifest = dict(map_hash="plan")
        self.counts = dict(pedestrian_starts=2, linked=2, to_crossing=1, landings=2)
        door = dict(id="west", profile="plain", axis=[0, 0, 2, 0], depth=.2, status="ok", mounted=True)
        self.crossing = dict(status="crossing", target="north", length=4.90,
                             points=[[1, .1], [1, .85], [1, 5]], via=["steps"], lead_points=2)
        self.local = dict(self.crossing, status="local", target="footway")
        self.rows = [dict(door, route=self.crossing), dict(door, id="door-081E37ED", route=self.local),
                     dict(door, id="gate", profile="loading")]
        self.quality = dict(self.manifest, ok=True, coverage=dict(routes=self.counts), openings=self.rows,
                            landings={"north": [1, 5], "unused": [2, 6]})

    def check(self, minima=None):
        return release_errors(dict(openings=self.rows), self.quality, self.manifest, minima or {})

    def test_existing_local_route_can_be_upgraded_but_not_transferred(self):
        self.assertEqual(self.check(), [])
        self.local.update(self.crossing)
        self.counts["to_crossing"] = 2
        self.assertEqual(self.check(), [])
        self.crossing.update(status="local", target="footway")
        self.counts["to_crossing"] = 1
        self.assertIn(["west", "unexpected-local-route"], self.check())

    def test_trace_begins_at_the_actual_door_and_supports_reversed_axes(self):
        self.rows[0]['axis'] = [2, 0, 0, 0]
        self.assertEqual(self.check(), [])
        self.rows[0]['axis'] = [1, 0, 3, 0]
        self.assertIn(["west", "route-off-threshold"], self.check())

    def test_missing_and_unresolved_routes_cannot_hide_behind_aggregate_totals(self):
        self.crossing["status"] = "unresolved"
        del self.rows[1]["route"]
        errors = self.check()
        self.assertIn(["west", "unresolved-route"], errors)
        self.assertIn(["door-081E37ED", "missing-route"], errors)
        self.assertIn(["quality.routes.linked", "route-count-mismatch"], errors)
        self.assertIn(["quality.routes.to_crossing", "route-count-mismatch"], errors)

    def test_landing_table_and_all_counters_match_actual_records(self):
        for field in self.counts:
            with self.subTest(field=field):
                self.counts[field] += 1
                self.assertIn(["quality.routes."+field, "route-count-mismatch"], self.check())
                self.counts[field] -= 1
        self.quality["landings"].update(north=[1, 6], unused=[2, float("inf")])
        errors = self.check()
        self.assertIn(["west", "invalid-route-target"], errors)
        self.assertIn(["unused", "invalid-landing"], errors)

    def test_finite_coordinates_positive_measured_length_and_valid_lead(self):
        for change in (dict(points=[[1, 0], [1, float("nan")], [1, 5]]),
                       dict(points=[[1, .1], [1], [1, 5]]), dict(points=[]),
                       dict(via="steps"), dict(lead_points=True), dict(lead_points=3)):
            self.rows[0]["route"] = dict(self.crossing, **change)
            self.assertIn(["west", "invalid-route-geometry"], self.check())
        for length in (4.91, -1, float("nan"), float("inf"), None, True, 4.901):
            self.rows[0]["route"] = dict(self.crossing, length=length)
            self.assertIn(["west", "invalid-route-length"], self.check())

    def test_route_floor_cannot_be_bypassed_by_deleting_rows_and_totals(self):
        del self.quality["coverage"]["routes"]
        for row in self.rows:
            row.pop("route", None)
        self.assertEqual(self.check(), [])  # legacy fixtures
        self.assertIn(["quality.routes", "missing-route-coverage"], self.check({"quality.routes.linked": 2}))

    def add_no_steps(self):
        self.rows[0]["route_no_steps"] = dict(self.crossing, via=["ramp"])
        self.rows[1]["route_no_steps"] = dict(status="unresolved", points=[], via=[])
        self.quality["coverage"]["routes_no_steps"] = dict(self.counts, linked=1)

    def test_no_steps_has_independent_totals_and_an_explicit_blocked_start(self):
        self.add_no_steps()
        self.assertEqual(self.check(), [])
        counts = self.quality["coverage"]["routes_no_steps"]
        for field in counts:
            with self.subTest(field=field):
                counts[field] += 1
                self.assertIn(["quality.routes_no_steps."+field, "route-count-mismatch"], self.check())
                counts[field] -= 1
        counts["linked"] = True
        self.assertIn(["quality.routes_no_steps.linked", "route-count-mismatch"], self.check())
        counts["linked"] = 2
        self.rows[1]["route_no_steps"] = dict(self.local, via=[])
        self.assertEqual(self.check(), [])

    def test_no_steps_rejects_stairs_and_rechecks_the_alternative_geometry(self):
        self.add_no_steps()
        for change, code in ((dict(via=["ramp", "steps"]), "steps-in-no-steps-route"),
                             (dict(via="ramp"), "invalid-route-geometry"),
                             (dict(lead_points=0), "invalid-route-geometry"),
                             (dict(length=1), "invalid-route-length"),
                             (dict(target="unused"), "invalid-route-target")):
            with self.subTest(change=change):
                self.rows[0]["route_no_steps"] = dict(self.crossing, via=["ramp"]) | change
                self.assertIn(["west", code], self.check())

    def test_no_steps_blocked_route_must_not_leak_a_stale_trace(self):
        self.add_no_steps()
        for change in (dict(points=[[1, 2]]), dict(via=["steps"]), dict(points=None),
                       dict(target="north"), dict(length=0), dict(lead_points=2)):
            with self.subTest(change=change):
                self.rows[1]["route_no_steps"] = dict(status="unresolved", points=[], via=[]) | change
                self.assertIn(["door-081E37ED", "invalid-blocked-route"], self.check())

    def test_unknown_threshold_matches_visible_door_and_empty_no_steps_trace(self):
        self.add_no_steps()
        row = self.rows[1]
        mismatch = [row["id"], "threshold-level-mismatch"]
        row["threshold_level"] = "unknown"
        self.assertIn(mismatch, self.check())
        row["route_no_steps"]["reason"] = "threshold_unknown"
        self.assertEqual(self.check(), [])
        observed = [dict(frame) for frame in self.rows]
        del observed[1]["threshold_level"]
        self.assertIn(mismatch, release_errors({"openings": observed}, self.quality, self.manifest, {}))
        del row["threshold_level"]
        self.assertIn(mismatch, self.check())
        row["threshold_level"] = "unknown"
        row["route_no_steps"] = dict(self.local, via=[], reason="threshold_unknown")
        self.quality["coverage"]["routes_no_steps"]["linked"] = 2
        self.assertIn(mismatch, self.check())

    def test_no_steps_coverage_cannot_be_removed_or_attached_to_a_vehicle_gate(self):
        missing = ["quality.routes_no_steps", "missing-route-coverage"]
        self.assertIn(missing, self.check({"quality.routes_no_steps.linked": 1}))
        self.add_no_steps()
        self.rows[2]["route_no_steps"] = self.rows[1].pop("route_no_steps")
        errors = self.check()
        self.assertIn(["door-081E37ED", "missing-route"], errors)
        self.assertIn(["gate", "unexpected-vehicle-route"], errors)
        del self.quality["coverage"]["routes_no_steps"]
        self.assertIn(missing, self.check())
