from cq_artifacts.m3_washer_dims import make_m3_washer

# 0.05 mm past each face so the cutter is not coincident with it.
# This overshoot is a CAD-only modeling detail, not an ISO dimension.
_BORE_CUTTER_OVERSHOOT_MM = 0.05


def create_m3_washer():
    """ISO 7089:2000 M3 plain washer envelope. No chamfer.

    Units are millimetres. Normal series, product grade A. The solid
    uses cited envelope limits only:

    - ISO 7089:2000 Table 1 outside diameter d2 nominal = d2 max = 7.0.
    - ISO 7089:2000 Table 1 thickness h max = 0.55. Nominal h is 0.5
      and is not the modeled thickness. DIN 125 called this thickness
      ``s``; it is the same limit.
    - ISO 7089:2000 Table 1 bore d1 nominal = d1 min = 3.2.

    One face is z = 0 and the washer occupies +Z. This is a plain
    washer. ISO 7089 grade A has no chamfer.
    """
    spec = make_m3_washer()
    import cadquery as cq

    body = (
        cq.Workplane("XY")
        .circle(spec.outside_diameter_mm / 2.0)
        .extrude(spec.thickness_mm)
    )
    bore = (
        cq.Workplane("XY")
        .workplane(offset=spec.thickness_mm + _BORE_CUTTER_OVERSHOOT_MM)
        .circle(spec.bore_diameter_mm / 2.0)
        .extrude(-(spec.thickness_mm + 2.0 * _BORE_CUTTER_OVERSHOOT_MM))
    )
    return body.cut(bore)


if __name__ == "__main__":
    import cadquery as cq

    model = create_m3_washer()
    cq.exporters.export(model, "m3-washer.step")
    print("M3 washer envelope exported to m3-washer.step")

if "show_object" in globals():
    show_object(create_m3_washer())
