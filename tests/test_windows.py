import unittest
from src.windows import SCENES, blocked, windows


class WindowTests(unittest.TestCase):
    def test_time_and_split_integrity(self):
        rows = windows()
        seen = []
        for train, test in blocked(rows):
            seen.extend(test)
            for ids in (train, test):
                self.assertEqual({rows[i].scene for i in ids}, set(SCENES))
            for i in test:
                w = rows[i]
                self.assertGreaterEqual(w.start, 30)
                self.assertLessEqual(w.stop, 300)
                self.assertEqual(len(w.bins), 15)
                for j in train:
                    v = rows[j]
                    if v.scene == w.scene:
                        self.assertGreaterEqual(max(v.start - w.stop, w.start - v.stop), 15)
        self.assertEqual(sorted(seen), list(range(len(rows))))
