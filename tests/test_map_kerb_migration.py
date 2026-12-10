"""Only a reviewed pair can migrate existing round kerbs. No general px fallback."""
import hashlib
import unittest
from map_engine import zones as z


class KerbMigration(unittest.TestCase):
    def setUp(self):
        def svg(legacy):
            paths = ''.join('<path d="M0 0 L1 1" stroke="red" stroke-linejoin="round" stroke-linecap="round" stroke-width="'+w+'"'+(' vector-effect="non-scaling-stroke"' if legacy else '')+'/>' for w in (('5.4px','3.1px') if legacy else ('0.15','0.134')))
            return ('<svg xmlns="http://www.w3.org/2000/svg"><g data-object-id="k">'+paths+'</g></svg>').encode()
        self.a, self.b = svg(True), svg(False)
        self.rules = {'reviewed_kerb_migration':{'source_sha256':hashlib.sha256(self.a).hexdigest(),
            'candidate_sha256':hashlib.sha256(self.b).hexdigest(), 'count':1}}

    def check_pair(self, a, b, op='replace_object', **options):
        old, new = ({r.key:r for r in z._Document(s).records} for s in (a,b))
        return z._kerb_migration(a,b,old,new,set(old),self.rules,
            dict(operations=[dict(op=op,object_id='k')],**options))

    def test_audited_transition(self):
        self.assertEqual(self.check_pair(self.a,self.b),'before')
        self.assertEqual(self.check_pair(self.b,self.a,'rollback'),'after')
        self.assertIsNone(self.check_pair(self.b,self.a))
        self.assertIsNone(self.check_pair(self.a,self.b+b' '))
        self.assertIsNone(self.check_pair(self.a,self.b,zone_id='local'))
        self.assertIsNone(self.check_pair(self.a,self.b,'remove_object'))
        self.rules.clear()
        self.assertIsNone(self.check_pair(self.a,self.b))

    def test_envelope_catches_old_halo(self):
        record = z._Document(self.a).records[0]
        with self.assertRaises(z.ZoneError):
            z._shape(record)
        shape = z._kerb_envelope(record)
        self.assertAlmostEqual(shape.radius,.9)
        self.assertTrue(z._shape_intersects(shape,[(1.8,1),(2,1),(2,2),(1.8,2)]))
        self.assertFalse(z._shape_intersects(shape,[(1.92,1),(2,1),(2,2),(1.92,2)]))
