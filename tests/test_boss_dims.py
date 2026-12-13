"""In-memory tests for the mounting boss. No CadQuery."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.boss_dims import (
    DEFAULT_BOSS_DIAMETER_MM,
    DEFAULT_BOSS_HEIGHT_MM,
    DEFAULT_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM,
    HOLE_DIAMETER_MM,
    MIN_BLIND_FLOOR_MM,
    Boss,
    BossDenyCode,
    boss_deny_message,
    cut_depth_mm,
    make_boss,
    stack_height_mm,
    volume_mm3,
)
from cq_artifacts.m3_washer_dims import D2_MAX_MM
from cq_artifacts.outcome import Err, Ok
from cq_artifacts.through_hole_dims import DEFAULT_HOLE_DIAMETER_MM


def _defaults(**overrides):
    args = {
        "boss_diameter": DEFAULT_BOSS_DIAMETER_MM,
        "boss_height": DEFAULT_BOSS_HEIGHT_MM,
        "hole_diameter": HOLE_DIAMETER_MM,
        "plate_length": DEFAULT_PLATE_LENGTH_MM,
        "plate_width": DEFAULT_PLATE_WIDTH_MM,
        "plate_thickness": DEFAULT_PLATE_THICKNESS_MM,
        "hole_depth": None,
    }
    args.update(overrides)
    return (
        args["boss_diameter"],
        args["boss_height"],
        args["hole_diameter"],
        args["plate_length"],
        args["plate_width"],
        args["plate_thickness"],
        args["hole_depth"],
    )


class BossDimsTests(unittest.TestCase):
    def test_default_is_a_demo_boss_over_the_iso_washer(self):
        self.assertIs(HOLE_DIAMETER_MM, DEFAULT_HOLE_DIAMETER_MM)
        self.assertEqual(HOLE_DIAMETER_MM, 3.4)
        self.assertEqual(D2_MAX_MM, 7.0)
        # 8×6 mm boss and 20×20×3 mm plate are a demo, not a size from a standard.
        self.assertEqual((DEFAULT_BOSS_DIAMETER_MM, DEFAULT_BOSS_HEIGHT_MM), (8.0, 6.0))
        self.assertGreaterEqual(DEFAULT_BOSS_DIAMETER_MM, D2_MAX_MM)
        self.assertEqual(
            (
                DEFAULT_PLATE_LENGTH_MM,
                DEFAULT_PLATE_WIDTH_MM,
                DEFAULT_PLATE_THICKNESS_MM,
            ),
            (20.0, 20.0, 3.0),
        )
        found = make_boss(*_defaults())
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertIsInstance(spec, Boss)
        self.assertIsNone(spec.hole_depth_mm)
        self.assertEqual(stack_height_mm(spec), 9.0)
        self.assertEqual(cut_depth_mm(spec), 9.0)
        self.assertGreater(spec.boss_diameter_mm, spec.hole_diameter_mm)
        self.assertLess(spec.boss_diameter_mm, spec.plate_length_mm)
        self.assertLess(spec.boss_diameter_mm, spec.plate_width_mm)
        plate = 20.0 * 20.0 * 3.0
        boss = math.pi * (4.0 ** 2) * 6.0
        hole = math.pi * (1.7 ** 2) * 9.0
        self.assertAlmostEqual(volume_mm3(spec), plate + boss - hole)
        with self.assertRaises(AttributeError):
            setattr(spec, "boss_diameter_mm", 9.0)

    def test_blind_hole_removes_only_its_depth(self):
        found = make_boss(*_defaults(hole_depth=5))
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertEqual(spec.hole_depth_mm, 5.0)
        self.assertEqual(cut_depth_mm(spec), 5.0)
        self.assertLess(spec.hole_depth_mm, stack_height_mm(spec))
        plate = 20.0 * 20.0 * 3.0
        boss = math.pi * (4.0 ** 2) * 6.0
        hole = math.pi * (1.7 ** 2) * 5.0
        self.assertAlmostEqual(volume_mm3(spec), plate + boss - hole)

    def test_blind_hole_may_enter_the_plate_without_piercing_it(self):
        found = make_boss(*_defaults(hole_depth=8))
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertGreater(spec.hole_depth_mm, spec.boss_height_mm)
        self.assertLess(spec.hole_depth_mm, stack_height_mm(spec))

    def test_edge_and_depth_limits_are_strict(self):
        touching = make_boss(*_defaults(boss_diameter=20))
        self.assertIsInstance(touching, Err)
        self.assertEqual(touching.error.field, "boss_diameter")
        inside = make_boss(*_defaults(boss_diameter=19.9))
        self.assertIsInstance(inside, Ok)
        equal_hole = make_boss(*_defaults(hole_diameter=8))
        self.assertIsInstance(equal_hole, Err)
        self.assertEqual(equal_hole.error.field, "hole_diameter")
        pierced = make_boss(*_defaults(hole_depth=9))
        self.assertIsInstance(pierced, Err)
        self.assertEqual(pierced.error.field, "hole_depth")
        thin = make_boss(*_defaults(hole_depth=8.9))
        self.assertIsInstance(thin, Err)
        self.assertEqual(thin.error.field, "hole_depth")
        exact = make_boss(*_defaults(hole_depth=9 - MIN_BLIND_FLOOR_MM))
        self.assertIsInstance(exact, Ok)

    def test_blind_floor_is_at_least_0_8_mm(self):
        # Non-standard FDM/B-rep floor. Not an ISO dimension. A through hole has no floor.
        self.assertEqual(MIN_BLIND_FLOOR_MM, 0.8)
        through = make_boss(*_defaults(hole_depth=None))
        self.assertIsInstance(through, Ok)
        self.assertIsNone(through.value.hole_depth_mm)
        stack = DEFAULT_PLATE_THICKNESS_MM + DEFAULT_BOSS_HEIGHT_MM
        almost_through = make_boss(*_defaults(hole_depth=stack - 1e-9))
        self.assertIsInstance(almost_through, Err)
        self.assertIs(almost_through.error.code, BossDenyCode.DOES_NOT_FIT)
        self.assertEqual(almost_through.error.field, "hole_depth")
        for floor in (0.79, 0.1):
            with self.subTest(floor=floor):
                found = make_boss(*_defaults(hole_depth=stack - floor))
                self.assertIsInstance(found, Err)
                self.assertEqual(found.error.field, "hole_depth")
        exact = make_boss(*_defaults(hole_depth=stack - MIN_BLIND_FLOOR_MM))
        self.assertIsInstance(exact, Ok)
        self.assertAlmostEqual(
            exact.value.plate_thickness_mm
            + exact.value.boss_height_mm
            - exact.value.hole_depth_mm,
            MIN_BLIND_FLOOR_MM,
        )

    def test_deny_codes_in_field_order(self):
        cases = (
            ({"boss_diameter": "nope"}, "boss_diameter", BossDenyCode.NOT_A_NUMBER),
            ({"boss_diameter": True}, "boss_diameter", BossDenyCode.NOT_A_NUMBER),
            ({"boss_diameter": float("nan")}, "boss_diameter", BossDenyCode.NON_FINITE),
            ({"boss_height": float("inf")}, "boss_height", BossDenyCode.NON_FINITE),
            ({"boss_height": 0}, "boss_height", BossDenyCode.NON_POSITIVE),
            ({"boss_height": -1}, "boss_height", BossDenyCode.NON_POSITIVE),
            ({"hole_diameter": "nope"}, "hole_diameter", BossDenyCode.NOT_A_NUMBER),
            ({"hole_diameter": -1}, "hole_diameter", BossDenyCode.NON_POSITIVE),
            ({"plate_length": 0}, "plate_length", BossDenyCode.NON_POSITIVE),
            ({"plate_width": "nope"}, "plate_width", BossDenyCode.NOT_A_NUMBER),
            ({"plate_width": True}, "plate_width", BossDenyCode.NOT_A_NUMBER),
            ({"plate_thickness": float("nan")}, "plate_thickness", BossDenyCode.NON_FINITE),
            ({"plate_thickness": -2}, "plate_thickness", BossDenyCode.NON_POSITIVE),
            ({"hole_depth": "nope"}, "hole_depth", BossDenyCode.NOT_A_NUMBER),
            ({"hole_depth": True}, "hole_depth", BossDenyCode.NOT_A_NUMBER),
            ({"hole_depth": float("nan")}, "hole_depth", BossDenyCode.NON_FINITE),
            ({"hole_depth": 0}, "hole_depth", BossDenyCode.NON_POSITIVE),
            ({"hole_depth": -2}, "hole_depth", BossDenyCode.NON_POSITIVE),
            ({"hole_diameter": 8}, "hole_diameter", BossDenyCode.DOES_NOT_FIT),
            ({"boss_diameter": 3, "plate_length": 2}, "hole_diameter", BossDenyCode.DOES_NOT_FIT),
            ({"boss_diameter": 20}, "boss_diameter", BossDenyCode.DOES_NOT_FIT),
            ({"plate_length": 8}, "boss_diameter", BossDenyCode.DOES_NOT_FIT),
            ({"plate_width": 8}, "boss_diameter", BossDenyCode.DOES_NOT_FIT),
            ({"hole_depth": 9}, "hole_depth", BossDenyCode.DOES_NOT_FIT),
            ({"hole_depth": 100}, "hole_depth", BossDenyCode.DOES_NOT_FIT),
            ({"boss_diameter": "nope", "hole_depth": 0}, "boss_diameter", BossDenyCode.NOT_A_NUMBER),
        )
        for overrides, field, code in cases:
            with self.subTest(overrides=overrides):
                found = make_boss(*_defaults(**overrides))
                self.assertIsInstance(found, Err)
                self.assertIs(found.error.code, code)
                self.assertEqual(found.error.field, field)

    def test_deny_message(self):
        found = make_boss(*_defaults(hole_depth=9))
        self.assertIsInstance(found, Err)
        self.assertEqual(
            boss_deny_message(found.error),
            "boss hole_depth 9 is does_not_fit",
        )

    def test_create_boss_deny_does_not_import_kernel(self):
        loaded_before = "cadquery" in sys.modules
        from boss import create_boss

        with self.assertRaises(ValueError) as caught:
            create_boss(hole_depth=0)
        self.assertEqual(str(caught.exception), "boss hole_depth 0 is non_positive")
        if not loaded_before:
            self.assertNotIn("cadquery", sys.modules)
