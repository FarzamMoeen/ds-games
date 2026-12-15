# Aetherbound – The Last Ascent: Technical Architecture

Engine: **Godot 4.7.2 stable**, GDScript, Forward+ renderer. Minimum Godot 4.4 because the project uses
`@export_tool_button`. Stay on the 4.7.x line for the whole single-player phase and only move up a minor
version between milestones, after rerunning the tests.

---

## 1. Concept analysis (what we are really building)

A full MMORPG needs servers, persistence, live operations and years of content. A solo or small
team cannot start there. The plan is:

1. Build a **single-player action RPG** that *feels* like an MMO: towns, safe zones, zone banners,
   a compass, waystones, floors and bosses, plus a world that clearly continues above you.
2. Keep gameplay state separate from presentation, and route player intent through commands. Then a
   server can later own the state without rewriting the game (see §10).
3. Make content **data-driven**: a floor, item, skill, enemy or quest is a Resource (`.tres`) plus,
   when needed, a scene. Floor 37 must not need new engine code.

What makes it "feel like an MMO" without other players:
- persistent towns with NPC routines;
- floor-wide progression gates and boss fights;
- named zones with danger levels;
- loot rarity, gear that shows on the character, and the stakes of hardcore death.

NPCs are never presented as real players.

---

## 2. How systems communicate

```
             ┌────────────── Autoloads (always alive) ──────────────┐
             │ EventBus   – cross-scene signals                     │
             │ Settings   – preferences, user://settings.cfg        │
             │ ItemDB     – every ItemData in data/items, by id     │
             │ GameState  – session data + CharacterSheet           │
             │ SceneLoader– threaded loading + loading screen       │
             └──────────────────────────────────────────────────────┘
                 ▲ emit                         │ read / call
                 │                              ▼
  Floor scene (FloorBase) ──spawns──► Player ──owns──► CameraRig, KnightModel, Health, Stamina,
        │                                                 Hurtbox, Hitbox
        ├─ IslandTerrain, PropScatter, GrassField (world building)
        ├─ AreaZone ──zone_entered/exited──► FloorBase ──current_zone_changed──► HUD, Player
        ├─ EnemySpawner ──spawns──► Enemy (EnemyData) ──owns──► SkeletonModel, Health, Hurtbox, Hitbox
        ├─ Waystone (spawn/respawn)        PointOfInterest ──group "poi"──► Compass
        ├─ LootDrop (spawned by FloorBase on enemy_killed, picked up into the CharacterSheet)
        └─ HUD, PauseMenu, CharacterMenu (added by FloorBase)

  RPG:     GameState.character (CharacterSheet: level, XP, attributes, gold, pack, equipment)
           ──changed / equipment_changed──► Player (max health/stamina, damage, knight gear)
           ──changed──► Hud (XP bar), CharacterMenu (when open)
           FloorBase: enemy_killed → add_xp + roll LootTable → LootDrop ×n

  Combat:  attacker's Hitbox ──scan() during the AttackData hit window──► defender's Hurtbox
           ──take_hit(DamageInfo)──► Player / Enemy (block, parry, dodge, poise, damage)
           ──EventBus.damage_dealt──► CombatOverlay (damage numbers), Hud (target frame)
```

Rules:
- **Call down, signal up.** A parent calls its children's methods. A child reports to its parent
  through signals.
- **EventBus only for cross-tree events.** These are events whose sender and receiver don't know
  each other, such as world → UI. Every signal on it must have a real emitter and listener.
- **Data in Resources, behaviour in scenes.** For example, `FloorData` (resource) describes a floor;
  the floor scene builds it.
- **Visual and logic split.** Gameplay code talks to `KnightModel` (show gear, play clip) and never
  to the imported glTF directly. Swapping the art later only touches `knight_model.gd`.

---

## 3. Folder structure

```
aetherbound/
├── project.godot              input map, autoloads, physics layers, rendering
├── autoload/                  global singletons (registered in project.godot)
│   ├── event_bus.gd  settings.gd  item_database.gd  game_state.gd  scene_loader.gd  story_director.gd  save_manager.gd
│   └── audio_manager.gd  effects.gd  input_hints.gd  net.gd
├── assets/                    imported third-party art (CC0 / OFL) and generated audio, never edited by hand
│   ├── audio/{sfx,music,ambience}/  90 original .ogg files written by tools/make_audio.py
│   ├── characters/kaykit/     Knight.glb (+ 70 animations), LICENSE.txt
│   ├── characters/kaykit_skeletons/  Skeleton_Warrior/Minion.glb, axe, blade, shield (.gltf), LICENSE.txt
│   ├── characters/kaykit_npcs/       Barbarian, Mage, Rogue, Rogue_Hooded (.glb), LICENSE.txt
│   ├── environment/kaykit_medieval/   buildings, trees, rocks, clouds (.gltf), LICENSE.txt
│   ├── environment/kaykit_dungeon/    37 dungeon pieces (.glb), dungeon_texture.png, LICENSE.txt
│   └── fonts/                 Cinzel.ttf, OFL.txt
├── data/                      content as Resources
│   ├── floors/floor_001.tres, floor_002.tres, crypt.tres, keep_hall.tres
│   ├── dialogue/              maren, orrin, brannoc, ilsabet, veyra; pell, hadda (DialogueData)
│   ├── quests/                Floor 1: first_steps, north_road, chapel_bones, below_lumen, the_first_gate; Floor 2: highland_welcome, rustfall_quarry, second_gate
│   ├── merchants/             orrin.tres, hadda.tres (MerchantData)
│   ├── story/cutscenes/       intro, crypt_first, keep_unsealed, varkhal_wakes, first_gate_open, floor2_arrival (Cutscene)
│   ├── story/events/          the same six (StoryEvent: scene, required/blocking flags, delay)
│   ├── lore/                  six on Floor 1; ironvein_camp, rustfall, second_gate_seal on Floor 2 (LoreEntry, with floor_number)
│   ├── attacks/               18 AttackData files (knight combos/heavies, skill moves, drinking, skeleton swings)
│   ├── enemies/               skeleton_warrior.tres (Hollow Sentinel), skeleton_minion.tres (Hollow Thrall), crypt_warden.tres,
│   │                          rustbone_thrall.tres, ironbound_sentinel.tres (Floor 2)
│   ├── bosses/                first_warden.tres (BossData: Varkhal, 3 BossPhases)
│   ├── items/                 25 ItemData files (weapons, shields, helmets, cloaks, trinkets, draughts, materials)
│   ├── loot/                  one LootTable per enemy and chest kind, Floors 1 and 2
│   └── skills/                gale_thrust, whirling_ember, second_wind, sundering_quake (SkillData)
├── scripts/data/              Resource class definitions: FloorData, EnemyData, BossData, BossPhase
├── scripts/combat/            AttackData, DamageInfo, HealthComponent, StaminaComponent, Hitbox, Hurtbox, HitStop
├── scripts/rpg/               Rarity, ItemData, ItemInstance, LootTable, SkillData, CharacterSheet, MerchantData
├── scripts/quest/             QuestObjective, QuestData, QuestLog
├── scripts/dialogue/          DialogueData, DialogueRunner, GameDialogueContext
├── scripts/story/             Cutscene (script parser), StoryEvent, LoreEntry, Credits (the one credits list)
├── scripts/net/               NetSession (multiplayer transport, roster, host checks, chat, parties)
├── shaders/                   terrain_stylized, grass_blades, water_stylized, cloud_sea
├── scenes/
│   ├── characters/common/     character_model.gd (base: play / play_once / flash)
│   ├── characters/knight/     knight_model.tscn/.gd   (shared visual)
│   ├── characters/enemies/    enemy.tscn/.gd (generic AI), boss.tscn/.gd, skeleton/ (model scenes + skeleton_model.gd)
│   ├── characters/player/     player.tscn/.gd, camera_rig.gd
│   ├── characters/npcs/       npc.tscn/.gd (an Interactable), npc_model.gd, five npc_*_model.tscn
│   ├── characters/remote/     remote_climber.gd (another player, drawn from network states)
│   ├── menus/                 main_menu.tscn/.gd
│   ├── ui/                    hud, compass, stat_bar, combat_overlay, action_bar, item_icon,
│   │                          character_menu (+ journal), pause_menu, settings_panel, loading_screen,
│   │                          dialogue_box, shop_menu, boss_bar, cutscene_player, credits_roll, death_screen, waystone_menu, social_hud (chat, party),
│   │                          multiplayer_panel, button_icon + prompt_row (button prompts drawn as
│   │                          icons), aether_theme.tres
│   └── world/
│       ├── common/            reusable world pieces: floor_base, island_terrain, prop_scatter,
│       │                      grass_field, floating_island, area_zone, waystone, point_of_interest,
│       │                      solid_props, enemy_spawner, loot_drop, interactable, aoe_telegraph,
│       │                      atmosphere (day/night and weather), net_avatars (remote climbers),
│       │                      net_enemies (shared enemies)
│       ├── interactables/     chest, gate, lever, scene_door, lore_stone, waystone_rest (built in code)
│       ├── dungeon/           dungeon_builder.gd, crypt.tscn (the Hollow Crypt), keep_hall.tscn (Varkhal's arena),
│       │                      cinder_forge.tscn (Korrath's arena, beyond the Second Gate),
│       │                      and one boss arena per floor from Floor 3 (briar_throne … echo_hall)
│       └── floors/            floor_001/floor_001.tscn, floor_002/floor_002.tscn (the Ironvein Highlands),
│                              floor_003 … floor_100 (generated; see tools/make_floors.py)
├── tests/                     smoke_test (movement/world), flow_test (menu→floor→title), combat_test, rpg_test, world_test, boss_test, story_test, save_test, expansion_test, net_test, forge_test, floors_test,
│                              shared_test (+ shared_client, run as a second process), polish_test, ascent_test, balance_test,
│                              release_test; export_check (the main scene of the release-check build, run by tools/export.sh check);
│                              floor_manifest.json (written by make_floors.py: the ids the floor tests need)
├── tools/                     make_audio.py (synthesises every sound), make_floor2.py (writes Floor 2's scene and data),
│                              floorgen.py (writes a whole floor from one description), make_floors.py (every floor from 3:
│                              Floors 3–5 from make_floors_3_5.py, Floors 6 up from themes),
│                              themes_21_50.py, themes_51_90.py, themes_91_100.py (the themes for Floors 21–100),
│                              export.sh (Linux and Windows builds into build/, and the release check)
├── export_presets.cfg         Linux, Windows Desktop, and "Linux (release check)" (feature tag release_check)
└── docs/                      this file, MILESTONES.md
```

Planned folders (created when their milestone starts, not before):

---

## 4. Autoloads

| Name | File | Responsibility |
|---|---|---|
| `EventBus` | autoload/event_bus.gd | Signals: `floor_entered`, `zone_entered/exited`, `current_zone_changed`, `player_respawned`, `player_died`, `pause_changed`, `damage_dealt`, `enemy_killed`, `lock_target_changed`, `notice`, `player_leveled_up`, `loot_picked_up`, plus the quest, dialogue, boss, story and save signals added in Milestones 4–7. Each signal's comment names its emitter and listeners. |
| `Settings` | autoload/settings.gd | Mouse/stick sensitivity, invert Y, FOV, fullscreen, V-Sync, FPS display. Saved to `user://settings.cfg`. Handles F11 / F3 globally. |
| `ItemDB` | autoload/item_database.gd | Loads every `ItemData` in `data/items/` at startup (works in exported builds: `.remap` names are handled). `get_item(id)`, `all_items()`, `count()`. Save data stores item ids and looks them up here. |
| `GameState` | autoload/game_state.gd | Character name and appearance, `character` (the `CharacterSheet`), current/highest floor, play time. `start_new_game` builds the sheet with the starting kit picked in character creation. `enter_floor(n)` loads `data/floors/floor_%03d.tres` and asks SceneLoader to switch. Plain data only: `to_save_dict()` / `load_save_dict()` serialize the whole run for SaveManager. Also holds `hardcore`, run `stats` and `pending_transform` (the spot a loaded save puts the player). |
| `SceneLoader` | autoload/scene_loader.gd | `change_scene(path, floor_data)`: fades in the loading screen, loads on a background thread, swaps the scene, fades out. Exactly one floor in memory. |
| `SaveManager` | autoload/save_manager.gd | Three JSON save slots with `.tmp` / `.bak` safe writes; autosave requests from EventBus signals; `save_game`, `load_game`, `read_slot`, `slot_info`, `describe`, `latest_slot`, `first_free_slot`, `delete_slot`; deletes a hardcore slot on death; saves when the window closes. See section 9. |
| `AudioManager` | autoload/audio_manager.gd | Music, SFX, Ambience and UI buses (volumes from Settings). Pooled 3D (24) and 2D (10) voices: `play(sound)`, `play_at(sound, pos)`, numbered variants (`hit_1`, `hit_2` …) picked at random. `play_music` / `play_ambience` cross-fade; floor music follows `FloorData.music_town` / `music_wild` by safe zone, and the boss theme follows `boss_engaged`. Rain loop via `set_weather_sound`. Every Button clicks. Plays nothing on the Dummy driver (headless), but still records `recent` for tests. |
| `Effects` | autoload/effects.gd | Short CPUParticles3D bursts that free themselves: `sparks`, `dust`, `burst`, `level_up`, `rest_swirl`, `bone_dust`. Listens to EventBus for hits, level-ups and deaths. One generated soft-dot texture is shared by every effect. |
| `InputHints` | autoload/input_hints.gd | Remembers the last input device (keyboard / xbox / playstation / nintendo) and gives `label(action)` (“E”, “A”, “Cross”, “LB” …) and `icon_spec(action)` (what ButtonIcon draws: a key cap, a mouse button, a face button in the family's colours and symbols, a shoulder, trigger, stick, d-pad arm or menu button). Prompts are `PromptRow` templates such as `"{interact}  Talk"`; icons redraw on `device_changed`. |
| `Net` | autoload/net.gd | The game's `NetSession` (see section 10): `host_game(port)`, `join_game(address)`, `leave()`, the roster, chat and parties. Handles `--host` / `--join=` on the command line, leaves on the title screen, sends level changes, logs to the console. |
| `StoryDirector` | autoload/story_director.gd | Loads every `StoryEvent` and `LoreEntry`. On `floor_entered` / `flag_changed` it queues eligible events (scene, required and blocking flags, not yet done), and plays each one once through the floor's `CutscenePlayer` when no dialogue, shop, menu, pause, load or death is in the way. Marks `story:<id>` before playing, so skipping can't replay it. `enabled = false` turns it off for tests. |

Order matters: `GameState` references `SceneLoader` at call time only, so load order is not an issue.
The order in project.godot is EventBus, Settings, ItemDB, GameState, SceneLoader, StoryDirector, SaveManager, AudioManager, Effects, InputHints, Net. ItemDB must come
before GameState, whose `_ready()` builds a default character from items.

---

## 5. Scenes and node hierarchies

### Player – `scenes/characters/player/player.tscn`
```
Player (CharacterBody3D) player.gd        group "player", layer 2 (player), mask 1+3 (world, enemies)
├── CollisionShape3D  Capsule r=0.38 h=1.8, y=0.9
├── Health (HealthComponent)  max from sheet   Stamina (StaminaComponent)  max/regen from sheet, after 0.7 s
├── Hurtbox (Area3D, team "player", layer 6)  Capsule r=0.45
├── Visual (Node3D)                       rotated to face movement (model faces +Z)
│   ├── KnightModel (instance of knight_model.tscn)
│   └── Hitbox (Node3D, team "player")    box shaped per AttackData, +Z = forward
└── CameraRig (Node3D) camera_rig.gd      top_level = true (follows smoothly, not rigidly)
    └── SpringArm3D  length 5, margin 0.2, shape Sphere r=0.25, mask 1 (world)
        └── Camera3D  current, fov 70, far 2500
```
Properties to note: `floor_max_angle` 48°, `floor_snap_length` 0.45. Gravity is
`physics/3d/default_gravity` = 18 m/s², heavier than real life for snappy jumps.

States:
- `GROUND`: idle / walk / run / sprint (drains stamina), or strafing while locked on.
- `AIR`: jump / fall, with coyote time and jump buffering.
- `DODGE`: fixed-length roll with eased speed; invulnerable for the first 0.32 s; costs 22 stamina.
- `ATTACK`: plays an AttackData (combo swing, heavy, skill, or drinking a draught). Lunges until the hit window closes, scans the Hitbox inside the
  window, accepts a buffered light / heavy / dodge press that fires when the window closes, and
  returns control at `recovery_end`.
- `BLOCK`: guard in a 140° front cone. Within 0.2 s of raising it, a hit is parried (no damage,
  attacker staggered); after that it costs stamina and lets 10 % (shield) or 30 % (weapon) through.
  With too little stamina the guard breaks.
- `HIT`: flinch with knockback (0.42 s; 0.9 s after a guard break).
- `DEAD`: death animation; FloorBase revives the player at the Waystone after 4 s.

Lock-on (Tab / middle mouse / R3) picks the visible enemy closest to the screen centre. The camera
then looks past the player at the target with a shoulder offset; a sideways mouse or stick flick
switches target, and the lock moves on by itself when the target dies. Without a lock, attacks
snap to the nearest enemy within 4 m in the direction being pushed (soft lock).

RPG hooks (Milestone 3):
- `sheet` is `GameState.character`. `_apply_sheet()` pushes max health, max stamina and stamina
  regen into the components whenever the sheet changes; a level-up also refills both.
- Weapon damage comes from `sheet.damage()`, attack animations are sped up by `sheet.attack_speed()`,
  and incoming damage is multiplied by `sheet.damage_taken_multiplier()` (defence).
- `_refresh_model()` shows the equipped gear on the KnightModel and adds the rarity glow to
  Rare-or-better weapons. Whether the player fights with a greatsword or has a shield comes from the
  sheet, not from the creation choices.
- `skills: Array[SkillData]` (4 slots), `skill_cooldowns`, `use_skill(i)` / `skill_error(i)`.
  `drink_potion(index = -1)` drinks the best (or a given) draught, with a 1 s cooldown.
- Overburdened (pack heavier than `carry_capacity()`): no sprint, 75 % move speed, dodges cost double.

### Enemy – `scenes/characters/enemies/enemy.tscn`
```
Enemy (CharacterBody3D) enemy.gd          group "enemy", layer 3 (enemies), mask 1+2+3
├── CollisionShape3D  (capsule sized from EnemyData at runtime)
├── Health (HealthComponent)
├── Hurtbox (Area3D, team "enemy", layer 6) └── Shape
└── Visual
    ├── <model_scene from EnemyData>   e.g. SkeletonWarriorModel (axe + shield attached to hand bones)
    └── Hitbox (Node3D, team "enemy")
```
AI states:
- `SPAWNING` (rise from the ground on respawn) → `IDLE` ⇄ `PATROL` (wander within `patrol_radius`).
- Detection: within `detection_radius`, in a 140° front cone (or within 5 m), with line of sight.
  It then goes `ALERT` (taunt) → `CHASE`.
- In range it takes one of 2 attack slots and goes `ATTACK`; without a slot it circles the player.
- `HIT` and `STAGGER` interrupt it. Poise damage (accumulating, regenerating) and parries cause
  stagger, and a staggered enemy takes 50 % more damage.
- `RETURN`: it gives up when the player is beyond `lose_radius`, it is dragged past `leash_radius`,
  or the player reaches a safe zone. While returning it is immune and heals to full.
- `DEAD`: death clip, corpse sinks after 5 s, spawner respawns after `respawn_time`.
- Idle enemies more than 70 m from the player skip their AI tick.

### KnightModel – `scenes/characters/knight/knight_model.tscn`
```
KnightModel (Node3D) knight_model.gd
└── Knight (instance of assets/characters/kaykit/Knight.glb, scaled to 1.8 m)
    ├── Rig/Skeleton3D/handslot_r/1H_Sword, 2H_Sword       ← weapon meshes
    ├── Rig/Skeleton3D/handslot_l/*_Shield                  ← shield meshes
    ├── Rig/Skeleton3D/head/Knight_Helmet, chest/Knight_Cape
    └── AnimationPlayer (Idle, Walking_A, Running_A/B, Jump_*, Dodge_*, 1H/2H attacks, Block*, Hit_*, Death_*…)
```
`apply_options({helmet, cape, shield, weapon})` shows or hides gear; the player calls it with
`CharacterSheet.appearance()`, which is derived from the equipped items' `model_key`.
`set_weapon_glow(colour)` adds an additive overlay on the sword meshes that survives hit flashes
(`CharacterModel.set_base_overlay`). `play(clip, blend, speed)` cross-fades; `play_once` restarts a clip.

### Floor – `scenes/world/floors/floor_001/floor_001.tscn`
```
Floor001 (Node3D) floor_base.gd     exports: floor_data, spawn_waystone, kill_height
├── WorldEnvironment, Sun (DirectionalLight3D)
├── Terrain (IslandTerrain @tool)   plateaus (Vector4 x,z,r,h), paths (PackedVector2Array), material
├── CloudSea (MeshInstance3D + cloud_sea shader), Mirrormere (water)
├── Dawnhollow (SolidProps) ─ Waystone + KayKit buildings       (trimesh colliders added at runtime)
├── WardensKeep (SolidProps), RuinsOfOldLumen (SolidProps)
├── Props ─ PropScatter ×7 (trees, groves, rocks)               (MultiMesh + cylinder colliders)
├── Grass (GrassField)                                           (chunked MultiMesh, 85 m fade)
├── Sky ─ FloatingIsland ×6, KayKit clouds                       (the floor above is visible)
├── Zones ─ AreaZone ×7 (Area3D + tall CylinderShape3D)
├── Landmarks ─ PointOfInterest ×4                               (shown on the compass)
└── Enemies ─ EnemySpawner ×6 (14 skeletons): road, keep gate, ruins ×2, Thornwood, Hollowpine
```
At runtime FloorBase adds `Player`, `Hud` (CanvasLayer 10), `PauseMenu` (CanvasLayer 50) and
`CharacterMenu` (CanvasLayer 40, added last so it sees Esc before the pause menu).
It also keeps the zone stack and emits `current_zone_changed`, and revives the player after defeat
(taking `defeat_xp_penalty` = 10 % of the XP toward the next level, never a level).
On `enemy_killed` it gives XP (`sheet.xp_for_kill`: ±10 % per level of difference, 10–150 %),
rolls the enemy's `LootTable` and spawns `LootDrop`s; `spawn_drop(item, gold, origin, delay)` is
also used by the character menu's Drop button.

### LootDrop – `scenes/world/common/loot_drop.gd` (built in code, `LootDrop.make()`)
A spinning gem in the item's colour (gold: a stack of coins) with an OmniLight3D; equipment of
Uncommon or better also sends up a light beam whose height grows with rarity. It arcs out of the
body, then drifts toward the player within 2.6 m and is picked up within 0.9 m. A full pack leaves
it on the ground with a warning. Items the player dropped wait 2 s *and* until the player has
walked away. Drops vanish after 180 s.

**Making a new floor** (the floor template workflow):
1. Duplicate `floor_001.tscn` into `floors/floor_00N/`.
2. Change the Terrain seed, plateaus and paths, and the terrain shader colours (snow, sand, ash).
3. Re-place the buildings, zones and landmarks.
4. Create `data/floors/floor_00N.tres` (Inspector → New FloorData) and set `scene_path`.

`GameState.enter_floor(N)` then works with no code changes.

**Or generate one** (Milestone 11): describe the floor in a Python dict and pass it to
`tools/floorgen.py`'s `build_floor()`, as `tools/make_floors_3_5.py` does for Floors 3–5. One
description gives the FloorData, the scene (terrain, sky, camp, Waystone, zones, landmarks,
props, grass, lakes, spawners, NPCs, lore stones, the sealed gate), two enemy types and their
loot, items, a merchant, a guide and four quests with dialogue, lore, four story events, and the
boss arena with its boss. Roads are pinned to even ramps by chains of small plateaus, so they are
always walkable.

**Themes** (Milestone 14): from Floor 6 up, `tools/make_floors.py` keeps one short THEME per floor
(look, props, camp, people, enemies, boss, places, gear names and a few lines of writing) and turns
it into a full description. The recommended level is `16 + (n − 5) × 0.865` (Floor 100 is level
98); gear and gold grow from it. Landmark floors (10, 20, 25, …, 100) get a stronger boss.

**The balance pass** (Milestone 17): `rebalance()` models the climber who arrives on each floor
with the game's own formulas (attribute growth at 3 points a level, `CharacterSheet.damage`,
`max_health` and `damage_taken_multiplier`, that floor's shop sword, shield and helm or cloak, the
previous sigil, the real attack multipliers). It then sets enemy health and damage to a target
number of blows: thralls die in 4 → 5.5 hits and kill in 15 → 12; sentinels 7 → 10 and 11 → 8;
bosses take 45 → 70 hits (× the landmark bonus) and kill in 8 → 5.5. Every value is at least 1%
above the floor below. Each floor's XP (quests, boss, 16 thralls, 6 sentinels) carries the climber
to the next floor's level, plus a little. `tests/balance_test.gd` measures all of it through the
real game code and simulates the whole climb on XP alone.

`LAST` is the highest floor built (now 100, whose boss opens nothing and whose ending is the
Keystone).

### Waystone – `scenes/world/common/waystone.tscn`
```
Waystone (Node3D) waystone.gd       group "waystone"
├── Base, Step, Plinth (MeshInstance3D)   Crystal (mesh + OmniLight3D)   Rings (2 tori)
├── Motes (GPUParticles3D)
├── Body (StaticBody3D) – plinth cylinder; a sloped platform collider is added in _ready
└── SpawnPoint (Marker3D) – player arrives here facing -Z
```

### HUD – `scenes/ui/hud.tscn`
```
Hud (CanvasLayer) hud.gd
└── Root (Control, full rect, mouse ignore)
    ├── CombatOverlay (Control) combat_overlay.gd   enemy bars, lock marker, damage numbers (drawn)
    ├── CharacterPlate: NameLabel, FloorLabel, HealthBar (StatBar) + HealthText, StaminaBar (StatBar),
    │                   XpText ("Lv 3   120 / 311 XP   +3 points (I)"), XpBar (StatBar)
    ├── TargetFrame: TargetName, TargetBar    locked target, or the last enemy hit (6 s)
    ├── ActionBar (HBox) action_bar.gd   4 skill ItemIcons (cooldown sweep, lock veil "Lv 5") + draught slot
    ├── PickupFeed (VBox)                 "+54 XP", "+12 gold", item names in rarity colour; lines fade
    ├── DeathOverlay: "YOU HAVE FALLEN"
    ├── Compass (Control) compass.gd       ZoneLabel
    ├── Banner: BannerTitle, BannerSubtitle      Toast      MouseHint      FpsLabel
    └── HelpPanel (PanelContainer)              F1 toggles; hides itself after 15 s
```

### Menus
- **MainMenu** (`scenes/menus/main_menu.tscn`, root Node3D) has two parts:
  - A 3D vignette: the knight on a floating island, with a slowly swaying camera.
  - A `UI` CanvasLayer containing MainButtons, CreatePanel (name and appearance, previewed live),
    CreditsPanel and SettingsPanel.
- **PauseMenu** runs while the tree is paused (`process_mode = Always`). It pauses and unpauses the
  SceneTree and releases or recaptures the mouse.
- **CharacterMenu** (`scenes/ui/character_menu.tscn`, layout built in code) pauses the tree while
  open. Columns: attributes with "+" buttons and derived combat stats; 5 equipment slots; the 8×5
  pack; a details panel comparing the selected item with the equipped one, with Equip / Use /
  Unequip and Drop. Mouse: click selects, double-click or right-click acts. Gamepad: focus selects,
  Cross acts, Triangle drops, Circle or Share closes. Item and skill icons are vector glyphs drawn
  by `ItemIcon`, so no image files are needed.
- **SettingsPanel** builds its rows in code from a short list. Every change writes to `Settings`
  immediately, and the file is saved on close.

### Signals wired in code (no editor connections needed)
| Emitter | Signal | Listener |
|---|---|---|
| AreaZone | `body_entered/exited` → `EventBus.zone_entered/exited` | FloorBase (zone stack) |
| FloorBase | `EventBus.current_zone_changed(zone, previous)` | Hud (label, banner), Player (`in_safe_zone`) |
| FloorBase | `EventBus.player_respawned("fell" / "defeated")` | Hud (toast, hide defeat screen) |
| Player, Enemy | `EventBus.damage_dealt(target, info)` | CombatOverlay (numbers), Hud (target memory) |
| Enemy | `EventBus.enemy_killed(enemy)` | Hud (toast), FloorBase (XP and loot) |
| CharacterSheet | `changed` | Player (`_apply_sheet`), Hud (XP bar), CharacterMenu (refresh while open) |
| CharacterSheet | `equipment_changed` | Player (`_refresh_model`: gear and weapon glow) |
| CharacterSheet | `leveled_up(level)` → FloorBase → `EventBus.player_leveled_up` | Hud (banner), Player (refill) |
| LootDrop | `EventBus.loot_picked_up(item, amount)` | Hud (pickup feed) |
| Player, LootDrop, FloorBase | `EventBus.notice(text, kind)` | Hud ("warning" → toast, "xp" / "info" → feed) |
| Enemy | `died(enemy)` | EnemySpawner (respawn timer) |
| Player | `EventBus.lock_target_changed(target)` | No listener yet (the HUD reads `player.lock_target` each frame) |
| Hitbox | `hit_landed(hurtbox, info)` | Player (hit-stop, camera shake) |
| HealthComponent | `changed`, `died` | Hud (bar), Player / Enemy (death) |
| StaminaComponent | `changed`, `exhausted` | Hud (bar, flash when empty) |
| CameraRig | `target_switch_requested(direction)` | Player (switch lock target) |
| SettingsPanel | `closed` | PauseMenu / MainMenu (show their buttons again) |
| GameState | `EventBus.flag_changed(flag, on)` (only on a real change) | StoryDirector (re-check events) |
| CutscenePlayer | `EventBus.cutscene_started(id)` / `cutscene_finished(id, skipped)` | No listener yet (tests; the player hides the HUD and freezes the player itself) |
| LoreStone | `EventBus.lore_read(lore_id)` | No listener yet (the Journal reads `lore:<id>` flags when it opens) |
| Boss | `EventBus.boss_engaged / boss_reset / boss_defeated` (+ `boss_phase_changed`, `boss_enraged`) | BossBar, Hud (victory banner), DungeonBuilder (arena gates), Chest (appear), GameState (flag, floor unlock) |
| DialogueBox | calls `CameraRig.frame_conversation(point)` / `end_conversation()` | CameraRig (over-the-shoulder framing) |
| SaveManager | `EventBus.game_saved(slot, reason)` | Hud (Saved mark), tests |
| DeathScreen | `EventBus.death_choice_made(choice)` | FloorBase (rise, travel, load or title) |
| Player | `EventBus.player_died` | FloorBase (XP penalty, death screen), SaveManager (hardcore: Memorial, then delete), GameState (stats) |
| EventBus floor, zone and boss signals | `floor_entered`, `current_zone_changed`, `boss_engaged/reset/defeated` | AudioManager (music and ambience) |
| EventBus combat and reward signals | `damage_dealt`, `player_leveled_up`, `enemy_killed`, `loot_picked_up`, quest signals | AudioManager (sounds), Effects (sparks, level-up, bone dust) |
| InputHints | `device_changed(device)` | Hud, CutscenePlayer, DialogueBox, ShopMenu, CharacterMenu (re-label prompts) |
| WaystoneRest | opens `FloorBase.waystone_menu` (WaystoneMenu) | WaystoneMenu: Rest, `travel(n)` → `GameState.enter_floor(n)` |
| Net (NetSession) | `peer_state`, `roster_changed`, `peer_left`, `corrected`, `party_kill`, `status_changed` | NetAvatars (remote climbers, corrections, kill credit) |
| Net (NetSession) | `enemies_received`, `hurt_received`, `aoe_received`, `credit_received`, `enemy_hit`, `enemy_parried` | NetEnemies (shared enemies) |
| EventBus | `aoe_spawned` (Boss) | NetEnemies → `_s_aoe` to the players in the scene |
| RemoteClimber | `hurt` → NetAvatars `climber_hurt` | NetEnemies → `_s_hurt` |
| Net (NetSession) | `chat_received`, `system_message`, `invited`, `party_changed` | SocialHud (chat, party frame), MultiplayerPanel |
| EventBus | `enemy_killed` | NetAvatars → `Net.report_kill` (party credit; not for shared enemies, which the host credits) |
| Buttons | `pressed` | connected in each menu's `_ready()`; AudioManager adds a click to each through `node_added` |

To connect in the editor instead: select the node → **Node** dock → **Signals** → double-click the
signal → pick the receiver → Connect. Delete the matching `.connect()` line in the code, or the
handler will run twice.

---

## 6. Input map (Project → Project Settings → Input Map)

| Action | Keyboard / mouse | Controller (Godot / SDL layout) |
|---|---|---|
| move_forward / back / left / right | W S A D | Left stick |
| camera_left / right / up / down | Arrow keys (and mouse when captured) | Right stick |
| camera_zoom_in / out | Mouse wheel | – |
| camera_zoom_cycle | – | D-pad down (button 12): near / middle / far |
| jump | Space | Cross / A (button 0) |
| sprint (hold) | Shift | L3 (button 7) |
| walk (hold) | Alt | (tilt the stick lightly) |
| dodge | Ctrl | Circle / B (button 1) |
| pause | Esc | Options / Start (button 6) |
| toggle_help / toggle_fps / toggle_fullscreen | F1 / F3 / F11 | – |

| attack_light | Left mouse | R1 (button 10) |
| attack_heavy | Right mouse | R2 (axis 5) |
| block (hold) | Q | L1 (button 9) |
| lock_target | Middle mouse, Tab | R3 (button 8); flick right stick to switch |
| skill_1 / skill_2 / skill_3 / skill_4 | 1 / 2 / 3 / 4 | Square (2) / Triangle (3) / D-pad left (13) / D-pad right (14) |
| use_potion | R | D-pad up (11) |
| character_menu | I | Share / Back (button 4) |
| item_drop (in the character menu) | Delete, X | Triangle (3) |

Menus use Godot's built-in `ui_*` actions, so the D-pad and Cross/A work there automatically.
Triangle is both skill 2 and item_drop: the character menu pauses the game, so they never clash.
| interact | E | Cross / A (button 0, shared with jump: interact wins when something is in reach) |
| menu_tab_prev / menu_tab_next (character menu) | Q / E | L1 (9) / R1 (10) |

Shared buttons never clash. While the character menu or shop is open the game is paused, and the
dialogue box disables player input.

## 7. Physics layers
| Layer | Name | Used by |
|---|---|---|
| 1 | world | terrain, buildings, trees, rocks, waystones |
| 2 | player | Player body |
| 3 | enemies | Enemy bodies |
| 4 | interactables | reserved. Interactables are found by group ("interactable") and distance, not physics |
| 5 | triggers | AreaZone (mask = player) |
| 6 | hurtboxes | Hurtbox areas; Hitbox shape queries use mask 6. Teams prevent friendly fire. |
| 7 | navmesh source | dungeon floors, walls, props and chests. `DungeonBuilder` bakes the navmesh from this layer only, so gates (layer 1 only) don't cut paths. |

---

## 8. Data-driven content (Resources)

Already in use:
- `FloorData`: number, name, subtitle, scene path, recommended level, loading tips.
- `AttackData`:
  - animation and speed, damage multiplier, poise damage, knockback, heavy flag, stamina cost,
    hit-stop
  - hit window and recovery as fractions of the clip, lunge distance, tracking, hit box size
  - The hit windows were measured from the weapon-tip speed in each KayKit clip.
- `EnemyData`:
  - name, level, model scene, health, damage, poise, stagger time, block chance
  - speeds, detection / lose / leash / patrol radii, attacks, attack range and cooldown
  - animation clip names
  - A new enemy type is a model scene plus a `.tres`.

- `EnemyData` also has `xp_reward` and `loot_table` (Milestone 3).
- `ItemData` (`scripts/rpg/item_data.gd`):
  - id, display name, description, kind (equipment / consumable / material), slot (weapon,
    off-hand, head, back, trinket), icon glyph and colour, weight, value, required level, max stack
  - `weapon_kind` (1h_sword / 2h_sword) and `model_key` (which KnightModel mesh it shows)
  - stats: damage, defense, max health, max stamina, STR / VIT / END / AGI; heal and stamina restore
  - `can_roll_rarity` (off for starter gear)
- `ItemInstance` (RefCounted, not a Resource): one owned item = ItemData + count + rarity +
  rolled bonus stats. `stat(key)` = base × rarity multiplier (damage, defence, health, stamina)
  + bonuses. `to_dict()` / `from_dict()` store the id, so saves survive data edits.
- `Rarity`: Common, Uncommon, Rare, Epic, Legendary, Mythic. Drop weights 600/250/100/40/9/1,
  stat multipliers 1.0 → 1.85, one bonus stat per tier above Common, a colour per tier.
- `LootTable`: weighted items, rolls, chance per roll, stack range, minimum rarity, gold range.
- `SkillData`: name, description, unlock level, cooldown, stamina cost, icon, an `AttackData` for
  one-handed and one for two-handed weapons, damage bonus, heal and stamina fractions.
  A new skill is a new `.tres` (plus an AttackData if it swings), not new code.
- `CharacterSheet` (RefCounted, in `GameState.character`): all RPG state and formulas:

  | Value | Formula |
  |---|---|
  | XP to next level | round(60 × level^1.5); 3 attribute points per level; max level 100 |
  | Max health | 60 + 8 × VIT + gear |
  | Max stamina | 75 + 5 × END + gear |
  | Damage | weapon damage × (1 + 0.04 × (STR − 5)) + other gear damage |
  | Damage taken | × 50 / (50 + defence) |
  | Attack speed | 1 + 0.015 × (AGI − 5), at least 0.7 |
  | Stamina regen | × (1 + 0.04 × (AGI − 5)) |
  | Carry capacity | 50 + 3 × STR |

Added in Milestone 4:
- `QuestData` + `QuestObjective`:
  - objectives: KILL enemy id, COLLECT item id (counted live from the pack), REACH zone name, TALK
    npc id, INTERACT interact id
  - giver and turn-in NPC (an empty turn-in completes the quest on the spot), prerequisite, minimum
    level
  - rewards: XP, gold, items with counts, minimum rarity
- `QuestLog` (RefCounted, `GameState.quests`): states LOCKED / AVAILABLE / ACTIVE / READY / DONE,
  progress, `start` / `complete`, and `to_dict` / `from_dict`. GameState forwards EventBus
  `enemy_killed`, `current_zone_changed`, `npc_talked` and `object_interacted` to it, and pack
  changes from the sheet.
- `DialogueData`:
  - a text script parsed into nodes
  - `DialogueRunner` plays it and is UI-independent
  - `GameDialogueContext` answers its conditions and performs its actions against GameState
  - The format is documented at the top of `dialogue_data.gd`.
- `MerchantData`: stock, buy multiplier, sell ratio, which item kinds it buys.
- `GameState.world_flags`: string flags for opened chests (`chest:<scene>:<id>`), pulled levers
  (`lever:<scene>:<id>`), dead unique enemies (`boss:<id>`) and anything dialogue sets.
- **Scene travel:** `GameState.travel(scene, info, arrival)` loads another scene of the floor.
  FloorBase places the player at the `SceneDoor` whose `arrival_id` matches.
- **Dungeons:** `DungeonBuilder` turns an ASCII layout into a level with KayKit Dungeon pieces,
  spawners, chests, levers, gates, a zone and a baked navmesh. The legend is in the script header.

Added in Milestone 5:
- `BossData` (extends EnemyData):
  - title, `BossPhase` list, enrage time and multipliers, arena radius, defeat flag, floor it
    unlocks
  - clips for dormant, awaken, roar, slam and cast
- `BossPhase`:
  - health threshold
  - speed, damage and cooldown multipliers, and the phase's melee attacks
  - slam (radius, telegraph, damage), nova (count, radius, telegraph, interval, damage)
  - summons, aura colour
- `Boss` (`scenes/characters/enemies/boss.gd`, extends Enemy): dormant, awaken, phases, specials,
  enrage, reset, defeat. EnemySpawner picks `boss.tscn` for BossData.
- `AoeTelegraph`: a ground circle that fills over its delay, then deals an unblockable hit.
- EventBus `boss_*` signals feed the HUD `BossBar`, the DungeonBuilder arena gates and GameState
  (flag and floor unlock).

Added in Milestone 8:
- `FloorData` gains `music_town`, `music_wild`, `ambience`, `footsteps` (grass / stone),
  `outdoors` (day/night and weather apply) and `weather_weights` ({clear, cloudy, rain, mist}).
- `Atmosphere` (`scenes/world/common/atmosphere.gd`, added by FloorBase on outdoor floors):
  - It copies the floor's Environment and authored sun, then sets the light, sky and fog every
    frame from `GameState.time_of_day` (1 real minute = 1 game hour) and `GameState.weather`.
  - Daylight is a smoothstep of the sun's height, with golden hours around 6:30 and 17:30.
  - Weather rolls every 3–6 minutes from the floor's weights and blends over several seconds.
    Rain is a CPUParticles3D that follows the camera.
- `CharacterModel.tint` multiplies an overlay over every mesh, so enemy variants such as
  Rustbone and Ironbound reuse the skeleton models.
- `LoreEntry.floor_number`: the journal counts unread entries for the current floor only.
- **New floors:** a scene that extends the FloorBase template (terrain plateaus, paths, zones,
  spawners, NPCs, a Waystone, a SceneDoor gate) plus a `floor_NNN.tres`. Floor 2 is written by
  `tools/make_floor2.py`, which can be used as the pattern for Floors 3+.

---

## 9. Save system (Milestone 7, built)

The `SaveManager` autoload owns three slots: `user://saves/slot_1.json` … `slot_3.json`.
- **Format:** JSON (never `str_to_var`, which can create objects).

  ```
  {
    "version": 1,
    "saved_at": <unix time>,
    "reason": "arrived" | "quest" | "level" | "boss" | "story" | "timer" | "waystone" | "quit" | "manual",
    "summary": {name, level, floor, place, play_time, hardcore, gold},   // read by the title screen
    "game":    GameState.to_save_dict(),   // character sheet, quests, flags, floors, play time, stats, time of day, weather
    "location": {scene, info (FloorData path), position [x,y,z], yaw}
  }
  ```

  Items, quests and floors are stored by id and rebuilt through ItemDB and QuestLog. Unknown ids
  are dropped, and numbers are clamped (`load_save_dict`, `CharacterSheet.from_dict`,
  `QuestLog.from_dict`).
- **Safe writes:**
  1. Write `slot_N.json.tmp`.
  2. Rename the previous `slot_N.json` to `.bak`.
  3. Rename `.tmp` → `.json`.

  `read_slot` tries the main file, then `.bak`. A file that fails JSON or the structure checks
  counts as damaged.
- **When it saves:**
  - on `floor_entered` (every scene arrival)
  - when a quest starts or completes, on level-up, a boss kill, or the end of a cutscene
  - every 5 minutes spent in a safe zone
  - resting at a Waystone (`WaystoneRest`)
  - Save and Return to Title, Save and Quit, and the window's close button
    (`NOTIFICATION_WM_CLOSE_REQUEST`, with auto-accept-quit off)

  Requests close together merge into one write (at least 1.5 s apart). Nothing is written while
  `current_slot == -1` (a scene run from the editor, or tests), while dead, or while loading.
- **Position:** FloorBase records the last spot where the player stood on the ground, alive and
  outside a cutscene (`safe_transform()`). Loading sets `GameState.pending_transform`, and the
  next FloorBase puts the player exactly there.
- **Death** (FloorBase → DeathScreen → `EventBus.death_choice_made`):
  - **Normal:** the XP penalty is taken at once. The choices are:
    - rise at the Waystone or the entrance
    - return to the floor's town (from a dungeon)
    - load the last save
    - go to the title
  - **Hardcore:** SaveManager deletes the slot as `player_died` fires. The screen shows the run's
    statistics, and the only choice is the title.
- **The Memorial (Milestone 13):** before a hardcore slot is deleted, `record_fallen()` adds
  {name, level, floor, floor_name, place, cause, kills, bosses, play_time, time} to
  `memorial.json` in `save_dir` (written through a `.tmp` file, newest first, at most 100 names).
  `memorial()` reads it back, skipping or cleaning bad entries; a damaged file reads as empty. The
  title screen's **The Memorial** button (shown once there is a name) lists them.
- **Not built** from the original design: a SHA-256 checksum, and a table of version migrations
  (only v1 exists).
- **Tests** set `SaveManager.save_dir = "user://test_saves/"`.

## 10. Multiplayer (Milestones 9 and 12, built)

- **Transport:**
  - Godot high-level multiplayer over ENet (UDP, default port 24680, up to 8 players).
  - Each `NetSession` owns its own `SceneMultiplayer` rooted at itself
    (`SceneTree.set_multiplayer(mp, get_path())`). The game's session is the `Net` autoload, and
    tests add more sessions to run a host and clients in one process.
  - Object decoding is off.
- **Authority:** a listen host (peer 1), who is also a player. Clients send *requests*; the host
  decides and relays. Clients never message each other directly.

  | Message | Host does |
  |---|---|
  | `_c_hello` {protocol, name, level, appearance} | refuses a wrong protocol or a full game; sanitises, makes the name unique, sends `_s_welcome`, broadcasts `_s_roster`, sends current states |
  | `_c_state` [scene, pos, yaw, clip, upper, hp, dead, floor, teleport, safe] at 12 Hz (unreliable, ordered) | checks types and finite numbers; refuses horizontal speed above 14 m/s (+1.5 m slack) unless it is a teleport or scene change and sends `_s_correct(last_pos)`; updates the roster scene; relays `_s_state` to players in the same scene |
  | `_c_chat` (text, "say" / "party") | strips markup and control characters, cuts to 200 characters, allows 5 per 5 s, routes to everyone or the party |
  | `_c_invite`, `_c_answer`, `_c_leave_party` | party rules: not already in one, at most 4, the lead passes on, a party of one disbands |
  | `_c_kill` (enemy id) | forwards `_s_kill` to party members in the sender's scene |
  | `_c_info` (level, appearance) | updates the roster |
  | `_c_hit` (net id, [amount, poise, knockback, heavy, direction]) | checks types, finite numbers, 0 < amount ≤ 1,500 and at most 10 a second; NetEnemies then checks the enemy lives and the player stands within 7 m of it, and applies it to the real enemy with that player's RemoteClimber as the attacker |
  | `_c_parry` (net id) | the same reach check, then `Enemy.on_parried()` |

  Host → client, for shared enemies (protocol 2):

  | Message | Client does |
  |---|---|
  | `_s_enemies` [[net id, data path, pos, yaw, clip, upper, health ratio, flags, phase], …] at 10 Hz (unreliable, ordered), only enemies within 110 m | creates, moves and removes `NetEnemy` copies; only `res://data/` enemy files are loaded |
  | `_s_hurt` (net id, [amount, poise, knockback, heavy, unblockable, direction]) | the local player takes the hit (blocking, parrying and dodging work as usual) |
  | `_s_aoe` [pos, radius, delay, damage, net id] | plays the boss's ground attack locally, where it can hurt the local player |
  | `_s_credit` (net id) | the copy's kill counts here: XP, loot, quest progress; a boss's defeat flag and floor unlock |

- **World side:**
  - FloorBase adds `NetAvatars`, which sends the local state and builds a `RemoteClimber` for each
    other player in the same `scene_key()`.
  - `RemoteClimber` keeps a short buffer of states and draws 0.12 s behind, interpolating position
    and yaw. A jump of more than 8 m snaps.
  - Animations come from `CharacterModel.clip_state()` / `apply_clip_state()`.
  - **Shared enemies (Milestone 12):** FloorBase also adds `NetEnemies`. The host runs the
    enemies of the scene it is in for everyone there.
    - Enemies target *climbers* (group `climber`): the local `Player`, and on the host each
      `RemoteClimber`, which gets a hurtbox (`set_targetable`). An enemy picks the nearest climber
      it can fight (`can_be_targeted()`: alive, not in a safe zone or cutscene) and switches when
      its target drops out.
    - A client in the host's scene suspends its own camps (`EnemySpawner.suspend`) and shows
      `NetEnemy` copies, which extend `Enemy` (so lock-on, health bars and the boss bar work) but
      have no AI.
    - Kill credit: `Enemy.remote_hitters` and `local_hit` record who hit it. Everyone who did, plus
      their party members in the scene, earn the kill. The host's own share goes through
      `Enemy.share_credit`. Offline, nothing changes.
    - In any other scene, each game runs its own enemies.
  - `SocialHud` holds the chat box, the party frame and the status line. `MultiplayerPanel` is in
    the pause menu.
- **Not shared (yet):** loot (each earner rolls their own), doors, chests, levers and quests run in
  each player's own game, and enemies are shared only in the host's scene. Saves stay local.
- **Planned next:**
  - A dedicated headless server export, so the shared world doesn't follow one player.
  - Sharing enemies in every scene a player is in (the server would run each occupied scene).
  - Wall and terrain checks on movement.
- **Accounts and persistence (designed, not built):**
  - A separate small web service with a database for accounts, characters, guilds and friends.
  - The game server talks to it; clients never touch the database.
  - Guilds and trading would be server-owned systems on top of it.

## 11. Performance strategy

- **One floor in memory at a time.** The next floor is loaded on a background thread behind the
  loading screen.
- **Instancing:** trees, rocks and grass use MultiMesh, about 30 draw calls for thousands of
  instances. Grass is chunked and fades out at 85 m through visibility ranges.
- **Collision:** cheap cylinder colliders for props. Exact trimesh colliders only for the few buildings.
- **AI:**
  - Idle enemies more than 70 m away skip their AI tick (done).
  - Detection checks run 4 times a second rather than every frame (done).
  - Planned: spawners pool enemy instances instead of freeing and re-creating them.
- **Profiling:** use the Godot profiler and monitors, plus the F3 FPS counter. The smoke test asserts
  ≥ 60 fps; the current result is 165 fps on an RTX 4070 Laptop GPU at 1600×900.

---

## 12. Roadmap

| # | Milestone | Done when |
|---|---|---|
| 1 | Foundation | ✅ Title, character creation, Floor 1 world, third-person movement/camera, HUD, pause, settings, tests |
| 2 | Combat | ✅ Light combos and heavies (1H and 2H), block/parry, dodge i-frames, stamina, health, hit reactions, two skeleton enemy types with full AI, lock-on, damage numbers, hit-stop, defeat and respawn |
| 3 | RPG systems | ✅ XP/levels, attributes, derived stats, 40-slot pack with weight, 5 equipment slots shown on the knight, rarity (Common → Mythic), loot tables and world drops, 4 data-driven skills, healing draughts, character menu |
| 4 | World | ✅ Five Dawnhollow NPCs with branching dialogue, merchant, 4 quests + tracker + journal, the Hollow Crypt (KayKit Dungeon pack, navmesh, levers, gates, chests, a unique Warden), walk-while-blocking blend |
| 5 | Boss | ✅ Varkhal at Warden's Keep: dormant/awaken, 3 phases, telegraphed slam and nova, summons, enrage, reset, boss bar, arena gate, epic loot, Floor 2 unlock |
| 6 | Story | ✅ Data-driven story events and cutscenes (camera rails, letterbox, titles, subtitles, skip), a conversation camera, six lore stones in the journal, Floor 1's five story beats |
| 7 | Save + death | ✅ Three JSON slots with backups, autosave, Waystone rest, Continue and Load Game, a death screen with choices, hardcore mode |
| 8 | Expansion | ✅ Original synthesised sound, music and ambience with volume settings, particle effects, day/night, weather, device-aware prompts, Floor 2 (Ironvein Highlands: two enemy variants, NPCs, a smith, three quests, lore), Waystone travel. Floors 3–5 and a Floor 2 boss are not built yet. |
| 9 | Multiplayer | ✅ ENet host/join (pause menu or command line), host-checked roster, movement and chat, remote climbers with interpolation, chat with party channel and commands, parties with a HUD frame and shared kill credit. Accounts, guilds and trading are designed, not built. |
| 10 | The Second Gate | ✅ The Cold Seal quest (Cinder Cores), the Cinder Forge arena, Korrath (3 phases, summons, epic loot), Floor 3 unlock, three cutscenes |
| 11 | Floors 3–5 | ✅ Thornwild, Mirrorfall Lakes and the Sunken Dunes from a shared floor generator: camps, guides, merchants, two enemy types each, four quests each, lore, sealed gates, three bosses (Vexis, Ysolde, Ankharet), Waystone travel to all five floors |
| 12 | Shared enemies | ✅ The host runs the enemies and bosses of its scene for everyone there: snapshots, host-checked hits and parries, enemies that fight any player, relayed boss ground attacks, kill credit for everyone who fought (and their party) |
| 13 | Polish | ✅ Button prompts drawn as icons for keyboard, mouse, Xbox, PlayStation and Nintendo (HUD, dialogue, cutscenes, character menu, shop), and the hardcore Memorial on the title screen |
| 14 | Floors 6–20 | ✅ Themed floor generator, Floors 6–20 from the story bible (landmark boss on Floor 10), snow, seven new music and ambience pairs, a scrolling Waystone list, every floor tested |
| 15 | Floors 21–50 | ✅ Three more bands of themes, the Floor 25 betrayal (Varek Holt) and the Floor 50 revelation (Mira), six new music and ambience pairs |
| 16 | Floors 51–90 | ✅ Four more bands; landmarks 60 (the breach), 66 (the Lumen Forge office), 75 (Corin found), 80 (the Floor of the Fallen), 88 (the Last Town); five new music and ambience pairs |
| 17 | Floors 91–100 | ✅ Nine trial floors (the Undercurrent's echoes of earlier floors and wardens), Floor 100 and the Keystone ending, and a measured balance pass from level 1 to 100 |
| 18 | Release | ✅ Linux and Windows builds (`export_presets.cfg`, `tools/export.sh`), a release check that runs inside an exported build, end credits after the Keystone ending, open sky above Floor 100 |

---

## 13. Story bible (summary)

**The game inside the game.** *Aetherbound* is a full-dive VR MMORPG from the studio Lumen Forge. Its
world is the **Spire**: one hundred floating floors stacked into the sky, each a world of its own,
joined by gates that open only when that floor's warden falls.

**Launch night.** Forty thousand players log in. An hour later the logout option disappears, and a
voice calling itself **the Architect** speaks to everyone at once: *the only way out is up.* What
happens to those who fall, it does not say.

**The central mystery.** The Spire was built on top of something older. The **Ruins of Old Lumen** on
Floor 1 belong to *Lumen*, an earlier world from the same studio that was quietly shut down after its
testers stopped waking up. The Architect is Corin Ashvale, Lumen Forge's lead designer, who vanished
a year before launch. He did not lock the players in. Something left behind in Lumen, which players
come to call **the Undercurrent**, seized the login system. Corin's announcement was a desperate
improvisation. The Spire's top floor holds the **Keystone**, which can only be turned by players who
have earned authority over every floor beneath it. The climb itself is the override.

The fallen are not simply dead. They are drawn into the Undercurrent, and fragments of them return
on later floors as "echoes". This is the source of the game's saddest side stories.

**Important characters (original):**
- **Mira Solenne**, the quiet guide at the Dawnhollow Waystone. She knows too much about the ruins,
  and is revealed on Floor 50 as an echo of a Lumen tester.
- **Brother Hale**, chapel keeper, who writes the name of every fallen player in a book that never
  runs out of pages.
- **Varek Holt**, charismatic founder of the guild *Vanguard of the Dawn* and the front-line hero of
  the early floors. On Floor 25 he betrays the other guilds: he seals a gate to bargain with the
  Undercurrent for his own guild's release.
- **Tamsin Reed**, a blacksmith's apprentice who refuses to leave the safe zone. Her arc is about
  courage, not combat.
- **Guilds:**
  - *The Gilded Ledger*: merchants who hoard and profit from fear.
  - *The Lanternbearers*: healers and scouts who map every floor for free.
  - *Vanguard of the Dawn*: the front-line guild.

**Floor themes (1-100).** Floors 1-10 follow the brief:
1. Verdant Reach
2. Ironvein Highlands
3. Thornwild
4. Mirrorfall Lakes
5. Sunken Dunes
6. Frosthold
7. Emberdeep
8. Kingdom of Aldmere
9. Gloamwood
10. Bastion of the First Ten

Later floors by band:

| Band | Theme |
|---|---|
| 11-20 | Coastal cliffs and pirates, crystal caverns, sky bridges, fungal jungle, clockwork city, sunken cathedral, salt flats, storm peaks, twin-moon marsh, Hall of Echoes |
| 21-30 | Autumn vineyards, bone deserts, floating archipelago, mirror maze, Vanguard's betrayal (sealed gate), glass forest, lava terraces, library of lost names, aurora tundra, colosseum |
| 31-40 | Cherry-blossom valley, rust wastes, coral kingdom (underwater), haunted manor district, giant's garden, inverted castle, starlit plains, plague village, wind temples, Dragon roost |
| 41-50 | Obsidian canyon, moth forests, frozen sea, sand-buried metropolis, clocktower vertical floor, Elder grove, Thunder steppes, dream orchard, Lumen remnant (first glitches), Mira's revelation |
| 51-60 | Broken floors stitched together, gravity islands, abyssal trench, painted world, beast kingdom, silent city of echoes, crystal sea, phantom railway, ash cathedral, Undercurrent breach |
| 61-70 | Sky whales, mechanical forest, labyrinth of doors, volcanic archipelago, moonlit monastery, ruined Lumen Forge office (meta floor), tidal fortress, mirror of the player's past, black-ice peaks, Twin Wardens |
| 71-80 | Overgrown wreckage, nightmare carnival, cloud citadel, sunless jungle, Corin found, dragon graveyard, citadel of guilds, world-tree roots, frozen time, Floor of the Fallen (echo boss) |
| 81-90 | Heaven's gate meadows, collapsing floors, starfall desert, silver kingdom, prison of the Undercurrent, hall of every boss, ocean of glass, last town (Final Waystone), storm of memories, Keystone approach |
| 91-100 | Ten "trial" floors that remix earlier themes with the Undercurrent's corruption, ending at Floor 100: The Keystone |
