"""Content coverage, review freshness and audit regression tests."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'build'))
import math_quality as qa


class MathQuality(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = qa.inventory()
        cls.rows = qa.reviews()

    def test_coverage(self):
        self.assertEqual(len(self.items), sum(qa.SIZES.values()))
        self.assertEqual(qa.validate(self.items, self.rows), [])

    def test_missing_extra_stale_or_empty(self):
        k = 'P-E001'
        items = {k: self.items[k]}
        rows = {k: self.rows[k]}
        self.assertTrue(qa.validate(items, {}))
        self.assertTrue(qa.validate({}, rows))
        for field, value in [('ref', 'x'), ('sha256', 'x'), ('status', 'x'), ('evidence', ' ')]:
            self.assertTrue(qa.validate(items, {k: dict(rows[k], **{field: value})}))

    def test_strict(self):
        k = 'S-F001'
        for status in qa.STATUSES:
            result = qa.validate({k: self.items[k]}, {k: dict(self.rows[k], status=status)}, True)
            self.assertEqual(bool(result), status != '通过')

    def test_triangle_feasibility(self):
        # Heron's formula and AM-GM give area <= sqrt(s*(s/3)^3).
        s = 18 / 2
        self.assertLess(math.sqrt(s * (s / 3) ** 3), 16)
        for key, item in self.items.items():
            text = item['data'].get('q', '')
            if '三角形徽标' in text and '>18<' in text and '>16<' in text and '求新徽标' in text:
                self.assertEqual(self.rows[key]['status'], '需修订')
