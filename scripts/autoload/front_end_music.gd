extends AudioStreamPlayer

const AMBIENT := preload("res://assets/audio/music/evening_court.ogg")
# 顺序与 GameState.TEAM_PRESETS 一致。
const FACTION_THEMES := [
	preload("res://assets/audio/music/faction_human.ogg"),
	preload("res://assets/audio/music/faction_wilderness.ogg"),
	preload("res://assets/audio/music/faction_undead.ogg"),
]

signal preview_changed

var preview_team := -1
var _ambient_position := 0.0


func _ready() -> void:
	bus = AudioMix.BGM
	if DisplayServer.get_name() == "headless":
		return
	finished.connect(_restore_ambient.bind(true))
	get_tree().scene_changed.connect(_on_scene_changed)
	_on_scene_changed.call_deferred()


func toggle_preview(team: int) -> void:
	if DisplayServer.get_name() == "headless":
		return
	if preview_team == team:
		stop_preview(team)
		return
	var theme: AudioStream = FACTION_THEMES[GameState.selected_team_preset(team)]
	if stream == AMBIENT and playing:
		_ambient_position = get_playback_position()
	if stream != theme or not playing:
		stream = theme
		play()
	_set_preview_team(team)


func stop_preview(team: int) -> void:
	if preview_team == team:
		_restore_ambient(true)


func _on_scene_changed() -> void:
	var scene := get_tree().current_scene
	if scene == null:
		return
	if scene.scene_file_path == BattleTransition.ARENA_SCENE:
		var battle := scene.get_node("Battle") as Battle
		if not battle.deployment_changed.is_connected(_restore_ambient):
			battle.deployment_changed.connect(_restore_ambient)
		_restore_ambient(battle.deploying and not BattleTransition.is_loading())
	else:
		_restore_ambient(scene.scene_file_path == GameState.MAIN_MENU_SCENE)


func _restore_ambient(active: bool) -> void:
	if stream == AMBIENT and playing:
		if active:
			return
		_ambient_position = get_playback_position()
	if active:
		stream = AMBIENT
		play(_ambient_position)
	else:
		stop()
	_set_preview_team(-1)


func _set_preview_team(team: int) -> void:
	if preview_team != team:
		preview_team = team
		preview_changed.emit()
