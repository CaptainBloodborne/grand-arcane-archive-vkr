# Stage 1.2 · Fire Apothecary · 19 December 2026

**Historical isolated implementation and automated verification.** The preserved trial is now in `staging/gameplay/fire/`; production Fire gameplay has since been integrated. Tested with Godot `4.8.stable.arch_linux.6b1d9928d`. Paths and results below refer to the original layout.

## Playtest and evidence

[Spawn and supply](views/spawn.png) · [Empty](views/empty.png) · [Mistake](views/mistake.png) · [Full](views/full.png) · [Lower close-up](views/lower.png) · [Held bottle](views/held.png)

Actual 1600×900 Godot Forward+ viewport captures on Radeon RX 9070 XT. Empty, mistake and full use same first-person stance 2 m in front of cabinet; lower at 1.2 m. Render helper used deterministic camera, direct placement of fitting stock for illustration and pickup for held shot, not evidence of playability. The temporary capture runner exited 0 with a RADV non-conformant Vulkan warning. Reviewed rendered silhouettes and ink contrast. Broad, short lower silhouette differs from round top and thin-necked middle. Lower text remains smaller in perspective; test on owner's display. Aimed bottle takes normal pale highlight. No human assessment of sound, rapid feel or readability claimed.

Owner: identify all three empty destinations before picking up. Use E to put two wrong bottles on one row, fix one, restore another row, then correct the last mistake. Complete cabinet, retrieve and replace middle bottle, try rapid actions and R. Assess lower visibility, clipping, sound, pulse and completion satisfaction.

## Scope and implementation

- `scenes/reviews/gameplay/fire_apothecary.tscn` (`uid://bce67sbdlrgpl`, fresh before import) derived directly from `scenes/main.tscn` (`uid://b8ou7xlx8da2t`). Reverse UID lookups passed. Scene comparison +25/−132 lines: change root script and remove win destination, full stock/spawner, win label, 14 unrelated sorting stations, their overrides and unused declarations. Preserve Hall architecture, Nexus, lighting, structural collisions, crosshair, feedback and progress UI. Keep `ApothecaryZone/ShelfPotion3` at (13.7, 0, 6), authored orientation, model, collision, font and markers. Disable legacy shelf and Sign scripts only on this instance. Reposition and turn player, add solid supply bench with matching collision. R reloads trial. No automatic filing, exit or pause.
- `fire_apothecary.gd` (`.uid` `uid://b4ypcgetdj7ue`): reuse three center slots once, add twelve SMALL slots at remaining markers. Independent rows subscribe to `contents_changed`; each recomputes correct and wrong occupants. Error takes priority. Label and rim transition once per state, previous tween canceled and scale reset. Node-bound tweens stop with scene. Cabinet alone counts as container; single completion transition shows timed banner. Three runtime duplicates of Fire definition; no shared data mutation or vault additions. Existing Dragonfire ID retained; no other catalog collisions found.
- `apothecary_rule.gd` and `.uid` (`uid://d0ljh8iiei5x1`) copied unchanged from Stage 1.1. Trial subclass adds Fire/category guards to exact-ID predicate. Captions come from expected definitions. Profile meshes are noncolliding children on angled, enlarged plaques; dark silhouettes remain unchanged when letters and rim go red or green.
- `fire_bottle.gd` and `.uid` (`uid://bigb3bdlev38i`): Item subclass, temporary lathed glazed shapes and gold accents. Rounded red Dragonfire follows approved Blender display thumbnail in original checkout `assets/source/props/dragonfire_elixir/finish/thumbnail.png`; no model imported or modified. Uses actual mesh instead of randomized placeholder, centered cylinder sized to body, visible base at deck. Gold relief projects ~7 mm beyond cylinder, no additional target. Snap moves collider immediately to selected deck and animates mesh scale from base; pickup cancels pending settle and sound callback. Existing landing sound retained.
- `fire_player.gd` and `.uid` (`uid://42cflwba53p1`): inherits player. Empty description at source; retains warning path. Occupied bottle hit before its narrower slot also refuses replacement instead of dropping held bottle.
- `tests/check_fire_apothecary.gd` and `.uid` (`uid://ct1otqhf3d2ci`), this report, `inputs.sha256`, six views and `views/.gdignore`, minimal `docs/production_status.md` checkpoint. No other tracked edits.

| Row | ID / caption | Rarity | Deck Y | Settled visible W × H × D (m) |
|---|---|---:|---:|---|
| TopLegend | `potion_fire` Dragonfire Elixir | 1 | 1.28 | .122 × .182 × .129 |
| Sign | `potion_ember` Ember Potion | 2 | .96 | .074 × .203 × .081 |
| BottomLegend | `potion_live_lava` Live Lava | 3 | .64 | .152 × .154 × .159 |

Five per row, X −.42 to +.42 at .21 spacing, Z .08. Measured union of visible mesh bounds including child in deck coordinates; bottom within .0001 m of deck. Tallest leaves .092 m below .295 m opening.

## Baseline and provenance

[SHA-256 manifest](inputs.sha256) uses original Stage 1.1 paths. First eight comparison files verified against Stage 1.1 `overlay.sha256` (two parent scripts and sidecars, prior preview, scene, GLB and import settings). Last six inherited from Stage 1.1: rule pair retained, two scenes and focused test pair comparison only. Only the rule pair is required by Fire. Comparison inputs were excluded from the isolated trial after regression runs. Source hashes rechecked. No dependency on absolute paths or external cache in playable files.

Godot 4.8 rewrote 113 tracked import files and project settings during baseline, plus comparison GLB import metadata and 35 unrelated generated image sidecars. Same tracked patch after final run. Reversed only measured generated changes. Rebuilt original 30 non-S3TC texture cache targets with temporary lossless settings and `godot --headless --recovery-mode --editor --path . --import` (0), removed generated metadata changes, separated generated sidecars. Tracked resource hashes matched the pre-import snapshot. Editor reimport can recreate these metadata changes.

## Commands and results

From trial root, first nine commands before implementation and after implementation with same overlay. Separate temporary XDG data, config and cache directories, 180 s timeout per regression command. Focused runner bounded internally and by 90 s; launch bounded by 30 s. No timeouts.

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
godot --headless --path . --fixed-fps 60 --script tests/check_fire_apothecary.gd
godot --headless --path . --quit-after 30 res://scenes/reviews/gameplay/fire_apothecary.tscn
git diff --check
git status --short --branch --untracked-files=all
```

| Check | Baseline exit / count | Final exit / count | Shutdown ObjectDB / resources before vs after |
|---|---|---|---|
| Import | 0 / — | 0 / — | no UID conflict or script error |
| SMOKE PASS | 0 / 55 | 0 / 55 | clean vs 68/2 |
| GRAND HALL | 0 / 327 | 0 / 327 | 68/2 both |
| LAYOUT_CHECK | 0 / 3798 | 0 / 3798 | 66/2 both |
| STAIR_CHECK | 0 / 6 | 0 / 6 | 66/2 both |
| APOTHECARY PASS | 0 / 480 | 0 / 480 | 72/2 vs 68/2 |
| Potion sorting checks: PASS | 0 / not printed | 0 / 3693* | clean both |
| STAGE6.1 PASS | 0 / 67 | 0 / 67 | 4/2 both |
| APOTHECARY SORTING PASS | 0 / 508 | 0 / 508 | clean both |
| FIRE APOTHECARY PASS | — | 0 / 514 | intermittent Jolt job-limit warning |
| Direct launch | — | 0 / 30 frames | clean |
| Git checks | — | 0 each | status note and isolated additions |

Zero failed assertions on reported baseline/final runs. Smoke and stairs counted via `ok`/`pass=true` lines. *Preview prints no total; separate final counter-only script copy measured 3693, not independently counted before. Shutdown figures mean ObjectDB leak warning and resources-in-use error; **new on final smoke relative to this baseline**, not resolved. First development focused run before editor indexed new UID failed UID assertion; after import passed. Repeated focused and direct launch after removing comparison inputs. Final focused run includes full visible bounds logging. No missing dependencies in effective regression runs.

Trial test moves grounded player between bench and cabinet, not stock. Uses real camera ray, press/release, highlights and 2.5 m limit at every position. Starts off-center, checks two wrong occupants, continued red, independent green, four correct plus mistake, interruption, correction, reload, counts, timed banner, repeated signals and reversible 15/15. No direct placement calls in focused test. Oversize fixture temporarily replaces held data with duplicate; warning expiry accelerated by advancing deadline, not real-time waiting. Headless test mutes landing sounds. Human response and real-time feel remain unverified.
