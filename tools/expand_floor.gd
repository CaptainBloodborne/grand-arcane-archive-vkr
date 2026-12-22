extends SceneTree
# One-shot expansion of the saved layout; does not scale actors or furniture.
var scene: Node3D

func pos(path: String, value: Vector3) -> void:
	scene.get_node(path).position = value

func box(path: String, center: Vector3, size: Vector3) -> void:
	var n = scene.get_node(path)
	n.position = center
	n.size = size

func add_box(parent: Node, label: String, center: Vector3, size: Vector3, material: Material) -> void:
	var n = CSGBox3D.new()
	n.name = label
	n.position = center
	n.size = size
	n.material = material
	n.use_collision = true
	parent.add_child(n)
	n.owner = scene

func _initialize() -> void:
	scene = load("res://scenes/main.tscn").instantiate()
	assert(not scene.has_node("Architecture/Mezzanine/StairsToMezzanine"))
	if scene.get_node("Architecture/FloorCombiner/FloorMainSlab").size.x != 18:
		push_error("One-shot migration: requires the original 18m floor, not an already expanded scene.")
		scene.free()
		quit(1)
		return
	box("Architecture/FloorCombiner/FloorMainSlab", Vector3(0,-0.25,0), Vector3(36,0.5,36))
	box("Architecture/CeilingHigh", Vector3(0,7.2,0), Vector3(36,0.4,36))
	var wall_sets = [
		["WallSouthSideL","WallSouth","WallSouthSideR"],
		["WallArmoryLeft","WallArmoryBack","WallArmoryRight"],
		["WallTomeNorth","WallTomeBack","WallTomeSouth"],
		["WallApothecaryNorth","WallApothecaryBack","WallApothecarySouth"]]
	for side in 4:
		for i in 3:
			var t = -12.0 + i * 12.0
			var center = Vector3(t,3.5,17.8 if side == 0 else -17.8)
			var size = Vector3(12.0,7,0.4)
			if side >= 2:
				center = Vector3(-17.8 if side == 2 else 17.8,3.5,t)
				size = Vector3(0.4,7,12.0)
			box("Architecture/" + wall_sets[side][i], center, size)
	for suffix in ["NW","NE","SW","SE"]:
		var x = -9.2 if suffix.ends_with("W") else 9.2
		var z = -9.2 if suffix.begins_with("N") else 9.2
		pos("Architecture/Pillar"+suffix, Vector3(x,3.5,z))
		pos("SconcePillar"+suffix,Vector3(x,2.1,z + (0.8 if z < 0 else -0.8)))
	box("Architecture/ArchArmoryBeam", Vector3(0,6.2,-9.2),Vector3(18.4,0.6,0.5))
	box("Architecture/ArchTomeBeam", Vector3(-9.2,6.2,0),Vector3(0.5,0.6,18.4))
	box("Architecture/ArchApothecaryBeam", Vector3(9.2,6.2,0),Vector3(0.5,0.6,18.4))
	pos("Architecture/DoorwayFrame",Vector3(0,1.3,17.55))
	pos("Architecture/DoorInner",Vector3(0,1.2,17.25))
	# Retain the user's stair deletion; upstairs platforms are decorative only.
	box("Architecture/Mezzanine/WalkwayNorth",Vector3(0,3,-16),Vector3(35.2,0.25,3.2))
	box("Architecture/Mezzanine/WalkwayWest",Vector3(-16,3,0),Vector3(3.2,0.25,28.8))
	box("Architecture/Mezzanine/WalkwayEast",Vector3(16,3,0),Vector3(3.2,0.25,28.8))
	var bridge = scene.get_node("Architecture/Mezzanine/LandingBridge")
	bridge.get_parent().remove_child(bridge)
	bridge.free()
	for name in ["RailingNorth","RailingWestNorth","RailingWestSouth","RailingEast"]:
		var n = scene.get_node("Architecture/Mezzanine/"+name)
		n.mesh = n.mesh.duplicate()
		n.mesh.size.x = 35.2 if name == "RailingNorth" else (28.8 if name == "RailingEast" else 14.4)
		n.position = {"RailingNorth":Vector3(0,3.65,-14.4),"RailingWestNorth":Vector3(-14.4,3.65,-7.2),"RailingWestSouth":Vector3(-14.4,3.65,7.2),"RailingEast":Vector3(14.4,3.65,0)}[name]
	# Move the entire working basement assembly together, including its opening.
	pos("Architecture/BasementDungeon",Vector3(1.2,0,4.8))
	pos("BasementVaultZone",Vector3(1.2,0,4.8))
	pos("Architecture/FloorCombiner/CryptStairCutout",Vector3(5,-0.25,6.4))
	pos("Player",Vector3(0,1.05,12))
	pos("SortingTable",Vector3(0,0,0))
	pos("FoyerZone/ShopCounter",Vector3(5,0,13.5))
	pos("FoyerZone/Stool",Vector3(6.3,0,13.5))
	pos("FoyerZone/DeliveryCrate1",Vector3(-5,0,14))
	pos("FoyerZone/DeliveryCrate2",Vector3(-7,0,14))
	pos("FoyerZone/DeliveryBarrel1",Vector3(-5,0,11))
	pos("FoyerZone/DeliveryBarrel2",Vector3(-7,0,11))
	for i in 3:
		pos("ArmoryZone/ShelfWeapon"+str(i+1),Vector3(-5+i*5,0,-16.7))
		pos("ApothecaryZone/ShelfPotion"+str(i+1),Vector3(16.7,0,-6+i*6))
		pos("UpperArchiveZone/ShelfTome"+str(i+1),Vector3(-16.7,0,-6+i*6))
	pos("ArmoryZone/ArmorStand1",Vector3(-11,0,-16))
	pos("ArmoryZone/ArmorStand2",Vector3(11,0,-16))
	pos("ArmoryZone/ArmoryCrate1",Vector3(-12,0,-12))
	pos("ArmoryZone/AnvilBase",Vector3(12,0.35,-12))
	pos("ApothecaryZone/ApothecaryBarrel1",Vector3(16,0,11))
	pos("ApothecaryZone/ApothecaryCrate",Vector3(16,0,-11))
	pos("ArmoryZone/ArmoryLight",Vector3(0,5,-12))
	pos("ApothecaryZone/ApothecaryLight",Vector3(12,5,0))
	pos("UpperArchiveZone/ArchiveLight",Vector3(-12,2.5,0))
	for path in ["ArmoryZone/ArmoryLight","ApothecaryZone/ApothecaryLight","UpperArchiveZone/ArchiveLight"]:
		scene.get_node(path).omni_range = 15
	for x in [-10,0,10]:
		for z in [-12,0,12]:
			var lamp = OmniLight3D.new()
			lamp.name = "Fill_%s_%s" % [x,z]
			lamp.position = Vector3(x,5.8,z)
			lamp.light_color = Color(1,0.87,0.7)
			lamp.light_energy = 1.2
			lamp.omni_range = 12
			scene.add_child(lamp)
			lamp.owner = scene
	# A continuous trim emphasizes sealed wall/floor junctions.
	var mat = load("res://assets/production/shared/materials/timber_beam.tres")
	for z in [-17.55,17.55]:
		add_box(scene.get_node("Architecture"),"SkirtingZ"+str(z),Vector3(0,0.12,z),Vector3(35.2,0.24,0.12),mat)
	for x in [-17.55,17.55]:
		add_box(scene.get_node("Architecture"),"SkirtingX"+str(x),Vector3(x,0.12,0),Vector3(0.12,0.24,35.2),mat)
	var packed = PackedScene.new()
	assert(packed.pack(scene) == OK)
	assert(ResourceSaver.save(packed,"res://scenes/main.tscn") == OK)
	print("EXPANDED: floor 18x18 -> 36x36; furniture unscaled; deleted stairs preserved")
	scene.free()
	quit()
