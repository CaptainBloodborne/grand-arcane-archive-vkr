extends "res://staging/environment/nexus/meridian_nexus_stage4_review.gd"

func _enter_tree() -> void:
	super()
	# Remove inherited visuals before their scripts start. Keep Stage 4 collision and mosaic.
	$Monument.free()
	$Context/Armillary.free()
	$ReviewHUD/Title.text = "MERIDIAN NEXUS · STAGE 6\nRUNTIME MATERIALS"
	$ReviewHUD/Note.text = "Static review only · Stage 5 Revision 1"
