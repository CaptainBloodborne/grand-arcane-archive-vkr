# Elemental Cuirasses

Four static, human-scale armour models for a shop display or inventory inspection view. Each GLB contains its geometry, metal finishes, crystal and emissive rune inlays.

## Godot 4

1. Copy the entire `elemental_cuirass` folder into your project and let Godot import the four GLBs.
2. Drag `ElementalCuirass.tscn` into your shop scene. Select its root and choose **Element** in the Inspector.
3. When a crafting recipe resolves, set that same property on the instantiated cuirass. For example, if your recipe used water magic, use the following line in your crafting code (adjust the node path for your scene).

```gdscript
$ElementalCuirass.element = $ElementalCuirass.Element.WATER
```

The available values are FIRE, WATER, EARTH and AIR. You can also use any GLB directly or import one into Blender for editing. Named mesh components group the pauldrons, seal, gorget, waist defence and body plates.

These are static props. A wearable version will need fitting to your character and attachment or skinning to its skeleton. The materials use mesh geometry and emission for the runes. Visible bloom depends on your scene's rendering settings.
