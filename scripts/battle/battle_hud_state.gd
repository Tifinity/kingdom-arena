class_name BattleHUDState
extends RefCounted

var team_names: Array[String] = []
var team_alive: Array[int] = []
var team_sizes: Array[int] = []
var base_health: Array[Vector2i] = []
var respawns: Array[PackedFloat32Array] = []
var elapsed := 0.0
var active := false
var finished := false
var siege := false
