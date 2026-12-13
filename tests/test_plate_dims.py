"""In-memory tests for the mounting plate. No CadQuery."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.outcome import Err, Ok
from cq_artifacts.plate_dims import (
    DEFAULT_HOLE_DIAMETER_MM,
    DEFAULT_LENGTH_MM,
    DEFAULT_NX,
    DEFAULT_NY,
    DEFAULT_PITCH_X_MM,
    DEFAULT_PITCH_Y_MM,
    DEFAULT_THICKNESS_MM,
    DEFAULT_WIDTH_MM,
    Plate,
    PlateDenyCode,
    edge_margin_mm,
    hole_axis_offsets_mm,
    make_plate,
    plate_deny_message,
    volume_mm3,
)
from cq_artifacts.through_hole_dims import DEFAULT_HOLE_DIAMETER_MM as THROUGH_HOLE_MM


def _defaults(**overrides):
    args = {
        "length": DEFAULT_LENGTH_MM,
        "width": DEFAULT_WIDTH_MM,
        "thickness": DEFAULT_THICKNESS_MM,
        "nx": DEFAULT_NX,
        "ny": DEFAULT_NY,
        "pitch_x": DEFAULT_PITCH_X_MM,
        "pitch_y": DEFAULT_PITCH_Y_MM,
        "hole_diameter": DEFAULT_HOLE_DIAMETER_MM,
    }
    args.update(overrides)
    return (
        args["length"],
        args["width"],
        args["thickness"],
        args["nx"],
        args["ny"],
        args["pitch_x"],
        args["pitch_y"],
        args["hole_diameter"],
    )


class PlateDimsTests(unittest.TestCase):
    def test_default_reuses_iso_273_and_a_demo_grid(self):
        self.assertIs(DEFAULT_HOLE_DIAMETER_MM, THROUGH_HOLE_MM)
        self.assertEqual(DEFAULT_HOLE_DIAMETER_MM, 3.4)
        # 40×40×4 mm and the 20 mm pitch are a demo, not a size from a standard.
        self.assertEqual(
            (DEFAULT_LENGTH_MM, DEFAULT_WIDTH_MM, DEFAULT_THICKNESS_MM),
            (40.0, 40.0, 4.0),
        )
        self.assertEqual((DEFAULT_NX, DEFAULT_NY), (2, 2))
        self.assertEqual((DEFAULT_PITCH_X_MM, DEFAULT_PITCH_Y_MM), (20.0, 20.0))
        found = make_plate(*_defaults())
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertIsInstance(spec, Plate)
        self.assertEqual(spec.hole_diameter_mm, 3.4)
        self.assertEqual(hole_axis_offsets_mm(spec.nx, spec.pitch_x_mm), (-10.0, 10.0))
        self.assertEqual(hole_axis_offsets_mm(spec.ny, spec.pitch_y_mm), (-10.0, 10.0))
        self.assertGreater(edge_margin_mm(spec.length_mm, spec.nx, spec.pitch_x_mm, spec.hole_diameter_mm), 0.0)
        self.assertGreater(edge_margin_mm(spec.width_mm, spec.ny, spec.pitch_y_mm, spec.hole_diameter_mm), 0.0)
        plate = 40.0 * 40.0 * 4.0
        hole = math.pi * (1.7 ** 2) * 4.0
        self.assertAlmostEqual(volume_mm3(spec), plate - 4.0 * hole)
        with self.assertRaises(AttributeError):
            setattr(spec, "hole_diameter_mm", 4.0)

    def test_offsets_stay_centred(self):
        self.assertEqual(hole_axis_offsets_mm(1, 99.0), (0.0,))
        self.assertEqual(hole_axis_offsets_mm(3, 10.0), (-10.0, 0.0, 10.0))
        self.assertEqual(hole_axis_offsets_mm(4, 8.0), (-12.0, -4.0, 4.0, 12.0))

    def test_single_hole_ignores_pitch_for_placement(self):
        found = make_plate(*_defaults(nx=1, ny=1, pitch_x=0.2, pitch_y=0.2))
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertEqual((spec.nx, spec.ny), (1, 1))
        self.assertEqual(hole_axis_offsets_mm(spec.nx, spec.pitch_x_mm), (0.0,))
        plate = 40.0 * 40.0 * 4.0
        hole = math.pi * (1.7 ** 2) * 4.0
        self.assertAlmostEqual(volume_mm3(spec), plate - hole)

    def test_row_volume_counts_every_hole(self):
        found = make_plate(*_defaults(nx=3, ny=1, pitch_x=12.0, pitch_y=1.0))
        self.assertIsInstance(found, Ok)
        spec = found.value
        plate = 40.0 * 40.0 * 4.0
        hole = math.pi * (1.7 ** 2) * 4.0
        self.assertAlmostEqual(volume_mm3(spec), plate - 3.0 * hole)
        self.assertEqual(hole_axis_offsets_mm(3, 12.0), (-12.0, 0.0, 12.0))

    def test_pitch_must_clear_the_hole_and_the_edge_margin_is_strict(self):
        touching_pitch = make_plate(*_defaults(pitch_x=3.4))
        self.assertIsInstance(touching_pitch, Err)
        self.assertIs(touching_pitch.error.code, PlateDenyCode.DOES_NOT_FIT)
        self.assertEqual(touching_pitch.error.field, "pitch_x")
        clear_pitch = make_plate(*_defaults(pitch_x=3.5))
        self.assertIsInstance(clear_pitch, Ok)

        # Outer hole centre is at 10 mm and the radius is 1.7 mm, so 23 mm
        # cuts the hole and 24 mm leaves a positive margin.
        self.assertLessEqual(edge_margin_mm(23.0, 2, 20.0, 3.4), 0.0)
        on_the_edge = make_plate(*_defaults(length=23))
        self.assertIsInstance(on_the_edge, Err)
        self.assertEqual(on_the_edge.error.field, "length")
        self.assertGreater(edge_margin_mm(24.0, 2, 20.0, 3.4), 0.0)
        inside = make_plate(*_defaults(length=24))
        self.assertIsInstance(inside, Ok)

    def test_deny_codes_in_field_order(self):
        cases = (
            ({"length": "nope"}, "length", PlateDenyCode.NOT_A_NUMBER),
            ({"length": True}, "length", PlateDenyCode.NOT_A_NUMBER),
            ({"length": float("nan")}, "length", PlateDenyCode.NON_FINITE),
            ({"width": float("inf")}, "width", PlateDenyCode.NON_FINITE),
            ({"thickness": 0}, "thickness", PlateDenyCode.NON_POSITIVE),
            ({"thickness": -1}, "thickness", PlateDenyCode.NON_POSITIVE),
            ({"nx": "nope"}, "nx", PlateDenyCode.NOT_A_NUMBER),
            ({"nx": True}, "nx", PlateDenyCode.NOT_A_NUMBER),
            ({"nx": float("nan")}, "nx", PlateDenyCode.NON_FINITE),
            ({"nx": 2.0}, "nx", PlateDenyCode.NOT_AN_INTEGER),
            ({"nx": 0}, "nx", PlateDenyCode.NON_POSITIVE),
            ({"nx": -3}, "nx", PlateDenyCode.NON_POSITIVE),
            ({"ny": 1.5}, "ny", PlateDenyCode.NOT_AN_INTEGER),
            ({"ny": 0}, "ny", PlateDenyCode.NON_POSITIVE),
            ({"pitch_x": "nope"}, "pitch_x", PlateDenyCode.NOT_A_NUMBER),
            ({"pitch_x": True}, "pitch_x", PlateDenyCode.NOT_A_NUMBER),
            ({"pitch_x": float("nan")}, "pitch_x", PlateDenyCode.NON_FINITE),
            ({"pitch_x": 0}, "pitch_x", PlateDenyCode.NON_POSITIVE),
            ({"pitch_x": -1}, "pitch_x", PlateDenyCode.NON_POSITIVE),
            ({"pitch_y": float("inf")}, "pitch_y", PlateDenyCode.NON_FINITE),
            ({"pitch_y": 0}, "pitch_y", PlateDenyCode.NON_POSITIVE),
            ({"hole_diameter": "nope"}, "hole_diameter", PlateDenyCode.NOT_A_NUMBER),
            ({"hole_diameter": True}, "hole_diameter", PlateDenyCode.NOT_A_NUMBER),
            ({"hole_diameter": float("nan")}, "hole_diameter", PlateDenyCode.NON_FINITE),
            ({"hole_diameter": 0}, "hole_diameter", PlateDenyCode.NON_POSITIVE),
            ({"hole_diameter": -1}, "hole_diameter", PlateDenyCode.NON_POSITIVE),
            ({"pitch_x": 3.4}, "pitch_x", PlateDenyCode.DOES_NOT_FIT),
            ({"pitch_y": 3.4}, "pitch_y", PlateDenyCode.DOES_NOT_FIT),
            ({"nx": 1, "ny": 1, "hole_diameter": 40}, "hole_diameter", PlateDenyCode.DOES_NOT_FIT),
            ({"length": 20}, "length", PlateDenyCode.DOES_NOT_FIT),
            ({"nx": 1, "width": 20}, "width", PlateDenyCode.DOES_NOT_FIT),
            ({"length": -1, "nx": "nope"}, "length", PlateDenyCode.NON_POSITIVE),
            ({"nx": 0, "hole_diameter": "nope"}, "nx", PlateDenyCode.NON_POSITIVE),
        )
        for overrides, field, code in cases:
            with self.subTest(overrides=overrides):
                found = make_plate(*_defaults(**overrides))
                self.assertIsInstance(found, Err)
                self.assertIs(found.error.code, code)
                self.assertEqual(found.error.field, field)

    def test_deny_message(self):
        found = make_plate(*_defaults(length=20))
        self.assertIsInstance(found, Err)
        self.assertEqual(
            plate_deny_message(found.error),
            "plate length 20 is does_not_fit",
        )

    def test_create_plate_deny_does_not_import_kernel(self):
        loaded_before = "cadquery" in sys.modules
        from plate import create_plate

        with self.assertRaises(ValueError) as caught:
            create_plate(nx=0)
        self.assertEqual(str(caught.exception), "plate nx 0 is non_positive")
        if not loaded_before:
            self.assertNotIn("cadquery", sys.modules)
