"""In-memory tests for the M3 plain-washer envelope. No CadQuery."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.m3_washer_dims import (
    BORE_DIAMETER_MM,
    D1_MAX_MM,
    D1_MIN_MM,
    D2_MAX_MM,
    D2_MIN_MM,
    H_MAX_MM,
    H_MIN_MM,
    H_NOM_MM,
    OUTSIDE_DIAMETER_MM,
    THICKNESS_MM,
    M3Washer,
    make_m3_washer,
    volume_mm3,
)


class M3WasherDimsTests(unittest.TestCase):
    def test_cited_table_and_maximum_material_envelope(self):
        # ISO 7089:2000 Table 1, nominal size 3.
        self.assertEqual(D1_MIN_MM, 3.2)
        self.assertEqual(D1_MAX_MM, 3.38)
        self.assertEqual(D2_MIN_MM, 6.64)
        self.assertEqual(D2_MAX_MM, 7.0)
        self.assertEqual(H_NOM_MM, 0.5)
        self.assertEqual(H_MIN_MM, 0.45)
        self.assertEqual(H_MAX_MM, 0.55)
        self.assertLess(D1_MIN_MM, D1_MAX_MM)
        self.assertLess(D2_MIN_MM, D2_MAX_MM)
        self.assertLess(H_MIN_MM, H_NOM_MM)
        self.assertLess(H_NOM_MM, H_MAX_MM)
        # d1 nominal is the minimum. d2 nominal is the maximum.
        # Thickness uses h max, which is thicker than h nominal.
        self.assertEqual(BORE_DIAMETER_MM, D1_MIN_MM)
        self.assertEqual(OUTSIDE_DIAMETER_MM, D2_MAX_MM)
        self.assertEqual(THICKNESS_MM, H_MAX_MM)
        spec = make_m3_washer()
        self.assertIsInstance(spec, M3Washer)
        self.assertEqual(
            (spec.bore_diameter_mm, spec.outside_diameter_mm, spec.thickness_mm),
            (3.2, 7.0, 0.55),
        )
        self.assertLess(spec.bore_diameter_mm, spec.outside_diameter_mm)
        outer = math.pi * (3.5 ** 2) * 0.55
        bore = math.pi * (1.6 ** 2) * 0.55
        self.assertAlmostEqual(volume_mm3(spec), outer - bore)
        with self.assertRaises(AttributeError):
            setattr(spec, "thickness_mm", 0.5)

    def test_import_does_not_import_kernel(self):
        loaded_before = "cadquery" in sys.modules
        import m3_washer

        self.assertTrue(callable(m3_washer.create_m3_washer))
        if not loaded_before:
            self.assertNotIn("cadquery", sys.modules)
