"""Pure millimetre spec for an M3 socket-head counterbored plate. No CadQuery.

The through hole is the ISO 273:1979 medium-series clearance hole for
M3, the same 3.4 mm constant as the through-hole plate. The pocket
starts from the ISO 4762 M3 head envelope already stored for the socket
head cap screw: dk max 5.5 mm and k max 3.0 mm.

``radial_clearance`` and ``depth_clearance`` are extra room beyond that
head envelope. They are a CAD/FDM choice, not an ISO dimension. Zero
keeps the pocket on the cited envelope. ``radial_clearance`` is added
to the pocket radius, so the diameter grows by twice that value. It is
not a diametral allowance. ``depth_clearance`` is added to k max.

DIN 974-1 sizes machined shop counterbores. This model does not use it.

The default plate is 20×20×6 mm with the hole centred and both
clearances at 0. That plate is a demo size. No standard defines it.
The plan matches the through-hole demo. The 6 mm thickness is taller
than k max so the default pocket stays a blind recess.

The plate is centred on the origin. The pocket opens on the +Z face.
The hole axis is parallel to Z and the pocket outline must lie strictly
inside the plate. The through hole is concentric and smaller, so it
stays inside when the pocket does. Pocket depth must be strictly less
than the plate thickness, and the pocket diameter must be strictly
greater than the through hole.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Literal

from .m3_shcs_dims import HEAD_DIAMETER_MM, HEAD_HEIGHT_MM
from .outcome import Err, Ok, Result
from .through_hole_dims import DEFAULT_HOLE_DIAMETER_MM

# ISO 273:1979 medium series, M3. Same object as the through-hole default.
THROUGH_DIAMETER_MM = DEFAULT_HOLE_DIAMETER_MM

# Demo plate for the committed solid. Not taken from a standard.
DEFAULT_PLATE_LENGTH_MM = 20.0
DEFAULT_PLATE_WIDTH_MM = 20.0
DEFAULT_PLATE_THICKNESS_MM = 6.0
DEFAULT_HOLE_X_MM = 0.0
DEFAULT_HOLE_Y_MM = 0.0
# CAD/FDM clearance beyond the ISO 4762 max head envelope. Not ISO.
DEFAULT_RADIAL_CLEARANCE_MM = 0.0
DEFAULT_DEPTH_CLEARANCE_MM = 0.0

Field = Literal[
    "length",
    "width",
    "thickness",
    "hole_x",
    "hole_y",
    "radial_clearance",
    "depth_clearance",
]


class CounterboreDenyCode(Enum):
    NOT_A_NUMBER = "not_a_number"
    NON_FINITE = "non_finite"
    NON_POSITIVE = "non_positive"
    NEGATIVE = "negative"
    DOES_NOT_FIT = "does_not_fit"


@dataclass(frozen=True, slots=True)
class CounterboreDeny:
    code: CounterboreDenyCode
    field: Field
    value: object


@dataclass(frozen=True, slots=True)
class Counterbore:
    """Plate centred on the origin. Pocket opens on +Z."""

    length_mm: float
    width_mm: float
    thickness_mm: float
    hole_x_mm: float
    hole_y_mm: float
    through_diameter_mm: float
    counterbore_diameter_mm: float
    counterbore_depth_mm: float
    radial_clearance_mm: float
    depth_clearance_mm: float


def counterbore_deny_message(deny: CounterboreDeny) -> str:
    return f"counterbore {deny.field} {deny.value!r} is {deny.code.value}"


def volume_mm3(spec: Counterbore) -> float:
    """Plate minus the through hole, minus the counterbore annulus.

    The through hole is removed for the full thickness. The pocket
    removes only the ring between the through hole and the counterbore,
    for the pocket depth. The two regions do not overlap.
    """
    plate = spec.length_mm * spec.width_mm * spec.thickness_mm
    through = math.pi * (spec.through_diameter_mm / 2.0) ** 2 * spec.thickness_mm
    annulus = math.pi * (
        (spec.counterbore_diameter_mm / 2.0) ** 2
        - (spec.through_diameter_mm / 2.0) ** 2
    ) * spec.counterbore_depth_mm
    return plate - through - annulus


def make_counterbore(
    length: object,
    width: object,
    thickness: object,
    hole_x: object,
    hole_y: object,
    radial_clearance: object,
    depth_clearance: object,
) -> Result[Counterbore, CounterboreDeny]:
    """Accept a finite plate whose pocket stays inside the outline.

    Size fields are strictly positive. Hole coordinates are finite
    offsets from the plate centre and may be zero or negative.
    Clearances are finite and may be zero; a negative clearance is
    rejected. The pocket is rejected when its circle touches or crosses
    the plate edge, when its depth is not strictly less than the plate
    thickness, or when its diameter is not strictly greater than the
    through hole.

    A plate smaller than the ISO 4762 head envelope fails
    ``radial_clearance`` even when that clearance is zero, because the
    pocket outline is what does not fit. A plate that is not strictly
    thicker than the pocket fails ``depth_clearance``.
    """
    length_mm = _finite_positive("length", length)
    if isinstance(length_mm, Err):
        return length_mm
    width_mm = _finite_positive("width", width)
    if isinstance(width_mm, Err):
        return width_mm
    thickness_mm = _finite_positive("thickness", thickness)
    if isinstance(thickness_mm, Err):
        return thickness_mm
    hole_x_mm = _finite_number("hole_x", hole_x)
    if isinstance(hole_x_mm, Err):
        return hole_x_mm
    hole_y_mm = _finite_number("hole_y", hole_y)
    if isinstance(hole_y_mm, Err):
        return hole_y_mm
    radial_mm = _finite_non_negative("radial_clearance", radial_clearance)
    if isinstance(radial_mm, Err):
        return radial_mm
    depth_mm = _finite_non_negative("depth_clearance", depth_clearance)
    if isinstance(depth_mm, Err):
        return depth_mm

    counterbore_diameter = HEAD_DIAMETER_MM + 2.0 * radial_mm.value
    counterbore_depth = HEAD_HEIGHT_MM + depth_mm.value
    radius = counterbore_diameter / 2.0
    if counterbore_diameter <= THROUGH_DIAMETER_MM:
        return Err(
            CounterboreDeny(
                CounterboreDenyCode.DOES_NOT_FIT,
                "radial_clearance",
                radial_clearance,
            )
        )
    if counterbore_diameter >= length_mm.value or counterbore_diameter >= width_mm.value:
        return Err(
            CounterboreDeny(
                CounterboreDenyCode.DOES_NOT_FIT,
                "radial_clearance",
                radial_clearance,
            )
        )
    if abs(hole_x_mm.value) + radius >= length_mm.value / 2.0:
        return Err(
            CounterboreDeny(CounterboreDenyCode.DOES_NOT_FIT, "hole_x", hole_x)
        )
    if abs(hole_y_mm.value) + radius >= width_mm.value / 2.0:
        return Err(
            CounterboreDeny(CounterboreDenyCode.DOES_NOT_FIT, "hole_y", hole_y)
        )
    if counterbore_depth >= thickness_mm.value:
        return Err(
            CounterboreDeny(
                CounterboreDenyCode.DOES_NOT_FIT,
                "depth_clearance",
                depth_clearance,
            )
        )

    return Ok(
        Counterbore(
            length_mm.value,
            width_mm.value,
            thickness_mm.value,
            hole_x_mm.value,
            hole_y_mm.value,
            THROUGH_DIAMETER_MM,
            counterbore_diameter,
            counterbore_depth,
            radial_mm.value,
            depth_mm.value,
        )
    )


def _finite_number(field: Field, value: object) -> Result[float, CounterboreDeny]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return Err(CounterboreDeny(CounterboreDenyCode.NOT_A_NUMBER, field, value))
    number = float(value)
    if not math.isfinite(number):
        return Err(CounterboreDeny(CounterboreDenyCode.NON_FINITE, field, value))
    return Ok(number)


def _finite_positive(field: Field, value: object) -> Result[float, CounterboreDeny]:
    found = _finite_number(field, value)
    if isinstance(found, Err):
        return found
    if found.value <= 0.0:
        return Err(CounterboreDeny(CounterboreDenyCode.NON_POSITIVE, field, value))
    return found


def _finite_non_negative(field: Field, value: object) -> Result[float, CounterboreDeny]:
    found = _finite_number(field, value)
    if isinstance(found, Err):
        return found
    if found.value < 0.0:
        return Err(CounterboreDeny(CounterboreDenyCode.NEGATIVE, field, value))
    return found
