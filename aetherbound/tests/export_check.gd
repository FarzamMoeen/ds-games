## Release check: runs INSIDE an exported build, to show the shipped game data works outside the
## editor. Release templates refuse a scene on the command line, so tools/export.sh check builds
## a third preset, "Linux (release check)", whose `release_check` feature makes this the main
## scene (project.godot: run/main_scene.release_check). It plays the real path through the game:
## title -> new character -> Floor 1 -> save -> load -> Floor 100 -> the Keystone ending and its
## credits roll -> back to the title, and checks every floor's data is in the pack.
## Run:   tools/export.sh check     (builds build/check/ and runs it; exit code 0 = all passed)
##        build/check/Aetherbound.x86_64 -- --shots=/tmp/x     (with screenshots)
extends Node

const SLOT := 2                               # the third slot, in a test-only folder

var _failures := 0
var _shots := ""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			_shots = a.trim_prefix("--shots=")
			DirAccess.make_dir_recursive_absolute(_shots)
	print("== Release check (%s, %s)" % [OS.get_name(), "exported" if OS.has_feature("template") else "editor"])
	check(OS.has_feature("template") and OS.has_feature("release_check"), "running from an exported build")
	StoryDirector.enabled = false              # the ending is played by hand below
	SaveManager.save_dir = "user://test_saves_export/"   # never touch real saves
	get_tree().current_scene = null            # survive SceneLoader's scene changes
	await _run()
	_cleanup()
	print("\n%s: %d check(s) failed" % ["FAILED" if _failures else "ALL PASSED", _failures])
	get_tree().quit(1 if _failures else 0)


func check(ok: bool, what: String) -> void:
	print(("  ok    " if ok else "  FAIL  ") + what)
	if not ok:
		_failures += 1


func wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, false, true).timeout


func shot(shot_name: String) -> void:
	if _shots == "" or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_shots.path_join(shot_name + ".png"))
	print("  shot  %s" % shot_name)


func send(action: String) -> void:
	for pressed in [true, false]:
		var ev := InputEventAction.new()
		ev.action = action
		ev.pressed = pressed
		Input.parse_input_event(ev)
		await get_tree().process_frame


func until_loaded(limit := 60.0) -> void:
	var t := 0.0
	await get_tree().process_frame
	while SceneLoader.is_loading() and t < limit:
		await get_tree().process_frame
		t += get_process_delta_time()
	await wait(0.5)


func _run() -> void:
	print("== The pack")
	var missing: Array[int] = []
	for n in range(1, 101):
		var d := GameState.floor_data(n)
		if d == null or not ResourceLoader.exists(d.scene_path):
			missing.append(n)
	check(missing.is_empty(), "all 100 floors and their scenes are in the pack %s" % [missing])
	check(not FileAccess.file_exists("res://tools/floorgen.py") and not FileAccess.file_exists("res://docs/MILESTONES.md"),
			"the tools and docs are left out")

	print("== Title")
	SceneLoader.change_scene("res://scenes/menus/main_menu.tscn")
	await until_loaded()
	var menu := get_tree().current_scene
	check(menu != null and menu.name == "MainMenu", "the title screen loads")
	if menu == null:
		return
	check((menu.get_node("%CreditsPanel/VBox/Text") as Label).text == Credits.as_text(), "with the credits")
	await shot("x01_title")

	print("== A new game")
	menu.begin_button.pressed.emit()
	menu.name_edit.text = "Releasetester"
	menu.slot_option.select(SLOT)
	menu.enter_button.pressed.emit()
	await until_loaded()
	var f1 := get_tree().current_scene as FloorBase
	check(f1 != null and GameState.current_floor == 1, "Floor 1 loads")
	if f1 == null:
		return
	await wait(1.0)
	check(f1.player.is_on_floor(), "the climber stands on the ground")
	await shot("x02_floor1")

	print("== Saving and loading")
	SaveManager.current_slot = SLOT
	check(SaveManager.save_game("manual", SLOT), "the game saves to the user folder")
	check(SaveManager.has_save(SLOT), "and the save is there")
	GameState.return_to_title()
	await until_loaded()
	check(SaveManager.load_game(SLOT), "it loads again")
	await until_loaded()
	var back := get_tree().current_scene as FloorBase
	check(back != null and GameState.character_name == "Releasetester", "back on Floor 1 as Releasetester")

	print("== Floor 100 and the ending")
	GameState.highest_floor_unlocked = 100
	check(GameState.enter_floor(100), "the Waystone carries the climber to Floor 100")
	await until_loaded()
	var top := get_tree().current_scene as FloorBase
	check(top != null and GameState.current_floor == 100, "the Keystone loads")
	if top == null:
		return
	await wait(1.0)
	check(top.player.is_on_floor(), "the climber stands on the top of the Spire")
	await shot("x03_floor100")
	var ending: StoryEvent = null
	for e in StoryDirector.events:
		if e.id == "one_hundredth_gate_open":
			ending = e
	check(ending != null, "the ending is in the pack")
	if ending == null:
		return
	var cp := top.cutscene_player
	cp.play(ending.cutscene)
	var saw_title := false
	var t := 0.0
	while cp.is_playing() and cp.credits_roll == null and t < 90.0:
		if cp._title.text.begins_with("THE KEYSTONE TURNS") and cp._title.modulate.a > 0.5 and not saw_title:
			saw_title = true
			await shot("x04_keystone_turns")
		await send("interact")                 # read ahead through the lines
		await wait(0.25)
		t += 0.25
	check(saw_title, "THE KEYSTONE TURNS")
	check(cp.credits_roll != null, "the credits roll after Corin's farewell")
	if cp.credits_roll:
		await wait(6.0)
		await shot("x05_credits")
		await send("pause")
	t = 0.0
	while cp.is_playing() and t < 10.0:
		await wait(0.1)
		t += 0.1
	check(not cp.is_playing(), "the ending finishes")
	await shot("x06_after")

	print("== Back to the title")
	GameState.return_to_title()
	await until_loaded()
	check(get_tree().current_scene != null and get_tree().current_scene.name == "MainMenu", "Return to Title")


## Remove what the check wrote: the test save folder.
func _cleanup() -> void:
	var dir := ProjectSettings.globalize_path(SaveManager.save_dir)
	var d := DirAccess.open(dir)
	if d:
		for f in d.get_files():
			d.remove(f)
		DirAccess.remove_absolute(dir)
