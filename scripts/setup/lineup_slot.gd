class_name LineupSlot
extends Button

## 布阵面板中的单个槽位：空槽接收拖拽，已部署时可拖拽移动/交换，右键移除。

signal slot_pressed(team: int, slot: int)
signal remove_requested(team: int, slot: int)
signal hero_dropped(team: int, slot: int, unit_id: StringName)
signal slot_dropped(source_team: int, source_slot: int, target_team: int, target_slot: int)

const DRAG_PREVIEW := preload("res://scenes/setup/drag_preview.tscn")

var team := 0
var slot := 0
var definition: UnitDefinition

@onready var filled: HBoxContainer = $Margin/Filled
@onready var empty_state: Label = $Margin/EmptyState
@onready var portrait: TextureRect = $Margin/Filled/Portrait
@onready var name_label: Label = $Margin/Filled/Name
@onready var drop_highlight: Panel = $DropHighlight


func _ready() -> void:
	focus_mode = Control.FOCUS_NONE
	pressed.connect(_on_pressed)
	gui_input.connect(_on_gui_input)


func configure(p_team: int, p_slot: int) -> void:
	team = p_team
	slot = p_slot
	set_definition(null)


func set_definition(p_definition: UnitDefinition) -> void:
	definition = p_definition
	var has_unit := definition != null
	filled.visible = has_unit
	empty_state.visible = not has_unit
	mouse_default_cursor_shape = Control.CURSOR_DRAG if has_unit else Control.CURSOR_POINTING_HAND
	if not has_unit:
		tooltip_text = "从名册拖拽英雄到这里"
		return
	portrait.texture = definition.portrait
	name_label.text = definition.display_name
	tooltip_text = "%s\n拖动可移动或交换，右键移除" % definition.display_name


func set_compact(compact: bool) -> void:
	custom_minimum_size.y = 40.0 if compact else 46.0
	portrait.custom_minimum_size = Vector2(30, 30) if compact else Vector2(36, 36)


## 从已部署槽位拖出英雄，用于移动/交换。
func _get_drag_data(_at_position: Vector2) -> Variant:
	if definition == null:
		return null
	var preview: HeroDragPreview = DRAG_PREVIEW.instantiate()
	preview.setup(definition)
	set_drag_preview(preview)
	var payload := HeroDragData.from_slot(team, slot, definition.unit_id)
	payload.card_preview = preview
	return payload


func drop_rejection(payload: HeroDragData) -> String:
	if not payload.has_current_source() or not UnitCatalog.has_definition(payload.unit_id):
		return "阵容已变更"
	if payload.is_from_slot(team, slot):
		return "原来的槽位"
	if payload.kind == HeroDragData.Kind.HERO and definition != null and definition.unit_id == payload.unit_id:
		return "该英雄已在此槽位"
	return ""


func drop_action_text(payload: HeroDragData) -> String:
	if payload.kind == HeroDragData.Kind.SLOT:
		return "移至空槽" if definition == null else "与%s交换" % definition.display_name
	return "部署到此槽" if definition == null else "替换%s" % definition.display_name


func set_drop_highlight(active: bool) -> void:
	drop_highlight.visible = active


func _can_drop_data(_at_position: Vector2, data: Variant) -> bool:
	return data is HeroDragData and drop_rejection(data).is_empty()


func _drop_data(at_position: Vector2, data: Variant) -> void:
	if not _can_drop_data(at_position, data):
		return
	set_drop_highlight(false)
	var payload := data as HeroDragData
	if payload.kind == HeroDragData.Kind.HERO:
		hero_dropped.emit(team, slot, payload.unit_id)
	else:
		slot_dropped.emit(payload.source_team, payload.source_slot, team, slot)


func _on_pressed() -> void:
	slot_pressed.emit(team, slot)


func _on_gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mouse := event as InputEventMouseButton
		if mouse.button_index == MOUSE_BUTTON_RIGHT and mouse.pressed and definition != null:
			remove_requested.emit(team, slot)
			accept_event()
