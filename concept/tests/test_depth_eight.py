import unittest

from concept.benchmarks.depth_eight_autopsy import replay


class DepthEightTests(unittest.TestCase):
    def test_registered_chain_executes_on_new_inputs(self):
        for a, b in ((2, 3), (3, 1), (2, 1)):
            with self.subTest(a=a, b=b):
                stages = replay(a, b, True, False)["stages"]
                self.assertEqual(len(stages), 8)
                for stage in stages:
                    self.assertTrue(stage["token"])
                    self.assertTrue(stage["extra_checks"])
                    self.assertLessEqual(stage["evals"], 400)
                    self.assertLessEqual(stage["ops"], 100000)
                links = [prior["token"] in current["calls"]
                         for prior, current in zip(stages, stages[1:])]
                # The 2x+3 family can also derive stage 5 from older definitions.
                self.assertTrue(all(links[:4] + links[5:]))
                if (a, b) != (2, 3):
                    self.assertTrue(links[4])
                self.assertTrue(stages[5]["calls"])
