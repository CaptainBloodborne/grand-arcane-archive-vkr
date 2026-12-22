# Gameplay status

2026-12-17 — Stage 1 named apothecary cabinets: owner authorized isolated implementation and verification only. [Review scene](../staging/gameplay/sorting/apothecary_sorting.tscn) implemented; [headless evidence and limitations](reviews/gameplay/apothecary_sorting/TECHNICAL_REPORT.md). Owner playtest and acceptance pending. No production integration.

## Current scope · after Fire integration (34d8969)

[Asset index, path map and verification](asset-index.md). Apothecary gameplay is complete and owner-approved. [The live hall](../scenes/main.tscn) uses the Fire cabinet with three recipes of five bottles, neutral placement preview and reversible completion (45 items, 45 slots, 15 containers). Nature and Frost retain three slots each. The original 1.1–1.3 trials remain separate in `staging/gameplay/`. Inventory is the next checkpoint. Weapon Rack review is approved; the live hall still uses `scenes/shelf_weapon.tscn`. Earlier review paths are historical. Owner selected six-station tabletop sandbox; original seven-station scatter trial preserved in `staging/environment/nexus/receiving_hall_seven_stations.tscn` (Nexus review dependency).
