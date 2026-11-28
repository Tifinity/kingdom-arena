extends Node

const BGM := &"BGM"
const SFX := &"SFX"
const SETTINGS_PATH := "user://audio.cfg"
const DEFAULT_VOLUMES := {BGM: 50, SFX: 60}

var _settings := ConfigFile.new()
var _volumes: Dictionary = {}
var _dirty := false


func _ready() -> void:
	var error := _settings.load(SETTINGS_PATH)
	if error != OK and error != ERR_FILE_NOT_FOUND:
		push_warning("读取音量设置失败：%s" % error_string(error))
	for bus: StringName in DEFAULT_VOLUMES:
		var fallback: int = DEFAULT_VOLUMES[bus]
		var saved: Variant = _settings.get_value("volume", bus, fallback)
		var volume := clampi(int(saved), 0, 100) if saved is int else fallback
		_apply_volume(bus, volume)


func get_volume(bus: StringName) -> int:
	return _volumes[bus]


func set_volume(bus: StringName, value: int) -> void:
	var volume := clampi(value, 0, 100)
	if volume == get_volume(bus):
		return
	_apply_volume(bus, volume)
	_settings.set_value("volume", bus, volume)
	_dirty = true


func _apply_volume(bus: StringName, volume: int) -> void:
	_volumes[bus] = volume
	var index := AudioServer.get_bus_index(bus)
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(volume / 100.0, 0.0001)))
	AudioServer.set_bus_mute(index, volume == 0)


func save_settings() -> void:
	if not _dirty:
		return
	var error := _settings.save(SETTINGS_PATH)
	_dirty = error != OK
	if _dirty:
		push_warning("保存音量设置失败：%s" % error_string(error))


func _exit_tree() -> void:
	save_settings()
