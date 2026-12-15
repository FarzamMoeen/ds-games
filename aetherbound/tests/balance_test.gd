## Milestone 17 test: the balance of the climb, Floor 1 to Floor 100, measured with the game's own
## formulas (CharacterSheet, ItemData, EnemyData, BossData, the attack data) rather than guessed.
## For each floor it builds the climber who arrives there:
##   - at the floor's recommended level, with 3 points a level spent 40% strength, 40% vitality,
##     10% endurance and 10% agility
##   - wearing that floor's shop gear (one-handed sword, shield, its helm or cloak) and the
##     previous floor's sigil, all Common
## and measures:
##   - light hits to kill a thrall, a sentinel and the boss (average light-combo multiplier)
##   - enemy hits to kill the climber (average attack multiplier, through armour)
##   - XP from the floor (four quests, the boss, 16 thralls and 6 sentinels, with the game's
##     level-difference scaling) as levels gained at that level
## Every number must stay inside a band from Floor 3 to 100 (the boss band allows the Keystone's long finale) (Floors 1 and 2 are the tutorial and
## are reported only). The table is printed, and saved to user://balance.csv.
## Run:   godot --headless --path . res://tests/balance_test.tscn
## Exit code 0 = all checks passed.
extends Node

const MANIFEST := "res://tests/floor_manifest.json"
const BANDS := {
	"thrall_hits": [3.0, 9.0], "sentinel_hits": [5.0, 15.0], "boss_hits": [25.0, 160.0],
	"die_thrall": [7.0, 30.0], "die_sentinel": [5.0, 20.0], "die_boss": [3.0, 12.0],
	"levels": [0.6, 4.0],      # Floors 3 and 4 give about three levels (the recommended level jumps 3 a floor there)
}
const FLOOR_1 := {"thrall": "skeleton_minion", "sentinel": "skeleton_warrior", "boss": "first_warden", "merchant": "orrin",
	"quests": ["first_steps", "north_road", "chapel_bones", "below_lumen", "the_first_gate"], "sigil": ""}
const FLOOR_2 := {"thrall": "rustbone_thrall", "sentinel": "ironbound_sentinel", "boss": "iron_warden", "merchant": "hadda",
	"quests": ["highland_welcome", "rustfall_quarry", "second_gate", "the_cold_seal", "the_iron_warden"], "sigil": "sigil_of_the_first_gate"}

var _failures := 0
var _all := {}
var _last := 0
var _light := 1.0         # average light-combo multiplier (one-handed)
var _skeleton := 1.0      # average skeleton attack multiplier
var _warden := 1.0        # average boss attack multiplier


func _ready() -> void:
	var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST))
	_last = int(m["last"])
	for e: Dictionary in m["floors"]:
		_all[int(e["n"])] = e
	_light = _avg(["knight_1h_light_1", "knight_1h_light_2", "knight_1h_light_3"])
	_skeleton = _avg(["skeleton_blade_slash", "skeleton_blade_stab", "skeleton_axe_chop", "skeleton_axe_sweep"])
	_warden = _avg(["warden_cleave", "warden_sweep", "warden_spin"])
	print("== Balance, Floor 1 to Floor %d" % _last)
	print("  multipliers: light %.2f, skeleton %.2f, warden %.2f" % [_light, _skeleton, _warden])
	var rows: Array = []
	for n in range(1, _last + 1):
		rows.append(_measure(n))
	_print_table(rows)
	_check_bands(rows)
	_check_curves(rows)
	_simulate_climb()
	print("\n%s: %d check(s) failed" % ["FAILED" if _failures else "ALL PASSED", _failures])
	get_tree().quit(1 if _failures else 0)


func check(ok: bool, what: String) -> void:
	print(("  ok    " if ok else "  FAIL  ") + what)
	if not ok:
		_failures += 1


func _avg(ids: Array) -> float:
	var t := 0.0
	for id: String in ids:
		t += (load("res://data/attacks/%s.tres" % id) as AttackData).damage_multiplier
	return t / ids.size()


func _floor(n: int) -> Dictionary:
	if n == 1:
		return FLOOR_1
	if n == 2:
		return FLOOR_2
	var e: Dictionary = _all[n]
	var prev_sigil: String = FLOOR_2.sigil.replace("first", "second") if n == 3 else String(_all[n - 1].sigil)
	return {"thrall": e.thrall, "sentinel": e.sentinel, "boss": e.boss, "merchant": e.merchant,
			"quests": ["welcome", "hunt", "survey", "warden"].map(func(q: String) -> String: return "%s_%s" % [e.prefix, q]),
			"sigil": prev_sigil}


## The climber who arrives on floor n.
func climber(n: int, f: Dictionary) -> CharacterSheet:
	var sheet := CharacterSheet.new()
	sheet.level = GameState.floor_data(n).recommended_level
	var points := (sheet.level - 1) * CharacterSheet.POINTS_PER_LEVEL
	sheet.attributes["strength"] += int(points * 0.4)
	sheet.attributes["vitality"] += int(points * 0.4)
	sheet.attributes["endurance"] += int(points * 0.1)
	sheet.attributes["agility"] += points - int(points * 0.4) * 2 - int(points * 0.1)
	var shop := load("res://data/merchants/%s.tres" % f.merchant) as MerchantData
	for it: ItemData in shop.stock:
		if it.kind != ItemData.Kind.EQUIPMENT:
			continue
		var slot: String = CharacterSheet.SLOT_FOR.get(it.slot, "")
		if slot == "" or sheet.equipment[slot] != null:
			continue
		if slot == "weapon" and it.weapon_kind != "1h_sword":
			continue
		sheet.equipment[slot] = ItemInstance.create(it)
	if f.sigil != "" and ItemDB.get_item(f.sigil):
		sheet.equipment["trinket"] = ItemInstance.create(ItemDB.get_item(f.sigil))
	return sheet


func _measure(n: int) -> Dictionary:
	var f := _floor(n)
	var sheet := climber(n, f)
	var thrall := load("res://data/enemies/%s.tres" % f.thrall) as EnemyData
	var sentinel := load("res://data/enemies/%s.tres" % f.sentinel) as EnemyData
	var boss := load("res://data/bosses/%s.tres" % f.boss) as BossData
	var hit := sheet.damage() * _light
	var hp := sheet.max_health()
	var through := sheet.damage_taken_multiplier()
	var xp := 0.0
	for q: String in f.quests:
		var qd := ItemDB.get_quest(q)
		xp += qd.reward_xp if qd else 0
	xp += sheet.xp_for_kill(boss.xp_reward, boss.level)
	xp += 16 * sheet.xp_for_kill(thrall.xp_reward, thrall.level) + 6 * sheet.xp_for_kill(sentinel.xp_reward, sentinel.level)
	return {
		"n": n, "level": sheet.level, "hit": hit, "hp": hp, "through": through,
		"thrall_hits": thrall.max_health / hit, "sentinel_hits": sentinel.max_health / hit, "boss_hits": boss.max_health / hit,
		"die_thrall": hp / (thrall.base_damage * _skeleton * through),
		"die_sentinel": hp / (sentinel.base_damage * _skeleton * through),
		"die_boss": hp / (boss.base_damage * _warden * through),
		"levels": xp / CharacterSheet.xp_for_level(sheet.level),
	}


func _print_table(rows: Array) -> void:
	var cols := ["n", "level", "hit", "hp", "through", "thrall_hits", "sentinel_hits", "boss_hits", "die_thrall", "die_sentinel", "die_boss", "levels"]
	var csv := ",".join(cols) + "\n"
	print("  floor lvl    hit     hp  armour | thrall sentinel  boss | dies to: thrall sentinel boss | levels")
	for r: Dictionary in rows:
		print("  %5d %3d %6.0f %6.0f %6.2f | %6.1f %8.1f %5.0f | %15.1f %8.1f %4.1f | %5.2f" % [r.n, r.level, r.hit, r.hp, r.through,
				r.thrall_hits, r.sentinel_hits, r.boss_hits, r.die_thrall, r.die_sentinel, r.die_boss, r.levels])
		csv += ",".join(cols.map(func(c: String) -> String: return "%.3f" % float(r[c]))) + "\n"
	var file := FileAccess.open("user://balance.csv", FileAccess.WRITE)
	if file:
		file.store_string(csv)


func _check_bands(rows: Array) -> void:
	print("== Bands (Floors 3 to %d)" % _last)
	for key: String in BANDS:
		var lo: float = BANDS[key][0]
		var hi: float = BANDS[key][1]
		var bad: Array[String] = []
		var mn := INF
		var mx := -INF
		for r: Dictionary in rows:
			if int(r.n) < 3:
				continue
			var v: float = r[key]
			mn = minf(mn, v)
			mx = maxf(mx, v)
			if v < lo or v > hi:
				bad.append("%d:%.1f" % [r.n, v])
		check(bad.is_empty(), "%s within %.1f-%.1f (from %.1f to %.1f)%s" % [key, lo, hi, mn, mx,
				"" if bad.is_empty() else "; outside on " + ", ".join(bad.slice(0, 8)) + ("…" if bad.size() > 8 else "")])


func _check_curves(rows: Array) -> void:
	print("== Curves")
	var falling := 0
	for i in range(3, rows.size()):
		if int(rows[i].level) < int(rows[i - 1].level):
			falling += 1
	check(falling == 0, "recommended levels never fall")
	var last: Dictionary = rows.back()
	check(int(last.level) >= 95 and int(last.level) <= 100, "Floor %d is level %d (the cap is 100)" % [_last, last.level])
	# Fights shouldn't swing wildly from one generated floor to the next (landmarks excepted).
	var jumps: Array[String] = []
	for i in range(6, rows.size()):
		var a: Dictionary = rows[i - 1]
		var b: Dictionary = rows[i]
		for key in ["thrall_hits", "die_thrall"]:
			var ratio: float = float(b[key]) / maxf(float(a[key]), 0.01)
			if ratio > 1.35 or ratio < 0.74:
				jumps.append("%s %d->%d (%.1f to %.1f)" % [key, a.n, b.n, a[key], b[key]])
	check(jumps.is_empty(), "no floor-to-floor jump over 35%% in thrall fights%s" % ("" if jumps.is_empty() else ": " + ", ".join(jumps.slice(0, 6))))


## Play the whole climb on XP alone: arrive on Floor 3 at its level, then earn each floor's XP (the
## four quests, the boss, 16 thralls and 6 sentinels, scaled by level difference as the game does)
## and see where the climber stands on arriving at each next floor.
func _simulate_climb() -> void:
	print("== The climb on XP alone")
	var sheet := CharacterSheet.new()
	sheet.level = GameState.floor_data(3).recommended_level
	var worst_behind := 0
	var worst_ahead := 0
	var capped_at := 0
	var trace: Array[String] = []
	for n in range(3, _last + 1):
		var f := _floor(n)
		var gain := 0
		for q: String in f.quests:
			var qd := ItemDB.get_quest(q)
			gain += qd.reward_xp if qd else 0
		var thrall := load("res://data/enemies/%s.tres" % f.thrall) as EnemyData
		var sentinel := load("res://data/enemies/%s.tres" % f.sentinel) as EnemyData
		var boss := load("res://data/bosses/%s.tres" % f.boss) as BossData
		gain += sheet.xp_for_kill(boss.xp_reward, boss.level) + 16 * sheet.xp_for_kill(thrall.xp_reward, thrall.level) \
				+ 6 * sheet.xp_for_kill(sentinel.xp_reward, sentinel.level)
		sheet.add_xp(gain)
		if sheet.level >= CharacterSheet.MAX_LEVEL and capped_at == 0:
			capped_at = n
		if n < _last:
			var want := GameState.floor_data(n + 1).recommended_level
			worst_behind = maxi(worst_behind, want - sheet.level)
			worst_ahead = maxi(worst_ahead, sheet.level - want)
		if n % 10 == 0:
			trace.append("F%d:L%d" % [n, sheet.level])
	print("  levels after each tenth floor: " + " ".join(trace))
	check(worst_behind <= 2, "a climber never falls more than 2 levels behind the next floor (worst %d)" % worst_behind)
	check(worst_ahead <= 12, "nor gets more than 12 levels ahead of it (worst %d)" % worst_ahead)
	check(capped_at == 0 or capped_at >= 95, "the level cap is reached no earlier than Floor 95 (%s)" % ("never" if capped_at == 0 else "Floor %d" % capped_at))
