# Meridian Nexus — Stage 3 technical report

**Date:** 2026-12-13<br>
**Scope:** Stage 3.1 export and packaging, Stage 3.2 Godot material/scene integration, Stage 3.3 runtime, collision, readability and performance validation.<br>
**Status:** **IMPLEMENTED and technically VERIFIED in an isolated preview.** Final human visual acceptance is **PENDING**. Production promotion is **NOT AUTHORIZED**.

No approved Blender source, production scene, global lighting, environment, rendering setting, furniture position or gameplay system was modified.

## 1. Authoritative source and export boundary

The export uses the approved Pass 2 Variant C source, not the Pass 2 master:

- `assets/source/architecture/meridian_nexus/meridian_nexus_stage2_refinement_pass2_c_maximum.blend`
- 1,849,935 bytes
- SHA-256 `f417ca09cf7a9154f1da3585d34e1ec748f268f544e226232d51de4f812cc343`
- Hash verified before and after export; the `.blend` was not saved.

The export set is exactly the approved **37 lower-assembly meshes plus 4 globe meshes = 41 meshes**. Cameras, lights, text, reference human, boards, review floor/cyclorama, temporary armillary rings, elemental bodies, temporary spindle and temporary compass mosaic were excluded. No animation was introduced.

## 2. Deliverables

| Deliverable | Path |
| --- | --- |
| Production GLB, 41 meshes | `assets/models/architecture/meridian_nexus/meridian_nexus_stage3.glb` |
| Five approved Variant C maps | `assets/models/architecture/meridian_nexus/textures/` |
| Seven explicit `StandardMaterial3D` resources | `materials/meridian_nexus/` |
| Imported wrapper scene | `scenes/architecture/meridian_nexus_stage3.tscn` |
| Surface-to-material override script | `scripts/meridian_nexus_stage3_materials.gd` |
| Isolated review scene | `scenes/previews/meridian_nexus_stage3_review.tscn` |
| Review controls and temporary-context handling | `scripts/meridian_nexus_stage3_review.gd` |
| Reproducible export and GLB validation | `tools/blender/export_meridian_nexus_stage3.py` |
| Structural, packaging, collision and navigation check | `tools/check_meridian_nexus_stage3.gd` |
| Windowed review capture | `tools/capture_meridian_nexus_stage3.gd` |
| Windowed performance sample | `tools/benchmark_meridian_nexus_stage3.gd` |
| Export manifest, hashes and per-object bounds | `review/stage3/export_manifest.json` |
| Deliverable file manifest and validation summary | `review/stage3/file_manifest.json` |
| Review renders | `review/stage3/renders/` |
| Test logs | `review/stage3/logs/` |
| Performance evidence | `review/stage3/performance.json` |

## 3. Stage 3.1 — export validation

| Property | Measured |
| --- | --- |
| GLB size | 4,906,964 bytes |
| GLB SHA-256 | `d71f819891f8cd5f89be68742ee30a083a8ac0f18a1b05f1477de10617e1f7a0` |
| Scene | one scene, `Meridian Nexus \| Stage 3` |
| Nodes | 44 |
| Meshes | 41 |
| Rendered primitives | 43 |
| Materials | 7 |
| Triangles | 90,816 |
| Embedded images / textures | 0 / 0 |
| Animations / cameras / lights | 0 / 0 / 0 |

There are 43 primitives because `Globe | Equatorial band` and `Globe | North polar fitting` each render two material surfaces. `Globe | South polar fitting` has an unused second slot and therefore contributes one primitive.

Hierarchy and dimensions were checked in the imported GLB:

| Node | Children | Measured transform / bounds |
| --- | --- | --- |
| `Foundation \| origin` | 4 | position `(0, 0, 0)`; 3.500031 × 0.720 × 3.500031 m |
| `Pedestal \| origin` | 33 | position `(0, 0.720, 0)`; envelope including ribs 2.959947 × 1.990 × 2.959947 m |
| `GlobePivot` | 4 | position `(0, 4.080, 0)`, identity rotation and scale |
| Complete production visual | 41 meshes | 3.500031 × 5.040 × 3.500031 m, floor to 5.040 m |

The four globe meshes remain independent children of `GlobePivot`:

- `Globe | Celestial atlas body`
- `Globe | Equatorial band`
- `Globe | North polar fitting`
- `Globe | South polar fitting`

Every primitive has `POSITION`, `NORMAL`, `TANGENT` and `TEXCOORD_0`. The validation checked 89,920 tangents with zero zero-length tangents. Globe UVs cover 0–1.

The production globe spans Z 3.120–5.040 m. The pedestal top is Z 2.710 m. The approved export set therefore leaves a **0.410 m unsupported gap** between the bearing and the globe; the temporary spindle that bridges it in the review composition is deliberately excluded from production geometry. This is an acceptance point, not a defect hidden by the review.

## 4. Stage 3.2 — Godot integration

### 4.1 Material mapping

The wrapper applies explicit `StandardMaterial3D` resources to all 43 rendered surfaces. The import check reports:

- 43/43 surfaces overridden
- 0 missing overrides
- 0 `ShaderMaterial` uses

| Godot material | Rendered surfaces | Base colour (linear) | Metallic | Roughness | Additional values |
| --- | ---: | --- | ---: | ---: | --- |
| `MN \| Limestone` | 6 | `(0.473531, 0.417885, 0.304987)` | 0.0 | 0.82 | flat approximation |
| `MN \| Limestone recess` | 1 | `(0.296138, 0.258183, 0.184475)` | 0.0 | 0.90 | flat approximation |
| `MN \| Antique brass` | 18 | `(0.467784, 0.323143, 0.109462)` | 1.0 | 0.28 | anisotropy 0.35 |
| `MN \| Aged bronze` | 15 | `(0.119716, 0.087618, 0.049586)` | 0.807 | 0.461 | 90% bronze / 10% patina blend |
| `MN \| Meridian teal` | 1 | `(0.008568, 0.043735, 0.051269)` | 0.0 | 0.34 | clearcoat 0.30, clearcoat roughness 0.16 |
| `MN \| Bearing race` | 1 | `(0.017642, 0.016807, 0.013702)` | 0.78 | 0.36 | flat approximation |
| `MN \| Globe atlas` | 1 | white, base-colour map | 1.0 × map | 1.0 × map | specular 0.26, normal scale 1.0, emission mask × 0.0 |

Blender procedural noise and bump are **not baked**. Limestone, recess, brass, bearing and teal are flat `StandardMaterial3D` approximations using the dominant shader values. The glTF exporter reported the minor patina shader for `Aged bronze` because the material ends in a Mix Shader; the Godot resource uses the dominant bronze shader blended 90/10 with the patina shader, matching the authored mix rather than the misleading glTF factor. No custom shader was necessary.

The globe keeps all five approved maps:

| Map | Dimensions | Colour use | Import |
| --- | --- | --- | --- |
| `globe_basecolor.png` | 4096 × 2048 | sRGB albedo | VRAM compression, mipmaps |
| `globe_emission_mask.png` | 4096 × 2048 | sRGB emission mask | VRAM compression, mipmaps |
| `globe_metallic.png` | 2048 × 1024 | non-colour metallic | VRAM compression, mipmaps |
| `globe_roughness.png` | 2048 × 1024 | non-colour roughness | VRAM compression, mipmaps |
| `globe_normal.png` | 2048 × 1024 | tangent normal | VRAM compression, mipmaps, normal-map import |

The runtime copies are byte-for-byte identical to the approved source maps. The PNG payload totals 1,802,333 bytes; the five maps are about 88.0 MiB if treated as uncompressed RGBA8. Emission strength is enabled on the mask but set to exactly **0.0**; there is no glow, bloom, new light or environment change.

### 4.2 Review scene and temporary context

`scenes/previews/meridian_nexus_stage3_review.tscn` instances `level_sandbox.tscn` for the existing hall, player, lighting and production furniture. It removes `Hall/Table` before child scripts start, adds the imported monument and preserves:

- the temporary `CompassMosaic`;
- the temporary armillary rings and elemental bodies;
- the blockout foundation collision interface;
- the existing display-pedestal proxies and their `P` toggle;
- the existing gameplay HUD and sorting gameplay.

The blockout globe, equator and spindle are hidden; the approved globe, band and fittings replace them. The temporary context is labelled in the review placard. The review scene is **not** a production scene and does not alter `main.tscn`, `level_sandbox.tscn`, `ReceivingDesk`, inventory, shelves, slots, sorting, interaction, global lighting or project settings.

### 4.3 Collision

Visuals and collision are separate. The `PedestalCollision` body uses five profile shapes, not one oversized box:

| Shape | Type | Radius / height | Centre |
| --- | --- | --- | --- |
| `FootLower` | cylinder | 1.400 m / 0.120 m | `(0, 0.780, 0)` |
| `FootUpper` | cylinder | 1.000 m / 0.265 m | `(0, 0.9725, 0)` |
| `Core` | cylinder | 0.900 m / 1.115 m | `(0, 1.6625, 0)` |
| `Capital` | cylinder | 1.230 m / 0.490 m | `(0, 2.465, 0)` |
| `GlobeHull` | sphere | 0.960 m | `(0, 4.080, 0)` |

The preserved `Foundation` body keeps its `SolidOctagon` 16-point convex prism, vertex radius 1.750 m, height 0.720 m. The current player has no jump or step-up, so the 0.720 m plinth blocks normal access before the pedestal profile is reachable; the upper shapes are provided for completeness and future access. The visual hierarchy contains no physics bodies.

### 4.4 Existing spatial findings preserved

The following pre-existing conditions are unchanged and are not caused by Stage 3:

- east pillar–StoneStair clearance **0.195 m**;
- west display pedestal–foundation clearance **0.600 m**;
- east display pedestal–StoneStair clearance **0.400 m**.

The hall remains 28 × 26 m with a 9.5 m ceiling and a 3.125 m gallery deck. The review composition remains 5.500 m tall with the temporary armillary context, leaving 4.000 m to the ceiling; the production GLB alone is 5.040 m tall, leaving 4.460 m.

## 5. Stage 3.3 — validation results

All commands were run from the repository root with Godot `4.7.2.stable.arch_linux.ed1daf0bf`, Forward+, Blender `5.3.1`. Every required check was executed: no required check is **NOT RUN** or **BLOCKED**. Results are reported as **PASS** or **FAIL** below; the single failure is the pre-existing sandbox gameplay capacity check.

| Check | Command | Result | Evidence | Baseline comparison |
| --- | --- | --- | --- | --- |
| Headless import | `godot --headless --path . --import` | **PASS**, exit 0 | `logs/import.log` | Same pre-existing Tripo port error only |
| MVP smoke | `godot --headless --path . res://tests/smoke.tscn` | **PASS**, exit 0, 55 checks | `logs/smoke.log` | Same 68 leaked ObjectDB instances and 2 resources at exit |
| Sandbox routes | `godot --headless --fixed-fps 60 --path . --script res://tools/check_sandbox_routes.gd` | **PASS**, exit 0 | `logs/sandbox_routes.log` | PASS before integration |
| Meridian structural review | `godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_review.gd` | **PASS**, exit 0, 21 checks | `logs/meridian_review.log` | PASS, 21 checks before integration |
| Sandbox gameplay | `godot --headless --fixed-fps 60 --path . --script res://tests/check_level_sandbox.gd` | **FAIL**, exit 1 | `logs/sandbox_gameplay.log` | **Pre-existing baseline failure**, unchanged: 7 shelves / 9 slots / 8 items against an expected 6 shelves / 8 slots |
| Existing review preview | `godot --headless --path . --quit-after 10 res://scenes/previews/meridian_nexus_review.tscn` | **PASS**, exit 0 | `logs/preview_existing_review.log` | PASS before integration |
| Stage 3 review preview | `godot --headless --path . --quit-after 10 res://scenes/previews/meridian_nexus_stage3_review.tscn` | **PASS**, exit 0, 43/43 material surfaces | `logs/preview_stage3_review.log` | New check |
| Stage 3 structural/collision/navigation | `godot --headless --fixed-fps 60 --path . --script res://tools/check_meridian_nexus_stage3.gd` | **PASS**, exit 0, 86 checks | `logs/check_stage3.log` | New check |
| Windowed review capture | `godot --path . --resolution 1920x1080 --script res://tools/capture_meridian_nexus_stage3.gd` | **PASS**, exit 0, 11 renders | `logs/capture.log`, `renders/` | New check |
| Windowed performance sample | `godot --path . --resolution 1920x1080 --script res://tools/benchmark_meridian_nexus_stage3.gd` | **PASS**, exit 0 | `logs/performance.log`, `performance.json` | No threshold defined; measurements only |

The Stage 3 check covers the 41-mesh hierarchy, 90,816 triangles, 43 surfaces, material values, texture packaging, per-object bounds against the approved source, foundation collision, pedestal/globe collision, camera clearance, item/slot isolation, display A/B circulation, a 360° loop around the mosaic, hall dimensions, preserved clearances and sightline diagnostics. All 86 checks passed, including the final aggregate assertion.

The sandbox gameplay failure is not attributed to Stage 3. The Stage 3 preview reports 7 shelves, 9 slots and 8 items, exactly the baseline scene state, and the monument adds zero shelves, slots or items.

## 6. Performance evidence

Measured at 1920 × 1080, Forward+, 75° camera, V-Sync disabled for the measurement only, 45 warm-up frames and 1,200 sampled frames per case. GPU: AMD Radeon RX 9070 XT (RADV GFX1201), Vulkan API 1.4.363. These are throughput measurements on the current desktop, not a presentation-rate claim or a target-hardware guarantee.

| Case | Average frame | Median | p95 | p99 | Draw calls | Primitives | Video memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 m | 0.256 ms (3,908 fps) | 0.226 ms | 0.368 ms | 0.507 ms | 122 | 71,252 | 369.5 MB |
| 10 m | 0.257 ms (3,886 fps) | 0.227 ms | 0.370 ms | 0.500 ms | 141 | 82,601 | 371.0 MB |
| 15 m | 0.262 ms (3,819 fps) | 0.232 ms | 0.378 ms | 0.446 ms | 174 | 106,581 | 371.0 MB |
| 10 m, no temporary armillary or display proxies | 0.253 ms (3,956 fps) | 0.226 ms | 0.362 ms | 0.459 ms | 134 | 76,761 | 371.0 MB |

The temporary armillary and display proxies account for roughly 5,800 primitives and 7 draw calls in the 10 m comparison. The 15 m case uses the same capture-only south-wall hide and floor extension as the review render; it does not modify the scene or collision. Video memory includes the full sandbox scene and imported textures, not the monument alone. No formal frame-rate threshold was defined, so no pass/fail is claimed.

## 7. Visual findings for human acceptance

These are observations from the saved renders, not approval:

1. **5 m:** the globe reads as a dark blue celestial sphere; constellation groups, bright stars and the equatorial band are legible. The temporary armillary rings and elemental bodies partly obscure the globe.
2. **10 m:** the sphere and band remain readable; prominent stars and linework survive, while finer groups fade. The temporary ring geometry remains the strongest foreground element.
3. **15 m:** the silhouette, band and polar fittings read; the atlas becomes a dark sphere with faint marks. Star visibility without emission is limited at this distance.
4. **3 m pedestal:** limestone and the main bronze profile read, but the Meridian-teal panel fields are nearly black and the gold emblem relief has low contrast under the existing hall lighting. The approved Blender review lighting is not reproduced by the hall.
5. **Bearing/globe junction:** the 0.410 m gap is clearly visible at close range. The production GLB has no spindle; the isolated preview intentionally hides the temporary spindle so the accepted production scope is not misrepresented.

The teal/emblem darkness and metal response are consequences of the existing warm hall lighting and the absence of a local reflection environment. Global lighting, environment and new lights were outside the authorized scope and were not changed. If the owner requires the brighter Blender review appearance, that needs a separate lighting/reflection task.

## 8. Approval checkpoint

Review the [Stage 3 review scene](../../scenes/previews/meridian_nexus_stage3_review.tscn) and the renders in `review/stage3/renders/`, then decide:

- Is the approved lower assembly and globe appearance acceptable under the existing hall lighting?
- Is the visible 0.410 m bearing-to-globe gap acceptable for the production asset, or is a separately authorized support/spindle revision required?
- Is the temporary armillary/mosaic/display context clearly separate from the production asset?
- Should production promotion proceed, or should the asset remain in the isolated preview?

**Production promotion is not part of this checkpoint.** `ReceivingDesk`, `main.tscn`, `level_sandbox.tscn` and production gameplay remain unchanged until a separate human approval explicitly authorizes promotion.

## 9. Limits

- No human visual acceptance has been recorded.
- No production promotion, main-scene integration, receiving-desk removal or gameplay change was performed.
- No target-hardware test beyond the current desktop was run.
- No LOD, lightmap, occlusion, reflection probe, new light or environment change was authored.
- Procedural Blender materials were approximated with flat `StandardMaterial3D` values; noise and bump are not baked.
- The GLB intentionally has no embedded images; the runtime materials reference the five copied PNGs.
- The collision is a simplified static profile, not a visual mesh collider.
- The temporary armillary, elemental bodies, compass mosaic and display proxies are review context only and are not approved production geometry.
- The Stage 3 check is isolated from production scenes; passing it does not authorize production promotion.
