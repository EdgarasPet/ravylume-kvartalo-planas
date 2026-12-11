import unittest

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
