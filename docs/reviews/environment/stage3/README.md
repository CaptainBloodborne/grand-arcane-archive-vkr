# Meridian Nexus — Stage 3 review

**Status: technically verified in an isolated preview; human visual acceptance PENDING; production promotion NOT AUTHORIZED.**

This package presents the approved Meridian Nexus Variant C lower assembly and celestial globe after GLB export, Godot material conversion, collision setup and runtime validation. No production scene, gameplay, global lighting, environment or approved Blender source was modified.

## Open the preview

```bash
godot --path . scenes/previews/meridian_nexus_stage3_review.tscn
```

The scene instances the existing sandbox hall and player, removes the receiving desk before startup, places the 41-mesh production monument, and keeps the blockout compass mosaic, armillary and display pedestals as clearly labelled temporary review context. `ReceivingDesk` and all production scenes remain untouched.

Controls:

- **WASD** walk, **mouse** look, **Esc** release cursor
- **P** toggle the display-pedestal proxies
- **A** toggle the temporary armillary context
- **H** toggle the review placard

## Review materials

- [Technical report](TECHNICAL_REPORT.md) — source hashes, export and material details, collision, tests, performance and limits.
- [Renders](renders/) — 5 m, 10 m and 15 m views; globe and pedestal close-ups; clean, no-armillary, HUD and plan views.
- [Performance evidence](performance.json) — measured frame times and renderer counters on the current desktop GPU.
- [Export manifest](export_manifest.json) — source hashes, 41 object records, world bounds, material slots and GLB validation.
- [File manifest](file_manifest.json) — sizes and SHA-256 for all 47 Stage 3 deliverables, plus machine-readable validation status.
- [Test logs](logs/) — final headless, route, smoke, collision/navigation, capture and performance logs.

Key frames:

- [5 m](renders/01_stage3_5m.png)
- [10 m](renders/02_stage3_10m.png)
- [15 m](renders/03_stage3_15m.png)
- [Globe at 10 m](renders/05_stage3_globe_10m.png)
- [Pedestal and bearing gap at 3 m](renders/08_stage3_pedestal_3m.png)
- [Clean asset view at 10 m](renders/11_stage3_10m_clean.png)

## Acceptance checklist

- [ ] Lower assembly materials and proportions read correctly under the existing hall lighting.
- [ ] Globe star field and constellation linework are acceptable at 5, 10 and 15 m without emission.
- [ ] The 0.410 m bearing-to-globe gap is acceptable, or a separately authorized support/spindle revision is required.
- [ ] Temporary armillary, mosaic and display proxies are clearly separate from the production asset.
- [ ] Collision and circulation are acceptable in first-person play.
- [ ] Production promotion may proceed, or the asset should remain in the isolated preview.

## Explicitly out of scope

Production promotion, `main.tscn` or `level_sandbox.tscn` changes, `ReceivingDesk` removal, gameplay/sorting changes, global lighting or environment changes, new lights, bloom/glow, animation, LOD, lightmaps, production spindle geometry and target-hardware certification. These require separate human authorization.

See [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md) for the full evidence and limits.
