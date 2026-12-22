# Clean backing — Godot runtime evidence

**Result:** Two broken vertical lines visible in [before](01_Before_close.png) are absent in [matched after](02_After_close.png). All nine corrected backing faces read as continuous teal at close, normal, across-room and oblique distances in both arcade variants. No recurring stripe or flash visible in sampled moving frames. Plaque, dividers, decks, and perimeter trim remain visible.

| Coverage | Glazed | Blind |
| --- | --- | --- |
| Full bookcase, normal standing view | [Front](03_Full_bookcase_glazed.png) | [Front](03_Full_bookcase_blind.png) |
| Across room, including upper arcade | [Front](04_Across_room_glazed.png) | [Front](04_Across_room_blind.png) |
| Oblique, from viewer’s left | [Left](05_Oblique_left_glazed.png) | [Left](05_Oblique_left_blind.png) |
| Oblique, from viewer’s right | [Right](05_Oblique_right_glazed.png) | [Right](05_Oblique_right_blind.png) |
| One close-up per opening, arranged in shelf order | [Nine views](06_Nine_close_glazed.png) | [Nine views](06_Nine_close_blind.png) |
| Continuous lateral camera sweep, 96 rendered frames at 24 fps playback | [Motion](07_Moving_glazed.mp4) | [Motion](07_Moving_blind.mp4) |

**Method:** Godot 4.7.2 Forward+, Vulkan, AMD Radeon RX 9070 XT, 1440 × 900. Loaded `res://scenes/previews/meridian_upper_arcade.tscn` into a graphical game process using a temporary external runner. Repositioned existing player camera, hid review HUD; unchanged lights, materials and room. Compared separate launches before re-export and after reimport. Both middle-center frames use world eye `(0, 1.24, 1.12)`, focus `(0, 1.18, 0.31)`, FOV 48°. Captured viewport after draw; six rendered frames to settle stills. Normal and room views use eye height 1.70 m, Z 3.25 and 7.80 m respectively. Verified selected variant and mutually exclusive insert visibility before each series. Close sheets are reduced to 50% per tile; motion clips encode consecutive viewport captures. Motion inspection sampled 9 spaced frames per variant including endpoints.

Shelf GLB SHA-256 before: `b03cf06ad246ca7fd577ae19e548d88bd6eb05593b6757ffc311979b93399355`; after: `983bad53ddee9d6715697e789440cb042a81d0810890c02d28af913823adb268`.

**Limits:** Isolated static preview, one renderer/GPU, controlled camera. No claim about every frame on other systems, controller reach, placement/retrieval, production scenes, or frame-rate cost. No saved scene/script edits. Human review approved the corrected back panels; arcade variants and production integration are outside that approval.
