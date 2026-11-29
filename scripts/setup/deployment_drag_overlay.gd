extends Node2D

## 将布阵范围和单位脚点投影到屏幕，立绘沿用战场上的像素比例。
const VALID_COLOR := Color("#a2f4d3")
const INVALID_COLOR := Color("#ffa093")
const ORIGIN_COLOR := Color("#f2dbad")
const CIRCLE_SEGMENTS := 40

var _ghost: Sprite2D
var _body_offset := Vector2.ZERO
var _body_scale := Vector2.ONE
var _source_flip := false
var _use_target_facing := false

var _projection := Transform2D.IDENTITY
var _field_bounds := Rect2()
var _regions: Array[Rect2] = []
var _region_colors: Array[Color] = []
var _blockers: Array[Vector3] = []
var _origin: Variant
var _point := Vector2.ZERO
var _radius := 0.0
var _show_target := false
var _valid := false


func _ready() -> void:
	_ghost = Sprite2D.new()
	_ghost.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(_ghost)
	hide()


func begin(definition: UnitDefinition, source: Unit) -> void:
	_ghost.texture = null
	_use_target_facing = not is_instance_valid(source)
	if is_instance_valid(source):
		var body := source.visual
		_copy_pose(body, body.animation, body.frame, body.global_position - source.global_position)
	elif definition.visual_scene != null:
		var visual := definition.visual_scene.instantiate() as Node2D
		var body := visual.get_node("Body") as AnimatedSprite2D
		_copy_pose(body, &"idle", 0, visual.transform * body.position)
		visual.free()
	if _ghost.texture == null:
		_ghost.texture = definition.portrait
		_ghost.centered = true
		_ghost.offset = Vector2.ZERO
		_ghost.flip_v = false
		_body_offset = Vector2(0.0, -28.0)
		_body_scale = Vector2.ONE * 56.0 / maxf(definition.portrait.get_height(), 1.0) if definition.portrait != null else Vector2.ONE
		_source_flip = false
	_ghost.hide()
	show()


func _copy_pose(body: AnimatedSprite2D, animation: StringName, frame: int, body_offset: Vector2) -> void:
	if body.sprite_frames == null or not body.sprite_frames.has_animation(animation):
		return
	_ghost.texture = body.sprite_frames.get_frame_texture(animation, frame)
	_ghost.centered = body.centered
	_ghost.offset = body.offset
	_ghost.flip_v = body.flip_v
	_source_flip = body.flip_h
	_body_offset = body_offset
	_body_scale = body.scale


func update_view(projection: Transform2D, field_bounds: Rect2, regions: Array[Rect2],
		region_colors: Array[Color], blockers: Array[Vector3], origin: Variant, point: Vector2,
		radius: float, team: int, show_ghost: bool, valid: bool) -> void:
	_projection = projection
	_field_bounds = field_bounds
	_regions = regions
	_region_colors = region_colors
	_blockers = blockers
	_origin = origin
	_point = point
	_radius = radius
	_show_target = show_ghost
	_valid = valid
	var pixel_scale := projection.x.length()
	_ghost.visible = show_ghost and _ghost.texture != null
	_ghost.position = projection * point + _body_offset * pixel_scale
	_ghost.scale = _body_scale * pixel_scale
	_ghost.flip_h = team == 1 if _use_target_facing else _source_flip
	_ghost.modulate = Color(1.0, 1.0, 1.0, 0.74) if valid else Color(1.0, 0.74, 0.72, 0.63)
	queue_redraw()


func clear() -> void:
	hide()
	_ghost.texture = null
	_field_bounds = Rect2()
	_regions = []
	_region_colors = []
	_blockers = []
	_origin = null
	_show_target = false
	queue_redraw()


func _draw() -> void:
	if _field_bounds.has_area():
		var middle := _field_bounds.get_center().x
		draw_dashed_line(_projection * Vector2(middle, _field_bounds.position.y),
			_projection * Vector2(middle, _field_bounds.end.y), Color(ORIGIN_COLOR, 0.65), 2.0, 8.0, true, true)
	for i in _regions.size():
		var region := _regions[i]
		var color := _region_colors[i]
		var corners := PackedVector2Array([
			_projection * region.position,
			_projection * Vector2(region.end.x, region.position.y),
			_projection * region.end,
			_projection * Vector2(region.position.x, region.end.y),
		])
		draw_colored_polygon(corners, Color(color, 0.15))
		corners.append(corners[0])
		draw_polyline(corners, Color(color, 0.8), 2.0, true)
	for blocker in _blockers:
		var center := Vector2(blocker.x, blocker.y)
		var hit := not _valid and center.distance_squared_to(_point) < blocker.z * blocker.z
		var points := _circle_points(center, blocker.z)
		draw_colored_polygon(points, Color(INVALID_COLOR, 0.18 if hit else 0.08))
		points.append(points[0])
		draw_polyline(points, Color(INVALID_COLOR, 0.85 if hit else 0.45), 2.0, true)
	if _origin is Vector2:
		var points := _circle_points(_origin, _radius)
		var dashes := PackedVector2Array()
		for i in range(0, CIRCLE_SEGMENTS, 4):
			dashes.append(points[i])
			dashes.append(points[i + 2])
		draw_multiline(dashes, Color(ORIGIN_COLOR, 0.76), 2.0, true)
	if _show_target:
		var color := VALID_COLOR if _valid else INVALID_COLOR
		var points := _circle_points(_point, _radius)
		draw_colored_polygon(points, Color(color, 0.22))
		points.append(points[0])
		draw_polyline(points, Color("#211b29"), 5.0, true)
		draw_polyline(points, color, 2.5, true)


func _circle_points(center: Vector2, radius: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	points.resize(CIRCLE_SEGMENTS)
	for i in CIRCLE_SEGMENTS:
		var angle := TAU * float(i) / float(CIRCLE_SEGMENTS)
		points[i] = _projection * (center + Vector2.from_angle(angle) * radius)
	return points
