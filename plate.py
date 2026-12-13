from cq_artifacts.outcome import Err
from cq_artifacts.plate_dims import (
    DEFAULT_HOLE_DIAMETER_MM,
    DEFAULT_LENGTH_MM,
    DEFAULT_NX,
    DEFAULT_NY,
    DEFAULT_PITCH_X_MM,
    DEFAULT_PITCH_Y_MM,
    DEFAULT_THICKNESS_MM,
    DEFAULT_WIDTH_MM,
    hole_axis_offsets_mm,
    make_plate,
    plate_deny_message,
)


def create_plate(
    length: float = DEFAULT_LENGTH_MM,
    width: float = DEFAULT_WIDTH_MM,
    thickness: float = DEFAULT_THICKNESS_MM,
    nx: int = DEFAULT_NX,
    ny: int = DEFAULT_NY,
    pitch_x: float = DEFAULT_PITCH_X_MM,
    pitch_y: float = DEFAULT_PITCH_Y_MM,
    hole_diameter: float = DEFAULT_HOLE_DIAMETER_MM,
):
    """Rectangular mounting plate with a centred grid of clearance holes.

    Units are millimetres. The default hole is 3.4 mm, the ISO 273:1979
    medium-series clearance hole for an M3 screw, the same diameter as
    ``create_through_hole``. The default plate is 40×40×4 mm with a 2×2
    grid at 20 mm pitch. That plate and that pitch are a demo. No
    standard defines them.

    ``length``, ``width``, and ``thickness`` are the plate extents
    (X, Y, Z). The plate is centred on the origin. ``nx`` and ``ny``
    are the hole counts. ``pitch_x`` and ``pitch_y`` are the centre
    spacing. A count of 1 keeps that hole on the centre line. Every
    hole is parallel to the thickness and goes through the plate.
    """
    sized = make_plate(length, width, thickness, nx, ny, pitch_x, pitch_y, hole_diameter)
    if isinstance(sized, Err):
        raise ValueError(plate_deny_message(sized.error))
    spec = sized.value
    import cadquery as cq

    plate = cq.Workplane("XY").box(spec.length_mm, spec.width_mm, spec.thickness_mm)
    xs = hole_axis_offsets_mm(spec.nx, spec.pitch_x_mm)
    ys = hole_axis_offsets_mm(spec.ny, spec.pitch_y_mm)
    radius = spec.hole_diameter_mm / 2.0
    for y in ys:
        for x in xs:
            # Extrude past both faces so the cutter is not coincident with the plate.
            cutter = (
                cq.Workplane("XY")
                .center(x, y)
                .circle(radius)
                .extrude(spec.thickness_mm, both=True)
            )
            plate = plate.cut(cutter)
    return plate


if __name__ == "__main__":
    import cadquery as cq

    model = create_plate()
    cq.exporters.export(model, "plate.step")
    print("Plate model exported to plate.step")

if "show_object" in globals():
    show_object(create_plate())
