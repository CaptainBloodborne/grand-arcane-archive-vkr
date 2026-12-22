extends Control

@export_file("*.tscn") var game_scene: String

# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	%PlayButton.grab_focus()

func _on_play_button_pressed() -> void:
	get_tree().change_scene_to_file(game_scene)


func _on_quit_button_pressed() -> void:
	get_tree().quit()
