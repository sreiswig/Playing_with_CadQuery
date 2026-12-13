from cq_artifacts.cylinder_dims import (
    DEFAULT_DIAMETER_MM,
    DEFAULT_HEIGHT_MM,
    cylinder_deny_message,
    make_cylinder,
)
from cq_artifacts.outcome import Err


def create_cylinder(
    diameter: float = DEFAULT_DIAMETER_MM,
    height: float = DEFAULT_HEIGHT_MM,
):
    """Parametric cylindrical stock. Units: millimetres.

    The default diameter and height are 10 mm. That blank is a demo
    size and is not from a standard. The solid is centred on the origin
    with its axis along Z, the same placement as the box primitive.
    """
    sized = make_cylinder(diameter, height)
    if isinstance(sized, Err):
        raise ValueError(cylinder_deny_message(sized.error))
    spec = sized.value
    import cadquery as cq

    return cq.Workplane("XY").cylinder(spec.height_mm, spec.diameter_mm / 2.0)


if __name__ == "__main__":
    import cadquery as cq

    model = create_cylinder()
    cq.exporters.export(model, "cylinder.step")
    print("Cylinder model exported to cylinder.step")

if "show_object" in globals():
    show_object(create_cylinder())
