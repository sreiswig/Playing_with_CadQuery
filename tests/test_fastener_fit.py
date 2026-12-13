"""In-memory mate checks for the M3 hardware envelopes. No CadQuery.

The screw shank must clear the clearance hole and the washer bore.
The screw head must fit the counterbore pocket. The nut bore matches
the M3 nominal diameter, and the washer outside diameter covers the
clearance hole, the screw head, and the nut across flats.
"""

from __future__ import annotations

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
    make_counterbore,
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
