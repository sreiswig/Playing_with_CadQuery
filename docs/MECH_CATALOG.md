# Mechanical catalog v0.1

Ranked roadmap of parametric FDM+CadQuery parts for this repo. **box**, **cylinder**, **through-hole**, **m3-shcs**, **m3-nut**, **m3-washer**, **counterbore**, **plate**, **boss**, and **heatset-boss** are implemented; later rows are planned builds.

## Rules

- **Stack:** FDM + CadQuery only.
- **Default fastener thread:** M3 per ISO 262 (M3×0.5). Exception: **t-nut-m5** stays M5 (Misumi HNTA5-5 / 2020 T-slot).
- **Hardware owns ranks 1–16** (complexity 1–3). **Mechanisms own ranks 17–25** (complexity 4–5).
- **Envelope only:** model outer geometry and clearances; do not invent ISO dimensions beyond cited envelopes.
- **Cite specs** in notes (ISO / DIN / McMaster / Misumi / Gates as applicable).
- **Packaging** matches existing models (**cat** / **drone** / **sonic**): register in `cq_artifacts/catalog.py` `MODELS`, commit STEP at repo root and STL under `artifacts/<id>/`, refresh `artifacts/manifest.json`.
- **Fetch allowlist:** `https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/` only (see `cq_artifacts/fetch.py`).
- **Build next:** **standoff-m3** (rank 11).

## Ranked list (v0.1)

| # | id | name | cx | params | notes / cites |
|---|----|------|----|--------|---------------|
| 1 | box | box | 1 | L,W,H | CadQuery primitive |
| 2 | cylinder | cylinder | 1 | d,h | Demo stock d=10 mm, h=10 mm (not from a standard) |
| 3 | through-hole | through hole | 1 | d, L, W, t, hole position | ISO 273 medium (M3=3.4 mm). Demo plate 20×20×3 mm is not from a standard |
| 4 | m3-shcs | M3 SHCS | 1 | length ISO 888, 5–30 | ISO 4762 envelope dk max 5.5 / k max 3.0 / s 2.5; M3×0.5 ISO 262; preferred lengths 5, 6, 8, 10, 12, 16, 20, 25, 30; not ISO 4017 |
| 5 | m3-nut | M3 hex nut | 1 | style 1 | ISO 4032 envelope s max 5.5 / m max 2.4; bore da min 3.0; M3×0.5 ISO 262; regular hex of s max (wider than e min 6.01); no chamfer, no thread helix |
| 6 | m3-washer | M3 washer | 1 | series | ISO 7089:2000 Table 1 normal series grade A; envelope d2 max 7.0 / h max 0.55 / d1 min 3.2; no chamfer |
| 7 | counterbore | SHCS counterbore | 2 | L, W, t, hole position, clearance | ISO 4762 dk max 5.5 / k max 3.0 pocket + ISO 273 3.4 mm hole; radial/depth clearance is a CAD/FDM parameter (default 0); DIN 974-1 is machined shop CB only; demo plate 20×20×6 mm is not from a standard |
| 8 | plate | plate | 2 | L,W,t,hole grid | ISO 273:1979 medium (M3=3.4 mm) centred grid. Demo plate 40×40×4 mm, 2×2 at 20 mm pitch, is not from a standard |
| 9 | boss | boss | 2 | d,h,hole | ISO 273:1979 medium (M3=3.4 mm) centred hole. Demo boss 8 mm diameter by 6 mm tall seats an ISO 7089:2000 d2 max 7.0 mm washer. Demo plate 20×20×3 mm and the boss size are not from a standard. Default hole is through |
| 10 | heatset-boss | heat-set boss | 2 | insert series | ruthex RX-M3x5.7 supplier reference (not ISO; not ruthex M3x5x4 VORON, which uses a 4.4 mm hole). M3×0.5 ISO 262 thread not modeled. D1 knurl 4.6 and D2 lead-in 3.9 are not modeled. Install hole d3 4.0, blind depth L+1.0=6.7 (L=5.7), min wall W 1.6 so min OD 7.2. Demo plate 20×20×3 mm and boss height 7.0 mm are not from a standard |
| 11 | standoff-m3 | M3 hex standoff | 3 | length,sex | McMaster hex standoff (NOT DIN 6334) |
| 12 | dowel-pin | dowel pin | 3 | d,L,fit | ISO 2338 |
| 13 | bushing | flange bushing | 3 | ID,OD,L | ISO 4379 |
| 14 | bearing-608 | 608 bearing | 3 | designated | ISO 15 8×22×7 |
| 15 | extrusion-2020 | 2020 T-slot | 3 | L | Misumi HFS5-2020 / 80-20 2020 |
| 16 | t-nut-m5 | M5 drop-in T-nut | 3 | — | Misumi HNTA5-5; stays M5 |
| 17 | hinge-pin | pin hinge | 4 | leaf,pin d | printed leaves + ISO 2338; optional ISO 4379 |
| 18 | latch | latch | 4 | throw,screw | m3-shcs + heatset-boss |
| 19 | pulley-gt2 | GT2 pulley | 4 | teeth,bore | Gates PowerGrip GT2 2 mm; bore 5 mm NEMA-17 or 8 mm 608; M3 set-screw not shaft |
| 20 | spur-gear | spur gear | 4 | z,module,bore | ISO 53 20°, ISO 54 m=1 start |
| 21 | leadscrew-nut-t8 | T8 lead nut | 4 | lead | ISO 2901/2902; default Tr8×8 P2 4-start; Tr8×2 optional |
| 22 | linear-slide | linear slide | 4 | travel | printed dovetail first |
| 23 | four-bar | four-bar | 5 | link lengths | links + ISO 2338 + M3 |
| 24 | enclosure-m3 | M3 enclosure | 5 | L,W,H | box + heat-set + m3-shcs + plate lid |
| 25 | gearbox-2stage | 2-stage gearbox | 5 | ratio,module | two spur-gear + bearing-608 + enclosure |

## Complexity bands

| cx | meaning | ranks |
|----|---------|-------|
| 1–3 | Hardware / stock primitives | 1–16 |
| 4–5 | Mechanisms / assemblies | 17–25 |

## Status

| id | status |
|----|--------|
| box | Implemented (`box.py` / `create_box`) |
| cylinder | Implemented (`cylinder.py` / `create_cylinder`) |
| through-hole | Implemented (`through_hole.py` / `create_through_hole`) |
| m3-shcs | Implemented (`m3_shcs.py` / `create_m3_shcs`) |
| m3-nut | Implemented (`m3_nut.py` / `create_m3_nut`) |
| m3-washer | Implemented (`m3_washer.py` / `create_m3_washer`) |
| counterbore | Implemented (`counterbore.py` / `create_counterbore`) |
| plate | Implemented (`plate.py` / `create_plate`) |
| boss | Implemented (`boss.py` / `create_boss`) |
| heatset-boss | Implemented (`heatset_boss.py` / `create_heatset_boss`) |
| all others | Planned — do not invent ISO dimensions when implementing |

The **headset** shell kit (`headset.py`) is a product model, not a row in the ranked list. Its enclosure fasteners reuse **m3-shcs** and the 3.4 mm **through-hole** diameter. The **bottle rack** (`bottle_rack.py`) is also a product model, not a ranked row. Next ranked part is **standoff-m3**.

See [AGENTS.md](../AGENTS.md) for export/fetch conventions.
