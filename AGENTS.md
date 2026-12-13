# Agent guide — Playing_with_CadQuery

CadQuery playground. Solid models: **cat**, **drone**, **sonic** (figures), **box**,
**cylinder**, **through-hole**, **m3-shcs**, **m3-nut**, **m3-washer**,
**counterbore**, **plate**, **boss**, and **heatset-boss** (mechanical catalog parts), plus a
**headset** shell kit (**headset-earcup**, **headset-headband**, **headset-yoke**,
**headset**), and a **bottle rack** (**bottle-rack-guide**, **bottle-rack-gate**,
**bottle-rack**). Ranked mechanical roadmap:
[`docs/MECH_CATALOG.md`](docs/MECH_CATALOG.md) (v0.1).
Other scripts (`tutorial.py`, `visuals.py`, `workplane_examples.py`) are
learning notes, not export targets.

## Environment

```bash
# Nix + devenv (preferred)
direnv allow   # or: devenv shell
# or: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

`requirements.txt` is just `cadquery`. OpenCascade libs come from `devenv.nix`.

## List artifacts (no CadQuery)

```bash
python -m cq_artifacts list
```

That prints the same document as [`artifacts/manifest.json`](artifacts/manifest.json).

## Fetch a file for another program

**Remote (any agent, no checkout):**

- Manifest: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/manifest.json
- Cat STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/cat.step
- Drone STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/drone.step
- Sonic STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/sonic.step
- Box STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/box.step
- Cylinder STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/cylinder.step
- Through-hole STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/through-hole.step
- M3 SHCS STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/m3-shcs.step
- M3 nut STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/m3-nut.step
- M3 washer STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/m3-washer.step
- Counterbore STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/counterbore.step
- Plate STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/plate.step
- Boss STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/boss.step
- Heat-set boss STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/heatset-boss.step
- Headset earcup STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/headset-earcup.step
- Headset headband STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/headset-headband.step
- Headset yoke STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/headset-yoke.step
- Headset assembly STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/headset.step
- Bottle-rack guide STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/bottle-rack-guide.step
- Bottle-rack gate STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/bottle-rack-gate.step
- Bottle-rack assembly STEP: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/bottle-rack.step
- Cat STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/cat/cat.stl
- Drone STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/drone/drone.stl
- Sonic STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/sonic/sonic.stl
- Box STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/box/box.stl
- Cylinder STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/cylinder/cylinder.stl
- Through-hole STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/through-hole/through-hole.stl
- M3 SHCS STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/m3-shcs/m3-shcs.stl
- M3 nut STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/m3-nut/m3-nut.stl
- M3 washer STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/m3-washer/m3-washer.stl
- Counterbore STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/counterbore/counterbore.stl
- Plate STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/plate/plate.stl
- Boss STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/boss/boss.stl
- Heat-set boss STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/heatset-boss/heatset-boss.stl
- Headset earcup STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/headset-earcup/headset-earcup.stl
- Headset headband STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/headset-headband/headset-headband.stl
- Headset yoke STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/headset-yoke/headset-yoke.stl
- Headset assembly STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/headset/headset.stl
- Bottle-rack guide STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/bottle-rack-guide/bottle-rack-guide.stl
- Bottle-rack gate STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/bottle-rack-gate/bottle-rack-gate.stl
- Bottle-rack assembly STL: https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/main/artifacts/bottle-rack/bottle-rack.stl

Or:

```bash
python -m cq_artifacts url cat step
python -m cq_artifacts url drone stl
python -m cq_artifacts url sonic step
python -m cq_artifacts url box step
python -m cq_artifacts url cylinder step
python -m cq_artifacts url through-hole step
python -m cq_artifacts url m3-shcs stl
python -m cq_artifacts url m3-nut step
python -m cq_artifacts url m3-washer stl
python -m cq_artifacts url counterbore step
python -m cq_artifacts url plate step
python -m cq_artifacts url boss stl
python -m cq_artifacts url heatset-boss step
python -m cq_artifacts url headset step
python -m cq_artifacts url headset-earcup stl
python -m cq_artifacts url bottle-rack step
python -m cq_artifacts url bottle-rack-guide stl
```

STEP and STL are both committed; `export` rebuilds them.

**Fetch into another program's working dir:**

```bash
python -m cq_artifacts fetch cat step -o /tmp/cat.step
python -m cq_artifacts fetch drone stl -o ./meshes/drone.stl
python -m cq_artifacts fetch sonic step -o /tmp/sonic.step
python -m cq_artifacts fetch box step -o /tmp/box.step
python -m cq_artifacts fetch cylinder step -o /tmp/cylinder.step
python -m cq_artifacts fetch through-hole step -o /tmp/through-hole.step
python -m cq_artifacts fetch m3-shcs step -o /tmp/m3-shcs.step
python -m cq_artifacts fetch m3-nut step -o /tmp/m3-nut.step
python -m cq_artifacts fetch m3-washer step -o /tmp/m3-washer.step
python -m cq_artifacts fetch counterbore step -o /tmp/counterbore.step
python -m cq_artifacts fetch plate step -o /tmp/plate.step
python -m cq_artifacts fetch boss step -o /tmp/boss.step
python -m cq_artifacts fetch heatset-boss step -o /tmp/heatset-boss.step
python -m cq_artifacts fetch headset step -o /tmp/headset.step
python -m cq_artifacts fetch bottle-rack step -o /tmp/bottle-rack.step
```

Uses the local file if present, otherwise the raw GitHub URL.
Remote fetch is allowlisted to `https://raw.githubusercontent.com/sreiswig/Playing_with_CadQuery/`
and refuses other hosts, `http`, and path-escape / off-prefix redirects.

**Local:**

```bash
python -m cq_artifacts path cat step
# /.../Playing_with_CadQuery/cat.step
```

Use STEP in FreeCAD / other CAD. Use STL in slicers, Blender, three.js
(convert), game engines.

Units are millimetres.

## Rebuild

```bash
python -m cq_artifacts export          # all models → STEP + STL (+ bottle-rack cut list + manifest)
python -m cq_artifacts export --id cat
python -m cq_artifacts export --id sonic
python -m cq_artifacts export --id box
python -m cq_artifacts export --id cylinder
python -m cq_artifacts export --id through-hole
python -m cq_artifacts export --id m3-shcs
python -m cq_artifacts export --id m3-nut
python -m cq_artifacts export --id m3-washer
python -m cq_artifacts export --id counterbore
python -m cq_artifacts export --id plate
python -m cq_artifacts export --id boss
python -m cq_artifacts export --id heatset-boss
python -m cq_artifacts export --id headset-earcup
python -m cq_artifacts export --id headset
python -m cq_artifacts export --id bottle-rack-guide
python -m cq_artifacts export --id bottle-rack-gate
python -m cq_artifacts export --id bottle-rack
```

Export imports `create_cat` / `create_drone` / `create_sonic` / `create_box` /
`create_cylinder` / `create_through_hole` / `create_m3_shcs` / `create_m3_nut` /
`create_m3_washer` / `create_counterbore` / `create_plate` / `create_boss` /
`create_heatset_boss` /
`create_headset_earcup` / `create_headset_headband` / `create_headset_yoke` /
`create_headset` / `create_bottle_rack_guide` / `create_bottle_rack_gate` /
`create_bottle_rack` and writes:

| id            | STEP (committed)        | STL (committed)                              |
|---------------|-------------------------|----------------------------------------------|
| cat           | `cat.step`              | `artifacts/cat/cat.stl`                      |
| drone         | `drone.step`            | `artifacts/drone/drone.stl`                  |
| sonic         | `sonic.step`            | `artifacts/sonic/sonic.stl`                  |
| box           | `box.step`              | `artifacts/box/box.stl`                      |
| cylinder      | `cylinder.step`         | `artifacts/cylinder/cylinder.stl`            |
| through-hole  | `through-hole.step`     | `artifacts/through-hole/through-hole.stl`    |
| m3-shcs       | `m3-shcs.step`          | `artifacts/m3-shcs/m3-shcs.stl`              |
| m3-nut        | `m3-nut.step`           | `artifacts/m3-nut/m3-nut.stl`                |
| m3-washer     | `m3-washer.step`        | `artifacts/m3-washer/m3-washer.stl`          |
| counterbore   | `counterbore.step`      | `artifacts/counterbore/counterbore.stl`      |
| plate         | `plate.step`            | `artifacts/plate/plate.stl`                  |
| boss          | `boss.step`             | `artifacts/boss/boss.stl`                    |
| heatset-boss  | `heatset-boss.step`     | `artifacts/heatset-boss/heatset-boss.stl`    |
| headset-earcup | `headset-earcup.step` | `artifacts/headset-earcup/headset-earcup.stl` |
| headset-headband | `headset-headband.step` | `artifacts/headset-headband/headset-headband.stl` |
| headset-yoke  | `headset-yoke.step`     | `artifacts/headset-yoke/headset-yoke.stl`     |
| headset       | `headset.step`          | `artifacts/headset/headset.stl`                 |
| bottle-rack-guide | `bottle-rack-guide.step` | `artifacts/bottle-rack-guide/bottle-rack-guide.stl` |
| bottle-rack-gate | `bottle-rack-gate.step` | `artifacts/bottle-rack-gate/bottle-rack-gate.stl` |
| bottle-rack   | `bottle-rack.step`      | `artifacts/bottle-rack/bottle-rack.stl`       |

Exporting `bottle-rack`, `bottle-rack-guide`, or `bottle-rack-gate`, including `python -m cq_artifacts export` with no `--id`, also refreshes the bottle-rack cut list from the same default parameters (`write_cut_list` in `cq_artifacts.bottle_rack_dims`). That writes `artifacts/bottle-rack/cut-list.json` and `cut-list.csv`.

Export then refreshes `artifacts/manifest.json`.

Do not add a server or auth. This repo is files + a CLI.

## Adding a model

1. Put a `create_<id>()` in a module that returns a CadQuery solid.
2. Register it in `cq_artifacts/catalog.py` `MODELS`.
3. Run `python -m cq_artifacts export --id <id>`.
4. Commit STEP if it is small. Skip huge binaries.
5. For mechanical parts, follow the ranked list in [`docs/MECH_CATALOG.md`](docs/MECH_CATALOG.md).
   Reuse `create_m3_shcs` and the 3.4 mm clearance diameter instead of defining new screw or hole sizes.
   A heat-set boss uses the cited insert installation hole (ruthex RX-M3x5.7 is 4.0 mm), not that clearance.

## Out of scope

- glTF/GLB (CadQuery/OCP here has no cheap exporter)
- Tutorial/visual scripts
- Paid GitHub Actions
