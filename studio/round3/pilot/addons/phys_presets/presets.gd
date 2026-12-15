class_name PhysPresets
extends RefCounted
## Material presets for phys-presets sheets. Pick one by name; override any field per object.
## Units: SI. Compliance is XPBD compliance (metres per newton; 0 = perfectly stiff). Areal density in kg/m².
##   stretch / shear / bend : compliance of the grid's edge, diagonal and skip-one constraints
##   density                : areal density (sets each particle's mass from its share of the sheet's area)
##   aero                   : quadratic air drag across the sheet (about 0.5 x air density x drag coefficient)
##   aero_tangent           : drag along the sheet (much smaller)
##   damping                : velocity loss per second (numerical calm, not air)
##   friction / restitution : contact with floors
##   shape_match            : 0..1, pull toward the best-fit rigid pose each substep (1 = a rigid body)
##   substeps               : solver substeps per frame (more = stiffer and more stable, slower)

const ALL := {
	"paper": {
		"about": "thin printed paper (dictionary pages, about 40 g/m²): does not stretch, bends easily, floats on air",
		"stretch": 0.0, "shear": 0.0, "bend": 0.08, "density": 0.045, "aero": 0.45, "aero_tangent": 0.02,
		"damping": 0.6, "friction": 0.5, "restitution": 0.0, "shape_match": 0.0, "substeps": 10,
	},
	"card": {
		"about": "thin card or a book cover board: does not stretch, bends a little (a light pull toward its rigid pose adds the stiffness that one solver pass per substep cannot carry along the sheet)",
		"stretch": 0.0, "shear": 0.0, "bend": 0.0005, "density": 0.35, "aero": 0.4, "aero_tangent": 0.02,
		"damping": 0.5, "friction": 0.6, "restitution": 0.05, "shape_match": 0.008, "substeps": 12,
	},
	"cloth": {
		"about": "cotton cloth: stretches slightly, folds and drapes, heavy for its stiffness",
		"stretch": 0.0005, "shear": 0.01, "bend": 20.0, "density": 0.15, "aero": 0.3, "aero_tangent": 0.03,
		"damping": 0.8, "friction": 0.8, "restitution": 0.0, "shape_match": 0.0, "substeps": 8,
	},
	"rubber": {
		"about": "a rubber sheet: stretches, springs back, bounces",
		"stretch": 0.002, "shear": 0.002, "bend": 0.05, "density": 1.2, "aero": 0.05, "aero_tangent": 0.0,
		"damping": 0.25, "friction": 0.9, "restitution": 0.55, "shape_match": 0.0, "substeps": 10,
	},
	"rigid": {
		"about": "a rigid plate (a tile, a card held flat, a book board): moves and tumbles as one body",
		"stretch": 0.0, "shear": 0.0, "bend": 0.0, "density": 2.0, "aero": 0.05, "aero_tangent": 0.0,
		"damping": 0.1, "friction": 0.6, "restitution": 0.3, "shape_match": 1.0, "substeps": 6,
	},
}


static func get_preset(name: String, overrides: Dictionary = {}) -> Dictionary:
	if not ALL.has(name):
		push_error("phys-presets: no preset '%s' (have %s)" % [name, ", ".join(ALL.keys())])
		return {}
	var d: Dictionary = ALL[name].duplicate()
	d.merge(overrides, true)
	d["name"] = name
	return d
