"""Pure millimetre extents for a cylindrical stock blank. No CadQuery.

The default diameter and height, 10 mm by 10 mm, are a demo size. No
standard defines them. Both extents are free parameters and must be
finite and strictly positive. The solid is centred on the origin with
its axis along Z.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Literal

from .outcome import Err, Ok, Result

# Demo stock for the committed solid. Not taken from a standard.
DEFAULT_DIAMETER_MM = 10.0
DEFAULT_HEIGHT_MM = 10.0

Field = Literal["diameter", "height"]


class CylinderDenyCode(Enum):
    NOT_A_NUMBER = "not_a_number"
    NON_FINITE = "non_finite"
    NON_POSITIVE = "non_positive"


@dataclass(frozen=True, slots=True)
class CylinderDeny:
    code: CylinderDenyCode
    field: Field
    value: object


@dataclass(frozen=True, slots=True)
class Cylinder:
    """Cylinder centred on the origin. Axis along Z."""

    diameter_mm: float
    height_mm: float


def cylinder_deny_message(deny: CylinderDeny) -> str:
    return f"cylinder {deny.field} {deny.value!r} is {deny.code.value}"


def volume_mm3(spec: Cylinder) -> float:
    return math.pi * (spec.diameter_mm / 2.0) ** 2 * spec.height_mm


def make_cylinder(diameter: object, height: object) -> Result[Cylinder, CylinderDeny]:
    """Accept a finite, strictly positive diameter and height in mm."""
    diameter_mm = _finite_positive("diameter", diameter)
    if isinstance(diameter_mm, Err):
        return diameter_mm
    height_mm = _finite_positive("height", height)
    if isinstance(height_mm, Err):
        return height_mm
    return Ok(Cylinder(diameter_mm.value, height_mm.value))


def _finite_positive(field: Field, value: object) -> Result[float, CylinderDeny]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return Err(CylinderDeny(CylinderDenyCode.NOT_A_NUMBER, field, value))
    number = float(value)
    if not math.isfinite(number):
        return Err(CylinderDeny(CylinderDenyCode.NON_FINITE, field, value))
    if number <= 0.0:
        return Err(CylinderDeny(CylinderDenyCode.NON_POSITIVE, field, value))
    return Ok(number)
