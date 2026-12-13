"""In-memory tests for the ruthex heat-set boss. No CadQuery."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.heatset_boss_dims import (
    DEFAULT_BOSS_DIAMETER_MM,
    DEFAULT_BOSS_HEIGHT_MM,
    DEFAULT_HOLE_DEPTH_MM,
    DEFAULT_HOLE_DIAMETER_MM,
    DEFAULT_INSERT_SERIES,
    DEFAULT_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM,
    MIN_BLIND_FLOOR_MM,
    INSERT_SERIES,
    RUTHEX_RX_M3X5_7,
    HeatsetBoss,
    HeatsetBossDenyCode,
    find_insert_series,
    heatset_boss_deny_message,
    make_heatset_boss,
    radial_wall_mm,
    stack_height_mm,
    volume_mm3,
)
from cq_artifacts.m3_shcs_dims import SHANK_DIAMETER_MM, THREAD_PITCH_MM
from cq_artifacts.outcome import Err, Ok
from cq_artifacts.through_hole_dims import DEFAULT_HOLE_DIAMETER_MM as CLEARANCE_HOLE_MM


def _defaults(**overrides):
    args = {
        "insert_series": DEFAULT_INSERT_SERIES,
        "boss_diameter": DEFAULT_BOSS_DIAMETER_MM,
        "boss_height": DEFAULT_BOSS_HEIGHT_MM,
        "hole_diameter": DEFAULT_HOLE_DIAMETER_MM,
        "hole_depth": DEFAULT_HOLE_DEPTH_MM,
        "plate_length": DEFAULT_PLATE_LENGTH_MM,
        "plate_width": DEFAULT_PLATE_WIDTH_MM,
        "plate_thickness": DEFAULT_PLATE_THICKNESS_MM,
    }
    args.update(overrides)
    return (
        args["insert_series"],
        args["boss_diameter"],
        args["boss_height"],
        args["hole_diameter"],
        args["hole_depth"],
        args["plate_length"],
        args["plate_width"],
        args["plate_thickness"],
    )


class HeatsetBossDimsTests(unittest.TestCase):
    def test_default_is_the_ruthex_rx_m3x5_7_reference(self):
        series = RUTHEX_RX_M3X5_7
        self.assertEqual(DEFAULT_INSERT_SERIES, "ruthex-m3x5.7")
        self.assertIs(find_insert_series(DEFAULT_INSERT_SERIES), series)
        self.assertEqual([item.series_id for item in INSERT_SERIES], ["ruthex-m3x5.7"])
        self.assertEqual(series.thread_designation, "M3x0.5")
        self.assertEqual(SHANK_DIAMETER_MM, 3.0)
        self.assertEqual(THREAD_PITCH_MM, 0.5)
        self.assertEqual(series.knurl_diameter_mm, 4.6)
        self.assertEqual(series.lead_in_diameter_mm, 3.9)
        self.assertEqual(series.install_hole_diameter_mm, 4.0)
        self.assertEqual(series.insert_length_mm, 5.7)
        self.assertEqual(series.depth_allowance_mm, 1.0)
        self.assertEqual(series.min_radial_wall_mm, 1.6)
        self.assertEqual(series.min_hole_depth_mm, 6.7)
        self.assertEqual(series.min_hole_depth_mm, series.insert_length_mm + series.depth_allowance_mm)
        self.assertEqual(series.min_boss_diameter_mm, 7.2)
        self.assertEqual(
            series.min_boss_diameter_mm,
            series.install_hole_diameter_mm + 2.0 * series.min_radial_wall_mm,
        )
        self.assertEqual(DEFAULT_HOLE_DIAMETER_MM, 4.0)
        self.assertNotEqual(DEFAULT_HOLE_DIAMETER_MM, CLEARANCE_HOLE_MM)
        self.assertEqual(DEFAULT_HOLE_DEPTH_MM, series.min_hole_depth_mm)
        self.assertEqual(DEFAULT_BOSS_DIAMETER_MM, series.min_boss_diameter_mm)
        # 20×20×3 mm plate and 7.0 mm boss height are a demo, not from ruthex.
        self.assertEqual(DEFAULT_BOSS_HEIGHT_MM, 7.0)
        self.assertEqual(
            (
                DEFAULT_PLATE_LENGTH_MM,
                DEFAULT_PLATE_WIDTH_MM,
                DEFAULT_PLATE_THICKNESS_MM,
            ),
            (20.0, 20.0, 3.0),
        )
        found = make_heatset_boss(*_defaults())
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertIsInstance(spec, HeatsetBoss)
        self.assertEqual(spec.insert_series, "ruthex-m3x5.7")
        self.assertEqual(spec.hole_diameter_mm, 4.0)
        self.assertEqual(spec.hole_depth_mm, 6.7)
        self.assertEqual(spec.boss_diameter_mm, 7.2)
        self.assertEqual(spec.radial_wall_mm, 1.6)
        self.assertEqual(radial_wall_mm(spec.boss_diameter_mm, spec.hole_diameter_mm), 1.6)
        self.assertGreaterEqual(spec.radial_wall_mm, series.min_radial_wall_mm)
        self.assertGreaterEqual(spec.hole_depth_mm, series.min_hole_depth_mm)
        self.assertLess(spec.hole_depth_mm, stack_height_mm(spec))
        self.assertLess(spec.hole_depth_mm, spec.boss_height_mm)
        self.assertGreater(spec.hole_diameter_mm, series.lead_in_diameter_mm)
        self.assertLess(spec.hole_diameter_mm, series.knurl_diameter_mm)
        plate = 20.0 * 20.0 * 3.0
        boss = math.pi * (3.6 ** 2) * 7.0
        hole = math.pi * (2.0 ** 2) * 6.7
        self.assertAlmostEqual(volume_mm3(spec), plate + boss - hole)
        with self.assertRaises(AttributeError):
            setattr(spec, "hole_diameter_mm", 4.2)

    def test_a_thicker_wall_is_accepted(self):
        found = make_heatset_boss(*_defaults(boss_diameter=10))
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertEqual(spec.radial_wall_mm, 3.0)
        self.assertGreater(spec.radial_wall_mm, RUTHEX_RX_M3X5_7.min_radial_wall_mm)

    def test_a_larger_hole_needs_a_larger_boss(self):
        thin = make_heatset_boss(*_defaults(hole_diameter=4.2))
        self.assertIsInstance(thin, Err)
        self.assertEqual(thin.error.field, "boss_diameter")
        boss_diameter = 4.2 + 2.0 * RUTHEX_RX_M3X5_7.min_radial_wall_mm
        found = make_heatset_boss(*_defaults(hole_diameter=4.2, boss_diameter=boss_diameter))
        self.assertIsInstance(found, Ok)
        self.assertEqual(found.value.radial_wall_mm, RUTHEX_RX_M3X5_7.min_radial_wall_mm)

    def test_depth_and_edge_limits_are_strict(self):
        shallow = make_heatset_boss(*_defaults(hole_depth=6.6))
        self.assertIsInstance(shallow, Err)
        self.assertEqual(shallow.error.field, "hole_depth")
        pierced = make_heatset_boss(*_defaults(hole_depth=10))
        self.assertIsInstance(pierced, Err)
        self.assertEqual(pierced.error.field, "hole_depth")
        flush = make_heatset_boss(
            *_defaults(plate_thickness=3, boss_height=3.7, hole_depth=6.7)
        )
        self.assertIsInstance(flush, Err)
        self.assertEqual(flush.error.field, "hole_depth")
        floored = make_heatset_boss(
            *_defaults(plate_thickness=3, boss_height=4.5, hole_depth=6.7)
        )
        self.assertIsInstance(floored, Ok)
        self.assertAlmostEqual(
            floored.value.plate_thickness_mm + floored.value.boss_height_mm - floored.value.hole_depth_mm,
            MIN_BLIND_FLOOR_MM,
        )
        touching = make_heatset_boss(*_defaults(boss_diameter=20))
        self.assertIsInstance(touching, Err)
        self.assertEqual(touching.error.field, "boss_diameter")

    def test_blind_floor_is_at_least_0_8_mm(self):
        # Non-standard FDM/B-rep floor. Not ISO and not a ruthex figure.
        self.assertEqual(MIN_BLIND_FLOOR_MM, 0.8)
        stack = DEFAULT_PLATE_THICKNESS_MM + DEFAULT_BOSS_HEIGHT_MM
        almost_through = make_heatset_boss(*_defaults(hole_depth=stack - 1e-9))
        self.assertIsInstance(almost_through, Err)
        self.assertIs(almost_through.error.code, HeatsetBossDenyCode.DOES_NOT_FIT)
        self.assertEqual(almost_through.error.field, "hole_depth")
        for floor in (0.79, 0.1):
            with self.subTest(floor=floor):
                found = make_heatset_boss(*_defaults(hole_depth=stack - floor))
                self.assertIsInstance(found, Err)
                self.assertEqual(found.error.field, "hole_depth")
        exact = make_heatset_boss(*_defaults(hole_depth=stack - MIN_BLIND_FLOOR_MM))
        self.assertIsInstance(exact, Ok)
        self.assertAlmostEqual(
            exact.value.plate_thickness_mm + exact.value.boss_height_mm - exact.value.hole_depth_mm,
            MIN_BLIND_FLOOR_MM,
        )

    def test_unknown_series_names_the_known_ids(self):
        found = make_heatset_boss(*_defaults(insert_series="ruthex-m3x5x4-voron"))
        self.assertIsInstance(found, Err)
        self.assertIs(found.error.code, HeatsetBossDenyCode.UNKNOWN_SERIES)
        self.assertEqual(
            heatset_boss_deny_message(found.error),
            "heatset-boss insert_series 'ruthex-m3x5x4-voron' is unknown_series; "
            "known: ruthex-m3x5.7",
        )
        self.assertIsNone(find_insert_series("RX-M3x5.7"))

    def test_deny_codes_in_field_order(self):
        cases = (
            ({"insert_series": None}, "insert_series", HeatsetBossDenyCode.NOT_A_STRING),
            ({"insert_series": 1}, "insert_series", HeatsetBossDenyCode.NOT_A_STRING),
            ({"insert_series": True}, "insert_series", HeatsetBossDenyCode.NOT_A_STRING),
            (
                {"insert_series": "ruthex-m3x5x4-voron"},
                "insert_series",
                HeatsetBossDenyCode.UNKNOWN_SERIES,
            ),
            ({"insert_series": "RX-M3x5.7"}, "insert_series", HeatsetBossDenyCode.UNKNOWN_SERIES),
            ({"insert_series": "nope", "boss_diameter": "bad"}, "insert_series", HeatsetBossDenyCode.UNKNOWN_SERIES),
            ({"boss_diameter": "nope"}, "boss_diameter", HeatsetBossDenyCode.NOT_A_NUMBER),
            ({"boss_diameter": True}, "boss_diameter", HeatsetBossDenyCode.NOT_A_NUMBER),
            ({"boss_diameter": float("nan")}, "boss_diameter", HeatsetBossDenyCode.NON_FINITE),
            ({"boss_height": 0}, "boss_height", HeatsetBossDenyCode.NON_POSITIVE),
            ({"boss_height": -1}, "boss_height", HeatsetBossDenyCode.NON_POSITIVE),
            ({"hole_diameter": -1}, "hole_diameter", HeatsetBossDenyCode.NON_POSITIVE),
            ({"hole_depth": 0}, "hole_depth", HeatsetBossDenyCode.NON_POSITIVE),
            ({"hole_depth": float("inf")}, "hole_depth", HeatsetBossDenyCode.NON_FINITE),
            ({"plate_length": "nope"}, "plate_length", HeatsetBossDenyCode.NOT_A_NUMBER),
            ({"plate_width": 0}, "plate_width", HeatsetBossDenyCode.NON_POSITIVE),
            ({"plate_thickness": -1}, "plate_thickness", HeatsetBossDenyCode.NON_POSITIVE),
            ({"boss_diameter": 7.0}, "boss_diameter", HeatsetBossDenyCode.DOES_NOT_FIT),
            ({"boss_diameter": 7.0, "hole_depth": 100}, "boss_diameter", HeatsetBossDenyCode.DOES_NOT_FIT),
            ({"boss_diameter": 20}, "boss_diameter", HeatsetBossDenyCode.DOES_NOT_FIT),
            ({"hole_depth": 6.6}, "hole_depth", HeatsetBossDenyCode.DOES_NOT_FIT),
            ({"hole_depth": 10}, "hole_depth", HeatsetBossDenyCode.DOES_NOT_FIT),
        )
        for overrides, field, code in cases:
            with self.subTest(overrides=overrides):
                found = make_heatset_boss(*_defaults(**overrides))
                self.assertIsInstance(found, Err)
                self.assertIs(found.error.code, code)
                self.assertEqual(found.error.field, field)

    def test_deny_message_for_a_thin_wall(self):
        found = make_heatset_boss(*_defaults(boss_diameter=7.0))
        self.assertIsInstance(found, Err)
        self.assertEqual(
            heatset_boss_deny_message(found.error),
            "heatset-boss boss_diameter 7.0 is does_not_fit",
        )

    def test_create_heatset_boss_deny_does_not_import_kernel(self):
        loaded_before = "cadquery" in sys.modules
        from heatset_boss import create_heatset_boss

        with self.assertRaises(ValueError) as caught:
            create_heatset_boss(insert_series="nope")
        self.assertEqual(
            str(caught.exception),
            "heatset-boss insert_series 'nope' is unknown_series; known: ruthex-m3x5.7",
        )
        if not loaded_before:
            self.assertNotIn("cadquery", sys.modules)
