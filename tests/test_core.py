import unittest
from app.retrieval.fusion import fuse
from app.validation.financial import reconcile
from app.validation.answer import validate_answer


class CoreTests(unittest.TestCase):
    def test_fusion(self):
        a = (1, "a", {}, 0.9)
        b = (2, "b", {}, 0.8)
        self.assertEqual(fuse([[a, b], [b]])[0]["id"], 2)

    def test_reconcile(self):
        self.assertTrue(reconcile("100", "60", "40")["passed"])
        self.assertFalse(reconcile("100", "60", "30")["passed"])

    def test_citations(self):
        sources = [{"content": "Revenue 100"}]
        self.assertTrue(validate_answer("Revenue 100 [S1]", sources))
        self.assertFalse(validate_answer("Revenue 200 [S1]", sources))
        self.assertFalse(validate_answer("Revenue 100 [S2]", sources))
