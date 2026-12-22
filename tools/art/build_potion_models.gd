extends SceneTree
## Author three reusable native Godot models; no generation credits or new dependencies.
const OUT := "res://staging/items/potions/"

func material(color: Color, roughness: float, metal: float = 0.0) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = roughness
	mat.metallic = metal
	return mat

func part(root_node: Node3D, title: String, mesh: Mesh, at: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = title
	node.mesh = mesh
	node.position = at
	root_node.add_child(node)
	node.owner = root_node
	return node

func lathe(profile: Array[Vector2], sides: int, faceted: bool) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_smooth_group(-1 if faceted else 0)
	for row in range(profile.size()-1):
		for side in range(sides):
			var a := TAU * side / sides
			var b := TAU * (side+1) / sides
			var low := profile[row]
			var high := profile[row+1]
			var points := [Vector3(low.x*cos(a),low.y,low.x*sin(a)),Vector3(low.x*cos(b),low.y,low.x*sin(b)),Vector3(high.x*cos(a),high.y,high.x*sin(a)),Vector3(high.x*cos(b),high.y,high.x*sin(b))]
			# Godot front faces use clockwise winding.
			for index in [0,1,2,1,3,2]:
				tool.add_vertex(points[index])
	tool.generate_normals()
	return tool.commit()

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	var brass := material(Color(.55,.32,.09),.32,.7)
	var cork := material(Color(.28,.12,.045),.95)
	var parchment := material(Color(.77,.62,.36),.9)
	var titles := ["Fire","Frost","Nature"]
	var colors := [Color(.52,.075,.025),Color(.065,.28,.52),Color(.055,.28,.085)]
	var profiles: Array[Array] = [
		[Vector2(.001,-.13),Vector2(.035,-.13),Vector2(.054,-.11),Vector2(.065,-.065),Vector2(.062,-.025),Vector2(.047,.025),Vector2(.025,.055),Vector2(.023,.09),Vector2(.028,.095),Vector2(.028,.108),Vector2(.001,.108)],
		[Vector2(.001,-.13),Vector2(.052,-.13),Vector2(.065,-.115),Vector2(.065,.018),Vector2(.035,.057),Vector2(.022,.067),Vector2(.022,.095),Vector2(.027,.095),Vector2(.027,.108),Vector2(.001,.108)],
		[Vector2(.001,-.13),Vector2(.032,-.13),Vector2(.059,-.11),Vector2(.065,-.08),Vector2(.054,-.02),Vector2(.036,.035),Vector2(.021,.07),Vector2(.021,.095),Vector2(.027,.095),Vector2(.027,.108),Vector2(.001,.108)]
	]
	for i in range(3):
		var path: String = OUT + "potion_" + titles[i].to_lower() + ".tscn"
		if FileAccess.file_exists(path):
			push_error("Refusing to replace existing model: " + path)
			quit(1)
			return
		var model := Node3D.new()
		model.name = "PotionVisual"
		var profile: Array[Vector2] = []
		profile.assign(profiles[i])
		var body := lathe(profile,8 if i == 1 else 32,i == 1)
		# ponytail: opaque glazed bottles avoid transparent sorting artifacts; add glass/liquid after art approval.
		body.surface_set_material(0,material(colors[i],.23 if i != 1 else .3))
		part(model,"Bottle",body)
		for y in [.081,.103]:
			var collar := CylinderMesh.new()
			collar.top_radius = .029
			collar.bottom_radius = .029
			collar.height = .009
			collar.material = brass
			part(model,"BrassCollar"+str(y),collar,Vector3(0,y,0))
		var stopper := CylinderMesh.new()
		stopper.top_radius = .021
		stopper.bottom_radius = .019
		stopper.height = .024
		stopper.material = cork
		part(model,"Cork",stopper,Vector3(0,.118,0))
		var plaque := BoxMesh.new()
		plaque.size = Vector3(.065,.052,.008)
		plaque.material = parchment
		part(model,"LabelPlate",plaque,Vector3(0,-.06,.061))
		var text := Label3D.new()
		text.name = "ElementLabel"
		text.text = titles[i].to_upper()
		text.font_size = 48
		text.pixel_size = .00029
		text.position = Vector3(0,-.06,.066)
		text.modulate = Color(.1,.045,.02)
		text.outline_size = 0
		model.add_child(text)
		text.owner = model
		var packed := PackedScene.new()
		assert(packed.pack(model) == OK)
		assert(ResourceSaver.save(packed,path) == OK)
		print("SAVED ",path," body triangles=",body.get_faces().size()/3)
		model.free()
	quit()
