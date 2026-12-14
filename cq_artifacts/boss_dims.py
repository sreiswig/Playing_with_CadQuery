"""Pure millimetre spec for a cylindrical boss on a plate. No CadQuery.

The hole diameter reuses the ISO 273:1979 medium-series clearance hole
for an M3 screw, the same 3.4 mm constant as the through-hole plate.
The hole is a plain cylinder. There is no thread.

The default boss is 8 mm in diameter and 6 mm tall, on a 20×20×3 mm
plate, with the hole through the whole stack. Those sizes are a demo.
No standard defines them. The 8 mm diameter is large enough for an
ISO 7089:2000 M3 washer (d2 max 7.0 mm) to seat on the boss top face.
The 7.0 mm washer is the cited envelope; the 8 mm boss is not an ISO
size.

The plate is centred on the origin, the same placement as the
through-hole plate. The boss rises from the +Z face and is centred on
Z. The boss outline must lie strictly inside the plate. The boss
diameter must be strictly greater than the hole diameter.

``hole_depth`` is optional. ``None`` is a through hole. A number is a
blind hole measured down from the boss top face. A blind hole must be
strictly positive and must leave a floor of at least
``MIN_BLIND_FLOOR_MM`` (0.8 mm). That floor is a non-standard FDM/B-rep
limit, not an ISO dimension. A thinner floor collapses into a through
hole when the solid is built.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Literal

from .outcome import Err, Ok, Result
from .through_hole_dims import DEFAULT_HOLE_DIAMETER_MM

# ISO 273:1979 medium series, M3. Same object as the through-hole default.
HOLE_DIAMETER_MM = DEFAULT_HOLE_DIAMETER_MM

# Demo boss and plate for the committed solid. Not taken from a standard.
# 8 mm is a demo choice above the ISO 7089:2000 M3 washer d2 max of 7.0 mm.
DEFAULT_BOSS_DIAMETER_MM = 8.0
DEFAULT_BOSS_HEIGHT_MM = 6.0
DEFAULT_PLATE_LENGTH_MM = 20.0
DEFAULT_PLATE_WIDTH_MM = 20.0
DEFAULT_PLATE_THICKNESS_MM = 3.0
# Non-standard FDM/B-rep minimum floor under a blind hole. Not ISO.
# CadQuery turns a thinner remaining floor into a through hole.
MIN_BLIND_FLOOR_MM = 0.8

Field = Literal[
    "boss_diameter",
    "boss_height",
    "hole_diameter",
    "plate_length",
    "plate_width",
    "plate_thickness",
    "hole_depth",
]


class BossDenyCode(Enum):
    NOT_A_NUMBER = "not_a_number"
    NON_FINITE = "non_finite"
    NON_POSITIVE = "non_positive"
    DOES_NOT_FIT = "does_not_fit"


@dataclass(frozen=True, slots=True)
class BossDeny:
    code: BossDenyCode
    field: Field
    value: object


@dataclass(frozen=True, slots=True)
class Boss:
    """Plate centred on the origin. Boss on the +Z face. Hole on Z.

    ``hole_depth_mm`` is ``None`` when the hole goes through the stack.
    Otherwise it is the blind depth down from the boss top face.
    """

    boss_diameter_mm: float
    boss_height_mm: float
    hole_diameter_mm: float
    plate_length_mm: float
    plate_width_mm: float
    plate_thickness_mm: float
    hole_depth_mm: float | None


def boss_deny_message(deny: BossDeny) -> str:
    return f"boss {deny.field} {deny.value!r} is {deny.code.value}"


def stack_height_mm(spec: Boss) -> float:
    """Plate thickness plus boss height."""
    return spec.plate_thickness_mm + spec.boss_height_mm


def cut_depth_mm(spec: Boss) -> float:
    """Depth of material the hole removes, measured from the boss top."""
    if spec.hole_depth_mm is None:
        return stack_height_mm(spec)
    return spec.hole_depth_mm


def volume_mm3(spec: Boss) -> float:
    """Plate plus boss cylinder, minus the hole.

    The hole is narrower than the boss and the boss is inside the plate,
    so the hole lies inside the union. A through hole removes the full
    stack. A blind hole removes only its depth.
    """
    plate = spec.plate_length_mm * spec.plate_width_mm * spec.plate_thickness_mm
    boss = math.pi * (spec.boss_diameter_mm / 2.0) ** 2 * spec.boss_height_mm
    hole = math.pi * (spec.hole_diameter_mm / 2.0) ** 2 * cut_depth_mm(spec)
    return plate + boss - hole


def make_boss(
    boss_diameter: object,
    boss_height: object,
    hole_diameter: object,
    plate_length: object,
    plate_width: object,
    plate_thickness: object,
    hole_depth: object = None,
) -> Result[Boss, BossDeny]:
    """Accept a finite boss that fits on the plate and can take the hole.

    Size fields are strictly positive and finite. ``hole_depth`` may be
    ``None`` for a through hole. A blind depth is strictly positive and
    must leave at least ``MIN_BLIND_FLOOR_MM`` of solid under the hole.
    The comparison allows 1e-9 mm so an exact 0.8 mm floor is accepted.

    The hole is rejected when it is not strictly smaller than the boss
    (``hole_diameter``). The boss is rejected when its circle touches or
    crosses a plate edge (``boss_diameter``). A blind hole whose floor
    is thinner than the minimum is rejected (``hole_depth``).
    """
    boss_diameter_mm = _finite_positive("boss_diameter", boss_diameter)
    if isinstance(boss_diameter_mm, Err):
        return boss_diameter_mm
    boss_height_mm = _finite_positive("boss_height", boss_height)
    if isinstance(boss_height_mm, Err):
        return boss_height_mm
    hole_mm = _finite_positive("hole_diameter", hole_diameter)
    if isinstance(hole_mm, Err):
        return hole_mm
    length_mm = _finite_positive("plate_length", plate_length)
    if isinstance(length_mm, Err):
        return length_mm
    width_mm = _finite_positive("plate_width", plate_width)
    if isinstance(width_mm, Err):
        return width_mm
    thickness_mm = _finite_positive("plate_thickness", plate_thickness)
    if isinstance(thickness_mm, Err):
        return thickness_mm
    depth_mm = _optional_depth(hole_depth)
    if isinstance(depth_mm, Err):
        return depth_mm

    if boss_diameter_mm.value <= hole_mm.value:
        return Err(BossDeny(BossDenyCode.DOES_NOT_FIT, "hole_diameter", hole_diameter))
    if boss_diameter_mm.value >= length_mm.value or boss_diameter_mm.value >= width_mm.value:
        return Err(BossDeny(BossDenyCode.DOES_NOT_FIT, "boss_diameter", boss_diameter))
    stack = thickness_mm.value + boss_height_mm.value
    if depth_mm.value is not None and not _blind_floor_ok(stack, depth_mm.value):
        return Err(BossDeny(BossDenyCode.DOES_NOT_FIT, "hole_depth", hole_depth))

    return Ok(
        Boss(
            boss_diameter_mm.value,
            boss_height_mm.value,
            hole_mm.value,
            length_mm.value,
            width_mm.value,
            thickness_mm.value,
            depth_mm.value,
        )
    )


def _blind_floor_ok(stack_mm: float, hole_depth_mm: float) -> bool:
    """True when the remaining floor is at least the FDM/B-rep minimum.

    ``1e-9`` mm keeps an exact ``MIN_BLIND_FLOOR_MM`` floor from failing
    on IEEE-754 rounding. It is not an ISO allowance.
    """
    floor_mm = stack_mm - hole_depth_mm
    return floor_mm >= MIN_BLIND_FLOOR_MM - 1e-9


def _optional_depth(value: object) -> Result[float | None, BossDeny]:
    if value is None:
        return Ok(None)
    found = _finite_positive("hole_depth", value)
    if isinstance(found, Err):
        return found
    return Ok(found.value)


def _finite_number(field: Field, value: object) -> Result[float, BossDeny]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return Err(BossDeny(BossDenyCode.NOT_A_NUMBER, field, value))
    number = float(value)
    if not math.isfinite(number):
        return Err(BossDeny(BossDenyCode.NON_FINITE, field, value))
    return Ok(number)


def _finite_positive(field: Field, value: object) -> Result[float, BossDeny]:
    found = _finite_number(field, value)
    if isinstance(found, Err):
        return found
    if found.value <= 0.0:
        return Err(BossDeny(BossDenyCode.NON_POSITIVE, field, value))
    return found
