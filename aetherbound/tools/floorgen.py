#!/usr/bin/env python3
"""Reusable floor generator (Milestone 11).

`build_floor(cfg)` writes everything one outdoor floor needs from a single description:
  - FloorData, the floor scene (terrain, sky, camp, Waystone, zones, landmarks, props, grass,
    lakes, spawners, NPCs, lore stones and the sealed gate)
  - two enemy types (tinted KayKit skeletons), their loot tables, the floor's items
  - a guide and a merchant with dialogue, and four quests:
        welcome (guide)  -> hunt (merchant) -> survey (guide, opens the gate) -> warden (boss)
  - the boss arena (DungeonBuilder), the boss (BossData, three phases), its loot and hoard
  - story events: arrival, the gate opening, the boss's introduction, the floor cleared
  - lore entries for the floor

Every floor shares the proven layout of Floor 2: the camp at (0, 30), two sites to the east and
west, and a road north to a ridge at (0, -140) where the gate stands. A chain of small plateaus
along every road pins its height to an even ramp, so each road is always a walkable climb.
"""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMP_Y = 20.0
RIDGE_Y = 46.0


def ramp(pts, h0, h1, spacing=8.0, radius=7):
    """Plateaus every `spacing` metres along a polyline, height rising evenly from h0 to h1."""
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg)
    out = []
    d = 0.0
    while d <= total + 0.01:
        left, i = d, 0
        while i < len(seg) - 1 and left > seg[i]:
            left -= seg[i]
            i += 1
        t = min(left / seg[i], 1.0)
        x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t
        z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
        out.append((x, z, radius, h0 + (h1 - h0) * d / total))
        d += spacing
    return out


def w(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text.lstrip("\n"))
    print("wrote", rel)


def yaw_basis(deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return f"{c:.4f}, 0, {-s:.4f}, 0, 1, 0, {s:.4f}, 0, {c:.4f}"


def xf(x, y, z, yaw=0.0, scale=1.0):
    r = math.radians(yaw)
    c, s = math.cos(r) * scale, math.sin(r) * scale
    return f"Transform3D({c:.4f}, 0, {-s:.4f}, 0, {scale}, 0, {s:.4f}, 0, {c:.4f}, {x}, {y}, {z})"


def col(c):
    return f"Color({c[0]}, {c[1]}, {c[2]}, {c[3] if len(c) > 3 else 1})"


def esc(t):
    """Text inside a Godot string literal."""
    return t.replace("\\", "\\\\").replace('"', '\\"')


# --- Data resources ------------------------------------------------------------------------

def item(id_, fields):
    body = "\n".join(f"{k} = {v}" for k, v in fields.items())
    w(f"data/items/{id_}.tres", f"""
[gd_resource type="Resource" script_class="ItemData" load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/rpg/item_data.gd" id="1_item"]

[resource]
script = ExtResource("1_item")
id = "{id_}"
{body}
""")


def loot(id_, entries, rolls, chance, gmin, gmax, smin=1, smax=2, rarity=0):
    ext = "\n".join(f'[ext_resource type="Resource" path="res://data/items/{it}.tres" id="i{k}"]' for k, (it, _) in enumerate(entries))
    items = ", ".join(f'ExtResource("i{k}")' for k in range(len(entries)))
    weights = ", ".join(f"{wt:.1f}" for _, wt in entries)
    w(f"data/loot/{id_}.tres", f"""
[gd_resource type="Resource" script_class="LootTable" load_steps={len(entries) + 3} format=3]

[ext_resource type="Script" path="res://scripts/rpg/loot_table.gd" id="1_loot"]
[ext_resource type="Script" path="res://scripts/rpg/item_data.gd" id="2_item"]
{ext}

[resource]
script = ExtResource("1_loot")
items = Array[ExtResource("2_item")]([{items}])
weights = PackedFloat32Array({weights})
stack_min = {smin}
stack_max = {smax}
rolls = {rolls}
drop_chance = {chance}
gold_min = {gmin}
gold_max = {gmax}
minimum_rarity = {rarity}
""")


def skeleton_model(name, base, weapon, shield, height, tint):
    glb = "Skeleton_Warrior" if base == "warrior" else "Skeleton_Minion"
    wpn = "Skeleton_Axe" if weapon == "axe" else "Skeleton_Blade"
    shield_ext = '\n[ext_resource type="PackedScene" path="res://assets/characters/kaykit_skeletons/Skeleton_Shield_Small_A.gltf" id="4_shield"]' if shield else ""
    shield_line = '\noffhand_scene = ExtResource("4_shield")' if shield else ""
    w(f"scenes/characters/enemies/skeleton/{name}.tscn", f"""
[gd_scene load_steps={5 if shield else 4} format=3]

[ext_resource type="Script" path="res://scenes/characters/enemies/skeleton/skeleton_model.gd" id="1_script"]
[ext_resource type="PackedScene" path="res://assets/characters/kaykit_skeletons/{glb}.glb" id="2_model"]
[ext_resource type="PackedScene" path="res://assets/characters/kaykit_skeletons/{wpn}.gltf" id="3_weapon"]{shield_ext}

[node name="{''.join(p.title() for p in name.split('_'))}" type="Node3D"]
script = ExtResource("1_script")
weapon_scene = ExtResource("3_weapon"){shield_line}
target_height = {height}
tint = {col(tint)}

[node name="{glb}" parent="." instance=ExtResource("2_model")]
""")


ATTACKS = {"axe": ["skeleton_axe_chop", "skeleton_axe_sweep"], "blade": ["skeleton_blade_slash", "skeleton_blade_stab"]}


def enemy(e):
    """e: id, name, level, base, weapon, shield, height, tint, health, damage, poise, block, speed, xp, loot."""
    model = e["id"] + "_model"
    skeleton_model(model, e["base"], e["weapon"], e.get("shield", False), e["height"], e["tint"])
    a = ATTACKS[e["weapon"]]
    loot(e["id"], e["loot"], e.get("rolls", 1), e.get("chance", 0.75), e["gold"][0], e["gold"][1])
    w(f"data/enemies/{e['id']}.tres", f"""
[gd_resource type="Resource" script_class="EnemyData" load_steps=7 format=3]

[ext_resource type="Script" path="res://scripts/data/enemy_data.gd" id="1_enemy"]
[ext_resource type="Script" path="res://scripts/combat/attack_data.gd" id="2_attack"]
[ext_resource type="PackedScene" path="res://scenes/characters/enemies/skeleton/{model}.tscn" id="3_model"]
[ext_resource type="Resource" path="res://data/loot/{e['id']}.tres" id="6_loot"]
[ext_resource type="Resource" path="res://data/attacks/{a[0]}.tres" id="4_a1"]
[ext_resource type="Resource" path="res://data/attacks/{a[1]}.tres" id="5_a2"]

[resource]
script = ExtResource("1_enemy")
id = "{e['id']}"
model_scene = ExtResource("3_model")
attacks = Array[ExtResource("2_attack")]([ExtResource("4_a1"), ExtResource("5_a2")])
display_name = "{e['name']}"
level = {e['level']}
max_health = {float(e['health'])}
base_damage = {float(e['damage'])}
poise = {float(e['poise'])}
stagger_time = 1.0
block_chance = {e.get('block', 0.0)}
body_radius = {0.46 if e['base'] == 'warrior' else 0.38}
body_height = {e['height']}
walk_speed = {1.5 * e.get('speed', 1.0):.2f}
run_speed = {4.6 * e.get('speed', 1.0):.2f}
turn_speed = 6.5
detection_radius = 15.0
attack_range = {2.3 if e['weapon'] == 'axe' else 1.9}
attack_cooldown = {e.get('cooldown', 1.7)}
xp_reward = {e['xp']}
loot_table = ExtResource("6_loot")
""")


def merchant(id_, title, stock):
    ext = "\n".join(f'[ext_resource type="Resource" path="res://data/items/{it}.tres" id="i{k}"]' for k, it in enumerate(stock))
    w(f"data/merchants/{id_}.tres", f"""
[gd_resource type="Resource" script_class="MerchantData" load_steps={len(stock) + 3} format=3]

[ext_resource type="Script" path="res://scripts/rpg/merchant_data.gd" id="1_m"]
[ext_resource type="Script" path="res://scripts/rpg/item_data.gd" id="2_item"]
{ext}

[resource]
script = ExtResource("1_m")
id = "{id_}"
display_name = "{title}"
stock = Array[ExtResource("2_item")]([{", ".join(f'ExtResource("i{k}")' for k in range(len(stock)))}])
buy_multiplier = 1.5
sell_ratio = 0.45
""")


def quest(id_, title, desc, giver, giver_name, turn_in, turn_text, prereq, min_level, objectives, xp, gold, rewards, rarity):
    subs = []
    for k, (kind, target, count, text) in enumerate(objectives):
        subs.append(f"""[sub_resource type="Resource" id="o{k}"]
script = ExtResource("2_o")
kind = {kind}
target = "{target}"
count = {count}
text = "{esc(text)}"
""")
    rext = "\n".join(f'[ext_resource type="Resource" path="res://data/items/{it}.tres" id="r{k}"]' for k, (it, _) in enumerate(rewards))
    ritems = ", ".join(f'ExtResource("r{k}")' for k in range(len(rewards)))
    rcounts = ", ".join(str(n) for _, n in rewards)
    w(f"data/quests/{id_}.tres", f"""
[gd_resource type="Resource" script_class="QuestData" load_steps={4 + len(rewards) + len(objectives)} format=3]

[ext_resource type="Script" path="res://scripts/quest/quest_data.gd" id="1_q"]
[ext_resource type="Script" path="res://scripts/quest/quest_objective.gd" id="2_o"]
[ext_resource type="Script" path="res://scripts/rpg/item_data.gd" id="3_item"]
{rext}

{chr(10).join(subs)}
[resource]
script = ExtResource("1_q")
id = "{id_}"
title = "{esc(title)}"
description = "{esc(desc)}"
giver_npc = "{giver}"
giver_name = "{giver_name}"
turn_in_npc = "{turn_in}"
turn_in_text = "{esc(turn_text)}"
prerequisite = "{prereq}"
min_level = {min_level}
objectives = Array[ExtResource("2_o")]([{", ".join(f'SubResource("o{k}")' for k in range(len(objectives)))}])
reward_xp = {xp}
reward_gold = {gold}
reward_items = Array[ExtResource("3_item")]([{ritems}])
reward_counts = PackedInt32Array({rcounts})
reward_rarity = {rarity}
""")


def dialogue(id_, lines):
    w(f"data/dialogue/{id_}.tres", f'''
[gd_resource type="Resource" script_class="DialogueData" load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/dialogue/dialogue_data.gd" id="1_d"]

[resource]
script = ExtResource("1_d")
id = "{id_}"
lines = "{esc(lines.strip())}
"
''')


def lore(id_, title, location, floor_number, text):
    w(f"data/lore/{id_}.tres", f'''
[gd_resource type="Resource" script_class="LoreEntry" load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/story/lore_entry.gd" id="1_l"]

[resource]
script = ExtResource("1_l")
id = "{id_}"
title = "{esc(title)}"
location = "{esc(location)}"
floor_number = {floor_number}
text = "{esc(text)}"
''')


def story(id_, scene_key, requires, blocks, priority, delay, lines):
    w(f"data/story/cutscenes/{id_}.tres", f'''
[gd_resource type="Resource" script_class="Cutscene" load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/story/cutscene.gd" id="1_c"]

[resource]
script = ExtResource("1_c")
id = "{id_}"
lines = "{esc(lines.strip())}
"
''')
    req = ", ".join(f'"{f}"' for f in requires)
    blk = ", ".join(f'"{f}"' for f in blocks)
    w(f"data/story/events/{id_}.tres", f'''
[gd_resource type="Resource" script_class="StoryEvent" load_steps=3 format=3]

[ext_resource type="Script" path="res://scripts/story/story_event.gd" id="1_e"]
[ext_resource type="Resource" path="res://data/story/cutscenes/{id_}.tres" id="2_c"]

[resource]
script = ExtResource("1_e")
id = "{id_}"
scene_key = "{scene_key}"
requires_flags = PackedStringArray({req})
blocks_flags = PackedStringArray({blk})
priority = {priority}
delay = {delay}
cutscene = ExtResource("2_c")
''')


def floor_data(rel, n, name, subtitle, scene, level, music, ambience, footsteps, outdoors, weather, tips):
    wl = ", ".join(f'"{k}": {v}' for k, v in weather.items())
    w(rel, f"""
[gd_resource type="Resource" script_class="FloorData" load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/data/floor_data.gd" id="1_floor"]

[resource]
script = ExtResource("1_floor")
floor_number = {n}
display_name = "{esc(name)}"
subtitle = "{esc(subtitle)}"
scene_path = "{scene}"
recommended_level = {level}
music_town = "{music[0]}"
music_wild = "{music[1]}"
ambience = "{ambience}"
footsteps = "{footsteps}"
outdoors = {"true" if outdoors else "false"}
weather_weights = {{{wl}}}
loading_tips = PackedStringArray({", ".join('"' + esc(t) + '"' for t in tips)})
""")


# --- Boss and arena ------------------------------------------------------------------------

def boss(cfg):
    b = cfg["boss"]
    n = cfg["n"]
    skeleton_model(b["id"] + "_model", "warrior", b["weapon"], b.get("shield", True), 3.4, b["tint"])
    loot(b["id"], b["loot"], 2, 1.0, b["gold"][0], b["gold"][1], 1, 1, 3)
    loot(b["id"] + "_hoard", b["hoard"], 2, 1.0, b["gold"][0] // 2, b["gold"][1] // 2, 1, 1, 2)
    minion = cfg["enemies"][0]["id"]
    phases = []
    for k, (pname, thr, spd, dmg, cd, sp_cd, slam_r, slam_t, slam_d, novas, nova_t, nova_d, summons, aura) in enumerate(b["phases"]):
        phases.append(f"""[sub_resource type="Resource" id="p{k + 1}"]
script = ExtResource("2_phase")
phase_name = "{pname}"
health_threshold = {thr}
speed_multiplier = {spd}
damage_multiplier = {dmg}
cooldown_multiplier = {cd}
attacks = Array[ExtResource("3_attack")]([ExtResource("5_cleave"), ExtResource("6_sweep"){', ExtResource("7_spin")' if k > 0 else ''}])
special_cooldown = {sp_cd}
slam = true
slam_radius = {slam_r}
slam_telegraph = {slam_t}
slam_damage = {slam_d}
nova_count = {novas}
nova_radius = 2.6
nova_telegraph = {nova_t}
nova_interval = 0.45
nova_damage = {nova_d}
summon_count = {summons}
{'summon_data = ExtResource("9_minion")' if summons else ''}
aura_colour = {col(aura)}
""")
    w(f"data/bosses/{b['id']}.tres", f"""
[gd_resource type="Resource" script_class="BossData" load_steps=13 format=3]

[ext_resource type="Script" path="res://scripts/data/boss_data.gd" id="1_boss"]
[ext_resource type="Script" path="res://scripts/data/boss_phase.gd" id="2_phase"]
[ext_resource type="Script" path="res://scripts/combat/attack_data.gd" id="3_attack"]
[ext_resource type="PackedScene" path="res://scenes/characters/enemies/skeleton/{b['id']}_model.tscn" id="4_model"]
[ext_resource type="Resource" path="res://data/attacks/warden_cleave.tres" id="5_cleave"]
[ext_resource type="Resource" path="res://data/attacks/warden_sweep.tres" id="6_sweep"]
[ext_resource type="Resource" path="res://data/attacks/warden_spin.tres" id="7_spin"]
[ext_resource type="Resource" path="res://data/loot/{b['id']}.tres" id="8_loot"]
[ext_resource type="Resource" path="res://data/enemies/{minion}.tres" id="9_minion"]

{chr(10).join(phases)}
[resource]
script = ExtResource("1_boss")
title = "{esc(b['title'])}"
phases = Array[ExtResource("2_phase")]([SubResource("p1"), SubResource("p2"), SubResource("p3")])
enrage_time = {b.get('enrage', 300.0)}
enrage_damage = 1.5
enrage_speed = 1.3
arena_radius = 24.0
defeat_flag = "boss:{b['id']}"
unlocks_floor = {b['unlocks']}
id = "{b['id']}"
display_name = "{esc(b['name'])}"
level = {b['level']}
model_scene = ExtResource("4_model")
max_health = {float(b['health'])}
base_damage = {float(b['damage'])}
poise = {float(b['poise'])}
stagger_time = 1.4
block_chance = 0.0
xp_reward = {b['xp']}
loot_table = ExtResource("8_loot")
body_radius = 0.8
body_height = 3.4
walk_speed = 1.7
run_speed = {b.get('run', 4.6)}
turn_speed = 5.0
detection_radius = 15.0
lose_radius = 60.0
leash_radius = 60.0
patrol_radius = 0.0
attacks = Array[ExtResource("3_attack")]([ExtResource("5_cleave"), ExtResource("6_sweep")])
attack_range = 3.5
attack_cooldown = {b.get('cooldown', 1.5)}
""")


ARENA = """###############
#######S#######
######...######
######e.e######
#######.#######
#####K...K#####
#####.w.w.#####
#######.#######
#######Z#######
#######.#######
###.........###
##.P.......P.##
##...........##
##.....X.....##
##...........##
##.P.......P.##
###L...g....###
###############"""


def arena(cfg):
    a = cfg["arena"]
    n = cfg["n"]
    key = cfg["key"]
    env = a["env"]
    floor_data(f"data/floors/{a['key']}.tres", n, a["name"], a["subtitle"], f"res://scenes/world/dungeon/{a['key']}.tscn",
               cfg["level"] + 3, ("dungeon", "dungeon"), "dungeon", "stone", False, {"clear": 1}, a["tips"])
    w(f"scenes/world/dungeon/{a['key']}.tscn", f"""
[gd_scene load_steps=13 format=3]

[ext_resource type="Script" path="res://scenes/world/common/floor_base.gd" id="1_floor_base"]
[ext_resource type="Resource" path="res://data/floors/{a['key']}.tres" id="2_info"]
[ext_resource type="Script" path="res://scenes/world/dungeon/dungeon_builder.gd" id="3_builder"]
[ext_resource type="Resource" path="res://data/bosses/{cfg['boss']['id']}.tres" id="4_boss"]
[ext_resource type="Resource" path="res://data/loot/{cfg['boss']['id']}_hoard.tres" id="5_hoard"]
[ext_resource type="Resource" path="res://data/floors/{key}.tres" id="6_floor"]
[ext_resource type="Resource" path="res://data/enemies/{cfg['enemies'][0]['id']}.tres" id="7_thrall"]
[ext_resource type="Resource" path="res://data/enemies/{cfg['enemies'][1]['id']}.tres" id="8_sentinel"]
[ext_resource type="Resource" path="res://data/lore/{a['lore'][0]}.tres" id="20_lore"]
[ext_resource type="Script" path="res://scripts/story/lore_entry.gd" id="21_lore_script"]

[sub_resource type="Environment" id="env"]
background_mode = 1
background_color = {col(env['background'])}
ambient_light_source = 2
ambient_light_color = {col(env['ambient'])}
ambient_light_energy = 0.65
tonemap_mode = 2
tonemap_white = 6.0
ssao_enabled = true
ssao_radius = 1.2
ssao_intensity = 1.3
glow_enabled = true
glow_intensity = 0.9
glow_bloom = 0.08
fog_enabled = true
fog_light_color = {col(env['fog'])}
fog_density = 0.02

[node name="{''.join(p.title() for p in a['key'].split('_'))}" type="Node3D"]
script = ExtResource("1_floor_base")
floor_data = ExtResource("2_info")
kill_height = -20.0

[node name="WorldEnvironment" type="WorldEnvironment" parent="."]
environment = SubResource("env")

[node name="ArenaGlow" type="OmniLight3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 28, 5, 52)
light_color = {col(env['glow'])}
light_energy = 2.0
omni_range = 26.0

[node name="Dungeon" type="Node3D" parent="."]
script = ExtResource("3_builder")
layout = "{ARENA}"
dungeon_id = "{a['key']}"
thrall_data = ExtResource("7_thrall")
sentinel_data = ExtResource("8_sentinel")
boss_data = ExtResource("4_boss")
boss_flag = "boss:{cfg['boss']['id']}"
gold_chest_loot = ExtResource("5_hoard")
exit_scene = "res://scenes/world/floors/{key}/{key}.tscn"
exit_info = ExtResource("6_floor")
exit_arrival = "{cfg['gate']['key']}"
entrance_arrival = "{a['key']}_entrance"
zone_name = "{esc(a['name'])}"
zone_description = "{esc(a['zone_desc'])}"
torch_every = 2
gold_chest_flag = "boss:{cfg['boss']['id']}"
entrance_style = "doorway"
entrance_prompt = "Leave"
entrance_label = "{esc(cfg['gate']['label'])}"
safe_name = "{esc(a['safe_name'])}"
safe_description = "{esc(a['safe_desc'])}"
lore_entries = Array[ExtResource("21_lore_script")]([ExtResource("20_lore")])
""")


# --- The floor scene -----------------------------------------------------------------------

MEDIEVAL = "res://assets/environment/kaykit_medieval/"
NPC_MODELS = {"barbarian": "npc_barbarian_model", "mage": "npc_mage_model", "mage_staff": "npc_mage_staff_model",
              "rogue": "npc_rogue_model", "rogue_hooded": "npc_rogue_hooded_model"}


def scene(cfg):
    n = cfg["n"]
    key = cfg["key"]
    look = cfg["look"]
    ext = [
        ('Script', 'res://scenes/world/common/floor_base.gd', 'floor_base'),
        ('Resource', f'res://data/floors/{key}.tres', 'floor'),
        ('Script', 'res://scenes/world/common/island_terrain.gd', 'terrain'),
        ('Shader', 'res://shaders/terrain_stylized.gdshader', 'terrain_shader'),
        ('Script', 'res://scenes/world/common/prop_scatter.gd', 'scatter'),
        ('Script', 'res://scenes/world/common/grass_field.gd', 'grass'),
        ('Shader', 'res://shaders/grass_blades.gdshader', 'grass_shader'),
        ('Script', 'res://scenes/world/common/floating_island.gd', 'isle'),
        ('Shader', 'res://shaders/cloud_sea.gdshader', 'cloud_sea'),
        ('Shader', 'res://shaders/water_stylized.gdshader', 'water'),
        ('Script', 'res://scenes/world/common/area_zone.gd', 'zone'),
        ('Script', 'res://scenes/world/common/point_of_interest.gd', 'poi'),
        ('Script', 'res://scenes/world/common/solid_props.gd', 'solid'),
        ('PackedScene', 'res://scenes/world/common/waystone.tscn', 'waystone'),
        ('Script', 'res://scenes/world/common/enemy_spawner.gd', 'spawner'),
        ('PackedScene', 'res://scenes/characters/npcs/npc.tscn', 'npc'),
        ('Script', 'res://scenes/world/interactables/scene_door.gd', 'door'),
        ('Script', 'res://scenes/world/interactables/lore_stone.gd', 'lore'),
        ('Resource', f"res://data/floors/{cfg['arena']['key']}.tres", 'arena_info'),
        ('PackedScene', MEDIEVAL + 'wall_straight_gate.gltf', 'm_gate'),
        ('PackedScene', MEDIEVAL + 'wall_straight.gltf', 'm_wall'),
        ('PackedScene', MEDIEVAL + 'building_tower_B_blue.gltf', 'm_tower_b'),
        ('PackedScene', MEDIEVAL + 'cloud_big.gltf', 'm_cloud_big'),
        ('PackedScene', MEDIEVAL + 'cloud_small.gltf', 'm_cloud_small'),
    ]
    models = set()
    for b in cfg["camp"]["buildings"]:
        models.add(b[1])
    for b in cfg.get("ruins", []):
        models.add(b[1])
    for sc in cfg["props"]:
        models.add(sc[1])
    for d in cfg.get("decor", []):
        models.add(d[1])
    for m in sorted(models):
        ext.append(('PackedScene', MEDIEVAL + m + '.gltf', 'm_' + m))
    for e in cfg["enemies"]:
        ext.append(('Resource', f"res://data/enemies/{e['id']}.tres", 'e_' + e['id']))
    for npc in cfg["npcs"]:
        ext.append(('PackedScene', f"res://scenes/characters/npcs/{NPC_MODELS[npc['model']]}.tscn", 'nm_' + npc['id']))
        ext.append(('Resource', f"res://data/dialogue/{npc['id']}.tres", 'd_' + npc['id']))
        if npc.get("shop"):
            ext.append(('Resource', f"res://data/merchants/{npc['id']}.tres", 's_' + npc['id']))
    for lo in cfg["lore_stones"]:
        ext.append(('Resource', f"res://data/lore/{lo[0]}.tres", 'l_' + lo[0]))

    zones = [("Region", cfg["name"], 0, 0, 240, False, 0, cfg["subtitle"]),
             ("CampZone", cfg["camp"]["name"], 0, 30, 30, True, 2, cfg["camp"]["desc"])]
    for k, site in enumerate(cfg["sites"]):
        zones.append((f"Site{k}Zone", site["name"], site["x"], site["z"], site["r"] + 4, False, 1, site["desc"]))
    zones.append(("PassZone", cfg["pass_name"], 4, -80, 26, False, 1, "The climb to the gate"))
    zones.append(("RidgeZone", cfg["ridge"]["name"], 0, -140, 32, False, 1, cfg["ridge"]["desc"]))

    sub = [f'''[sub_resource type="FastNoiseLite" id="noise"]
frequency = 0.012
fractal_octaves = 4

[sub_resource type="NoiseTexture2D" id="noise_tex"]
width = 512
height = 512
seamless = true
noise = SubResource("noise")

[sub_resource type="ProceduralSkyMaterial" id="sky_mat"]
sky_top_color = {col(look['sky_top'])}
sky_horizon_color = {col(look['sky_horizon'])}
sky_curve = 0.14
ground_bottom_color = {col(look['ground_bottom'])}
ground_horizon_color = {col(look['sky_horizon'])}
sun_angle_max = 20.0
sun_curve = 0.1

[sub_resource type="Sky" id="sky"]
sky_material = SubResource("sky_mat")
radiance_size = 2

[sub_resource type="Environment" id="env"]
background_mode = 2
sky = SubResource("sky")
ambient_light_source = 3
ambient_light_energy = {look.get('ambient', 0.85)}
tonemap_mode = 2
tonemap_white = 6.0
glow_enabled = true
glow_intensity = 0.6
glow_bloom = 0.05
glow_blend_mode = 1
fog_enabled = true
fog_light_color = {col(look['fog'])}
fog_density = {look.get('fog_density', 0.0016)}
fog_aerial_perspective = 0.6
fog_sky_affect = 0.0
volumetric_fog_enabled = true
volumetric_fog_density = {look.get('vfog', 0.005)}
volumetric_fog_albedo = {col(look['fog'])}
volumetric_fog_anisotropy = 0.5
volumetric_fog_length = 90.0
volumetric_fog_sky_affect = 0.0
adjustment_enabled = true
adjustment_contrast = 1.06
adjustment_saturation = {look.get('saturation', 1.0)}

[sub_resource type="ShaderMaterial" id="terrain_mat"]
shader = ExtResource("terrain_shader")
shader_parameter/grass_light = {col(look['grass_light'])}
shader_parameter/grass_dark = {col(look['grass_dark'])}
shader_parameter/grass_warm = {col(look['grass_warm'])}
shader_parameter/dirt = {col(look['dirt'])}
shader_parameter/rock_light = {col(look['rock_light'])}
shader_parameter/rock_dark = {col(look['rock_dark'])}
shader_parameter/flower_a = {col(look['flower_a'])}
shader_parameter/flower_b = {col(look['flower_b'])}
shader_parameter/noise_tex = SubResource("noise_tex")
shader_parameter/rock_slope = {look.get('rock_slope', 0.3)}

[sub_resource type="ShaderMaterial" id="grass_mat"]
shader = ExtResource("grass_shader")
shader_parameter/root_colour = {col(look['blade_root'])}
shader_parameter/tip_colour = {col(look['blade_tip'])}
shader_parameter/sway = 0.22
shader_parameter/wind_speed = 2.0

[sub_resource type="ShaderMaterial" id="cloud_mat"]
render_priority = -1
shader = ExtResource("cloud_sea")
shader_parameter/noise_tex = SubResource("noise_tex")

[sub_resource type="PlaneMesh" id="cloud_mesh"]
material = SubResource("cloud_mat")
size = Vector2(5000, 5000)

[sub_resource type="ShaderMaterial" id="water_mat"]
shader = ExtResource("water")
shader_parameter/noise_tex = SubResource("noise_tex")
''']
    for k, lake in enumerate(cfg.get("lakes", [])):
        sub.append(f'''[sub_resource type="PlaneMesh" id="lake{k}"]
material = SubResource("water_mat")
size = Vector2({lake[2] * 2.2}, {lake[2] * 2.2})
subdivide_width = 8
subdivide_depth = 8
''')
    for k, z in enumerate(zones):
        sub.append(f'''[sub_resource type="CylinderShape3D" id="zone{k}"]
height = 400.0
radius = {z[4]}
''')

    lines = []

    def node(name, typ, parent, props="", instance=None, extra_attr=""):
        head = f'[node name="{name}"'
        if typ:
            head += f' type="{typ}"'
        head += f' parent="{parent}"' if parent is not None else ""
        if instance:
            head += f' instance=ExtResource("{instance}")'
        head += extra_attr + "]"
        lines.append(head + ("\n" + props.strip() if props.strip() else "") + "\n")

    root = "Floor%03d" % n
    lines.append(f'[node name="{root}" type="Node3D" node_paths=PackedStringArray("spawn_waystone")]\nscript = ExtResource("floor_base")\nfloor_data = ExtResource("floor")\nspawn_waystone = NodePath("Camp/Waystone")\n')
    node("WorldEnvironment", "WorldEnvironment", ".", 'environment = SubResource("env")')
    node("Sun", "DirectionalLight3D", ".", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 60, 0)
rotation_degrees = Vector3(-34, -30, 0)
light_color = {col(look['sun'])}
light_energy = {look.get('sun_energy', 1.2)}
light_angular_distance = 0.8
light_volumetric_fog_energy = 1.2
shadow_enabled = true
directional_shadow_max_distance = 140.0
directional_shadow_blend_splits = true''')
    # Roads first: a chain of small plateaus every 8 m along each road, rising evenly from the camp
    # to the far end, so every road is a walkable ramp whatever the noise does. The camp, the ridge,
    # the sites and the lakes come after and win where they overlap.
    roads = [([(0, 30), (2, 0), (6, -40), (4, -80), (2, -112), (0, -128)], CAMP_Y, RIDGE_Y)]
    for site in cfg["sites"]:
        mx, mz = round(site["x"] * 0.55), round(30 + (site["z"] - 30) * 0.55 + site.get("bend", 0))
        roads.append(([(0, 30), (mx, mz), (site["x"], site["z"])], CAMP_Y, site["h"]))
    plateaus = []
    for pts, h0, h1 in roads:
        plateaus += ramp(pts, h0, h1)
    plateaus += [(0.0, 30.0, 40, CAMP_Y), (0.0, -140.0, 30, RIDGE_Y)]
    for site in cfg["sites"]:
        plateaus.append((site["x"], site["z"], site["r"], site["h"]))
    for lake in cfg.get("lakes", []):
        plateaus.append((lake[0], lake[1], lake[2] * 0.9, lake[3] - 0.4))
    pl = ", ".join(f"Vector4({x:.1f}, {z:.1f}, {r}, {h:.2f})" for x, z, r, h in plateaus)
    paths = ["PackedVector2Array(%s)" % ", ".join(f"{x}, {z}" for x, z in pts) for pts, _, _ in roads]
    node("Terrain", "Node3D", ".", f'''script = ExtResource("terrain")
noise_seed = {cfg["seed"]}
island_radius = 195.0
base_height = 10.0
hill_height = {cfg.get("hills", 30.0)}
hill_frequency = 0.009
plateaus = Array[Vector4]([{pl}])
paths = Array[PackedVector2Array]([{", ".join(paths)}])
path_width = 4.5
material = SubResource("terrain_mat")''')
    node("CloudSea", "MeshInstance3D", ".", '''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, -38, 0)
cast_shadow = 0
mesh = SubResource("cloud_mesh")''')
    for k, lake in enumerate(cfg.get("lakes", [])):
        node(f"Lake{k}", "MeshInstance3D", ".", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {lake[0]}, {lake[3] - 0.2}, {lake[1]})
cast_shadow = 0
mesh = SubResource("lake{k}")''')

    # Camp
    camp = cfg["camp"]
    node("Camp", "Node3D", ".", 'script = ExtResource("solid")')
    node("Waystone", None, "Camp", f'transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, {CAMP_Y}, 30)\nwaystone_name = "{esc(camp["waystone"])}"', instance="waystone")
    for nm, model, x, z, yaw, sc in camp["buildings"]:
        node(nm, None, "Camp", f"transform = {xf(x, CAMP_Y, z, yaw, sc)}", instance="m_" + model)
    # Ruins at the sites
    if cfg.get("ruins"):
        node("Ruins", "Node3D", ".", 'script = ExtResource("solid")')
        for nm, model, x, y, z, yaw, sc in cfg["ruins"]:
            node(nm, None, "Ruins", f"transform = {xf(x, y, z, yaw, sc)}", instance="m_" + model)
    # Decoration that is walked through (waterlilies)
    if cfg.get("decor"):
        node("Decor", "Node3D", ".")
        for nm, model, x, y, z, yaw, sc in cfg["decor"]:
            node(nm, None, "Decor", f"transform = {xf(x, y, z, yaw, sc)}", instance="m_" + model)
    # The gate on the ridge
    gate = cfg["gate"]
    node("Ridge", "Node3D", ".", 'script = ExtResource("solid")')
    node("GateArch", None, "Ridge", f"transform = {xf(0, RIDGE_Y, -150, 0, 9.0)}", instance="m_gate")
    node("WallWest", None, "Ridge", f"transform = {xf(-9, RIDGE_Y, -150, 0, 9.0)}", instance="m_wall")
    node("WallEast", None, "Ridge", f"transform = {xf(9, RIDGE_Y, -150, 0, 9.0)}", instance="m_wall")
    node("TowerWest", None, "Ridge", f"transform = {xf(-17, RIDGE_Y, -152, 0, 9.0)}", instance="m_tower_b")
    node("TowerEast", None, "Ridge", f"transform = {xf(17, RIDGE_Y, -152, 0, 9.0)}", instance="m_tower_b")
    node("Gate", "Node3D", "Ridge", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, {RIDGE_Y}, -145.5)
script = ExtResource("door")
prompt = "Enter"
label = "{esc(gate['label'])}"
interact_id = "{gate['key']}_door"
target_scene = "res://scenes/world/dungeon/{cfg['arena']['key']}.tscn"
target_info = ExtResource("arena_info")
target_arrival = "{cfg['arena']['key']}_entrance"
arrival_id = "{gate['key']}"
style = "doorway"
required_flag = "{gate['key']}_unsealed"
locked_text = "{esc(gate['locked'])}"
terrain = NodePath("../../Terrain")''', extra_attr=' node_paths=PackedStringArray("terrain")')

    # Props
    excl = "Vector3(0.0, 30.0, 36), Vector3(0.0, -140.0, 30)" + "".join(
        f", Vector3({float(s['x'])}, {float(s['z'])}, {max(8, s['r'] - 14)})" for s in cfg["sites"]) + "".join(
        f", Vector3({float(l[0])}, {float(l[1])}, {l[2] + 4})" for l in cfg.get("lakes", []))
    node("Props", "Node3D", ".")
    for k, (nm, model, count, props) in enumerate(cfg["props"]):
        node(nm, "Node3D", "Props", f'''script = ExtResource("scatter")
terrain_path = NodePath("../../Terrain")
source = ExtResource("m_{model}")
count = {count}
scatter_seed = {cfg["seed"] * 10 + k}
exclusions = Array[Vector3]([{excl}])
{props.strip()}''')
    if look.get("grass", True):
        node("Grass", "Node3D", ".", f'''script = ExtResource("grass")
terrain_path = NodePath("../Terrain")
tufts_per_chunk = {look.get("tufts", 600)}
exclusions = Array[Vector3]([Vector3(0.0, 30.0, 14), Vector3(0.0, -146.0, 16){"".join(f", Vector3({float(l[0])}, {float(l[1])}, {l[2] + 4})" for l in cfg.get("lakes", []))}])
material = SubResource("grass_mat")''')

    # Sky
    node("Sky", "Node3D", ".")
    if cfg.get("floor_above", True):      # the top of the Spire (Floor 100) has only sky above
        node("FloorAbove", "MeshInstance3D", "Sky", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 40, 390, -380)
script = ExtResource("isle")
radius = 330.0
depth = 150.0
island_seed = {cfg["seed"] + 3}''')
    node("FloorBelow", "MeshInstance3D", "Sky", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, -60, -300, 380)
script = ExtResource("isle")
radius = 300.0
depth = 120.0
island_seed = {cfg["seed"] + 4}''')
    for k, (x, y, z, r) in enumerate([(310, 20, -90, 50), (-300, 40, -60, 38), (180, -10, 260, 44)]):
        node(f"Isle{k}", "MeshInstance3D", "Sky", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x}, {y}, {z})
script = ExtResource("isle")
radius = {r}.0
depth = {r + 10}.0
island_seed = {cfg["seed"] + 10 + k}''')
    for k, (x, y, z, yaw, sc, big) in enumerate([(200, 25, -220, 30, 14, True), (-230, 10, 120, 80, 18, False),
                                                 (90, -15, 250, 150, 12, True), (-70, 20, -270, 210, 16, False)]):
        node(f"Cloud{k}", None, "Sky", f"transform = {xf(x, y, z, yaw, sc)}", instance="m_cloud_big" if big else "m_cloud_small")

    # Zones
    node("Zones", "Node3D", ".")
    for k, (nm, label, x, z, r, safe, prio, desc) in enumerate(zones):
        node(nm, "Area3D", "Zones", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x}, 0, {z})
script = ExtResource("zone")
zone_name = "{esc(label)}"
description = "{esc(desc)}"
is_safe_zone = {"true" if safe else "false"}
zone_priority = {prio}''')
        node("Shape", "CollisionShape3D", f"Zones/{nm}", f'shape = SubResource("zone{k}")')

    # Landmarks
    node("Landmarks", "Node3D", ".")
    marks = [("CampPoi", camp["name"], 0, CAMP_Y + 4, 30, (0.5, 0.9, 1)),
             ("GatePoi", gate["label"], 0, RIDGE_Y + 12, -150, (0.8, 0.85, 1))]
    for k, site in enumerate(cfg["sites"]):
        marks.append((f"Site{k}Poi", site["name"], site["x"], site["h"] + 4, site["z"], site.get("colour", (1, 0.7, 0.4))))
    for nm, label, x, y, z, c in marks:
        node(nm, "Marker3D", "Landmarks", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x}, {y}, {z})
script = ExtResource("poi")
label = "{esc(label)}"
colour = {col(c)}''')

    # Enemies
    node("Enemies", "Node3D", ".")
    for nm, eid, x, z, count, sr in cfg["spawners"]:
        node(nm, "Marker3D", "Enemies", f'''transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x}, 40, {z})
script = ExtResource("spawner")
enemy_data = ExtResource("e_{eid}")
count = {count}
spawn_radius = {sr}
leash_radius = 26.0''')

    # NPCs
    node("NPCs", "Node3D", ".")
    for npc in cfg["npcs"]:
        shop = f'\nmerchant = ExtResource("s_{npc["id"]}")' if npc.get("shop") else ""
        node(npc["node"], None, "NPCs", f'''transform = Transform3D({yaw_basis(npc["yaw"])}, {npc["x"]}, {CAMP_Y + 1}, {npc["z"]})
npc_id = "{npc["id"]}"
display_name = "{esc(npc["name"])}"
title = "{esc(npc["title"])}"
dialogue = ExtResource("d_{npc["id"]}")
model_scene = ExtResource("nm_{npc["id"]}"){shop}''', instance="npc")

    # Lore stones
    node("LoreStones", "Node3D", ".")
    for lid, x, z, yaw in cfg["lore_stones"]:
        node("Lore_" + lid, "Node3D", "LoreStones", f'''transform = Transform3D({yaw_basis(yaw)}, {x}, 30, {z})
script = ExtResource("lore")
entry = ExtResource("l_{lid}")
terrain = NodePath("../../Terrain")''', extra_attr=' node_paths=PackedStringArray("terrain")')

    head = [f'[gd_scene load_steps={len(ext) + len(sub) + 1} format=3]\n']
    for typ, path, id_ in ext:
        head.append(f'[ext_resource type="{typ}" path="{path}" id="{id_}"]')
    w(f"scenes/world/floors/{key}/{key}.tscn", "\n".join(head) + "\n\n" + "\n".join(sub) + "\n" + "\n".join(lines))


# --- Everything for one floor --------------------------------------------------------------

def build_floor(cfg):
    n = cfg["n"]
    key = cfg["key"]
    for id_, fields in cfg["items"].items():
        item(id_, fields)
    for e in cfg["enemies"]:
        enemy(e)
    boss(cfg)
    for npc in cfg["npcs"]:
        if npc.get("shop"):
            merchant(npc["id"], npc["shop_title"], npc["shop"])
        dialogue(npc["id"], npc["dialogue"])
    for q in cfg["quests"]:
        quest(*q)
    for lo in cfg["lore"]:
        lore(lo[0], lo[1], lo[2], n, lo[3])
    for st in cfg["story"]:
        story(*st)
    floor_data(f"data/floors/{key}.tres", n, cfg["name"], cfg["subtitle"], f"res://scenes/world/floors/{key}/{key}.tscn",
               cfg["level"], cfg["music"], cfg["ambience"], cfg["footsteps"], True, cfg["weather"], cfg["tips"])
    arena(cfg)
    scene(cfg)
