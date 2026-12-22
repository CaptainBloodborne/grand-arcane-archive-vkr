# Stage 1.3 · Neutral placement preview · 19 December 2026

**Owner approved Stage 1.3 and authorized merge on 20 December 2026.** The integrated comparison is `res://staging/gameplay/preview/fire_apothecary_preview.tscn` on `main`; production controls remain unchanged. Original review paths and evidence follow.

Tested with Godot `4.8.stable.arch_linux.6b1d9928d`. Preserved comparison scenes can be launched from project root:

```bash
godot --path . res://staging/gameplay/fire/fire_apothecary.tscn
godot --path . res://staging/gameplay/preview/fire_apothecary_preview.tscn
```

## Provenance and diff

The original Fire Apothecary scene, four scripts including the exact-ID rule, test and five script sidecars were inherited unchanged. [Eleven inherited SHA-256 hashes](inherited.sha256) were verified before and after testing. The original scene launch was tested using identical content. Neither the compact Nexus comparison nor the Stage 1.1 suite was required here.

New files:

- `scenes/reviews/gameplay/fire_apothecary_preview.tscn`: `diff -U0` against reproduced trial shows exactly two changed lines: scene UID `uid://bce67sbdlrgpl` replaced by fresh `uid://blfctt4ecbc7u` before first import, and player script dependency changed. Both reverse UID lookups passed. Same original root script reloads current scene.
- `scenes/reviews/gameplay/placement_preview.gd` and `.uid` (`uid://dvehd8ipi3coe`): extends Fire player. Overrides slot presentation and hides before delegating placement/drop, retaining occupied-body guard. Uses existing ray every physics tick, empty slot and `Slot.accepts` only. No recipe query. One top-level visual with one emblem child, owned by player, reuses held meshes read-only. No extra physics, groups, sound or light. Shared preview-only unshaded pale material (RGB .92/.97/1, alpha .35), backface culling, depth test and depth writes, shadows off. Held bottle stays visible. The adapter assumes FireBottle's current one visible body and single emblem child. Its settled center is half-height up in slot space; mesh position offsets it back to deck. Copy child transform, never held or animated scale. Revisit if bottle hierarchy or snap changes.
- `tests/check_placement_preview.gd` and `.uid` (`uid://dq1heex3nf0kq`): reuses runner helpers, overrides scenario and interaction assertions. This report, manifest, `views/.gdignore` and eight captures. Only tracked edit: review status in `docs/production_status.md`.

## Captures

[Original rectangle](views/rectangle.png) · [Ember on Ember](views/matching.png) · [Ember on Live Lava](views/mismatching.png) · [Before](views/before.png) / [after wrong placement](views/after.png) · [Lower corner](views/corner.png) · [Last gap](views/gap.png) / [restored](views/restored.png)

Actual 1600×900 Forward+ player viewport, Radeon RX 9070 XT. Same standing coordinates, camera aimed at respective slot centers. Original gray box replaced by pale bottle; wood remains visible through body. Narrow neck and cap remain distinct; front relief and lip can appear brighter where surfaces overlap. No whole second opaque bottle or obvious doubled outline in inspected views. Shelf edges retain depth occlusion. Green crosshair stays over target; normal pickup highlight brightens placed bottle. No offset visible in stills; placement retains original 85% to full settle, so motion is not pixel-identical. Judge fine aiming, clarity and final-gap feel in play, not from stills alone.

## Reproduction

Run from comparison root. First seven commands run separately before implementation and after final import with 180 s limit each; local XDG data/config/cache under ignored `references/`. Focused runner has 90 s simulation watchdog and bounded scene waits. No timeouts.

```bash
godot --headless --path . --import
godot --headless --path . res://tests/smoke.tscn
godot --headless --path . --fixed-fps 60 --script tests/check_grand_hall.gd
godot --headless --path . --fixed-fps 60 --script tests/check_apothecary.gd
godot --headless --path . --fixed-fps 60 --script tests/check_fire_apothecary.gd
godot --headless --path . --fixed-fps 60 --script tools/check_expanded_layout.gd
godot --headless --path . --fixed-fps 60 --script tools/check_stair_routes.gd
godot --headless --path . --fixed-fps 60 --script tests/check_placement_preview.gd
godot --headless --path . --quit-after 30 res://scenes/reviews/gameplay/fire_apothecary_preview.tscn
godot --headless --path . --quit-after 30 res://scenes/reviews/gameplay/fire_apothecary.tscn
godot --path . --windowed --resolution 1600x900 --fixed-fps 60 --script tests/check_placement_preview.gd -- --shots
git diff --check
git status --short --branch --untracked-files=all
```

| Marker | Baseline exit / checks | Final exit / checks | Shutdown ObjectDB / resources, baseline vs final |
|---|---|---|---|
| Import | 0 / — | 0 / — | clean, no UID conflict |
| SMOKE PASS | 0 / 55 | 0 / 55 | 68/2 both |
| GRAND HALL | 0 / 327 | 0 / 327 | 68/2 both |
| APOTHECARY PASS | 0 / 480 | 0 / 480 | 70/2 vs 68/2 |
| FIRE APOTHECARY PASS | 0 / 514 | 0 / 514 | clean both |
| LAYOUT_CHECK | 0 / 3798 | 0 / 3798 | 66/2 both |
| STAIR_CHECK | 0 / 6 | 0 / 6 | 66/2 both |
| PLACEMENT PREVIEW PASS | — | 0 / 493 | clean |
| Direct launches | — | 0 each | clean |
| Rendered PLACEMENT PREVIEW PASS | — | 0 / 501 | eight additional image saves, RADV non-conformance warning |
| Git checks | — | 0 each | tracked status note only; untracked additions inspected separately |

Zero failed assertions on reported runs. Smoke/stairs counted from successful lines. Nonzero shutdown entries indicate existing leak warnings and resources-in-use errors. One intermediate stair run reported Jolt job limit, absent baseline and final. Initial focused test parse errors fixed with explicit types. Intermediate unmuted headless fill leaked 34/2 (verbose Ogg playback references); final headless test disables dummy landing streams only during full fill, not aim-only tests. Rendered run retains audio. No subjective sound verification.

Import churn: same generated diff before/after (113 import settings files and project settings). Reversed measured changes only. Temporarily used lossless mode for 30 remapped textures with `godot --headless --recovery-mode --editor --path . --import` (0) to rebuild original cache targets, reversed metadata-only changes and separated generated PNG sidecars. Verified full tracked SHA-256 snapshot before status edit. Repeated focused check and both launches after cleanup. Future editor reimport may regenerate churn.

## What was measured

Grounded test stances at bench and cabinet, real 2.5 m ray and press/release throughout. Player repositioned, no stock staging or direct placement. Temporary oversized duplicate and one held-reference swap probe unchanged-ray invalidation. Accelerated warning expiry only after refusal checks for clean captures. Each projected mesh and emblem recorded in slot space before input; compared mesh identity, basis, origins and transformed bounding-box endpoints against actual settled geometry after 16 physics ticks. All 15 positions, corners and last middle gap included. **Worst deviation 0.000000119 m (0.000119 mm), tolerance 0.001 m.** Also checked deck contact, neutral 3×3 matrix, wrong Ember and correction, no aim-only progress/pulses/playing landing audio, rapid switching, no slot overlays, occupancy/refusal, distance, drop, interrupted snap, weak-reference teardown and reload. Verified reversible 15/15 → 14/15 → 15/15, other rows green, timed banner and continued play. Tests sample playback state, not a full audio trace. No integration or publication.
