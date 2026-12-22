extends Node
# Headless test: godot --headless --path . res://tests/smoke.tscn
var failed := false

func check(cond: bool, msg: String) -> void:
	print(("ok   " if cond else "FAIL ") + msg)
	if not cond:
		failed = true

func _ready() -> void:
	var tree := get_tree()
	var main: Node = load("res://scenes/main.tscn").instantiate()
	tree.root.add_child.call_deferred(main)
	await tree.create_timer(1.0).timeout

	var items := tree.get_nodes_in_group("item")
	var shelves := tree.get_nodes_in_group("shelf")
	var slots := tree.get_nodes_in_group("slot")
	check(items.size() == 45, "45 items spawned (%d)" % items.size())
	check(shelves.size() == 15, "15 shelves/pedestals/stands (%d)" % shelves.size())
	check(slots.size() == 45, "45 slots total (%d)" % slots.size())
	check(main.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: 0 / 45", "initial sorted item counter")
	check(main.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: 0 / 15", "initial container counter")

	var completion_label: Label = main.get_node("HUD/CompletionLabel")
	check(not completion_label.visible, "completion notification initially hidden")

	# size classes: a weapon does not fit a potion slot, a potion fits a weapon slot
	var weapon: Item = items.filter(func(i): return i.data.category == ItemData.Category.WEAPON)[0]
	var potion: Item = items.filter(func(i): return i.data.category == ItemData.Category.POTION)[0]
	var small_slot = tree.get_nodes_in_group("shelf").filter(func(s): return s.slot_size == ItemData.SizeClass.SMALL)[0].slots[0]
	var long_slot = tree.get_nodes_in_group("shelf").filter(func(s): return s.slot_size == ItemData.SizeClass.LONG)[0].slots[0]
	check(not small_slot.accepts(weapon), "weapon rejected by small slot")
	check(small_slot.accepts(potion), "potion accepted by small slot")
	check(long_slot.accepts(potion), "potion accepted by long slot")

	# Multi-property and new category unit tests
	var it_sword: ItemData = load("res://data/items/weapon_fire.tres")
	var it_potion_fire: ItemData = load("res://data/items/potion_fire.tres")
	var it_tome_frost: ItemData = load("res://data/items/tome_frost.tres")
	var it_shield: ItemData = load("res://data/items/armor_frost.tres")
	var it_orb_fire: ItemData = load("res://data/items/artifact_fire.tres")
	var it_orb_arcane: ItemData = load("res://data/items/artifact_arcane.tres")

	var r_fire: ShelfRule = load("res://data/rules/rule_element_fire.tres")
	var r_vault: ShelfRule = load("res://data/rules/rule_legendary_vault.tres")
	var r_arcane: ShelfRule = load("res://data/rules/rule_arcane_relics.tres")

	check(r_fire.accepts(it_sword) and r_fire.accepts(it_potion_fire) and r_fire.accepts(it_orb_fire), "Elemental rule accepts Fire items across categories")
	check(not r_fire.accepts(it_tome_frost), "Elemental rule rejects Frost item")

	check(not r_vault.accepts(it_sword), "Legendary vault rejects Rarity 1 sword")
	check(r_vault.accepts(it_shield) and r_vault.accepts(it_orb_fire) and r_vault.accepts(it_orb_arcane), "Legendary vault accepts Rarity 3+ items")

	check(r_arcane.accepts(it_orb_arcane), "Composite rule accepts Artifact + Arcane")
	check(not r_arcane.accepts(it_orb_fire), "Composite rule rejects Artifact + Fire")

	# Exercise reversible completion through real placement and pickup signals.
	var progress_label: Label = main.get_node("HUD/Progress/ContainersLabel")
	var container = shelves.filter(func(s): return s.name.begins_with("ShelfTome"))[0]
	var sign: Label3D = container.get_node("Sign")
	var sign_scale := sign.scale
	var matching: Array = items.filter(func(i): return container.accepts_at(container.slots[0], i.data) and container.slots[0].accepts(i))
	for k in range(container.slots.size() - 1):
		container.slots[k].place(matching[k])
	check(progress_label.text == "Containers completed: 0 / 15", "partial completion does not increment container HUD")
	check(not completion_label.visible, "partial completion does not celebrate")
	var last_slot = container.slots[-1]
	var last_item: Item = matching[container.slots.size() - 1]
	last_slot.place(last_item)
	check(progress_label.text == "Containers completed: 1 / 15", "completion increments container HUD")
	check(completion_label.visible and completion_label.text == "Container Restored!", "completion shows exact notification")
	var first_notification: Tween = main._completion_tween
	first_notification.pause()
	first_notification.custom_step(1.0)
	var first_pulse: Tween = container._pulse_tween
	first_pulse.pause()
	first_pulse.custom_step(0.15)
	await tree.create_timer(0.3).timeout # Let item snap finish before pickup.
	var hold_point: Node3D = main.get_node("Player/Camera3D/HoldPoint")
	last_item.pick_up(hold_point)
	check(progress_label.text == "Containers completed: 0 / 15", "pickup decrements completed container HUD")
	check(not first_pulse.is_valid() and sign.scale == sign_scale, "removal cancels pulse and restores exact authored scale")
	check(main._completion_tween == first_notification, "removal does not restart notification")
	last_slot.place(last_item)
	check(progress_label.text == "Containers completed: 1 / 15", "replacement increments container HUD again")
	check(completion_label.visible and not first_notification.is_valid(), "re-completion replaces previous notification tween")
	var refreshed_notification: Tween = main._completion_tween
	refreshed_notification.pause()
	refreshed_notification.custom_step(0.75)
	check(completion_label.visible, "refreshed notification survives original expiry")
	container._check_completion()
	check(main._completion_tween == refreshed_notification, "unchanged completion does not restart feedback")
	refreshed_notification.custom_step(1.0)
	check(not completion_label.visible, "notification expires after refreshed lifetime")
	await tree.create_timer(0.6).timeout
	check(sign.scale == sign_scale and sign.modulate == Color.GREEN, "pulse ends at exact baseline and keeps completed color")
	last_item.pick_up(hold_point)
	check(not completion_label.visible and sign.modulate == Color.WHITE, "removal after expiry does not celebrate and restores white")
	last_slot.place(last_item)
	check(completion_label.visible, "re-completion after expiry celebrates again")
	# Real elapsed time proves both effects process during the win-style pause.
	tree.paused = true
	await tree.create_timer(1.8).timeout
	check(not completion_label.visible, "notification expires while scene tree paused")
	check(sign.scale == sign_scale and not container._pulse_tween.is_running(), "sign pulse finishes while scene tree paused")
	tree.paused = false
	# Restore empty containers before existing wrong-item and full-win checks.
	for slot in container.slots:
		var item: Item = slot.occupant
		item.pick_up(hold_point)
		item.drop()
	check(progress_label.text == "Containers completed: 0 / 15", "cleanup restores initial container HUD")

	# wrong item on a shelf must not complete it
	var shelf = shelves[0]
	var wrong: Array = items.filter(func(i): return not shelf.accepts_at(shelf.slots[0], i.data) and shelf.slots[0].accepts(i))
	for k in shelf.slots.size():
		shelf.slots[k].place(wrong[k])
	await tree.create_timer(0.4).timeout
	check(not shelf.is_complete, "shelf with wrong items is NOT complete")
	check(main.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: 0 / 45", "wrong items do not increment sorted counter")
	check(main.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: 0 / 15", "wrong items do not increment container counter")

	# take them away, fill every shelf correctly
	for k in shelf.slots.size():
		shelf.slots[k].occupant.picked_up.emit()
	var pool := items.duplicate()
	for sh in shelves:
		var previous_notification: Tween = main._completion_tween
		for slot in sh.slots:
			var idx := pool.find_custom(func(i): return sh.accepts_at(slot, i.data) and slot.accepts(i))
			slot.place(pool[idx])
			pool.remove_at(idx)
		check(completion_label.visible and main._completion_tween != previous_notification and not previous_notification.is_valid(), "rapid container completion replaces notification: %s" % sh.name)
	await tree.create_timer(0.4).timeout
	var done := shelves.filter(func(s): return s.is_complete).size()
	check(done == shelves.size(), "all shelves complete (%d/%d)" % [done, shelves.size()])
	check(main.get_node("HUD/Progress/ItemsLabel").text == "Items sorted: 45 / 45", "final sorted item counter")
	check(main.get_node("HUD/Progress/ContainersLabel").text == "Containers completed: 15 / 15", "final container counter")
	check(main.get_node("HUD/WinLabel").visible, "win label shown")
	print("SMOKE ", "FAIL" if failed else "PASS")
	tree.quit(1 if failed else 0)
