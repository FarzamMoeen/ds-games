#!/usr/bin/env python3
"""Every generated floor, from Floor 3 up (Milestones 11 and 14).

Floors 3-5 are hand-written descriptions (make_floors_3_5.py). From Floor 6 up, each floor is a
THEME below: its look, props, camp, people, enemies, boss, places and writing. `themed(n, theme)`
turns a theme into a full floorgen description, with every number (levels, health, damage, XP,
gold, gear) taken from the floor's number, so the climb gets steadily harder all the way to
Floor 100. Landmark floors (10, 20, ...) get a stronger boss.

The last floor built (LAST) is where the content currently ends: its boss opens no new floor, and
its ending says so. Raise LAST as themes are added.

Also writes tests/floor_manifest.json (the ids the floor tests need for each floor).

Run: python3 tools/make_floors.py
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from floorgen import ROOT, build_floor  # noqa: E402
from themes_21_50 import themes as themes_21_50  # noqa: E402
from themes_51_90 import themes as themes_51_90  # noqa: E402
from themes_91_100 import themes as themes_91_100  # noqa: E402
from make_floors_3_5 import (F3, F4, F5, ARENA_TIPS, LORE_SPOTS, eq, guide_dialogue, material,  # noqa: E402
                             merchant_dialogue, npcs, quests, spawners, story_set)

LAST = 100
LANDMARKS = {10: 1.6, 20: 1.35, 25: 1.7, 30: 1.3, 40: 1.45, 50: 1.8, 60: 1.5, 66: 1.3, 70: 1.4, 75: 1.7, 80: 1.6, 88: 1.2, 90: 1.6,
             99: 1.6, 100: 2.2}
_ONES = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve",
         "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
_ORD = {"One": "First", "Two": "Second", "Three": "Third", "Five": "Fifth", "Eight": "Eighth", "Nine": "Ninth", "Twelve": "Twelfth"}


def word(n):
    """3 -> "Three", 42 -> "Forty-Two", 100 -> "One Hundred"."""
    if n == 100:
        return "One Hundred"
    if n < 20:
        return _ONES[n]
    return _TENS[n // 10] + ("-" + _ONES[n % 10] if n % 10 else "")


def ordinal(n):
    """3 -> "Third", 42 -> "Forty-Second", 20 -> "Twentieth"."""
    w = word(n)
    head, _, last = w.rpartition("-")
    if last in _ORD:
        last = _ORD[last]
    elif last.endswith("y"):
        last = last[:-1] + "ieth"
    elif last == "Hundred":
        last = "Hundredth"
    else:
        last += "th"
    return (head + "-" if head else "") + last


WORDS = [word(i) for i in range(101)]
ORDINALS = [""] + [ordinal(i) for i in range(1, 101)]
assert ORDINALS[20] == "Twentieth" and ORDINALS[21] == "Twenty-First" and ORDINALS[42] == "Forty-Second" and ORDINALS[100] == "One Hundredth"


def snake(name):
    out = "".join(c.lower() if c.isalnum() else "_" for c in name.replace("'", ""))
    while "__" in out:
        out = out.replace("__", "_")
    return out.strip("_")


# --- Scaling -----------------------------------------------------------------------------------

def level_f(n):
    """The floor's level before rounding (Floor 5 is 16; Floor 100 about 98). Stats grow from it,
    so every floor is a little harder than the one below even when the rounded levels match."""
    return 16 + (n - 5) * 0.865


def level(n):
    """Recommended level for floor n, as shown."""
    return round(level_f(n))


def grow(base, at, ref, power):
    return base * (at / ref) ** power


# --- Looks, props and camps --------------------------------------------------------------------

def palette(sky_top, horizon, ground, dirt, rock, fog, flower_a, flower_b, sun=(1.0, 0.96, 0.88), **kw):
    grass = ground
    def shade(c, k):
        return tuple(round(max(0.0, min(1.0, v * k)), 3) for v in c)

    def mixc(a, b, t):
        return tuple(round(a[i] * (1 - t) + b[i] * t, 3) for i in range(3))
    look = {"sky_top": sky_top, "sky_horizon": horizon, "ground_bottom": mixc(horizon, sky_top, 0.35), "fog": fog,
            "grass_light": grass, "grass_dark": shade(grass, 0.62), "grass_warm": mixc(grass, (0.85, 0.75, 0.45), 0.3),
            "dirt": dirt, "rock_light": rock, "rock_dark": shade(rock, 0.55), "flower_a": flower_a, "flower_b": flower_b,
            "blade_root": shade(grass, 0.45), "blade_tip": shade(grass, 1.12), "sun": sun}
    look.update(kw)
    return look


PROP = {
    "tall": "radius = 185.0\ncluster_threshold = {c}\nsize_range = Vector2(6, 9)\ncollider_radius = 0.5\nmin_up = 0.75",
    "single": "radius = 185.0\nsize_range = Vector2(5, 10)\ncollider_radius = 0.045",
    "boulder": "radius = 188.0\nsize_range = Vector2({a}, {b})\nsize_by_height = false\nsink = 0.2\nmax_tilt_deg = 14.0\ncollider_radius = 0.35\nmin_up = 0.45",
    "scree": "radius = 188.0\nsize_range = Vector2(0.7, 2.2)\nsize_by_height = false\nsink = 0.15\nmax_tilt_deg = 16.0\nalign_to_ground = true\ncollider_radius = 0.35\nmin_up = 0.5\nvisibility_range = 160.0",
    "site": "center = Vector2(105, -30)\nradius = 30.0\ninner_radius = 9.0\navoid_paths = false\nsize_range = Vector2(1.2, 3.5)\nsize_by_height = false\nsink = 0.1\nmax_tilt_deg = 25.0\ncollider_radius = 0.35\nmin_up = 0.4",
}


def props(kind):
    t = lambda nm, m, cnt, c=0.4: (nm, m, cnt, PROP["tall"].format(c=c))  # noqa: E731
    s = lambda nm, m, cnt: (nm, m, cnt, PROP["single"])  # noqa: E731
    b = lambda nm, m, cnt, a, z: (nm, m, cnt, PROP["boulder"].format(a=a, b=z))  # noqa: E731
    r = lambda nm, m, cnt: (nm, m, cnt, PROP["scree"])  # noqa: E731
    site = lambda m, cnt: ("SiteRubble", m, cnt, PROP["site"])  # noqa: E731
    return {
        "forest": [t("Forest", "trees_B_large", 70, 0.35), t("Groves", "trees_A_large", 40), s("Trees", "tree_single_A", 50),
                   b("Boulders", "rock_single_D", 40, 2, 6), r("Stones", "rock_single_C", 80)],
        "pine": [t("Pines", "trees_A_medium", 70, 0.45), s("LonePines", "tree_single_B", 45), b("Crags", "rock_single_E", 55, 3, 8),
                 r("Scree", "rock_single_C", 110), site("rock_single_A", 30)],
        "snow": [s("Firs", "tree_single_B", 55), t("Copses", "trees_A_medium", 30, 0.5), b("Crags", "rock_single_E", 70, 3, 9),
                 r("Scree", "rock_single_B", 100), site("rock_single_A", 30)],
        "volcanic": [b("Spires", "rock_single_E", 90, 3, 10), b("Blocks", "rock_single_D", 70, 2, 5), b("Shards", "rock_single_A", 60, 1, 3),
                     r("Cinders", "rock_single_C", 110)],
        "plains": [s("Oaks", "tree_single_A", 45), t("Copses", "trees_A_medium", 25, 0.55), b("Stones", "rock_single_B", 50, 1, 3),
                   r("Pebbles", "rock_single_C", 60)],
        "jungle": [t("Canopy", "trees_B_large", 100, 0.3), t("Undergrowth", "trees_A_large", 60, 0.35), s("Trunks", "tree_single_A", 70),
                   b("Mossrocks", "rock_single_D", 30, 2, 5)],
        "crystal": [b("Pillars", "rock_single_E", 100, 3, 11), b("Facets", "rock_single_D", 80, 2, 6), b("Shards", "rock_single_B", 80, 1, 3),
                    site("rock_single_A", 40)],
        "coast": [s("Pines", "tree_single_A", 30), b("SeaStacks", "rock_single_E", 60, 4, 10), b("Rocks", "rock_single_A", 80, 1, 4),
                  r("Shingle", "rock_single_B", 80)],
        "flats": [b("Stones", "rock_single_B", 40, 1, 4), r("Grit", "rock_single_C", 60), site("rock_single_A", 20)],
    }[kind]


BUILDINGS = {
    "hold": [("Hall", "building_blacksmith_blue"), ("Lodge", "building_home_A_blue"), ("Bunkhouse", "building_home_B_blue"),
             ("Watchtower", "building_tower_A_blue")],
    "town": [("Market", "building_market_blue"), ("Tavern", "building_tavern_blue"), ("Chapel", "building_church_blue"),
             ("House", "building_home_A_blue")],
    "fort": [("Forge", "building_blacksmith_blue"), ("TowerWest", "building_tower_B_blue"), ("Barracks", "building_home_B_blue"),
             ("TowerEast", "building_tower_B_blue")],
    "village": [("Inn", "building_tavern_blue"), ("Cottage", "building_home_A_blue"), ("Mill", "building_windmill_blue"),
                ("Barn", "building_home_B_blue")],
    "harbor": [("Market", "building_market_blue"), ("Tavern", "building_tavern_blue"), ("Boathouse", "building_home_B_blue"),
               ("Lighthouse", "building_tower_A_blue")],
}
SPOTS = [(17, 22, -70), (-16, 18, 60), (-18, 44, 120), (14, 46, 200)]


def camp(kind, name, desc, waystone):
    b = [(nm, model, x, z, yaw, 9.0) for (nm, model), (x, z, yaw) in zip(BUILDINGS[kind], SPOTS)]
    b.append(("Well", "building_well_blue", 7, 40, 0, 6.0))
    b += [("FenceA", "fence_wood_straight", -6, 54, 0, 4.0), ("FenceB", "fence_wood_straight", 6, 54, 0, 4.0)]
    return {"name": name, "desc": desc, "waystone": waystone, "buildings": b}


# --- The themes (Floors 6-20, from the story bible) ----------------------------------------------
# Each: key, name, subtitle, music, look, props, weather, camp, people, enemies, boss, places, gear
# names and writing. Text placeholders: {G} guide's first name, {M} merchant's first name.

def T(**kw):
    return kw


THEMES = {
    6: T(key="frosthold", name="Frosthold", subtitle="A fortress town at the edge of the endless winter", music="frost",
         footsteps="stone", seed=106, hills=26.0, props="snow", camp_kind="fort", weather={"clear": 2, "cloudy": 3, "snow": 5, "mist": 1},
         look=palette((0.32, 0.45, 0.7), (0.85, 0.89, 0.95), (0.86, 0.9, 0.95), (0.6, 0.62, 0.68), (0.66, 0.7, 0.78),
                      (0.85, 0.9, 0.97), (0.8, 0.9, 1.0), (0.65, 0.75, 0.95), sun=(0.95, 0.97, 1.0), grass=False, rock_slope=0.42,
                      fog_density=0.002, vfog=0.008, saturation=0.9, ambient=1.0),
         camp_name="Frostgate Hold", camp_desc="Walls of packed ice and a fire that never goes out", waystone="Frostgate Waystone",
         guide=("brann", "Brann Icewright", "Captain of the Hold", "barbarian"), merchant=("yeva", "Yeva Coldmarch", "Furrier and Smith", "rogue_hooded"),
         thrall=("rimebound_thrall", "Rimebound Thrall", (0.78, 0.88, 1.0)), sentinel=("glacier_sentinel", "Glacier Sentinel", (0.7, 0.82, 0.98)),
         mat=("frost_shard", "Frost Shard", "A sliver of blue ice that never melts, cut from a Glacier Sentinel's ribs.", (0.6, 0.85, 1.0)),
         boss=("frost_warden", "Isolde", "Warden of the Sixth Gate", (0.75, 0.88, 1.0), "axe", True,
               ["Hoarfrost", "Whiteout", "Absolute Zero"]),
         site_a=("The Shattered Bastion", "A frozen fort, split by the cold"), site_b=("Rimewater", "A lake frozen to the bottom"),
         pass_name="The Icewall Stair", ridge=("The Frozen Crown", "The Sixth Gate stands in a crown of ice"),
         arena=("glacier_hall", "The Glacier Hall", "A hall carved inside a glacier", (0.03, 0.05, 0.09), (0.5, 0.6, 0.75), (0.08, 0.12, 0.2), (0.6, 0.8, 1.0)),
         gear=("Rimesteel Sword", "Avalanche Greatsword", "Icewall Shield", ("Frostfur Mantle", 4), "Isolde's Glacier Axe", ("Crown of Rime", 3)),
         hello="This is Frosthold, $name. Ice in the walls, ice in the wind, and the dead walking out of the snow.",
         place="The Spire's sixth floor. A fortress town against the winter. The Shattered Bastion east, Rimewater west, the Frozen Crown north.",
         hunt="The Rimebound Thralls came out of the Shattered Bastion when the snows began. Glacier Sentinels lead them, and they carry Frost Shards in their chests. My forge needs the shards.",
         seal="The seal is buried under ice a hand thick. No fire we have can touch it.",
         unseal="Frost Shards from Yeva's forge, thrown into the hold's great fire. Watch the ridge.",
         lore=["The Thaw Bell", "A bronze bell by the gate, rung once for every day the fire stays lit. The count is cut into the post: four hundred and twelve.\n\nBrann rings it himself every dawn. He says the day he forgets is the day the fire goes out.",
               "The Bastion's Last Order", "Frozen into the wall of the Shattered Bastion: HOLD THE GATE UNTIL THE THAW.\n\nThere has never been a thaw.",
               "The Ice Seal", "Under the ice on the Sixth Gate, letters are carved backwards, as if meant to be read from the other side: LET THE COLD KEEP WHAT IT TAKES.\n\nWhoever carved it was standing beyond the gate.",
               "The Frozen Choir", "Statues line the Glacier Hall, climbers in ice, mouths open as if singing.\n\nThe Lanternbearers have counted them. They have not found the ones they were looking for."],
         arrival=["The Waystone lets go, and the cold bites at once.", "Snow and stone and a fortress with its fire still burning. To the north, a ridge wears a crown of ice."],
         arrival_guide="Brann: Inside the walls, climber, and stay near the fire. The cold kills slower than the dead, but it's patient.",
         gate_wakes="Up on the Frozen Crown, the ice on the Sixth Gate cracks from top to bottom and falls away.", boss_a="The Glacier Hall is silent, blue and very cold.",
         boss_b="Isolde rises from her throne of ice, and frost spreads across the floor towards you.",
         open_line="In Frostgate Hold, the great fire flares up white for a heartbeat.", next_hint="Floor Seven is waiting above the Crown. It looks warm. Too warm."),
    7: T(key="emberdeep", name="Emberdeep", subtitle="Mines that dug too deep and found the fire", music="ember",
         footsteps="stone", seed=107, hills=34.0, props="volcanic", camp_kind="fort", weather={"clear": 3, "cloudy": 4, "mist": 2},
         look=palette((0.32, 0.18, 0.16), (0.82, 0.5, 0.32), (0.32, 0.26, 0.24), (0.3, 0.22, 0.2), (0.36, 0.3, 0.3),
                      (0.6, 0.35, 0.25), (1.0, 0.45, 0.15), (1.0, 0.7, 0.3), sun=(1.0, 0.7, 0.5), grass=False, rock_slope=0.25,
                      fog_density=0.0025, vfog=0.01, saturation=1.1, ambient=0.8),
         camp_name="Cinderwatch", camp_desc="A mining camp on the last cool rock", waystone="Cinderwatch Waystone",
         guide=("dagny", "Dagny Ashfall", "Overseer of the Deep", "barbarian"), merchant=("pip", "Pip Tallow", "Lampwright", "mage"),
         thrall=("cinder_thrall", "Cinder Thrall", (1.0, 0.6, 0.4)), sentinel=("magma_sentinel", "Magma Sentinel", (0.95, 0.45, 0.3)),
         mat=("ember_ore", "Ember Ore", "Ore that glows from inside. Pip uses it to light lamps that never go out.", (1.0, 0.45, 0.2)),
         boss=("ember_warden", "Gorrak", "Warden of the Seventh Gate", (1.0, 0.55, 0.35), "axe", True,
               ["Banked Coals", "The Bellows", "Molten Heart"]),
         site_a=("The Slag Galleries", "Old mine workings, flooded with cooling slag"), site_b=("The Glowpit", "A pit where the rock still runs like water"),
         pass_name="The Furnace Road", ridge=("The Smoking Crown", "The Seventh Gate stands in a ring of vents"),
         arena=("magma_forge", "The Molten Forge", "A forge built around a river of fire", (0.08, 0.02, 0.01), (0.7, 0.4, 0.3), (0.25, 0.08, 0.03), (1.0, 0.45, 0.15)),
         gear=("Slagforged Blade", "Furnace Cleaver", "Kiln Shield", ("Ashguard Helm", 3), "Gorrak's Magma Maul", ("Heart of the Furnace", 2)),
         hello="This is Emberdeep, $name. The miners dug for iron and found fire instead. The fire won.",
         place="The Spire's seventh floor. Mines, vents and slag. The Slag Galleries east, the Glowpit west, the Smoking Crown north.",
         hunt="Cinder Thralls walk the Slag Galleries, and Magma Sentinels with them. Their chests hold Ember Ore, and my lamps keep this camp alive in the dark.",
         seal="The seal is choked with cooled slag, hard as iron.", unseal="Ember Ore poured hot into the seal's cracks. Slag melts if you feed it fire.",
         lore=["The Miner's Roll", "A roll of names nailed by the lift, each with a mark: a pick for those still digging, a flame for those the deep took.\n\nThe flames outnumber the picks.",
               "The Galleries' Warning", "Painted on the gallery wall in red: DO NOT DIG DOWN.\n\nBelow it, in another hand: WE KNOW.",
               "The Slag Seal", "Around the Seventh Gate's arch: THE WARDEN OF FIRE SLEEPS WHERE THE MINERS STOPPED DIGGING.\n\nThe miners never stopped. That is the trouble.",
               "The Bellows Ledger", "A forge ledger, every page the same entry: FED THE FIRE.\n\nIt is signed by Gorrak, every day for a hundred years."],
         arrival=["The Waystone lets go, and the air smells of smoke.", "Black rock, red light and a camp built on the last cool ground. To the north, vents smoke on a ridge."],
         arrival_guide="Dagny: Mind your boots, climber. If the ground glows, don't stand on it.",
         gate_wakes="On the Smoking Crown, the slag in the Seventh Gate's seal runs like wax and drains away.", boss_a="The Molten Forge roars, and a river of fire runs through its heart.",
         boss_b="Gorrak climbs out of the fire, his armour still glowing, a maul over his shoulder.",
         open_line="Across Emberdeep, every vent breathes out at once, and then the floor is quiet.", next_hint="Floor Eight is open above the Crown. They say it has a king. Or had one."),
    8: T(key="aldmere", name="The Kingdom of Aldmere", subtitle="A kingdom that waits for a king who never comes back", music="kingdom",
         footsteps="grass", seed=108, hills=22.0, props="plains", camp_kind="town", weather={"clear": 5, "cloudy": 3, "rain": 2},
         look=palette((0.26, 0.45, 0.8), (0.78, 0.84, 0.92), (0.5, 0.68, 0.36), (0.55, 0.46, 0.36), (0.66, 0.64, 0.6),
                      (0.78, 0.84, 0.92), (0.95, 0.85, 0.4), (0.85, 0.4, 0.45), saturation=1.05),
         camp_name="Aldmere Market", camp_desc="The kingdom's last market town", waystone="Aldmere Waystone",
         guide=("rowan", "Sir Rowan Vale", "Knight of the Empty Throne", "barbarian"), merchant=("hester", "Hester Quill", "Royal Provisioner", "mage"),
         thrall=("royal_thrall", "Fallen Footman", (0.85, 0.82, 0.7)), sentinel=("crown_sentinel", "Crown Sentinel", (0.95, 0.82, 0.5)),
         mat=("royal_seal", "Royal Seal", "A wax seal pressed with Aldmere's crown. The dead soldiers still carry their orders.", (0.85, 0.25, 0.25)),
         boss=("crown_warden", "King Aldric", "Warden of the Eighth Gate", (1.0, 0.85, 0.55), "blade", True,
               ["The King Returns", "Royal Decree", "The Last Crown"]),
         site_a=("The King's Road", "A royal road lined with fallen banners"), site_b=("Aldmere Abbey", "An abbey by a quiet mere"),
         pass_name="The Processional", ridge=("The Throne Hill", "The Eighth Gate stands where the castle was"),
         arena=("throne_room", "The Empty Throne Room", "A throne room with one guest left", (0.05, 0.04, 0.03), (0.6, 0.52, 0.42), (0.12, 0.09, 0.06), (1.0, 0.85, 0.55)),
         gear=("Knight's Longsword", "Royal Zweihander", "Heraldic Shield", ("Crowned Helm", 3), "Aldric's Coronation Blade", ("Aegis of Aldmere", 2)),
         hello="This is Aldmere, $name. A kingdom with a market, an abbey, an army of the dead and a throne nobody sits on.",
         place="The Spire's eighth floor. A kingdom without a king. The King's Road east, the abbey west, the Throne Hill north.",
         hunt="The king's soldiers still march the King's Road, dead or not. Bring me the royal seals they carry: they are worth more than gold here.",
         seal="The seal is a king's seal, and only a king's word opens it.", unseal="A hundred royal seals melted into one. If the king won't speak, his orders will.",
         lore=["The Market Charter", "A charter nailed to the market cross: BY ORDER OF KING ALDRIC, THE MARKET SHALL NEVER CLOSE.\n\nIt never has.",
               "The Fallen Banner", "A banner still flies on the King's Road, faded to grey.\n\nSomeone has stitched new words under the crown: COME HOME.",
               "The King's Seal", "Carved on the Eighth Gate: THE WARDEN OF THE CROWN SLEEPS UNTIL HIS ORDERS ARE ANSWERED.\n\nNobody knows what the orders were. The soldiers on the road are still carrying them.",
               "The Coronation Roll", "A roll of every king of Aldmere, one name long.\n\nThe line for the next king is blank, and has been signed over and over by different hands, then scratched out."],
         arrival=["The Waystone lets go, and you hear a market bell.", "Green fields, a royal road and a town that still trades. To the north, a hill where a castle used to be."],
         arrival_guide="Rowan: Welcome to Aldmere, climber. Bow to the throne if you like. Nobody's on it.",
         gate_wakes="On Throne Hill, the king's seal on the Eighth Gate cracks, and the gate swings open with a fanfare from nowhere.", boss_a="The Empty Throne Room is lit by a thousand candles that never burn down.",
         boss_b="King Aldric rises from his throne and draws his sword. He is still waiting for an answer.",
         open_line="In Aldmere Market, the bell rings, and for once nobody is selling anything.", next_hint="Floor Nine is open above the hill. It's dark up there, they say. Always dusk."),
    9: T(key="gloamwood", name="Gloamwood", subtitle="A forest caught in the hour after sunset", music="gloam",
         footsteps="grass", seed=109, hills=28.0, props="forest", camp_kind="village", weather={"clear": 1, "cloudy": 3, "mist": 6, "rain": 1},
         look=palette((0.16, 0.12, 0.3), (0.5, 0.36, 0.52), (0.26, 0.34, 0.3), (0.3, 0.25, 0.24), (0.38, 0.38, 0.44),
                      (0.42, 0.34, 0.5), (0.7, 0.5, 0.95), (0.5, 0.9, 0.75), sun=(0.85, 0.7, 0.95), sun_energy=0.85,
                      fog_density=0.003, vfog=0.012, saturation=1.05, ambient=0.75, tufts=700),
         camp_name="Duskhallow", camp_desc="A village of lanterns in the gloom", waystone="Duskhallow Waystone",
         guide=("nell", "Nell Lanternwise", "Lamplighter", "rogue"), merchant=("corvin", "Corvin Ashwick", "Candlemaker", "mage_staff"),
         thrall=("gloom_thrall", "Gloom Thrall", (0.6, 0.55, 0.85)), sentinel=("shade_sentinel", "Shade Sentinel", (0.5, 0.45, 0.75)),
         mat=("shade_wick", "Shade Wick", "A wick that burns with a cold violet flame. Corvin makes candles that light the gloom.", (0.7, 0.5, 1.0)),
         boss=("gloam_warden", "Morwen", "Warden of the Ninth Gate", (0.65, 0.55, 0.95), "blade", False,
               ["Dusk", "Moonless", "The Long Night"]),
         site_a=("The Hollow Grove", "A grove where the lanterns went out"), site_b=("Murkwater", "A black pool that reflects no light"),
         pass_name="The Lantern Path", ridge=("The Twilight Crown", "The Ninth Gate stands where the sun last set"),
         arena=("night_hall", "The Hall of Night", "A hall where it is always midnight", (0.02, 0.01, 0.05), (0.4, 0.35, 0.6), (0.06, 0.04, 0.12), (0.7, 0.5, 1.0)),
         gear=("Duskblade", "Nightfall Greatsword", "Lantern Shield", ("Gloamweave Cloak", 4), "Morwen's Moonblade", ("Veil of Dusk", 3)),
         hello="This is Gloamwood, $name. The sun set here once and never came back up. We keep the lanterns lit.",
         place="The Spire's ninth floor. A forest at dusk forever. The Hollow Grove east, Murkwater west, the Twilight Crown north.",
         hunt="Gloom Thralls put out lanterns, and Shade Sentinels follow them. Their wicks burn cold, and my candles need them.",
         seal="The seal is wrapped in shadow. You can't see it, only feel it.", unseal="A Shade Wick candle, lit on the ridge. Shadows can't stand their own light."),
    10: T(key="bastion", name="The Bastion of the First Ten", subtitle="The fortress raised by the first ten climbers to reach it", music="bastion",
          footsteps="stone", seed=110, hills=24.0, props="pine", camp_kind="fort", weather={"clear": 4, "cloudy": 3, "rain": 1, "mist": 1},
          look=palette((0.3, 0.38, 0.66), (0.86, 0.8, 0.72), (0.52, 0.6, 0.42), (0.52, 0.45, 0.38), (0.7, 0.68, 0.62),
                       (0.86, 0.82, 0.76), (1.0, 0.85, 0.5), (0.9, 0.9, 1.0), sun=(1.0, 0.92, 0.78), sun_energy=1.3),
          camp_name="The Tenth Hold", camp_desc="A fortress town built by climbers, for climbers", waystone="Bastion Waystone",
          guide=("mira", "Mira Solenne", "Waystone Keeper", "mage_staff"), merchant=("osric", "Osric Tenmark", "Quartermaster of the Bastion", "barbarian"),
          thrall=("oathless_thrall", "Oathless Thrall", (0.9, 0.85, 0.75)), sentinel=("bastion_sentinel", "Bastion Sentinel", (0.95, 0.9, 0.8)),
          mat=("oath_token", "Oath Token", "A bronze token stamped with a 10. The first ten gave them to everyone who reached the Bastion.", (0.95, 0.75, 0.4)),
          boss=("tenth_warden", "Aurek", "Last of the First Ten", (0.95, 0.9, 0.7), "blade", True,
                ["The Oath Remembered", "The Oath Broken", "The Last of Ten"]),
          site_a=("The Ten Towers", "Ten towers, one for each founder; nine are dark"), site_b=("The Oathstone", "A stone where the first ten swore to keep climbing"),
          pass_name="The Founders' Road", ridge=("The Bastion Wall", "The Tenth Gate stands in the Bastion's wall"),
          arena=("hall_of_ten", "The Hall of Ten", "Where the first ten swore their oath, and one of them stayed", (0.05, 0.04, 0.03), (0.7, 0.64, 0.55), (0.1, 0.08, 0.05), (1.0, 0.85, 0.5)),
          gear=("Oathkeeper Sword", "Bastion Greatblade", "Tenfold Shield", ("Founder's Helm", 3), "Aurek's Oathblade", ("Shield of the First Ten", 2)),
          hello="This is the Bastion, $name. Ten climbers built it when this was the top of the world. Now it's a halfway house.",
          place="The Spire's tenth floor. The Bastion of the First Ten. The Ten Towers east, the Oathstone west, the Bastion Wall north.",
          hunt="Climbers who broke the oath walk the Ten Towers now, empty-eyed. They still carry their Oath Tokens. Bring them back.",
          seal="The seal on the Tenth Gate answers to the oath, not to keys.", unseal="Every Oath Token returned to the Oathstone. The oath kept, the gate keeps its word."),
    11: T(key="saltcliff", name="The Saltcliff Coast", subtitle="Cliffs, wrecks and pirates who never made it home", music="coast",
          footsteps="stone", seed=111, hills=30.0, props="coast", camp_kind="harbor", weather={"clear": 3, "cloudy": 3, "rain": 3, "mist": 2},
          look=palette((0.25, 0.48, 0.78), (0.8, 0.88, 0.92), (0.55, 0.68, 0.44), (0.7, 0.64, 0.5), (0.72, 0.7, 0.66),
                       (0.8, 0.86, 0.9), (1.0, 0.95, 0.8), (0.6, 0.75, 0.95)),
          camp_name="Gullhaven", camp_desc="A harbour of salvaged ships", waystone="Gullhaven Waystone",
          guide=("marlow", "Marlow Teague", "Harbourmaster", "barbarian"), merchant=("fenna", "Fenna Brine", "Salvager", "rogue_hooded"),
          thrall=("drowned_corsair", "Drowned Corsair", (0.6, 0.78, 0.75)), sentinel=("reef_sentinel", "Reef Sentinel", (0.5, 0.72, 0.7)),
          mat=("sea_pearl", "Black Pearl", "A pearl from a drowned corsair's purse. Fenna trades them by the handful.", (0.4, 0.42, 0.55)),
          boss=("tide_warden", "Captain Varga", "Warden of the Eleventh Gate", (0.55, 0.78, 0.8), "blade", True,
                ["Fair Winds", "Storm Tide", "Down With the Ship"]),
          site_a=("The Wreck Shoals", "Ships broken on the rocks, crews still aboard"), site_b=("Smugglers' Cove", "A cove with a cave and a secret"),
          pass_name="The Cliff Stair", ridge=("The Lighthouse Head", "The Eleventh Gate stands by a dead lighthouse"),
          arena=("drowned_hold", "The Drowned Hold", "The hold of a ship that sank on dry land", (0.02, 0.05, 0.06), (0.45, 0.58, 0.6), (0.05, 0.12, 0.14), (0.5, 0.9, 0.9)),
          gear=("Corsair's Cutlass", "Anchor Breaker", "Hull-Plate Shield", ("Sailcloth Cloak", 4), "Varga's Boarding Sabre", ("Captain's Tricorn", 3)),
          hello="This is the Saltcliff Coast, $name. The sea took the ships, and the cliffs took the sailors. The pirates took the rest.",
          place="The Spire's eleventh floor. Cliffs and wrecks. The Wreck Shoals east, Smugglers' Cove west, the Lighthouse Head north.",
          hunt="Drowned Corsairs still work the Wreck Shoals, and Reef Sentinels guard them. Their purses are full of Black Pearls, and pearls buy everything here.",
          seal="The seal is crusted with salt and barnacles, like it's been under the sea for a hundred years.", unseal="Black Pearls in the lighthouse lamp. The light comes back, the sea lets go."),
    12: T(key="crystalvault", name="The Crystal Caverns", subtitle="A floor grown from living crystal", music="crystal",
          footsteps="stone", seed=112, hills=32.0, props="crystal", camp_kind="hold", weather={"clear": 5, "mist": 3, "cloudy": 1},
          look=palette((0.3, 0.25, 0.62), (0.72, 0.7, 0.92), (0.45, 0.42, 0.62), (0.42, 0.4, 0.5), (0.62, 0.6, 0.82),
                       (0.66, 0.62, 0.9), (0.7, 0.95, 1.0), (1.0, 0.6, 0.95), sun=(0.9, 0.92, 1.0), grass=False, rock_slope=0.25,
                       fog_density=0.0022, vfog=0.01, saturation=1.15),
          camp_name="Prismhold", camp_desc="A mining camp of crystal cutters", waystone="Prismhold Waystone",
          guide=("sela", "Sela Facet", "Crystal Reader", "mage"), merchant=("jory", "Jory Glint", "Gemcutter", "rogue"),
          thrall=("crystal_thrall", "Shardbound Thrall", (0.8, 0.75, 1.0)), sentinel=("prism_sentinel", "Prism Sentinel", (0.7, 0.9, 1.0)),
          mat=("prism_shard", "Prism Shard", "A shard that splits light into colours. Jory cuts them into lenses.", (0.85, 0.7, 1.0)),
          boss=("prism_warden", "Quillon", "Warden of the Twelfth Gate", (0.8, 0.85, 1.0), "blade", True,
                ["Refraction", "Fracture", "Shatterpoint"]),
          site_a=("The Singing Galleries", "Caves where the crystals hum"), site_b=("The Geode", "A crater lined with crystal"),
          pass_name="The Prism Stair", ridge=("The Shining Crown", "The Twelfth Gate stands in a ring of crystal"),
          arena=("crystal_heart", "The Crystal Heart", "The heart of the floor, still growing", (0.04, 0.03, 0.08), (0.6, 0.55, 0.85), (0.1, 0.08, 0.2), (0.75, 0.7, 1.0)),
          gear=("Faceted Blade", "Geode Greatsword", "Prism Shield", ("Crystal Circlet", 3), "Quillon's Shard Edge", ("Heart Crystal Aegis", 2)),
          hello="This is the Crystal Caverns, $name. The floor grows. Slowly, but it grows. And so do the things inside it.",
          place="The Spire's twelfth floor. Crystal everywhere. The Singing Galleries east, the Geode west, the Shining Crown north.",
          hunt="Shardbound Thralls are made of the crystal they mined. Prism Sentinels guard the galleries. Bring me Prism Shards and I'll pay well.",
          seal="The seal is sealed inside a crystal that grew over it.", unseal="A Prism Shard lens, focused on the seal at noon. Crystal cracks along the light."),
    13: T(key="skybridge", name="The Sky Bridges", subtitle="Islands strung together by bridges over nothing", music="kingdom",
          footsteps="stone", seed=113, hills=20.0, props="plains", camp_kind="village", weather={"clear": 6, "cloudy": 3},
          look=palette((0.22, 0.48, 0.9), (0.82, 0.9, 1.0), (0.55, 0.75, 0.45), (0.62, 0.55, 0.42), (0.75, 0.75, 0.78),
                       (0.86, 0.92, 1.0), (1.0, 1.0, 1.0), (0.95, 0.8, 0.5), sun_energy=1.35),
          camp_name="Windspan", camp_desc="A village on the windiest island", waystone="Windspan Waystone",
          guide=("aria", "Aria Gale", "Bridgewarden", "rogue"), merchant=("tobin", "Tobin Rope", "Ropemaker", "barbarian"),
          thrall=("windborn_thrall", "Windborn Thrall", (0.85, 0.92, 1.0)), sentinel=("span_sentinel", "Span Sentinel", (0.8, 0.85, 0.95)),
          mat=("sky_silk", "Sky Silk", "Thread spun from cloud. Tobin twists it into bridge rope.", (0.9, 0.95, 1.0)),
          boss=("sky_warden", "Zephyra", "Warden of the Thirteenth Gate", (0.85, 0.95, 1.0), "blade", False,
                ["Updraft", "Crosswind", "The Long Fall"]),
          site_a=("The Broken Span", "A bridge snapped in the middle"), site_b=("The Anchor Isle", "Where the bridges are tied down"),
          pass_name="The High Span", ridge=("The Windward Crown", "The Thirteenth Gate stands at the edge of the sky"),
          arena=("storm_eye", "The Eye of the Wind", "A hall in the still heart of a gale", (0.05, 0.06, 0.1), (0.7, 0.75, 0.85), (0.12, 0.15, 0.22), (0.8, 0.9, 1.0)),
          gear=("Gale Rapier", "Skyhook Greatsword", "Kite of the Winds", ("Windrunner Cape", 4), "Zephyra's Gale Edge", ("Crown of Wind", 3)),
          hello="This is the Sky Bridges, $name. Don't look down. There's nothing down there but clouds, and then the floor below.",
          place="The Spire's thirteenth floor. Islands and bridges. The Broken Span east, the Anchor Isle west, the Windward Crown north.",
          hunt="Windborn Thralls cut the bridges, and Span Sentinels stand guard while they do it. Their Sky Silk mends what they break. Bring it.",
          seal="The seal is held by the wind itself. It pushes back.", unseal="Sky Silk ropes tied across the gate. The wind can't push what's tied down."),
    14: T(key="sporewild", name="The Sporewild", subtitle="A jungle that breathes", music="gloam",
          footsteps="grass", seed=114, hills=26.0, props="jungle", camp_kind="village", weather={"clear": 2, "rain": 4, "mist": 4},
          look=palette((0.2, 0.4, 0.38), (0.6, 0.78, 0.6), (0.36, 0.6, 0.3), (0.36, 0.3, 0.22), (0.45, 0.5, 0.42),
                       (0.55, 0.75, 0.55), (0.95, 0.4, 0.7), (1.0, 0.85, 0.3), fog_density=0.0028, vfog=0.012, saturation=1.2, tufts=850),
          camp_name="Mossmere", camp_desc="A camp on stilts above the spores", waystone="Mossmere Waystone",
          guide=("tibbs", "Tibbs Mallow", "Spore Warden", "rogue_hooded"), merchant=("ula", "Ula Fen", "Herbalist", "mage"),
          thrall=("spore_thrall", "Sporebound Thrall", (0.7, 0.9, 0.55)), sentinel=("bloom_sentinel", "Bloom Sentinel", (0.9, 0.6, 0.8)),
          mat=("glowcap", "Glowcap", "A mushroom that glows faintly. Ula brews it into the best draughts on the floor.", (0.6, 1.0, 0.7)),
          boss=("spore_warden", "Mycora", "Warden of the Fourteenth Gate", (0.75, 0.95, 0.6), "axe", True,
                ["Sporefall", "Overgrowth", "The Bloom"]),
          site_a=("The Rot Gardens", "Where the fungus grows over everything"), site_b=("Glowmere", "A pool lit by mushrooms"),
          pass_name="The Root Ladder", ridge=("The Canopy Crown", "The Fourteenth Gate stands in a crown of caps"),
          arena=("spore_heart", "The Spore Heart", "A hollow inside the floor's oldest fungus", (0.03, 0.06, 0.03), (0.5, 0.65, 0.45), (0.06, 0.12, 0.05), (0.6, 1.0, 0.6)),
          gear=("Thornroot Blade", "Mycelium Greatsword", "Capshield", ("Sporeproof Hood", 3), "Mycora's Rot Cleaver", ("Bloom Aegis", 2)),
          hello="This is the Sporewild, $name. Breathe through cloth. The jungle breathes back.",
          place="The Spire's fourteenth floor. A jungle of fungus. The Rot Gardens east, Glowmere west, the Canopy Crown north.",
          hunt="Sporebound Thralls spread the rot, and Bloom Sentinels guard it. Glowcaps grow on them. Bring me some for my draughts.",
          seal="The seal is grown over with fungus as thick as bark.", unseal="Glowcap brew on the fungus. It eats the rot faster than the rot eats stone.",
          lakes=[(-112.0, 50.0, 12.0, 6.4)]),
    15: T(key="clockwork", name="The Clockwork City", subtitle="A city that still keeps time for nobody", music="ember",
          footsteps="stone", seed=115, hills=18.0, props="flats", camp_kind="town", weather={"clear": 4, "cloudy": 4, "rain": 1},
          look=palette((0.35, 0.38, 0.5), (0.8, 0.72, 0.6), (0.5, 0.48, 0.4), (0.5, 0.42, 0.34), (0.62, 0.55, 0.48),
                       (0.75, 0.68, 0.58), (0.95, 0.75, 0.35), (0.7, 0.6, 0.5), sun=(1.0, 0.88, 0.7), grass=False, saturation=0.95),
          camp_name="Cogsworth", camp_desc="A district where the clocks were stopped on purpose", waystone="Cogsworth Waystone",
          guide=("edda", "Edda Spring", "Clockkeeper", "mage_staff"), merchant=("barnaby", "Barnaby Gear", "Tinker", "barbarian"),
          thrall=("cog_thrall", "Cogbound Thrall", (0.85, 0.75, 0.55)), sentinel=("gear_sentinel", "Gearwork Sentinel", (0.8, 0.65, 0.45)),
          mat=("brass_cog", "Brass Cog", "A cog from a clockwork skeleton's chest. Barnaby can make anything run with enough of them.", (0.9, 0.7, 0.3)),
          boss=("clock_warden", "The Horologer", "Warden of the Fifteenth Gate", (0.9, 0.75, 0.5), "axe", True,
                ["Tick", "Tock", "Midnight"]),
          site_a=("The Gearworks", "Factories where the gears still turn"), site_b=("The Stopped Square", "A square where every clock shows the same minute"),
          pass_name="The Escapement", ridge=("The Clock Crown", "The Fifteenth Gate stands under a great clock face"),
          arena=("clock_tower", "The Great Clock", "Inside the clock that runs the city", (0.06, 0.04, 0.02), (0.65, 0.55, 0.42), (0.14, 0.1, 0.05), (1.0, 0.8, 0.4)),
          gear=("Springsteel Sword", "Pendulum Greatsword", "Gearplate Shield", ("Tinker's Goggles", 3), "The Horologer's Hand", ("Clockface Shield", 2)),
          hello="This is the Clockwork City, $name. Every clock runs, and every clock is wrong. That's not an accident.",
          place="The Spire's fifteenth floor. A city of gears. The Gearworks east, the Stopped Square west, the Clock Crown north.",
          hunt="The Cogbound came out of the Gearworks when the clocks started again. Gearwork Sentinels keep them wound. Bring me their Brass Cogs.",
          seal="The seal is a lock with a thousand moving parts.", unseal="Brass Cogs in the right places. Barnaby says it's simple. Barnaby lies."),
    16: T(key="sunkenchoir", name="The Sunken Cathedral", subtitle="A cathedral half under a still sea", music="coast",
          footsteps="stone", seed=116, hills=20.0, props="coast", camp_kind="town", weather={"clear": 2, "cloudy": 3, "mist": 5},
          look=palette((0.2, 0.32, 0.48), (0.62, 0.72, 0.8), (0.42, 0.56, 0.5), (0.48, 0.48, 0.46), (0.6, 0.64, 0.68),
                       (0.6, 0.7, 0.78), (0.8, 0.9, 1.0), (0.6, 0.8, 0.85), sun=(0.9, 0.95, 1.0), fog_density=0.0026, vfog=0.011, saturation=0.9),
          camp_name="Tidebell", camp_desc="A parish on the only dry steps", waystone="Tidebell Waystone",
          guide=("halden", "Brother Halden", "Verger of the Drowned", "mage_staff"), merchant=("wynn", "Wynn Saltmarsh", "Chandler", "rogue_hooded"),
          thrall=("choir_thrall", "Drowned Chorister", (0.7, 0.82, 0.9)), sentinel=("nave_sentinel", "Nave Sentinel", (0.6, 0.72, 0.85)),
          mat=("hymn_stone", "Hymn Stone", "A pebble that hums a single note. Wynn sets them in lamps to keep the tide back.", (0.7, 0.85, 1.0)),
          boss=("choir_warden", "The Cantor", "Warden of the Sixteenth Gate", (0.7, 0.85, 1.0), "blade", False,
                ["Low Tide", "The Undertow", "High Water"]),
          site_a=("The Flooded Nave", "Pews under a foot of still water"), site_b=("The Bell Pool", "A pool over a sunken bell tower"),
          pass_name="The Pilgrim Steps", ridge=("The Spire Roof", "The Sixteenth Gate stands on the cathedral roof"),
          arena=("drowned_choir", "The Drowned Choir", "A choir loft below the waterline, somehow dry", (0.02, 0.04, 0.07), (0.45, 0.55, 0.68), (0.05, 0.1, 0.16), (0.6, 0.85, 1.0)),
          gear=("Vespers Blade", "Tidebreaker Greatsword", "Reliquary Shield", ("Chorister's Cowl", 3), "The Cantor's Baton-Blade", ("Bell of the Deep", 2)),
          hello="This is the Sunken Cathedral, $name. The sea came in during a service. The choir never stopped singing.",
          place="The Spire's sixteenth floor. A drowned cathedral. The Flooded Nave east, the Bell Pool west, the Spire Roof north.",
          hunt="The Drowned Choristers still sing in the Flooded Nave, and the Nave Sentinels keep the peace. Their Hymn Stones keep our tide back.",
          seal="The seal is underwater, though the gate is on the roof. Don't ask me how.", unseal="Hymn Stones rung together. The water remembers the note and draws back.",
          lakes=[(-112.0, 48.0, 22.0, 5.9), (112.0, -20.0, 13.0, 7.6)]),
    17: T(key="saltflats", name="The Salt Flats", subtitle="A white plain so flat the sky seems to lie on it", music="frost",
          footsteps="stone", seed=117, hills=8.0, props="flats", camp_kind="harbor", weather={"clear": 8, "cloudy": 1},
          look=palette((0.3, 0.55, 0.9), (0.92, 0.94, 0.98), (0.9, 0.9, 0.88), (0.82, 0.8, 0.76), (0.85, 0.84, 0.8),
                       (0.95, 0.96, 1.0), (1.0, 1.0, 1.0), (0.9, 0.85, 0.8), sun=(1.0, 0.98, 0.94), sun_energy=1.5, grass=False,
                       rock_slope=0.55, fog_density=0.0012, saturation=0.85, ambient=1.05),
          camp_name="Brinewell", camp_desc="A salt-traders' post around one deep well", waystone="Brinewell Waystone",
          guide=("cass", "Cass Whitlow", "Salt Road Guide", "rogue"), merchant=("abel", "Abel Brine", "Salt Merchant", "barbarian"),
          thrall=("salt_thrall", "Saltbitten Thrall", (0.95, 0.95, 0.92)), sentinel=("mirage_sentinel", "Mirage Sentinel", (0.95, 0.9, 0.85)),
          mat=("salt_crystal", "Salt Crystal", "A cube of salt as clear as glass. Abel says it's worth more than silver here.", (0.95, 0.95, 1.0)),
          boss=("salt_warden", "Saltreth", "Warden of the Seventeenth Gate", (0.98, 0.96, 0.9), "axe", True,
                ["Glare", "Mirage", "Bleached Bone"]),
          site_a=("The Salt Pans", "Pans cut by the old salt guild"), site_b=("The Mirror Flat", "Where the salt is wet and the sky is underfoot"),
          pass_name="The Salt Road", ridge=("The White Crown", "The Seventeenth Gate stands on a mound of salt"),
          arena=("salt_cathedral", "The Salt Cathedral", "A hall carved out of salt", (0.08, 0.08, 0.07), (0.8, 0.78, 0.72), (0.18, 0.17, 0.15), (1.0, 0.98, 0.9)),
          gear=("Saltglass Sword", "Bleached Greatblade", "Saltplate Shield", ("Sun-Veil Hood", 3), "Saltreth's Brine Axe", ("Crown of Salt", 3)),
          hello="This is the Salt Flats, $name. Keep your eyes covered at noon. The glare is worse than the dead.",
          place="The Spire's seventeenth floor. White salt to the edge of the world. The Salt Pans east, the Mirror Flat west, the White Crown north.",
          hunt="Saltbitten Thralls dig in the pans and the Mirage Sentinels watch. They hoard Salt Crystals. Bring them to me before the sun bleaches them.",
          seal="The seal is crusted shut with salt.", unseal="Salt Crystals dissolved in well water, poured over the seal. Salt eats salt."),
    18: T(key="stormpeaks", name="The Storm Peaks", subtitle="Mountains that never see a calm day", music="frost",
          footsteps="stone", seed=118, hills=40.0, props="pine", camp_kind="hold", weather={"cloudy": 3, "rain": 4, "snow": 3, "mist": 1},
          look=palette((0.2, 0.24, 0.36), (0.55, 0.58, 0.66), (0.42, 0.5, 0.4), (0.44, 0.42, 0.42), (0.55, 0.56, 0.6),
                       (0.55, 0.58, 0.66), (0.9, 0.95, 1.0), (0.7, 0.75, 0.95), sun=(0.85, 0.88, 0.95), sun_energy=1.0,
                       fog_density=0.0024, vfog=0.01, saturation=0.9, ambient=0.85),
          camp_name="Thunderrest", camp_desc="A stone hold built into the mountain", waystone="Thunderrest Waystone",
          guide=("haldis", "Haldis Stormborn", "Peak Warden", "barbarian"), merchant=("quinn", "Quinn Ironbolt", "Lightning Smith", "rogue_hooded"),
          thrall=("storm_thrall", "Stormbound Thrall", (0.7, 0.78, 0.95)), sentinel=("thunder_sentinel", "Thunder Sentinel", (0.6, 0.7, 1.0)),
          mat=("storm_glass", "Storm Glass", "Sand fused by lightning. Quinn forges it into blades that crackle.", (0.65, 0.8, 1.0)),
          boss=("storm_warden", "Thundrel", "Warden of the Eighteenth Gate", (0.7, 0.8, 1.0), "axe", True,
                ["Rumble", "Lightning", "The Eye of the Storm"]),
          site_a=("The Shattered Peak", "A summit split by a single bolt"), site_b=("The Stormwell", "A crater where the lightning always lands"),
          pass_name="The Thunder Stair", ridge=("The Storm Crown", "The Eighteenth Gate stands where the storm is worst"),
          arena=("thunder_hall", "The Thunder Hall", "A hall at the top of the storm", (0.03, 0.03, 0.06), (0.5, 0.55, 0.7), (0.08, 0.08, 0.14), (0.7, 0.8, 1.0)),
          gear=("Boltforged Sword", "Thunderclap Greatsword", "Lightning Rod Shield", ("Stormcloak", 4), "Thundrel's Storm Axe", ("Helm of the Peak", 3)),
          hello="This is the Storm Peaks, $name. If your hair stands on end, lie down. If it doesn't, lie down anyway.",
          place="The Spire's eighteenth floor. Mountains and lightning. The Shattered Peak east, the Stormwell west, the Storm Crown north.",
          hunt="Stormbound Thralls draw the lightning, and Thunder Sentinels ride it. Their Storm Glass is the best steel on the floor. Bring me some.",
          seal="The seal is charged. Touch it and you'll fly.", unseal="Storm Glass rods around the gate, to drink the lightning. When it's quiet, it opens."),
    19: T(key="twinmoon", name="The Twin-Moon Marsh", subtitle="A marsh lit by two moons that never set", music="gloam",
          footsteps="grass", seed=119, hills=12.0, props="forest", camp_kind="village", weather={"clear": 2, "mist": 6, "rain": 2},
          look=palette((0.1, 0.14, 0.28), (0.36, 0.42, 0.55), (0.3, 0.42, 0.34), (0.28, 0.26, 0.22), (0.4, 0.42, 0.46),
                       (0.36, 0.42, 0.52), (0.95, 0.9, 0.7), (0.6, 0.85, 0.95), sun=(0.75, 0.82, 1.0), sun_energy=0.8,
                       fog_density=0.003, vfog=0.014, ambient=0.75, tufts=750),
          camp_name="Twinlight", camp_desc="A village on stilts between the moons", waystone="Twinlight Waystone",
          guide=("lune", "Lune Hollowell", "Moonwatcher", "mage_staff"), merchant=("gideon", "Gideon Reed", "Bog Trader", "rogue_hooded"),
          thrall=("bog_thrall", "Bog Thrall", (0.55, 0.65, 0.55)), sentinel=("moon_sentinel", "Moonlit Sentinel", (0.8, 0.85, 1.0)),
          mat=("moon_lily", "Moon Lily", "A lily that only opens under both moons. Gideon presses them into oil.", (0.9, 0.95, 1.0)),
          boss=("moon_warden", "Selene and Sorrow", "Wardens of the Nineteenth Gate", (0.85, 0.9, 1.0), "blade", True,
                ["First Moon", "Second Moon", "Eclipse"]),
          site_a=("The Drowned Village", "Rooftops in the reeds"), site_b=("The Moonpools", "Two pools that each hold a moon"),
          pass_name="The Causeway", ridge=("The Moon Crown", "The Nineteenth Gate stands between the moons"),
          arena=("eclipse_hall", "The Eclipse Hall", "A hall where the two moons meet", (0.02, 0.03, 0.06), (0.45, 0.5, 0.65), (0.05, 0.07, 0.12), (0.85, 0.9, 1.0)),
          gear=("Moonsilver Blade", "Eclipse Greatsword", "Twin Moon Shield", ("Reedwoven Cloak", 4), "The Twin Moonblades", ("Eclipse Ward", 2)),
          hello="This is the Twin-Moon Marsh, $name. Two moons, no sun. Watch your step; the ground here is mostly water.",
          place="The Spire's nineteenth floor. A marsh under two moons. The Drowned Village east, the Moonpools west, the Moon Crown north.",
          hunt="Bog Thralls rise from the Drowned Village, and the Moonlit Sentinels walk with them. Moon Lilies grow on their bones. Bring me some.",
          seal="The seal only shows under both moons, and they never line up.", unseal="Moon Lily oil on the seal. It holds the moonlight until both moons agree.",
          lakes=[(-112.0, 48.0, 20.0, 5.9), (-62.0, -58.0, 14.0, 9.4), (62.0, 78.0, 12.0, 9.4)]),
    20: T(key="echoes", name="The Hall of Echoes", subtitle="Where the fallen come back, a little", music="bastion",
          footsteps="stone", seed=120, hills=22.0, props="crystal", camp_kind="town", weather={"clear": 3, "mist": 5, "cloudy": 2},
          look=palette((0.18, 0.2, 0.34), (0.6, 0.6, 0.72), (0.48, 0.5, 0.58), (0.42, 0.42, 0.48), (0.62, 0.62, 0.7),
                       (0.62, 0.62, 0.74), (0.85, 0.85, 1.0), (1.0, 0.85, 0.6), sun=(0.9, 0.9, 1.0), grass=False, rock_slope=0.3,
                       fog_density=0.0026, vfog=0.013, saturation=0.8, ambient=0.85),
          camp_name="Remembrance", camp_desc="A town where every house has an empty chair", waystone="Remembrance Waystone",
          guide=("hale", "Brother Hale", "Keeper of the Book of the Fallen", "mage_staff"), merchant=("liesl", "Liesl Ward", "Keeper of Keepsakes", "rogue"),
          thrall=("echo_thrall", "Hollow Echo", (0.8, 0.82, 0.95)), sentinel=("echo_sentinel", "Echo Sentinel", (0.75, 0.78, 0.95)),
          mat=("echo_shard", "Echo Shard", "A shard that whispers a name when you hold it. Liesl gives them back to the people who knew them.", (0.8, 0.82, 1.0)),
          boss=("echo_warden", "The Chorus", "Warden of the Twentieth Gate", (0.85, 0.85, 1.0), "blade", True,
                ["Many Voices", "One Voice", "Silence"]),
          site_a=("The Gallery of Names", "Walls carved with the names of the fallen"), site_b=("The Whispering Mere", "A lake that repeats what you say"),
          pass_name="The Mourners' Way", ridge=("The Echo Crown", "The Twentieth Gate stands where every voice ends"),
          arena=("echo_hall", "The Hall of Echoes", "The hall that gives the floor its name", (0.03, 0.03, 0.06), (0.55, 0.55, 0.7), (0.07, 0.07, 0.12), (0.8, 0.8, 1.0)),
          gear=("Remembrance Blade", "Requiem Greatsword", "Mourner's Shield", ("Veil of Echoes", 4), "The Chorus Blade", ("Crown of Many Voices", 3)),
          hello="This is the Hall of Echoes, $name. The fallen come back here. Not whole. Not for long. Enough to say goodbye, sometimes.",
          place="The Spire's twentieth floor. Where the echoes gather. The Gallery of Names east, the Whispering Mere west, the Echo Crown north.",
          hunt="The Hollow Echoes wander the Gallery of Names, and the Echo Sentinels guard them. Their Echo Shards still hold a name each. Bring them, and I'll give them back.",
          seal="The seal is made of voices, all saying no.", unseal="Echo Shards, every name read aloud. When the names are said, the voices say yes.",
          lakes=[(-112.0, 48.0, 20.0, 5.9)]),
}

THEMES.update(themes_21_50(T, palette))
THEMES.update(themes_51_90(T, palette, ordinal))
THEMES.update(themes_91_100(T, palette, ordinal))


def first_name(full):
    parts = full.split()
    return parts[1] if parts[0] in ("Sir", "Brother", "Sister", "Captain", "Doctor", "Lady", "Queen", "King", "Old", "Lord", "Conductor", "Ringmaster", "Jailer", "Ma") else parts[0]


# Writing a theme leaves out is built from its own places and people.
for n, th in THEMES.items():
    th.setdefault("hello", f"This is {th['name']}, $name. {th['subtitle']}.")
    th.setdefault("place", f"The Spire's {ORDINALS[n].lower()} floor. {th['site_a'][0]} east, {th['site_b'][0]} west, {th['ridge'][0]} north.")
    th.setdefault("pass_name", "The North Road")
    th.setdefault("hunt", f"{th['thrall'][1]}s haunt {th['site_a'][0]}, and {th['sentinel'][1]}s guard them. They carry {th['mat'][1]}s, and I need them.")
    if "lore" not in th:
        a, b = th["site_a"][0], th["site_b"][0]
        th["lore"] = [f"The {th['camp_name']} Stone", f"A stone at the edge of {th['camp_name']}, scratched with tallies. Each mark is a climber who arrived.\n\nThe Lanternbearers add one for every newcomer. Yours is the newest, still pale against the old ones.",
                      "The Builders' Marker", f"A brass marker half-buried at {a}: LUMEN FORGE · BIOME {n} · {th['name'].upper()}.\n\nUnderneath, someone has carved a lantern.",
                      f"The {ORDINALS[n]} Seal", f"Around the {ORDINALS[n]} Gate's arch: THE WARDEN SLEEPS UNTIL THE CLIMB REMEMBERS {th['name'].upper().replace('THE ', '')}.\n\nThe letters are worn smooth where hands have touched them. Climbers touch the seal for luck before they go through.",
                      f"{th['boss'][1]}'s Tally" if len(th['boss'][1]) <= 21 else "The Warden's Tally", f"In {th['arena'][1]}, tally marks cover one wall: every climber who turned back.\n\nThe newest marks are cut deeper than the old ones, as if whoever makes them has started to enjoy it."]
    th.setdefault("arrival", [f"The Waystone lets go, and you are on Floor {n}.", f"{th['subtitle']}. To the north, the {ORDINALS[n]} Gate waits on {th['ridge'][0]}."])
    th.setdefault("arrival_guide", f"{first_name(th['guide'][1])}: Welcome, climber. Keep close to the Waystone until you know the floor.")
    th.setdefault("gate_wakes", f"On {th['ridge'][0]}, the {ORDINALS[n]} Gate's seal breaks with a sound like a bell.")
    th.setdefault("boss_a", f"{th['arena'][1]} is very still.")
    th.setdefault("boss_b", f"{th['boss'][1]} rises to meet you.")
    th.setdefault("open_line", f"Across {th['name']}, the air changes, as if the floor has let out a breath.")
    if n < 100:
        th.setdefault("next_hint", f"Floor {WORDS[n + 1]} is open above {th['ridge'][0]}.")

# Floor 10, the first landmark: hand-written beyond the template.
THEMES[10].update(
    lore=["The Founders' Table", "A long table in the Tenth Hold with ten chairs. Nine have names carved in the back.\n\nThe tenth says AUREK, and has been polished by many hands.",
          "The Dark Towers", "Nine of the Ten Towers are dark. The tenth still has a lamp burning at the top.\n\nNobody lights it. Nobody needs to.",
          "The Oath", "Carved in the Oathstone, in ten different hands: WE CLIMB SO THAT OTHERS CAN. WE DO NOT STOP. WE DO NOT LEAVE ANYONE BEHIND.\n\nUnder it, in one hand: I COULDN'T LEAVE THEM.",
          "Aurek's Ledger", "A ledger in the Hall of Ten: every climber who passed the Bastion, in Aurek's hand. The last few pages are written in a different ink, thinner, as if the hand is fading.\n\nThe Lanternbearers call what he has become an echo."],
    arrival=["The Waystone lets go, and you hear a horn from the walls.", "A fortress town of grey stone, built by climbers. Ten towers to the east, nine of them dark. To the north, the Bastion Wall and the Tenth Gate."],
    arrival_guide="Mira: Ten floors, $name. That's further than most get. The Bastion was built for people like you. Rest here.",
    gate_wakes="On the Bastion Wall, the Tenth Gate's seal glows gold, and the ten towers answer, one by one.",
    boss_a="The Hall of Ten is lit by one lamp. Ten chairs stand around a table. One is not empty.",
    boss_b="Aurek stands, the last of the First Ten. His armour is from before the Spire changed. His eyes are not quite here. He kept his oath. He never left.",
    open_line="In the Tenth Hold, all ten towers light at once for the first time since the founding.",
    next_hint="Floor Eleven is open above the Wall. Salt air, Mira says. The sea.")


# --- One theme -> one floorgen description -----------------------------------------------------


def themed(n, th):
    L = level(n)
    lt, ls, lb = L + 1, L + 2, L + 4
    Lf = level_f(n)
    ft, fs, fb = Lf + 1, Lf + 2, Lf + 4         # unrounded, for stats
    landmark = LANDMARKS.get(n, 1.0)
    key = "floor_%03d" % n
    p = th["key"]
    gid, gname, gtitle, gmodel = th["guide"]
    mid, mname, mtitle, mmodel = th["merchant"]
    G, M = first_name(gname), first_name(mname)
    gate_key = ORDINALS[n].lower().replace("-", "_").replace(" ", "_") + "_gate"
    gate_label = f"The {ORDINALS[n]} Gate"
    boss_id, boss_name, boss_title, boss_tint, boss_weapon, boss_shield, phase_names = th["boss"]
    arena_key, arena_name, arena_desc, bg, amb, fogc, glow = th["arena"]
    mat_id, mat_name, mat_desc, mat_col = th["mat"]
    w1, w2, shield, (armour, armour_slot), bweapon, (barmour, barmour_slot) = th["gear"]
    is_last = n == LAST
    ending = is_last and "ending_title" in th          # Floor 100: the Keystone ending
    unlocks = 0 if is_last else n + 1
    k = lambda base, pw=0.9: grow(base, Lf, 16, pw)  # noqa: E731

    items = {
        snake(w1): eq(w1, f"A sword from {th['camp_name']}, made for {th['name']}.", 1, "sword", th["thrall"][2], 2.9, int(k(420, 1.3)), L,
                      weapon_kind="1h_sword", damage=round(k(50.0), 1), strength=2 + n // 5, agility=1 + n // 6),
        snake(w2): eq(w2, f"A two-handed blade forged on {th['name']}. Heavy, and worth it.", 1, "greatsword", th["sentinel"][2], 7.8, int(k(560, 1.3)), L + 1,
                      weapon_kind="2h_sword", damage=round(k(66.0), 1), strength=3 + n // 5),
        snake(shield): eq(shield, f"A shield carried on {th['name']}.", 2, "shield", th["sentinel"][2], 6.5, int(k(460, 1.3)), L,
                          model_key=["round", "badge", "rectangle", "spike"][n % 4], defense=round(k(21.0), 1), vitality=2 + n // 5),
        snake(armour): eq(armour, f"Worn by the people of {th['camp_name']}.", armour_slot, "helmet" if armour_slot == 3 else "cape", th["thrall"][2], 1.6,
                          int(k(380, 1.3)), L + 1, defense=round(k(9.0 if armour_slot == 4 else 14.0), 1), endurance=2 + n // 6, agility=1 + n // 8),
        mat_id: material(mat_name, mat_desc, mat_col, int(k(16, 1.0))),
        snake(bweapon): eq(bweapon, f"{boss_name}'s own weapon, taken in {arena_name}.", 1, "greatsword" if boss_weapon == "axe" else "sword", boss_tint, 8.0,
                           int(k(1200, 1.3)), L + 2, weapon_kind="2h_sword" if boss_weapon == "axe" else "1h_sword",
                           damage=round(k(78.0 if boss_weapon == "axe" else 60.0), 1), strength=4 + n // 4, agility=2 + n // 6),
        snake(barmour): eq(barmour, f"Taken from {boss_name}, {boss_title}.", barmour_slot, "shield" if barmour_slot == 2 else "helmet", boss_tint,
                           3.0, int(k(1100, 1.3)), L + 2, **({"model_key": "spike", "defense": round(k(24.0), 1)} if barmour_slot == 2
                                                            else {"defense": round(k(16.0), 1)}), vitality=4 + n // 4, max_health=round(k(70.0, 1.0))),
        f"sigil_of_the_{gate_key}": eq(f"Sigil of the {ORDINALS[n]} Gate",
                                       f"The {ORDINALS[n].lower()} gate opened for you; " + ("the Keystone turned for you." if ending else "the climb above is still being built." if is_last
                                                                                            else f"the {ORDINALS[n + 1].lower()} is listening."),
                                       5, "charm", boss_tint, 0.3, int(k(1200, 1.3)), L + 2, strength=3 + n // 4, vitality=3 + n // 4,
                                       endurance=3 + n // 5, agility=1 + n // 6, max_health=round(k(70.0, 1.0))),
    }
    potion = "ascent_elixir" if n >= 11 else "superior_healing_draught"
    stock = ["greater_healing_draught" if n < 11 else "superior_healing_draught", potion, snake(w1), snake(w2), snake(shield), snake(armour)]
    if n == 11:
        items["ascent_elixir"] = {"display_name": '"Elixir of the Ascent"', "description": '"Restores 300 health. It tastes of every floor below."',
                                  "kind": 1, "slot": 0, "icon": '"potion"', "icon_colour": "Color(0.95, 0.85, 0.4, 1)", "weight": 0.3,
                                  "value": 80, "required_level": 1, "max_stack": 10, "can_roll_rarity": "false", "heal_amount": 300.0}

    def gear_loot(extra):
        return [(potion, 12), (mat_id, 20), (snake(w1), 3), (snake(w2), 3), (snake(shield), 3), (snake(armour), 3)] + extra
    swap = n % 3 == 0                     # every third floor the thralls carry axes and the sentinels blades
    enemies = [
        {"id": th["thrall"][0], "name": th["thrall"][1], "level": lt, "base": "minion", "weapon": "axe" if swap else "blade",
         "height": 1.8, "tint": th["thrall"][2], "health": round(grow(370, ft, 17, 1.1)), "damage": round(grow(36, ft, 17, 0.85)),
         "poise": round(grow(48, ft, 17, 1.0)), "xp": round(grow(195, ft, 17, 1.5)), "gold": (round(grow(28, ft, 17, 1.0)), round(grow(54, ft, 17, 1.0))),
         "speed": 1.1, "cooldown": 1.45, "loot": gear_loot([("bone_shard", 6)])},
        {"id": th["sentinel"][0], "name": th["sentinel"][1], "level": ls, "base": "warrior", "weapon": "blade" if swap else "axe", "shield": True,
         "height": 2.2, "tint": th["sentinel"][2], "health": round(grow(640, fs, 18, 1.1)), "damage": round(grow(48, fs, 18, 0.85)),
         "poise": round(grow(130, fs, 18, 1.0)), "block": 0.5, "xp": round(grow(300, fs, 18, 1.5)),
         "gold": (round(grow(50, fs, 18, 1.0)), round(grow(90, fs, 18, 1.0))), "rolls": 2, "chance": 0.8, "speed": 1.02, "cooldown": 1.65,
         "loot": gear_loot([])},
    ]
    ph = []
    for i, (thr, spd, dmg, cd, sp, sr, st, sd, nov, nt, nd, summ) in enumerate([
            (1.0, 1.1, 1.0, 1.0, 7.0, 5.4, 1.1, 1.55, 4, 1.05, 1.1, 1), (0.6, 1.22, 1.16, 0.76, 6.0, 6.0, 1.0, 1.65, 6, 0.95, 1.2, 2),
            (0.3, 1.38, 1.34, 0.62, 4.8, 6.6, 0.9, 1.85, 8, 0.85, 1.32, 3)]):
        col = tuple(min(1.0, c * (1.0 + 0.15 * i)) for c in boss_tint)
        ph.append((phase_names[i], thr, spd, dmg, cd, sp, sr, st, sd, min(nov + n // 10, 10), nt, nd, summ, col))
    boss = {"id": boss_id, "name": boss_name, "title": boss_title, "level": lb,
            "health": round(grow(4600, fb, 20, 1.1) * landmark), "damage": round(grow(54, fb, 20, 0.85) * (1.1 if landmark > 1 else 1.0)),
            "poise": round(grow(480, fb, 20, 1.0)), "xp": round(grow(4400, fb, 20, 1.5) * landmark), "weapon": boss_weapon,
            "shield": boss_shield, "tint": boss_tint, "unlocks": unlocks, "gold": (round(grow(900, fb, 20, 1.0)), round(grow(1150, fb, 20, 1.0))),
            "enrage": 300.0, "run": 5.0, "cooldown": 1.35,
            "loot": [(snake(bweapon), 5), (snake(barmour), 5), (snake(w2), 2), (snake(shield), 2), (snake(armour), 2), (snake(w1), 2)],
            "hoard": [(snake(bweapon), 3), (snake(barmour), 3), (snake(w2), 3), (snake(shield), 3), (snake(armour), 3), (potion, 4)],
            "phases": ph}
    lore = th["lore"]
    lore_ids = [f"{p}_lore_{i + 1}" for i in range(4)]
    places = [th["camp_name"], th["site_a"][0], th["ridge"][0], arena_name]
    ruins = [("SiteARuin", "building_destroyed", 118, 9.0, -42, 30, 9.0), ("SiteARuinB", "building_destroyed", 94, 9.0, -16, 140, 7.0),
             ("SiteBRuin", "building_destroyed", -128, 7.0, 64, 200, 8.0)]
    lakes = th.get("lakes", [])
    decor = []
    if th["look"].get("grass", True):
        for i, (lx, lz, lr, lh) in enumerate(lakes):
            decor += [(f"Lily{i}a", "waterlily_A", lx + lr * 0.3, lh - 0.18, lz - lr * 0.2, 30 * i, 1.8),
                      (f"Lily{i}b", "waterlily_A", lx - lr * 0.35, lh - 0.18, lz + lr * 0.25, 70 + 30 * i, 1.5)]
    w_after = "Keystone" if ending else "scaffolding" if is_last else f"Floor {WORDS[n + 1]}"
    after_line = (th["after_last"] if ending else
                  f"{G}: Nothing above us but scaffolding and light. Rest. Whatever comes next, you'll be the first to see it."
                  if is_last else f"{G}: {th['next_hint']} The Waystone will take you when you're ready.")
    cfg = {
        "n": n, "key": key, "name": th["name"], "subtitle": th["subtitle"], "level": L, "music": (th["music"], th["music"]),
        "ambience": th.get("ambience", th["music"]), "footsteps": th["footsteps"], "seed": th["seed"], "hills": th["hills"], "weather": th["weather"],
        "tips": [f"{th['thrall'][1]}s come in groups. Keep your back to something solid.",
                 f"{th['sentinel'][1]}s block often. Heavy blows and parries open them up.",
                 f"{M} buys {mat_name}s. Bring plenty.", "Rest at a Waystone to travel between the floors you have opened.",
                 f"The {ORDINALS[n]} Gate waits on {th['ridge'][0]}, north of camp."],
        "items": items, "enemies": enemies, "boss": boss,
        "camp": camp(th["camp_kind"], th["camp_name"], th["camp_desc"], th["waystone"]),
        "sites": [{"name": th["site_a"][0], "x": 105, "z": -30, "r": 32, "h": 9.0, "desc": th["site_a"][1], "colour": th["thrall"][2]},
                  {"name": th["site_b"][0], "x": -110, "z": 45, "r": 30, "h": 7.0, "desc": th["site_b"][1],
                   "colour": th["sentinel"][2], "bend": -10}],
        "lakes": lakes, "ruins": ruins, "decor": decor, "pass_name": th["pass_name"],
        "ridge": {"name": th["ridge"][0], "desc": th["ridge"][1]},
        "gate": {"key": gate_key, "label": gate_label, "locked": f"{th['seal']} {G} would know what to do."},
        "arena": {"key": arena_key, "name": arena_name, "subtitle": f"Beyond the {ORDINALS[n]} Gate", "zone_desc": arena_desc,
                  "safe_name": "Gate Threshold", "safe_desc": f"{boss_name} will not follow you onto the threshold.", "lore": [lore_ids[3]],
                  "env": {"background": bg, "ambient": amb, "fog": fogc, "glow": glow},
                  "tips": [f"{boss_name} grows stronger as the fight goes on: three phases, faster each time.",
                           "Rings on the floor mean a ground attack. Roll out of the red.",
                           f"{boss_name} calls {th['thrall'][1]}s in every phase. Clear them or keep moving.", ARENA_TIPS]},
        "props": props(th["props"]), "look": th["look"], "floor_above": not ending,
        "npcs": npcs({"id": gid, "name": gname, "title": gtitle, "model": gmodel},
                     {"id": mid, "name": mname, "title": mtitle, "model": mmodel, "shop_title": f"{M}'s Stores", "shop": stock}),
        "lore_stones": [(lore_ids[i], *LORE_SPOTS[i]) for i in range(3)],
        "lore": [(lore_ids[i], lore[2 * i], places[i], lore[2 * i + 1]) for i in range(4)],
        "story": story_set(n, key, th["name"], gate_key, gate_label, arena_key, boss_id, boss_name, boss_title, {
            "arrival": "\n".join("say " + x for x in th["arrival"]),
            "arrival_guide": "say " + th["arrival_guide"].replace("$name", "climber"),
            "gate_wakes": "say " + th["gate_wakes"], "gate_wakes_guide": f"say {G}: There. The {ORDINALS[n]} Gate is open.",
            "boss_a": "say " + th["boss_a"], "boss_b": "say " + th["boss_b"],
            "open": "say " + th["open_line"] + ("\n" + "\n".join(th["ending_lines"]) if ending else
                                               "\nsay Overhead there is no new floor yet. Only scaffolding, and light, and the sound of something being built."
                                               if is_last else f"\nsay Overhead, the underside of Floor {n + 1} catches the light."),
            "open_title": th["ending_title"] if ending else f"FLOOR {n} CLEARED | The Spire is still being built" if is_last
            else f"FLOOR {n + 1} UNLOCKED | The climb goes on",
            "open_guide": th["ending_guide"] + "\nfade out 2.0\ncredits\nfade in 1.5" if ending else f"say {G}: " + ("That's as high as anyone's been, climber. Rest." if is_last
                                                                            else "Back to the Waystone, climber. The way up is open.")}),
        "quests": quests(p, gid, gname, mid, mname, th["thrall"][:2], th["sentinel"][:2], (mat_id, mat_name), th["site_a"][0], th["site_b"][0],
                         th["ridge"][0], gate_key, arena_name, boss_id, f"{boss_name}, {boss_title}", (L, L, L + 1, L + 1),
                         (round(grow(950, Lf, 16, 1.5)), round(grow(2000, Lf, 16, 1.5)), round(grow(1300, Lf, 16, 1.5)), round(grow(3200, Lf, 16, 1.5))),
                         (round(grow(260, Lf, 16, 1.0)), round(grow(560, Lf, 16, 1.0)), round(grow(420, Lf, 16, 1.0)), round(grow(1200, Lf, 16, 1.0))), {
            "welcome_title": f"Arrival: {th['name']}", "welcome_desc": f"{gname} met you at the {th['waystone']}. Meet {mname}, then look at {th['site_a'][0]} for yourself.",
            "welcome": [(potion, 3)],
            "hunt_title": f"{mat_name}s for {M}", "hunt_desc": th["hunt"].replace("$name", "climber"), "hunt": [(snake(w1), 1)],
            "survey_title": gate_label, "survey_desc": f"{G} wants the floor mapped: {th['site_b'][0]} to the west, then {th['ridge'][0]} and {gate_label} to the north.",
            "survey": [(snake(armour), 1)],
            "warden_title": arena_name, "warden_desc": f"{gate_label} is open. Beyond it waits {boss_name}, {boss_title}. Go through and end it.",
            "warden": [(f"sigil_of_the_{gate_key}", 1)]}, ""),
    }
    cfg["npcs"][0]["dialogue"] = guide_dialogue(p, G, gate_key, {
        "idle": f"{G}: The Waystone's lit and the walls are holding. That's a good day on {th['name']}.",
        "welcome_offer": f"{G}: Another climber, still standing. I'm {gname}, {gtitle.lower()}.\n{G}: {th['hello']}\n"
                         f"{G}: Meet {M}, {mtitle.lower()}, in camp. Then go and look at {th['site_a'][0]}, east of here. Only look.",
        "welcome_waiting": f"{G}: {M} is in camp, {th['site_a'][0]} is east. Come back when you've seen both.",
        "welcome_turn_in_a": f"{G}: So you've seen {th['site_a'][0]}. Now you know what we're up against.",
        "welcome_turn_in_b": f"{G}: Take these. {M} will want your help, and pays fairly.",
        "survey_offer": f"{G}: Now I want the whole floor mapped.\n{G}: West lies {th['site_b'][0]}. Find it. Then climb {th['pass_name']} north to {th['ridge'][0]} and look at {gate_label}'s seal.",
        "survey_waiting": f"{G}: {th['site_b'][0]} to the west, then north to {th['ridge'][0]}. Look at the seal and come back.",
        "survey_turn_in_a": f"{G}: {th['seal']} I thought so.",
        "survey_turn_in_b": f"{G}: {th['unseal']} Stand back.",
        "warden_offer": f"{G}: Whatever waits past that gate has been waiting a long time. Go through and end it.",
        "warden_waiting": f"{G}: {gate_label} is open. {arena_name} is beyond it. Come back.",
        "warden_turn_in_a": f"{G}: You came back. The whole floor felt {boss_name} fall.",
        "warden_turn_in_b": f"{G}: Take the sigil. " + ("The Keystone has turned. It's over." if ending else "Above us there's nothing yet but scaffolding and light." if is_last
                                                         else f"Floor {WORDS[n + 1]} is open above {th['ridge'][0]}."),
        "after_warden": after_line,
        "place": f"{G}: {th['place']}\n{G}: Rest at the Waystone and it will carry you back down whenever you need."})
    cfg["npcs"][1]["dialogue"] = merchant_dialogue(p, mid, {
        "idle": f"{M}: Stores are open. Gold or {mat_name}s, I take both.",
        "first_meet": f"{M}: {G} sent you. {mname}, {mtitle.lower()}. Whatever you need on {th['name']}, I've got it or I can get it.",
        "hunt_offer": f"{M}: {th['hunt']}\n{M}: Break six {th['thrall'][1]}s and two {th['sentinel'][1]}s, and bring me four {mat_name}s.",
        "hunt_waiting": f"{M}: Six {th['thrall'][1]}s, two {th['sentinel'][1]}s, four {mat_name}s. {th['site_a'][0]} is east.",
        "hunt_turn_in_a": f"{M}: {mat_name}s, and good ones. Hand them over.",
        "hunt_turn_in_b": f"{M}: That blade's the best I've made this season. {G} was asking for you, too."})
    manifest = {"n": n, "key": key, "prefix": p, "guide": gid, "merchant": mid, "thrall": th["thrall"][0], "sentinel": th["sentinel"][0],
                "material": mat_id, "boss": boss_id, "boss_name": boss_name, "arena": arena_key, "gate": gate_key,
                "camp": th["camp_name"], "site_a": th["site_a"][0], "site_b": th["site_b"][0], "ridge": th["ridge"][0],
                "music": th["music"], "level": L + 1, "sigil": f"sigil_of_the_{gate_key}", "after": w_after, "unlocks": unlocks,
                "name": th["name"], "guide_short": G, "ambience": th.get("ambience", th["music"])}
    return cfg, manifest


def manifest_3_5(cfg, after, sigil):
    return {"n": cfg["n"], "key": cfg["key"], "prefix": cfg["quests"][0][0].rsplit("_", 1)[0], "guide": cfg["npcs"][0]["id"],
            "merchant": cfg["npcs"][1]["id"], "thrall": cfg["enemies"][0]["id"], "sentinel": cfg["enemies"][1]["id"],
            "material": [k for k, v in cfg["items"].items() if v.get("kind") == 2][0], "boss": cfg["boss"]["id"],
            "boss_name": cfg["boss"]["name"], "arena": cfg["arena"]["key"], "gate": cfg["gate"]["key"], "camp": cfg["camp"]["name"],
            "site_a": cfg["sites"][0]["name"], "site_b": cfg["sites"][1]["name"], "ridge": cfg["ridge"]["name"], "music": cfg["music"][0],
            "level": cfg["level"] + 1, "sigil": sigil, "after": after, "unlocks": cfg["boss"]["unlocks"], "name": cfg["name"], "ambience": cfg["ambience"],
            "guide_short": cfg["npcs"][0]["name"].split()[-1] if cfg["npcs"][0]["name"].startswith("Sister") else cfg["npcs"][0]["name"].split()[0]}


# --- The balance pass (Milestone 17) ------------------------------------------------------------
# Every floor's enemies, boss and XP are set from a model of the climber who arrives there, using
# the game's own formulas (CharacterSheet: damage, max_health, damage_taken_multiplier, xp curve)
# and the floor's own shop gear, so fights take about the same number of blows on Floor 3 and on
# Floor 100. tests/balance_test.gd measures the result through the real game code.

def _attack_mult(ids):
    total = 0.0
    for i in ids:
        text = open(os.path.join(ROOT, "data", "attacks", f"{i}.tres")).read()
        total += float(text.split("damage_multiplier = ")[1].split()[0])
    return total / len(ids)


LIGHT = _attack_mult(["knight_1h_light_1", "knight_1h_light_2", "knight_1h_light_3"])
SKELETON = _attack_mult(["skeleton_blade_slash", "skeleton_blade_stab", "skeleton_axe_chop", "skeleton_axe_sweep"])
WARDEN = _attack_mult(["warden_cleave", "warden_sweep", "warden_spin"])
# The Sigil of the Second Gate (Floor 2), worn by the climber arriving on Floor 3.
SIGIL_2 = {"strength": 2, "vitality": 2, "endurance": 2, "max_health": 25.0}


def _num(v):
    return float(str(v).strip('"')) if not isinstance(v, str) or v.strip('"').replace(".", "", 1).isdigit() else 0.0


def climber(cfg, prev_sigil):
    """The climber who arrives on this floor: recommended level, points 40% strength, 40% vitality,
    the floor's shop sword, shield and helm or cloak, and the previous floor's sigil."""
    L = cfg["level"]
    points = (L - 1) * 3
    gear = []
    taken = set()
    for item_id in cfg["npcs"][1]["shop"]:
        it = cfg["items"].get(item_id)
        if not it or int(it.get("kind", 0)) != 0:
            continue
        slot = int(it["slot"])
        if slot in taken or (slot == 1 and it.get("weapon_kind") != '"1h_sword"'):
            continue
        taken.add(slot)
        gear.append(it)
    gear.append(prev_sigil)
    stat = lambda k: sum(_num(g.get(k, 0)) for g in gear)  # noqa: E731
    weapon = next((g for g in gear if int(g.get("slot", 0)) == 1), None)
    wdmg = _num(weapon["damage"]) if weapon else 5.0
    strength = 5 + int(points * 0.4) + stat("strength")
    vitality = 5 + int(points * 0.4) + stat("vitality")
    hit = wdmg * (1.0 + 0.04 * (strength - 5)) * LIGHT
    hp = 60.0 + 8.0 * vitality + stat("max_health")
    through = 50.0 / (50.0 + stat("defense"))
    return L, hit, hp, through


def xp_for_level(L):
    return round(60.0 * L ** 1.5)


def rebalance(cfgs):
    """Set enemy health, damage and XP for every floor from Floor 3 (see the note above)."""
    prev = SIGIL_2
    floor_min = {}
    for i, cfg in enumerate(cfgs):
        n = cfg["n"]
        next_level = cfgs[i + 1]["level"] if i + 1 < len(cfgs) else cfg["level"] + 1
        t = (n - 3) / 97.0                        # 0 on Floor 3, 1 on Floor 100
        L, hit, hp, through = climber(cfg, prev)
        thrall, sentinel = cfg["enemies"]
        boss = cfg["boss"]
        mark = LANDMARKS.get(n, 1.0)
        # Blows to kill, rising gently as the climb goes on; blows survived, falling gently. Each value
        # is at least 1% above the floor below (before the landmark bonus), so the climb only gets
        # harder even where a floor's gear (a cloak instead of a helm) shifts the climber a little.
        base = {"th": hit * (4.0 + 1.5 * t), "sh": hit * (7.0 + 3.0 * t), "bh": hit * (45.0 + 25.0 * t),
                "td": hp / ((15.0 - 3.0 * t) * SKELETON * through), "sd": hp / ((11.0 - 3.0 * t) * SKELETON * through),
                "bd": hp / ((8.0 - 2.5 * t) * WARDEN * through)}
        for k in base:
            base[k] = max(base[k], floor_min.get(k, 0.0) * 1.01)
        floor_min = base
        thrall["health"] = round(base["th"])
        sentinel["health"] = round(base["sh"])
        boss["health"] = round(base["bh"] * mark)
        thrall["damage"] = round(base["td"], 1)
        sentinel["damage"] = round(base["sd"], 1)
        boss["damage"] = round(base["bd"] * mark ** 0.5, 1)
        # XP: enough for the whole floor to carry the climber up to the next floor's level, plus a
        # little (Floors 3-5 rise three levels each, later floors about one).
        gap = (next_level - L if n < 5 else level_f(n + 1) - level_f(n)) + 0.15
        total = sum(xp_for_level(L + k) for k in range(int(gap))) + (gap - int(gap)) * xp_for_level(L + int(gap))
        thrall["xp"] = max(1, round(total * 0.20 / 16 / 1.1))
        sentinel["xp"] = max(1, round(total * 0.15 / 6 / 1.2))
        boss["xp"] = max(1, round(total * 0.20 / 1.4 * mark))
        shares = [0.08, 0.15, 0.10, 0.12]
        cfg["quests"] = [q[:10] + (max(1, round(total * shares[i])),) + q[11:] for i, q in enumerate(cfg["quests"])]
        sig = next(v for k, v in cfg["items"].items() if k.startswith("sigil_of_the_"))
        prev = sig


def check(cfgs):
    """Catch mistakes before anything is written: ids used twice, and lore that breaks the game's
    rule (titles under 30 characters without a colon, at least two paragraphs)."""
    seen = {}
    for cfg in cfgs:
        n = cfg["n"]
        ids = [("item", i) for i in cfg["items"]] + [("enemy", e["id"]) for e in cfg["enemies"]] + [("boss", cfg["boss"]["id"])]
        ids += [("npc", p["id"]) for p in cfg["npcs"]] + [("arena", cfg["arena"]["key"]), ("gate", cfg["gate"]["key"])]
        ids += [("quest", q[0]) for q in cfg["quests"]] + [("lore", lo[0]) for lo in cfg["lore"]]
        for kind, i in ids:
            if kind == "item" and i in ("ascent_elixir",):
                continue
            assert (kind, i) not in seen or seen[(kind, i)] == n, f"{kind} {i} used on Floors {seen.get((kind, i))} and {n}"
            seen[(kind, i)] = n
        for lid, title, _place, text in cfg["lore"]:
            assert len(title) < 30 and ":" not in title, f"Floor {n}: lore title {title!r}"
            assert len([p for p in text.split("\n\n") if p.strip()]) >= 2, f"Floor {n}: lore {lid} needs two paragraphs"


def main():
    manifest = []
    built = []
    for cfg, after, sigil in ((F3, "Floor Four", "sigil_of_the_third_gate"), (F4, "Floor Five", "sigil_of_the_fourth_gate"),
                              (F5, "Floor Six", "sigil_of_the_fifth_gate")):
        cfg.setdefault("spawners", spawners(cfg["enemies"][0]["id"], cfg["enemies"][1]["id"]))
        built.append((cfg, manifest_3_5(cfg, after, sigil)))
    for n in range(6, LAST + 1):
        cfg, entry = themed(n, THEMES[n])
        cfg["spawners"] = spawners(cfg["enemies"][0]["id"], cfg["enemies"][1]["id"])
        built.append((cfg, entry))
    cfgs = [c for c, _ in built]
    check(cfgs)
    rebalance(cfgs)
    for cfg, entry in built:
        build_floor(cfg)
        manifest.append(entry)
    path = os.path.join(ROOT, "tests", "floor_manifest.json")
    with open(path, "w") as f:
        json.dump({"last": LAST, "landmarks": sorted(LANDMARKS), "floors": manifest}, f, indent=1)
    print("wrote tests/floor_manifest.json")


if __name__ == "__main__":
    main()
