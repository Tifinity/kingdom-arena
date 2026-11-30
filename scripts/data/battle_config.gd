class_name BattleConfig
extends RefCounted

## 一场对局的阵容和世界坐标。与可继续编辑的竞技场草稿分开。
var mode := GameState.BattleMode.ELIMINATION
var lineups: Array = []
var presets: Array = []
var positions: Array = []


static func from_draft() -> BattleConfig:
	var config := BattleConfig.new()
	config.capture_draft()
	return config


static func duel(hero: UnitDefinition, opponent: UnitDefinition) -> BattleConfig:
	var config := BattleConfig.new()
	config.presets = [hero.faction, opponent.faction]
	for definition: UnitDefinition in [hero, opponent]:
		var slots: Array = []
		slots.resize(GameState.TEAM_SIZE)
		slots[0] = definition.unit_id
		config.lineups.append(slots)
	return config


func capture_draft() -> void:
	mode = GameState.battle_mode
	lineups = [GameState.get_lineup(0).duplicate(), GameState.get_lineup(1).duplicate()]
	presets = [GameState.selected_team_preset(0), GameState.selected_team_preset(1)]
	positions.clear()
	for team in 2:
		var slots: Array = []
		for slot in GameState.TEAM_SIZE:
			var point := GameState.deployment_position(team, slot, Vector2.INF)
			slots.append([point.x, point.y] if point.is_finite() else null)
		positions.append(slots)


func lineup_ready() -> bool:
	return lineups[0].any(func(unit_id: Variant) -> bool: return unit_id != null) \
		and lineups[1].any(func(unit_id: Variant) -> bool: return unit_id != null)


func position_for_slot(team: int, slot: int, default_position: Vector2) -> Vector2:
	var point: Variant = null if positions.is_empty() else positions[team][slot]
	return default_position if point == null else Vector2(point[0], point[1])


func team_name(team: int) -> String:
	return GameState.TEAM_PRESETS[presets[team]]["name"]
