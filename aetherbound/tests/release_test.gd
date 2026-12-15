## Milestone 18 release test: the credits (every shipped third-party asset is credited, the main
## menu and the end roll share one list), the end-credits roll (scrolls, speeds up, ends on its own,
## can be skipped), the cutscene `credits` command, the Keystone ending rolling the credits (and
## no other floor doing so), and the export presets.
## Run:   godot --headless --path . res://tests/release_test.tscn
##        godot --path . res://tests/release_test.tscn -- --shots=/tmp/x   (window + screenshots)
## Exit code 0 = all checks passed.
extends Node

const FLOOR_1 := "res://scenes/world/floors/floor_001/floor_001.tscn"
const MENU := "res://scenes/menus/main_menu.tscn"

var _failures := 0
var _shots := ""
var _floor: FloorBase
var _finished: Array = []           # [id, skipped]


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			_shots = a.trim_prefix("--shots=")
			DirAccess.make_dir_recursive_absolute(_shots)
	StoryDirector.enabled = false          # cutscenes here are played by hand
	SaveManager.save_dir = "user://test_saves/"
	EventBus.cutscene_finished.connect(func(id, sk): _finished.append([id, sk]))
	_credit_data_tests()
	_ending_data_tests()
	_export_tests()
	await _menu_tests()
	await _roll_tests()
	await _cutscene_tests()
	print("\n%s: %d check(s) failed" % ["FAILED" if _failures else "ALL PASSED", _failures])
	get_tree().quit(1 if _failures else 0)


func check(ok: bool, what: String) -> void:
	print(("  ok    " if ok else "  FAIL  ") + what)
	if not ok:
		_failures += 1


func wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, false, true).timeout


func frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func shot(shot_name: String) -> void:
	if _shots == "" or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_shots.path_join(shot_name + ".png"))
	print("  shot  %s" % shot_name)


func press(action: String, pressed: bool) -> void:
	var ev := InputEventAction.new()
	ev.action = action
	ev.pressed = pressed
	Input.parse_input_event(ev)
	await get_tree().process_frame


func send(action: String) -> void:
	await press(action, true)
	await press(action, false)


# --- Credits data --------------------------------------------------------------------------

## Every LICENSE.txt / OFL.txt under res://assets, recursively.
func licence_files(dir := "res://assets") -> Array[String]:
	var out: Array[String] = []
	var d := DirAccess.open(dir)
	if d == null:
		return out
	for f in d.get_files():
		if f in ["LICENSE.txt", "OFL.txt"]:
			out.append(dir.path_join(f))
	for sub in d.get_directories():
		out.append_array(licence_files(dir.path_join(sub)))
	return out


func _credit_data_tests() -> void:
	print("== Credits")
	var text := Credits.as_text()
	var files := licence_files()
	check(files.size() == 6, "six licence files ship with the assets (%d)" % files.size())
	var all_named := true
	for path in files:
		var body := FileAccess.get_file_as_string(path)
		var name := ""
		if path.ends_with("OFL.txt"):
			name = "Cinzel"
		else:
			# "KayKit : Adventurers Character Pack (1.0)" / "KayKit Character Pack : Skeletons (1.0)"
			for line in body.split("\n"):
				if line.strip_edges().begins_with("KayKit"):
					name = line.get_slice(":", 1).get_slice("(", 0).strip_edges()
					break
		var ok := name != "" and name in text
		all_named = all_named and ok
		if not ok:
			print("        not credited: %s (%s)" % [name, path])
	check(all_named, "every licensed asset pack is named in the credits")
	check("CC0" in text and "SIL Open Font License" in text and "Godot Engine" in text, "with its licence, and the engine")
	check("Kay Lousberg" in text, "the KayKit author is credited")
	check("synthesised from code" in text, "the audio's source is stated")
	check(not "Thank you for climbing" in text, "the menu text leaves out the ending's farewell")
	var roll_titles := Credits.sections().map(func(s: Array) -> String: return s[0])
	check("Thank you for climbing" in roll_titles, "the roll ends with it")


# --- The Keystone ending -------------------------------------------------------------------

func _ending_data_tests() -> void:
	print("== The ending rolls the credits")
	var ending: StoryEvent = null
	var others := 0
	for e in StoryDirector.events:
		if e.cutscene and "credits" in e.cutscene.commands().map(func(c: Array) -> String: return c[0]):
			if e.id == "one_hundredth_gate_open":
				ending = e
			else:
				others += 1
	check(ending != null, "the Keystone ending has a credits command")
	check(others == 0, "no other cutscene rolls the credits (%d)" % others)
	if ending == null:
		return
	var cmds: Array = ending.cutscene.commands()
	var names: Array = cmds.map(func(c: Array) -> String: return c[0])
	var at := names.find("credits")
	check(ending.cutscene.errors().is_empty(), "the ending script is valid %s" % [ending.cutscene.errors()])
	check(at > 0 and cmds[at - 1][0] == "fade" and cmds[at - 1][1].begins_with("out"), "it fades to black first")
	check(at > 1 and "Corin" in String(cmds[at - 2][1]), "after Corin's farewell")
	check(at == cmds.size() - 2 and cmds[-1][0] == "fade" and cmds[-1][1].begins_with("in"), "and fades back in after")
	for n in [99, 100]:
		var data := GameState.floor_data(n)
		var scene := (load(data.scene_path) as PackedScene).instantiate()
		var above := scene.get_node_or_null("Sky/FloorAbove") != null
		check(above == (n < 100), "Floor %d %s" % [n, "has the next floor overhead" if n < 100 else "has only sky above (the top of the Spire)"])
		scene.free()
	var bad := Cutscene.new()
	bad.lines = "credits now"
	check(not bad.errors().is_empty(), "'credits' takes no arguments")


# --- Export presets ------------------------------------------------------------------------

func _export_tests() -> void:
	print("== Export presets")
	var cfg := ConfigFile.new()
	check(cfg.load("res://export_presets.cfg") == OK, "export_presets.cfg loads")
	var found := {}
	for s in cfg.get_sections():
		if cfg.has_section_key(s, "platform") and cfg.get_value(s, "custom_features", "") != "release_check":
			found[cfg.get_value(s, "platform")] = s
	check(found.has("Linux") and found.has("Windows Desktop"), "Linux and Windows presets")
	var check_preset := ""
	for s in cfg.get_sections():
		if cfg.get_value(s, "custom_features", "") == "release_check":
			check_preset = s
	check(check_preset != "" and not cfg.get_value(check_preset, "runnable", true),
			"the release check is its own preset, never the one that runs")
	check(ProjectSettings.get_setting("application/run/main_scene") == "res://scenes/menus/main_menu.tscn",
			"the game starts at the title screen")
	for platform in found:
		var s: String = found[platform]
		var ex: String = cfg.get_value(s, "exclude_filter", "")
		check("tests/*" in ex and "tools/*" in ex and "docs/*" in ex, "%s leaves out tests, tools and docs" % platform)
		check(cfg.get_value(s + ".options", "binary_format/architecture", "") == "x86_64", "%s is x86_64" % platform)
	check(FileAccess.file_exists("res://tools/export.sh"), "tools/export.sh builds them")


# --- Main menu -----------------------------------------------------------------------------

func _menu_tests() -> void:
	print("== Main menu credits")
	var menu: Node = (load(MENU) as PackedScene).instantiate()
	add_child(menu)
	await frames(3)
	var panel := menu.get_node("%CreditsPanel") as Control
	var label := panel.get_node("VBox/Text") as Label
	check(label.text == Credits.as_text(), "the panel shows the shared credits")
	(menu.get_node("%CreditsButton") as Button).pressed.emit()
	await frames(3)
	var r := panel.get_global_rect()
	var screen := get_viewport().get_visible_rect()
	check(panel.visible and screen.encloses(r), "the panel fits on screen (%s in %s)" % [r, screen.size])
	await shot("r01_menu_credits")
	menu.queue_free()
	await frames(2)


# --- The roll ------------------------------------------------------------------------------

func _roll_tests() -> void:
	print("== The credits roll")
	var layer := CanvasLayer.new()
	add_child(layer)
	var roll := CreditsRoll.new()
	var done := [0]
	roll.finished.connect(func() -> void: done[0] += 1)
	layer.add_child(roll)
	await frames(3)
	var travel := roll.travel()
	var seconds := travel / (CreditsRoll.SPEED * roll.size.y / 1080.0)
	check(seconds > 25.0 and seconds < 120.0, "it takes about %d s at its own pace" % seconds)
	var y0 := roll._column.position.y
	check(y0 > roll.size.y * 0.8, "it starts at the bottom of the screen")
	await wait(1.0)
	var y1 := roll._column.position.y
	check(y1 < y0 - 20.0, "and scrolls up (%d px in 1 s)" % (y0 - y1))
	await wait(2.0)
	await shot("r02_roll")
	await press("interact", true)
	var ya := roll._column.position.y
	await wait(0.5)
	var fast := ya - roll._column.position.y
	await press("interact", false)
	var yb := roll._column.position.y
	await wait(0.5)
	var slow := yb - roll._column.position.y
	check(fast > slow * 3.0, "holding interact speeds it up (%d vs %d px)" % [fast, slow])
	roll._offset = roll.travel() - 5.0
	await wait(0.5)                     # 5 px is ~0.1 s at its own pace, at any frame rate
	check(done[0] == 1, "it ends on its own once the last line is gone")
	await frames(5)
	check(done[0] == 1, "and says so once")
	roll.queue_free()

	var roll2 := CreditsRoll.new()
	var done2 := [0]
	roll2.finished.connect(func() -> void: done2[0] += 1)
	layer.add_child(roll2)
	await frames(3)
	await send("pause")
	check(done2[0] == 1, "pause skips it")
	layer.queue_free()
	await frames(2)


# --- The cutscene command ------------------------------------------------------------------

func _cutscene_tests() -> void:
	print("== The cutscene 'credits' command")
	GameState.pending_arrival = ""
	_floor = (load(FLOOR_1) as PackedScene).instantiate()
	add_child(_floor)
	await frames(10)
	var cp := _floor.cutscene_player
	var c := Cutscene.new()
	c.id = "test_credits"
	c.lines = "say Corin: Go home.\nfade out 0.2\ncredits\nfade in 0.2\nflag test_after_credits"
	_finished.clear()
	cp.play(c)
	await send("interact")              # past Corin's line
	var t := 0.0
	while cp.credits_roll == null and t < 3.0:
		await wait(0.1)
		t += 0.1
	check(cp.credits_roll != null and cp.credits_roll.is_visible_in_tree(), "the roll appears over the cutscene")
	await wait(0.5)
	check(cp.is_playing() and cp.credits_roll != null, "the cutscene waits for it")
	await send("interact")
	check(cp.is_playing() and cp.credits_roll != null, "interact doesn't end it")
	await send("pause")
	await wait(0.6)
	check(cp.credits_roll == null, "pause ends the roll")
	check(GameState.has_flag("test_after_credits"), "the rest of the scene still plays")
	check(_finished.size() == 1 and not _finished[0][1], "and the scene ends normally, not skipped")
	check(not cp._root.visible and _floor.player.camera_rig.camera().current, "the game comes back")

	print("== Skipping before the credits")
	c = Cutscene.new()
	c.id = "test_skip_credits"
	c.lines = "wait 5\ncredits\nflag test_skipped_credits"
	_finished.clear()
	cp.play(c)
	await wait(0.2)
	await send("pause")
	await wait(0.3)
	check(not cp.is_playing() and cp.credits_roll == null, "skipping the scene skips the roll too")
	check(GameState.has_flag("test_skipped_credits"), "its flags are still set")
	_floor.queue_free()
	await frames(2)
