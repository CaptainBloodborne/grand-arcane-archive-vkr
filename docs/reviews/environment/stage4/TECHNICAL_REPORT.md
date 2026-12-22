# Meridian Nexus — Stage 4 Grand Hall integration technical report

**Date:** 2026-12-13<br>
**Scope:** Isolated spatial integration of the approved Stage 3.1 Meridian Nexus into the Grand Hall: temporary display removal, relocation of the production `StoneStair` to the north side, reconstruction of the hall floor opening and crypt walls, and a new basement landing connection.<br>
**Status:** **IMPLEMENTED and technically VERIFIED in an isolated review scene.** Human visual acceptance is **PENDING**. Production promotion is **NOT AUTHORIZED**.

The approved Stage 3.1 GLB, its material overrides and its central placement are unchanged. Production `main.tscn`, `level_sandbox.tscn`, gameplay, global lighting, the environment and the approved Blender sources were not modified. All work is uncommitted.

## 1. Frozen baseline

The Stage 4 checker re-verifies the Stage 3 package before testing the hall changes:

- GLB SHA-256 `d71f819891f8cd5f89be68742ee30a083a8ac0f18a1b05f1477de10617e1f7a0`, byte-identical to the Stage 3 baseline manifest.
- 41 meshes, 90,816 triangles, 43 rendered surfaces and seven explicit materials.
- Monument visual envelope `3.500031 × 5.040 × 3.500031 m`, at `(0, 0, 0)` with identity rotation and scale.
- The GLB contains no physics bodies, cameras or lights; the single simplified `PedestalCollision` profile is preserved.
- The 7.0 m floor medallion remains in place.

No replacement display was introduced. Both temporary Stage 3 display groups/pedestals and their `P`-toggle proxies are absent from this scene; the receiving desk is removed before startup.

## 2. Deliverables

| Deliverable | Path |
| --- | --- |
| Isolated Stage 4 review scene | `scenes/previews/meridian_nexus_stage4_review.tscn` |
| Hall-integration host and clean-presentation switch | `scripts/meridian_nexus_stage4_review.gd` |
| Stage 4 structural, clearance, route and interaction checker | `tools/check_meridian_nexus_stage4.gd` |
| Windowed review capture tool | `tools/capture_meridian_nexus_stage4.gd` |
| Measured layout exporter | `tools/export_meridian_nexus_stage4_layout.gd` |
| Layout manifest, capture metadata and hashes | `review/stage4/layout_manifest.json` |
| Final review renders | `review/stage4/renders/` |
| Checker, capture and regression logs | `review/stage4/logs/` |
| This report | `review/stage4/TECHNICAL_REPORT.md` |
| Review entry point and acceptance checklist | `review/stage4/README.md` |

## 3. Implemented layout

### 3.1 Preserved hall

The sandbox hall remains 28 × 26 m with floor top at `Y = 0`, ceiling soffit at `Y = 9.5`, gallery deck top at `Y = 3.125` and deck underside at `Y = 2.875`. The deck occupies `Z = -13.0…-7.5`. The north wall inner face is at `Z = -13.0`.

The `WoodStair` is preserved at `(9, 0, -3.5)` with its ramp collision and 3.0 m visible flight. The checker walks it up to the gallery and back down. The stone stair does not intersect it.

### 3.2 Relocated `StoneStair`

The production `staircase_stone.tscn` assembly was moved, not rebuilt:

| Property | Measured |
| --- | --- |
| Root | `(0, 0, -9.65)`, identity rotation |
| Shaft centre | `Z = -11.25` |
| Nominal floor opening | `3.4 × 3.15 m`, `X -1.7…1.7`, `Z -13.0…-9.85` |
| Visible steps | `3.0 m` wide × `3.05 m` run, descending north |
| Shaft walls | `X = ±1.6`, length `3.2 m` |
| Visible assembly AABB | `(-1.85, -3.0, -12.962)…(1.85, 2.625, -9.39)` |
| Steps AABB | `(-1.5, -2.99, -12.825)…(1.5, -0.01, -9.775)` |

The gallery underside is only 2.875 m above the hall floor, so the original arch was lowered:

- arch posts at `Y = 1.2`;
- lintel at `Y = 2.4`, lintel top at `Y = 2.625`;
- exactly **0.25 m** clearance to the gallery underside;
- invisible post and lintel guards lowered with the visuals;
- `SEALED RELIQUARY` sign retained, visual top `Y = 2.798`, below the deck.

The north parapet, its cap and the `NorthRimGuard` were removed/disabled because the stair now exits into the landing rather than the old floor edge. The east and west shaft walls, parapets and caps remain.

### 3.3 Rebuilt hall floor

The original `NorthFloor` is hidden with collision disabled. The floor is rebuilt from three deterministic `CSGBox3D` slabs plus a patch over the former stair slot:

| Slab | AABB |
| --- | --- |
| `NorthFloorWest` | `X -14…-1.7`, `Y -0.2…0`, `Z -13.0…0.8` |
| `NorthFloorEast` | `X 1.7…14`, `Y -0.2…0`, `Z -13.0…0.8` |
| `NorthFloorSouth` | `X -1.7…1.7`, `Y -0.2…0`, `Z -9.85…0.8` |
| `OldStairPatch` | `X 4.188…7.590`, `Y -0.2…0`, `Z 0.8…4.0` |

All four carry collision. Downward rays inside the stair opening hit `StoneStair` at the expected descending heights; rays on the surrounding hall floor hit the replacement slabs at `Y = 0`.

### 3.4 Crypt shell

The original crypt `WestWall` and `BackWall` are hidden with collision disabled and replaced by:

| Replacement | AABB |
| --- | --- |
| `WestWallSouth` | `X -1.3…-1.1`, `Y -3.2…-0.2`, `Z -9.65…0.8` |
| `WestWallReturn` | `X -1.6…-1.1`, `Y -3.2…-0.2`, `Z -9.75…-9.55` |
| `BackWallEast` | `X 3.3…13.1`, `Y -3.2…-0.2`, `Z -11.4…-11.2` |
| `BackWallHeader` | `X 1.7…3.3`, `Y -0.6…-0.2`, `Z -11.4…-11.2` |

This produces a **1.6 m wide, 2.4 m high** doorway from the crypt to the landing at `X 1.7…3.3`. The stair's west shaft wall at `X = -1.6` becomes the local crypt boundary north of `Z = -9.65`. The old crypt entry at `Z = 0.8…1.0` is physically sealed across the former doorway.

### 3.5 Basement landing

The L-shaped landing turns east around the bottom of the stair:

| Part | AABB |
| --- | --- |
| Floor | `X -1.7…3.5`, `Y -3.2…-3.0`, `Z -14.5…-11.2` |
| North wall | `X -1.7…3.5`, `Y -3.2…-0.2`, `Z -14.6…-14.4` |
| West wall | `X -1.7…-1.5`, `Y -3.2…-0.2`, `Z -14.5…-12.85` |
| East wall | `X 3.3…3.5`, `Y -3.2…-0.2`, `Z -14.5…-11.4` |
| Canopy | `X -1.7…3.5`, `Y -0.2…0`, `Z -14.5…-13.0` |

The landing floor is 5.2 × 3.3 m and flush with the crypt floor at `Y = -3.0`. The east wall keeps 2.338 m clear of the `Vault` station. The landing extends 1.5 m north of the hall footprint below ground; this exterior condition remains unresolved and is called out in §8.

### 3.6 Local review lighting

Two local warm lights were added solely to keep the new basement route readable. Global `HallLight` and the `WorldEnvironment` are untouched.

| Light | Position | Colour | Energy | Range |
| --- | --- | --- | --- | --- |
| `StairFillLight` | `(0, -0.45, -11.4)` | `(1.0, 0.85, 0.66)` | 1.4 | 3.8 m |
| `LandingLight` | `(1.1, -1.15, -13.05)` | `(1.0, 0.78, 0.52)` | 2.2 | 5.5 m |

These are review lights, not a final lighting design.

### 3.7 Clean presentation

`set_clean_presentation(true)` hides the gameplay HUD, the review placard, scattered stock and all `Label3D` nodes under `Hall/Stations`. The stair's `SEALED RELIQUARY` sign is authored on the stair and remains visible. The checker verifies both the hide and the restore path.

Plan captures additionally hide the landing canopy and crypt doorway header, and hide the gallery `TomeShelf`/`StaffExhibit` and the Vault's emissive ring and light so the cutaway is readable. These are capture-only hides; the geometry and lighting exist in the scene and in perspective captures.

## 4. Validation

### 4.1 Stage 4 checker

Command:

```bash
godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage4.gd
```

Result: **PASS**, exit `0`, `MERIDIAN NEXUS STAGE 4 PASS (102 checks, 0 failed)`. Log: `review/stage4/logs/check_stage4.log`.

The 102 checks cover:

- frozen GLB hash, hierarchy, triangle/surface/material counts and envelope;
- absence of temporary displays/review pillars, desk removal, preserved medallion;
- hall dimensions, gallery levels and preserved `WoodStair`;
- hidden original floor and crypt walls, all replacement collision;
- floor opening rays reaching the stair rather than residual floor;
- old stair-slot patch and old crypt-entry seal;
- crypt west-wall jog, back-wall doorway/header and 1.6 m clear opening;
- landing floor/walls/canopy, flush elevation and east-wall clearance;
- stair root, visible width/run, shaft walls, arch height and 0.25 m gallery clearance;
- hidden north parapet/cap, disabled north guard and aligned arch guards;
- sign text/height and clean-presentation hide/restore;
- ramp collision width, stair-to-gallery and stair-to-monument clearance;
- stair-to-`WoodStair` non-intersection;
- actual player routes: hall approach, descent, east turn, crypt doorway, return, ascent;
- 360° monument loop and close lateral passes;
- `WoodStair` ascent/descent;
- interaction isolation (no item/slot interaction from the monument);
- both local review lights.

Measured route results:

| Route | Result |
| --- | --- |
| Hall approach to stair | arrived at `(0, 1.001, -8.533)`, on floor |
| Descent to landing | arrived at `(0, -1.999, -13.225)` |
| East turn | reached `(2.617, -1.999, -13.315)` |
| Through doorway into crypt | reached `(2.664, -1.999, -8.601)` |
| Return and line-up | passed |
| Ascent to hall | reached `(0.005, 1.001, -8.701)` |
| 360° loop at 2.8 m | all four quadrants true |
| Lateral passes at ±2.6 m | both clear |
| `WoodStair` gallery route | up to `Y = 4.126`, down again |

Other measured clearances: stair portal to monument envelope **7.64 m**; landing east wall to Vault **2.338 m**.

### 4.2 Captures and layout export

```bash
godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage4.gd
godot --headless --fixed-fps 60 --path . --script res://tools/export_meridian_nexus_stage4_layout.gd
```

Results: **PASS**, exit `0`, 12 renders and `STAGE 4 CAPTURES PASS`; layout export exit `0`, 20,074-byte manifest. Logs: `logs/capture_stage4.log`; `layout_manifest.json`.

### 4.3 Regression evidence

| Check | Command | Result | Notes |
| --- | --- | --- | --- |
| MVP smoke | `godot --headless --path . res://tests/smoke.tscn` | **PASS**, exit `0`, `SMOKE PASS` | Pre-existing shutdown diagnostics: 68 leaked ObjectDB instances, 2 resources in use |
| Sandbox routes | `godot --headless --fixed-fps 60 --path . --script res://tools/check_sandbox_routes.gd` | **PASS**, exit `0`, `SANDBOX ROUTES PASS` | Route and headroom checks pass |
| Stage 3 structural checker | `godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage3.gd` | **PASS**, exit `0`, 86/86 | Approved Stage 3 package unchanged |
| Sandbox gameplay capacity | `godot --headless --fixed-fps 60 --path . --script res://tests/check_level_sandbox.gd` | **FAIL**, exit `1` | Pre-existing and unchanged: 7 shelves / 9 slots / 8 items against expected 6 shelves / 8 slots |
| Whitespace | `git diff --check` | **PASS**, exit `0` | Covers tracked modifications only; Stage 4 files are untracked |

The sandbox gameplay failure is not caused by Stage 4: the Stage 4 scene adds zero sorting shelves, slots or items. Shutdown diagnostics match the recorded baseline.

## 5. Capture set

All renders are in `review/stage4/renders/`; camera positions and SHA-256 hashes are in `layout_manifest.json`.

| File | View | Resolution |
| --- | --- | --- |
| `01_entrance.png` | Main entrance at 10 m, toward the monument | 1920 × 1080 |
| `02_front_5m.png` | Front-facing monument at 5 m | 1920 × 1080 |
| `03_west_lateral.png` | West lateral viewpoint at 7 m | 1920 × 1080 |
| `04_east_lateral.png` | East lateral viewpoint at 7 m | 1920 × 1080 |
| `05_gallery.png` | Gallery-level view down the hall axis | 1920 × 1080 |
| `06_stair_approach.png` | Relocated stair from the hall axis | 1920 × 1080 |
| `07_stair_oblique.png` | Oblique stair/portal view from the east | 1920 × 1080 |
| `08_landing.png` | Landing at the stair bottom, looking back up the flight | 1920 × 1080 |
| `09_crypt_doorway.png` | Crypt side of the new doorway toward the landing | 1920 × 1080 |
| `10_plan_hall.png` | Hall plan with roof, gallery deck/rails and gallery stations cut away | 1200 × 1200 |
| `11_plan_basement.png` | Basement plan with hall above and cutaway hidden | 1200 × 1200 |
| `12_plan_stair_detail.png` | Stair/landing detail plan | 1200 × 1200 |

## 6. Visual observations

These are observations from the saved renders, not human acceptance:

1. **Central hierarchy:** from the entrance, the 5 m front view, both laterals and the gallery, the Nexus is the uncontested central landmark. No display plinth competes with it, and the medallion remains the floor focus.
2. **Stair integration:** the relocated stair sits in the north floor bay with its arch below the gallery. `06` and `07` show the portal, shaft, sign and keystone; the arch no longer collides with the gallery post/beam. The existing north wall closes the view above the flight, so from the hall the descent reads as a stairwell rather than an open ramp.
3. **Steep flight:** the 45° blockout flight is heavily foreshortened from the hall; the treads read as a stone face. The flight is legible from the landing (`08`) and in plan (`12`).
4. **Landing:** `08` shows the bottom of the flight, the landing floor and the stair's east shaft wall; the east turn is shown in the plans `11`/`12`, and `09` approaches the doorway from the crypt side.
5. **Doorway:** `09` is a narrow through-door view; the 1.6 × 2.4 m opening and landing floor are visible, while the jambs dominate the frame. A small grey patch near the threshold may be a light/shadow transition; it was not confirmed as a geometry defect.
6. **Plans:** `10` confirms the 3.4 m north opening, patched old slot and clear 360° floor ring; `11` and `12` confirm the L-shaped landing, east turn and crypt doorway. Gameplay labels were removed from the renders; the only text retained is the stair's own sign.
7. **Intentional stair detail:** the cyan square above the arch is `RuneKeystone` (`rune_glow_cyan`, emission 4.0) from the production stair scene. It is part of the stair, not a Stage 4 review marker.

The orange/green pools in the plans are point-light footprints, not additional meshes. The `HallLight`, environment and architectural materials are unchanged.

## 7. Human acceptance checkpoint

Review the Stage 4 scene and the 12 renders, then decide:

- Is the Nexus the uncontested central landmark from all required viewpoints?
- Is the relocated stair, its lowered arch and the north floor opening acceptable?
- Does the L-shaped landing read and function as a natural basement connection?
- Is the crypt doorway and west-wall jog acceptable?
- Are the two local review lights acceptable as review lighting, with final lighting deferred?
- Should Stage 4 proceed to production integration, or should the layout be revised first?

**Production promotion is not part of this checkpoint.** `main.tscn`, `level_sandbox.tscn`, production `StoneStair`, sorting gameplay and global lighting remain unchanged until a separate authorization.

## 8. Unresolved issues and limits

1. **Human visual acceptance is pending.** No owner approval of Stage 4 exists.
2. **Production promotion is not authorized.** The production hall retains the original stair and crypt layout.
3. **Stair pitch:** the 45° flight is a blockout characteristic. From the hall the treads are foreshortened and read as a stone face. Reducing the pitch or rebuilding the steps is a separate geometry task.
4. **Landing exterior:** the landing extends 1.5 m north of the hall footprint below ground. Its exterior treatment, waterproofing and structural relationship to the hall shell are unresolved.
5. **Review lighting:** `StairFillLight` and `LandingLight` are local review lights; final basement lighting, shadowing and material response are pending.
6. **Plan cutaways:** the landing canopy, doorway header, gallery stations and Vault ring/light are hidden in plan captures only. The perspective renders show the real scene.
7. **Doorway threshold patch:** the small grey area at the bottom-left of `09_crypt_doorway.png` may be a light/shadow transition or a floor-material seam. It was not reproduced or eliminated in this pass; check it in the editor.
8. **Inherited Stage 3 items:** the 0.410 m bearing-to-globe gap and the dark Meridian-teal response under hall lighting were outside Stage 4 scope and remain open from Stage 3.
9. **Hall/stations:** the surrounding hall and sorting stations are existing blockout architecture; Stage 4 does not redesign them.
10. **Evidence limits:** headless checks establish geometry, collision and route behavior, not visual quality. The renders were inspected as images; no human playtest was recorded. No target-hardware certification was performed.
11. **Git scope:** Stage 4 files are still untracked; `git diff --check` validates the tracked modifications only.
12. **Stair/north-wall relationship:** the shaft ends at the existing hall north wall, which closes the view above the descending flight from the hall. The player passes under it at basement level, so the connection is functional, but the view reads as a stairwell rather than an open reveal. A different wall treatment or opening is a separate architectural change.
