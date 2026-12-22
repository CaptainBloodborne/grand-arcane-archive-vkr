extends Node3D

@onready var shelves := get_tree().get_nodes_in_group("shelf")
@onready var total_items := get_tree().get_nodes_in_group("item").size()
@export_file("*.tscn") var end_scene: String

var game_time: int = 0
var _completion_tween: Tween

# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	game_time = Time.get_ticks_msec()
	get_tree().paused = false
	
	$Player.hint_changed.connect(func(t: String): $HUD/HintLabel.text = t)
	for shelf in shelves:
		shelf.completion_changed.connect(_on_shelf_completion_changed)
		for slot in shelf.slots:
			slot.contents_changed.connect(_update_progress)
	_update_progress()

func _update_progress() -> void:
	var sorted_items := 0
	var completed_containers := 0
	for shelf in shelves:
		if shelf.is_complete:
			completed_containers += 1
		for slot in shelf.slots:
			if not slot.is_empty() and shelf.accepts_at(slot, slot.occupant.data):
				sorted_items += 1
	$HUD/Progress/ItemsLabel.text = "Items sorted: %d / %d" % [sorted_items, total_items]
	$HUD/Progress/ContainersLabel.text = "Containers completed: %d / %d" % [completed_containers, shelves.size()]

func _on_shelf_completion_changed(complete: bool) -> void:
	if complete:
		if _completion_tween:
			_completion_tween.kill()
		$HUD/CompletionLabel.show()
		_completion_tween = create_tween().set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
		_completion_tween.tween_interval(1.5)
		_completion_tween.tween_callback($HUD/CompletionLabel.hide)
	if shelves.all(func(s): return s.is_complete):
		_win()

# Called every frame. 'delta' is the elapsed time since the previous frame.
	
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("reload"):
		get_tree().reload_current_scene()

func _win():
	$HUD/WinLabel.visible = true
	process_mode = ProcessMode.PROCESS_MODE_ALWAYS
	$Player.process_mode = Node.PROCESS_MODE_PAUSABLE
	GameState.last_time_sec = (Time.get_ticks_msec() - game_time) / 1000.0
	get_tree().paused = true
	await get_tree().create_timer(1.5).timeout
	get_tree().paused = false
	get_tree().change_scene_to_file(end_scene)
	
