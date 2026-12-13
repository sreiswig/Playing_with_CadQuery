from cq_artifacts.boss_dims import (
    DEFAULT_BOSS_DIAMETER_MM,
    DEFAULT_BOSS_HEIGHT_MM,
    DEFAULT_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM,
    HOLE_DIAMETER_MM,
    boss_deny_message,
    make_boss,
)
from cq_artifacts.outcome import Err

# 0.05 mm past an open face so the cutter is not coincident with it.
# This overshoot is a CAD-only modeling detail, not an ISO dimension.
_CUTTER_OVERSHOOT_MM = 0.05


def create_boss(
    boss_diameter: float = DEFAULT_BOSS_DIAMETER_MM,
    boss_height: float = DEFAULT_BOSS_HEIGHT_MM,
    hole_diameter: float = HOLE_DIAMETER_MM,
    plate_length: float = DEFAULT_PLATE_LENGTH_MM,
    plate_width: float = DEFAULT_PLATE_WIDTH_MM,
    plate_thickness: float = DEFAULT_PLATE_THICKNESS_MM,
    hole_depth: float | None = None,
):
    """Cylindrical mounting boss on a rectangular plate, with a centred hole.

    Units are millimetres. The default hole is 3.4 mm, the ISO 273:1979
    medium-series clearance hole for an M3 screw, the same diameter as
    ``create_through_hole``. The default boss is 8 mm in diameter and
    6 mm tall so an ISO 7089:2000 M3 washer (d2 max 7.0 mm) seats on the
    top face. The boss diameter and height are a demo, not an ISO size.
    The default plate is 20×20×3 mm, also a demo and not from a standard.

    The plate is centred on the origin. ``plate_length``,
    ``plate_width``, and ``plate_thickness`` are its X, Y, and Z
    extents. The boss rises from the +Z face and is centred on Z.
    ``hole_depth`` defaults to ``None``, a hole through the plate and
    the boss. A number is a blind hole measured down from the boss top
    face. It must leave at least 0.8 mm of solid floor, a non-standard
    FDM/B-rep limit, not an ISO dimension.
    """
    sized = make_boss(
        boss_diameter,
        boss_height,
        hole_diameter,
        plate_length,
        plate_width,
        plate_thickness,
        hole_depth,
    )
    if isinstance(sized, Err):
        raise ValueError(boss_deny_message(sized.error))
    spec = sized.value
    import cadquery as cq

    plate = cq.Workplane("XY").box(
        spec.plate_length_mm,
        spec.plate_width_mm,
        spec.plate_thickness_mm,
    )
    top_of_plate = spec.plate_thickness_mm / 2.0
    boss = (
        cq.Workplane("XY")
        .workplane(offset=top_of_plate)
        .circle(spec.boss_diameter_mm / 2.0)
        .extrude(spec.boss_height_mm)
    )
    solid = plate.union(boss)
    top = top_of_plate + spec.boss_height_mm
    if spec.hole_depth_mm is None:
        travel = spec.plate_thickness_mm + spec.boss_height_mm + 2.0 * _CUTTER_OVERSHOOT_MM
    else:
        travel = spec.hole_depth_mm + _CUTTER_OVERSHOOT_MM
    cutter = (
        cq.Workplane("XY")
        .workplane(offset=top + _CUTTER_OVERSHOOT_MM)
        .circle(spec.hole_diameter_mm / 2.0)
        .extrude(-travel)
    )
    return solid.cut(cutter)


if __name__ == "__main__":
    import cadquery as cq

    model = create_boss()
    cq.exporters.export(model, "boss.step")
    print("Boss model exported to boss.step")

if "show_object" in globals():
    show_object(create_boss())
