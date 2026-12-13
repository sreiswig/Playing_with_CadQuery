from cq_artifacts.counterbore_dims import (
    DEFAULT_DEPTH_CLEARANCE_MM,
    DEFAULT_HOLE_X_MM,
    DEFAULT_HOLE_Y_MM,
    DEFAULT_PLATE_LENGTH_MM,
    DEFAULT_PLATE_THICKNESS_MM,
    DEFAULT_PLATE_WIDTH_MM,
    DEFAULT_RADIAL_CLEARANCE_MM,
    counterbore_deny_message,
    make_counterbore,
)
from cq_artifacts.outcome import Err

# 0.05 mm past the open face so the cutter is not coincident with it.
# This overshoot is a CAD-only modeling detail, not an ISO dimension
# and not the CAD/FDM clearance parameter.
_CUTTER_OVERSHOOT_MM = 0.05


def create_counterbore(
    length: float = DEFAULT_PLATE_LENGTH_MM,
    width: float = DEFAULT_PLATE_WIDTH_MM,
    thickness: float = DEFAULT_PLATE_THICKNESS_MM,
    hole_x: float = DEFAULT_HOLE_X_MM,
    hole_y: float = DEFAULT_HOLE_Y_MM,
    radial_clearance: float = DEFAULT_RADIAL_CLEARANCE_MM,
    depth_clearance: float = DEFAULT_DEPTH_CLEARANCE_MM,
):
    """Plate with one M3 socket-head counterbored clearance hole.

    Units are millimetres. The through hole is 3.4 mm, the ISO 273:1979
    medium-series clearance hole for an M3 screw, the same diameter as
    ``create_through_hole``. The pocket is the ISO 4762 M3 head
    envelope, dk max 5.5 mm by k max 3.0 mm, plus ``radial_clearance``
    on the radius and ``depth_clearance`` on the depth.

    Those clearances are a CAD/FDM choice. They are not ISO dimensions.
    Each defaults to 0, so the pocket matches the cited head envelope.
    DIN 974-1 sizes machined shop counterbores and is not used here.

    The default plate is 20×20×6 mm, a demo size that is not from a
    standard, with the hole centred. ``length``, ``width``, and
    ``thickness`` are the plate extents (X, Y, Z). ``hole_x`` and
    ``hole_y`` place the hole axis relative to the plate centre.

    The plate is centred on the origin. The pocket opens on the +Z
    face. With the demo plate and zero depth clearance the pocket floor
    is z = 0, the same plane as the M3 SHCS bearing face.
    """
    sized = make_counterbore(
        length,
        width,
        thickness,
        hole_x,
        hole_y,
        radial_clearance,
        depth_clearance,
    )
    if isinstance(sized, Err):
        raise ValueError(counterbore_deny_message(sized.error))
    spec = sized.value
    import cadquery as cq

    plate = cq.Workplane("XY").box(spec.length_mm, spec.width_mm, spec.thickness_mm)
    # Extrude past both faces so the cutter is not coincident with the plate.
    through = (
        cq.Workplane("XY")
        .center(spec.hole_x_mm, spec.hole_y_mm)
        .circle(spec.through_diameter_mm / 2.0)
        .extrude(spec.thickness_mm, both=True)
    )
    top = spec.thickness_mm / 2.0
    pocket = (
        cq.Workplane("XY")
        .workplane(offset=top + _CUTTER_OVERSHOOT_MM)
        .center(spec.hole_x_mm, spec.hole_y_mm)
        .circle(spec.counterbore_diameter_mm / 2.0)
        .extrude(-(spec.counterbore_depth_mm + _CUTTER_OVERSHOOT_MM))
    )
    return plate.cut(through).cut(pocket)


if __name__ == "__main__":
    import cadquery as cq

    model = create_counterbore()
    cq.exporters.export(model, "counterbore.step")
    print("Counterbore model exported to counterbore.step")

if "show_object" in globals():
    show_object(create_counterbore())
