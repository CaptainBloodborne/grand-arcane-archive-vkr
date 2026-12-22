# Celestial globe — cleaned visual master

## Files

- `celestial_globe.glb`: cleaned, textured GLB, approximately 0.302 × 0.273 × 0.45 m (Blender X/Y/Z dimensions).
- `celestial_globe_preview.png`: Blender render, not an in-game screenshot.
- `geometry_audit.json`: geometry and preservation checks.
- Editable shop prop: `assets/source/props/celestial_globe/celestial_globe_clean.blend`. This is not the Meridian Nexus globe.
- Cleanup script: `tools/art/clean_celestial_globe.py` (run after importing raw GLB into a new CelestialGlobe_Review scene).

## Changes

Preserved original globe, meridian ring, brass rims, pedestal, and front/back sun-and-moon medallions. Flattened malformed intermediate ornaments around the base to a tapered band, replaced those faces' material with plain dark walnut, and corrected their imported normals so deleted relief no longer appears in shading. Some transition texture irregularity remains beside the preserved medallions; this is a cleanup pass, not a fully retopologized pedestal.

Uniformly scaled original 1 m asset to 45 cm. Origin remains at base center. Retained original PBR wiring: packed RM green channel for roughness, blue for metallic, and imported normal map. Textures embedded in export. Raw GLB and textures in `assets/staging/tripo/celestial_globe/` are unchanged. Hidden CelestialGlobe_Raw object is retained in the editable file.

## Checks and limitations

25,732 vertices in protected angular sectors checked unchanged except uniform scale. No degenerate faces detected. Full-detail export has 143,930 triangles, 77,404 vertices, and two material surfaces. No decimation applied to avoid damaging approved relief.

Raw and cleaned meshes each have 10,656 boundary edges before welding; temporary welded copies each retain 102 boundary edges. Imported split seams explain most boundary edges, but original mesh is not fully watertight. No blanket weld applied to preserve original UVs and normals. Suitable for visual review; not a collision mesh or print-ready solid.

Pending: Godot visual review, deliberate triangle reduction/LOD if needed, simple collision, and user approval. Do not call production-ready yet.

## Provenance

User-generated Tripo Studio asset from `ornate celestial globe 3d model.glb`. Original generation date/model/version and usage terms not supplied; record those before release. Geometry cleanup performed in Blender 5.2.3 LTS. No additional paid generation used.
