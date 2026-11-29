extends Control

## 将布阵拖拽转换成地面落点，并用同一判定提供预览和提交结果。

const DRAG_OVERLAY := preload("res://scripts/setup/deployment_drag_overlay.gd")
const VALID_INK := Color("#b6e8cd")
const INVALID_INK := Color("#ffb6aa")
const FOOTPRINT_CLEARANCE := 0.86
const BLOCKER_PREVIEW_DISTANCE := 52.0

class FieldDrop:
	var point := Vector2.ZERO
	var team := -1
	var slot := -1
	var replacement: Unit
	var reason := ""

	func is_valid() -> bool:
		return slot >= 0


@export var setup: ArenaSetup
@export var battle: Battle

var _pressed_unit: Unit
var _grab_ground := Vector2.ZERO
var _click_pending := false
var _active_payload: HeroDragData
var _drag_definition: UnitDefinition
var _source: Unit
var _source_modulate := Color.WHITE
var _hovered_slot: LineupSlot

@onready var _marker := DRAG_OVERLAY.new()
@onready var _hint: PanelContainer = $"../DragHint"
@onready var _hint_label: Label = $"../DragHint/Label"


func _ready() -> void:
	add_child(_marker)
	set_process(false)
	set_process_input(false)
	get_window().focus_exited.connect(_cancel_drag)
	visibility_changed.connect(_on_visibility_changed)


func _gui_input(event: InputEvent) -> void:
	if not event is InputEventMouseButton:
		return
	var unit := battle.unit_at_screen_position(event.position)
	if event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_pressed_unit = unit
			_grab_ground = battle.stage.screen_to_ground(event.position)
		else:
			if _click_pending:
				setup.select_field_unit(unit)
			_pressed_unit = null
		_click_pending = event.pressed
	elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed and unit != null:
		setup._on_remove_requested(unit.team, unit.slot)


func _get_drag_data(at_position: Vector2) -> Variant:
	var unit := _pressed_unit if _click_pending else battle.unit_at_screen_position(at_position)
	var grab_ground := _grab_ground if _click_pending else battle.stage.screen_to_ground(at_position)
	_click_pending = false
	_pressed_unit = null
	if not is_instance_valid(unit):
		return null
	var payload := HeroDragData.from_slot(unit.team, unit.slot, unit.definition.unit_id)
	payload.ground_offset = unit.position - grab_ground
	return payload


func _notification(what: int) -> void:
	if what == NOTIFICATION_DRAG_BEGIN and is_node_ready() and is_visible_in_tree() and battle.deploying:
		var data: Variant = get_viewport().gui_get_drag_data()
		if data is HeroDragData:
			_begin_drag(data)
	elif what == NOTIFICATION_DRAG_END and _active_payload != null:
		_end_drag()


func _begin_drag(payload: HeroDragData) -> void:
	var definition := UnitCatalog.get_definition(payload.unit_id)
	if definition == null or not payload.has_current_source():
		return
	_drag_definition = definition
	_active_payload = payload
	if payload.kind == HeroDragData.Kind.SLOT:
		_source = battle.unit_in_slot(payload.source_team, payload.source_slot)
	if is_instance_valid(_source):
		_source_modulate = _source.modulate
		_source.modulate.a *= 0.25
	_marker.begin(_drag_definition, _source)
	set_process(true)
	set_process_input(true)
	_process(0.0)


func _end_drag() -> void:
	if is_instance_valid(_source):
		_source.modulate = _source_modulate
	_source = null
	_active_payload = null
	_drag_definition = null
	_set_hovered_slot(null, false)
	_marker.clear()
	_hint.hide()
	set_process(false)
	set_process_input(false)


func _on_visibility_changed() -> void:
	if not is_visible_in_tree():
		_cancel_drag()


func _input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_cancel_drag()


func _cancel_drag() -> void:
	_click_pending = false
	_pressed_unit = null
	if _active_payload != null and get_viewport().gui_is_dragging():
		get_viewport().gui_cancel_drag()


func _process(_delta: float) -> void:
	var payload := _active_payload
	var mouse := get_local_mouse_position()
	var hover := get_viewport().gui_get_hovered_control()
	var hovering_field := hover == self
	var slot := hover as LineupSlot
	var drop: FieldDrop
	var valid := false
	var hint_text := "此处不可放置"
	if hovering_field:
		drop = _field_drop(mouse, payload, _drag_definition)
		valid = drop.is_valid()
		hint_text = drop.reason
		if valid:
			hint_text = "可放置" if drop.replacement == null else "替换%s" % drop.replacement.definition.display_name
	elif slot != null:
		var rejection := slot.drop_rejection(payload)
		valid = rejection.is_empty()
		hint_text = slot.drop_action_text(payload) if valid else rejection
	_set_hovered_slot(slot, valid)
	if is_instance_valid(payload.card_preview):
		payload.card_preview.visible = not hovering_field and slot == null
	_update_overlay(drop)
	_show_hint(mouse, hint_text, valid)


func _set_hovered_slot(slot: LineupSlot, highlight: bool) -> void:
	if is_instance_valid(_hovered_slot) and _hovered_slot != slot:
		_hovered_slot.set_drop_highlight(false)
	_hovered_slot = slot
	if is_instance_valid(slot):
		slot.set_drop_highlight(highlight)


func _show_hint(mouse: Vector2, text: String, valid: bool) -> void:
	var full_text := ("✓ " if valid else "× ") + text
	if _hint_label.text != full_text:
		_hint_label.text = full_text
		_hint_label.add_theme_color_override("font_color", VALID_INK if valid else INVALID_INK)
		_hint.reset_size()
	var hint_size := _hint.get_combined_minimum_size()
	var pos := mouse + Vector2(16.0, -hint_size.y - 14.0)
	if pos.y < 8.0:
		pos.y = mouse.y + 14.0
	_hint.position = pos.clamp(Vector2(8.0, 8.0), (size - hint_size - Vector2(8.0, 8.0)).max(Vector2(8.0, 8.0)))
	_hint.show()


func _update_overlay(drop: FieldDrop) -> void:
	var payload := _active_payload
	var regions: Array[Rect2] = []
	var colors: Array[Color] = []
	var blockers: Array[Vector3] = []
	if payload.has_current_source():
		for team in 2:
			var from_slot := payload.kind == HeroDragData.Kind.SLOT
			var team_available := team == payload.source_team if from_slot else GameState.first_empty_slot(team) >= 0
			if team_available:
				regions.append(_placement_bounds(team, _drag_definition.body_radius))
				colors.append(GameState.team_color(team))
	var reviewing_ground := drop != null and drop.replacement == null
	if reviewing_ground:
		for unit in battle.units:
			if not _blocks_drop(unit, payload):
				continue
			var distance := _clearance_radius(_drag_definition, unit)
			if drop.point.distance_to(unit.position) <= distance + BLOCKER_PREVIEW_DISTANCE:
				blockers.append(Vector3(unit.position.x, unit.position.y, distance))
	var origin: Variant = _source.position if is_instance_valid(_source) else null
	var field_bounds := Rect2(battle.field_min, battle.field_max - battle.field_min)
	_marker.update_view(battle.stage.ground_transform, field_bounds, regions, colors, blockers,
		origin, drop.point if drop != null else Vector2.ZERO, _drag_definition.body_radius,
		drop.team if drop != null else payload.source_team, drop != null, drop != null and drop.is_valid())


func _placement_bounds(team: int, radius: float) -> Rect2:
	var center_x := (battle.field_min.x + battle.field_max.x) * 0.5
	var lower := battle.field_min + Vector2.ONE * radius
	var upper := battle.field_max - Vector2.ONE * radius
	if team == 0:
		upper.x = center_x - radius
	else:
		lower.x = center_x + radius
	return Rect2(lower, upper - lower)


func _blocks_drop(unit: Unit, payload: HeroDragData) -> bool:
	return is_instance_valid(unit) and unit.alive and not payload.is_from_slot(unit.team, unit.slot)


func _clearance_radius(definition: UnitDefinition, unit: Unit) -> float:
	return (definition.body_radius + unit.body_radius) * FOOTPRINT_CLEARANCE


func _field_drop(at_position: Vector2, payload: HeroDragData, definition: UnitDefinition) -> FieldDrop:
	var result := FieldDrop.new()
	result.point = battle.stage.screen_to_ground(at_position) + payload.ground_offset
	var center_x := (battle.field_min.x + battle.field_max.x) * 0.5
	var point_team := 0 if result.point.x < center_x else 1
	var from_slot := payload.kind == HeroDragData.Kind.SLOT
	result.team = payload.source_team if from_slot else point_team
	if not payload.has_current_source():
		result.reason = "阵容已变更"
		return result
	var bounds := _placement_bounds(result.team, definition.body_radius)
	var overlaps_center := result.point.x > bounds.end.x if result.team == 0 else result.point.x < bounds.position.x
	if from_slot and overlaps_center:
		result.reason = "超出己方半场"
		return result
	var slot := payload.source_slot if from_slot else GameState.first_empty_slot(result.team)
	if not from_slot:
		var target := battle.unit_at_screen_position(at_position)
		if target != null:
			if target.team != result.team:
				result.reason = "请放在同侧英雄或空地"
				return result
			result.point = target.position
			if target.definition.unit_id == payload.unit_id:
				result.reason = "该英雄已在此槽位"
				return result
			result.slot = target.slot
			result.replacement = target
			return result
	if result.point != result.point.clamp(bounds.position, bounds.end):
		result.reason = "太靠近中线" if overlaps_center else "超出场地边缘"
		return result
	if slot < 0:
		result.reason = "阵容已满，可拖到英雄身上替换"
		return result
	for unit in battle.units:
		if _blocks_drop(unit, payload) and result.point.distance_to(unit.position) < _clearance_radius(definition, unit):
			result.reason = "站位被占用"
			return result
	result.slot = slot
	return result


func _can_drop_data(at_position: Vector2, data: Variant) -> bool:
	if not battle.deploying or not data is HeroDragData:
		return false
	var definition := UnitCatalog.get_definition(data.unit_id)
	return definition != null and _field_drop(at_position, data, definition).is_valid()


func _drop_data(at_position: Vector2, data: Variant) -> void:
	if not battle.deploying or not data is HeroDragData:
		return
	var definition := UnitCatalog.get_definition(data.unit_id)
	if definition == null:
		return
	var drop := _field_drop(at_position, data, definition)
	if not drop.is_valid():
		return
	if data.kind == HeroDragData.Kind.SLOT:
		setup.move_deployed_unit(drop.team, drop.slot, drop.point)
	elif drop.replacement != null:
		setup._on_hero_dropped(drop.team, drop.slot, data.unit_id)
	else:
		setup._deploy_hero(drop.team, drop.slot, data.unit_id, drop.point)
