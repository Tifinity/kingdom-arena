@tool
extends EditorPlugin


class BattleExport extends EditorExportPlugin:
	func _get_name() -> String:
		return "Battle Content Revision"

	func _export_begin(_features: PackedStringArray, _debug: bool, _path: String, _flags: int) -> void:
		var revision := BattleContentRevision.calculate()
		if revision.is_empty():
			push_error("无法计算对阵内容指纹，发行包将无法保存对阵。")
			return
		add_file(BattleContentRevision.PACKED_PATH, revision.to_utf8_buffer(), false)


var _battle_export := BattleExport.new()


func _enter_tree() -> void:
	add_export_plugin(_battle_export)


func _exit_tree() -> void:
	remove_export_plugin(_battle_export)
