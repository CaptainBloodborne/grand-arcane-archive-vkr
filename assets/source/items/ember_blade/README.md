# Ember Blade — Shape-Stage Silhouette Study

Editable, untextured Blender 5.3.1 silhouette study for the **Ember Blade** (`Arcane` · `Uncommon`). See the render decision below.

## Files

- `ember_blade_shape.blend` — editable shape study in `Ember_Blade` collection + review-only `EB_PreviewStudio`
- `build_ember_blade.py` — reproducible build, check, save and Cycles preview render script
- `export_godot.py` — read-only Blender 5.3.1 GLB exporter to `staging/items/ember_blade/ember_blade.glb`
- `measurements.json` — evaluated bounds, object inventory, integrity and checks
- `renders/contact_sheet.png`, `front.png`, `side.png`, `back.png`, `three_quarter.png`, `detail.png`

## Godot export (`staging/items/ember_blade/`)

- `ember_blade.glb` (`794,972` bytes, SHA-256 `3d5cad22f20cf2c96dcb8321e894fd3d0ad4e93f2a8e134f3a568150ba45f568`) exported read-only from `ember_blade_shape.blend` (SHA-256 `b11e60be7449365c99db2d8b7654421d238d3f301175fe0f4a374cc7e7abb8fe`).
- `ember_blade.glb.import` (`uid://c10jvs73in46j`) imported via Godot 4.7.2 (`godot --headless --path . --import`).
- `ember_blade.tscn` — drop-in `Node3D` wrapper instancing `ember_blade.glb` (Y-up `0.135052 × 0.550000 × 0.027200 m`, origin `(0, 0, 0)`, forged glyph front facing `+Z`, double-sided shining `Emblem_FireRuby` in `Emblem_BrokenGoldRing`).

## Layers (`Ember_Blade` collection)

- `EB_Root` — origin-centred metadata root (`Ember Blade`, `Arcane`, `Uncommon`, inventory placement envelope `0.040 × 0.550 × 0.080 m`; no printed text objects)
- `EB_Blade` — `Blade_Body` (true circular cutout at lower third), `Blade_ContrastingInset`
- `EB_Hilt` — `Hilt_Crossguard`, `Hilt_CrossguardTrim`, `Hilt_GripLeather`, `Hilt_GripRings`, `Hilt_Pommel`, `Hilt_PommelTrim`
- `EB_Emblem` — `Emblem_BrokenGoldRing` (3-arc break at 12h / 6h / +X), `Emblem_FireRuby` (12-fold brilliant-cut shining red ruby seated in the brass circle), `Emblem_IvoryDot`, `Emblem_IvoryDotBezel`
- `EB_Ornament` — `Ornament_RarityBorder`, `Ornament_CelestialGeometry`, `Ornament_GlyphSunburst`, `Ornament_CentralGlyph` (forged smoked-brass central emblem embedded flush onto front `-Y` blade face)
- `EB_PreviewStudio` — review-only lights, cameras and cyclorama (excluded from asset bounds)

## Measured visual bounds (metres, Z up, front `-Y`)

| Scope | Width (X) | Depth (Y) | Height (Z) | Centre |
| --- | ---: | ---: | ---: | --- |
| Inventory envelope (metadata only) | 0.040000 | 0.080000 | 0.550000 | — |
| Visual bounds (sword only) | 0.135052 | 0.027200 | 0.550000 | (0, 0, 0) |

## Verification

- Built and saved in headless Blender 5.3.1 (`EMBER_BLADE_SHAPE_BUILD_PASS`, 14/14 checks true): 16 closed manifold meshes (25,226 tris, 12,853 verts, 0 non-manifold edges, 0 zero-area faces), 0 magic-aura objects, `Ornament_CentralGlyph` forged flush into front blade face, double-sided shining `Emblem_FireRuby` set inside `Emblem_BrokenGoldRing`.
- Exported GLB (`EMBER_BLADE_GLB_EXPORT_PASS`) and verified in Godot 4.7.2 (`GODOT_EMBER_BLADE_VERIFY_PASS`, 16 meshes, 6 materials, emissive shining ruby preserved).
- Reproduce: `blender -b --factory-startup -P assets/source/items/ember_blade/build_ember_blade.py`

## Approval checkpoint

Render visually approved by user. The study export and wrapper are `staging/items/ember_blade/ember_blade.glb` and `staging/items/ember_blade/ember_blade.tscn`. Live Fire stock (`data/items/weapon_fire.tres`) still uses `assets/production/items/tripo_sword/sword_tripo.tscn`. The shared name does not settle classification or authorize a replacement.
