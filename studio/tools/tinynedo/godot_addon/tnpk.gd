extends RefCounted
## Reads and writes TNPK, the record file of tinyNeDO's conformance suite (conformance/lib/tnpk.mjs describes it).

@warning_ignore_start("integer_division")      # meant: counts and indices

static func read(path: String) -> Dictionary:
	var b := FileAccess.get_file_as_bytes(path)
	assert(b.slice(0, 4).get_string_from_ascii() == "TNPK" and b.decode_u32(4) == 1, "not a TNPK file: " + path)
	var out := {}
	var at := 12
	for r in b.decode_u32(8):
		var size := b.decode_u32(at)
		var name := b.slice(at + 4, at + 4 + size).get_string_from_utf8()
		at += 4 + _pad(size)
		var kind := b.decode_u32(at)
		var bytes := b.decode_u32(at + 4) * (1 if kind == 2 else 4)
		var data := b.slice(at + 8, at + 8 + bytes)
		at += 8 + _pad(bytes)
		match kind:
			0: out[name] = data.to_float32_array()
			1: out[name] = data.to_int32_array()
			_: out[name] = data
	return out


static func write(path: String, records: Dictionary) -> void:
	var b := "TNPK".to_ascii_buffer()
	b.append_array(PackedInt32Array([1, records.size()]).to_byte_array())
	for name: String in records:
		var v = records[name]
		var kind := 0
		if v is String:
			v = v.to_utf8_buffer()
		if v is PackedByteArray:
			kind = 2
		elif v is PackedInt32Array:
			kind = 1
		var label := name.to_utf8_buffer()
		b.append_array(PackedInt32Array([label.size()]).to_byte_array())
		b.append_array(_filled(label))
		b.append_array(PackedInt32Array([kind, v.size()]).to_byte_array())
		b.append_array(_filled(v if kind == 2 else v.to_byte_array()))
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	FileAccess.open(path, FileAccess.WRITE).store_buffer(b)


## 64-bit FNV-1a as [low word, high word]: ties a result to the scene it was made from.
static func fingerprint(path: String) -> PackedInt32Array:
	var h := (0xcbf29ce4 << 32) | 0x84222325
	for x in FileAccess.get_file_as_bytes(path):
		h = (h ^ x) * 0x100000001b3
	var w := PackedByteArray()
	w.resize(8)
	w.encode_s64(0, h)
	return w.to_int32_array()


static func _pad(size: int) -> int:
	return (size + 3) & ~3


static func _filled(b: PackedByteArray) -> PackedByteArray:
	var out := b.duplicate()
	out.resize(_pad(b.size()))
	return out
