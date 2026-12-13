"""In-memory tests for cylinder extents. No CadQuery."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.cylinder_dims import (
    DEFAULT_DIAMETER_MM,
    DEFAULT_HEIGHT_MM,
    Cylinder,
    CylinderDenyCode,
    cylinder_deny_message,
    make_cylinder,
    volume_mm3,
)
from cq_artifacts.outcome import Err, Ok


class CylinderDimsTests(unittest.TestCase):
    def test_default_extent_is_a_demo_blank(self):
        # 10×10 mm is a demo blank, not a size from a standard.
        self.assertEqual((DEFAULT_DIAMETER_MM, DEFAULT_HEIGHT_MM), (10.0, 10.0))
        found = make_cylinder(DEFAULT_DIAMETER_MM, DEFAULT_HEIGHT_MM)
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertIsInstance(spec, Cylinder)
        self.assertEqual((spec.diameter_mm, spec.height_mm), (10.0, 10.0))
        self.assertAlmostEqual(volume_mm3(spec), math.pi * 25.0 * 10.0)
        with self.assertRaises(AttributeError):
            setattr(spec, "diameter_mm", 12)

    def test_accepts_ints_and_computes_volume(self):
        found = make_cylinder(2, 4)
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertEqual((spec.diameter_mm, spec.height_mm), (2.0, 4.0))
        self.assertAlmostEqual(volume_mm3(spec), math.pi * 4.0)

    def test_deny_codes_in_field_order(self):
        cases = (
            (("nope", 1), "diameter", CylinderDenyCode.NOT_A_NUMBER),
            ((True, 1), "diameter", CylinderDenyCode.NOT_A_NUMBER),
            ((float("nan"), 1), "diameter", CylinderDenyCode.NON_FINITE),
            ((1, float("inf")), "height", CylinderDenyCode.NON_FINITE),
            ((1, 0), "height", CylinderDenyCode.NON_POSITIVE),
            ((1, -2), "height", CylinderDenyCode.NON_POSITIVE),
            ((-1, float("nan")), "diameter", CylinderDenyCode.NON_POSITIVE),
            ((0, -2), "diameter", CylinderDenyCode.NON_POSITIVE),
        )
        for args, field, code in cases:
            with self.subTest(args=args):
                found = make_cylinder(*args)
                self.assertIsInstance(found, Err)
                self.assertIs(found.error.code, code)
                self.assertEqual(found.error.field, field)
                expected = args[{"diameter": 0, "height": 1}[field]]
                if isinstance(expected, float) and math.isnan(expected):
                    self.assertIsInstance(found.error.value, float)
                    self.assertTrue(math.isnan(found.error.value))
                else:
                    self.assertEqual(found.error.value, expected)

    def test_deny_message(self):
        found = make_cylinder(-1, 10)
        self.assertIsInstance(found, Err)
        self.assertEqual(
            cylinder_deny_message(found.error),
            "cylinder diameter -1 is non_positive",
        )

    def test_create_cylinder_deny_does_not_import_kernel(self):
        loaded_before = "cadquery" in sys.modules
        from cylinder import create_cylinder

        with self.assertRaises(ValueError) as caught:
            create_cylinder(diameter=0)
        self.assertEqual(str(caught.exception), "cylinder diameter 0 is non_positive")
        if not loaded_before:
            self.assertNotIn("cadquery", sys.modules)
