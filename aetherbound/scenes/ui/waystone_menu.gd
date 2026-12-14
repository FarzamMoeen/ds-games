## The Waystone menu, shown when a climber who has opened more than one floor uses a Waystone:
##   Rest and save · Travel to Floor N (one button per unlocked floor that has been built) · Leave
## Travelling sends the player to that floor's Waystone through the loading screen; the arrival
## autosaves. The player can't move while it is open; Esc / Circle closes it.
## Built in code; FloorBase adds it.
class_name WaystoneMenu
extends CanvasLayer

var floor_node: FloorBase
var rest_point: WaystoneRest
## Floor numbers offered as travel buttons, in order (tests read it).
var destinations: Array[int] = []

var _root: Control
var _title: Label
var _list: VBoxContainer
## Holds the buttons; at most VISIBLE_ROWS show at once.
var scroll: ScrollContainer
const VISIBLE_ROWS := 8
const ROW := 54.0
var _open := false


func _ready() -> void:
	layer = 35
	_build()
	_root.visible = false


func bind(f: FloorBase) -> void:
	floor_node = f


func is_open() -> bool:
	return _open


func open(point: WaystoneRest) -> void:
	rest_point = point
	_open = true
	_root.visible = true
	_title.text = point.label.to_upper()
	for c in _list.get_children():
		_list.remove_child(c)
		c.queue_free()
	destinations.clear()
	_button("Rest", "Rest and save", _rest)
	for n in range(1, GameState.highest_floor_unlocked + 1):
		var data := GameState.floor_data(n)
		if data == null:
			continue
		var here := n == GameState.current_floor
		var b := _button("Floor%d" % n, "Floor %d · %s%s" % [n, data.display_name, "  (you are here)" if here else ""],
				_travel.bind(n))
		b.disabled = here
		destinations.append(n)
	_button("Leave", "Leave", close)
	scroll.custom_minimum_size = Vector2(440, minf(_list.get_child_count(), VISIBLE_ROWS) * ROW - 10.0)
	if floor_node and floor_node.player:
		floor_node.player.input_enabled = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	(_list.get_child(0) as Button).grab_focus()
	EventBus.dialogue_toggled.emit(true)


func close() -> void:
	if not _open:
		return
	_open = false
	_root.visible = false
	if floor_node and floor_node.player:
		floor_node.player.input_enabled = true
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	EventBus.dialogue_toggled.emit(false)


func _unhandled_input(event: InputEvent) -> void:
	if _open and (event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause")):
		get_viewport().set_input_as_handled()
		close()


func _rest() -> void:
	var p := floor_node.player if floor_node else null
	close()
	if p and rest_point:
		rest_point.rest(p)


## Travel to floor `n` (buttons call this; tests may too). False if it can't be reached.
func travel(n: int) -> bool:
	if not destinations.has(n) or n == GameState.current_floor or n > GameState.highest_floor_unlocked:
		return false
	_travel(n)
	return true


func _travel(n: int) -> void:
	close()
	var data := GameState.floor_data(n)
	if data == null:
		return
	EventBus.notice.emit("The Waystone carries you to Floor %d." % n, "info")
	GameState.pending_arrival = ""
	GameState.enter_floor(n)


func _button(id: String, text: String, action: Callable) -> Button:
	var b := Button.new()
	b.name = id
	b.text = text
	b.custom_minimum_size = Vector2(420, 44)
	b.pressed.connect(action)
	_list.add_child(b)
	return b


func _build() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_root)
	var shade := ColorRect.new()
	shade.color = Color(0.02, 0.04, 0.1, 0.45)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(shade)
	var panel := PanelContainer.new()
	panel.anchor_left = 0.5
	panel.anchor_right = 0.5
	panel.anchor_top = 0.5
	panel.anchor_bottom = 0.5
	panel.offset_left = -250
	panel.offset_right = 250
	# Height follows the number of buttons; growing both ways keeps it centred.
	panel.offset_top = -20
	panel.offset_bottom = 20
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	_root.add_child(panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	panel.add_child(box)
	_title = Label.new()
	_title.theme_type_variation = &"HeaderMedium"
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_title)
	var sub := Label.new()
	sub.text = "The stone hums. It remembers every floor you have opened."
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.add_theme_font_size_override("font_size", 15)
	sub.add_theme_color_override("font_color", Color(0.75, 0.85, 0.95))
	box.add_child(sub)
	# The list scrolls once there are more floors than fit (follows the focused button).
	scroll = ScrollContainer.new()
	scroll.name = "Scroll"
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	box.add_child(scroll)
	_list = VBoxContainer.new()
	_list.add_theme_constant_override("separation", 10)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_list)
