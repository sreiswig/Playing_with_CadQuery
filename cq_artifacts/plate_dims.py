"""Pure millimetre spec for a mounting plate with a hole grid. No CadQuery.

The hole diameter reuses the ISO 273:1979 medium-series clearance hole
for an M3 screw, the same 3.4 mm constant as the through-hole plate.
Every hole is a plain cylinder through the plate. There is no thread.

The default plate is 40×40×4 mm with a 2×2 grid on a 20 mm pitch.
That plate, the grid counts, and the pitch are a demo. No standard
defines them. Only the 3.4 mm hole is from ISO 273.

The plate is centred on the origin. ``length``, ``width``, and
``thickness`` are the X, Y, and Z extents. The grid is centred on the
same origin. Hole axes are parallel to Z. A count of 1 puts the single
hole on the centre line and does not use the pitch to place it. The
pitch must still be a positive finite number.

Holes in a row or column must not touch: when that count is greater
than 1, the pitch is strictly greater than the hole diameter. Every
hole must lie strictly inside the plate, with a positive margin from
the hole edge to the plate edge.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Literal

from .outcome import Err, Ok, Result
from .through_hole_dims import DEFAULT_HOLE_DIAMETER_MM

# ``DEFAULT_HOLE_DIAMETER_MM`` is the ISO 273:1979 medium-series M3 hole,
# the same object as the through-hole default.
# Demo plate and grid for the committed solid. Not taken from a standard.
DEFAULT_LENGTH_MM = 40.0
DEFAULT_WIDTH_MM = 40.0
DEFAULT_THICKNESS_MM = 4.0
DEFAULT_NX = 2
DEFAULT_NY = 2
DEFAULT_PITCH_X_MM = 20.0
DEFAULT_PITCH_Y_MM = 20.0

Field = Literal[
    "length",
    "width",
    "thickness",
    "nx",
    "ny",
    "pitch_x",
    "pitch_y",
    "hole_diameter",
]


class PlateDenyCode(Enum):
    NOT_A_NUMBER = "not_a_number"
    NON_FINITE = "non_finite"
    NON_POSITIVE = "non_positive"
    NOT_AN_INTEGER = "not_an_integer"
    DOES_NOT_FIT = "does_not_fit"


@dataclass(frozen=True, slots=True)
class PlateDeny:
    code: PlateDenyCode
    field: Field
    value: object


@dataclass(frozen=True, slots=True)
class Plate:
    """Plate centred on the origin. Grid centred on the same origin."""

    length_mm: float
    width_mm: float
    thickness_mm: float
    nx: int
    ny: int
    pitch_x_mm: float
    pitch_y_mm: float
    hole_diameter_mm: float


def plate_deny_message(deny: PlateDeny) -> str:
    return f"plate {deny.field} {deny.value!r} is {deny.code.value}"


def hole_axis_offsets_mm(count: int, pitch_mm: float) -> tuple[float, ...]:
    """Hole centres along one axis, centred on zero.

    ``count`` is at least 1. A single hole sits at 0 and ignores
    ``pitch_mm``. Two holes sit at ±pitch/2. Larger counts step by
    ``pitch_mm`` and stay symmetric about zero.
    """
    mid = (count - 1) / 2.0
    return tuple((index - mid) * pitch_mm for index in range(count))


def edge_margin_mm(
    extent_mm: float,
    count: int,
    pitch_mm: float,
    diameter_mm: float,
) -> float:
    """Distance from the outer hole edge to the plate edge on one axis.

    Positive means every hole on this axis is strictly inside the plate.
    """
    outer = max(abs(offset) for offset in hole_axis_offsets_mm(count, pitch_mm))
    return extent_mm / 2.0 - outer - diameter_mm / 2.0


def volume_mm3(spec: Plate) -> float:
    """Plate volume minus one cylindrical hole per grid position.

    The pitch rule keeps the holes from overlapping, so each hole is
    subtracted once for the full thickness.
    """
    plate = spec.length_mm * spec.width_mm * spec.thickness_mm
    one = math.pi * (spec.hole_diameter_mm / 2.0) ** 2 * spec.thickness_mm
    return plate - spec.nx * spec.ny * one


def make_plate(
    length: object,
    width: object,
    thickness: object,
    nx: object,
    ny: object,
    pitch_x: object,
    pitch_y: object,
    hole_diameter: object,
) -> Result[Plate, PlateDeny]:
    """Accept a finite plate whose holes stay strictly inside the outline.

    Size fields are strictly positive and finite. ``nx`` and ``ny`` are
    integers of at least 1; a bool or a float is rejected. When a count
    is greater than 1, that axis pitch must be strictly greater than the
    hole diameter so neighbouring holes do not touch.

    An edge failure on an axis with one hole is reported on
    ``hole_diameter``. An edge failure on an axis with several holes is
    reported on ``length`` or ``width``. A pitch that is not strictly
    greater than the hole is reported on ``pitch_x`` or ``pitch_y``.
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
    nx_count = _count("nx", nx)
    if isinstance(nx_count, Err):
        return nx_count
    ny_count = _count("ny", ny)
    if isinstance(ny_count, Err):
        return ny_count
    pitch_x_mm = _finite_positive("pitch_x", pitch_x)
    if isinstance(pitch_x_mm, Err):
        return pitch_x_mm
    pitch_y_mm = _finite_positive("pitch_y", pitch_y)
    if isinstance(pitch_y_mm, Err):
        return pitch_y_mm
    hole_mm = _finite_positive("hole_diameter", hole_diameter)
    if isinstance(hole_mm, Err):
        return hole_mm

    if nx_count.value > 1 and pitch_x_mm.value <= hole_mm.value:
        return Err(PlateDeny(PlateDenyCode.DOES_NOT_FIT, "pitch_x", pitch_x))
    if ny_count.value > 1 and pitch_y_mm.value <= hole_mm.value:
        return Err(PlateDeny(PlateDenyCode.DOES_NOT_FIT, "pitch_y", pitch_y))
    if _margin_fails(length_mm.value, nx_count.value, pitch_x_mm.value, hole_mm.value):
        field: Field = "hole_diameter" if nx_count.value == 1 else "length"
        value = hole_diameter if field == "hole_diameter" else length
        return Err(PlateDeny(PlateDenyCode.DOES_NOT_FIT, field, value))
    if _margin_fails(width_mm.value, ny_count.value, pitch_y_mm.value, hole_mm.value):
        field = "hole_diameter" if ny_count.value == 1 else "width"
        value = hole_diameter if field == "hole_diameter" else width
        return Err(PlateDeny(PlateDenyCode.DOES_NOT_FIT, field, value))

    return Ok(
        Plate(
            length_mm.value,
            width_mm.value,
            thickness_mm.value,
            nx_count.value,
            ny_count.value,
            pitch_x_mm.value,
            pitch_y_mm.value,
            hole_mm.value,
        )
    )


def _margin_fails(extent: float, count: int, pitch: float, diameter: float) -> bool:
    return edge_margin_mm(extent, count, pitch, diameter) <= 0.0


def _finite_number(field: Field, value: object) -> Result[float, PlateDeny]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return Err(PlateDeny(PlateDenyCode.NOT_A_NUMBER, field, value))
    number = float(value)
    if not math.isfinite(number):
        return Err(PlateDeny(PlateDenyCode.NON_FINITE, field, value))
    return Ok(number)


def _finite_positive(field: Field, value: object) -> Result[float, PlateDeny]:
    found = _finite_number(field, value)
    if isinstance(found, Err):
        return found
    if found.value <= 0.0:
        return Err(PlateDeny(PlateDenyCode.NON_POSITIVE, field, value))
    return found


def _count(field: Field, value: object) -> Result[int, PlateDeny]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return Err(PlateDeny(PlateDenyCode.NOT_A_NUMBER, field, value))
    if isinstance(value, float):
        if not math.isfinite(value):
            return Err(PlateDeny(PlateDenyCode.NON_FINITE, field, value))
        return Err(PlateDeny(PlateDenyCode.NOT_AN_INTEGER, field, value))
    if value < 1:
        return Err(PlateDeny(PlateDenyCode.NON_POSITIVE, field, value))
    return Ok(value)
