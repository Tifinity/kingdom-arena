@tool
class_name BattleContentRevision
extends RefCounted

const PACKED_PATH := "res://battle_content_revision.txt"
const SOURCE_DIRS := ["assets", "resources", "scenes", "scripts", "shaders"]


static func read() -> String:
	if FileAccess.file_exists(PACKED_PATH):
		var revision := FileAccess.get_file_as_string(PACKED_PATH).strip_edges()
		return revision if revision.length() == 64 and revision.is_valid_hex_number(false) else ""
	if FileAccess.file_exists("res://project.godot"):
		return calculate()
	return ""


## 源码与发行包使用同一内容指纹，包括尚未提交的运行资源和脚本。
static func calculate() -> String:
	var paths: PackedStringArray = [
		"res://project.godot", "res://default_bus_layout.tres",
		"res://tools/replay_battle.gd", "res://tools/replay_battle.tscn",
	]
	for directory: String in SOURCE_DIRS:
		_append_source_paths("res://" + directory, paths)
	paths.sort()
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	for path: String in paths:
		var digest := FileAccess.get_sha256(path)
		if digest.is_empty():
			return ""
		context.update(("%s:%s\n" % [path, digest]).to_utf8_buffer())
	return context.finish().hex_encode()


static func _append_source_paths(directory: String, paths: PackedStringArray) -> void:
	for file: String in DirAccess.get_files_at(directory):
		if not file.begins_with(".") and file.get_extension() not in ["import", "tmp", "json"]:
			paths.append(directory.path_join(file))
	for child: String in DirAccess.get_directories_at(directory):
		if not child.begins_with("."):
			_append_source_paths(directory.path_join(child), paths)
