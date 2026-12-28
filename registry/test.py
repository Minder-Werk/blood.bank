import json
import unittest
import bank


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.db = bank.connect()
        self.addCleanup(self.db.close)

    def call(self,op,query,**args):
        return bank.handle(self.db,dict(op=op,query=query,**args))

    def test_inventory(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM observed').fetchone()[0],1820)
        self.assertIn('snake_case',self.call('rule','What goes in a name'))
        self.assertFalse(self.db.execute('SELECT * FROM proposals JOIN observed USING(function_name)').fetchone())
        self.assertEqual(self.db.execute('SELECT count(*) FROM proposals').fetchone()[0],2888)

    def test_cache(self):
        path = 'std.Map.get_view'
        hit, = self.call('resolve',path)
        self.assertIsNone(self.call('resolve',path,known=hit[1]))
        self.assertEqual([hit],self.call('resolve',path,known='stale'))
        self.assertIn('Option<view V>',self.call('detail',hit[1])['signature'])
        self.assertEqual(self.call('resolve','missing_fn'),[])
        self.assertLessEqual(len(json.dumps(self.call('resolve','new'))),320)

    def test_proposal(self):
        args = dict(op='claim',agent='demo',description='Heartbeat gap',path='blood.trace.pulse_gap')
        self.assertIn('pulse_gap',self.call('suggest','pulse_gap'))
        receipt = bank.handle(self.db,args)['receipt']
        self.assertNotIn('pulse_gap',self.call('suggest','pulse_gap'))
        bank.handle(self.db,dict(args,op='release',receipt=receipt))
        self.assertIn('pulse_gap',self.call('suggest','pulse_gap'))
