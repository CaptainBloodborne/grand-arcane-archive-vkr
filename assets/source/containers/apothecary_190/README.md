# Apothecary · 1.90 m dimensional review

[Revised master](Apothecary_190.blend) · [Approved 1.75 m design](../apothecary_stage1/Apothecary.blend) · [Matched front elevations](review/before_after.png) · [2.80 m Meridian comparison](review/comparison.png) · [Stocked view](review/stock.png)

Owner approved previous artistic design and requested height refinement only. Original SHA-256 unchanged before/after: `f9104a9f00f07382827d538501811119907acde361efde68fb867031b3ca499f`. Owner approved and froze the 1.90 m revision in the Stage 2 request. See [isolated Godot review](../../../../docs/reviews/containers/apothecary/README.md).

Blender metres, floor centre, front −Y. Evaluated W/D/H 1.250 / 0.400 / 1.900. Cupboard +90 mm, each opening +20 mm. Extended posts, lining, door frames, blind panels and reliefs locally; adjusted wood UVs for length. Pull pairs moved up 45 mm, upper hinges 90 mm. Crown translated 150 mm, retaining 325 mm from lintel underside to apex. Hardware, plaques, bevel settings and materials retained. No global scaling.

| Row | Deck Z | Dragonfire origin Z | Ceiling Z | Clear height |
|---|---:|---:|---:|---:|
| Bottom | 0.640 | 0.720 | 0.935 | 0.295 |
| Middle | 0.960 | 1.040 | 1.255 | 0.295 |
| Upper | 1.280 | 1.360 | 1.575 | 0.295 |

All rows: Y −0.080; X −0.420, −0.210, 0, +0.210, +0.420. Three-stock view uses X 0 only. 1.050 clear width; 170 mm square envelopes leave 40 mm between, 20 mm each end, 16 mm front and 153 mm rear. [Unscaled stock measurements](../apothecary_stage1/README.md): Dragonfire 160 mm high leaves 135 mm; maximum randomized preview bottle 273 mm leaves 22 mm. Static clearance, not insertion or reach test.

[1.5 m · three](review/eye3_1.5.png) / [fifteen](review/eye15_1.5.png) · [3 m · three](review/eye3_3.png) / [fifteen](review/eye15_3.png). Same 1.70 m eye, 0.92 m aim height, 75° vertical FOV, 1920 × 1080. All rows visible. Shelf lettering still small at distance.

Fresh Blender 5.3.1 reopen: `blender -b Apothecary_190.blend --python-exit-code 1 -P check.py` from this directory. PASS: evaluated envelope, deck heights, support and 15 full-height clearance boxes, mesh continuity, positive volumes, UV presence and packed images. 94,930 evaluated triangles, 9 materials.
