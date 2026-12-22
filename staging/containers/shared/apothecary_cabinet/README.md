# Apothecary cabinet — first visual target

Status: Blender-reviewed visual prototype. Not yet placed in the game or approved for production.

## Files

- `apothecary_cabinet.glb`: runtime-oriented export, one mesh with five material surfaces; textures embedded.
- `apothecary_cabinet_preview.png`: Blender studio render (not an in-game screenshot).
- `geometry_audit.json`: evaluated geometry counts and checks.
- Editable source: `assets/source/containers/apothecary_cabinet/apothecary_cabinet.blend`. This prototype is separate from the approved 1.90 m master and the live Fire cabinet.
- Reproduction: run `tools/art/build_apothecary_cabinet.py` in Blender, then `tools/art/finalize_apothecary_cabinet.py`. The builder refuses to overwrite an existing review scene.

## Design

Warm wood, brass inlays/handles, aubergine backing, arched crown with celestial ornament. Three empty display levels, six decorative drawers. Blank sign plates are intended for engine-native labels rather than generated text.

Approximate dimensions: 2.467 m wide × 0.729 m deep × 2.923 m tall. Origin at ground level, centered horizontally. Source uses Blender Z-up/front -Y; exporter converts to glTF Y-up (front +Z). Shelf top heights: 0.94, 1.44, 1.94 m. Shelf boards are approximately 2.06 m wide × 0.48 m deep. Final item anchors must account for pilasters, brackets, and object size.

Drawers are decorative and the runtime mesh is joined: this asset does not provide drawer animation. Collision and sorting slots are deliberately not included yet. Keep item placement anchors and physics shapes in a Godot wrapper rather than using the detailed render geometry as collision.

## QA

- Evaluated geometry: 17,092 triangles (including the solid curved crown backing), five materials.
- No boundary edges, non-manifold edges, or degenerate faces detected on evaluated component geometry.
- UVs present; wood base-color texture embedded in GLB and packed in Blender source.
- Individual closed pieces overlap intentionally at furniture joints; this is not a single boolean-unioned watertight solid.
- Reviewed front three-quarter Blender render.
- Pending: Godot material/scale review, player reach test, collision, slots, profiling and approval.

## Provenance

Geometry: authored procedurally in Blender for this project; no Tripo generation used.
Wood base color: existing `assets/production/shared/textures/dark_wood/dark_wood_diff_1k.jpg`, recorded in project `CREDITS.md` as Poly Haven Dark Wood (CC0). Other materials use constant PBR values.

The editable .blend preserves the original default scene alongside the isolated review scene. Studio lights, floor, cameras and the original cube are excluded from the final runtime GLB.
