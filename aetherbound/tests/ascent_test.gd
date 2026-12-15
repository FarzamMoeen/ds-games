## Milestone 14 test: every floor of the climb, checked quickly (floors_test plays a sample in full).
## For every floor from 1 to the last one built (tests/floor_manifest.json):
##   - its FloorData, scene, music and ambience exist; the unlock chain runs 1 -> 2 -> ... -> last,
##     and the last floor's boss opens nothing (its ending says the Spire is still being built)
##   - generated floors: two enemy types, a boss stronger than the one below (landmarks stronger
##     still), four quests in a chain, four lore entries, four story events, loot and a shop that
##     load, gear that grows with the floor
##   - the floor loads: Waystone, camp, guide (with a quest) and merchant, three lore stones, every
##     enemy camp filled with its own skeletons, the sealed gate, roads that can be walked
##   - its boss arena loads with the boss in it
##   - snow falls on Frosthold
## Run:   godot --headless --path . res://tests/ascent_test.tscn
##        godot --path . res://tests/ascent_test.tscn -- --shots=/tmp/a   (window + a camp shot per floor)
## Exit code 0 = all checks passed.
extends Node

const START := {"helmet": true, "cape": true, "shield": "round", "weapon": "1h_sword"}
const MANIFEST := "res://tests/floor_manifest.json"

var _failures := 0
var _shots := ""
var _floor: FloorBase
var _p: Player
var _all := {}
var _last := 0
var _landmarks: Array = []


func _ready() -> void:
	StoryDirector.enabled = false
	SaveManager.save_dir = "user://test_saves/"
	SaveManager.autosave_enabled = false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shots="):
			_shots = a.trim_prefix("--shots=")
			DirAccess.make_dir_recursive_absolute(_shots)
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	_last = int(m["last"])
	_landmarks = Array(m["landmarks"]).map(func(x: Variant) -> int: return int(x))
	for e: Dictionary in m["floors"]:
		for k in ["n", "level", "unlocks"]:
			e[k] = int(e[k])
		_all[e.n] = e
	get_tree().current_scene = null
	GameState.start_new_game("Cartographer", START, false)
	_chain_tests()
	for n in range(3, _last + 1):
		_data_tests(_all[n])
	for n in range(1, _last + 1):
		await _scene_tests(n)
	await _snow_tests()
	GameState.in_game = false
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
		await get_tree().physics_frame


func shot(shot_name: String) -> void:
	if _shots == "" or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_shots.path_join(shot_name + ".png"))
	print("  shot  %s" % shot_name)


func goto(path: String, info: FloorData, arrival := "") -> void:
	GameState.pending_arrival = arrival
	SceneLoader.change_scene(path, info)
	await get_tree().process_frame
	var t := 0.0
	while SceneLoader.is_loading() and t < 30.0:
		await get_tree().process_frame
		t += get_process_delta_time()
	await wait(0.6)
	_floor = get_tree().current_scene as FloorBase
	_p = _floor.player if _floor else null


func boss_data(n: int) -> BossData:
	if n == 1:
		return load("res://data/bosses/first_warden.tres")
	if n == 2:
		return load("res://data/bosses/iron_warden.tres")
	return load("res://data/bosses/%s.tres" % _all[n].boss)


# --- The chain -----------------------------------------------------------------------------

func _chain_tests() -> void:
	print("== The climb, Floor 1 to Floor %d" % _last)
	check(_last >= 20 and _all.size() == _last - 2, "the manifest lists Floors 3 to %d" % _last)
	var chain := true
	var why := ""
	for n in range(1, _last + 1):
		var info := GameState.floor_data(n)
		var b := boss_data(n)
		var want := n + 1 if n < _last else 0
		if info == null or info.floor_number != n or not ResourceLoader.exists(info.scene_path) or b == null or b.unlocks_floor != want:
			chain = false
			why += " %d" % n
	check(chain, "every floor has its data and scene, and each boss opens the next floor%s" % (" (broken at%s)" % why if why != "" else ""))
	check(GameState.floor_data(_last + 1) == null, "there is no Floor %d yet" % (_last + 1))
	var ending := StoryDirector.get_event(_all[_last].gate + "_open")
	if _last == 100:
		check(ending != null and "THE KEYSTONE TURNS" in ending.cutscene.lines and "wakes up" in ending.cutscene.lines,
				"Floor 100's ending: the Keystone turns and everyone wakes up")
	else:
		check(ending != null and "FLOOR %d CLEARED" % _last in ending.cutscene.lines and "still being built" in ending.cutscene.lines,
				"the last floor's ending says the Spire is still being built")
	var rising := true
	var lv := 0
	for n in range(1, _last + 1):
		var l := GameState.floor_data(n).recommended_level
		rising = rising and l >= lv
		lv = l
	check(rising and GameState.floor_data(_last).recommended_level <= 100, "recommended levels never fall (Floor %d: %d)" % [_last, lv])


# --- Data, per generated floor ---------------------------------------------------------------

func _data_tests(f: Dictionary) -> void:
	var n: int = f.n
	var problems: Array[String] = []
	var info := GameState.floor_data(n)
	if info.music_town != f.music or not ResourceLoader.exists("res://assets/audio/music/%s.ogg" % f.music) \
			or not ResourceLoader.exists("res://assets/audio/ambience/%s.ogg" % info.ambience):
		problems.append("audio")
	var thrall := load("res://data/enemies/%s.tres" % f.thrall) as EnemyData
	var sentinel := load("res://data/enemies/%s.tres" % f.sentinel) as EnemyData
	if thrall == null or sentinel == null or thrall.loot_table == null or sentinel.loot_table == null or sentinel.level <= thrall.level - 1:
		problems.append("enemies")
	var b := boss_data(n)
	var below := n - 1 if not _landmarks.has(n - 1) else n - 2
	var prev := boss_data(below)
	if not (b.max_health > prev.max_health and b.base_damage >= prev.base_damage and b.level >= prev.level):
		problems.append("boss not tougher than Floor %d" % below)
	var plain := n - 1
	while _landmarks.has(plain):
		plain -= 1
	if _landmarks.has(n) and not b.max_health > boss_data(plain).max_health:
		problems.append("landmark boss not stronger than its neighbour")
	if b.phases.size() != 3 or b.phases[2].summon_data == null or (load("res://data/loot/%s.tres" % f.boss) as LootTable).minimum_rarity != Rarity.Tier.EPIC:
		problems.append("boss phases or loot")
	var chain := ["welcome", "hunt", "survey", "warden"]
	for i in chain.size():
		var q := ItemDB.get_quest("%s_%s" % [f.prefix, chain[i]])
		if q == null or (i > 0 and q.prerequisite != "%s_%s" % [f.prefix, chain[i - 1]]):
			problems.append("quest " + chain[i])
	var lore := 0
	for e in StoryDirector.all_lore():
		lore += 1 if e.floor_number == n else 0
	if lore != 4:
		problems.append("%d lore" % lore)
	for id in ["floor%d_arrival" % n, f.gate + "_wakes", f.boss + "_wakes", f.gate + "_open"]:
		if StoryDirector.get_event(id) == null:
			problems.append("event " + id)
	var sigil := ItemDB.get_item(f.sigil)
	if sigil == null or sigil.required_level < GameState.floor_data(n).recommended_level:
		problems.append("sigil")
	check(problems.is_empty(), "Floor %d %s: data%s" % [n, f.name, "" if problems.is_empty() else " (%s)" % ", ".join(problems)])


# --- Each floor, loaded --------------------------------------------------------------------------

func terrain_h(x: float, z: float) -> float:
	return (_floor.get_node("Terrain") as IslandTerrain).height_at(x, z)


func _scene_tests(n: int) -> void:
	var info := GameState.floor_data(n)
	if n >= 3:
		while GameState.character.level < int(_all[n].level):     # the guide's quests need the floor's level
			GameState.character.add_xp(5000)
	await goto(info.scene_path, info)
	var problems: Array[String] = []
	if _floor == null or _floor.scene_key() != "floor_%03d" % n or GameState.current_floor != n:
		check(false, "Floor %d loads" % n)
		return
	if _p == null or _p.global_position.distance_to(_floor.spawn_waystone.spawn_point.global_position) > 2.0:
		problems.append("not at the Waystone")
	if _floor.current_zone == null or not _floor.current_zone.is_safe_zone:
		problems.append("camp not safe")
	var npcs := 0
	var lore := 0
	for x in get_tree().get_nodes_in_group("interactable"):
		npcs += 1 if x is Npc else 0
		lore += 1 if x is LoreStone else 0
	if n >= 3 and (npcs != 2 or lore != 3):
		problems.append("%d NPCs, %d lore stones" % [npcs, lore])
	if n >= 3:
		var f: Dictionary = _all[n]
		var kinds := {}
		var full := true
		for s in _floor.get_node("Enemies").get_children():
			var sp := s as EnemySpawner
			full = full and sp.enemies.size() == sp.count
			kinds[sp.enemy_data.id] = true
		if not full or kinds.keys().size() != 2 or not kinds.has(f.thrall) or not kinds.has(f.sentinel):
			problems.append("enemy camps")
		var gate := _floor.get_node("Ridge/Gate") as SceneDoor
		if not gate.is_sealed() or not gate.target_scene.ends_with("%s.tscn" % f.arena):
			problems.append("gate")
		for x in get_tree().get_nodes_in_group("interactable"):
			if x is Npc and (x as Npc).npc_id == f.guide and (x as Npc).marker_text() != "!":
				problems.append("guide has no quest")
		# The roads: camp to ridge, camp to each site, in 4 m steps.
		var worst := 0.0
		for route: Array in [[Vector2(0, 42), Vector2(2, 0), Vector2(6, -40), Vector2(4, -80), Vector2(2, -112), Vector2(0, -134)],
				[Vector2(0, 30), Vector2(58, -3), Vector2(105, -30)], [Vector2(0, 30), Vector2(-60, 28), Vector2(-110, 45)]]:
			for i in route.size() - 1:
				var a: Vector2 = route[i]
				var b: Vector2 = route[i + 1]
				var steps := maxi(1, int(a.distance_to(b) / 4.0))
				var last := terrain_h(a.x, a.y)
				for k in range(1, steps + 1):
					var p := a.lerp(b, float(k) / steps)
					var h := terrain_h(p.x, p.y)
					worst = maxf(worst, absf(h - last))
					last = h
		if worst >= 3.0:
			problems.append("road too steep (%.1f m)" % worst)
		if AudioManager.music_track != f.music:
			problems.append("music %s" % AudioManager.music_track)
	check(problems.is_empty(), "Floor %d (%s) loads and holds together%s" % [n, info.display_name, "" if problems.is_empty() else ": " + ", ".join(problems)])
	if n >= 6:
		await shot("a%02d_camp" % n)
	if n >= 3:
		var f: Dictionary = _all[n]
		var arena := load("res://data/floors/%s.tres" % f.arena) as FloorData
		await goto(arena.scene_path, arena, f.arena + "_entrance")
		var boss: Boss = null
		for i in 300:
			boss = get_tree().get_first_node_in_group("boss") as Boss
			if boss:
				break
			await frames(1)
		check(_floor != null and _floor.scene_key() == f.arena and boss != null and boss.data.id == f.boss and arena.floor_number == n,
				"Floor %d's arena, %s, holds %s" % [n, arena.display_name, f.boss_name])
		if n >= 6 and boss:
			_p.teleport_to(Transform3D(Basis(Vector3.UP, PI), boss.global_position + Vector3(0, 0.5, -12)))
			await wait(0.4)
			await shot("a%02d_arena" % n)


func _snow_tests() -> void:
	print("== Snow")
	var info := GameState.floor_data(6)
	await goto(info.scene_path, info)
	check(info.weather_weights.has("snow") and Atmosphere.WEATHER.has("snow"), "Frosthold has snow in its weather")
	_floor.atmosphere.set_weather("snow", true)
	await frames(3)
	check(_floor.atmosphere.snow.emitting and not _floor.atmosphere.rain.emitting, "snow falls, and no rain")
	await wait(2.5)
	await shot("a_snow")
	_floor.atmosphere.set_weather("clear", true)
	await frames(2)
	check(not _floor.atmosphere.snow.emitting, "and stops when the weather clears")
