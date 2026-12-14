"""In-memory mate checks for the M3 hardware envelopes. No CadQuery.

The screw shank must clear the clearance hole and the washer bore.
The screw head must fit the counterbore pocket. The nut bore matches
the M3 nominal diameter, and the washer outside diameter covers the
clearance hole, the screw head, and the nut across flats. The shank
also clears the default plate and boss holes. The washer seats on the
default boss and covers its hole. The heat-set boss hole, blind depth,
and radial wall match the ruthex RX-M3x5.7 reference.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.boss_dims import (
    DEFAULT_BOSS_DIAMETER_MM,
    DEFAULT_BOSS_HEIGHT_MM,
    DEFAULT_PLATE_LENGTH_MM as BOSS_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM as BOSS_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM as BOSS_PLATE_WIDTH_MM,
    HOLE_DIAMETER_MM as BOSS_HOLE_DIAMETER_MM,
    make_boss,
)
from cq_artifacts.counterbore_dims import (
    DEFAULT_DEPTH_CLEARANCE_MM,
    DEFAULT_HOLE_X_MM,
    DEFAULT_HOLE_Y_MM,
    DEFAULT_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM,
    DEFAULT_RADIAL_CLEARANCE_MM,
    make_counterbore,
)
from cq_artifacts.heatset_boss_dims import (
    DEFAULT_BOSS_DIAMETER_MM as HEATSET_BOSS_DIAMETER_MM,
    DEFAULT_BOSS_HEIGHT_MM as HEATSET_BOSS_HEIGHT_MM,
    DEFAULT_HOLE_DEPTH_MM,
    DEFAULT_HOLE_DIAMETER_MM as HEATSET_HOLE_DIAMETER_MM,
    DEFAULT_INSERT_SERIES,
    DEFAULT_PLATE_LENGTH_MM as HEATSET_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM as HEATSET_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM as HEATSET_PLATE_WIDTH_MM,
    RUTHEX_RX_M3X5_7,
    make_heatset_boss,
)
from cq_artifacts.plate_dims import (
    DEFAULT_HOLE_DIAMETER_MM as PLATE_HOLE_DIAMETER_MM,
    DEFAULT_LENGTH_MM,
    DEFAULT_NX,
    DEFAULT_NY,
    DEFAULT_PITCH_X_MM,
    DEFAULT_PITCH_Y_MM,
    DEFAULT_THICKNESS_MM,
    DEFAULT_WIDTH_MM,
    make_plate,
)
from cq_artifacts.m3_nut_dims import make_m3_nut
from cq_artifacts.m3_shcs_dims import (
    HEAD_DIAMETER_MM,
    HEAD_HEIGHT_MM,
    SHANK_DIAMETER_MM,
    make_m3_shcs,
)
from cq_artifacts.m3_washer_dims import D1_MIN_MM, D2_MAX_MM, make_m3_washer
from cq_artifacts.outcome import Ok
from cq_artifacts.through_hole_dims import DEFAULT_HOLE_DIAMETER_MM


class FastenerFitTests(unittest.TestCase):
    def test_shank_clears_through_hole_and_washer_bore(self):
        screw = make_m3_shcs(10)
        self.assertIsInstance(screw, Ok)
        self.assertEqual(SHANK_DIAMETER_MM, 3.0)
        self.assertEqual(screw.value.shank_diameter_mm, 3.0)
        self.assertEqual(DEFAULT_HOLE_DIAMETER_MM, 3.4)
        self.assertGreater(DEFAULT_HOLE_DIAMETER_MM, screw.value.shank_diameter_mm)
        washer = make_m3_washer()
        self.assertEqual(D1_MIN_MM, 3.2)
        self.assertEqual(washer.bore_diameter_mm, D1_MIN_MM)
        self.assertGreater(washer.bore_diameter_mm, screw.value.shank_diameter_mm)
        # The washer bore is the tighter of the two clear holes.
        self.assertGreater(DEFAULT_HOLE_DIAMETER_MM, washer.bore_diameter_mm)

    def test_head_fits_inside_the_counterbore_pocket(self):
        found = make_counterbore(
            DEFAULT_PLATE_LENGTH_MM,
            DEFAULT_PLATE_WIDTH_MM,
            DEFAULT_PLATE_THICKNESS_MM,
            DEFAULT_HOLE_X_MM,
            DEFAULT_HOLE_Y_MM,
            DEFAULT_RADIAL_CLEARANCE_MM,
            DEFAULT_DEPTH_CLEARANCE_MM,
        )
        self.assertIsInstance(found, Ok)
        spec = found.value
        self.assertEqual(HEAD_DIAMETER_MM, 5.5)
        self.assertEqual(HEAD_HEIGHT_MM, 3.0)
        self.assertEqual(spec.radial_clearance_mm, 0.0)
        self.assertEqual(spec.depth_clearance_mm, 0.0)
        self.assertLessEqual(HEAD_DIAMETER_MM, spec.counterbore_diameter_mm)
        self.assertLessEqual(HEAD_HEIGHT_MM, spec.counterbore_depth_mm)
        self.assertEqual(spec.counterbore_diameter_mm, HEAD_DIAMETER_MM)
        self.assertEqual(spec.counterbore_depth_mm, HEAD_HEIGHT_MM)
        self.assertGreater(spec.counterbore_diameter_mm, spec.through_diameter_mm)
        self.assertLess(spec.counterbore_depth_mm, spec.thickness_mm)

        loose = make_counterbore(
            DEFAULT_PLATE_LENGTH_MM,
            DEFAULT_PLATE_WIDTH_MM,
            DEFAULT_PLATE_THICKNESS_MM,
            DEFAULT_HOLE_X_MM,
            DEFAULT_HOLE_Y_MM,
            0.25,
            0.2,
        )
        self.assertIsInstance(loose, Ok)
        wider = loose.value
        self.assertLess(HEAD_DIAMETER_MM, wider.counterbore_diameter_mm)
        self.assertLess(HEAD_HEIGHT_MM, wider.counterbore_depth_mm)
        self.assertEqual(wider.counterbore_diameter_mm, HEAD_DIAMETER_MM + 2.0 * 0.25)
        self.assertEqual(wider.counterbore_depth_mm, HEAD_HEIGHT_MM + 0.2)

    def test_nut_bore_matches_nominal_and_washer_covers_the_stack(self):
        nut = make_m3_nut()
        washer = make_m3_washer()
        self.assertEqual(nut.bore_diameter_mm, SHANK_DIAMETER_MM)
        self.assertEqual(nut.bore_diameter_mm, 3.0)
        self.assertEqual(D2_MAX_MM, 7.0)
        self.assertEqual(washer.outside_diameter_mm, 7.0)
        self.assertGreater(washer.outside_diameter_mm, DEFAULT_HOLE_DIAMETER_MM)
        self.assertGreater(washer.outside_diameter_mm, HEAD_DIAMETER_MM)
        self.assertGreater(washer.outside_diameter_mm, nut.across_flats_mm)
        self.assertEqual(HEAD_DIAMETER_MM, 5.5)
        self.assertEqual(nut.across_flats_mm, 5.5)

    def test_shank_clears_plate_and_boss_holes(self):
        screw = make_m3_shcs(10)
        self.assertIsInstance(screw, Ok)
        plate = make_plate(
            DEFAULT_LENGTH_MM,
            DEFAULT_WIDTH_MM,
            DEFAULT_THICKNESS_MM,
            DEFAULT_NX,
            DEFAULT_NY,
            DEFAULT_PITCH_X_MM,
            DEFAULT_PITCH_Y_MM,
            PLATE_HOLE_DIAMETER_MM,
        )
        self.assertIsInstance(plate, Ok)
        boss = make_boss(
            DEFAULT_BOSS_DIAMETER_MM,
            DEFAULT_BOSS_HEIGHT_MM,
            BOSS_HOLE_DIAMETER_MM,
            BOSS_PLATE_LENGTH_MM,
            BOSS_PLATE_WIDTH_MM,
            BOSS_PLATE_THICKNESS_MM,
        )
        self.assertIsInstance(boss, Ok)
        self.assertEqual(SHANK_DIAMETER_MM, 3.0)
        self.assertEqual(plate.value.hole_diameter_mm, 3.4)
        self.assertEqual(boss.value.hole_diameter_mm, 3.4)
        self.assertEqual(plate.value.hole_diameter_mm, DEFAULT_HOLE_DIAMETER_MM)
        self.assertEqual(boss.value.hole_diameter_mm, DEFAULT_HOLE_DIAMETER_MM)
        self.assertGreater(plate.value.hole_diameter_mm, screw.value.shank_diameter_mm)
        self.assertGreater(boss.value.hole_diameter_mm, screw.value.shank_diameter_mm)

    def test_washer_seats_on_the_boss_and_covers_its_hole(self):
        boss = make_boss(
            DEFAULT_BOSS_DIAMETER_MM,
            DEFAULT_BOSS_HEIGHT_MM,
            BOSS_HOLE_DIAMETER_MM,
            BOSS_PLATE_LENGTH_MM,
            BOSS_PLATE_WIDTH_MM,
            BOSS_PLATE_THICKNESS_MM,
        )
        self.assertIsInstance(boss, Ok)
        washer = make_m3_washer()
        self.assertEqual(D2_MAX_MM, 7.0)
        self.assertEqual(washer.outside_diameter_mm, D2_MAX_MM)
        self.assertGreaterEqual(boss.value.boss_diameter_mm, washer.outside_diameter_mm)
        self.assertGreater(washer.outside_diameter_mm, boss.value.hole_diameter_mm)
        self.assertGreater(boss.value.boss_diameter_mm, boss.value.hole_diameter_mm)

    def test_heatset_boss_matches_ruthex_rx_m3x5_7_fit(self):
        found = make_heatset_boss(
            DEFAULT_INSERT_SERIES,
            HEATSET_BOSS_DIAMETER_MM,
            HEATSET_BOSS_HEIGHT_MM,
            HEATSET_HOLE_DIAMETER_MM,
            DEFAULT_HOLE_DEPTH_MM,
            HEATSET_PLATE_LENGTH_MM,
            HEATSET_PLATE_WIDTH_MM,
            HEATSET_PLATE_THICKNESS_MM,
        )
        self.assertIsInstance(found, Ok)
        spec = found.value
        series = RUTHEX_RX_M3X5_7
        self.assertEqual(spec.hole_diameter_mm, 4.0)
        self.assertEqual(series.lead_in_diameter_mm, 3.9)
        self.assertEqual(series.knurl_diameter_mm, 4.6)
        self.assertGreater(spec.hole_diameter_mm, series.lead_in_diameter_mm)
        self.assertLess(spec.hole_diameter_mm, series.knurl_diameter_mm)
        self.assertEqual(series.insert_length_mm, 5.7)
        self.assertEqual(series.depth_allowance_mm, 1.0)
        self.assertEqual(series.min_hole_depth_mm, series.insert_length_mm + 1.0)
        self.assertEqual(series.min_hole_depth_mm, 6.7)
        self.assertGreaterEqual(spec.hole_depth_mm, series.min_hole_depth_mm)
        self.assertEqual(series.min_radial_wall_mm, 1.6)
        self.assertGreaterEqual(spec.radial_wall_mm, series.min_radial_wall_mm)
        self.assertEqual(spec.boss_diameter_mm, series.min_boss_diameter_mm)
        self.assertEqual(spec.boss_diameter_mm, 7.2)
