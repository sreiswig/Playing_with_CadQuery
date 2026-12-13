"""Build each catalog model through the export path.

The geometry checks need CadQuery, so they are skipped when it is not
installed. The STL parser tests are stdlib-only and always run.
"""

from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cq_artifacts.catalog import MODELS
from cq_artifacts.export import export_model

try:
    import cadquery
except ImportError:
    cadquery = None  # type: ignore[assignment]

# Binary STL: 80-byte header, uint32 triangle count, then 50 bytes per
# triangle (normal + 3 vertices as float32, plus a uint16 attribute).
_STL_HEADER_BYTES = 80
_STL_COUNT_BYTES = 4
_STL_TRIANGLE_BYTES = 50
_STEP_MAGIC = b"ISO-10303-21"
_REQUIRED_MODELS = (
    "cat",
    "drone",
    "sonic",
    "box",
    "cylinder",
    "through-hole",
    "m3-shcs",
    "m3-nut",
    "m3-washer",
    "counterbore",
    "plate",
    "boss",
    "heatset-boss",
    "headset-earcup",
    "headset-headband",
    "headset-yoke",
    "headset",
    "bottle-rack-guide",
    "bottle-rack-gate",
    "bottle-rack",
)


def _binary_stl_triangle_count(data: bytes) -> int | None:
    """Return the triangle count when ``data`` is a size-consistent binary STL."""
    header_and_count = _STL_HEADER_BYTES + _STL_COUNT_BYTES
    if len(data) < header_and_count:
        return None
    (count,) = struct.unpack_from("<I", data, _STL_HEADER_BYTES)
    expected = header_and_count + count * _STL_TRIANGLE_BYTES
    if len(data) != expected:
        return None
    return count


def stl_triangle_count(data: bytes) -> int:
    """Triangle count of a binary or ASCII STL.

    Binary is an 80-byte header, a little-endian uint32 count, and a body
    whose size is ``count * 50``. That layout is used only when the file
    size matches. Otherwise the file is ASCII and the count is the number
    of ``facet normal`` records.
    """
    binary = _binary_stl_triangle_count(data)
    if binary is not None:
        return binary
    return data.count(b"facet normal")


class StlParserTests(unittest.TestCase):
    def test_binary_count_requires_consistent_size(self):
        count = 3
        header = b"STL Exported by Open CASCADE Technology".ljust(_STL_HEADER_BYTES, b"\x00")
        body = b"\x00" * (count * _STL_TRIANGLE_BYTES)
        data = header + struct.pack("<I", count) + body
        self.assertEqual(stl_triangle_count(data), count)

        truncated = data[:-1]
        self.assertIsNone(_binary_stl_triangle_count(truncated))

    def test_binary_size_wins_over_header_text(self):
        count = 2
        header = b"solid facet normal decoy".ljust(_STL_HEADER_BYTES, b"\x00")
        body = b"\xab" * (count * _STL_TRIANGLE_BYTES)
        data = header + struct.pack("<I", count) + body
        self.assertEqual(stl_triangle_count(data), count)

    def test_ascii_counts_facet_normal(self):
        data = (
            b"solid demo\n"
            b"facet normal 0 0 1\n"
            b"  outer loop\n"
            b"    vertex 0 0 0\n"
            b"  endloop\n"
            b"endfacet\n"
            b"facet normal 0 1 0\n"
            b"endfacet\n"
            b"endsolid demo\n"
        )
        self.assertIsNone(_binary_stl_triangle_count(data))
        self.assertEqual(stl_triangle_count(data), 2)

    def test_size_mismatch_falls_back_to_ascii(self):
        data = b"solid demo\n" + (b"\x00" * 80) + b"facet normal 0 0 1\n"
        self.assertIsNone(_binary_stl_triangle_count(data))
        self.assertEqual(stl_triangle_count(data), 1)


@unittest.skipUnless(cadquery is not None, "cadquery is not installed")
class BuildSmokeTests(unittest.TestCase):
    def test_each_catalog_model_exports_a_solid(self):
        catalog_ids = [row["id"] for row in MODELS]
        for model_id in _REQUIRED_MODELS:
            self.assertIn(model_id, catalog_ids, f"catalog is missing {model_id}")
        for model_id in catalog_ids:
            with self.subTest(model=model_id):
                self._assert_model(model_id)

    def _assert_model(self, model_id: str) -> None:
        import cadquery as cq

        from cq_artifacts.bottle_rack_dims import cut_list_csv, cut_list_json

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exported = export_model(model_id, root=root)
            shape = exported.shape
            if isinstance(shape, cq.Workplane):
                shape = shape.val()
            self.assertIsInstance(
                shape,
                cq.Shape,
                f"{model_id}: expected a CadQuery Shape, got {type(shape).__name__}",
            )
            self.assertTrue(
                shape.isValid(),
                f"{model_id}: shape.isValid() is false",
            )
            solids = shape.Solids()
            self.assertGreaterEqual(
                len(solids),
                1,
                f"{model_id}: expected at least one solid, found {len(solids)}",
            )
            volume = shape.Volume()
            self.assertGreater(
                volume,
                0,
                f"{model_id}: Volume() is {volume}, expected > 0",
            )

            self.assertIn("step", exported.files, f"{model_id}: export recorded no STEP path")
            self.assertIn("stl", exported.files, f"{model_id}: export recorded no STL path")

            step_path = root / exported.files["step"]
            self.assertTrue(
                step_path.is_file(),
                f"{model_id}: STEP file is missing ({exported.files['step']})",
            )
            step_bytes = step_path.read_bytes()
            self.assertGreater(len(step_bytes), 0, f"{model_id}: STEP file is empty")
            self.assertTrue(
                step_bytes.startswith(_STEP_MAGIC),
                f"{model_id}: STEP does not start with ISO-10303-21 "
                f"(got {step_bytes[:24]!r})",
            )

            stl_path = root / exported.files["stl"]
            self.assertTrue(
                stl_path.is_file(),
                f"{model_id}: STL file is missing ({exported.files['stl']})",
            )
            stl_bytes = stl_path.read_bytes()
            self.assertGreater(len(stl_bytes), 0, f"{model_id}: STL file is empty")
            triangles = stl_triangle_count(stl_bytes)
            self.assertGreater(
                triangles,
                0,
                f"{model_id}: STL triangle count is {triangles}",
            )

            cut_json = root / "artifacts/bottle-rack/cut-list.json"
            cut_csv = root / "artifacts/bottle-rack/cut-list.csv"
            if model_id in ("bottle-rack", "bottle-rack-guide", "bottle-rack-gate"):
                self.assertEqual(
                    cut_json.read_text(encoding="utf-8"),
                    cut_list_json(),
                )
                self.assertEqual(
                    cut_csv.read_text(encoding="utf-8"),
                    cut_list_csv(),
                )
            else:
                self.assertFalse(cut_json.exists())
                self.assertFalse(cut_csv.exists())

            print(
                f"{model_id}: volume_mm3={volume!r} triangles={triangles}",
                flush=True,
            )

    def test_through_hole_and_m3_shcs_match_cited_envelope(self):
        import math

        from cq_artifacts.m3_shcs_dims import make_m3_shcs
        from cq_artifacts.m3_shcs_dims import volume_mm3 as screw_volume
        from cq_artifacts.outcome import Ok
        from cq_artifacts.through_hole_dims import make_through_hole
        from cq_artifacts.through_hole_dims import volume_mm3 as plate_volume
        from m3_shcs import create_m3_shcs
        from through_hole import create_through_hole

        plate_spec = make_through_hole(3.4, 20, 20, 3, 0, 0)
        self.assertIsInstance(plate_spec, Ok)
        plate = self._shape(create_through_hole())
        self._assert_envelope(
            plate,
            plate_volume(plate_spec.value),
            (20.0, 20.0, 3.0),
        )
        self.assertAlmostEqual(plate.Center().x, 0.0, places=6)
        self.assertAlmostEqual(plate.Center().y, 0.0, places=6)
        self.assertFalse(plate.isInside((0, 0, 0)))
        self.assertTrue(plate.isInside((8, 0, 0)))

        offset_spec = make_through_hole(3.4, 20, 20, 3, 5, -2)
        self.assertIsInstance(offset_spec, Ok)
        offset = self._shape(create_through_hole(hole_x=5, hole_y=-2))
        self._assert_envelope(
            offset,
            plate_volume(offset_spec.value),
            (20.0, 20.0, 3.0),
        )
        hole_mass = math.pi * (1.7 ** 2) * 3.0
        total = 20.0 * 20.0 * 3.0 - hole_mass
        self.assertAlmostEqual(offset.Center().x, -5.0 * hole_mass / total, places=6)
        self.assertAlmostEqual(offset.Center().y, 2.0 * hole_mass / total, places=6)
        self.assertFalse(offset.isInside((5, -2, 0)))
        self.assertTrue(offset.isInside((0, 0, 0)))

        screw_spec = make_m3_shcs(10)
        self.assertIsInstance(screw_spec, Ok)
        screw = self._shape(create_m3_shcs())
        self._assert_envelope(
            screw,
            screw_volume(screw_spec.value),
            (5.5, 5.5, 13.0),
        )
        socket_z = 3.0 - 1.3 / 2.0
        self.assertFalse(screw.isInside((0, 0, socket_z)))
        # Circumscribed hex: flat midpoint on +X, vertex on +Y.
        self.assertTrue(screw.isInside((1.35, 0, socket_z)))
        self.assertFalse(screw.isInside((0, 1.40, socket_z)))
        self.assertTrue(screw.isInside((0, 0, 1.5)))
        self.assertTrue(screw.isInside((1.45, 0, -2)))
        self.assertFalse(screw.isInside((1.55, 0, -2)))
        for angle in range(0, 360, 45):
            radius = 1.45
            point = (
                radius * math.cos(math.radians(angle)),
                radius * math.sin(math.radians(angle)),
                -3.0,
            )
            self.assertTrue(screw.isInside(point), point)
        self.assertAlmostEqual(screw.Center().x, 0.0, places=6)
        self.assertAlmostEqual(screw.Center().y, 0.0, places=6)
        self.assertLess(screw.Center().z, 0.0)

        longer_spec = make_m3_shcs(16)
        self.assertIsInstance(longer_spec, Ok)
        longer = self._shape(create_m3_shcs(length=16))
        self._assert_envelope(
            longer,
            screw_volume(longer_spec.value),
            (5.5, 5.5, 19.0),
        )

    def test_m3_nut_matches_cited_envelope(self):
        import math

        from cq_artifacts.m3_nut_dims import across_corners_mm
        from cq_artifacts.m3_nut_dims import make_m3_nut
        from cq_artifacts.m3_nut_dims import volume_mm3 as nut_volume
        from m3_nut import create_m3_nut

        spec = make_m3_nut()
        nut = self._shape(create_m3_nut())
        corners = across_corners_mm()
        self._assert_envelope(
            nut,
            nut_volume(spec),
            (5.5, corners, 2.4),
        )
        mid_z = 1.2
        self.assertFalse(nut.isInside((0, 0, mid_z)))
        self.assertFalse(nut.isInside((1.45, 0, mid_z)))
        self.assertTrue(nut.isInside((1.60, 0, mid_z)))
        self.assertTrue(nut.isInside((2.70, 0, mid_z)))
        self.assertFalse(nut.isInside((2.80, 0, mid_z)))
        self.assertTrue(nut.isInside((0, 3.00, mid_z)))
        self.assertFalse(nut.isInside((0, 3.20, mid_z)))
        self.assertTrue(nut.isInside((0, 2.0, 0.2)))
        self.assertTrue(nut.isInside((0, 2.0, 2.2)))
        self.assertFalse(nut.isInside((0, 2.0, -0.1)))
        self.assertFalse(nut.isInside((0, 2.0, 2.5)))
        for angle in range(0, 360, 45):
            hole = (
                1.45 * math.cos(math.radians(angle)),
                1.45 * math.sin(math.radians(angle)),
                mid_z,
            )
            wall = (
                1.65 * math.cos(math.radians(angle)),
                1.65 * math.sin(math.radians(angle)),
                mid_z,
            )
            self.assertFalse(nut.isInside(hole), hole)
            self.assertTrue(nut.isInside(wall), wall)
        self.assertAlmostEqual(nut.Center().x, 0.0, places=6)
        self.assertAlmostEqual(nut.Center().y, 0.0, places=6)
        self.assertAlmostEqual(nut.Center().z, mid_z, places=6)

    def test_cylinder_matches_demo_envelope(self):
        from cq_artifacts.cylinder_dims import make_cylinder
        from cq_artifacts.cylinder_dims import volume_mm3 as cylinder_volume
        from cq_artifacts.outcome import Ok
        from cylinder import create_cylinder

        spec = make_cylinder(10, 10)
        self.assertIsInstance(spec, Ok)
        shape = self._shape(create_cylinder())
        self._assert_envelope(shape, cylinder_volume(spec.value), (10.0, 10.0, 10.0))
        self.assertAlmostEqual(shape.Center().x, 0.0, places=6)
        self.assertAlmostEqual(shape.Center().y, 0.0, places=6)
        self.assertAlmostEqual(shape.Center().z, 0.0, places=6)
        self.assertTrue(shape.isInside((0, 0, 0)))
        self.assertTrue(shape.isInside((4.9, 0, 0)))
        self.assertFalse(shape.isInside((5.1, 0, 0)))
        self.assertTrue(shape.isInside((0, 0, 4.9)))
        self.assertFalse(shape.isInside((0, 0, 5.1)))

        tall = make_cylinder(4, 6)
        self.assertIsInstance(tall, Ok)
        tall_shape = self._shape(create_cylinder(diameter=4, height=6))
        self._assert_envelope(tall_shape, cylinder_volume(tall.value), (4.0, 4.0, 6.0))
        self.assertTrue(tall_shape.isInside((0, 0, 2.9)))
        self.assertFalse(tall_shape.isInside((0, 0, 3.1)))
        self.assertFalse(tall_shape.isInside((2.1, 0, 0)))

    def test_m3_washer_matches_cited_envelope(self):
        from cq_artifacts.m3_washer_dims import make_m3_washer
        from cq_artifacts.m3_washer_dims import volume_mm3 as washer_volume
        from m3_washer import create_m3_washer

        spec = make_m3_washer()
        washer = self._shape(create_m3_washer())
        self._assert_envelope(washer, washer_volume(spec), (7.0, 7.0, 0.55))
        mid_z = 0.275
        self.assertAlmostEqual(washer.Center().x, 0.0, places=6)
        self.assertAlmostEqual(washer.Center().y, 0.0, places=6)
        self.assertAlmostEqual(washer.Center().z, mid_z, places=6)
        self.assertFalse(washer.isInside((0, 0, mid_z)))
        # Past the 1.5 mm shank radius, still inside the 1.6 mm bore.
        self.assertFalse(washer.isInside((1.55, 0, mid_z)))
        self.assertTrue(washer.isInside((1.65, 0, mid_z)))
        # Covers the 3.4 mm clearance hole (radius 1.7).
        self.assertTrue(washer.isInside((1.80, 0, mid_z)))
        # Covers the 5.5 mm head and the nut across flats (radius 2.75).
        self.assertTrue(washer.isInside((2.80, 0, mid_z)))
        self.assertTrue(washer.isInside((3.45, 0, mid_z)))
        self.assertFalse(washer.isInside((3.55, 0, mid_z)))
        self.assertTrue(washer.isInside((2.0, 0, 0.05)))
        self.assertTrue(washer.isInside((2.0, 0, 0.50)))
        self.assertFalse(washer.isInside((2.0, 0, -0.05)))
        self.assertFalse(washer.isInside((2.0, 0, 0.60)))

    def test_counterbore_matches_cited_envelope(self):
        import math

        from cq_artifacts.counterbore_dims import make_counterbore
        from cq_artifacts.counterbore_dims import volume_mm3 as counterbore_volume
        from cq_artifacts.outcome import Ok
        from counterbore import create_counterbore

        spec = make_counterbore(20, 20, 6, 0, 0, 0, 0)
        self.assertIsInstance(spec, Ok)
        plate = self._shape(create_counterbore())
        self._assert_envelope(plate, counterbore_volume(spec.value), (20.0, 20.0, 6.0))
        self.assertAlmostEqual(plate.Center().x, 0.0, places=6)
        self.assertAlmostEqual(plate.Center().y, 0.0, places=6)
        # Pocket radius 2.75, floor at z=0, top face at z=3. Hole radius 1.7.
        self.assertFalse(plate.isInside((0, 0, 1.5)))
        self.assertFalse(plate.isInside((2.70, 0, 1.5)))
        self.assertFalse(plate.isInside((2.70, 0, 0.1)))
        self.assertFalse(plate.isInside((2.70, 0, 2.9)))
        self.assertTrue(plate.isInside((2.80, 0, 1.5)))
        self.assertTrue(plate.isInside((2.70, 0, -0.1)))
        self.assertFalse(plate.isInside((1.55, 0, -1.5)))
        self.assertTrue(plate.isInside((1.75, 0, -1.5)))
        self.assertTrue(plate.isInside((8, 0, 0)))

        loose_spec = make_counterbore(20, 20, 6, 0, 0, 0.25, 0.2)
        self.assertIsInstance(loose_spec, Ok)
        loose = self._shape(create_counterbore(radial_clearance=0.25, depth_clearance=0.2))
        self._assert_envelope(loose, counterbore_volume(loose_spec.value), (20.0, 20.0, 6.0))
        # Pocket radius 3.0, floor at z=-0.2.
        self.assertFalse(loose.isInside((2.90, 0, 1.0)))
        self.assertTrue(loose.isInside((3.10, 0, 1.0)))
        self.assertFalse(loose.isInside((2.70, 0, -0.05)))
        self.assertTrue(loose.isInside((2.70, 0, -0.30)))

        offset_spec = make_counterbore(20, 20, 6, 4, -2, 0, 0)
        self.assertIsInstance(offset_spec, Ok)
        offset = self._shape(create_counterbore(hole_x=4, hole_y=-2))
        self._assert_envelope(offset, counterbore_volume(offset_spec.value), (20.0, 20.0, 6.0))
        self.assertFalse(offset.isInside((4, -2, 1.5)))
        self.assertFalse(offset.isInside((6.7, -2, 1.5)))
        self.assertTrue(offset.isInside((6.9, -2, 1.5)))
        self.assertTrue(offset.isInside((0, 0, 0)))
        self.assertAlmostEqual(
            offset.Volume(),
            plate.Volume(),
            delta=math.pi * 1e-6,
        )

    def test_m3_hardware_mates(self):
        from counterbore import create_counterbore
        from m3_nut import create_m3_nut
        from m3_shcs import create_m3_shcs
        from m3_washer import create_m3_washer
        from through_hole import create_through_hole

        screw = self._shape(create_m3_shcs())
        hole = self._shape(create_through_hole())
        washer = self._shape(create_m3_washer())
        nut = self._shape(create_m3_nut())
        pocket = self._shape(create_counterbore())

        # Shank radius 1.5 clears the 3.4 mm hole and the 3.2 mm washer bore.
        self.assertTrue(screw.isInside((1.45, 0, -2.0)))
        self.assertFalse(hole.isInside((1.45, 0, 0.0)))
        self.assertFalse(hole.isInside((1.55, 0, 0.0)))
        self.assertTrue(hole.isInside((1.75, 0, 0.0)))
        self.assertFalse(washer.isInside((1.45, 0, 0.275)))
        self.assertFalse(washer.isInside((1.55, 0, 0.275)))
        self.assertTrue(washer.isInside((1.65, 0, 0.275)))

        # Head (dk max 5.5, k max 3.0) sits in the pocket. Bearing face is z=0.
        for point in ((2.70, 0, 1.5), (2.70, 0, 0.2), (1.45, 0, 1.5), (2.70, 0, 2.5)):
            self.assertTrue(screw.isInside(point), point)
            self.assertFalse(pocket.isInside(point), point)
        self.assertTrue(screw.isInside((1.45, 0, -1.5)))
        self.assertFalse(pocket.isInside((1.45, 0, -1.5)))
        self.assertFalse(pocket.isInside((1.55, 0, -1.5)))
        self.assertFalse(screw.isInside((1.75, 0, -1.5)))
        self.assertTrue(pocket.isInside((1.75, 0, -1.5)))
        self.assertFalse(screw.isInside((2.80, 0, 1.5)))
        self.assertTrue(pocket.isInside((2.80, 0, 1.5)))

        # Washer OD covers the hole, the head, and the nut flats.
        self.assertTrue(washer.isInside((1.80, 0, 0.275)))
        self.assertTrue(washer.isInside((2.80, 0, 0.275)))
        self.assertFalse(washer.isInside((3.55, 0, 0.275)))
        # Nut bore matches the 3.0 mm shank: 1.45 is bore, 1.55 is nut.
        self.assertFalse(nut.isInside((1.45, 0, 1.2)))
        self.assertTrue(nut.isInside((1.55, 0, 1.2)))
        self.assertTrue(screw.isInside((1.45, 0, -2.0)))
        self.assertFalse(screw.isInside((1.55, 0, -2.0)))

    def test_plate_matches_demo_envelope(self):
        from cq_artifacts.outcome import Ok
        from cq_artifacts.plate_dims import make_plate
        from cq_artifacts.plate_dims import volume_mm3 as plate_volume
        from plate import create_plate

        spec = make_plate(40, 40, 4, 2, 2, 20, 20, 3.4)
        self.assertIsInstance(spec, Ok)
        plate = self._shape(create_plate())
        self._assert_envelope(plate, plate_volume(spec.value), (40.0, 40.0, 4.0))
        self.assertAlmostEqual(plate.Center().x, 0.0, places=6)
        self.assertAlmostEqual(plate.Center().y, 0.0, places=6)
        self.assertAlmostEqual(plate.Center().z, 0.0, places=6)
        # Holes at (±10, ±10), radius 1.7. Plate half-thickness is 2.
        self.assertFalse(plate.isInside((10, 10, 0)))
        self.assertFalse(plate.isInside((11.5, 10, 0)))
        self.assertTrue(plate.isInside((11.9, 10, 0)))
        self.assertFalse(plate.isInside((-10, -10, 0)))
        self.assertTrue(plate.isInside((0, 0, 0)))
        self.assertTrue(plate.isInside((0, 0, 1.8)))
        self.assertFalse(plate.isInside((0, 0, 2.2)))

    def test_boss_matches_demo_envelope(self):
        from cq_artifacts.boss_dims import make_boss
        from cq_artifacts.boss_dims import volume_mm3 as boss_volume
        from cq_artifacts.outcome import Ok
        from boss import create_boss

        spec = make_boss(8, 6, 3.4, 20, 20, 3, None)
        self.assertIsInstance(spec, Ok)
        boss = self._shape(create_boss())
        self._assert_envelope(boss, boss_volume(spec.value), (20.0, 20.0, 9.0))
        self.assertAlmostEqual(boss.Center().x, 0.0, places=6)
        self.assertAlmostEqual(boss.Center().y, 0.0, places=6)
        # Through hole radius 1.7. Boss radius 4. Plate top is z=1.5, boss top is z=7.5.
        self.assertFalse(boss.isInside((0, 0, 0)))
        self.assertFalse(boss.isInside((0, 0, 7.2)))
        self.assertFalse(boss.isInside((0, 0, -1.2)))
        self.assertFalse(boss.isInside((1.5, 0, 4.0)))
        self.assertTrue(boss.isInside((1.9, 0, 4.0)))
        self.assertTrue(boss.isInside((3.4, 0, 7.2)))
        self.assertTrue(boss.isInside((3.8, 0, 7.2)))
        self.assertFalse(boss.isInside((4.2, 0, 4.0)))
        self.assertTrue(boss.isInside((4.2, 0, 0.0)))
        self.assertTrue(boss.isInside((9.8, 0, 0.0)))
        self.assertFalse(boss.isInside((10.2, 0, 0.0)))

        blind_spec = make_boss(8, 6, 3.4, 20, 20, 3, 5)
        self.assertIsInstance(blind_spec, Ok)
        blind = self._shape(create_boss(hole_depth=5))
        self._assert_envelope(blind, boss_volume(blind_spec.value), (20.0, 20.0, 9.0))
        # Blind floor is z=2.5 (top 7.5 minus depth 5).
        self.assertFalse(blind.isInside((0, 0, 6.0)))
        self.assertTrue(blind.isInside((0, 0, 2.2)))
        self.assertTrue(blind.isInside((0, 0, 0.0)))

    def test_heatset_boss_matches_ruthex_envelope(self):
        from cq_artifacts.heatset_boss_dims import make_heatset_boss
        from cq_artifacts.heatset_boss_dims import volume_mm3 as heatset_volume
        from cq_artifacts.outcome import Ok
        from heatset_boss import create_heatset_boss

        spec = make_heatset_boss("ruthex-m3x5.7", 7.2, 7.0, 4.0, 6.7, 20, 20, 3)
        self.assertIsInstance(spec, Ok)
        boss = self._shape(create_heatset_boss())
        self._assert_envelope(boss, heatset_volume(spec.value), (20.0, 20.0, 10.0))
        self.assertAlmostEqual(boss.Center().x, 0.0, places=6)
        self.assertAlmostEqual(boss.Center().y, 0.0, places=6)
        # Hole radius 2.0, floor z=1.8, boss radius 3.6, top z=8.5.
        # Knurl radius is 2.3, so r=2.15 is material inside that circle.
        self.assertFalse(boss.isInside((0, 0, 5.0)))
        self.assertFalse(boss.isInside((1.8, 0, 5.0)))
        self.assertTrue(boss.isInside((2.15, 0, 5.0)))
        self.assertTrue(boss.isInside((3.45, 0, 5.0)))
        self.assertFalse(boss.isInside((3.8, 0, 5.0)))
        self.assertFalse(boss.isInside((0, 0, 1.95)))
        self.assertTrue(boss.isInside((0, 0, 1.65)))
        self.assertTrue(boss.isInside((0, 0, 0.0)))
        self.assertTrue(boss.isInside((9.8, 0, 0.0)))
        self.assertFalse(boss.isInside((10.2, 0, 0.0)))

    def test_plate_boss_and_heatset_mates(self):
        from boss import create_boss
        from heatset_boss import create_heatset_boss
        from m3_shcs import create_m3_shcs
        from plate import create_plate

        screw = self._shape(create_m3_shcs())
        plate = self._shape(create_plate())
        boss = self._shape(create_boss())
        heatset = self._shape(create_heatset_boss())

        # Shank radius 1.5 clears the 3.4 mm holes (radius 1.7).
        self.assertTrue(screw.isInside((1.45, 0, -2.0)))
        self.assertFalse(plate.isInside((11.45, 10, 0.0)))
        self.assertFalse(plate.isInside((11.55, 10, 0.0)))
        self.assertTrue(plate.isInside((11.85, 10, 0.0)))
        self.assertFalse(boss.isInside((1.45, 0, 0.0)))
        self.assertFalse(boss.isInside((1.55, 0, 0.0)))
        self.assertTrue(boss.isInside((1.85, 0, 0.0)))

        # Washer OD radius 3.5 sits on the 8 mm boss (radius 4) and covers the hole.
        self.assertTrue(boss.isInside((3.35, 0, 7.2)))
        self.assertFalse(boss.isInside((1.45, 0, 7.2)))
        self.assertTrue(boss.isInside((3.7, 0, 7.2)))

        # Install hole radius 2.0 is inside the 2.3 mm knurl radius.
        # The 0.05 mm lead-in gap is asserted in the pure-Python mate test.
        self.assertFalse(heatset.isInside((1.8, 0, 5.0)))
        self.assertTrue(heatset.isInside((2.15, 0, 5.0)))
        self.assertTrue(heatset.isInside((3.45, 0, 5.0)))
        self.assertTrue(heatset.isInside((0, 0, 1.65)))

    def _shape(self, workplane):
        import cadquery as cq

        shape = workplane.val() if isinstance(workplane, cq.Workplane) else workplane
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids()), 1)
        return shape

    def _assert_envelope(self, shape, expected_volume: float, bbox: tuple[float, float, float]) -> None:
        actual = float(shape.Volume())
        relative = abs(actual - expected_volume) / expected_volume
        self.assertLessEqual(
            relative,
            1e-6,
            f"Volume() {actual} vs cited envelope {expected_volume}",
        )
        bounds = shape.BoundingBox()
        for axis, expected in zip(("xlen", "ylen", "zlen"), bbox, strict=True):
            self.assertAlmostEqual(float(getattr(bounds, axis)), expected, places=6)


if __name__ == "__main__":
    unittest.main()
