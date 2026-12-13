"""In-memory tests for the M3 counterbored plate. No CadQuery."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.counterbore_dims import (
    DEFAULT_DEPTH_CLEARANCE_MM,
    DEFAULT_HOLE_X_MM,
    DEFAULT_HOLE_Y_MM,
    DEFAULT_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM,
    DEFAULT_RADIAL_CLEARANCE_MM,
    THROUGH_DIAMETER_MM,
    Counterbore,
    CounterboreDenyCode,
    counterbore_deny_message,
    make_counterbore,
    volume_mm3,
)
from cq_artifacts.m3_shcs_dims import HEAD_DIAMETER_MM, HEAD_HEIGHT_MM
from cq_artifacts.outcome import Err, Ok
from cq_artifacts.through_hole_dims import DEFAULT_HOLE_DIAMETER_MM


def _defaults(**overrides):
    args = {
        "length": DEFAULT_PLATE_LENGTH_MM,
        "width": DEFAULT_PLATE_WIDTH_MM,
        "thickness": DEFAULT_PLATE_THICKNESS_MM,
        "hole_x": DEFAULT_HOLE_X_MM,
        "hole_y": DEFAULT_HOLE_Y_MM,
        "radial_clearance": DEFAULT_RADIAL_CLEARANCE_MM,
        "depth_clearance": DEFAULT_DEPTH_CLEARANCE_MM,
    }
    args.update(overrides)
    return (
        args["length"],
        args["width"],
        args["thickness"],
        args["hole_x"],
        args["hole_y"],
        args["radial_clearance"],
        args["depth_clearance"],
    )


class CounterboreDimsTests(unittest.TestCase):
    def test_default_pocket_is_the_iso_4762_head_envelope(self):
        self.assertEqual(THROUGH_DIAMETER_MM, DEFAULT_HOLE_DIAMETER_MM)
        self.assertEqual(THROUGH_DIAMETER_MM, 3.4)
        self.assertEqual(HEAD_DIAMETER_MM, 5.5)
        self.assertEqual(HEAD_HEIGHT_MM, 3.0)
        self.assertEqual(
            (DEFAULT_RADIAL_CLEARANCE_MM, DEFAULT_DEPTH_CLEARANCE_MM),
            (0.0, 0.0),
        )
        # 20×20×6 mm is a demo plate, not a size from a standard.
        self.assertEqual(
            (
                DEFAULT_PLATE_LENGTH_MM,
                DEFAULT_PLATE_WIDTH_MM,
                DEFAULT_PLATE_THICKNESS_MM,
            ),
            (20.0, 20.0, 6.0),
        )
        self.assertEqual((DEFAULT_HOLE_X_MM, DEFAULT_HOLE_Y_MM), (0.0, 0.0))
        found = make_counterbore(*_defaults())
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertIsInstance(spec, Counterbore)
        self.assertEqual(spec.through_diameter_mm, 3.4)
        self.assertEqual(spec.counterbore_diameter_mm, 5.5)
        self.assertEqual(spec.counterbore_depth_mm, 3.0)
        self.assertGreater(spec.counterbore_diameter_mm, spec.through_diameter_mm)
        self.assertLess(spec.counterbore_depth_mm, spec.thickness_mm)
        plate = 20.0 * 20.0 * 6.0
        through = math.pi * (1.7 ** 2) * 6.0
        annulus = math.pi * (2.75 ** 2 - 1.7 ** 2) * 3.0
        self.assertAlmostEqual(volume_mm3(spec), plate - through - annulus)
        with self.assertRaises(AttributeError):
            setattr(spec, "counterbore_diameter_mm", 6)

    def test_fdm_clearance_grows_the_pocket_past_the_head_envelope(self):
        found = make_counterbore(*_defaults(radial_clearance=0.25, depth_clearance=0.2))
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertEqual(spec.radial_clearance_mm, 0.25)
        self.assertEqual(spec.depth_clearance_mm, 0.2)
        self.assertEqual(spec.counterbore_diameter_mm, HEAD_DIAMETER_MM + 0.5)
        self.assertEqual(spec.counterbore_depth_mm, HEAD_HEIGHT_MM + 0.2)
        self.assertGreater(spec.counterbore_diameter_mm, spec.through_diameter_mm)
        self.assertLess(spec.counterbore_depth_mm, spec.thickness_mm)

    def test_offset_hole_keeps_the_same_volume(self):
        centred = make_counterbore(*_defaults())
        offset = make_counterbore(*_defaults(hole_x=4, hole_y=-2))
        self.assertIsInstance(centred, Ok)
        self.assertIsInstance(offset, Ok)
        self.assertEqual(volume_mm3(centred.value), volume_mm3(offset.value))
        self.assertEqual((offset.value.hole_x_mm, offset.value.hole_y_mm), (4.0, -2.0))

    def test_hole_near_the_edge_is_accepted_until_it_touches(self):
        inside = make_counterbore(*_defaults(hole_x=7.0))
        self.assertIsInstance(inside, Ok)
        touching = make_counterbore(*_defaults(hole_x=7.25))
        self.assertIsInstance(touching, Err)
        self.assertIs(touching.error.code, CounterboreDenyCode.DOES_NOT_FIT)
        self.assertEqual(touching.error.field, "hole_x")

    def test_deny_codes_in_field_order(self):
        cases = (
            ({"length": "nope"}, "length", CounterboreDenyCode.NOT_A_NUMBER),
            ({"length": True}, "length", CounterboreDenyCode.NOT_A_NUMBER),
            ({"length": float("nan")}, "length", CounterboreDenyCode.NON_FINITE),
            ({"width": float("inf")}, "width", CounterboreDenyCode.NON_FINITE),
            ({"thickness": 0}, "thickness", CounterboreDenyCode.NON_POSITIVE),
            ({"thickness": -1}, "thickness", CounterboreDenyCode.NON_POSITIVE),
            ({"hole_x": None}, "hole_x", CounterboreDenyCode.NOT_A_NUMBER),
            ({"hole_y": float("nan")}, "hole_y", CounterboreDenyCode.NON_FINITE),
            ({"radial_clearance": "nope"}, "radial_clearance", CounterboreDenyCode.NOT_A_NUMBER),
            ({"radial_clearance": True}, "radial_clearance", CounterboreDenyCode.NOT_A_NUMBER),
            (
                {"radial_clearance": float("nan")},
                "radial_clearance",
                CounterboreDenyCode.NON_FINITE,
            ),
            ({"radial_clearance": -0.1}, "radial_clearance", CounterboreDenyCode.NEGATIVE),
            ({"depth_clearance": -1}, "depth_clearance", CounterboreDenyCode.NEGATIVE),
            ({"length": 5}, "radial_clearance", CounterboreDenyCode.DOES_NOT_FIT),
            ({"radial_clearance": 10}, "radial_clearance", CounterboreDenyCode.DOES_NOT_FIT),
            ({"hole_x": 8}, "hole_x", CounterboreDenyCode.DOES_NOT_FIT),
            ({"hole_y": -8}, "hole_y", CounterboreDenyCode.DOES_NOT_FIT),
            ({"thickness": 3}, "depth_clearance", CounterboreDenyCode.DOES_NOT_FIT),
            ({"depth_clearance": 3}, "depth_clearance", CounterboreDenyCode.DOES_NOT_FIT),
        )
        for overrides, field, code in cases:
            with self.subTest(overrides=overrides):
                found = make_counterbore(*_defaults(**overrides))
                self.assertIsInstance(found, Err)
                self.assertIs(found.error.code, code)
                self.assertEqual(found.error.field, field)

    def test_deny_message(self):
        found = make_counterbore(*_defaults(depth_clearance=3))
        self.assertIsInstance(found, Err)
        self.assertEqual(
            counterbore_deny_message(found.error),
            "counterbore depth_clearance 3 is does_not_fit",
        )

    def test_create_counterbore_deny_does_not_import_kernel(self):
        loaded_before = "cadquery" in sys.modules
        from counterbore import create_counterbore

        with self.assertRaises(ValueError) as caught:
            create_counterbore(thickness=3)
        self.assertEqual(
            str(caught.exception),
            "counterbore depth_clearance 0.0 is does_not_fit",
        )
        if not loaded_before:
            self.assertNotIn("cadquery", sys.modules)
