import concurrent.futures
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from registry.test import RegistryTests

from bank import connect, handle


class TestBank(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / 'bank.sqlite'
        self.db = connect(self.file, True)
        self.addCleanup(self.db.close)
        self.req = dict(op='claim',path='blood.trace.pulse_gap',agent='a',
                        description='Measure time since the last heartbeat.')

    def call(self, **kw):
        return handle(self.db, {**self.req, **kw})

    def test_seed(self):
        db = self.db
        self.assertEqual(db.execute('pragma integrity_check').fetchone()[0], 'ok')
        self.assertFalse(db.execute('pragma foreign_key_check').fetchall())
        self.assertEqual(db.execute('select count(*) from fabric').fetchone()[0],16)
        self.assertEqual(db.execute('select count(*) from names').fetchone()[0],2992)
        self.assertEqual(db.execute('select count(distinct function_name) from vocabulary').fetchone()[0],2973)
        self.assertEqual(self.call(op='search',query='pulse_gap')[0]['function_name'],'pulse_gap')
        with self.assertRaises(FileExistsError):
            connect(self.file, True)

    def test_namespace(self):
        for path in ('blood.bank.get','blood.trace.get'):
            self.assertEqual(self.call(path=path)['status'],'claimed')
        for path in ('blood.bank.bank_get','blood.bank.blood_get','blood..get','blood.bank.Get',
                     'blood.move.get','blood.bank.unknown_fn','blood.bank.get.more'):
            with self.assertRaises(ValueError):
                self.call(path=path)
        with self.assertRaises(ValueError):
            self.call(description=' ')

    def test_competing_writers(self):
        barrier = threading.Barrier(8)
        def run(i):
            db = connect(self.file)
            try:
                barrier.wait(timeout=10)
                return handle(db,dict(self.req,agent=str(i)))['status']
            except ValueError as exc:
                return str(exc)
            finally:
                db.close()
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            outcomes = list(pool.map(run,range(8)))
        self.assertEqual(outcomes.count('claimed'),1)
        self.assertEqual(outcomes.count('path unavailable'),7)

    def test_ownership(self):
        receipt = self.call()['receipt']
        with self.assertRaises(ValueError):
            self.call(op='release',agent='b',receipt=receipt)
        with self.assertRaises(ValueError):
            self.call(op='release',receipt='wrong')
        self.call(op='renew',receipt=receipt,ttl=60)
        self.assertEqual(self.call(op='release',receipt=receipt)['status'],'released')
        self.assertEqual(self.call(op='status')['status'],'available')
        self.call(agent='b')
        with self.assertRaises(ValueError):
            self.call(op='renew',receipt=receipt)
        self.assertNotIn(receipt,json.dumps(self.call(op='history')))

    def test_expiry(self):
        receipt = self.call()['receipt']
        self.db.execute('update claims set started=1,expires=2')
        self.db.commit()
        self.assertEqual(self.call(op='status')['status'],'available')
        self.call(agent='b')
        self.assertEqual(self.call(op='history')[0]['status'],'expired')
        with self.assertRaises(ValueError):
            self.call(op='release',receipt=receipt)

    def test_register(self):
        receipt = self.call()['receipt']
        args = dict(op='register',receipt=receipt,source='example/src/trace.blood#pulse_gap')
        with self.assertRaises(ValueError):
            self.call(**args, signature='fn wrong()')
        self.call(**args, signature='pub fn pulse_gap() -> u64')
        with self.assertRaises(ValueError):
            self.call(agent='b')
        self.assertEqual(self.db.execute('select count(*) from bindings').fetchone()[0],1)
        self.assertEqual(self.call(op='status')['status'],'registered')

    def test_reuse(self):
        self.call()
        hits = self.call(op='lookup', query='heartbeat')
        self.assertEqual(hits[0]['path'],self.req['path'])
        self.assertNotIn('receipt_hash',hits[0])

    def test_declaration_is_not_proof(self):
        for path,fn in [('blood.trace.pulse_gap','pulse_gap'),('blood.trace.pulse_width','pulse_width')]:
            receipt = self.call(path=path)['receipt']
            result = self.call(op='register',path=path,receipt=receipt,
                               source='nonexistent.blood',signature=f'fn {fn}() -> UnknownType')
            self.assertEqual(result['evidence'],'unverified')
        self.assertEqual(len(self.call(op='lookup',query='heartbeat')),2)

    def test_stdio(self):
        proc = subprocess.run([sys.executable,str(Path(__file__).with_name('bank.py')),
                               '--serve','--db',str(self.file)],
                              input='bad json\n'+json.dumps(self.req)+'\n',
                              capture_output=True,text=True,check=True)
        a,b = map(json.loads,proc.stdout.splitlines())
        self.assertFalse(a['ok'])
        self.assertTrue(b['ok'])
        self.assertEqual(self.call(op='status')['status'],'claimed')


if __name__ == '__main__':
    unittest.main()
