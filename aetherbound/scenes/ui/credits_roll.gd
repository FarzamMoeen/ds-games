## The end-credits roll after the Keystone turns: a black screen, the title, then each section of
## Credits.sections() scrolling slowly up. Interact / accept / jump scrolls faster while held;
## pause / cancel ends it. Emits `finished` once, when the last line has left the screen or the
## player skips. Built in code; the CutscenePlayer's `credits` command shows one and waits.
class_name CreditsRoll
extends Control

signal finished

const SPEED := 46.0                     # pixels per second (at 1080p)
const FAST := 6.0                       # multiplier while accept is held
const TITLE_COLOUR := Color(1.0, 0.88, 0.62)

var _column: VBoxContainer
var _offset := 0.0
var _done := false
var _fast := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var bg := ColorRect.new()
	bg.color = Color(0.015, 0.015, 0.03)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	_column = VBoxContainer.new()
	_column.add_theme_constant_override("separation", 10)
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_column)
	_add(Credits.TITLE, 64, TITLE_COLOUR, &"HeaderLarge")
	_add(Credits.SUBTITLE, 28, Color(0.9, 0.9, 0.95))
	_gap(90)
	for s in Credits.sections():
		_add(String(s[0]), 30, TITLE_COLOUR, &"HeaderMedium")
		_gap(4)
		for line in s[1]:
			_add(String(line), 21, Color(0.86, 0.88, 0.94))
		_gap(70)
	var hint := PromptRow.new(15, Color(0.6, 0.6, 0.68), 4)
	hint.name = "Hint"
	hint.alignment = BoxContainer.ALIGNMENT_END
	hint.set_template("{interact}  faster    {pause}  skip")
	hint.anchor_left = 0.5
	hint.anchor_right = 0.98
	hint.anchor_top = 0.94
	hint.anchor_bottom = 0.99
	add_child(hint)
	_offset = 0.0
	_place()


## The total distance the column travels: from just below the screen until fully above it.
func travel() -> float:
	return size.y + _column.get_combined_minimum_size().y


func _process(delta: float) -> void:
	if _done:
		return
	_fast = Input.is_action_pressed("ui_accept") or Input.is_action_pressed("interact") \
			or Input.is_action_pressed("jump")
	_offset += SPEED * maxf(size.y, 1.0) / 1080.0 * (FAST if _fast else 1.0) * delta
	_place()
	if _offset >= travel():
		finish()


func _place() -> void:
	var w := minf(size.x * 0.8, 1100.0)
	_column.size = Vector2(w, 0)
	_column.position = Vector2((size.x - w) * 0.5, size.y - _offset)


## End now (also how pause / cancel skips).
func finish() -> void:
	if _done:
		return
	_done = true
	finished.emit()


func _input(event: InputEvent) -> void:
	if _done:
		return
	if event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		finish()
	elif event.is_action("ui_accept") or event.is_action("interact") or event.is_action("jump"):
		get_viewport().set_input_as_handled()     # held to speed up; don't let it act elsewhere


func _add(text: String, size_px: int, colour: Color, variation: StringName = &"") -> void:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if variation != &"":
		l.theme_type_variation = variation
	l.add_theme_font_size_override("font_size", size_px)
	l.add_theme_color_override("font_color", colour)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.add_child(l)


func _gap(px: int) -> void:
	var c := Control.new()
	c.custom_minimum_size = Vector2(0, px)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.add_child(c)
