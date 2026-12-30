## Compiled variants of a shader (cloud batch 60). A shader that holds an old way and a new way, or parts that can be switched off,
## makes the GPU carry the code of every part, also of the parts that do not run: more registers, fewer pixels at work at once.
## Here the shader is compiled once for each set of parts in use, with TN_VARIANT and the names of those parts defined, so each
## variant holds only its own code. The shader itself decides what a name means; without TN_VARIANT it keeps every part, each
## switched by its uniform, as before.
## A variant is made the first time it is asked for and kept for every node that wants the same, so a new set of switches costs one
## compile, once.

static var _made := {}


## `base` with TN_VARIANT and each name of `parts` defined. The same Shader for the same base and the same parts, in any order.
static func of(base: Shader, parts: PackedStringArray) -> Shader:
	var sorted := Array(parts)
	sorted.sort()
	var key := base.resource_path + "|" + ",".join(sorted)
	var s: Shader = _made.get(key)
	if s == null:
		var head := "shader_type spatial;"
		var lines := "\n#define TN_VARIANT"
		for p in sorted:
			lines += "\n#define " + p
		s = Shader.new()
		s.code = base.code.replace(head, head + lines)
		_made[key] = s
	return s


## The names defined in a variant made here; empty for a shader that is no variant.
static func parts_of(s: Shader) -> PackedStringArray:
	var out := PackedStringArray()
	if s == null or not s.code.contains("#define TN_VARIANT"):
		return out
	var lines := s.code.split("\n")
	var k := lines.find("#define TN_VARIANT") + 1
	while k < lines.size() and lines[k].begins_with("#define "):   # the lines `of` wrote, right after TN_VARIANT
		out.append(lines[k].substr(8).strip_edges())
		k += 1
	return out


## How many variants have been made so far.
static func count() -> int:
	return _made.size()
