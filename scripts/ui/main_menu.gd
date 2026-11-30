extends Control

const SETUP_SCENE := "res://scenes/setup/setup_screen.tscn"
const LAB_SCENE := "res://scenes/debug/hero_lab.tscn"

@onready var menu: VBoxContainer = %Menu
@onready var settings: VBoxContainer = %Settings
@onready var elimination_button: Button = %Elimination
@onready var settings_button: Button = %OpenSettings
@onready var resolution: OptionButton = %Resolution

var _window_sizes: Array[Vector2i] = []


func _ready() -> void:
	FrontEndMusic.set_ambient(true)
	elimination_button.pressed.connect(_open_arena.bind(GameState.BattleMode.ELIMINATION))
	%Siege.pressed.connect(_open_arena.bind(GameState.BattleMode.SIEGE))
	%HeroLab.pressed.connect(_open_lab)
	settings_button.pressed.connect(_open_settings)
	%Quit.pressed.connect(get_tree().quit)
	%Back.pressed.connect(_close_settings)
	resolution.item_selected.connect(_set_resolution)
	_bind_volume(%BgmSlider, %BgmValue, AudioMix.BGM)
	_bind_volume(%SfxSlider, %SfxValue, AudioMix.SFX)
	DisplaySettings.restore_at_launch.call_deferred()
	elimination_button.grab_focus()


func _exit_tree() -> void:
	FrontEndMusic.set_ambient(false)


func _open_arena(mode: GameState.BattleMode) -> void:
	GameState.battle_mode = mode
	get_tree().change_scene_to_file(SETUP_SCENE)


func _open_lab() -> void:
	get_tree().change_scene_to_file(LAB_SCENE)


func _open_settings() -> void:
	_window_sizes = DisplaySettings.available_resolutions()
	resolution.clear()
	for preset in _window_sizes:
		resolution.add_item("自动（最大化）" if preset == DisplaySettings.AUTOMATIC else "%d × %d" % [preset.x, preset.y])
	resolution.select(maxi(0, _window_sizes.find(DisplaySettings.resolution)))
	menu.hide()
	settings.show()
	resolution.grab_focus()


func _close_settings() -> void:
	AudioMix.save_settings()
	settings.hide()
	menu.show()
	settings_button.grab_focus()


func _set_resolution(index: int) -> void:
	DisplaySettings.set_resolution(_window_sizes[index])


func _bind_volume(slider: HSlider, value_label: Label, bus: StringName) -> void:
	var volume := AudioMix.get_volume(bus)
	slider.set_value_no_signal(volume)
	value_label.text = "%d%%" % volume
	slider.value_changed.connect(_set_volume.bind(value_label, bus))


func _set_volume(value: float, value_label: Label, bus: StringName) -> void:
	var volume := roundi(value)
	AudioMix.set_volume(bus, volume)
	value_label.text = "%d%%" % volume


func _unhandled_input(event: InputEvent) -> void:
	if settings.visible and event.is_action_pressed("ui_cancel"):
		_close_settings()
		get_viewport().set_input_as_handled()
