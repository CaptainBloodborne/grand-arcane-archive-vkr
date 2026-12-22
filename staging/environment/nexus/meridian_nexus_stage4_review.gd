extends Node3D
## Isolated Stage 4 hall-integration host. Production scenes, sorting gameplay,
## global lighting and the approved Stage 3.1 Nexus asset are intentionally untouched.
##
## The temporary Stage 3 display plinths and review pillars are absent. The
## production StoneStair is relocated to the north side of the hall with its
## 3.4 m x 3.2 m shaft centred on X = 0, Z = -11.25 m, still descending north.
## The gallery deck sits 2.875 m above the hall floor, so the stair arch is
## lowered to keep 0.25 m of clearance. The crypt west wall is jogged west at the
## stair bay and the crypt back wall is rebuilt with a doorway into an L-shaped
## basement landing that turns east around the bottom of the stair.

const STAIR_ROOT := Vector3(0.0, 0.0, -9.65)
const ARCH_POST_Y := 1.2
const ARCH_LINTEL_Y := 2.4

## Blockout parts superseded by the approved Stage 3 GLB. The blockout foundation
## collision body is preserved; only its visual shell is hidden.
const HIDDEN_CONTEXT := [
	"Foundation/OctagonalPlinth",
	"Pedestal",
	"Armillary/CelestialGlobe",
	"Armillary/GlobeEquator",
	"Armillary/PolarSpindle",
]


func _enter_tree() -> void:
	# The sandbox packages its desk, overhead instrument, lamp and collider together.
	# Remove this instance before child scripts, animation or physics start.
	var table := get_node_or_null("Hall/Table")
	if table != null:
		table.free()

	for path in HIDDEN_CONTEXT:
		var node := get_node_or_null("Context/" + path)
		if node != null:
			node.visible = false

	# The north slab is replaced by Stage4Architecture/Floor, which keeps the same
	# surface with the relocated stair opening cut out of it.
	var north_floor := get_node_or_null("Hall/GrandHall/NorthFloor") as CSGBox3D
	if north_floor != null:
		north_floor.visible = false
		north_floor.use_collision = false

	# The crypt west and back walls are replaced by Stage4Architecture/CryptShell,
	# which jogs around the stair bay and opens a doorway to the new landing.
	for path in ["Hall/Crypt/WestWall", "Hall/Crypt/BackWall"]:
		var wall := get_node_or_null(path) as CSGBox3D
		if wall != null:
			wall.visible = false
			wall.use_collision = false


func _ready() -> void:
	_relocate_stair()
	_apply_review_hud()


func _relocate_stair() -> void:
	var stair := get_node_or_null("Hall/Crypt/StoneStair") as StaticBody3D
	if stair == null:
		push_error("Stage 4 review: Hall/Crypt/StoneStair is missing")
		return

	stair.position = STAIR_ROOT
	stair.rotation = Vector3.ZERO

	# The stair's north parapet used to guard the far edge of the old floor slot.
	# The relocated shaft ends at the hall wall, so the wall guards that edge and
	# the rim would otherwise float inside the stairwell.
	for path in ["ParapetNorth", "ParapetNorth/CapNorth"]:
		var node := stair.get_node_or_null(path) as Node3D
		if node != null:
			node.visible = false
	var north_guard := stair.get_node_or_null("NorthRimGuard") as CollisionShape3D
	if north_guard != null:
		north_guard.disabled = true

	# Lower the arch to clear the gallery deck underside at Y = 2.875 m. The
	# lintel top becomes 2.625 m, leaving 0.25 m of headroom.
	for path in ["ArchPostL", "ArchPostR"]:
		var post := stair.get_node_or_null(path) as MeshInstance3D
		if post != null:
			post.position.y = ARCH_POST_Y
	var lintel := stair.get_node_or_null("ArchLintel") as MeshInstance3D
	if lintel != null:
		lintel.position.y = ARCH_LINTEL_Y
	var sign := stair.get_node_or_null("ArchLintel/Sign") as Label3D
	if sign != null:
		sign.position = Vector3(0.0, 0.32, 0.27)
	var light := stair.get_node_or_null("EntranceLight") as OmniLight3D
	if light != null:
		light.position = Vector3(0.0, 1.8, 0.6)

	# Keep the invisible arch guards aligned with the lowered visual arch.
	for path in ["ArchPostGuardL", "ArchPostGuardR"]:
		var guard := stair.get_node_or_null(path) as CollisionShape3D
		if guard != null:
			guard.position.y = ARCH_POST_Y
	var lintel_guard := stair.get_node_or_null("LintelGuard") as CollisionShape3D
	if lintel_guard != null:
		lintel_guard.position.y = ARCH_LINTEL_Y


func _apply_review_hud() -> void:
	var hud := get_node_or_null("ReviewHUD") as CanvasLayer
	if hud != null:
		hud.visible = true


func set_review_hud_enabled(enabled: bool) -> void:
	var hud := get_node_or_null("ReviewHUD") as CanvasLayer
	if hud != null:
		hud.visible = enabled


## Clean-presentation switch for presentation renders: hides the gameplay HUD,
## the review placard and the scattered stock without touching architecture,
## collision, the Nexus or the sorting stations.
func set_clean_presentation(enabled: bool) -> void:
	for path in ["Hall/HUD", "ReviewHUD"]:
		var node := get_node_or_null(path) as CanvasLayer
		if node != null:
			node.visible = not enabled
	var items := get_node_or_null("Hall/Items") as Node3D
	if items != null:
		items.visible = not enabled
	# Gameplay station labels are review clutter in architectural renders. The
	# stair's SEALED RELIQUARY sign is authored on the stair itself and stays.
	var stations := get_node_or_null("Hall/Stations") as Node3D
	if stations != null:
		for node in stations.find_children("*", "Label3D", true, false):
			(node as Label3D).visible = not enabled


func get_stair() -> StaticBody3D:
	return get_node_or_null("Hall/Crypt/StoneStair") as StaticBody3D


func _unhandled_key_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	if event.keycode == KEY_H:
		var hud := get_node_or_null("ReviewHUD") as CanvasLayer
		if hud != null:
			hud.visible = not hud.visible
			get_viewport().set_input_as_handled()
