# Meridian bookshelf — visual review, not a Godot asset

> Later plaque revision: [`../plaque_and_arcade_checkpoint/Bookshelf.blend`](../plaque_and_arcade_checkpoint/Bookshelf.blend) preserves the case and compartments below but carries the approved high-contrast `ARCANE TOMES` plaque (20% larger ivory lettering on `#173B40`). The file on this page remains the earlier review source and is retained unchanged.

`meridian_bookshelf.blend` is the floor-standing furniture. Width 2.38 m; height 2.80 m; depth 0.44 m. Measured sections, from floor: plinth 0–0.280 m (10%), functional insert 0.280–1.960 m (60%), classification panel 1.960–2.464 m (18%), crown 2.464–2.800 m (12%). Main frame, nine-opening cassette, Tome relief, Arcane relief, optional rarity socket, and rule sign are independent. Evaluated furniture: 20,452 triangles including raised lettering; four materials (fumed oak, verdigris enamel, midnight enamel, old brass). Three packed wood maps. Existing Frostbound visual measures 0.0761 W × 0.2500 H × 0.1764 D m upright; narrowest row leaves 0.21 m vertical and at least 0.103 m depth clearance.

Install with local rear-center origin on walking floor, 0.200 m in front of structural wall plane. Blender −Y faces room; +Z up. This leaves 18 mm behind furniture at the 0.182 m projecting Godot sill. No removal of stone foundation. Do not seat on top of sill.

Three rows of clear openings: 0.70 m wide, 0.46/0.46/0.48 m high, nominal 0.28 m deep (backing pinstripes project 0.6 mm locally). Trim stays on deck edges or divider faces. Recommended target centers: X = −0.75/0/+0.75 m; height = 0.58/1.08/1.58 m; depth = 0.32 m toward room from furniture origin. Decks lie at 0.44/0.94/1.44 m. Slot-node origins on decks and interaction target centers are different. Preserves shelf appearance independent of eventual Godot rules. Existing sandbox has fewer tomes than bays: do not make inactive bays look usable at integration.

`blind_arcade_study.blend` is a separate massing study, not finished art. Install at structural wall plane/floor origin. Base 3.14 m, peak 4.70 m, leaving 0.34 m air above case. Three shallow opaque plaster lancets, timber outlines and small brass ties; no storage mouths or category iconography.

Rerun sample fit checks: `blender -b meridian_bookshelf.blend --python-exit-code 1 -P check_fit.py`. Blender sightlines and insertion paths do not test Godot gameplay. All review books and wall references are presentation only.
