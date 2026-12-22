extends Node3D
## Small sorting playtest. Spawn locations are authored; item assignment is shuffled.
const ITEM_SCENE := preload("res://scenes/item.tscn")
const POTIONS := [preload("res://data/items/potion_fire.tres"), preload("res://data/items/potion_frost.tres"), preload("res://data/items/potion_nature.tres")]
const POTION_MODELS := [preload("res://staging/items/potions/potion_fire.tscn"), preload("res://staging/items/potions/potion_frost.tscn"), preload("res://staging/items/potions/potion_nature.tscn")]
@export var spawn_seed: int = -1
var items: Array[Item] = []
var slots: Array[Node] = []
var homes: Dictionary = {}
var sorted_count := 0
var complete := false

func _ready() -> void:
	for row in $SortingRows.get_children():
		for slot in row.get_node("Slots").get_children():
			slots.append(slot)
			slot.contents_changed.connect(_update_progress)
	$Player.hint_changed.connect(func(text: String): $SortingHUD/Hint.text = text)
	var points := $SpawnPoints.get_children()
	assert(points.size() >= 9 and slots.size() == 9)
	var rng := RandomNumberGenerator.new()
	if spawn_seed >= 0:
		rng.seed = spawn_seed
	for i in range(points.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var swap: Node = points[i]
		points[i] = points[j]
		points[j] = swap
	for i in range(9):
		var item := ITEM_SCENE.instantiate() as Item
		item.data = POTIONS[i / 3].duplicate()
		item.data.size = Vector3(.13,.26,.13)
		item.data.model = POTION_MODELS[i / 3]
		item.name = "Potion_%d" % i
		item.freeze = true
		$Items.add_child(item)
		item.collision.position = Vector3.ZERO
		item.global_position = points[i].global_position + Vector3(0,item.size.y / 2,0)
		item.home_parent = $Items
		items.append(item)
		homes[item] = item.global_transform
		# Match authored visual to Item's existing +/-5% size variation.
		item.get_node("PotionVisual").scale = item.size / Vector3(.13,.26,.13)
	_update_progress()

func _update_progress() -> void:
	sorted_count = 0
	for slot in slots:
		if not slot.is_empty() and slot.rule.accepts(slot.occupant.data):
			sorted_count += 1
	complete = sorted_count == 9
	$SortingHUD/Progress.text = "Shop ready! All 9 potions sorted. R: reshuffle" if complete else "Restore the apothecary: %d / 9 potions sorted" % sorted_count

func recover_loose_items() -> void:
	# Recover only loose items, never disrupt held items or completed placements.
	for item in items:
		if item.is_held or item.get_parent().is_in_group("slot"):
			continue
		item.freeze = true
		item.linear_velocity = Vector3.ZERO
		item.angular_velocity = Vector3.ZERO
		item.global_transform = homes[item]
		item.reset_physics_interpolation()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("reload"):
		get_tree().reload_current_scene()
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_H:
		recover_loose_items()
