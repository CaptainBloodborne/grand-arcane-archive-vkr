@tool
extends Label3D
## Three presentation fields on one Sign. Eligibility still belongs to ShelfRule.
const INK := Color("391b10")
const COMPLETE := Color("126136")
const SWORD := "res://staging/containers/weapon_rack/models/emblem_weapon_sword.glb"
const SCHOOLS := {
	ItemData.Element.FIRE: "res://staging/containers/weapon_rack/models/emblem_element_fire.glb",
	ItemData.Element.FROST: "res://staging/containers/weapon_rack/models/emblem_element_frost.glb",
	ItemData.Element.NATURE: "res://staging/containers/weapon_rack/models/emblem_element_nature.glb",
	ItemData.Element.ARCANE: "res://staging/containers/weapon_rack/models/emblem_element_arcane.glb",
}
# Keep the serialized type values used by the comparison scene.
enum Mark { NONE = 0, SWORD = 2, SPEAR = 3, STAFF = 4 }
@export var display_label := "Weapons":
	set(value):
		display_label = value
		refresh()
@export var type_mark := Mark.NONE:
	set(value):
		type_mark = value
		refresh()
@export var school := ItemData.Element.NONE:
	set(value):
		school = value
		refresh()

func _ready() -> void:
	var rack := get_parent()
	if not Engine.is_editor_hint():
		rack.ready.connect(refresh, CONNECT_ONE_SHOT)
		if not rack.completion_changed.is_connected(_ink):
			rack.completion_changed.connect(_ink)
	refresh()

func _ink(done: bool) -> void:
	modulate = COMPLETE if done else INK
	for part in get_children():
		if not part.has_meta("mark"):
			continue
		for i in part.mesh.get_surface_count():
			var material: StandardMaterial3D = part.mesh.surface_get_material(i)
			var green := COMPLETE if i == 0 else Color("97d586")
			material.albedo_color = green if done else material.get_meta("pigment")

func refresh() -> void:
	if not is_node_ready():
		return
	var caption := display_label.strip_edges().replace("\n", " ")
	var rack := get_parent()
	if caption.is_empty():
		caption = "Weapons" if Engine.is_editor_hint() or rack.rule == null else rack.rule.label()
	var left := _set_mark("WeaponSymbol", type_mark, -0.151)
	var right := _set_mark("ElementSymbol", school, 0.151)
	text = caption
	var width := 0.214 if left or right else 0.346
	var advance := font.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	pixel_size = minf(0.00079, width / maxf(advance, 1))
	offset = Vector2.ZERO
	_ink(not Engine.is_editor_hint() and rack.is_complete)

func _set_mark(node_name: String, mark: int, x: float) -> bool:
	var old := get_node_or_null(node_name)
	if old:
		if old.get_meta("mark") == mark:
			return true
		old.free()
	if mark == 0:
		return false
	var mesh := ArrayMesh.new()
	if node_name == "WeaponSymbol":
		match mark:
			Mark.SWORD:
				_project(mesh, SWORD, 0.069, true)
			Mark.SPEAR, Mark.STAFF:
				_paint(mesh, _study(mark == Mark.STAFF), INK)
	else:
		_project(mesh, SCHOOLS.get(mark, ""), 0.080, false)
	if mesh.get_surface_count() == 0:
		push_warning("Missing %s mapping %d; keeping caption." % [node_name, mark])
		return false
	var symbol := MeshInstance3D.new()
	symbol.name = node_name
	symbol.position.x = x
	symbol.mesh = mesh
	symbol.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	symbol.set_meta("mark", mark)
	add_child(symbol)
	return true

func _paint(mesh: ArrayMesh, points: PackedVector3Array, pigment: Color) -> void:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.set_meta("pigment", pigment)
	mesh.surface_set_material(mesh.get_surface_count() - 1, material)

# Keep split flame, leaf vein and star centre registered in one flattened emblem.
func _project(mesh: ArrayMesh, path: String, height: float, blade: bool) -> void:
	if path.is_empty() or not ResourceLoader.exists(path):
		return
	var scene := load(path) as PackedScene
	if not scene:
		return
	var model := scene.instantiate() as Node3D
	var layers := []
	var bounds := AABB()
	for part in model.find_children("*", "MeshInstance3D", true, false):
		var xf: Transform3D = part.transform
		var parent := part.get_parent()
		while parent != model:
			xf = parent.transform * xf
			parent = parent.get_parent()
		var faces: PackedVector3Array = xf * part.mesh.get_faces()
		if layers.is_empty():
			bounds = AABB(faces[0], Vector3.ZERO)
		for point in faces:
			bounds = bounds.expand(point)
		layers.append([faces, part.get_active_material(0).albedo_color])
	model.free()
	for i in layers.size():
		var points: PackedVector3Array = layers[i][0]
		for j in points.size():
			var p := (points[j] - bounds.get_center()) * (height / bounds.size.y)
			points[j] = Vector3(p.x, p.y, i * 0.00012)
		_paint(mesh, points, INK if blade else layers[i][1])

# Provisional spearhead and forked staff in mm.
func _study(staff: bool) -> PackedVector3Array:
	var shape := PackedVector2Array([Vector2(-4,-46), Vector2(4,-46), Vector2(4,16), Vector2(12,12), Vector2(0,48), Vector2(-12,12), Vector2(-4,16)])
	if staff:
		shape = PackedVector2Array([Vector2(-4,-46), Vector2(4,-46), Vector2(4,18), Vector2(15,30), Vector2(10,46), Vector2(5,31), Vector2(-5,31), Vector2(-10,46), Vector2(-15,30), Vector2(-4,18)])
	var points := PackedVector3Array()
	for index in Geometry2D.triangulate_polygon(shape):
		var p := shape[index].rotated(-0.56) * 0.001
		points.append(Vector3(p.x, p.y, 0))
	return points
