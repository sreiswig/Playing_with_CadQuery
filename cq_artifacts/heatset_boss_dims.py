"""Pure millimetre spec for an FDM heat-set insert boss. No CadQuery.

The default series is the ruthex RX-M3x5.7 brass insert. These figures
are that supplier's installation reference. They are not an ISO
standard. They are also not the ruthex M3x5x4 VORON insert, which uses
a 4.4 mm installation hole and is rejected by ``insert_series``.

ruthex RX-M3x5.7 reference, millimetres:

- internal thread M3×0.5 (ISO 262). The helix is not modeled.
- outer knurl diameter ``D1`` = 4.6. Reference only, not modeled.
- lead-in diameter ``D2`` = 3.9. Reference only, not modeled.
- recommended installation hole ``d3`` = 4.0. This is the default hole.
- insert length ``L`` = 5.7. Reference only, not modeled.
- minimum blind-hole depth ``L + 1.0`` = 6.7. This is the default depth.
- minimum radial wall ``W`` = 1.6, so the minimum boss outside diameter
  is ``d3 + 2 * W`` = 7.2. That minimum is the default boss diameter.

The solid is a plain cylindrical boss on a rectangular plate, with a
plain blind hole. No knurl and no thread.

The default plate is 20×20×3 mm and the default boss height is 7.0 mm.
Those are a demo. No standard and no ruthex drawing defines them. The
7.0 mm boss is taller than the 6.7 mm hole, so the demo pocket leaves a
solid floor and does not enter the plate. The plate below that floor
is extra stock.

The plate is centred on the origin. The boss rises from the +Z face.
The boss must lie strictly inside the plate. The blind hole must be at
least the series minimum depth and must leave a floor of at least
``MIN_BLIND_FLOOR_MM`` (0.8 mm). That floor is a non-standard FDM/B-rep
limit, not an ISO dimension and not a ruthex figure. A thinner floor
collapses into a through hole when the solid is built. The radial wall
``(boss_diameter - hole_diameter) / 2`` must be at least the series
minimum.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Literal

from .outcome import Err, Ok, Result

# ruthex RX-M3x5.7 supplier reference. Not ISO. Not the VORON insert.
_RUTHEX_SERIES_ID = "ruthex-m3x5.7"
_KNURL_DIAMETER_MM = 4.6
_LEAD_IN_DIAMETER_MM = 3.9
_INSTALL_HOLE_DIAMETER_MM = 4.0
_INSERT_LENGTH_MM = 5.7
_DEPTH_ALLOWANCE_MM = 1.0
_MIN_RADIAL_WALL_MM = 1.6
_THREAD_DESIGNATION = "M3x0.5"


@dataclass(frozen=True, slots=True)
class InsertSeries:
    """One heat-set insert's installation reference. Knurl and lead-in are not modeled."""

    series_id: str
    thread_designation: str
    knurl_diameter_mm: float
    lead_in_diameter_mm: float
    install_hole_diameter_mm: float
    insert_length_mm: float
    depth_allowance_mm: float
    min_radial_wall_mm: float

    @property
    def min_hole_depth_mm(self) -> float:
        """Insert length plus the supplier's extra blind-hole allowance."""
        return self.insert_length_mm + self.depth_allowance_mm

    @property
    def min_boss_diameter_mm(self) -> float:
        """Installation hole plus twice the minimum radial wall."""
        return self.install_hole_diameter_mm + 2.0 * self.min_radial_wall_mm


RUTHEX_RX_M3X5_7 = InsertSeries(
    series_id=_RUTHEX_SERIES_ID,
    thread_designation=_THREAD_DESIGNATION,
    knurl_diameter_mm=_KNURL_DIAMETER_MM,
    lead_in_diameter_mm=_LEAD_IN_DIAMETER_MM,
    install_hole_diameter_mm=_INSTALL_HOLE_DIAMETER_MM,
    insert_length_mm=_INSERT_LENGTH_MM,
    depth_allowance_mm=_DEPTH_ALLOWANCE_MM,
    min_radial_wall_mm=_MIN_RADIAL_WALL_MM,
)

# Stable order is the order named in an unknown-series error.
INSERT_SERIES: tuple[InsertSeries, ...] = (RUTHEX_RX_M3X5_7,)

DEFAULT_INSERT_SERIES = RUTHEX_RX_M3X5_7.series_id
DEFAULT_HOLE_DIAMETER_MM = RUTHEX_RX_M3X5_7.install_hole_diameter_mm
DEFAULT_HOLE_DEPTH_MM = RUTHEX_RX_M3X5_7.min_hole_depth_mm
DEFAULT_BOSS_DIAMETER_MM = RUTHEX_RX_M3X5_7.min_boss_diameter_mm
# Demo stock around the cited boss diameter. Not from ruthex or a standard.
DEFAULT_BOSS_HEIGHT_MM = 7.0
DEFAULT_PLATE_LENGTH_MM = 20.0
DEFAULT_PLATE_WIDTH_MM = 20.0
DEFAULT_PLATE_THICKNESS_MM = 3.0
# Non-standard FDM/B-rep minimum floor under the blind hole. Not ISO
# and not a ruthex dimension. CadQuery turns a thinner floor into a
# through hole. The same limit is used for a blind ``boss`` hole.
MIN_BLIND_FLOOR_MM = 0.8

Field = Literal[
    "insert_series",
    "boss_diameter",
    "boss_height",
    "hole_diameter",
    "hole_depth",
    "plate_length",
    "plate_width",
    "plate_thickness",
]


class HeatsetBossDenyCode(Enum):
    NOT_A_STRING = "not_a_string"
    UNKNOWN_SERIES = "unknown_series"
    NOT_A_NUMBER = "not_a_number"
    NON_FINITE = "non_finite"
    NON_POSITIVE = "non_positive"
    DOES_NOT_FIT = "does_not_fit"


@dataclass(frozen=True, slots=True)
class HeatsetBossDeny:
    code: HeatsetBossDenyCode
    field: Field
    value: object


@dataclass(frozen=True, slots=True)
class HeatsetBoss:
    """Plate centred on the origin. Boss on the +Z face. Blind hole from the top.

    ``radial_wall_mm`` is ``(boss_diameter - hole_diameter) / 2``. The
    knurl and the lead-in stay on the series record; they are not fields
    of the solid.
    """

    insert_series: str
    boss_diameter_mm: float
    boss_height_mm: float
    hole_diameter_mm: float
    hole_depth_mm: float
    plate_length_mm: float
    plate_width_mm: float
    plate_thickness_mm: float
    radial_wall_mm: float


def heatset_boss_deny_message(deny: HeatsetBossDeny) -> str:
    base = f"heatset-boss {deny.field} {deny.value!r} is {deny.code.value}"
    if deny.code is HeatsetBossDenyCode.UNKNOWN_SERIES:
        known = ", ".join(series.series_id for series in INSERT_SERIES)
        return f"{base}; known: {known}"
    return base


def find_insert_series(series_id: str) -> InsertSeries | None:
    for series in INSERT_SERIES:
        if series.series_id == series_id:
            return series
    return None


def radial_wall_mm(boss_diameter_mm: float, hole_diameter_mm: float) -> float:
    return (boss_diameter_mm - hole_diameter_mm) / 2.0


def stack_height_mm(spec: HeatsetBoss) -> float:
    """Plate thickness plus boss height."""
    return spec.plate_thickness_mm + spec.boss_height_mm


def volume_mm3(spec: HeatsetBoss) -> float:
    """Plate plus boss cylinder, minus the blind hole.

    The hole is narrower than the boss and stops short of the bottom
    face, so the removed cylinder lies inside the union.
    """
    plate = spec.plate_length_mm * spec.plate_width_mm * spec.plate_thickness_mm
    boss = math.pi * (spec.boss_diameter_mm / 2.0) ** 2 * spec.boss_height_mm
    hole = math.pi * (spec.hole_diameter_mm / 2.0) ** 2 * spec.hole_depth_mm
    return plate + boss - hole


def make_heatset_boss(
    insert_series: object,
    boss_diameter: object,
    boss_height: object,
    hole_diameter: object,
    hole_depth: object,
    plate_length: object,
    plate_width: object,
    plate_thickness: object,
) -> Result[HeatsetBoss, HeatsetBossDeny]:
    """Accept a finite boss for a known insert series.

    An unknown series is rejected before the sizes are read, and the
    message lists the known ids. Sizes are strictly positive and finite.
    The radial wall must be at least the series minimum. The boss must
    lie strictly inside the plate. The hole depth must be at least the
    series minimum and must leave at least ``MIN_BLIND_FLOOR_MM`` of
    solid under the hole. The floor comparison allows 1e-9 mm so an
    exact 0.8 mm floor is accepted.

    A thin wall and a boss that does not fit the plate are both reported
    on ``boss_diameter``. A shallow hole and a hole whose floor is
    thinner than the minimum are both reported on ``hole_depth``. The
    wall is checked first, then the series minimum depth, then the floor.
    """
    series = _series(insert_series)
    if isinstance(series, Err):
        return series
    boss_diameter_mm = _finite_positive("boss_diameter", boss_diameter)
    if isinstance(boss_diameter_mm, Err):
        return boss_diameter_mm
    boss_height_mm = _finite_positive("boss_height", boss_height)
    if isinstance(boss_height_mm, Err):
        return boss_height_mm
    hole_mm = _finite_positive("hole_diameter", hole_diameter)
    if isinstance(hole_mm, Err):
        return hole_mm
    depth_mm = _finite_positive("hole_depth", hole_depth)
    if isinstance(depth_mm, Err):
        return depth_mm
    length_mm = _finite_positive("plate_length", plate_length)
    if isinstance(length_mm, Err):
        return length_mm
    width_mm = _finite_positive("plate_width", plate_width)
    if isinstance(width_mm, Err):
        return width_mm
    thickness_mm = _finite_positive("plate_thickness", plate_thickness)
    if isinstance(thickness_mm, Err):
        return thickness_mm

    wall = radial_wall_mm(boss_diameter_mm.value, hole_mm.value)
    if wall < series.value.min_radial_wall_mm:
        return Err(
            HeatsetBossDeny(HeatsetBossDenyCode.DOES_NOT_FIT, "boss_diameter", boss_diameter)
        )
    if boss_diameter_mm.value >= length_mm.value or boss_diameter_mm.value >= width_mm.value:
        return Err(
            HeatsetBossDeny(HeatsetBossDenyCode.DOES_NOT_FIT, "boss_diameter", boss_diameter)
        )
    if depth_mm.value < series.value.min_hole_depth_mm:
        return Err(HeatsetBossDeny(HeatsetBossDenyCode.DOES_NOT_FIT, "hole_depth", hole_depth))
    stack = thickness_mm.value + boss_height_mm.value
    if not _blind_floor_ok(stack, depth_mm.value):
        return Err(HeatsetBossDeny(HeatsetBossDenyCode.DOES_NOT_FIT, "hole_depth", hole_depth))

    return Ok(
        HeatsetBoss(
            series.value.series_id,
            boss_diameter_mm.value,
            boss_height_mm.value,
            hole_mm.value,
            depth_mm.value,
            length_mm.value,
            width_mm.value,
            thickness_mm.value,
            wall,
        )
    )


def _blind_floor_ok(stack_mm: float, hole_depth_mm: float) -> bool:
    """True when the remaining floor is at least the FDM/B-rep minimum.

    ``1e-9`` mm keeps an exact ``MIN_BLIND_FLOOR_MM`` floor from failing
    on IEEE-754 rounding. It is not an ISO or ruthex allowance.
    """
    floor_mm = stack_mm - hole_depth_mm
    return floor_mm >= MIN_BLIND_FLOOR_MM - 1e-9


def _series(value: object) -> Result[InsertSeries, HeatsetBossDeny]:
    if not isinstance(value, str):
        return Err(HeatsetBossDeny(HeatsetBossDenyCode.NOT_A_STRING, "insert_series", value))
    found = find_insert_series(value)
    if found is None:
        return Err(HeatsetBossDeny(HeatsetBossDenyCode.UNKNOWN_SERIES, "insert_series", value))
    return Ok(found)


def _finite_number(field: Field, value: object) -> Result[float, HeatsetBossDeny]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return Err(HeatsetBossDeny(HeatsetBossDenyCode.NOT_A_NUMBER, field, value))
    number = float(value)
    if not math.isfinite(number):
        return Err(HeatsetBossDeny(HeatsetBossDenyCode.NON_FINITE, field, value))
    return Ok(number)


def _finite_positive(field: Field, value: object) -> Result[float, HeatsetBossDeny]:
    found = _finite_number(field, value)
    if isinstance(found, Err):
        return found
    if found.value <= 0.0:
        return Err(HeatsetBossDeny(HeatsetBossDenyCode.NON_POSITIVE, field, value))
    return found
