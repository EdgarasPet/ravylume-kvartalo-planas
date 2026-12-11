import unittest

from scripts.audit_rendered_edges import summarize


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

    def test_loss_of_pair_and_explicit_review(self):
        self.data['lines'].pop()
        self.assertIn(['b', 'lost-pair'], self.report()['errors'])
        self.expected.update(required_pairs=[], scanner_only=['b'])
        self.assertFalse(self.report()['errors'])
