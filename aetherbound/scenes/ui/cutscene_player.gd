## Plays a Cutscene (see cutscene.gd for the script format) in the current scene: its own
## Camera3D, black letterbox bars, subtitles, title cards and fades. The player stands still and
## can't be hurt; the HUD hides. Esc / Circle (pause or ui_cancel) skips the rest, still applying
## its flags. Interact / accept skips ahead to the next subtitle. Built in code by FloorBase.
class_name CutscenePlayer
extends CanvasLayer

signal finished(skipped: bool)

const BAR := 0.11                       # letterbox bar height, fraction of the screen
const TITLE_COLOUR := Color(1.0, 0.88, 0.62)

var floor_node: FloorBase
var cutscene: Cutscene
var skipped := false

var _playing := false
var _cam: Camera3D
var _root: Control
var _top: ColorRect
var _bottom: ColorRect
var _fade: ColorRect
var _speaker: Label
var _line: Label
var _title: Label
var _subtitle: Label
var _hint: PromptRow
var _shot_tween: Tween
var _shot_end := 0
var _look_from := Vector3.ZERO
var _look_to := Vector3.ZERO
var _look_k := 0.0
var _skip_line := false
var _title_tween: Tween
## The end-credits roll while the `credits` command runs, else null.
var credits_roll: CreditsRoll


func _ready() -> void:
	layer = 45
	process_mode = Node.PROCESS_MODE_ALWAYS
	_build()
	_root.visible = false
	_cam = Camera3D.new()
	_cam.name = "CutsceneCamera"
	_cam.fov = 60.0
	add_child(_cam)


func bind(f: FloorBase) -> void:
	floor_node = f


func is_playing() -> bool:
	return _playing


## Start `scene`. Returns false if one is already playing.
func play(scene: Cutscene) -> bool:
	if _playing or scene == null:
		return false
	cutscene = scene
	skipped = false
	_playing = true
	_begin()
	_run(scene.commands())
	return true


## Stop now, applying any flags the rest of the script would have set.
func skip() -> void:
	if _playing:
		skipped = true


# --- Running -------------------------------------------------------------------------------

func _begin() -> void:
	var p := floor_node.player if floor_node else null
	if p:
		p.cinematic = true
		p.input_enabled = false
		p.velocity = Vector3.ZERO
		_cam.global_transform = p.camera_rig.camera().global_transform
		_cam.fov = p.camera_rig.camera().fov
	_cam.current = true
	if floor_node and floor_node.hud:
		floor_node.hud.visible = false
	_root.visible = true
	_speaker.text = ""
	_line.text = ""
	_title.modulate.a = 0.0
	_subtitle.modulate.a = 0.0
	_fade.color.a = 0.0
	EventBus.cutscene_started.emit(cutscene.id)


func _run(cmds: Array) -> void:
	var i := 0
	while i < cmds.size() and not skipped:
		var cmd: String = cmds[i][0]
		var rest: String = cmds[i][1]
		i += 1
		match cmd:
			"cut":
				var parts := rest.split(" look ")
				_stop_shot()
				_cam.global_position = point(parts[0])
				_look_from = point(parts[1])
				_look_to = _look_from
				_look_k = 1.0
				_aim()
			"shot":
				_start_shot(rest)
			"waitshot":
				while not skipped and Time.get_ticks_msec() < _shot_end:
					await get_tree().process_frame
			"wait":
				await _hold(float(rest))
			"say":
				await _say(rest)
			"title":
				_show_title(rest)
			"fade":
				var parts := rest.split(" ", false)
				await _fade_to(1.0 if parts[0] == "out" else 0.0, float(parts[1]))
			"flag":
				GameState.set_flag(rest)
			"anim":
				_anim(rest)
			"credits":
				await _roll_credits()
	# Skipped: still set what the scene would have set.
	while i < cmds.size():
		if cmds[i][0] == "flag":
			GameState.set_flag(cmds[i][1])
		i += 1
	_end()


func _end() -> void:
	_stop_shot()
	if _title_tween:
		_title_tween.kill()
	_root.visible = false
	var p := floor_node.player if floor_node else null
	if p:
		p.cinematic = false
		p.camera_rig.camera().current = true
		# One short beat later, so the key that skipped doesn't also act.
		get_tree().create_timer(0.15).timeout.connect(func() -> void:
			if is_instance_valid(p) and not _playing:
				p.input_enabled = true)
	if floor_node and floor_node.hud:
		floor_node.hud.visible = true
	_playing = false
	var id := cutscene.id
	EventBus.cutscene_finished.emit(id, skipped)
	finished.emit(skipped)


func _process(_delta: float) -> void:
	if _playing and _look_k >= 0.0:
		_aim()


func _aim() -> void:
	var target := _look_from.lerp(_look_to, _look_k)
	if _cam.global_position.distance_to(target) > 0.05:
		_cam.look_at(target, Vector3.UP)


func _start_shot(rest: String) -> void:
	# A -> B 4.0 look C [-> D]
	var halves := rest.split(" look ")
	var move := halves[0].split("->")
	var tail := move[1].strip_edges()
	var last_space := tail.rfind(" ")
	var from := point(move[0].strip_edges())
	var to := point(tail.substr(0, last_space))
	var seconds := float(tail.substr(last_space + 1))
	var looks := halves[1].split("->")
	_look_from = point(looks[0].strip_edges())
	_look_to = point(looks[1].strip_edges()) if looks.size() > 1 else _look_from
	_stop_shot()
	_cam.global_position = from
	_look_k = 0.0
	_aim()
	_shot_tween = create_tween().set_parallel()
	_shot_tween.tween_property(_cam, "global_position", to, seconds).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_shot_tween.tween_property(self, "_look_k", 1.0, seconds).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_shot_end = Time.get_ticks_msec() + int(seconds * 1000.0)


func _stop_shot() -> void:
	if _shot_tween and _shot_tween.is_valid():
		_shot_tween.kill()
	_shot_end = 0


func _hold(seconds: float) -> void:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while not skipped and Time.get_ticks_msec() < end:
		await get_tree().process_frame


func _say(rest: String) -> void:
	var colon := rest.find(":")
	if colon > 0 and colon < 32:
		_speaker.text = rest.substr(0, colon).strip_edges()
		_line.text = rest.substr(colon + 1).strip_edges()
		_line.add_theme_color_override("font_color", Color(1, 1, 1))
	else:
		_speaker.text = ""
		_line.text = rest
		_line.add_theme_color_override("font_color", Color(0.85, 0.88, 0.95))
	_skip_line = false
	var end := Time.get_ticks_msec() + int((1.6 + _line.text.length() * 0.045) * 1000.0)
	while not skipped and not _skip_line and Time.get_ticks_msec() < end:
		await get_tree().process_frame
	_speaker.text = ""
	_line.text = ""


func _show_title(rest: String) -> void:
	var parts := rest.split("|")
	_title.text = parts[0].strip_edges()
	_subtitle.text = parts[1].strip_edges() if parts.size() > 1 else ""
	if _title_tween:
		_title_tween.kill()
	_title_tween = create_tween()
	_title_tween.tween_property(_title, "modulate:a", 1.0, 0.8)
	_title_tween.parallel().tween_property(_subtitle, "modulate:a", 1.0, 1.2)
	_title_tween.tween_interval(2.8)
	_title_tween.tween_property(_title, "modulate:a", 0.0, 0.8)
	_title_tween.parallel().tween_property(_subtitle, "modulate:a", 0.0, 0.8)


func _fade_to(alpha: float, seconds: float) -> void:
	var tw := create_tween()
	tw.tween_property(_fade, "color:a", alpha, maxf(seconds, 0.01))
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	while not skipped and Time.get_ticks_msec() < end:
		await get_tree().process_frame
	if skipped:
		tw.kill()
	_fade.color.a = 0.0 if skipped else alpha


## The end credits (after the Keystone): a CreditsRoll over everything until it ends or is skipped.
## Skipping the roll ends only the roll; skipping the cutscene before it skips the roll too.
func _roll_credits() -> void:
	credits_roll = CreditsRoll.new()
	credits_roll.name = "CreditsRoll"
	_root.add_child(credits_roll)
	_hint.visible = false
	var done := [false]
	credits_roll.finished.connect(func() -> void: done[0] = true)
	while not skipped and not done[0]:
		await get_tree().process_frame
	credits_roll.queue_free()
	credits_roll = null
	_hint.visible = true


func _anim(rest: String) -> void:
	var parts := rest.split(" ", false)
	if parts.size() < 2:
		return
	var n := _node(parts[0])
	if n == null:
		return
	var m := n.find_child("*", true, false)
	for c in n.find_children("*", "CharacterModel", true, false):
		m = c
		break
	if m is CharacterModel and (m as CharacterModel).has_clip(parts[1]):
		(m as CharacterModel).play_once(parts[1], 0.15)


# --- Points --------------------------------------------------------------------------------

## A point from the script: "x,y,z" (scene space), "@Path", "@player", "@boss", each with an
## optional "+x,y,z" offset.
func point(text: String) -> Vector3:
	text = text.strip_edges()
	var base := floor_node.global_position if floor_node else Vector3.ZERO
	var offset_text := text
	if text.begins_with("@"):
		var plus := text.find("+")
		var ref := text.substr(1, plus - 1 if plus > 0 else -1)
		offset_text = text.substr(plus + 1) if plus > 0 else ""
		var n := _node("@" + ref)
		base = n.global_position if n else base
	if offset_text == "":
		return base
	var v := offset_text.split(",")
	if v.size() != 3:
		push_warning("Cutscene: bad point '%s'" % text)
		return base
	return base + Vector3(float(v[0]), float(v[1]), float(v[2]))


func _node(ref: String) -> Node3D:
	ref = ref.trim_prefix("@")
	if ref == "player":
		return floor_node.player if floor_node else null
	if ref == "boss":
		return get_tree().get_first_node_in_group("boss") as Node3D
	return floor_node.get_node_or_null(ref) as Node3D if floor_node else null


# --- Input ---------------------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if not _playing or credits_roll:
		return                          # the roll handles its own input
	if event.is_action_pressed("pause") or event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		skip()
	elif event.is_action_pressed("interact") or event.is_action_pressed("ui_accept") \
			or event.is_action_pressed("jump"):
		get_viewport().set_input_as_handled()
		_skip_line = true


# --- Layout --------------------------------------------------------------------------------

func _build() -> void:
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)
	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 0)
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_fade)
	_top = ColorRect.new()
	_top.color = Color.BLACK
	_top.anchor_right = 1.0
	_top.anchor_bottom = BAR
	_root.add_child(_top)
	_bottom = ColorRect.new()
	_bottom.color = Color.BLACK
	_bottom.anchor_top = 1.0 - BAR
	_bottom.anchor_right = 1.0
	_bottom.anchor_bottom = 1.0
	_root.add_child(_bottom)
	var sub := VBoxContainer.new()
	sub.anchor_left = 0.15
	sub.anchor_right = 0.85
	sub.anchor_top = 0.74
	sub.anchor_bottom = 1.0 - BAR - 0.01
	sub.alignment = BoxContainer.ALIGNMENT_END
	sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(sub)
	_speaker = _label(20, TITLE_COLOUR)
	sub.add_child(_speaker)
	_line = _label(22, Color(1, 1, 1))
	_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sub.add_child(_line)
	var titles := VBoxContainer.new()
	titles.anchor_left = 0.1
	titles.anchor_right = 0.9
	titles.anchor_top = 0.3
	titles.anchor_bottom = 0.5
	titles.alignment = BoxContainer.ALIGNMENT_CENTER
	titles.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(titles)
	_title = _label(54, TITLE_COLOUR)
	_title.theme_type_variation = &"HeaderLarge"
	titles.add_child(_title)
	_subtitle = _label(22, Color(0.9, 0.9, 0.95))
	titles.add_child(_subtitle)
	_hint = PromptRow.new(15, Color(0.75, 0.75, 0.8), 4)
	_hint.name = "Hint"
	_hint.alignment = BoxContainer.ALIGNMENT_END
	_hint.set_template("{pause}  skip")
	_hint.anchor_left = 0.6
	_hint.anchor_right = 0.98
	_hint.anchor_top = 1.0 - BAR * 0.6
	_hint.anchor_bottom = 1.0 - BAR * 0.1
	_root.add_child(_hint)


func _label(size_px: int, colour: Color) -> Label:
	var l := Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size_px)
	l.add_theme_color_override("font_color", colour)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.add_theme_constant_override("outline_size", 5)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

