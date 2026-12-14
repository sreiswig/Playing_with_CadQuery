from cq_artifacts.heatset_boss_dims import (
    DEFAULT_BOSS_DIAMETER_MM,
    DEFAULT_BOSS_HEIGHT_MM,
    DEFAULT_HOLE_DEPTH_MM,
    DEFAULT_HOLE_DIAMETER_MM,
    DEFAULT_INSERT_SERIES,
    DEFAULT_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM,
    heatset_boss_deny_message,
    make_heatset_boss,
)
from cq_artifacts.outcome import Err

# 0.05 mm past the open face so the cutter is not coincident with it.
# This overshoot is a CAD-only modeling detail, not a ruthex dimension.
_CUTTER_OVERSHOOT_MM = 0.05


def create_heatset_boss(
    insert_series: str = DEFAULT_INSERT_SERIES,
    boss_diameter: float = DEFAULT_BOSS_DIAMETER_MM,
    boss_height: float = DEFAULT_BOSS_HEIGHT_MM,
    hole_diameter: float = DEFAULT_HOLE_DIAMETER_MM,
    hole_depth: float = DEFAULT_HOLE_DEPTH_MM,
    plate_length: float = DEFAULT_PLATE_LENGTH_MM,
    plate_width: float = DEFAULT_PLATE_WIDTH_MM,
    plate_thickness: float = DEFAULT_PLATE_THICKNESS_MM,
):
    """Heat-set insert boss on a rectangular plate, with a blind hole.

    Units are millimetres. The default series is ``ruthex-m3x5.7``, the
    ruthex RX-M3x5.7 supplier reference: installation hole 4.0 mm,
    blind depth 6.7 mm, and boss diameter 7.2 mm from a 1.6 mm minimum
    wall. Those three are supplier figures, not ISO dimensions. The
    internal thread is M3×0.5 (ISO 262) and is not modeled. The knurl
    (4.6 mm) and the lead-in (3.9 mm) are not modeled. This is not the
    ruthex M3x5x4 VORON insert.

    The default plate is 20×20×3 mm and the default boss height is
    7.0 mm. Both are a demo, not from ruthex or a standard. The 7.0 mm
    boss leaves a solid floor under the 6.7 mm hole.

    The plate is centred on the origin. The boss rises from the +Z
    face. The hole opens on the boss top face and leaves at least
    0.8 mm of solid floor, a non-standard FDM/B-rep limit, not an ISO
    or ruthex dimension.
    """
    sized = make_heatset_boss(
        insert_series,
        boss_diameter,
        boss_height,
        hole_diameter,
        hole_depth,
        plate_length,
        plate_width,
        plate_thickness,
    )
    if isinstance(sized, Err):
        raise ValueError(heatset_boss_deny_message(sized.error))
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
    cutter = (
        cq.Workplane("XY")
        .workplane(offset=top + _CUTTER_OVERSHOOT_MM)
        .circle(spec.hole_diameter_mm / 2.0)
        .extrude(-(spec.hole_depth_mm + _CUTTER_OVERSHOOT_MM))
    )
    return solid.cut(cutter)


if __name__ == "__main__":
    import cadquery as cq

    model = create_heatset_boss()
    cq.exporters.export(model, "heatset-boss.step")
    print("Heat-set boss model exported to heatset-boss.step")

if "show_object" in globals():
    show_object(create_heatset_boss())
