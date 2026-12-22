# Grand Hall sync · Stage 1.1 · 17 December 2026

**Historical isolated implementation and automated verification only.** Paths refer to the original layout; see [current asset locations](../../../asset-index.md).

## Gameplay baseline

- The Grand Hall baseline included the cabinet and hall updates. Synchronization transferred only the earlier review's UID, rule declarations, three assignments and end destination, preserving the new hall layout.
- **Production rule difference.** `docs/production_status.md`, `review/grand_hall/README.md`, actual main and `tests/check_grand_hall.gd` already require named category + element rules, not “Potion”. Production accepts 3 of 9 pairs, not 9 of 9. No generic assertion exists in this Hall test. Preserved it untouched. Focused test verifies actual production matrix plus all three recipes against generic `rule_potion.tres`. A renamed-ID clone with identical metadata passes production but fails review. Broader category-only production behavior would require a separate design change. No production edit.

## Provenance and reproduction

SHA-256 manifests here use paths relative to their source roots. Compare with `sha256sum -c <absolute-manifest-path>` from respective root.

- `deps.sha256`: 176 Hall paths traversed from main, title, end and four wall scenes via literal scene/resource/load references plus sidecars; matched main working files. Includes `scenes/architecture/{archive_banner,archive_shelf_insert,wall_bay,wall_pilaster}.tscn`, `assets/models/architecture/{meridian_bay,meridian_pilaster,review/meridian_bookshelf}.glb` and imports. All ten committed. Cabinet GLB, LiberationSerif-Bold.ttf and imports, final compact Nexus, three Meridian gallery cases present. Engine loads/tests supplement static walk; not a general dynamic dependency scanner.
- `overlay.sha256`: eight byte-identical inputs required solely for the historical compact Nexus regression. Stage 6 and Stage 4 parent scripts with UIDs, comparison preview, prior Nexus scene and GLB/import. Not needed by playable copy. Fresh committed checkout alone **does not pass** compact comparison. To reproduce overlay in another fresh checkout, copy only manifest paths preserving directories before import. No source addons or caches copied.
- `stage.sha256`: original Stage 1 inputs including comparison-only scene and report. Copied rule script and UID, end wrapper and test with UID. Test adapted; original hash in manifest is source hash. Reused embedded recipe declarations. Unchanged end wrapper inherits production End; review path unchanged. Manifests record the original paths. Stage 1 inputs, Hall dependencies and overlay hashes were unchanged before and after testing. Effective baseline consisted of committed files plus the overlay.

## Review diff

`diff -U0 scenes/main.tscn scenes/reviews/gameplay/apothecary_sorting.tscn` exit 1 as expected (+18/−8). Fresh Godot UID before first import, three external composite dependencies replaced with one script and three embedded resources, three assignments, isolated end path. No other differences, including existing editor Sign overrides, transforms, lighting, stock, HUD and navigation. UID reverse lookups passed for main `uid://b8ou7xlx8da2t`, review `uid://cpwe5inv480b2`, wrapper `uid://b6th6pouwuwgc`. Script sidecars preserved.

`ApothecaryZone/ShelfPotion1` through `3`: `data/items/potion_fire.tres` Dragonfire Elixir, `potion_nature.tres` Verdant Tonic, `potion_frost.tres` Winter Draught. Rule uses nonempty exact IDs and definition display name; no display override. All three captions per cabinet, completion ink, SMALL decks at local (0, 0.64/0.96/1.28, 0.08) and 45 passive markers checked. No vault change.

## Commands and observed results

Godot `4.7.2.stable.arch_linux.ed1daf0bf`. Regression harness used separate temporary XDG data/cache/config directories and `timeout 180` per command. No timeouts. First eight repeated before and after gameplay; focused test after final block.

```bash
godot --headless --path . --import
godot --headless --path . res://tests/smoke.tscn
godot --headless --path . --fixed-fps 60 --script tests/check_grand_hall.gd
godot --headless --path . --fixed-fps 60 --script tools/check_expanded_layout.gd
godot --headless --path . --fixed-fps 60 --script tools/check_stair_routes.gd
godot --headless --path . --fixed-fps 60 --script tests/check_apothecary.gd
godot --headless --path . --fixed-fps 60 --script tests/check_potion_sorting.gd
godot --headless --path . --fixed-fps 60 --script tools/check_meridian_nexus_stage6_1.gd -- --compact
godot --headless --path . --fixed-fps 60 --script tests/check_apothecary_sorting.gd
git diff --check
git status --short --branch --untracked-files=all
```

Preflight on committed base: cold import exited 0 with unrecognized Title UID `uid://d30yuj3pmxsjj`; later imports clean and actual Title transitions passed. Nexus exited 1 before assertions (missing `check_meridian_nexus_stage6.gd` superclass). Other preflight tests passed; Grand Hall warned Jolt job limit, stairs reported 64/2 at shutdown. Repeated entire baseline with overlay before transferring gameplay.

| Check | Effective baseline exit / checks | Final exit / checks | Shutdown ObjectDB / resources baseline vs final |
|---|---|---|---|
| Import | 0 / — | 0 / — | clean both |
| SMOKE PASS | 0 / 55 | 0 / 55 | 68/2 vs 68/2 |
| GRAND HALL | 0 / 327 | 0 / 327 | 68/2 vs 68/2 |
| LAYOUT_CHECK | 0 / 3798 | 0 / 3798 | 34/2 vs 36/2 |
| STAIR_CHECK | 0 / 6 | 0 / 6 | clean vs 66/2 |
| APOTHECARY PASS | 0 / 480 | 0 / 480 | 72/2 vs 72/2 |
| Potion sorting checks: PASS | 0 / 3693 | 0 / 3693 | clean both |
| STAGE6.1 PASS | 0 / 67 | 0 / 67 | 6/2 vs 6/2 |
| APOTHECARY SORTING PASS | — | 0 / 508 | clean |

Zero failed assertions on effective and final runs. Counts via emitted totals, smoke `ok` and stair `pass=true` lines. Potion preview emits no total; separate temporary copy incremented counter in `check()` before/after, both 3693 (old temporary helper absent, recreated from current source). Nonzero shutdown columns mean ObjectDB leak warning and resources-in-use error; layout and stairs increased vs effective baseline, stairs also affected before overlay. Cause not established. No effective/final script errors, missing references or UID conflicts.

Import-generated timestamp and 30 texture remaps reversed only against captured import patch. Rebuilt original `.ctex` targets with temporary lossless import (`godot --headless --recovery-mode --editor --path . --import`, exit 0), restored settings, moved 35 generated PNG sidecars outside project. Full tracked baseline and overlay hashes passed before status edit. Reimport may regenerate noise. Focused test passed 454 before and after cleanup, then 508 after extending retrieval/replacement to every slot. Absolute launch with `--headless --quit-after 10` exited 0. Git checks exit 0; status document only tracked change; additions: 8 overlay inputs, 4 review files, test and UID, report and 3 manifests. No staging.

## Limits and owner decision

Focused test freezes loose stock, disables land audio, stages one body at cabinet-local (0.8, 1, 0.75), moves player to (0, 1, 1.85), checks grounded ray within 2.5 m, sends press/release. All nine potion positions use real interactions, middle first, including snap, retrieval and replacement. Wrong bottle remains uncredited with correct neighbors; occupied and undersized refusal retain held item. Reload, 9/33 and 3/15, middle removal 8/33 and 2/15, restoration and feedback checked. Only other 24 slots directly filled after vacancy, fit, rule and unused identity checks, reserving Arcane artifacts. Verified 33/33, 15/15, pause, results, replay and reset. Emitted button signals; reopened wrapper directly for alternate Title action. Unchanged Grand Hall suite separately exercises normal startup, replay, Title and routes.

Owner: walk from spawn to cabinets, gallery and crypt. Pick from pile, inspect plaque readability and clipping, deliberately misplace and correct, remove middle, try rapid actions, check feedback, restart and replay. Headless evidence cannot establish visual quality, sound or usability. Lighting and readability remain open. No promotion or publication authorized.
