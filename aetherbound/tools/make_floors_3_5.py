#!/usr/bin/env python3
"""Floors 3, 4 and 5 (Milestone 11): Thornwild, Mirrorfall Lakes and the Sunken Dunes.

Each floor is one description handed to floorgen.build_floor(); see that module for what gets
written. Run from anywhere: python3 tools/make_floors_3_5.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from floorgen import build_floor  # noqa: E402


def eq(name, desc, slot, icon, colour, weight, value, level, **stats):
    """Equipment ItemData fields. slot: 1 weapon, 2 offhand, 3 head, 4 back, 5 trinket."""
    f = {"display_name": f'"{name}"', "description": f'"{desc}"', "kind": 0, "slot": slot, "icon": f'"{icon}"',
         "icon_colour": f"Color({colour[0]}, {colour[1]}, {colour[2]}, 1)", "weight": weight, "value": value,
         "required_level": level, "max_stack": 1}
    for k, v in stats.items():
        f[k] = f'"{v}"' if isinstance(v, str) else v
    return f


def material(name, desc, colour, value):
    return {"display_name": f'"{name}"', "description": f'"{desc}"', "kind": 2, "slot": 0, "icon": '"dust"',
            "icon_colour": f"Color({colour[0]}, {colour[1]}, {colour[2]}, 1)", "weight": 0.4, "value": value,
            "required_level": 1, "max_stack": 30, "can_roll_rarity": "false"}


# Shared geometry (see floorgen): camp (0, 30), site A (105, -30), site B (-110, 45), ridge (0, -140).
def spawners(thrall, sentinel):
    return [("SiteAThrallsNorth", thrall, 98, -40, 3, 7.0), ("SiteAThrallsSouth", thrall, 112, -18, 3, 7.0),
            ("SiteASentinels", sentinel, 106, -30, 2, 5.0), ("RoadThralls", thrall, 58, -2, 2, 6.0),
            ("PassSentinels", sentinel, 4, -86, 2, 4.0), ("RidgeSentinel", sentinel, 0, -128, 1, 3.0),
            ("SiteBThralls", thrall, -95, 30, 2, 6.0), ("SiteBSentinel", sentinel, -118, 56, 1, 4.0)]


def npcs(guide, merchant):
    guide.update({"node": guide["id"].title(), "x": 4.5, "z": 24.0, "yaw": 200})
    merchant.update({"node": merchant["id"].title(), "x": 10.5, "z": 25.0, "yaw": -110})
    return [guide, merchant]


LORE_SPOTS = [(-5.0, 24.0, 40), (92.0, -26.0, -60), (6.0, -140.0, 180)]


def quests(p, guide, gname, merch, mname, thrall, sentinel, mat, site_a, site_b, ridge, gate_key, arena, boss_id, boss_name,
           levels, xp, gold, rewards, unlock_text):
    """welcome (guide) -> hunt (merchant) -> survey (guide, opens the gate) -> warden (guide)."""
    return [
        (f"{p}_welcome", rewards["welcome_title"], rewards["welcome_desc"], guide, gname, guide,
         f"Return to {gname.split()[0]} in camp", "", levels[0],
         [(3, merch, 1, f"Meet {mname}"), (2, site_a, 1, f"Look over {site_a}")],
         xp[0], gold[0], rewards["welcome"], 0),
        (f"{p}_hunt", rewards["hunt_title"], rewards["hunt_desc"], merch, mname, merch,
         f"Return to {mname.split()[0]}", f"{p}_welcome", levels[1],
         [(0, thrall[0], 6, f"Break {thrall[1]}s"), (0, sentinel[0], 2, f"Bring down {sentinel[1]}s"),
          (1, mat[0], 4, f"Gather {mat[1]}s")],
         xp[1], gold[1], rewards["hunt"], 2),
        (f"{p}_survey", rewards["survey_title"], rewards["survey_desc"], guide, gname, guide,
         f"Return to {gname.split()[0]} in camp", f"{p}_hunt", levels[2],
         [(2, site_b, 1, f"Find {site_b}"), (2, ridge, 1, f"Climb to {ridge}"),
          (4, f"{gate_key}_door", 1, "Examine the gate's seal")],
         xp[2], gold[2], rewards["survey"], 1),
        (f"{p}_warden", rewards["warden_title"], rewards["warden_desc"], guide, gname, guide,
         f"Report to {gname.split()[0]} in camp", f"{p}_survey", levels[3],
         [(2, arena, 1, "Pass through the gate"), (0, boss_id, 1, f"Defeat {boss_name}")],
         xp[3], gold[3], rewards["warden"], 3),
    ]


def guide_dialogue(p, short, gate_key, lines):
    """lines: dict of node -> text block (speaker lines and choices)."""
    return f"""
== start
[quest_ready:{p}_warden] -> warden_turn_in
[quest_active:{p}_warden] -> warden_waiting
[quest_available:{p}_warden] -> warden_offer
[quest_ready:{p}_survey] -> survey_turn_in
[quest_active:{p}_survey] -> survey_waiting
[quest_available:{p}_survey] -> survey_offer
[quest_ready:{p}_welcome] -> welcome_turn_in
[quest_active:{p}_welcome] -> welcome_waiting
[quest_available:{p}_welcome] -> welcome_offer
[quest_done:{p}_warden] -> after_warden
{lines['idle']}
-> menu
== welcome_offer
{lines['welcome_offer']}
* I'll do both. -> end {{start_quest:{p}_welcome}}
* Later. -> end
== welcome_waiting
{lines['welcome_waiting']}
== welcome_turn_in
{lines['welcome_turn_in_a']}
{{complete_quest:{p}_welcome}}
{lines['welcome_turn_in_b']}
== survey_offer
{lines['survey_offer']}
* I'll go. -> end {{start_quest:{p}_survey}}
* Not yet. -> end
== survey_waiting
{lines['survey_waiting']}
== survey_turn_in
{lines['survey_turn_in_a']}
{{complete_quest:{p}_survey}}
{{set_flag:{gate_key}_unsealed}}
{lines['survey_turn_in_b']}
-> warden_offer
== warden_offer
{lines['warden_offer']}
* I'll go through. -> end {{start_quest:{p}_warden}}
* Give me a moment. -> end
== warden_waiting
{lines['warden_waiting']}
-> menu
== warden_turn_in
{lines['warden_turn_in_a']}
{{complete_quest:{p}_warden}}
{lines['warden_turn_in_b']}
== after_warden
{lines['after_warden']}
-> menu
== menu
* What is this place? -> place
* Farewell. -> end
== place
{lines['place']}
-> menu
"""


def merchant_dialogue(p, mid, lines):
    return f"""
== start
[quest_ready:{p}_hunt] -> hunt_turn_in
[quest_active:{p}_hunt] -> hunt_waiting
[quest_available:{p}_hunt] -> hunt_offer
[quest_active:{p}_welcome, !flag:met_{mid}] -> first_meet
{lines['idle']}
-> menu
== first_meet
{{set_flag:met_{mid}}}
{lines['first_meet']}
-> menu
== hunt_offer
{lines['hunt_offer']}
* Consider it done. -> end {{start_quest:{p}_hunt}}
* Not today. -> end
== hunt_waiting
{lines['hunt_waiting']}
== hunt_turn_in
{lines['hunt_turn_in_a']}
{{complete_quest:{p}_hunt}}
{lines['hunt_turn_in_b']}
== menu
* Show me your wares. -> end {{shop}}
* Farewell. -> end
"""


def story_set(n, key, name, gate_key, gate_label, arena_key, boss_id, boss_name, boss_title, lines):
    """Arrival, the gate waking, the boss's introduction and the gate opening after the fight."""
    return [
        (f"floor{n}_arrival", key, [], [], 5, 0.8, f"""
fade out 0.01
shot 90,70,120 -> 30,40,70 8.0 look 0,20,-60 -> 0,22,0
fade in 1.5
title FLOOR {n} | {name}
{lines['arrival']}
waitshot
shot 30,40,70 -> @player+3,3,6 4.0 look 0,22,0 -> @player+0,1.4,0
{lines['arrival_guide']}
waitshot
"""),
        (f"{gate_key}_wakes", key, [f"{gate_key}_unsealed"], [], 20, 0.4, f"""
shot 4,32,10 -> 8,58,-112 6.0 look 0,40,-90 -> 0,50,-148
{lines['gate_wakes']}
waitshot
{lines['gate_wakes_guide']}
"""),
        (f"{boss_id}_wakes", arena_key, [], [f"boss:{boss_id}"], 30, 0.6, f"""
cut @player+0,2.4,-2 look @player+0,1.5,8
shot @player+0,2.4,-2 -> @boss+5,4,-11 5.5 look @player+0,1.5,8 -> @boss+0,2.9,0
{lines['boss_a']}
waitshot
title {boss_name.upper()} | {boss_title}
shot @boss+5,4,-11 -> @boss+2,3.2,-7 3.5 look @boss+0,2.9,0
{lines['boss_b']}
waitshot
"""),
        (f"{gate_key}_open", key, [f"boss:{boss_id}"], [], 40, 0.8, f"""
shot @player+0,3,4 -> @player+0,24,26 7.0 look @player+0,1.5,0 -> 0,300,-420
{lines['open']}
waitshot
title {lines['open_title']}
wait 2.5
{lines['open_guide']}
"""),
    ]


ARENA_TIPS = "Stepping back onto the threshold makes the warden reset. Use it to catch your breath, at the cost of the fight."

# =============================================================================================
# Floor 3: Thornwild
# =============================================================================================

F3_ITEMS = {
    "thornwood_sabre": eq("Thornwood Sabre", "A curved blade with a grip of living thornwood. It grows a little tighter around the hand each day.",
                          1, "sword", (0.55, 0.8, 0.45), 3.0, 230, 10, weapon_kind="1h_sword", damage=34.0, strength=2, agility=1),
    "briarheart_greatsword": eq("Briarheart Greatsword", "Two-handed and heavy as a fallen bough. Briar roots are bound around the fuller.",
                                1, "greatsword", (0.45, 0.7, 0.35), 7.5, 300, 11, weapon_kind="2h_sword", damage=46.0, strength=3),
    "thornwall_shield": eq("Thornwall Shield", "Woven briar over an oak frame. Whatever hits it comes away scratched.",
                           2, "shield", (0.5, 0.72, 0.4), 5.0, 240, 10, model_key="badge", defense=14.0, vitality=2),
    "wildwarden_hood": eq("Wildwarden Hood", "A hood of moss-green felt, stitched with thorns along the brim. Briarhold's scouts wear nothing else.",
                          3, "helmet", (0.45, 0.65, 0.4), 1.2, 200, 11, defense=8.0, agility=2),
    "briar_heart": material("Briar Heart", "A knot of red thorn that beats, faintly, like a slow pulse. Odo pays well for them.", (0.85, 0.3, 0.35), 9),
    "vexis_crownblade": eq("Vexis's Crownblade", "The Warden of the Third Gate's sword. Thorns grow along the spine of the blade and drink what they cut.",
                           1, "greatsword", (0.7, 0.95, 0.5), 8.0, 700, 13, weapon_kind="2h_sword", damage=54.0, strength=4, agility=2),
    "briar_crown": eq("The Briar Crown", "A circlet of living thorn that Vexis wore through bone. It has stopped growing now. Mostly.",
                      3, "helmet", (0.6, 0.9, 0.45), 1.5, 600, 13, defense=12.0, vitality=3, max_health=40.0),
    "sigil_of_the_third_gate": eq("Sigil of the Third Gate", "Green bronze, wound with a single briar. The third gate opened for you; the fourth is listening.",
                                  5, "charm", (0.55, 0.9, 0.5), 0.3, 650, 13, strength=3, vitality=3, endurance=2, max_health=40.0),
}

F3 = {
    "n": 3, "key": "floor_003", "name": "Thornwild", "subtitle": "A forest that grew around the bones of the Spire",
    "level": 10, "music": ("thornwild", "thornwild"), "ambience": "thornwild", "footsteps": "grass", "seed": 53, "hills": 28.0,
    "weather": {"clear": 2, "cloudy": 3, "rain": 3, "mist": 3},
    "tips": ["Thornbound Thralls come in threes. Back up to a tree so they cannot surround you.",
             "Briar Sentinels block often. A heavy blow or a parry opens them up.",
             "Odo buys Briar Hearts. Nobody knows what he does with them, and he prefers it that way.",
             "Rest at a Waystone to travel between the floors you have opened.",
             "Mist pools under the Thornwild canopy at dusk. Stay on the paths."],
    "items": F3_ITEMS,
    "enemies": [
        {"id": "thornbound_thrall", "name": "Thornbound Thrall", "level": 11, "base": "minion", "weapon": "blade",
         "height": 1.8, "tint": (0.6, 0.82, 0.48), "health": 220, "damage": 24, "poise": 36, "xp": 110, "gold": (14, 30),
         "speed": 1.04, "cooldown": 1.55,
         "loot": [("healing_draught", 8), ("greater_healing_draught", 10), ("briar_heart", 22), ("bone_shard", 10),
                  ("thornwood_sabre", 2), ("wildwarden_hood", 2)]},
        {"id": "briar_sentinel", "name": "Briar Sentinel", "level": 12, "base": "warrior", "weapon": "axe", "shield": True,
         "height": 2.1, "tint": (0.48, 0.72, 0.42), "health": 380, "damage": 33, "poise": 90, "block": 0.45, "xp": 170,
         "gold": (28, 55), "rolls": 2, "chance": 0.8, "speed": 0.98, "cooldown": 1.75,
         "loot": [("greater_healing_draught", 12), ("briar_heart", 18), ("briarheart_greatsword", 4), ("thornwall_shield", 4),
                  ("wildwarden_hood", 3), ("thornwood_sabre", 3)]},
    ],
    "boss": {"id": "thorn_warden", "name": "Vexis", "title": "Warden of the Third Gate", "level": 14, "health": 2600,
             "damage": 39, "poise": 380, "xp": 2400, "weapon": "blade", "shield": True, "tint": (0.62, 0.88, 0.5),
             "unlocks": 4, "gold": (520, 680), "enrage": 280.0, "run": 4.8,
             "loot": [("vexis_crownblade", 5), ("briar_crown", 5), ("briarheart_greatsword", 2), ("thornwall_shield", 2),
                      ("wildwarden_hood", 2), ("thornwood_sabre", 2)],
             "hoard": [("vexis_crownblade", 3), ("briar_crown", 3), ("briarheart_greatsword", 3), ("thornwall_shield", 3),
                       ("wildwarden_hood", 3), ("greater_healing_draught", 4)],
             "phases": [("The Thorns Stir", 1.0, 1.05, 1.0, 1.0, 8.0, 5.0, 1.2, 1.5, 3, 1.15, 1.0, 0, (0.55, 1, 0.4)),
                        ("Bloodbloom", 0.6, 1.18, 1.14, 0.8, 6.5, 5.6, 1.1, 1.6, 5, 1.05, 1.15, 2, (0.95, 0.3, 0.45)),
                        ("The Crown Closes", 0.3, 1.32, 1.3, 0.66, 5.2, 6.2, 0.95, 1.75, 7, 0.9, 1.25, 3, (1, 0.85, 0.4))]},
    "camp": {"name": "Briarhold", "desc": "A clearing the forest agreed to leave alone", "waystone": "Briarhold Waystone",
             "buildings": [("Tavern", "building_tavern_blue", 17, 22, -70, 9.0), ("Lodge", "building_home_A_blue", -16, 18, 60, 9.0),
                           ("Mill", "building_windmill_blue", -18, 44, 120, 9.0), ("Lookout", "building_tower_A_blue", 14, 46, 200, 9.0),
                           ("Well", "building_well_blue", 7, 40, 0, 6.0), ("FenceA", "fence_wood_straight", 26, 34, 90, 4.0),
                           ("FenceB", "fence_wood_straight", 26, 26, 90, 4.0), ("FenceC", "fence_wood_straight", -27, 28, 90, 4.0)]},
    "sites": [{"name": "The Bramble Maze", "x": 105, "z": -30, "r": 32, "h": 9.0, "desc": "Hedges of thorn, older than the camp",
               "colour": (0.6, 1, 0.45)},
              {"name": "Hollowroot", "x": -110, "z": 45, "r": 30, "h": 7.0, "desc": "A sunken grove under one enormous root",
               "colour": (0.85, 0.7, 1), "bend": -10}],
    "lakes": [(-112.0, 50.0, 12.0, 6.4)],
    "ruins": [("MazeShrine", "building_destroyed", 118, 9.0, -42, 30, 9.0), ("HollowShrine", "building_destroyed", -122, 7.0, 34, 200, 8.0),
              ("MazeFence0", "fence_stone_straight", 96, 9.0, -20, 0, 4.0), ("MazeFence1", "fence_stone_straight", 114, 9.0, -20, 0, 4.0),
              ("MazeFence2", "fence_stone_straight", 90, 9.0, -36, 90, 4.0)],
    "pass_name": "The Thornway", "ridge": {"name": "The Thorn Crown", "desc": "The Third Gate stands in a crown of briars"},
    "gate": {"key": "third_gate", "label": "The Third Gate",
             "locked": "Briars have grown through the seal and hold it shut. Wren will know what they want."},
    "arena": {"key": "briar_throne", "name": "The Briar Throne", "subtitle": "Beyond the Third Gate",
              "zone_desc": "Where Vexis waits on a throne of thorn", "safe_name": "Gate Threshold",
              "safe_desc": "The briars do not reach the threshold, and neither does Vexis.", "lore": ["throne_roots"],
              "env": {"background": (0.02, 0.05, 0.03), "ambient": (0.38, 0.55, 0.4), "fog": (0.06, 0.14, 0.07),
                      "glow": (0.55, 1, 0.45)},
              "tips": ["Vexis's shield turns your blows aside only from the front. Circle her.",
                       "Rings of thorn burst from the floor. Watch for the red circles and roll out.",
                       "In her last phases Vexis calls Thornbound Thralls out of the roots. Clear them fast or keep moving.",
                       ARENA_TIPS]},
    "props": [("Forest", "trees_B_large", 80, "radius = 185.0\ncluster_threshold = 0.35\nsize_range = Vector2(6, 9)\ncollider_radius = 0.5\nmin_up = 0.75"),
              ("Thickets", "trees_A_large", 60, "radius = 185.0\ncluster_threshold = 0.4\nsize_range = Vector2(6, 9)\ncollider_radius = 0.5\nmin_up = 0.75"),
              ("LoneTrees", "tree_single_A", 60, "radius = 185.0\nsize_range = Vector2(6, 10)\ncollider_radius = 0.045"),
              ("MazeHedges", "trees_A_medium", 34, "center = Vector2(105, -30)\nradius = 30.0\ninner_radius = 10.0\navoid_paths = true\nsize_range = Vector2(4, 6)\ncollider_radius = 0.5\nmin_up = 0.6"),
              ("Boulders", "rock_single_D", 45, "radius = 188.0\nsize_range = Vector2(2, 6)\nsize_by_height = false\nsink = 0.2\nmax_tilt_deg = 14.0\ncollider_radius = 0.35\nmin_up = 0.45"),
              ("Stones", "rock_single_C", 90, "radius = 188.0\nsize_range = Vector2(0.8, 2.4)\nsize_by_height = false\nsink = 0.15\nmax_tilt_deg = 16.0\nalign_to_ground = true\ncollider_radius = 0.35\nmin_up = 0.5\nvisibility_range = 160.0")],
    "decor": [("Lily0", "waterlily_A", -108, 6.22, 46, 0, 2.0), ("Lily1", "waterlily_A", -116, 6.22, 53, 70, 1.6),
              ("Lily2", "waterlily_A", -105, 6.22, 56, 140, 1.8)],
    "look": {"sky_top": (0.22, 0.42, 0.5), "sky_horizon": (0.66, 0.8, 0.72), "ground_bottom": (0.42, 0.55, 0.5),
             "fog": (0.55, 0.72, 0.6), "fog_density": 0.0022, "vfog": 0.008, "saturation": 1.08, "ambient": 0.8,
             "sun": (1.0, 0.95, 0.82), "sun_energy": 1.15,
             "grass_light": (0.38, 0.6, 0.3), "grass_dark": (0.18, 0.36, 0.2), "grass_warm": (0.5, 0.56, 0.28),
             "dirt": (0.4, 0.32, 0.24), "rock_light": (0.5, 0.55, 0.5), "rock_dark": (0.26, 0.3, 0.27),
             "flower_a": (0.9, 0.35, 0.4), "flower_b": (0.95, 0.85, 0.5),
             "blade_root": (0.14, 0.3, 0.16), "blade_tip": (0.45, 0.7, 0.32), "tufts": 750},
    "npcs": npcs({"id": "wren", "name": "Wren Holloway", "title": "Lanternbearer Pathfinder", "model": "rogue"},
                 {"id": "odo", "name": "Odo Brack", "title": "Herbalist of Briarhold", "model": "mage",
                  "shop_title": "Odo's Remedies",
                  "shop": ["healing_draught", "greater_healing_draught", "thornwood_sabre", "briarheart_greatsword",
                           "thornwall_shield", "wildwarden_hood"]}),
    "lore_stones": [("briarhold_lantern", *LORE_SPOTS[0]), ("bramble_maze", *LORE_SPOTS[1]), ("third_gate_briars", *LORE_SPOTS[2])],
    "lore": [("briarhold_lantern", "The Lantern Tree", "Briarhold",
              "An old oak at the edge of camp, hung with dozens of Lanternbearer lanterns. Each one has a name tag tied to the handle.\n\nWren lights a new one for every climber who arrives. She does not take them down."),
             ("bramble_maze", "The Gardener's Plan", "The Bramble Maze",
              "A bronze plate, half-swallowed by thorn: LUMEN FORGE · BIOME 3 · PROCEDURAL HEDGE TEST.\n\nThe hedges no longer match the plan engraved beneath it. They have been growing on their own for a long time."),
             ("third_gate_briars", "The Briar Seal", "The Thorn Crown",
              "Briars run through the Third Gate's seal like veins. Carved in the arch: THE WARDEN OF THORN SLEEPS WHILE THE FOREST IS FED.\n\nSomeone has added, in charcoal: FED WITH WHAT?"),
             ("throne_roots", "The Root Ledger", "The Briar Throne",
              "Names are carved into the roots around the throne, hundreds of them, each one grown over with bark.\n\nThe newest are still legible. Some of them are names from the Lantern Tree.")],
    "story": story_set(3, "floor_003", "Thornwild", "third_gate", "The Third Gate", "briar_throne", "thorn_warden", "Vexis",
                       "Warden of the Third Gate", {
        "arrival": "say The Waystone lets go, and the air is warm, wet and green.\nsay A forest has grown over this floor, thick enough to hide the sky in places. Far to the north, briars crown a ridge.",
        "arrival_guide": "say Wren: Stay on the paths until you know which trees bite. That's a joke. Mostly.",
        "gate_wakes": "say Up on the Thorn Crown, the briars around the Third Gate shiver and draw back.\nsay The seal splits along a seam of green light.",
        "gate_wakes_guide": "say Wren: There. The forest has eaten. Let's not stand here while it decides on seconds.",
        "boss_a": "say The briars part around a throne grown out of living root. The forest has been keeping something.",
        "boss_b": "say Vexis rises, crowned with thorn, and the roots of the hall turn towards you like a crowd.",
        "open": "say Back in Briarhold, every lantern on the old oak flares at once.\nsay Overhead, the underside of the fourth floor shines like still water.",
        "open_title": "FLOOR 4 UNLOCKED | The climb goes on",
        "open_guide": "say Wren: Back to the Waystone, climber. The forest is quiet. I don't trust it, but it's quiet."}),
    "quests": quests("thornwild", "wren", "Wren Holloway", "odo", "Odo Brack", ("thornbound_thrall", "Thornbound Thrall"),
                     ("briar_sentinel", "Briar Sentinel"), ("briar_heart", "Briar Heart"), "The Bramble Maze", "Hollowroot",
                     "The Thorn Crown", "third_gate", "The Briar Throne", "thorn_warden", "Vexis, Warden of the Third Gate",
                     (10, 10, 11, 11), (500, 1100, 700, 1800), (140, 320, 240, 650), {
        "welcome_title": "Under the Canopy",
        "welcome_desc": "Wren of the Lanternbearers met you at the Briarhold Waystone. Meet Odo, the camp's herbalist, then look at the Bramble Maze for yourself.",
        "welcome": [("greater_healing_draught", 3)],
        "hunt_title": "Thorns in the Maze",
        "hunt_desc": "Thornbound Thralls and Briar Sentinels have taken the Bramble Maze, and Odo needs Briar Hearts for his remedies. Break them and bring back the hearts.",
        "hunt": [("thornwood_sabre", 1)],
        "survey_title": "The Third Gate",
        "survey_desc": "Wren wants the whole floor mapped: the sunken grove of Hollowroot to the west, then the Thorn Crown and the Third Gate to the north.",
        "survey": [("wildwarden_hood", 1)],
        "warden_title": "The Briar Throne",
        "warden_desc": "The Third Gate is open. Beyond it waits the Briar Throne and the warden who sits on it. Go through and end it.",
        "warden": [("sigil_of_the_third_gate", 1)]}, "FLOOR 4"),
}
F3["npcs"][0]["dialogue"] = guide_dialogue("thornwild", "Wren", "third_gate", {
    "idle": "Wren: Lanterns lit, paths clear. The trees are behaving.",
    "welcome_offer": "Wren: Another one through the Second Gate. Wren Holloway, Lanternbearers. Pell sends his regards, and says you hit hard.\nWren: This is Thornwild, $name. Everything here grows, and some of it grows towards you.\nWren: Two things. Meet Odo, our herbalist, by the tavern. Then look at the Bramble Maze, east along the old road. Look, don't fight. Yet.",
    "welcome_waiting": "Wren: Odo's by the tavern, the maze is east. Come back when you've seen both.",
    "welcome_turn_in_a": "Wren: So you've seen the maze. The hedges move at night. Not much. Enough.",
    "welcome_turn_in_b": "Wren: Take those draughts. Odo will want help, and he pays in things that actually heal.",
    "survey_offer": "Wren: The maze is quieter. Now I want the rest of the floor on the map.\nWren: West of camp there's a sunken grove under one great root. Hollowroot. Find it. Then climb the Thornway north to the Thorn Crown and look at the Third Gate's seal.",
    "survey_waiting": "Wren: Hollowroot to the west, then north up the Thornway to the gate. Look at the seal and come back.",
    "survey_turn_in_a": "Wren: Briars through the seal, you say? Then the forest is holding it shut. And forests can be persuaded.",
    "survey_turn_in_b": "Wren: I've been burning Odo's briar hearts in the lantern on the ridge. Hear that? The Crown just let go.",
    "warden_offer": "Wren: Whatever's past that gate has been feeding this forest for a long time. Go through and put it down.",
    "warden_waiting": "Wren: The Third Gate's open. Through it, to the throne. I'll keep a lantern lit for you.",
    "warden_turn_in_a": "Wren: You're back. The whole forest sighed when she fell. Even the trees sounded relieved.",
    "warden_turn_in_b": "Wren: Take the sigil. Floor Four is waiting above the Crown, and I'm told it's mostly water.",
    "after_warden": "Wren: Floor Four's above the Crown. The Waystone will take you when you're ready.",
    "place": "Wren: The Spire's third floor. A forest that grew over the builders' gardens. The Bramble Maze east, Hollowroot west, the Thorn Crown north.\nWren: Rest at the Waystone and it will carry you back down whenever you need."})
F3["npcs"][1]["dialogue"] = merchant_dialogue("thornwild", "odo", {
    "idle": "Odo: Remedies for every wound, and a few for wounds you haven't had yet.",
    "first_meet": "Odo: Wren sent you. Odo Brack. I make the draughts that keep Briarhold standing, and I sell the blades that keep it honest.\nOdo: Anything you need, I have. Anything you find, I'll probably buy.",
    "hunt_offer": "Odo: The Bramble Maze used to be my garden. Now the dead tend it, and badly.\nOdo: Break six Thornbound Thralls and two Briar Sentinels, and bring me four Briar Hearts from their chests. I'll make it worth your while.",
    "hunt_waiting": "Odo: Six Thralls, two Sentinels, four Briar Hearts. The maze is east.",
    "hunt_turn_in_a": "Odo: Still beating. Lovely. Put them in the jar, quickly.",
    "hunt_turn_in_b": "Odo: That sabre grew in my back garden. Wren was asking for you, too."})

# =============================================================================================
# Floor 4: Mirrorfall Lakes
# =============================================================================================

F4_ITEMS = {
    "stillwater_blade": eq("Stillwater Blade", "A thin, bright sword forged on the shore. In calm light you can see the lake in it.",
                           1, "sword", (0.6, 0.8, 1.0), 2.8, 320, 13, weapon_kind="1h_sword", damage=42.0, strength=3, agility=2),
    "tidebreaker": eq("Tidebreaker", "A broad two-handed blade with a wave-shaped edge. It parts water and armour alike.",
                      1, "greatsword", (0.45, 0.65, 0.95), 7.8, 420, 14, weapon_kind="2h_sword", damage=57.0, strength=4),
    "mirror_ward": eq("Mirror Ward", "A tall shield faced with polished silver. Enemies hesitate when they see themselves in it.",
                      2, "shield", (0.75, 0.85, 1.0), 6.0, 340, 13, model_key="rectangle", defense=17.0, vitality=3),
    "ferrymans_cloak": eq("Ferryman's Cloak", "Oiled blue wool that sheds water and wind. Tamsin's ferrymen wear them in every weather.",
                          4, "cape", (0.4, 0.55, 0.8), 1.6, 280, 14, defense=7.0, endurance=3, max_stamina=25.0),
    "mirror_shard": material("Mirror Shard", "A sliver of glass from a Mirror Sentinel's chest. Your reflection in it is a little late.", (0.75, 0.9, 1.0), 12),
    "superior_healing_draught": {"display_name": '"Superior Healing Draught"', "description": '"Restores 150 health. Cold as lake water and twice as clear."',
                                 "kind": 1, "slot": 0, "icon": '"potion"', "icon_colour": "Color(0.45, 0.75, 1.0, 1)", "weight": 0.3,
                                 "value": 45, "required_level": 1, "max_stack": 10, "can_roll_rarity": "false", "heal_amount": 150.0},
    "ysoldes_drowned_edge": eq("Ysolde's Drowned Edge", "The Warden of the Fourth Gate's sword. It is always wet, and it never rusts.",
                               1, "sword", (0.55, 0.9, 1.0), 3.0, 900, 16, weapon_kind="1h_sword", damage=52.0, strength=4, agility=3),
    "chapel_bell_aegis": eq("Chapel Bell Aegis", "A shield hammered from the drowned chapel's bell. It still rings, very quietly, when struck.",
                            2, "shield", (0.7, 0.8, 0.95), 7.0, 820, 16, model_key="spike", defense=22.0, vitality=4),
    "sigil_of_the_fourth_gate": eq("Sigil of the Fourth Gate", "Silver, with a drop of water sealed inside that never falls. The fourth gate opened for you; the fifth is listening.",
                                   5, "charm", (0.6, 0.85, 1.0), 0.3, 850, 16, strength=3, vitality=4, endurance=3, max_health=55.0),
}

F4 = {
    "n": 4, "key": "floor_004", "name": "Mirrorfall Lakes", "subtitle": "Still water that remembers every face",
    "level": 13, "music": ("mirrorfall", "mirrorfall"), "ambience": "mirrorfall", "footsteps": "grass", "seed": 71, "hills": 22.0,
    "weather": {"clear": 3, "cloudy": 2, "rain": 1, "mist": 5},
    "tips": ["Drowned Thralls are quick. Dodge through them, not away from them.",
             "Mirror Sentinels block often. Heavy blows and parries open them up.",
             "Tamsin buys Mirror Shards. Look at them as little as you can.",
             "Superior Healing Draughts restore 150 health. Tamsin sells them; so do the lakes, sometimes.",
             "Rest at a Waystone to travel between the floors you have opened."],
    "items": F4_ITEMS,
    "enemies": [
        {"id": "drowned_thrall", "name": "Drowned Thrall", "level": 14, "base": "minion", "weapon": "blade",
         "height": 1.8, "tint": (0.55, 0.78, 0.92), "health": 290, "damage": 30, "poise": 42, "xp": 150, "gold": (20, 40),
         "speed": 1.08, "cooldown": 1.5,
         "loot": [("greater_healing_draught", 12), ("superior_healing_draught", 6), ("mirror_shard", 22), ("bone_shard", 8),
                  ("stillwater_blade", 2), ("ferrymans_cloak", 2)]},
        {"id": "mirror_sentinel", "name": "Mirror Sentinel", "level": 15, "base": "warrior", "weapon": "axe", "shield": True,
         "height": 2.15, "tint": (0.78, 0.88, 1.0), "health": 500, "damage": 40, "poise": 110, "block": 0.5, "xp": 230,
         "gold": (38, 70), "rolls": 2, "chance": 0.8, "speed": 1.0, "cooldown": 1.7,
         "loot": [("superior_healing_draught", 10), ("mirror_shard", 18), ("tidebreaker", 4), ("mirror_ward", 4),
                  ("ferrymans_cloak", 3), ("stillwater_blade", 3)]},
    ],
    "boss": {"id": "drowned_warden", "name": "Ysolde", "title": "Warden of the Fourth Gate", "level": 17, "health": 3500,
             "damage": 46, "poise": 420, "xp": 3300, "weapon": "blade", "shield": False, "tint": (0.62, 0.82, 1.0),
             "unlocks": 5, "gold": (680, 860), "enrage": 290.0, "run": 5.0, "cooldown": 1.4,
             "loot": [("ysoldes_drowned_edge", 5), ("chapel_bell_aegis", 5), ("tidebreaker", 2), ("mirror_ward", 2),
                      ("ferrymans_cloak", 2), ("stillwater_blade", 2)],
             "hoard": [("ysoldes_drowned_edge", 3), ("chapel_bell_aegis", 3), ("tidebreaker", 3), ("mirror_ward", 3),
                       ("ferrymans_cloak", 3), ("superior_healing_draught", 4)],
             "phases": [("Still Water", 1.0, 1.08, 1.0, 1.0, 7.5, 5.2, 1.15, 1.5, 4, 1.1, 1.05, 0, (0.5, 0.8, 1)),
                        ("The Undertow", 0.6, 1.2, 1.15, 0.78, 6.2, 5.8, 1.05, 1.6, 6, 1.0, 1.15, 2, (0.3, 0.55, 1)),
                        ("Mirror Break", 0.3, 1.35, 1.32, 0.64, 5.0, 6.4, 0.92, 1.8, 8, 0.88, 1.3, 3, (0.9, 0.95, 1))]},
    "camp": {"name": "Stillwater Landing", "desc": "A ferry town on the only dry shore", "waystone": "Stillwater Waystone",
             "buildings": [("Chapel", "building_church_blue", 18, 22, -70, 9.0), ("Boathouse", "building_home_B_blue", -16, 18, 60, 9.0),
                           ("Market", "building_market_blue", -18, 44, 120, 9.0), ("FerryHouse", "building_home_A_blue", 14, 46, 200, 9.0),
                           ("Well", "building_well_blue", 7, 40, 0, 6.0), ("FenceA", "fence_wood_straight", -6, 54, 0, 4.0),
                           ("FenceB", "fence_wood_straight", 6, 54, 0, 4.0)]},
    "sites": [{"name": "The Glass Shallows", "x": 105, "z": -30, "r": 32, "h": 8.0, "desc": "Shallow water over a floor of broken mirrors",
               "colour": (0.7, 0.9, 1)},
              {"name": "Mirrorfall Mere", "x": -110, "z": 45, "r": 30, "h": 6.5, "desc": "The great lake, where the falls come down",
               "colour": (0.55, 0.8, 1), "bend": -10}],
    "lakes": [(-112.0, 48.0, 24.0, 5.9), (112.0, -20.0, 13.0, 7.6), (-62.0, -58.0, 16.0, 9.4), (62.0, 78.0, 14.0, 9.4)],
    "ruins": [("ShallowsChapel", "building_destroyed", 120, 8.0, -44, 30, 9.0), ("MereRuinEast", "building_destroyed", -84, 6.5, 26, 60, 7.0),
              ("MereRuin", "building_destroyed", -132, 6.5, 70, 200, 8.0)],
    "pass_name": "The Ferry Stair", "ridge": {"name": "The Weeping Ridge", "desc": "The Fourth Gate stands where the falls begin"},
    "gate": {"key": "fourth_gate", "label": "The Fourth Gate",
             "locked": "The seal is slick with water that runs upward. It won't open for a dry hand. Sister Ilse would know."},
    "arena": {"key": "drowned_chapel", "name": "The Drowned Chapel", "subtitle": "Beyond the Fourth Gate",
              "zone_desc": "A chapel at the bottom of the lake, somehow dry", "safe_name": "Gate Threshold",
              "safe_desc": "The water stops at the threshold, and so does Ysolde.", "lore": ["chapel_hymnal"],
              "env": {"background": (0.02, 0.04, 0.08), "ambient": (0.36, 0.48, 0.66), "fog": (0.05, 0.1, 0.18),
                      "glow": (0.45, 0.7, 1)},
              "tips": ["Ysolde carries no shield, but she is fast. Dodge late, through her swing.",
                       "Rings of water burst from the floor. Watch for the red circles and roll out.",
                       "In her last phases Ysolde calls Drowned Thralls up through the flagstones. Clear them fast or keep moving.",
                       ARENA_TIPS]},
    "props": [("ShoreTrees", "tree_single_B", 55, "radius = 185.0\nsize_range = Vector2(6, 10)\ncollider_radius = 0.045"),
              ("Groves", "trees_A_medium", 45, "radius = 185.0\ncluster_threshold = 0.5\nsize_range = Vector2(6, 9)\ncollider_radius = 0.5\nmin_up = 0.75"),
              ("ShoreRocks", "rock_single_A", 60, "radius = 188.0\nsize_range = Vector2(1.2, 3.5)\nsize_by_height = false\nsink = 0.2\nmax_tilt_deg = 18.0\ncollider_radius = 0.35\nmin_up = 0.5"),
              ("Crags", "rock_single_E", 40, "radius = 188.0\nsize_range = Vector2(3, 7)\nsize_by_height = false\nsink = 0.2\nmax_tilt_deg = 14.0\ncollider_radius = 0.35\nmin_up = 0.45"),
              ("Pebbles", "rock_single_B", 90, "radius = 188.0\nsize_range = Vector2(0.6, 2.0)\nsize_by_height = false\nsink = 0.15\nmax_tilt_deg = 16.0\nalign_to_ground = true\ncollider_radius = 0.35\nmin_up = 0.5\nvisibility_range = 160.0")],
    "decor": [("Lily0", "waterlily_A", -104, 5.72, 40, 0, 2.0), ("Lily1", "waterlily_A", -118, 5.72, 56, 70, 1.8),
              ("Lily2", "waterlily_A", -100, 5.72, 58, 140, 1.6), ("Lily3", "waterlily_A", -124, 5.72, 42, 210, 2.2),
              ("Lily4", "waterlily_A", -58, 9.22, -54, 30, 1.8), ("Lily5", "waterlily_A", -66, 9.22, -62, 100, 1.6),
              ("Lily6", "waterlily_A", 60, 9.22, 74, 160, 1.8), ("Lily7", "waterlily_A", 116, 7.42, -16, 40, 1.4)],
    "look": {"sky_top": (0.3, 0.45, 0.72), "sky_horizon": (0.8, 0.86, 0.94), "ground_bottom": (0.6, 0.68, 0.8),
             "fog": (0.75, 0.82, 0.92), "fog_density": 0.002, "vfog": 0.009, "saturation": 0.95, "ambient": 0.9,
             "sun": (0.95, 0.97, 1.0), "sun_energy": 1.1,
             "grass_light": (0.5, 0.66, 0.5), "grass_dark": (0.28, 0.44, 0.36), "grass_warm": (0.58, 0.62, 0.48),
             "dirt": (0.46, 0.44, 0.4), "rock_light": (0.62, 0.66, 0.7), "rock_dark": (0.32, 0.36, 0.42),
             "flower_a": (0.85, 0.9, 1.0), "flower_b": (0.6, 0.7, 0.95),
             "blade_root": (0.22, 0.36, 0.3), "blade_tip": (0.6, 0.74, 0.55), "tufts": 550},
    "npcs": npcs({"id": "ilse", "name": "Sister Ilse", "title": "Keeper of the Chapel", "model": "mage_staff"},
                 {"id": "tamsin", "name": "Tamsin Reed", "title": "Ferrywoman", "model": "rogue_hooded",
                  "shop_title": "Tamsin's Ferry Stores",
                  "shop": ["greater_healing_draught", "superior_healing_draught", "stillwater_blade", "tidebreaker",
                           "mirror_ward", "ferrymans_cloak"]}),
    "lore_stones": [("stillwater_bell", *LORE_SPOTS[0]), ("glass_shallows", *LORE_SPOTS[1]), ("fourth_gate_water", *LORE_SPOTS[2])],
    "lore": [("stillwater_bell", "The Shore Bell", "Stillwater Landing",
              "A small bell on a post by the jetty. Tamsin rings it once for every ferry that comes back.\n\nThe rope is new. The bell is very old, and has the Lumen Forge's mark on its lip."),
             ("glass_shallows", "The Reflection Test", "The Glass Shallows",
              "A plaque under the shallow water: LUMEN FORGE · BIOME 4 · REFLECTION PASS.\n\nYour reflection in the broken mirrors around it moves a moment after you do. Sometimes it does not move at all."),
             ("fourth_gate_water", "The Wet Seal", "The Weeping Ridge",
              "Water runs up the Fourth Gate's seal, against all sense, and vanishes at the top. Carved in the arch: THE WARDEN OF WATER SLEEPS UNTIL THE CHAPEL IS RUNG.\n\nThe chapel in question is at the bottom of the lake."),
             ("chapel_hymnal", "The Drowned Hymnal", "The Drowned Chapel",
              "A hymnal lies open on the altar, perfectly dry. Every hymn in it is the same three lines:\n\nCLIMB, AND BE COUNTED. FALL, AND BE KEPT. REACH THE TOP, AND BE ASKED.")],
    "story": story_set(4, "floor_004", "Mirrorfall Lakes", "fourth_gate", "The Fourth Gate", "drowned_chapel", "drowned_warden", "Ysolde",
                       "Warden of the Fourth Gate", {
        "arrival": "say The Waystone lets go, and you are standing on a shore.\nsay Lakes as still as glass spread out on every side. To the north, water pours up a ridge instead of down it.",
        "arrival_guide": "say Ilse: Welcome to Stillwater, climber. Don't look into the lakes for long. They look back.",
        "gate_wakes": "say On the Weeping Ridge, the water running up the Fourth Gate's seal stops, hangs in the air, and falls.\nsay Somewhere below the lake, a bell rings once.",
        "gate_wakes_guide": "say Ilse: The chapel answered. The gate is open.",
        "boss_a": "say The chapel at the bottom of the lake is dry, and silent, and full of reflected light.",
        "boss_b": "say Ysolde steps out of the mirror behind the altar. Her reflection stays where it is.",
        "open": "say In Stillwater Landing, the shore bell rings by itself.\nsay Overhead, the underside of the fifth floor glows like hot sand.",
        "open_title": "FLOOR 5 UNLOCKED | The climb goes on",
        "open_guide": "say Ilse: Back to the Waystone, climber. The lakes have gone quiet. That's the good kind of quiet."}),
    "quests": quests("mirrorfall", "ilse", "Sister Ilse", "tamsin", "Tamsin Reed", ("drowned_thrall", "Drowned Thrall"),
                     ("mirror_sentinel", "Mirror Sentinel"), ("mirror_shard", "Mirror Shard"), "The Glass Shallows", "Mirrorfall Mere",
                     "The Weeping Ridge", "fourth_gate", "The Drowned Chapel", "drowned_warden", "Ysolde, Warden of the Fourth Gate",
                     (13, 13, 14, 14), (700, 1500, 950, 2400), (190, 430, 320, 880), {
        "welcome_title": "Still Water",
        "welcome_desc": "Sister Ilse met you at the Stillwater Waystone. Meet Tamsin, the ferrywoman, then look at the Glass Shallows for yourself.",
        "welcome": [("superior_healing_draught", 2)],
        "hunt_title": "Broken Mirrors",
        "hunt_desc": "Drowned Thralls and Mirror Sentinels walk the Glass Shallows, and Tamsin needs Mirror Shards to buy passage on the lakes. Break them and bring back the shards.",
        "hunt": [("stillwater_blade", 1)],
        "survey_title": "The Fourth Gate",
        "survey_desc": "Ilse wants to know what the lakes are hiding: find Mirrorfall Mere to the west, then climb the Ferry Stair to the Weeping Ridge and the Fourth Gate.",
        "survey": [("ferrymans_cloak", 1)],
        "warden_title": "The Drowned Chapel",
        "warden_desc": "The Fourth Gate is open. Beyond it lies the Drowned Chapel, and the warden who keeps it. Go through and end it.",
        "warden": [("sigil_of_the_fourth_gate", 1)]}, "FLOOR 5"),
}
F4["npcs"][0]["dialogue"] = guide_dialogue("mirrorfall", "Ilse", "fourth_gate", {
    "idle": "Ilse: The lakes are calm today. That is not always a comfort.",
    "welcome_offer": "Ilse: A climber from the Thornwild. Wren sent word you were coming. I am Sister Ilse, and I keep the chapel at Stillwater.\nIlse: This is Mirrorfall, $name. Still lakes, a ferry town and a ridge where the water runs uphill.\nIlse: Meet Tamsin, the ferrywoman, by the market. Then look at the Glass Shallows, east of here. Only look.",
    "welcome_waiting": "Ilse: Tamsin is by the market, the Shallows are east. Come back when you have seen both.",
    "welcome_turn_in_a": "Ilse: So you have seen the Shallows. The reflections there don't keep time with us any more.",
    "welcome_turn_in_b": "Ilse: Take these draughts. Tamsin will want your help, and she always pays her debts.",
    "survey_offer": "Ilse: The Shallows are quieter. Now I need eyes on the rest of the floor.\nIlse: West lies Mirrorfall Mere, the great lake. Find it. Then climb the Ferry Stair north to the Weeping Ridge and look at the Fourth Gate's seal.",
    "survey_waiting": "Ilse: The Mere to the west, then the Ferry Stair north to the gate. Look at the seal and come back to me.",
    "survey_turn_in_a": "Ilse: Water running up the seal. Of course. It wants the chapel rung.",
    "survey_turn_in_b": "Ilse: The chapel bell's twin hangs in my chapel here. Stand back. I am going to ring it.",
    "warden_offer": "Ilse: Whatever keeps the Drowned Chapel has kept it a long time. Go through, and set it free.",
    "warden_waiting": "Ilse: The Fourth Gate is open. Through it, down to the chapel. I will pray, quietly, in case it helps.",
    "warden_turn_in_a": "Ilse: You came back. The lakes moved, all at once, when she fell. Like something breathing out.",
    "warden_turn_in_b": "Ilse: Take the sigil. Floor Five is waiting above the ridge, and they say it is all sand and sun.",
    "after_warden": "Ilse: Floor Five waits above the Weeping Ridge. The Waystone will take you when you are ready.",
    "place": "Ilse: The Spire's fourth floor. Lakes, a ferry town and a chapel at the bottom of the water. The Glass Shallows east, the Mere west, the Weeping Ridge north.\nIlse: Rest at the Waystone and it will carry you back down whenever you need."})
F4["npcs"][1]["dialogue"] = merchant_dialogue("mirrorfall", "tamsin", {
    "idle": "Tamsin: Ferry's running, stores are open. Pay in gold or pay in shards.",
    "first_meet": "Tamsin: Ilse's newest. Tamsin Reed. I run the ferry, and the stores, and most of what's left of this town.\nTamsin: Draughts, blades, a decent cloak. All for sale. And I buy what the lakes give up.",
    "hunt_offer": "Tamsin: The Glass Shallows used to be our fishing grounds. Now the drowned walk there, and the Sentinels with mirrors for hearts.\nTamsin: Break six Drowned Thralls and two Mirror Sentinels, and bring me four Mirror Shards. I'll see you're paid.",
    "hunt_waiting": "Tamsin: Six Thralls, two Sentinels, four shards. The Shallows are east.",
    "hunt_turn_in_a": "Tamsin: Shards. Wrap them up. Don't look at them.",
    "hunt_turn_in_b": "Tamsin: That blade's from the shore forge. Ilse was asking after you, too."})

# =============================================================================================
# Floor 5: the Sunken Dunes
# =============================================================================================

F5_ITEMS = {
    "glasswind_scimitar": eq("Glasswind Scimitar", "A curved blade of folded steel and fused sand. It sings when it moves fast enough.",
                             1, "sword", (1.0, 0.85, 0.55), 2.8, 420, 16, weapon_kind="1h_sword", damage=50.0, strength=4, agility=3),
    "sunspire_greatblade": eq("Sunspire Greatblade", "A long two-handed blade, sun-bleached white. It is never cool to the touch.",
                              1, "greatsword", (1.0, 0.92, 0.7), 8.0, 560, 17, weapon_kind="2h_sword", damage=66.0, strength=5),
    "dune_pavise": eq("Dune Pavise", "A tall shield of sandstone plates on a bronze frame. Heavy, but nothing gets through.",
                      2, "shield", (0.9, 0.75, 0.5), 7.0, 460, 16, model_key="rectangle", defense=21.0, vitality=4),
    "sandveil_mantle": eq("Sandveil Mantle", "Layered gauze the colour of the dunes. It keeps out the sun, the sand and the worst of the wind.",
                          4, "cape", (0.95, 0.8, 0.55), 1.4, 380, 17, defense=9.0, endurance=4, agility=2, max_stamina=30.0),
    "sun_glass": material("Sun Glass", "A lump of sand turned to glass by something hotter than the sun. Zara trades it by weight.", (1.0, 0.75, 0.35), 16),
    "ankharets_noonblade": eq("Ankharet's Noonblade", "The Warden of the Fifth Gate's sword. It casts no shadow, even at dusk.",
                              1, "greatsword", (1.0, 0.95, 0.6), 8.5, 1200, 18, weapon_kind="2h_sword", damage=78.0, strength=6, agility=2),
    "vaultkeepers_crown": eq("Vaultkeeper's Crown", "A crown of gold and sun glass from the Sunken Vault. Heavier than it looks; worth more than it weighs.",
                             3, "helmet", (1.0, 0.85, 0.4), 2.0, 1100, 18, defense=16.0, vitality=5, max_health=70.0),
    "sigil_of_the_fifth_gate": eq("Sigil of the Fifth Gate", "Gold, warm, and humming faintly. The fifth gate opened for you; the sixth is listening.",
                                  5, "charm", (1.0, 0.85, 0.45), 0.3, 1200, 18, strength=4, vitality=4, endurance=4, agility=2, max_health=70.0),
}

F5 = {
    "n": 5, "key": "floor_005", "name": "The Sunken Dunes", "subtitle": "A buried city under a sea of sand",
    "level": 16, "music": ("dunes", "dunes"), "ambience": "dunes", "footsteps": "grass", "seed": 97, "hills": 26.0,
    "weather": {"clear": 6, "cloudy": 2, "mist": 1},
    "tips": ["Sandscour Thralls hit fast and often. Keep your stamina for dodging.",
             "Dune Sentinels block often. Heavy blows and parries open them up.",
             "Zara trades in Sun Glass. Bring her plenty; she has expensive tastes.",
             "Rest at a Waystone to travel between the floors you have opened.",
             "The Sunspire Dune is the highest point on the floor. The Fifth Gate waits on top."],
    "items": F5_ITEMS,
    "enemies": [
        {"id": "sandscour_thrall", "name": "Sandscour Thrall", "level": 17, "base": "minion", "weapon": "blade",
         "height": 1.8, "tint": (1.0, 0.86, 0.6), "health": 370, "damage": 36, "poise": 48, "xp": 195, "gold": (28, 54),
         "speed": 1.1, "cooldown": 1.45,
         "loot": [("superior_healing_draught", 14), ("sun_glass", 22), ("bone_shard", 8), ("glasswind_scimitar", 2),
                  ("sandveil_mantle", 2)]},
        {"id": "dune_sentinel", "name": "Dune Sentinel", "level": 18, "base": "warrior", "weapon": "axe", "shield": True,
         "height": 2.2, "tint": (0.95, 0.74, 0.46), "health": 640, "damage": 48, "poise": 130, "block": 0.5, "xp": 300,
         "gold": (50, 90), "rolls": 2, "chance": 0.8, "speed": 1.02, "cooldown": 1.65,
         "loot": [("superior_healing_draught", 12), ("sun_glass", 18), ("sunspire_greatblade", 4), ("dune_pavise", 4),
                  ("sandveil_mantle", 3), ("glasswind_scimitar", 3)]},
    ],
    "boss": {"id": "sun_warden", "name": "Ankharet", "title": "Warden of the Fifth Gate", "level": 20, "health": 4600,
             "damage": 54, "poise": 480, "xp": 4400, "weapon": "axe", "shield": True, "tint": (1.0, 0.84, 0.48),
             "unlocks": 6, "gold": (900, 1150), "enrage": 300.0, "run": 5.0, "cooldown": 1.35,
             "loot": [("ankharets_noonblade", 5), ("vaultkeepers_crown", 5), ("sunspire_greatblade", 2), ("dune_pavise", 2),
                      ("sandveil_mantle", 2), ("glasswind_scimitar", 2)],
             "hoard": [("ankharets_noonblade", 3), ("vaultkeepers_crown", 3), ("sunspire_greatblade", 3), ("dune_pavise", 3),
                       ("sandveil_mantle", 3), ("superior_healing_draught", 4)],
             "phases": [("The Vault Opens", 1.0, 1.1, 1.0, 1.0, 7.0, 5.4, 1.1, 1.55, 4, 1.05, 1.1, 1, (1, 0.8, 0.4)),
                        ("Sandstorm", 0.6, 1.22, 1.16, 0.76, 6.0, 6.0, 1.0, 1.65, 6, 0.95, 1.2, 2, (0.95, 0.6, 0.3)),
                        ("Noon Sun", 0.3, 1.38, 1.34, 0.62, 4.8, 6.6, 0.9, 1.85, 8, 0.85, 1.32, 3, (1, 0.98, 0.8))]},
    "camp": {"name": "Oasis of Kesh", "desc": "Palms, shade and the only well for a hundred miles", "waystone": "Kesh Waystone",
             "buildings": [("Bazaar", "building_market_blue", 17, 22, -70, 9.0), ("Caravanserai", "building_tavern_blue", -20, 42, 120, 9.0),
                           ("Dwelling", "building_home_B_blue", -2, 54, 180, 9.0), ("Watchtower", "building_tower_A_blue", 14, 46, 200, 9.0),
                           ("Well", "building_well_blue", 7, 40, 0, 6.0)]},
    "sites": [{"name": "The Buried Bazaar", "x": 105, "z": -30, "r": 32, "h": 9.0, "desc": "Rooftops of a city under the sand",
               "colour": (1, 0.8, 0.45)},
              {"name": "Kesh Sinkhole", "x": -110, "z": 45, "r": 30, "h": 5.0, "desc": "Where the sand drained into the city below",
               "colour": (1, 0.6, 0.35), "bend": -10}],
    "lakes": [(-16.0, 16.0, 7.0, 20.0)],
    "ruins": [("BazaarRuin0", "building_destroyed", 118, 9.0, -42, 30, 9.0), ("BazaarRuin1", "building_destroyed", 94, 8.0, -16, 140, 8.0),
              ("BazaarRuin2", "building_destroyed", 92, 8.5, -46, 250, 7.0), ("SunkTower", "building_tower_A_blue", -126, 0.5, 36, 20, 8.0),
              ("SinkRuin", "building_destroyed", -98, 4.5, 60, 300, 8.0)],
    "pass_name": "The Sunspire Climb", "ridge": {"name": "The Sunspire Dune", "desc": "The Fifth Gate stands on the highest dune"},
    "gate": {"key": "fifth_gate", "label": "The Fifth Gate",
             "locked": "The seal is buried under drifted sand, and more blows in as fast as you dig. Marek would know a way."},
    "arena": {"key": "sunken_vault", "name": "The Sunken Vault", "subtitle": "Beyond the Fifth Gate",
              "zone_desc": "The treasury of the buried city, and its keeper", "safe_name": "Gate Threshold",
              "safe_desc": "The sand stops at the threshold, and so does Ankharet.", "lore": ["vault_inscription"],
              "env": {"background": (0.07, 0.05, 0.02), "ambient": (0.66, 0.54, 0.36), "fog": (0.2, 0.14, 0.06),
                      "glow": (1, 0.8, 0.45)},
              "tips": ["Ankharet's shield turns your blows aside only from the front. Circle him.",
                       "Rings of sand erupt from the floor. Watch for the red circles and roll out.",
                       "Ankharet calls Sandscour Thralls out of the vault walls from the start. Clear them fast or keep moving.",
                       ARENA_TIPS]},
    "props": [("Palms", "tree_single_A", 14, "center = Vector2(0, 30)\nradius = 60.0\nsize_range = Vector2(5, 8)\ncollider_radius = 0.045"),
              ("Outcrops", "rock_single_E", 70, "radius = 188.0\nsize_range = Vector2(3, 9)\nsize_by_height = false\nsink = 0.3\nmax_tilt_deg = 14.0\ncollider_radius = 0.35\nmin_up = 0.45"),
              ("Sandstone", "rock_single_D", 60, "radius = 188.0\nsize_range = Vector2(1.5, 4.5)\nsize_by_height = false\nsink = 0.2\nmax_tilt_deg = 18.0\ncollider_radius = 0.35\nmin_up = 0.5"),
              ("Rubble", "rock_single_A", 50, "center = Vector2(105, -30)\nradius = 30.0\ninner_radius = 8.0\navoid_paths = false\nsize_range = Vector2(1.0, 3.0)\nsize_by_height = false\nsink = 0.1\nmax_tilt_deg = 25.0\ncollider_radius = 0.35\nmin_up = 0.4"),
              ("Grit", "rock_single_C", 80, "radius = 188.0\nsize_range = Vector2(0.6, 1.8)\nsize_by_height = false\nsink = 0.15\nmax_tilt_deg = 16.0\nalign_to_ground = true\ncollider_radius = 0.35\nmin_up = 0.5\nvisibility_range = 160.0")],
    "decor": [("Lily0", "waterlily_A", -14, 19.82, 14, 0, 1.6), ("Lily1", "waterlily_A", -19, 19.82, 19, 90, 1.3)],
    "look": {"sky_top": (0.28, 0.5, 0.82), "sky_horizon": (0.96, 0.88, 0.72), "ground_bottom": (0.85, 0.72, 0.52),
             "fog": (0.96, 0.86, 0.68), "fog_density": 0.0014, "vfog": 0.004, "saturation": 1.05, "ambient": 0.95,
             "sun": (1.0, 0.92, 0.75), "sun_energy": 1.45, "rock_slope": 0.45,
             "grass_light": (0.9, 0.78, 0.55), "grass_dark": (0.8, 0.64, 0.42), "grass_warm": (0.94, 0.72, 0.46),
             "dirt": (0.72, 0.56, 0.38), "rock_light": (0.8, 0.66, 0.5), "rock_dark": (0.52, 0.4, 0.3),
             "flower_a": (0.92, 0.8, 0.58), "flower_b": (0.88, 0.74, 0.52),
             "blade_root": (0.5, 0.42, 0.26), "blade_tip": (0.82, 0.74, 0.5), "grass": False},
    "npcs": npcs({"id": "marek", "name": "Marek Sallow", "title": "Caravan Master", "model": "barbarian"},
                 {"id": "zara", "name": "Zara Quell", "title": "Glass Trader", "model": "rogue",
                  "shop_title": "Zara's Glassworks",
                  "shop": ["greater_healing_draught", "superior_healing_draught", "glasswind_scimitar", "sunspire_greatblade",
                           "dune_pavise", "sandveil_mantle"]}),
    "lore_stones": [("kesh_well", *LORE_SPOTS[0]), ("buried_bazaar", *LORE_SPOTS[1]), ("fifth_gate_sand", *LORE_SPOTS[2])],
    "lore": [("kesh_well", "The Well of Kesh", "Oasis of Kesh",
              "The well is deeper than the floor is thick. Drop a stone and you never hear it land.\n\nMarek says the water tastes of iron, then thorn, then lake, depending on the day. Every floor below drinks from the same place."),
             ("buried_bazaar", "The Bazaar Ledger", "The Buried Bazaar",
              "A stone ledger by a buried doorway: LUMEN FORGE · BIOME 5 · CITY GENERATOR (UNFINISHED).\n\nBeneath it the stalls are carved, the goods are carved, even the shoppers are carved. None of them have faces yet."),
             ("fifth_gate_sand", "The Buried Seal", "The Sunspire Dune",
              "Sand drifts over the Fifth Gate's seal as fast as it can be cleared. Carved in the arch: THE WARDEN OF SUN SLEEPS UNTIL THE CARAVAN COMES HOME.\n\nThere are no caravans on this floor. There never have been."),
             ("vault_inscription", "The Last Inscription", "The Sunken Vault",
              "Carved above the vault's inner door, in the builders' plain letters: LUMEN FORGE · BUILD 5 · CONTENT ENDS HERE.\n\nThe last three words have been chiselled away. Beneath them, scratched by a hundred different hands: KEEP CLIMBING.")],
    "story": story_set(5, "floor_005", "The Sunken Dunes", "fifth_gate", "The Fifth Gate", "sunken_vault", "sun_warden", "Ankharet",
                       "Warden of the Fifth Gate", {
        "arrival": "say The Waystone lets go, and heat hits you like an open oven door.\nsay Dunes roll away to the edge of the floor, and rooftops poke out of the sand. To the north, one dune stands higher than all the rest.",
        "arrival_guide": "say Marek: Drink before you're thirsty, climber. Out here, thirsty is already too late.",
        "gate_wakes": "say On the Sunspire Dune, the wind changes direction and the drift over the Fifth Gate pours away like water.\nsay The seal underneath is gold, and warm, and open.",
        "gate_wakes_guide": "say Marek: The caravan's home. Told you the old words were instructions.",
        "boss_a": "say The vault under the sand is full of light that comes from nowhere. Gold glitters on every wall.",
        "boss_b": "say Ankharet stands up from the treasure where he has been sitting for a very long time. He has been counting it.",
        "open": "say At the Oasis of Kesh, the well overflows for the first time anyone can remember.\nsay Overhead, the underside of the sixth floor glitters with frost.",
        "open_title": "FLOOR 6 UNLOCKED | The climb goes on",
        "open_guide": "say Marek: Back to the Waystone, climber. Floor Six looks cold. Take a cloak."}),
    "quests": quests("dunes", "marek", "Marek Sallow", "zara", "Zara Quell", ("sandscour_thrall", "Sandscour Thrall"),
                     ("dune_sentinel", "Dune Sentinel"), ("sun_glass", "Sun Glass"), "The Buried Bazaar", "Kesh Sinkhole",
                     "The Sunspire Dune", "fifth_gate", "The Sunken Vault", "sun_warden", "Ankharet, Warden of the Fifth Gate",
                     (16, 16, 17, 17), (950, 2000, 1300, 3200), (260, 560, 420, 1200), {
        "welcome_title": "Heat Shimmer",
        "welcome_desc": "Marek, the caravan master, met you at the Kesh Waystone. Meet Zara, the glass trader, then look at the Buried Bazaar for yourself.",
        "welcome": [("superior_healing_draught", 3)],
        "hunt_title": "Glass from the Sand",
        "hunt_desc": "Sandscour Thralls and Dune Sentinels prowl the Buried Bazaar, and Zara needs Sun Glass for her furnaces. Break them and bring back the glass.",
        "hunt": [("glasswind_scimitar", 1)],
        "survey_title": "The Fifth Gate",
        "survey_desc": "Marek wants the floor charted before any caravan sets out: find Kesh Sinkhole to the west, then climb to the top of the Sunspire Dune and the Fifth Gate.",
        "survey": [("sandveil_mantle", 1)],
        "warden_title": "The Sunken Vault",
        "warden_desc": "The Fifth Gate is open. Beneath it lies the Sunken Vault and the warden who counts its treasure. Go through and end it.",
        "warden": [("sigil_of_the_fifth_gate", 1)]}, ""),
}
F5["npcs"][0]["dialogue"] = guide_dialogue("dunes", "Marek", "fifth_gate", {
    "idle": "Marek: Water's cold, shade's free. Sit a while.",
    "welcome_offer": "Marek: Ilse said a climber was coming up through the lakes. Marek Sallow. I run caravans. Well. I will, when there's somewhere to run them to.\nMarek: This is the Sunken Dunes, $name. Sand, sun and a whole city underneath.\nMarek: Meet Zara, the glass trader, at the bazaar. Then go and look at the Buried Bazaar to the east. The real one, under the sand.",
    "welcome_waiting": "Marek: Zara's at the bazaar, the Buried Bazaar's east. Come back when you've seen both.",
    "welcome_turn_in_a": "Marek: Rooftops sticking out of the sand like gravestones. And the dead walking on them.",
    "welcome_turn_in_b": "Marek: Take these draughts. Zara will want help. She always wants something.",
    "survey_offer": "Marek: I need this floor charted before any caravan moves.\nMarek: West there's a sinkhole where the sand drained into the city. Kesh Sinkhole. Find it. Then climb the Sunspire Dune to the north. There's a gate up there, buried.",
    "survey_waiting": "Marek: The sinkhole west, then the Sunspire Dune north. Look at the gate and come back.",
    "survey_turn_in_a": "Marek: Until the caravan comes home, it says? Then it's an instruction, not a riddle.",
    "survey_turn_in_b": "Marek: Every caravan master carries a homecoming horn. Mine's never been blown. Cover your ears.",
    "warden_offer": "Marek: Whatever's under that gate has been counting gold since before the sand. Go down there and stop the counting.",
    "warden_waiting": "Marek: The Fifth Gate's open. Down into the vault. Bring back a story, at least.",
    "warden_turn_in_a": "Marek: You're back. The well came up to the brim when he fell. Never seen that.",
    "warden_turn_in_b": "Marek: Take the sigil. Above us there's frost on the underside of the sky. Floor Six.",
    "after_warden": "Marek: Floor Six is open above the Sunspire. The Waystone will take you when you're ready.",
    "place": "Marek: The Spire's fifth floor. A city under the sand. The Buried Bazaar east, Kesh Sinkhole west, the Sunspire Dune north.\nMarek: Rest at the Waystone and it will carry you back down whenever you need."})
F5["npcs"][1]["dialogue"] = merchant_dialogue("dunes", "zara", {
    "idle": "Zara: Glass for sale, glass for trade. Shade's extra.",
    "first_meet": "Zara: Marek's newest find. Zara Quell. I trade glass and blades and anything that survives the sun.\nZara: Browse all you like. Touching is free, mostly.",
    "hunt_offer": "Zara: The Buried Bazaar's full of Sun Glass, and full of the dead that guard it.\nZara: Break six Sandscour Thralls and two Dune Sentinels, and bring me four pieces of Sun Glass. I'll pay in steel.",
    "hunt_waiting": "Zara: Six Thralls, two Sentinels, four pieces of glass. The bazaar's east.",
    "hunt_turn_in_a": "Zara: Oh, that's good glass. Clear all the way through.",
    "hunt_turn_in_b": "Zara: That scimitar's folded with sun glass. Marek was asking for you, too."})

if __name__ == "__main__":
    # All floors from 3 up are written by make_floors.py (which imports the three above).
    import make_floors
    make_floors.main()
