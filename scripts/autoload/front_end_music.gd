extends AudioStreamPlayer

const AMBIENT := preload("res://assets/audio/music/evening_court.ogg")
var _ambient_position := 0.0


func _ready() -> void:
	bus = AudioMix.BGM
	stream = AMBIENT


func set_ambient(active: bool) -> void:
	if DisplayServer.get_name() == "headless" or active == playing:
		return
	if active:
		play(_ambient_position)
	else:
		_ambient_position = get_playback_position()
		stop()
