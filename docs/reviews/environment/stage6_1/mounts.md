# Meridian Nexus 6.1 — static mount contacts

[Measurements](mounts.json) compare decoded Stage 6 and 6.1 GLBs, not proxies. Reproduce from repository root: `blender -b --factory-startup --python-exit-code 1 -P tools/blender/export_meridian_nexus_stage6_1.py`. Blender 5.3.1, frozen Stage 5 Revision 1 loaded in memory only. [Export inventory](export.json).

## Diagnosis

`build_meridian_nexus_stage5.py:1681` constructs the arm terminal with a globe-relative axial offset. The collar in `build_claw_setting` uses the same offset **relative to the orb**. World Blender Y should include the signed shell centre (±0.260365 m Fire/Frost, ±0.629050 m Nature/Arcane). The old shafts ran back through Prime. Fire and Frost crossed the setting near the root by accident; their shoes crossed the setting, shoes and arms crossed glass, and arms cut graduations. Nature and Arcane missed their settings by 324.925–326.958 mm. Separately, all four shoe backs at |Y| = 43 mm missed the 42.8 mm band face by 0.1995–0.1998 mm. Neither problem requires moving a pivot or orb.

## Correction

Extend plate backs 1 mm into the seating direction (about 0.8 mm engagement). Rotate and resize existing tapered arms to meet the inward collar centreline, 105 mm off the shell axis and 195 mm toward Prime from each shell centre. Nature/Arcane retain shaft and cuff widths with a smaller terminal to clear glass. Fire/Frost have only 27.565 mm between band and glass: use shallow shoes and low-profile cuffs, start shaft at |Y| = 58 mm and run across to the rim. Arm object origins remain at 73 mm; local geometry changes, not transforms. Existing claw hub seats in glass; contact is for the setting as a whole, not a claim that all four decorative fingertips touch.

## Triangle pairs crossing at each interface (before / after)

| Element | Prime–shoe | Shoe–arm | Arm–setting | Setting–shell | Other crossing object pairs |
|---|---:|---:|---:|---:|---:|
| Fire | 0 / 46 | 340 / 51 | 467 / 558 | 147 / 147 | 5 / 0 |
| Frost | 0 / 46 | 343 / 46 | 464 / 538 | 147 / 147 | 5 / 0 |
| Nature | 0 / 45 | 293 / 114 | 0 / 156 | 148 / 148 | 1 / 0 |
| Arcane | 0 / 45 | 295 / 117 | 0 / 227 | 147 / 147 | 1 / 0 |

BVH tests use indexed world triangles against all 86 meshes for each shoe, arm, setting and shell, excluding self and allowing only adjacent chain contacts. Counts indicate surface crossings, not penetration depth, solidity or load capacity. For separated pairs, projection separation bounds the gap below; nearest vertex to opposing triangle bounds it above. Witness coordinates are vertex then face point, either direction. Core max vertex radius stays inside minimum centre-to-shell face distance by at least 29.54 mm. Tests cover static pose only, not motion, general containment or visual acceptance.

All 97 names, parents and local/world transforms match exactly (row matrices, glTF Y-up metres; Blender `(x,y,z)` becomes `(x,z,-y)`). Only four shoes and four arms changed exported world vertex lists. Remaining 78 meshes unchanged in position, including shells, cores, settings, rings, globe and supports. Stage 6 object inventory, origins, material keys, used slots and triangle counts match. No Godot import or runtime assessment in this check.
