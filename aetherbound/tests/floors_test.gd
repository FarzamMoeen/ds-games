## Milestones 11 and 14 test: the generated floors (Floor 3 up), each played the way a climber
## would: by default Floors 3, 4 and 5, plus 6, and the landmarks 10, 25, 50, 75, 90 and 100.
## ascent_test checks every floor more quickly. For each floor played:
##   - data: FloorData, enemies, boss, items, loot, quests, story events, lore
##   - the floor: camp, Waystone, zones, NPCs, merchant, lore stones, spawners all filled with
##     the floor's own skeletons, music and ambience, a walkable climb from the camp to the gate
##   - the four quests: welcome (meet the merchant, see the first site), the hunt (kills and a
##     material), the survey (second site, ridge, examine the sealed gate; the guide opens it),
##     the warden (through the gate, defeat the boss)
##   - the gate, the arena and the boss: dormant, three phases, summons, defeat, epic loot,
##     the next floor unlocked (none after the last floor), back through the gate, the sigil
##   - the floor's story events become eligible at the right moments
##   - Waystone travel lists every floor up to the highest one unlocked
## Run:   godot --headless --path . res://tests/floors_test.tscn   [-- --floors=all | --floors=7,8]
##        godot --path . res://tests/floors_test.tscn -- --shots=/tmp/f   (window + screenshots)
## Exit code 0 = all checks passed.
extends Node

const START := {"helmet": true, "cape": true, "shield": "round", "weapon": "1h_sword"}
## The ids of every generated floor (written by tools/make_floors.py).
const MANIFEST := "res://tests/floor_manifest.json"
## Floors played in full by default (pass --floors=6,7,8 or --floors=all for others).
const DEFAULT_FLOORS := [3, 4, 5, 6, 10, 25, 50, 75, 90, 100]
const SITES := {"site_a": Vector2(105, -30), "site_b": Vector2(-110, 45), "ridge": Vector2(0, -138)}

var _failures := 0
var _shots := ""
var _floor: FloorBase
var _p: Player
var _events: Array[String] = []
var _notices: Array[String] = []
var _all := {}          # floor number -> manifest entry
var _last := 0
var _played: Array[int] = []
var _landmarks: Array = []


func _ready() -> void:
	StoryDirector.enabled = false          # cutscenes are checked for eligibility, not played
	SaveManager.save_dir = "user://test_saves/"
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
	var play: Array = DEFAULT_FLOORS.filter(func(n: int) -> bool: return n <= _last)
	for a in OS.get_cmdline_user_args():
		if a == "--floors=all":
			play = range(3, _last + 1)
		elif a.begins_with("--floors="):
			play = Array(a.trim_prefix("--floors=").split(",")).map(func(x: String) -> int: return int(x))
	get_tree().current_scene = null
	EventBus.boss_engaged.connect(_on_boss_event.bind("engaged"))
	EventBus.boss_phase_changed.connect(_on_phase)
	EventBus.boss_defeated.connect(_on_boss_event.bind("defeated"))
	EventBus.notice.connect(_on_notice)
	GameState.start_new_game("Summitseeker", START, false)
	for id in ["first_steps", "north_road", "chapel_bones", "below_lumen", "the_first_gate", "highland_welcome",
			"rustfall_quarry", "second_gate", "the_cold_seal", "the_iron_warden"]:
		GameState.quests.entries[id] = {"state": "done", "progress": []}
	for f in ["boss:first_warden", "boss:iron_warden", "second_gate_unsealed", "met_hadda"]:
		GameState.set_flag(f)
	GameState.highest_floor_unlocked = 3
	for n: int in play:
		var f: Dictionary = _all[n]
		GameState.highest_floor_unlocked = maxi(GameState.highest_floor_unlocked, n)
		_played.append(n)
		# A long run fills the 40-slot pack with boss loot; start each floor with an empty pack
		# (equipment stays on), as a climber who sold their spoils would.
		GameState.character.inventory.fill(null)
		GameState.character.changed.emit()
		_data_tests(f)
		await _floor_tests(f)
		await _quest_tests(f)
		await _arena_tests(f)
		await _return_tests(f)
	await _travel_tests()
	GameState.in_game = false
	print("\n%s: %d check(s) failed" % ["FAILED" if _failures else "ALL PASSED", _failures])
	get_tree().quit(1 if _failures else 0)


func _on_boss_event(_b: Node, what: String) -> void:
	_events.append(what)


func _on_phase(_b: Node, i: int) -> void:
	_events.append("phase%d" % i)


func _on_notice(text: String, _k: String) -> void:
	_notices.append(text)


func check(ok: bool, what: String) -> void:
	print(("  ok    " if ok else "  FAIL  ") + what)
	if not ok:
		_failures += 1


func wait(seconds: float) -> void:
	await get_tree().create_timer(seconds, true, false, true).timeout


func frames(n: int) -> void:
	for i in n:
		await get_tree().physics_frame


func until(cond: Callable, max_frames := 300) -> bool:
	for i in max_frames:
		if cond.call():
			return true
		await frames(1)
	return cond.call()


func shot(shot_name: String) -> void:
	if _shots == "" or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_shots.path_join(shot_name + ".png"))
	print("  shot  %s" % shot_name)


func until_loaded(timeout := 30.0) -> void:
	var t := 0.0
	await get_tree().process_frame
	while SceneLoader.is_loading() and t < timeout:
		await get_tree().process_frame
		t += get_process_delta_time()
	await wait(0.8)
	_floor = get_tree().current_scene as FloorBase
	_p = _floor.player if _floor else null


func goto(path: String, info: FloorData, arrival := "") -> void:
	GameState.pending_arrival = arrival
	SceneLoader.change_scene(path, info)
	await until_loaded()


func place(pos: Vector3, face := Vector3.FORWARD) -> void:
	_p.teleport_to(Transform3D(Basis(Vector3.UP, atan2(-face.x, -face.z)), pos + Vector3.UP * 0.2))
	_p.facing = face
	await frames(4)


func ground(x: float, z: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(Vector3(x, 200, z), Vector3(x, -100, z), 1)
	var hit := _floor.get_world_3d().direct_space_state.intersect_ray(q)
	return (hit["position"] as Vector3).y if not hit.is_empty() else -999.0


func terrain_ground(x: float, z: float) -> float:
	return (_floor.get_node("Terrain") as IslandTerrain).height_at(x, z)


func npc(id: String) -> Npc:
	for n in get_tree().get_nodes_in_group("interactable"):
		if n is Npc and (n as Npc).npc_id == id:
			return n
	return null


## Talk to `id` until the conversation ends, picking the first choice (or the last one).
func talk(id: String, last_choice := false) -> Array[String]:
	var said: Array[String] = []
	var box := _floor.dialogue_box
	await place(npc(id).global_position + npc(id).global_basis.z * 2.2, -npc(id).global_basis.z)
	npc(id).talk(_p)
	var guard := 0
	while box.is_open() and guard < 300:
		guard += 1
		await frames(1)
		var options := box.choice_texts()
		if options.size() > 0:
			box.choose(options.size() - 1 if last_choice else 0)
		else:
			said.append(box.current_text())
			box.advance()
	await frames(2)
	return said


func boss() -> Boss:
	return get_tree().get_first_node_in_group("boss") as Boss


func builder() -> DungeonBuilder:
	return _floor.get_node("Dungeon") as DungeonBuilder


func gate() -> SceneDoor:
	return _floor.get_node("Ridge/Gate") as SceneDoor


func event_eligible(id: String) -> bool:
	return StoryDirector.is_eligible(StoryDirector.get_event(id))


func status(q: String) -> QuestLog.Status:
	return GameState.quests.status(q)


func has_item(id: String, min_rarity := 0) -> bool:
	for inst in GameState.character.inventory:
		if inst and (inst as ItemInstance).item.id == id and (inst as ItemInstance).rarity >= min_rarity:
			return true
	return false


# --- Data ----------------------------------------------------------------------------------

func _data_tests(f: Dictionary) -> void:
	print("== Floor %d: data" % f.n)
	var info := GameState.floor_data(f.n)
	check(info != null and info.floor_number == f.n and info.outdoors, "FloorData for Floor %d (%s)" % [f.n, info.display_name if info else "?"])
	check(info != null and info.music_town == f.music and info.ambience == f.ambience, "its own music and ambience (%s, %s)" % [f.music, f.ambience])
	check(ResourceLoader.exists("res://assets/audio/music/%s.ogg" % f.music) and ResourceLoader.exists("res://assets/audio/ambience/%s.ogg" % f.ambience),
			"the audio files exist")
	var thrall := load("res://data/enemies/%s.tres" % f.thrall) as EnemyData
	var sentinel := load("res://data/enemies/%s.tres" % f.sentinel) as EnemyData
	check(thrall != null and sentinel != null and sentinel.level > thrall.level, "two enemy types (levels %d and %d)" % [thrall.level, sentinel.level])
	var drops := false
	for it in sentinel.loot_table.items:
		drops = drops or it.id == f.material
	check(drops and ItemDB.get_item(f.material).kind == ItemData.Kind.MATERIAL, "Sentinels drop %s" % f.material)
	var b := load("res://data/bosses/%s.tres" % f.boss) as BossData
	check(b != null and b.display_name == f.boss_name and b.phases.size() == 3, "%s has three phases" % f.boss_name)
	check(b.unlocks_floor == f.unlocks and b.defeat_flag == "boss:" + f.boss, "the fall unlocks floor %d" % f.unlocks)
	check(b.phases[2].summon_data != null and b.phases[2].summon_data.id == f.thrall, "summons %s" % f.thrall)
	if f.n > 3:
		# The floor below, or the one below that if it was a landmark (landmark bosses are stronger).
		var below: int = f.n - 1 if not _landmarks.has(f.n - 1) else f.n - 2
		var prev := load("res://data/bosses/%s.tres" % _all[below].boss) as BossData
		check(b.max_health > prev.max_health and b.base_damage > prev.base_damage and b.level >= prev.level,
				"tougher than the floor below (%d HP vs %d)" % [b.max_health, prev.max_health])
	check((load("res://data/loot/%s.tres" % f.boss) as LootTable).minimum_rarity == Rarity.Tier.EPIC, "boss loot is epic or better")
	for q in ["welcome", "hunt", "survey", "warden"]:
		check(ItemDB.get_quest("%s_%s" % [f.prefix, q]) != null, "quest %s_%s" % [f.prefix, q])
	check(ItemDB.get_quest(f.prefix + "_survey").prerequisite == f.prefix + "_hunt"
			and ItemDB.get_quest(f.prefix + "_warden").prerequisite == f.prefix + "_survey", "the quests form a chain")
	check(ItemDB.get_item(f.sigil) != null and ItemDB.get_item(f.sigil).slot == ItemData.Slot.TRINKET, "the sigil exists")
	for id in ["floor%d_arrival" % f.n, f.gate + "_wakes", f.boss + "_wakes", f.gate + "_open"]:
		var e := StoryDirector.get_event(id)
		check(e != null and e.cutscene != null and e.cutscene.lines.length() > 40, "story event %s" % id)
	var lore := 0
	for e in StoryDirector.all_lore():
		if e.floor_number == f.n:
			lore += 1
	check(lore == 4, "four lore entries on Floor %d" % f.n)


# --- The floor -----------------------------------------------------------------------------

func _floor_tests(f: Dictionary) -> void:
	print("== Floor %d: the world" % f.n)
	var sheet := GameState.character
	while sheet.level < f.level:
		sheet.add_xp(2000)
	await goto("res://scenes/world/floors/%s/%s.tscn" % [f.key, f.key], GameState.floor_data(f.n))
	check(_floor != null and _floor.scene_key() == f.key and GameState.current_floor == f.n, "on Floor %d (level %d)" % [f.n, sheet.level])
	check(_p != null and _p.is_on_floor() and _p.global_position.distance_to(_floor.spawn_waystone.spawn_point.global_position) < 2.0,
			"standing at the Waystone")
	check(_floor.current_zone != null and _floor.current_zone.zone_name == f.camp and _floor.current_zone.is_safe_zone,
			"%s is a safe zone" % f.camp)
	check(event_eligible("floor%d_arrival" % f.n), "the arrival cutscene is due")
	await wait(0.4)
	check(AudioManager.music_track == f.music and AudioManager.ambience_track == f.ambience, "the floor's music plays (%s)" % AudioManager.music_track)
	check(_floor.atmosphere != null, "day, night and weather")
	check(npc(f.guide) != null and npc(f.merchant) != null and npc(f.merchant).merchant != null, "the guide and the merchant are in camp")
	check(npc(f.guide).marker_text() == "!", "the guide has a quest (!)")
	var lore_stones := get_tree().get_nodes_in_group("interactable").filter(func(n: Node) -> bool: return n is LoreStone)
	check(lore_stones.size() == 3, "three lore stones")
	var full := true
	var kinds := {}
	for s in _floor.get_node("Enemies").get_children():
		var sp := s as EnemySpawner
		full = full and sp.enemies.size() == sp.count
		kinds[sp.enemy_data.id] = true
	check(full, "every camp of skeletons found room to spawn")
	check(kinds.size() == 2 and kinds.has(f.thrall) and kinds.has(f.sentinel), "the floor's own skeletons (%s)" % str(kinds.keys()))
	# Heights: the plateaus hold.
	var camp := ground(0, 42)
	var ridge := ground(0, -135)
	check(absf(camp - 20.0) < 1.5 and absf(ridge - 46.0) < 1.5, "camp at %.1f m, ridge at %.1f m" % [camp, ridge])
	# The road from the camp to the ridge, and the paths to the two sites, are walkable climbs.
	var routes := {"ridge": [Vector2(0, 42), Vector2(2, 0), Vector2(6, -40), Vector2(4, -80), Vector2(2, -112), Vector2(0, -134)]}
	for site in ["site_a", "site_b"]:
		var to: Vector2 = SITES[site]
		routes[site] = [Vector2(0, 30), Vector2(roundf(to.x * 0.55), roundf(30 + (to.y - 30) * 0.55 + (-10 if site == "site_b" else 0))), to]
	for route: String in routes:
		var pts: Array = routes[route]
		var worst := 0.0
		for i in pts.size() - 1:
			var a: Vector2 = pts[i]
			var b: Vector2 = pts[i + 1]
			var steps := maxi(1, int(a.distance_to(b) / 4.0))
			var last := terrain_ground(a.x, a.y)
			for k in range(1, steps + 1):
				var p := a.lerp(b, float(k) / steps)
				var h := terrain_ground(p.x, p.y)
				worst = maxf(worst, absf(h - last))
				last = h
		check(worst < 3.0, "the way to the %s is a walkable climb (worst 4 m step %.1f m)" % [route, worst])
	check(gate().is_sealed() and String(f.get("guide_short", f.guide.capitalize())) in gate().locked_text, "the gate is sealed and hints at the guide")
	await shot("f%d_01_camp" % f.n)
	await place(Vector3(0, ground(0, -132), -132), Vector3.FORWARD)
	await shot("f%d_02_gate" % f.n)
	await place(Vector3(70, ground(70, -10), -10), Vector3(1, 0, -0.4).normalized())
	await shot("f%d_03_site_a" % f.n)
	await place(Vector3(-80, ground(-80, 40), 40), Vector3(-1, 0, 0.1).normalized())
	await shot("f%d_04_site_b" % f.n)


# --- The quests ----------------------------------------------------------------------------

func _quest_tests(f: Dictionary) -> void:
	print("== Floor %d: the quests" % f.n)
	var welcome: String = f.prefix + "_welcome"
	var hunt: String = f.prefix + "_hunt"
	var survey: String = f.prefix + "_survey"
	var warden: String = f.prefix + "_warden"
	var sheet := GameState.character
	await talk(f.guide)
	check(status(welcome) == QuestLog.Status.ACTIVE, "the guide gives the welcome quest")
	await talk(f.merchant, true)
	check(GameState.quests.objective_done(welcome, 0) and not _floor.shop_menu.is_open(), "meeting the merchant counts")
	check(status(hunt) != QuestLog.Status.ACTIVE, "the merchant's hunt waits for the welcome")
	var a: Vector2 = SITES.site_a
	await place(Vector3(a.x - 20, ground(a.x - 20, a.y), a.y))
	await until(func() -> bool: return status(welcome) == QuestLog.Status.READY)
	check(status(welcome) == QuestLog.Status.READY, "seeing %s: ready" % f.site_a)
	await talk(f.guide)
	check(status(welcome) == QuestLog.Status.DONE, "the guide takes the welcome quest")

	await talk(f.merchant)
	check(status(hunt) == QuestLog.Status.ACTIVE, "the merchant gives the hunt")
	_p.health.set_max(100000.0)
	var killed := {f.thrall: 0, f.sentinel: 0}
	for e in get_tree().get_nodes_in_group("enemy"):
		var en := e as Enemy
		if en and not en.is_dead() and killed.has(en.data.id):
			en.health.damage(en.health.current + 10.0)
			killed[en.data.id] += 1
	await frames(4)
	check(killed[f.thrall] >= 6 and killed[f.sentinel] >= 2, "breaking the floor's skeletons (%d thralls, %d sentinels)" % [killed[f.thrall], killed[f.sentinel]])
	check(GameState.quests.objective_done(hunt, 0) and GameState.quests.objective_done(hunt, 1), "the kills count")
	for d in get_tree().get_nodes_in_group("loot"):
		d.queue_free()
	await frames(2)
	var held := sheet.count_of(f.material)
	if held < 4:
		sheet.add_item(ItemInstance.create(ItemDB.get_item(f.material), 4 - held))
	await frames(2)
	check(status(hunt) == QuestLog.Status.READY, "with four %s: ready" % f.material)
	await talk(f.merchant)
	check(status(hunt) == QuestLog.Status.DONE and sheet.count_of(f.material) == 0, "the merchant takes the %s" % f.material)

	await talk(f.guide)
	check(status(survey) == QuestLog.Status.ACTIVE, "the guide gives the survey")
	var b: Vector2 = SITES.site_b
	await place(Vector3(b.x + 18, ground(b.x + 18, b.y - 8), b.y - 8))
	await until(func() -> bool: return GameState.quests.objective_done(survey, 0))
	check(GameState.quests.objective_done(survey, 0), "finding %s" % f.site_b)
	await place(Vector3(0, ground(0, -136), -136))
	await until(func() -> bool: return GameState.quests.objective_done(survey, 1))
	check(GameState.quests.objective_done(survey, 1), "climbing to %s" % f.ridge)
	gate().interact(_p)
	await frames(2)
	check(status(survey) == QuestLog.Status.READY and _floor.scene_key() == f.key, "examining the sealed gate: ready (and it stays shut)")
	check(not event_eligible(f.gate + "_wakes"), "the gate-waking cutscene waits")
	await talk(f.guide)
	check(status(survey) == QuestLog.Status.DONE and GameState.has_flag(f.gate + "_unsealed"), "the guide opens the seal")
	check(status(warden) == QuestLog.Status.ACTIVE, "and sends you through")
	check(event_eligible(f.gate + "_wakes"), "the gate-waking cutscene is due")
	check(not gate().is_sealed(), "the gate is open")


# --- The arena -----------------------------------------------------------------------------

func _arena_tests(f: Dictionary) -> void:
	print("== Floor %d: %s" % [f.n, f.boss_name])
	gate().interact(_p)
	await until_loaded()
	check(_floor != null and _floor.scene_key() == f.arena, "the gate leads into %s" % f.arena)
	check(_floor.floor_data.floor_number == f.n, "still Floor %d" % f.n)
	check(GameState.quests.objective_done(f.prefix + "_warden", 0), "passing the gate counts")
	var b := builder()
	var w: Boss = null
	for i in 300:
		w = boss()
		if w and w.model.current_clip() != "":
			break
		await frames(1)
	check(w != null and w.data.id == f.boss and not w.engaged, "%s waits, dormant" % f.boss_name)
	check(event_eligible(f.boss + "_wakes"), "the introduction is due")
	check(b.lore_stones.size() == 1 and b.lore_stones[0].entry.floor_number == f.n, "a lore stone in the arena")
	_p.health.set_max(100000.0)
	for e in get_tree().get_nodes_in_group("enemy"):
		if e != w and e is Enemy:
			(e as Enemy).queue_free()
	_events.clear()
	_notices.clear()
	await place(w.global_position + Vector3(0, 0, -9), Vector3.BACK)
	check(await until(func() -> bool: return w.engaged), "walking up wakes %s" % f.boss_name)
	await wait(2.5)
	check(_floor.hud.boss_bar.visible and f.boss_name.to_upper() in _floor.hud.boss_bar._name.text.to_upper(), "the boss bar names %s" % f.boss_name)
	await shot("f%d_05_boss" % f.n)
	w.health.damage(w.health.max_health * 0.45)
	check(await until(func() -> bool: return _events.has("phase1"), 400), "below 60%: phase 2")
	w.health.damage(w.health.current - w.health.max_health * 0.25)
	check(await until(func() -> bool: return _events.has("phase2"), 400), "below 30%: phase 3")
	var summoned := await until(func() -> bool:
		for e in get_tree().get_nodes_in_group("enemy"):
			if e != w and e is Enemy and (e as Enemy).data.id == f.thrall:
				return true
		return false, 400)
	check(summoned, "%s calls %ss" % [f.boss_name, f.thrall])
	for d in get_tree().get_nodes_in_group("loot"):
		d.queue_free()
	var before := GameState.highest_floor_unlocked
	w.health.damage(w.health.current + 10.0)
	await frames(6)
	check(_events.has("defeated") and w.is_dead() and GameState.has_flag("boss:" + f.boss), "%s falls, and it is remembered" % f.boss_name)
	if f.unlocks > 0:
		check(GameState.highest_floor_unlocked == f.unlocks and _notices.has("Floor %d unlocked." % f.unlocks), "Floor %d is unlocked" % f.unlocks)
	else:
		check(GameState.highest_floor_unlocked == before and not _notices.any(func(t: String) -> bool: return "unlocked" in t),
				"no floor above this one")
	check(status(f.prefix + "_warden") == QuestLog.Status.READY, "the warden quest is ready")
	var epic := 0
	for d in get_tree().get_nodes_in_group("loot"):
		var ld := d as LootDrop
		if ld.item and ld.item.rarity >= Rarity.Tier.EPIC:
			epic += 1
	check(epic == 2, "two epic (or better) items drop")
	await wait(0.6)
	check(b.chests[0].is_present(), "the hoard appears")
	b.chests[0].interact(_p)
	await frames(2)
	check(b.chests[0].opened, "it opens")


func _return_tests(f: Dictionary) -> void:
	print("== Floor %d: home" % f.n)
	builder().entrance.interact(_p)
	await until_loaded()
	check(_floor.scene_key() == f.key and _p.global_position.distance_to(gate().arrival.global_position) < 1.5, "back at the gate")
	check(event_eligible(f.gate + "_open"), "the gate-opening cutscene is due")
	check(not event_eligible(f.boss + "_wakes"), "the boss introduction never plays again")
	_floor.get_node("Enemies").queue_free()
	await frames(2)
	check(npc(f.guide).marker_text() == "?", "the guide waits with a ?")
	await talk(f.guide)
	check(status(f.prefix + "_warden") == QuestLog.Status.DONE and has_item(f.sigil, Rarity.Tier.EPIC), "the guide hands over the %s" % f.sigil)
	var after := await talk(f.guide)
	var mention := false
	for line in after:
		mention = mention or f.after in line
	check(mention, "the guide talks about what comes next (%s)" % f.after)
	await talk(f.merchant, true)
	check(not _floor.dialogue_box.is_open() and not _floor.shop_menu.is_open(), "the merchant's dialogue ends cleanly (Farewell)")
	await talk(f.merchant)
	check(_floor.shop_menu.is_open(), "the merchant's shop opens")
	_floor.shop_menu.close()
	await frames(2)


# --- Travel --------------------------------------------------------------------------------

func _travel_tests() -> void:
	print("== Waystone travel")
	GameState.highest_floor_unlocked = _last          # as after the whole climb
	await place(_floor.spawn_waystone.spawn_point.global_position)
	var rest := _floor.spawn_waystone.get_node("Rest") as WaystoneRest
	rest.interact(_p)
	var menu := _floor.waystone_menu
	check(menu.is_open() and menu.destinations == range(1, _last + 1), "the Waystone lists all %d floors" % _last)
	var named := true
	for n in range(3, _last + 1):
		var b := menu.find_child("Floor%d" % n, true, false) as Button
		named = named and b != null and String(_all[n].name) in b.text
	check(named, "each by its name")
	await frames(3)
	check(menu.scroll.custom_minimum_size.y < 8.5 * 54.0 and menu.scroll.get_v_scroll_bar().max_value > menu.scroll.size.y + 1.0,
			"the list scrolls (%d buttons; %.0f of %.0f px show)" % [_last + 2, menu.scroll.size.y, menu.scroll.get_v_scroll_bar().max_value])
	var last_b := menu.find_child("Floor%d" % _last, true, false) as Button
	last_b.grab_focus()
	await frames(3)
	check(menu.scroll.scroll_vertical > 0, "and follows the focus down to Floor %d" % _last)
	await shot("f_06_waystone_menu")
	var visits := _played.filter(func(n: int) -> bool: return n != GameState.current_floor)
	for n: int in visits.slice(0, 2):
		if not _floor.waystone_menu.is_open():
			(_floor.spawn_waystone.get_node("Rest") as WaystoneRest).interact(_p)
		check(_floor.waystone_menu.travel(n), "travel to Floor %d" % n)
		await until_loaded()
		check(_floor.scene_key() == "floor_%03d" % n and GameState.current_floor == n, "arriving on Floor %d" % n)
		check(_p.global_position.distance_to(_floor.spawn_waystone.spawn_point.global_position) < 2.0, "at its Waystone")
		check(not gate().is_sealed() and GameState.has_flag("boss:" + str(_all[n].boss)), "its gate stays open, its warden dead")
