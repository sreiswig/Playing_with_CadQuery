"""Pure millimetre envelope for an ISO 7089:2000 M3 plain washer. No CadQuery.

ISO 7089:2000 Table 1 (preferred dimensions), nominal size 3, normal
series, product grade A. The washer is plain: no chamfer. Hardness
classes 200 HV and 300 HV share this row; hardness is not modeled.
DIN 125 used ``s`` for the thickness ISO 7089 calls ``h``. ``s`` is that
same thickness, not a second limit.

Table 1, nominal size 3, millimetres:

- clearance hole ``d1`` nominal = minimum = 3.2, maximum = 3.38
- outside diameter ``d2`` nominal = maximum = 7.0, minimum = 6.64
- thickness ``h`` nominal = 0.5, minimum = 0.45, maximum = 0.55

The solid is the maximum-material envelope, the same choice the M3 nut
makes for its outer size and its bore:

- outside diameter is ``d2`` nominal = ``d2`` max
- thickness is ``h`` max, which is thicker than ``h`` nominal
- bore is ``d1`` nominal = ``d1`` min

``d1`` max, ``d2`` min, ``h`` nominal, and ``h`` min are cited and not
modeled. No chamfer.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# ISO 7089:2000 Table 1, nominal size 3.
# d1 nominal is the minimum. d2 nominal is the maximum.
D1_MIN_MM = 3.2
D1_MAX_MM = 3.38
D2_MIN_MM = 6.64
D2_MAX_MM = 7.0
H_NOM_MM = 0.5
H_MIN_MM = 0.45
H_MAX_MM = 0.55

# Maximum-material envelope.
BORE_DIAMETER_MM = D1_MIN_MM
OUTSIDE_DIAMETER_MM = D2_MAX_MM
THICKNESS_MM = H_MAX_MM


@dataclass(frozen=True, slots=True)
class M3Washer:
    """Annulus from z=0 to z=thickness. Bore is parallel to Z."""

    bore_diameter_mm: float
    outside_diameter_mm: float
    thickness_mm: float


def volume_mm3(spec: M3Washer) -> float:
    """Outer cylinder minus the bore."""
    outer = math.pi * (spec.outside_diameter_mm / 2.0) ** 2 * spec.thickness_mm
    bore = math.pi * (spec.bore_diameter_mm / 2.0) ** 2 * spec.thickness_mm
    return outer - bore


def make_m3_washer() -> M3Washer:
    """The grade A envelope. ISO 7089 fixes the M3 row, so there is no input."""
    return M3Washer(
        bore_diameter_mm=BORE_DIAMETER_MM,
        outside_diameter_mm=OUTSIDE_DIAMETER_MM,
        thickness_mm=THICKNESS_MM,
    )
