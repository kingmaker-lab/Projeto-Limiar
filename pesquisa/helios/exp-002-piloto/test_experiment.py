"""Use the functional cloud block as an archived fixture. No hardware run."""
import json
import unittest
from pathlib import Path

from analyze import analyze, pair, valid, window
from bound import floor_ns
from run import design
from trial import MS, STEP, TARGET


class Contract(unittest.TestCase):
    def setUp(self):
        self.folder = Path(__file__).resolve().parent/'cloud'/'smoke'
        self.raw = list(map(json.loads,(self.folder/'raw.jsonl').read_text().splitlines()))
        self.fast = next(r for r in self.raw if r['protected'] and r['fault'] and not r['cap'])
        self.capped = next(r for r in self.raw if r['fault'] and r['cap']==150)
        self.control = next(r for r in self.raw if not r['fault'] and not r['cap'])

    def reject(self,r):
        with self.assertRaises(ValueError):
            valid(r,4,'cloud')

    def test_smoke(self):
        p,s = analyze(self.folder)
        self.assertEqual((len(p),s['positive_extra'],s['protected_retries']), (3,[61],3))

    def test_balance(self):
        order = list(design(20270101,6))[1:]
        for j in range(6):
            self.assertEqual(len({(r['cap'],r['fault']) for r in order[j::6]}), 6)
            self.assertEqual(len({(r['cap'],r['fault']) for r in order[6*j:6*j+6]}), 6)

    def test_missing_or_duplicate(self):
        self.reject(dict(self.fast,extra=[61]))
        self.reject(dict(self.fast,missing=[[12,'pedido-0012']]))
        self.reject(dict(self.raw[0],extra=[]))

    def test_replay_id(self):
        self.fast['sent'][TARGET][1] = TARGET+1
        self.reject(self.fast)

    def test_failed_write(self):
        self.fast['ack'][TARGET-1][2] = 1
        self.reject(self.fast)

    def test_first_empty(self):
        self.reject(dict(self.fast,empty_ns=self.fast['ack'][-1][0]))

    def test_bad_cap(self):
        self.reject(dict(self.fast, cap=150))

    def test_backlog(self):
        self.reject(dict(self.capped,q_ready=self.capped['q_restart']))

    def test_thermal(self):
        with self.assertRaises(ValueError):
            valid(dict(self.fast,preflight=[{'TCPU':78}],idle_fraction=.88,
                       thermal=[[.1,{'TCPU':85}]]),4,'n4020')

    def test_minimum_count(self):
        self.assertEqual(window(self.control,self.fast,0,99),(None,)*3)
        self.assertIsNotNone(window(self.control,self.fast,0,100)[0])
        self.assertIsNone(window(self.control,self.fast,3700,4700)[0])

    def test_censor(self):
        cutoff = (len(self.fast['arrival_ns'])-1)*STEP
        p = pair(self.control,dict(self.fast,empty_ns=cutoff),1000)
        self.assertTrue(p['censored'])
        self.assertIsNone(p['delta_p95_ms'])
        self.assertIsNone(p['drain_ms'])
        self.assertIsNotNone(p['fixed_delta_ms'])

    def test_floor(self):
        self.assertEqual(floor_ns(900*MS,200,400),290*MS + 5*MS)
        self.assertIsNone(floor_ns(1693*MS,200,200))


if __name__=='__main__':
    unittest.main()
