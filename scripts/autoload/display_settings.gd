extends Node

const SETTINGS_PATH := "user://display.cfg"
const AUTOMATIC := Vector2i.ZERO
const WINDOW_SIZES: Array[Vector2i] = [
	Vector2i(960, 540), Vector2i(1280, 720), Vector2i(1600, 900),
	Vector2i(1920, 1080), Vector2i(2560, 1440), Vector2i(3840, 2160),
]

var resolution := AUTOMATIC
var _settings := ConfigFile.new()
var _restored := false


func _ready() -> void:
	var error := _settings.load(SETTINGS_PATH)
	if error != OK and error != ERR_FILE_NOT_FOUND:
		push_warning("读取显示设置失败：%s" % error_string(error))
	var saved: Variant = _settings.get_value("display", "resolution", AUTOMATIC)
	if saved is Vector2i and saved in WINDOW_SIZES:
		resolution = saved


func available_resolutions() -> Array[Vector2i]:
	var sizes: Array[Vector2i] = [AUTOMATIC]
	if DisplayServer.get_name() == "headless":
		sizes.append_array(WINDOW_SIZES)
		return sizes
	var usable := DisplayServer.screen_get_usable_rect(get_window().current_screen).size
	for preset in WINDOW_SIZES:
		if preset.x <= usable.x and preset.y + 48 <= usable.y:
			sizes.append(preset)
	return sizes


func restore_at_launch() -> void:
	if _restored:
		return
	_restored = true
	if DisplayServer.get_name() == "headless" or get_window().mode != Window.MODE_MAXIMIZED:
		return
	if resolution != AUTOMATIC and resolution in available_resolutions():
		_apply_resolution(resolution)


func set_resolution(preset: Vector2i) -> void:
	if preset not in available_resolutions():
		return
	_apply_resolution(preset)
	resolution = preset
	_settings.set_value("display", "resolution", resolution)
	var error := _settings.save(SETTINGS_PATH)
	if error != OK:
		push_warning("保存显示设置失败：%s" % error_string(error))


func _apply_resolution(preset: Vector2i) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var window := get_window()
	if preset == AUTOMATIC:
		window.mode = Window.MODE_MAXIMIZED
		return
	var usable := DisplayServer.screen_get_usable_rect(window.current_screen)
	window.mode = Window.MODE_WINDOWED
	window.size = preset
	window.position = usable.position + (usable.size - preset) / 2
