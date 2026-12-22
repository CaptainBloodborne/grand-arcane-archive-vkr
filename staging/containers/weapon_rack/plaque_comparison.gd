extends Node3D
## Visual studies only. The left rack changes school; the other two stay fixed.
const EXAMPLES := [ItemData.Element.FIRE, ItemData.Element.FROST, ItemData.Element.NATURE, ItemData.Element.ARCANE]
var index := 0
var view := 0

func next_school() -> void:
	index = (index + 1) % EXAMPLES.size()
	$Sword/Sign.school = EXAMPLES[index]
	$Sword/Sign.display_label = ItemData.Element.keys()[EXAMPLES[index]].capitalize() + " Swords"

func next_view() -> void:
	view = (view + 1) % 7
	if view >= 4 or view == 0:
		next_school()
	var camera := $Camera3D as Camera3D
	var target := Vector3(0, 1.6, 4)
	if view != 0:
		target = [$Staff, $Spear, $Sword][mini(view, 3)-1].position + Vector3(0, 1.732, 4)
	var move := create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	move.tween_property(camera, "position", target, 0.55)
	move.tween_property(camera, "size", 3.28 if view == 0 else 0.55, 0.55)
