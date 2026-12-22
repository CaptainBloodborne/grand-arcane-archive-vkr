extends Control

@export_file("*.tscn") var game_scene: String
@export_file("*.tscn") var title_scene: String

# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	var label_text: String = $CenterContainer/VBoxContainer/Label.text
	$CenterContainer/VBoxContainer/Label.text = label_text + "You finished in %s seconds" % GameState.last_time_sec
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	%PlayAgainButton.grab_focus()

func _on_play_again_button_pressed() -> void:
	get_tree().change_scene_to_file(game_scene)

func _on_title_button_pressed() -> void:
	get_tree().change_scene_to_file(title_scene)
