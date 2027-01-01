import unittest
from read_coverage import summarize, STEP_NS

class Coverage(unittest.TestCase):
    def test_sixty_successes_forty_timeouts(self):
        rows = [[i,i*STEP_NS,i*STEP_NS+1_000_000,i*STEP_NS+10_000_000,'completed'] if i<60
                else [i,i*STEP_NS,i*STEP_NS,None,'timeout'] for i in range(100)]
        d=summarize(rows,100)
        self.assertEqual((d['scheduled'],d['completed'],d['timeout']), (100,60,40))
        self.assertEqual(d['agenda_to_completion_p95_us'], 10000)
        self.assertEqual(d['dispatch_to_completion_p95_us'], 9000)
        self.assertFalse(d['coverage_gate_passed'])
    def test_missing_slot(self):
        with self.assertRaises(ValueError):
            summarize([[0,0,0,1,'completed']],2)
    def test_early_dispatch(self):
        with self.assertRaises(ValueError):
            summarize([[0,0,-1,1,'completed']],1)
    def test_all_states(self):
        rows=[[0,0,1,2,'completed'],[1,STEP_NS,None,None,'unsent'],
              [2,2*STEP_NS,2*STEP_NS,None,'pending'],[3,3*STEP_NS,None,None,'unknown'],
              [4,4*STEP_NS,4*STEP_NS,4*STEP_NS,'error']]
        d=summarize(rows,5)
        self.assertEqual(sum(d[k] for k in ('completed','timeout','error','unsent','pending','unknown')),5)
        self.assertFalse(d['coverage_gate_passed'])
    def test_complete(self):
        rows=[[i,i*STEP_NS,i*STEP_NS+1, i*STEP_NS+2000,'completed'] for i in range(100)]
        d=summarize(rows,100)
        self.assertTrue(d['coverage_gate_passed'])
        self.assertEqual(d['p95_denominator'],100)
    def test_bad_schedule(self):
        with self.assertRaises(ValueError):
            summarize([[1,0,0,1,'completed']],1)
if __name__=='__main__': unittest.main()
