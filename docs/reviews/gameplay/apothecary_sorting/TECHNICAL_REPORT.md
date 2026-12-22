# Stage 1 · named apothecary cabinets — 17 December 2026

**Historical isolated review. Playtest and acceptance were pending at this stage.** Tested with Godot `4.7.2.stable.arch_linux.ed1daf0bf`. Paths and results refer to the original layout; see [current asset locations](../../../asset-index.md).

## Diff and design

Eight new files; no production changes. Under `scenes/reviews/gameplay/`: `apothecary_rule.gd` and `.uid` (ShelfRule subclass, exact nonempty StringName equality, expected display name or `?`); `apothecary_sorting.tscn` (playable copy); `apothecary_sorting_end.tscn` (inherits regular end, overrides only replay destination). Also `tests/check_apothecary_sorting.gd` and `.uid` (bounded SceneTree regression), historical status notes and this report. No generic predicate, item, art, physics, input, HUD, production routing or vault changes.

`diff -U0 scenes/main.tscn scenes/reviews/gameplay/apothecary_sorting.tscn` (1, expected differences): +18/−6. Fresh UID at creation, generic potion dependency replaced by script, 12 lines for three independent embedded resources using existing definitions, three rule assignments, `end_scene` to wrapper. No other differences. Godot ResourceUID generated both new scene IDs; test verified reverse lookup after import:

- `uid://b8ou7xlx8da2t` — `res://scenes/main.tscn`
- `uid://c3bfqlq4ilrv` — `res://scenes/reviews/gameplay/apothecary_sorting.tscn`
- `uid://b6th6pouwuwgc` — `res://scenes/reviews/gameplay/apothecary_sorting_end.tscn`

`ApothecaryZone/ShelfPotion1`, `2`, `3` respectively use `data/items/<id>.tres`: `potion_fire` Dragonfire Elixir, `potion_nature` Verdant Tonic, `potion_frost` Winter Draught. Three copies and three slots each. Winter Draught remains vault eligible.

## Reproduction and results

Both test runs included 21 additional sandbox dependency files, including the receiving hall scenes, route and gameplay checks, Meridian bay and pilaster models, and receiving desk assets. These were absent from the original committed baseline. Commands 1–5 ran separately before and after gameplay implementation; command 6 ran after implementation and again after guard/feedback checks were added.

```bash
godot --headless --recovery-mode --editor --path . --import
godot --headless --path . res://tests/smoke.tscn
godot --headless --path . --script res://tests/check_potion_sorting.gd
godot --headless --fixed-fps 60 --path . --script res://tests/check_level_sandbox.gd
godot --headless --fixed-fps 60 --path . --script res://tools/check_sandbox_routes.gd
godot --headless --fixed-fps 60 --path . --script res://tests/check_apothecary_sorting.gd
git diff --check
git status --short --untracked-files=all
```

| Command | Baseline exit / checks | Final exit / checks | Evidence |
|---|---|---|---|
| 1 | 134 then 0 | 0 | Cold import: three `/root` thread `propagate_notification()` errors, signal 11 during reimport, aborted. Identical retry and warm final clean; cold-start issue unresolved. |
| 2 | 0 / 55 | 0 / 55 | `SMOKE PASS`, zero failed both. Both shutdowns: WARNING 68 ObjectDB instances leaked, ERROR 2 resources still in use. Nonverbose output did not identify resource types. |
| 3 | 0 / 3693 | 0 / 3693 | `Potion sorting checks: PASS`, zero failed. Original emits no count; separate counter-only temporary copy measured calls both times. |
| 4 | 1 / 1 failed | 1 / 1 failed | `SANDBOX GAMEPLAY FAIL` inventory and capacity. Separate group probe measured 8 items, 7 containers, 9 slots vs expected 8/6/8. Remaining cases not reached. |
| 5 | 0 / 36 | 0 / 36 | `SANDBOX ROUTES PASS`, zero failed. Final only: Jolt Physics job system exceeded maximum jobs, waiting for availability (`CreateJob:123`). Cause unverified. |
| 6 | — | 0 / 300 | `APOTHECARY SORTING PASS (300 checks, 0 failed)`; no shutdown diagnostics. Earlier version 298/0 before two extra checks. |
| 7–8 | — | 0 each | No tracked diff; eight additions inspected separately. |

Preview count measured by incrementing a counter in a temporary copy of the potion sorting test and printing the total before its final result. The instrumented runner also exited 0.

Verified temporary sandbox copies byte-identical before moving out. Import created 35 unrelated image sidecars and rewrote 30 texture remaps to S3TC. Excluded generated sidecars, reversed only import diff, reimported locally with temporary lossless mode for those 30 to populate original `.ctex` targets, restored original settings byte-for-byte. Editor reimport may regenerate noise. With fixtures removed, `godot --headless --path . --quit-after 10 res://scenes/reviews/gameplay/apothecary_sorting.tscn` exited 0 without diagnostics. Review does not depend on sandbox.

## Coverage and limits

Separate production/review loads; broad production matrix, 12 unchanged rules, catalog and duplicate/invalid cases. Test freezes random stock, disables item audio, stages each loose pickup at cabinet-local (0.8, 1, 0.75), teleports player to local (0, 1.01, 1.55), aims real camera ray within 2.5 m and pushes `interact`. No direct cabinet fills. Wrong middle scores zero, blocks completion with two neighbors, can be moved and corrected; occupied and too-small attempts retain held item. `reload` starts fresh. All nine positions, 9/33 and 3/15, middle removal 8/33 and 2/15, replacement restores same occupants, signs and counts. Direct `Slot.place()` only for other 24 vacancies after fit, rule and unused identity checks, reserving Arcane artifacts for vault. Verified 33/33, 15/15, paused win, timed results, Play Again via button signal, fresh review rules and counters. Production replay and title checked by destination, not mouse navigation.

Owner: read signs on approach, aim with E at adjacent positions, misplace and correct, fill all three, remove and replace middle, check feedback, rapid actions, restart and replay. Headless tests do not judge readability, natural pickup routes, sound, aiming feel or whether mistakes are understandable. No Stage 2 work.
