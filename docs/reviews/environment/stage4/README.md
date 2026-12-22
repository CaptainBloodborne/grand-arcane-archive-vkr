# Meridian Nexus — Stage 4 Grand Hall integration review

**Status: technically verified in an isolated review scene; human visual acceptance PENDING; production promotion NOT AUTHORIZED.**

This package presents the approved Meridian Nexus in its central hall position with the production `StoneStair` relocated to the north side. The temporary Stage 3 display plinths are removed, the north floor opening and crypt walls are rebuilt, and a new L-shaped basement landing connects the stair bottom to the crypt. The Nexus asset and its placement are unchanged. Production scenes, gameplay, global lighting and the approved Blender sources were not modified.

## Open the review

```bash
godot --path . scenes/previews/meridian_nexus_stage4_review.tscn
```

Controls:

- **WASD** walk, **mouse** look, **Esc** release the cursor
- **H** toggle the review placard

The scene opens with the gameplay HUD and review placard. Presentation renders use the host's clean-presentation switch, which hides the HUD, placard, scattered stock and station labels while keeping the stair's `SEALED RELIQUARY` sign.

## What changed

- Both temporary Stage 3 display groups and pedestal proxies are gone; no replacement display was added. The 7.0 m floor medallion remains.
- `StoneStair` root is `(0, 0, -9.65)` with identity rotation, descending north through a 3.4 × 3.15 m floor opening.
- The arch is lowered to a 2.625 m lintel top, leaving exactly 0.25 m below the 2.875 m gallery underside.
- The hall floor is rebuilt from three slabs plus a patch over the old stair slot; the original floor is hidden with collision off.
- The crypt west wall jogs around the stair bay and the back wall gains a 1.6 × 2.4 m doorway.
- A 5.2 × 3.3 m landing at `Y = -3.0` turns east around the stair bottom; its east wall keeps 2.338 m clear of the Vault.
- The former crypt entry is sealed. `WoodStair` and its route are preserved.
- Two local warm review lights make the new basement route readable; global lighting and environment are untouched.

Measured positions, collision, clearances, camera metadata and render hashes are in [`layout_manifest.json`](layout_manifest.json).

## Review materials

- [Technical report](TECHNICAL_REPORT.md) — layout, validation, regression evidence, visual findings and limits.
- [Renders](renders/) — entrance, front, both laterals, gallery, stair approach, oblique, landing, crypt doorway and three plans.
- [Layout manifest](layout_manifest.json) — measured AABBs, routes, lights, captures and SHA-256 hashes.
- [Test logs](logs/) — Stage 4 checker, capture, Stage 3 checker, smoke, sandbox routes and the pre-existing sandbox gameplay failure.

Key frames:

- [Entrance](renders/01_entrance.png)
- [Front at 5 m](renders/02_front_5m.png)
- [West lateral](renders/03_west_lateral.png)
- [East lateral](renders/04_east_lateral.png)
- [Gallery](renders/05_gallery.png)
- [Stair approach](renders/06_stair_approach.png)
- [Stair oblique](renders/07_stair_oblique.png)
- [Landing](renders/08_landing.png)
- [Crypt doorway](renders/09_crypt_doorway.png)
- [Hall plan](renders/10_plan_hall.png)
- [Basement plan](renders/11_plan_basement.png)
- [Stair/landing detail plan](renders/12_plan_stair_detail.png)

## Acceptance checklist

- [ ] The Nexus is the uncontested central landmark from the entrance, front, both laterals and the gallery.
- [ ] The temporary displays are absent and the medallion/360° circulation are intact.
- [ ] The relocated stair, lowered arch and north floor opening are acceptable.
- [ ] The L-shaped landing reads and functions as a natural basement connection.
- [ ] The crypt west-wall jog and new doorway are acceptable.
- [ ] The two local review lights are acceptable as review lighting, with final lighting deferred.
- [ ] Production promotion may proceed, or Stage 4 should be revised first.

## Explicitly out of scope

Production promotion; changes to `main.tscn`, `level_sandbox.tscn`, production `StoneStair`, `WoodStair`, sorting gameplay or global lighting; redesign of the Nexus; a new stair pitch or step geometry; landing exterior architecture; final basement lighting; decor or replacement displays. These require separate human authorization.

See [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md) for evidence and the unresolved-issues list.
