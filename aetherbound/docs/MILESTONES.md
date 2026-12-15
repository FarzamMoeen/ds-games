# Milestone record

## ✅ Milestone 1 – Foundation (complete)

### Completed features
- **Godot 4.7 project:**
  - input map for keyboard, mouse and controller
  - named physics layers
  - custom fantasy UI theme with the Cinzel title font
  - four autoloads
- **Title screen:**
  - 3D vignette of the knight on a floating island above a sea of clouds
  - buttons: Begin the Ascent, Settings, Credits, Quit
  - full controller navigation
- **Character creation:**
  - name, helmet on/off, cape on/off, arming sword or greatsword, four shield styles or none
  - a live preview on the title-screen knight
  - the prologue text
- **Loading screen:** threaded scene loading with floor title, subtitle, progress bar and a random lore tip.
- **Floor 1 – The Verdant Reach:**
  - a 380 m floating island whose cliffs drop into a sea of clouds
  - the town of Dawnhollow (Waystone, chapel, market, tavern, blacksmith, houses, watchtowers, windmill)
  - Warden's Keep on the northern hill
  - the Ruins of Old Lumen
  - Mirrormere lake
  - two forests, lone trees, rocks, about 100,000 grass tufts swaying in the wind
  - dirt paths linking the areas
  - neighbouring floating islands, with the floor above visible in the sky
- **Player:**
  - third-person, camera-relative movement
  - walk (Alt or a light stick tilt), run, sprint (Shift / L3)
  - jump with coyote time and input buffering
  - dodge roll
  - smooth turning, animation blending (idle, walk, run, sprint, jump start/air/land, roll)
- **Camera:**
  - mouse (click to capture) or right-stick orbit, wheel / D-pad zoom
  - spring-arm collision, so it never clips through walls or terrain
  - small FOV kick while sprinting
- **HUD:**
  - character name and floor
  - MMO compass with cardinal points and landmarks with distances
  - current zone with Safe Zone / Danger status
  - zone and floor title banners, including "You have left the safe zone"
  - notification toasts
  - controls help (F1), FPS (F3), mouse-capture hint
- **Pause menu:** Resume, Settings, Return to Title, Quit. It pauses the world and frees the mouse.
- **Settings:** mouse and controller sensitivity, FOV, invert Y, fullscreen, V-Sync, FPS display.
  They are saved to `user://settings.cfg` and applied at startup.
- **Falling off the floor:** players who fall off the island are caught below and returned to the
  Waystone with a message. In hardcore mode (Milestone 7) this becomes a death.
- **Reusable floor building blocks:**
  - `IslandTerrain` (@tool, shows in the editor)
  - `PropScatter` (@tool, MultiMesh)
  - `GrassField`, `FloatingIsland`, `AreaZone`, `Waystone`, `PointOfInterest`, `SolidProps`
  - `FloorBase`, and `FloorData` resources

### Files
See `docs/ARCHITECTURE.md` §3 for the full tree. Milestone 1 created:
- **Config:** `project.godot`, `icon.svg`
- **Autoloads:** `autoload/*.gd` (4)
- **Data:** `scripts/data/floor_data.gd`, `data/floors/floor_001.tres`
- **Characters:** `scenes/characters/knight/knight_model.{tscn,gd}`, `scenes/characters/player/{player.tscn, player.gd, camera_rig.gd}`
- **Menus:** `scenes/menus/main_menu.{tscn,gd}`
- **UI:** `scenes/ui/{hud, compass, pause_menu, settings_panel, loading_screen}.*`, `scenes/ui/aether_theme.tres`
- **World:** `scenes/world/common/*` (10 scripts, plus `waystone.tscn`), `scenes/world/floors/floor_001/floor_001.tscn`
- **Shaders:** `shaders/*.gdshader` (4)
- **Tests:** `tests/smoke_test.{tscn,gd}`, `tests/flow_test.{tscn,gd}`
- **Assets:** `assets/` (KayKit CC0 models, Cinzel OFL font, licences included)

### How to run
```bash
cd aetherbound
godot --path . --import      # first time only: imports assets (about 1 minute)
godot --path .               # play
godot -e --path .            # open in the editor
```

### How to test
Automated (exit code 0 = pass):
```bash
godot --path . res://tests/smoke_test.tscn                 # 28 checks: menu, movement, jump, dodge, zones, fall, pause (+ fps ≥ 60 with a GPU)
godot --path . res://tests/smoke_test.tscn -- --shots=/tmp/shots   # also saves 11 screenshots
godot --path . res://tests/flow_test.tscn                  # 9 checks: title → create → load → floor → pause → title
godot --headless --path . res://tests/smoke_test.tscn      # same checks without a window (no fps check)
```
Manual checklist:
1. On the title screen, use the D-pad or arrows to move between buttons. Begin the Ascent opens
   character creation. Toggle the helmet and cape and change the weapon and shield: the knight
   updates live, and the greatsword greys out the shield choice.
2. Enter the Spire. The loading screen shows a lore tip, then the floor banner appears. You stand at
   the Waystone in Dawnhollow, and the zone label reads "Dawnhollow · Safe Zone".
3. Click once to capture the mouse, then look around. Hold Shift to sprint (the FOV widens), hold Alt
   to walk, press Space to jump and Ctrl to roll. On a controller: left stick, right stick, L3,
   Cross and Circle.
4. Follow the dirt path north out of town. The "You have left the safe zone" banner appears, and the
   compass shows Warden's Keep and Old Lumen with their distances.
5. Walk off the island edge. You fall into the clouds and return to the Waystone with a message.
6. Press Esc or Options to pause. Open Settings and change the sensitivity and FOV: it applies as you
   drag. Return to Title.
7. F11 toggles fullscreen, F3 shows FPS and F1 shows the controls help.

### Test results (2026-12-03, RTX 4070 Laptop GPU, 1600×900)
- **Smoke test:** 28/28 pass (plus the fps check on the GPU). Flow test: 9/9 pass, both on the GPU and headless.
- **Frame rate:** 165 fps at the Waystone (V-Sync off in the test window), 90-165 fps elsewhere.
- **Floor 1 build time:** about 1.6 s (generated behind the loading screen).

### Known issues / limitations
- **No step-up:** the character can't climb vertical ledges taller than about 0.3 m, such as
  building doorsteps. Slopes up to 48° are fine. A step-up check is planned with the M2 controller work.
- **Controller not tested on hardware:** no controller was connected during testing. Pad support
  relies on the input map and Godot's SDL controller database (DualShock 4 is supported there).
- **Alt to walk:** some Linux desktops grab Alt+mouse for window dragging. Rebind `walk` in Project
  Settings → Input Map if that happens.
- **Limited customization:** only the gear on the KayKit Knight can be changed. More body types and
  classes can come from the other KayKit Adventurers (Barbarian, Mage, Rogue), which use the same
  rig and animations.
- **Grass in the editor:** grass is generated only at runtime, so the editor viewport shows the
  terrain and trees but no grass.
- **Buildings:** they are closed models, so interiors are not enterable yet (Milestone 4 adds
  interior scenes).
- **Not yet built (by design):** day/night cycle, weather, sound and music, which are planned for
  Milestone 8.

---

## ✅ Milestone 2 – Combat (complete)

### Completed features
- **Light combos:**
  - Arming sword: Rising Slash → Sweeping Cut → Driving Thrust.
  - Greatsword: Cleaving Arc → Pommel Lunge → Whirlwind (the spin hits all around).
  - A press during a swing is buffered and chains when that swing's hit window closes; the
    combo also continues if pressed within 0.35 s of the previous attack ending.
- **Heavy attacks:** Overhead Chop and Sundering Blow. They hit about 2.4–3.2× a light attack,
  break enemy guards and deal high poise damage.
- **Hit timing:** every hit window was measured from the weapon-tip speed in the KayKit animation.
  Hits land when the blade visibly connects, and each enemy is hit at most once per swing.
- **Aiming:** attacks lunge forward and track the target during the wind-up. Without a lock they
  snap to the nearest enemy within 4 m in the direction you push (soft lock).
- **Stamina:**
  - costs: attacks 12–32, dodge 22, sprint 14/s, blocking per point of damage
  - regenerates after 0.7 s; empty stamina refuses the action and flashes the bar
  - after running dry, sprint waits until the bar is 30 % full again
- **Blocking and parrying (hold Q / L1):**
  - The guard covers a 140° front cone. Shields let 10 % of the damage through; the swords let
    30 % through.
  - Raising the guard within 0.2 s of a hit parries it: no damage, and the attacker is staggered.
  - Running out of stamina while blocking breaks the guard and leaves you open.
- **Dodge roll:** invulnerable for the first 0.32 s. While locked on, the roll goes in any direction
  with the matching animation (forward / back / left / right).
- **Taking hits:** flinch with knockback, a red flash and camera shake.
- **Defeat:** "YOU HAVE FALLEN" screen, then you wake at the Waystone with full health. Normal
  mode only; hardcore comes in Milestone 7.
- **Lock-on (Tab / middle mouse / R3):**
  - targets the visible enemy nearest the screen centre
  - the camera keeps both of you in view, with a shoulder offset
  - movement strafes with strafe / backwards animations
  - a sideways mouse or stick flick switches target; the lock moves on when the target dies
- **Two enemy types** from KayKit Skeletons (CC0), both data-driven (`EnemyData`):

  | | Hollow Thrall | Hollow Sentinel |
  |---|---|---|
  | Level | 1 | 3 |
  | Health | 55 | 120 |
  | Weapon | rusty blade (slash, stab) | bone axe and shield (chop, sweep) |
  | Notes | fast | blocks 35 % of light hits from the front; heavy attacks break its guard |

- **Enemy AI:**
  - idle and patrol; notices the player by sight in a front cone, or anywhere within 5 m
  - taunts, chases, then attacks
  - only 2 enemies swing at once; the others circle
  - flinches, and is staggered by poise damage or a parry; staggered enemies take 50 % more
    damage, shown as a gold number
  - gives up when you get away or reach a safe zone, then walks home, immune, and heals
  - death animation, corpse sinks, respawns 45 s later by rising from the ground
- **Floor 1 camps:** 6 camps with 14 skeletons:
  - the north road
  - Warden's Keep gate
  - two at the Ruins of Old Lumen
  - Thornwood
  - Hollowpine

  Dawnhollow stays a true safe zone: enemies won't follow you in, and nothing can damage you there.
- **HUD and feel:**
  - your health bar (with a damage trail) and stamina bar
  - target frame (name, level, health)
  - health bars over enemies that are fighting or hurt
  - animated lock-on marker
  - floating damage numbers ("Blocked", "Parry!", "Dodged", "Guard broken", critical "!")
  - kill notifications, hit-stop freeze frames, camera shake

### Files
- **New:**
  - `scripts/combat/{attack_data, damage_info, health_component, stamina_component, hitbox, hurtbox, hit_stop}.gd`
  - `scripts/data/enemy_data.gd`
  - `data/attacks/*.tres` (12), `data/enemies/{skeleton_warrior, skeleton_minion}.tres`
  - `scenes/characters/common/character_model.gd`
  - `scenes/characters/enemies/{enemy.gd, enemy.tscn}`
  - `scenes/characters/enemies/skeleton/{skeleton_model.gd, skeleton_warrior_model.tscn, skeleton_minion_model.tscn}`
  - `scenes/world/common/enemy_spawner.gd`
  - `scenes/ui/{stat_bar, combat_overlay}.gd`
  - `tests/combat_test.{gd,tscn}`
  - `assets/characters/kaykit_skeletons/` (CC0, licence included)
- **Modified:**
  - `project.godot`: 4 input actions, physics layer 6 "hurtboxes"
  - `autoload/event_bus.gd`
  - `scenes/characters/player/{player.gd, player.tscn, camera_rig.gd}`
  - `scenes/characters/knight/knight_model.gd`: now extends CharacterModel
  - `scenes/world/common/floor_base.gd`: zone stack, defeat/revive, runtime scene loading
  - `scenes/ui/{hud.gd, hud.tscn}`
  - `scenes/world/floors/floor_001/floor_001.tscn`: Enemies node with 6 spawners
  - docs

### How to test
```bash
godot --path . res://tests/combat_test.tscn      # 61 checks (add: -- --shots=DIR for 7 screenshots)
godot --path . res://tests/smoke_test.tscn       # Milestone 1 checks still pass
godot --path . res://tests/flow_test.tscn
```
The combat test covers:
- the camps on Floor 1
- the 3-hit combo, heavy attack, stagger and critical hits, stamina limits, killing an enemy
- lock-on, switching, auto-switch on death, strafing
- enemy detection, chase and attack
- blocking a real attack, parry, dodge invulnerability
- an enemy blocking and having its guard broken
- the greatsword combo and its spin hitting behind you
- safe-zone protection, and defeat and respawn

Manual checklist:
1. Leave Dawnhollow on the north road. Two or three Hollow Thralls patrol about 80 m out. Walk
   toward one: it taunts, then runs at you.
2. Press Tab (or R3) to lock on. Strafe around it, then attack with Left click / R1 three times
   for the combo.
3. Hold Q (L1) as it winds up. Raise the guard just before the blow lands to parry ("Parry!"),
   then punish the stagger for gold critical numbers.
4. Roll through a swing with Ctrl (Circle) and watch for "Dodged".
5. Go up to the Keep gate and fight the shielded Hollow Sentinels. Light attacks get blocked;
   Right click / R2 heavy attacks break the guard.
6. Run back into Dawnhollow during a fight. The enemies turn back, and "Protected" shows if
   anything hits you.
7. Let them defeat you: the defeat screen appears, then you wake at the Waystone.

### Test results (2026-12-06)
- **Headless:** combat test 61/61, smoke test 28/28, flow test 9/9, no errors or leak warnings.
- **Windowed run:** all checks pass; screenshots were reviewed for weapon attachment, scale, HUD,
  lock marker and defeat screen.
- **Not measured: frame rate.** The NVIDIA driver currently fails to load on this machine (kernel
  and driver versions don't match after a system update), so Godot fell back to the Intel UHD iGPU,
  which ran at about 15–22 fps. That is also why the Milestone 1 smoke test's fps check and its
  sprint-speed check (which needs a steady frame rate) failed in that windowed run. Both pass
  headless. Fix the driver by rebooting (or reinstalling the matching NVIDIA driver), then rerun
  `smoke_test` windowed to recheck.

### Known issues / limitations
- **Blocking while moving:** the guard pose is a full-body animation, so the legs don't walk while
  you move with the shield up (they slide). A proper fix needs upper/lower-body blending with an
  AnimationTree. Milestone 3 did not get to it; it is still open (see Milestone 3 known issues).
- **Enemy pathing:** enemies steer straight at the player and slide around obstacles. There is no
  navmesh, so they can get stuck behind a ruin wall until they give up. Floor 1 is open enough for
  this; navigation meshes come with the Milestone 4 dungeon.
- **No air attacks.** Attacking while jumping does nothing.
- **Lock-on target switching** with a mouse needs a quick sideways flick of about 90 px; it is not
  rebindable yet.
- ~~No XP or loot yet.~~ Done in Milestone 3.
- **Engine quirk (worked around):** in Godot 4.7, a `const preload()` inside a script that is
  itself loaded on a background thread leaks one object at exit. FloorBase and EnemySpawner
  therefore load their scenes at runtime with `load()`.
- **No combat sounds** (Milestone 8 audio).

---

## ✅ Milestone 3 – RPG systems (complete)

### Completed features
- **Character sheet** (`CharacterSheet`, kept in `GameState.character`): every RPG number lives
  here and is plain data, ready for saving in Milestone 7 (`to_dict()` / `from_dict()`, tested
  through JSON).
- **XP and levels:**
  - Kills give XP: Hollow Thrall 18, Hollow Sentinel 45, ±10 % per level of difference
    (10–150 %). "+54 XP" appears in the pickup feed.
  - The curve is round(60 × level^1.5): 60 XP for level 2, 170 for level 3, 480 for level 5.
    Max level 100.
  - A level-up shows a "LEVEL N" banner, refills health and stamina, and grants 3 attribute points.
  - Defeat costs 10 % of the XP toward the next level (never a level), with a "Lost N XP" message.
- **Attributes** (start at 5): Strength (weapon damage +4 % per point, carry weight), Vitality
  (+8 health), Endurance (+5 stamina), Agility (attack speed +1.5 %, stamina regen +4 %).
- **Derived stats:** max health, max stamina, damage, defence (damage taken × 50 / (50 + defence)),
  attack speed, stamina regen, carry capacity. The full table is in ARCHITECTURE §8.
- **Items:** 19 original items as data (`data/items/*.tres`):
  - weapons: Traveler's Arming Sword, Dawnhollow Militia Blade, Lumen Sabre, Climber's
    Greatsword, Warden-Breaker
  - shields: Pinewood Buckler, Crested Kite, Tower Pavise, Thornback Shield (one per KayKit
    shield mesh)
  - helmets: Knight's Sallet, Bonewarden Helm
  - cloaks: Wayfarer's Cloak, Mirrormere Mantle
  - trinkets: Bone Charm, Ember of Lumen
  - Healing Draught (40 HP), Greater Healing Draught (90 HP)
  - materials: Bone Shard, Grave Dust (they stack to 50; crafting comes later)
- **Rarity:** Common, Uncommon, Rare, Epic, Legendary, Mythic.
  - Drop odds are about 60 / 25 / 10 / 4 / 0.9 / 0.1 %.
  - Base stats are multiplied by 1.0 → 1.85, and each tier above Common adds one random bonus
    stat.
  - Names, slot borders and drop beams use the tier colour; Rare and better weapons glow on the
    knight.
- **Equipment:** five slots: weapon, off-hand, head, back, trinket.
  - The knight shows what is equipped: sword or greatsword, which shield, helmet and cloak.
  - Greatswords are two-handed: equipping one moves the shield to the pack, and a shield can't be
    equipped next to one.
  - Some items need a minimum level. The weapon slot can't be emptied.
  - The starting kit follows the character-creation choices, plus 3 Healing Draughts.
- **Pack:** 40 slots, stacking (draughts 10, materials 50) and weight. Carrying more than
  50 + 3 × STR makes you overburdened: no sprinting, 75 % speed, and dodges cost double stamina.
- **Loot:** each enemy has a `LootTable`.
  - A Thrall gives 1 roll at 55 % plus 2–8 gold: draughts, materials and the early gear
    (Militia Blade, Crested Kite, Bone Charm, Mirrormere Mantle).
  - A Sentinel gives 2 rolls at 70 % plus 8–20 gold, and is the only source of the best gear
    (Lumen Sabre, Warden-Breaker, Tower Pavise, Thornback Shield, Bonewarden Helm, Ember of Lumen).
  - Drops pop out of the body as glowing gems (or coins) and drift to you when you come close.
  - A full pack leaves the item on the ground with a warning; drops vanish after 3 minutes.
- **Skills** (data-driven `SkillData`; the bar is on 1–4, or Square, Triangle, D-pad left and right):

  | Skill | Unlocks | Cost | Cooldown | Effect |
  |---|---|---|---|---|
  | Gale Thrust | Lv 1 | 18 stamina | 6 s | lunging stab, 2× weapon damage (sword or greatsword version) |
  | Whirling Ember | Lv 3 | 26 stamina | 10 s | spinning cut, 1.7×, hits everything within about 2.6 m |
  | Second Wind | Lv 5 | none | 40 s | heals 35 % and fully restores stamina |
  | Sundering Quake | Lv 8 | 32 stamina | 16 s | heavy two-handed chop, 2.6×, breaks guards |

  Skills scale with your weapon damage, so better gear and Strength make them stronger too.
- **Healing draughts:** R or D-pad up drinks the strongest draught you carry, with the drinking
  animation and a 1 s cooldown. It is refused at full health or with none left.
- **HUD:**
  - a level and XP line with a bar, showing unspent points
  - a skill bar with cooldown sweeps and "Lv N" locks
  - a draught slot with its count
  - a pickup feed (items in rarity colour, gold, XP)
  - warnings as toasts
- **Character menu (I / Share):** pauses the game.
  - attributes with "+" buttons and combat stats
  - the equipment slots and the 8×5 pack with vector-drawn icons
  - a details panel comparing the selected item with what you wear (green and red differences)
  - Equip, Use, Unequip and Drop buttons
  - It works with mouse (double- or right-click acts) and gamepad (focus selects, Cross acts,
    Triangle drops, Circle closes).
- **Controller layout change:** the D-pad now carries the draught (up), camera zoom cycle (down) and
  skills 3–4 (left and right). Zoom on keyboard and mouse is still the wheel.

### Files
- **New:**
  - `autoload/item_database.gd` (ItemDB)
  - `scripts/rpg/{rarity, item_data, item_instance, loot_table, skill_data, character_sheet}.gd`
  - `data/items/*.tres` (19), `data/loot/{hollow_thrall, hollow_sentinel}.tres`
  - `data/skills/{gale_thrust, whirling_ember, second_wind, sundering_quake}.tres`
  - `data/attacks/{skill_gale_thrust_1h, skill_gale_thrust_2h, skill_whirling_ember, skill_second_wind, skill_sundering_quake, drink_potion}.tres`
  - `scenes/world/common/loot_drop.gd`
  - `scenes/ui/{item_icon, action_bar}.gd`, `scenes/ui/character_menu.{gd,tscn}`
  - `tests/rpg_test.{gd,tscn}`
- **Modified:**
  - `project.godot`: ItemDB autoload; actions `skill_1`–`skill_4`, `use_potion`,
    `character_menu`, `item_drop`, `camera_zoom_cycle`; the D-pad was removed from zoom in/out
  - `autoload/{event_bus, game_state}.gd`: signals `notice`, `player_leveled_up`,
    `loot_picked_up`; `GameState.character`
  - `scripts/data/enemy_data.gd`, `data/enemies/*.tres`: `xp_reward`, `loot_table`
  - `scenes/characters/player/{player.gd, player.tscn, camera_rig.gd}`
  - `scenes/characters/common/character_model.gd`: base overlay that survives hit flashes
  - `scenes/characters/knight/knight_model.gd`: `set_weapon_glow`
  - `scenes/world/common/floor_base.gd`: kill rewards, drops, defeat XP penalty, CharacterMenu
  - `scenes/ui/{hud.gd, hud.tscn}`
  - `tests/combat_test.gd`: the greatsword is now equipped through the sheet
  - docs

### How to run
Same as before: `godot --path . --import` once, then `godot --path .`.

### How to test
```bash
godot --headless --path . res://tests/rpg_test.tscn        # 131 checks (windowed: -- --shots=DIR for 4 screenshots)
godot --headless --path . res://tests/combat_test.tscn     # 63 checks
godot --headless --path . res://tests/smoke_test.tscn      # 28 checks
godot --headless --path . res://tests/flow_test.tscn       # 9 checks
```
The RPG test covers:
- the starting kit and every derived-stat formula
- the XP curve, multi-level gains, kill-XP scaling, attribute spending
- level requirements, the greatsword moving the shield, the weapon slot that can't be emptied
- stacking, a full pack, overburdened weight
- the rarity distribution over 20,000 rolls, rarity stat scaling and bonus rolls, loot-table
  averages over 1,000 kills
- a JSON save round-trip
- in Floor 1:
  - a Sentinel kill giving XP and drops, walking over drops, magnet pickup, a full pack
  - draughts (heal, cooldown, full health, none left)
  - all four skills (hit, cooldown, lock, Second Wind healing), level-ups reaching the HUD
  - the overburdened dodge cost
  - the character menu (open/close, pause interaction, equip/unequip/use/drop, comparison, "+"
    button), the HUD skill bar and feed
  - the defeat XP penalty

Manual checklist:
1. Start a new character. Press I (Share): your gear, 3 Healing Draughts, attributes at 5. Close
   with I or Esc. Esc does not also open the pause menu.
2. Kill Thralls on the north road. "+18 XP" appears on the right, and gems and coins pop out.
   Walk near them and they fly into your pack.
3. At level 2, a "LEVEL 2" banner appears and the XP line shows "+3 points (I)". Open the menu and
   spend them with "+": max health rises with Vitality.
4. Press 1 (Square) near an enemy for Gale Thrust and watch the cooldown sweep. Keys 2–4 show
   "Lv 3 / 5 / 8" locks until then.
5. Get hurt and press R (D-pad up) to drink a draught.
6. Fight the Sentinels at the Keep for better gear. In the menu, select a piece to see its
   comparison, then double-click (or Cross) to equip it: the knight's model changes. Try a
   greatsword: the shield goes into the pack.
7. Select a material and press Delete (Triangle): it lands on the ground. Walk away and back to
   pick it up again.

### Test results (2026-12-06)
- **Headless:** rpg test 131/131, combat test 63/63, smoke test 28/28, flow test 9/9, with no
  errors or leak warnings.
- **Windowed** (Intel iGPU; see Milestone 2 about the NVIDIA driver): all rpg-test checks pass.
  The screenshots of the loot drops, the skill and potion bar, the XP line and the character menu
  were reviewed. Frame rate is still unmeasured until the driver is fixed.

### Known issues / limitations
- **Blocking while moving** still slides the legs (carried over from Milestone 2). It needs an
  AnimationTree with upper- and lower-body layers. That is a rework of the player's animation
  code, so it is scheduled as its own task at the start of Milestone 4 rather than squeezed in here.
- **No chest armour slot.** The KayKit Knight has no separate armour meshes to swap, so the planned
  "chest" slot became a **trinket** slot (stat-only). Helmet and cloak items only show or hide the
  existing meshes; they don't change their look. Different-looking gear needs extra art.
- **Skill animations reuse KayKit clips.** For example, Gale Thrust is the stab and Second Wind is
  the spell-raise. There are no special effects (trails, particles) yet; those come with Milestone 8.
- **Materials do nothing yet.** Bone Shards and Grave Dust are for crafting and selling once the
  Milestone 4 merchant exists.
- **Gold has no use yet.** The merchant arrives in Milestone 4.
- **Not saved yet:** the character sheet is ready for saving, but is lost on quitting until
  Milestone 7.
- **Controller not tested on hardware.** The menu's focus navigation was exercised in code
  only.
- **Gamepad button labels:** the skill bar shows keyboard keys (1–4, R) and the help panel shows
  both layouts. Prompts that switch with the device in use are planned for Milestone 8 polish.

---

## ✅ Milestone 4 – World (complete)

### Completed features
- **Walking while blocking** (carried over from Milestones 2–3): `CharacterModel.play_layered()`
  builds an AnimationTree at runtime (lower clip → TimeScale → Blend2 with a bone filter ← upper
  clip). The legs walk, back-pedal or strafe while the spine, arms and head hold "Blocking".
  Standing still goes back to the plain full-body block.
- **Interacting** (`interact`: E / Cross).
  - Everything you can use is an `Interactable`: NPCs, chests, levers, stairs.
  - The player focuses the nearest one in reach, preferring what it faces, and the HUD shows
    "E / Cross   Talk to Elder Maren".
  - Cross is shared with jump: with something in reach it interacts instead of jumping.
- **Five Dawnhollow NPCs** (KayKit Adventurers characters, CC0, with their weapons hidden and an
  idle and greeting animation). A name plate and a floating quest marker sit above each: gold "!"
  (quest to offer), gold "?" (ready to hand in), grey "?" (in progress).

  | NPC | Where | Role |
  |---|---|---|
  | Elder Maren | by the Waystone | keeper of the stone, first quest |
  | Orrin Vale | at the market | trader |
  | Captain Brannoc | north gate | guard captain |
  | Sister Ilsabet | chapel | chapel warden |
  | Veyra Quill | by the well | scholar, sends you into the crypt |

- **Dialogue as data** (`DialogueData`, `data/dialogue/*.tres`): a small text script.
  - nodes (`== name`), lines (`Speaker: text`), choices (`* text -> node {actions}`), jumps
  - conditions on any entry (`[quest_ready:north_road, !flag:x]`)
  - actions: start or complete a quest, open the shop, set flags, give or take items or gold, heal
  - `$name` inserts the character's name
  - Scripts are checked for unknown targets when parsed.
  - The dialogue box has a typewriter effect, continues with E / Cross / click, and picks choices
    with 1–9, the mouse or the D-pad. The player stands still while talking and the action bar
    hides.
- **Quests** (`QuestData` + `QuestObjective`, `data/quests/*.tres`, kept in `GameState.quests`).
  - Objective kinds: kill, collect (counts the pack live), reach a zone, talk to an NPC, use an
    object.
  - Quests have a giver and a turn-in NPC, a prerequisite quest and a minimum level.
  - Rewards are XP, gold and items, with a minimum rarity.
  - Progress comes from EventBus (`enemy_killed`, `zone_entered`, `npc_talked`,
    `object_interacted`, pack changes). Notices go to the feed in quest blue.
  - Handing in removes the collected items and checks there is room for the reward.
  - The quest log saves to a dictionary (ready for Milestone 7).

  | Quest | From | Needs | Objectives | Reward |
  |---|---|---|---|---|
  | Fresh from the Waystone | Maren | — | talk to Orrin and Brannoc | 60 XP, 25 gold, 2 Healing Draughts |
  | Clearing the North Road | Brannoc | the first quest | kill 5 Hollow Thralls | 150 XP, 40 gold, Crested Kite (uncommon+) |
  | Bones for the Chapel | Ilsabet | level 2 | 6 Bone Shards, 3 Grave Dust | 120 XP, 2 Greater Healing Draughts, Bone Charm |
  | What Sleeps Below Lumen | Veyra | North Road, level 3 | reach the Ruins, enter the crypt, raise the sealed gate, kill the Crypt Warden | 400 XP, 120 gold, Lumen Sabre (rare+) |

- **Quest tracker** on the left of the HUD (up to 3 active quests, objectives ticked off), and a
  **Journal tab** in the character menu (Q / E or L1 / R1 switch tabs) with every quest's
  description, objectives, status and rewards.
- **Merchant** (Orrin, `MerchantData`).
  - Ten wares at 1.5× value.
  - He buys anything at 40 % of value × the rarity multiplier.
  - The shop window pauses the game and shows the stock, your pack and a details panel. Buy or sell
    one at a time by double-click, right-click or Cross. It refuses when you lack gold or room.
- **The Hollow Crypt**, the first dungeon (`scenes/world/dungeon/crypt.tscn`).
  - **Getting there:** a stair in the Ruins of Old Lumen leads down. The loading screen names the
    crypt, and you arrive at the foot of the stairs, which are also the way back up.
  - **How it is built:** `DungeonBuilder` builds it at runtime from an ASCII layout with the
    KayKit Dungeon pack (CC0): floor tiles, walls, corner pillars, torches with lights, crates,
    tables, rubble.
  - **Rooms:**
    1. an entry hall
    2. a pillared hall with three Thralls, a chest and a lever
    3. iron gate A
    4. a hall with two Sentinels and the sealed lever
    5. gate B
    6. the Warden's chamber with a golden chest
  - **Navigation:** a navmesh is baked from the crypt's own collision (new physics layer 7, so
    the shut gates don't cut it). Enemies now follow `NavigationServer3D` paths around walls
    wherever a navmesh exists.
  - **Crypt Warden:** level 5, 380 HP, its own loot table. It is unique: the spawner sets a world
    flag on its death and it never comes back. Dungeon enemies don't respawn.
  - **Interactables:**
    - **Chests** throw their loot out as drops; the golden one is rare or better.
    - **Levers** raise their gate with a grind of iron.
    - **Stairs** move you between scenes.
    - Chests and levers are remembered in `GameState.world_flags`, so they stay opened and
      pulled when you come back.
  - **Lighting:** a dark environment with fog. The landing at the stair is a safe zone.
- **Controls help** lists Talk / use and the menu tabs.

### Files
- **New:**
  - `scripts/dialogue/{dialogue_data, dialogue_runner, game_dialogue_context}.gd`
  - `scripts/quest/{quest_objective, quest_data, quest_log}.gd`, `scripts/rpg/merchant_data.gd`
  - `scenes/world/common/interactable.gd`
  - `scenes/world/interactables/{chest, gate, lever, scene_door}.gd`
  - `scenes/world/dungeon/{dungeon_builder.gd, crypt.tscn}`
  - `scenes/characters/npcs/{npc.gd, npc.tscn, npc_model.gd}` and five `npc_*_model.tscn`
  - `scenes/ui/{dialogue_box, shop_menu}.gd`
  - `data/quests/*.tres` (4), `data/dialogue/*.tres` (5), `data/merchants/orrin.tres`,
    `data/enemies/crypt_warden.tres`, `data/loot/{crypt_chest, crypt_gold_chest, crypt_warden}.tres`,
    `data/floors/crypt.tres`
  - `assets/characters/kaykit_npcs/` (4 Adventurers models), `assets/environment/kaykit_dungeon/`
    (37 pieces + texture), each with its CC0 `LICENSE.txt`
  - `tests/world_test.{gd,tscn}`
- **Modified:**
  - `project.godot`: actions `interact`, `menu_tab_prev`, `menu_tab_next`; layer 7 "navmesh source"
  - `autoload/event_bus.gd`: `object_interacted`, `npc_talked`, `quest_changed`, `dialogue_toggled`
  - `autoload/game_state.gd`: quests, world flags, `travel()`
  - `autoload/item_database.gd`: also loads quests
  - `scenes/characters/common/character_model.gd`: layered animation
  - `scenes/characters/player/player.gd`: interaction focus and layered block
  - `scenes/characters/enemies/enemy.gd`: navmesh paths
  - `scenes/world/common/{enemy_spawner, floor_base}.gd`: unique and non-respawning camps,
    retries at start, arrivals through doors, dialogue box and shop
  - `scenes/world/floors/floor_001/floor_001.tscn`: NPCs and the crypt stair
  - `scenes/ui/{hud.gd, hud.tscn, character_menu.gd}`: prompt, tracker, journal
  - `scripts/rpg/character_sheet.gd`: `remove_item_id`
  - docs

### How to run
`godot --path . --import` once (new assets), then `godot --path .`.

### How to test
```bash
godot --headless --path . res://tests/world_test.tscn      # 118 checks (windowed: -- --shots=DIR for 6 screenshots)
godot --headless --path . res://tests/rpg_test.tscn        # 131
godot --headless --path . res://tests/combat_test.tscn     # 63
godot --headless --path . res://tests/smoke_test.tscn      # 28
godot --headless --path . res://tests/flow_test.tscn       # 9
```
The world test covers:
- all content parsing
- the dialogue runner (lines, `$name`, choices, actions, conditions)
- the five NPCs standing on the ground, quest markers, the interact prompt, and interact not
  jumping
- all four quests from accept to reward, through real conversations
- the shop (buy, sell, refusals, pause)
- the tracker and the Journal tab
- the layered block animation
- the crypt stair: placement, the reach objective, the prompt
- in the crypt:
  - arriving, lights, layout pieces
  - navmesh paths between rooms, a Thrall chasing
  - gates blocking until their lever is pulled, the quest lever
  - chests and their loot rarity
  - the Warden's flag
  - re-entering (chests open, gates up, no Warden)
- coming back out to the stair and handing in to Veyra
- the quest log saving and loading

Manual walkthrough:
1. New character. Walk to Elder Maren at the Waystone (gold "!") and press E / Cross. Accept her
   quest.
2. Talk to Orrin (market) and Captain Brannoc (north gate), then hand in to Maren (gold "?").
3. Take Brannoc's quest, kill five Thralls on the north road and hand in.
4. Talk to Orrin and choose "Show me your wares": buy a draught, sell a Bone Shard.
5. At level 2+, take Ilsabet's quest at the chapel. At level 3, take Veyra's by the well.
6. Go west to the Ruins of Old Lumen. Use the stair arch to descend.
7. In the crypt, clear the first hall and pull the lever (gate A rises). Fight the Sentinels and
   pull the sealed lever. Kill the Crypt Warden and open the golden chest.
8. Climb the stairs, return to Veyra and hand in.

### Test results (2026-12-07)
- **Headless:** world test 118/118, rpg test 131/131, combat test 63/63, smoke test 28/28, flow
  test 9/9. No warnings.
- **Windowed** (Intel iGPU): the world test passes. The screenshots of the dialogue box, shop,
  journal, crypt stair, crypt halls and chest loot were reviewed.

### Known issues / limitations
- **Interact shares Cross with jump.** You can't jump while standing next to an NPC or chest;
  step away first.
- **The dialogue camera doesn't move.** Conversations use the normal follow camera, so a close
  camera can frame the player's head rather than the NPC. A framing camera comes with the
  Milestone 6 cutscene work.
- **No portraits or voice:** dialogue is text only.
- **The crypt is built at load.** It takes about 0.3 s, including the navmesh bake, behind the
  loading screen. That is fine at this size; bigger dungeons would bake in the editor.
- **The Crypt Warden is a stronger Sentinel**, with the same model and moves. The real boss
  fight, with phases, area attacks and a boss bar, is Milestone 5 at Warden's Keep.
- **Opened chests and dead bosses are not saved to disk yet.** World flags live in GameState and
  last until you quit; saving arrives in Milestone 7.
- **Shared buttons:** E is both interact and `menu_tab_next`, and Triangle is both skill 2 and
  drop. They never clash, because the menu pauses the game.

---

## ✅ Milestone 5 – Boss (complete)

### Completed features
- **Warden's Keep opens.**
  - A great door with a glowing rune seal stands at the Keep's gate. While sealed, using it says
    "Examine" and explains the seal.
  - Handing in Veyra's crypt quest breaks the seal (world flag `keep_unsealed`). She then offers
    **The First Gate** (level 4): enter the Keep and defeat its Warden, then tell Elder Maren.
    The rewards are 600 XP, 300 gold and the **Sigil of the First Gate** (epic or better).
- **The Hall of the First Gate** (`scenes/world/dungeon/keep_hall.tscn`), built by the dungeon
  builder.
  - **Layout:** an entry threshold (a safe zone), a corridor with an **arena gate**, and a
    pillared hall.
  - **Arena gate:** it drops behind you once the fight starts (only once you're clear of it), and
    rises again when the boss dies or the fight resets.
  - **Reward chest:** hidden until the boss is dead, then it appears with a glow.
- **Varkhal, Warden of the First Gate** (`BossData` + `BossPhase` resources and the `Boss` class).
  - **Size and stats:** a 3.1 m skeleton warrior with a glowing aura and eyes. Level 7, 1100 HP,
    heavy poise.
  - **Waking:** he stands **dormant** until you approach, then rises (immune while he does).
  - **Three phases:**

    | Phase | Health | Tempo | Melee | Specials |
    |---|---|---|---|---|
    | I · The Warden Wakes | 100 % | base | cleave, sweep | 4.5 m ground slam |
    | II · Bones Answer | 60 % | +12 % speed, +10 % damage, faster attacks; raises 2 Thralls | + spinning whirl | 5 m slam, 3-circle bone nova |
    | III · The Last Gate | 30 % | +28 % speed, +25 % damage, much faster attacks; raises 2 more | all three | 5.6 m slam, 5-circle nova |

    Each phase change makes him roar (immune), flash in the phase colour, and recolour his aura
    (blue, then green, then orange).
  - **Telegraphed ground attacks** (`AoeTelegraph`): a red ring appears and a disc fills it, then
    it bursts.
    - The **slam** circles him as the axe lands.
    - The **bone nova** drops circles under you one after another, leading your movement.
    - They are **unblockable** (new `DamageInfo.unblockable`): move out, or dodge-roll through
      them with the roll's invulnerability.
  - **Enrage** after 4 minutes: +50 % damage, +30 % speed, more frequent specials, and red
    eyes, aura and circles, with an "ENRAGED" banner.
  - **Hyper armour:** ordinary hits don't flinch him. A **parry** still staggers him, but his
    specials can't be parried.
  - **Reset:** if you die or step back to the threshold, he abandons any attack, walks home, heals
    fully and returns to phase I. His Thralls and circles vanish and the arena gate rises.
- **Boss bar** across the top of the HUD:
  - name and title, a wide health bar with notches at 60 % and 30 %
  - "Phase II · Bones Answer"
  - an enrage countdown, then "ENRAGED"
  - The small target frame hides while the boss bar shows.
- **Victory:**
  - a "VICTORY" banner ("Varkhal has fallen. The way to Floor 2 is open.")
  - 900 XP
  - **two epic-or-better items** from his table, including his own **Gatewarden's Oath**
    greatsword and **Sigil of the First Gate**
  - 250–350 gold, and a reward chest with two rare-or-better items
  - the world flag `boss:first_warden` (he never comes back), and **Floor 2 unlocked**
    (`GameState.highest_floor_unlocked = 2`, with a notice)

### Files
- **New:**
  - `scripts/data/{boss_data, boss_phase}.gd`
  - `scenes/characters/enemies/{boss.gd, boss.tscn}`,
    `scenes/characters/enemies/skeleton/warden_boss_model.tscn`
  - `scenes/world/common/aoe_telegraph.gd`, `scenes/ui/boss_bar.gd`
  - `scenes/world/dungeon/keep_hall.tscn`
  - `data/bosses/first_warden.tres`, `data/attacks/warden_{cleave, sweep, spin}.tres`
  - `data/items/{gatewardens_oath, sigil_of_the_first_gate}.tres`
  - `data/loot/{first_warden, keep_hoard}.tres`, `data/floors/keep_hall.tres`,
    `data/quests/the_first_gate.tres`
  - `tests/boss_test.{gd,tscn}`
- **Modified:**
  - `autoload/event_bus.gd`: `boss_engaged`, `boss_phase_changed`, `boss_enraged`,
    `boss_reset`, `boss_defeated`
  - `autoload/game_state.gd`: defeat flag and floor unlock
  - `scripts/combat/damage_info.gd`, `scenes/characters/player/player.gd`: unblockable hits
  - `scenes/world/common/enemy_spawner.gd`: spawns the Boss scene for BossData
  - `scenes/world/dungeon/dungeon_builder.gd`: arena gates (`Z`), a hidden reward chest,
    configurable entrance and safe-zone names
  - `scenes/world/interactables/{gate, chest, scene_door}.gd`: `close()` and `starts_open`;
    `requires_flag`; the sealed "doorway" style
  - `scenes/ui/hud.gd`: boss bar, victory and enrage banners
  - `scenes/world/floors/floor_001/floor_001.tscn`: the Keep door
  - `data/dialogue/{veyra, maren}.tres`, `tests/world_test.gd`, docs

### How to run
`godot --path . --import` once, then `godot --path .`.

### How to test
```bash
godot --headless --path . res://tests/boss_test.tscn       # 73 checks (windowed: -- --shots=DIR for 6 screenshots)
godot --headless --path . res://tests/world_test.tscn      # 119
godot --headless --path . res://tests/rpg_test.tscn        # 131
godot --headless --path . res://tests/combat_test.tscn     # 63
godot --headless --path . res://tests/smoke_test.tscn      # 28
godot --headless --path . res://tests/flow_test.tscn       # 9
```
The boss test covers:
- the boss data and phase thresholds
- the sealed door: prompt, message, no travel; then unsealed by the flag
- entering the hall, the quest's reach objective, the dormant boss, the hidden chest, the open
  arena gate
- waking: immune while rising, the boss bar, the gate dropping behind the player
- circles: safe outside, blocking doesn't help, a dodge roll avoids them
- the slam in phase I and its 4.5 m circle
- phase II at 58 %: roar, immunity, two summons, faster, bar label
- the bone nova volley
- phase III, enrage (multiplier, bar)
- leaving: reset, summons and circles cleared, the gate up, walking home and healing, the bar
  hidden
- victory: flag, Floor 2 unlock and notice, quest ready, level-up, two epic drops, the gate up,
  the chest appearing and opening, the bar fading
- re-entering (no boss, chest still open), leaving to the Keep door, and handing in to Maren for
  the epic Sigil

Manual walkthrough:
1. Finish Veyra's crypt quest: she breaks the Keep's seal and offers The First Gate.
2. Walk north up the road to Warden's Keep and enter.
3. Walk into the hall: Varkhal rises and the gate drops.
4. Fight:
   - Watch for red circles. Roll out, don't block.
   - At 60 % he summons Thralls and starts dropping circles under you, so keep moving.
   - At 30 % he speeds up.
   - Parry his axe to stagger him.
5. Win: the VICTORY banner shows, the gate rises, and the golden chest appears. Loot the epic
   drops.
6. Leave and tell Maren at the Waystone.

### Test results (2026-12-07)
- **Headless:** boss test 73/73 (three runs in a row), world 119/119, rpg 131/131, combat
  63/63, smoke 28/28, flow 9/9. No warnings.
- **Windowed** (Intel iGPU): the boss test passes. The screenshots of the sealed door, the hall,
  the fight, the slam circle, the bone nova with summons and the victory screen were reviewed.

### Known issues / limitations
- **Varkhal reuses the KayKit Skeleton Warrior model and animations**, scaled to 3.1 m, with an
  aura and glowing eyes. A unique boss model needs extra art.
- **No boss music or sounds yet:** audio arrives with Milestone 8.
- **Floor 2 is unlocked but not built.** Its content and the Waystone travel menu come with the
  floor expansion (ARCHITECTURE roadmap, Milestone 8).
- **Boss tuning is a first pass.** The fight was exercised in automated tests, not in full
  hand-played runs with a controller. Health, damage and timings live in
  `data/bosses/first_warden.tres` for easy tuning.
- **The boss flag, unlocked floor and quests are not saved to disk yet** (Milestone 7).

---

## ✅ Milestone 6 – Story (complete)

### Completed features
- **Story events as data** (`StoryEvent` resources in `data/story/events/`).
  - Each event names a scene, the flags it needs, the flags that block it, a priority, a delay,
    a cutscene, and the flags it sets.
  - The **StoryDirector** autoload checks every event whenever a floor is entered or a world flag
    changes, and plays each one once (flag `story:<id>`).
  - It waits until nothing is in the way: no dialogue, shop, menu, pause, loading screen, death or
    other cutscene.
- **Cutscenes** as a small text script (`Cutscene` resources in `data/story/cutscenes/`),
  played by the **CutscenePlayer**: letterbox bars, its own camera, subtitles, title cards and
  fades.
  - **Commands:**
    - `shot A -> B secs look C -> D`: a camera rail with a moving look target
    - `cut`, `waitshot`, `wait`
    - `say Speaker: line`, `title A | B`, `fade in|out`
    - `flag`, `anim @Node clip`
  - **Points** are world coordinates or `@player`, `@boss` or `@NodePath`, each with an optional
    offset.
  - **Skipping:** Esc or Circle skips the whole scene, and any flags it would have set still apply.
    E, Space or Cross moves to the next line.
  - While a cutscene plays, the player is frozen and can't be hurt, and the HUD hides.
- **Floor 1's main story beats:**

  | Cutscene | Where it plays | What happens |
  |---|---|---|
  | **Intro** | First arrival in Dawnhollow | A sweeping rail over the island, the "THE LAST ASCENT · Floor 1 of 100" title, then Maren greets you |
  | **The crypt** | First time below Old Lumen | A slow rail through the entry hall: sealed gates, levers somewhere, bone scraping in the dark |
  | **The seal breaks** | Handing Veyra's quest in | The camera flies to the Keep door as its seal goes out, and Veyra comments |
  | **Varkhal wakes** | Entering the Hall | His title card. Never again after he dies |
  | **The First Gate opens** | Back at Dawnhollow after the victory | The Waystone rings, the floor above glows, and a "FLOOR 2 UNLOCKED" card shows |

- **A conversation camera.** Talking to an NPC moves the camera beside the player to frame the
  speaker over the shoulder. It eases back when the talk ends.
- **Lore.** Six inscribed **lore stones** (`LoreEntry` resources in `data/lore/`) stand by the
  Waystone, in Old Lumen, on the north road, in the crypt and in the Keep.
  - Reading one opens it in the dialogue box and records it in a new **Lore** section of the
    Journal tab, which also says "N inscriptions still unread".
  - Each stone carries the flag `lore:<id>` and raises `EventBus.lore_read`.
- **New signals:** `EventBus.flag_changed` (emitted only on a real change), `cutscene_started`,
  `cutscene_finished(id, skipped)` and `lore_read`.

### Files
- **New:**
  - `autoload/story_director.gd`
  - `scripts/story/{cutscene, story_event, lore_entry}.gd`
  - `data/story/cutscenes/*.tres` and `data/story/events/*.tres` (five each)
  - `data/lore/*.tres` (six)
  - `scenes/ui/cutscene_player.gd`, `scenes/world/interactables/lore_stone.gd`
  - `tests/story_test.{gd,tscn}`
- **Modified:**
  - `project.godot`: the StoryDirector autoload
  - `autoload/{event_bus, game_state}.gd`
  - `scenes/world/common/floor_base.gd`: group, `scene_key()`, the cutscene player
  - `scenes/characters/player/{player, camera_rig}.gd`: `cinematic` and the conversation framing
  - `scenes/characters/enemies/enemy.gd`: ignores a cinematic player
  - `scenes/ui/{dialogue_box, character_menu, hud}.gd`
  - `scenes/world/dungeon/dungeon_builder.gd`: the lore cell `L`
  - `floor_001.tscn`, `crypt.tscn` and `keep_hall.tscn`: the lore stones
  - every older test now sets `StoryDirector.enabled = false`
- **Fix:** the dormant pose clip now loops. It used to end and restart, which briefly left the boss
  with no animation and made one boss check flaky.

### How to run
`godot --path . --import` once, then `godot --path .`. Start a new game to see the intro.

### How to test
```bash
godot --headless --path . res://tests/story_test.tscn      # 56 checks (windowed: -- --shots=DIR for 7 screenshots)
godot --headless --path . res://tests/boss_test.tscn       # 73
godot --headless --path . res://tests/world_test.tscn      # 119
godot --headless --path . res://tests/rpg_test.tscn        # 131
godot --headless --path . res://tests/combat_test.tscn     # 63
godot --headless --path . res://tests/smoke_test.tscn      # 28
godot --headless --path . res://tests/flow_test.tscn       # 9
```
The story test covers:
- all cutscene scripts parse without errors, and every event and lore entry loads
- the intro plays on arrival: letterbox, its own camera, the player frozen and immune, the HUD
  hidden; then control returns
- skipping still applies the flags, and events never replay
- the conversation camera frames the NPC and lets go afterwards
- the lore stones: the journal entry, the flag, the unread count
- events wait while a dialogue is open
- the crypt, Varkhal's hall (not replayed once he is dead), and the First Gate opening

Manual walkthrough:
1. Start a new game and watch the intro (or press Esc to skip).
2. Talk to Maren and watch the camera frame her.
3. Read the stone beside the Waystone (E), then open the Journal (I, then E) to find it under Lore.
4. Play on through the crypt and the Keep to see the other beats.

### Test results (2026-12-07)
- **Headless:** story 56/56, boss 73/73 (three runs in a row after the loop fix), world
  119/119, rpg 131/131, combat 63/63, smoke 28/28, flow 9/9.
- **Windowed** (Intel iGPU): the story test passes. Screenshots of the intro title card, the
  conversation camera, the lore stone and journal, and Varkhal's title card were reviewed.

### Known issues / limitations
- **Cutscenes use camera rails, titles and subtitles, not acted scenes.** NPCs don't walk or
  gesture during them (the `anim` command can play a clip on any node). There is no voice acting.
- **Story progress is not saved to disk yet:** flags live in memory until Milestone 7.
- **The faint "click to control the camera" hint** can show through the dialogue box when the
  mouse is not captured.

---

## ✅ Milestone 7 – Save + death (complete)

### Completed features
- **SaveManager** (autoload): three save slots as JSON in `user://saves/slot_N.json`.
  - **A save holds:**
    - the character: name, appearance, level, XP, attributes, gold, the 40-slot pack and equipment
      with rarities and bonuses
    - quests and their progress, and every world flag (chests, levers, beaten bosses, story beats,
      lore read)
    - the current and highest floor, play time, and run statistics (kills, deaths, bosses)
    - the hardcore setting
    - **where you stand:** the scene, the last solid ground you stood on, and your facing
  - **Safe writes:**
    1. It writes to a `.tmp` file first.
    2. The previous save is kept as `.bak`.
    3. The new file is renamed into place.
  - **Reading:** if the main file is damaged, loading falls back to the backup. If both are
    damaged, the slot shows as "Damaged save" and won't load. Saves are versioned. Unknown items
    and quests are dropped, and numbers are clamped.
- **Autosave:**
  - on arriving in any scene
  - on starting or completing a quest, levelling up, beating a boss, and after a cutscene
  - every 5 minutes spent in a safe zone
  - when leaving through the pause menu ("Save and Return to Title", "Save and Quit") or closing
    the window

  Autosaves never run while you're dead or a scene is loading. A ✦ Saved mark shows in the top
  right after each save.
- **Resting at a Waystone** (E near the crystal, "Rest at Dawnhollow Waystone"):
  - restores health and stamina and saves
  - refused while an enemy within 25 m is fighting you
- **Title screen:**
  - **Continue**, with the latest save's name and level
  - **Load Game:** three slots showing name, level, floor and place, time played, the date saved
    and a HARDCORE tag, with Load and a two-press Delete
  - **New Climber:** character creation now picks a save slot (the first free one by default,
    with a warning before replacing one) and has a **Hardcore** checkbox
- **Death screen** (replaces the old overlay):
  - "YOU HAVE FALLEN", what felled you ("Felled by Hollow Sentinel.") and what it cost
  - The XP penalty is taken at once, so quitting can't dodge it.
  - **Choices** after a few seconds:
    - **Rise at Dawnhollow Waystone** (or at the entrance, in a dungeon)
    - **Return to The Verdant Reach** (from a dungeon)
    - **Load the last save**
    - **Return to the title**
- **Hardcore mode:** one life.
  - Falling erases the save immediately, so closing the game can't save it.
  - The screen reads "YOUR CLIMB IS OVER", with the run's summary (name, level, floor, foes
    defeated, time in the Spire). The only choice is the title.
- **Pause menu:** shows Hardcore, the slot, and when you last saved.

### Files
- **New:**
  - `autoload/save_manager.gd`
  - `scenes/ui/death_screen.gd`
  - `scenes/world/interactables/waystone_rest.gd`
  - `tests/save_test.{gd,tscn}`
- **Modified:**
  - `project.godot`: the SaveManager autoload
  - `autoload/game_state.gd`: hardcore, stats, `pending_transform`, `to_save_dict()` /
    `load_save_dict()`
  - `autoload/event_bus.gd`: `game_saved`, `death_choice_made`
  - `scenes/world/common/floor_base.gd`: the death flow, `safe_transform()`, `place_name()`,
    `respawn_name()`, `is_side_area()`, arriving at a loaded position
  - `scenes/world/common/waystone.gd`: adds its Rest point
  - `scenes/characters/player/player.gd`: `last_hit_by`
  - `scenes/menus/main_menu.gd` (Continue, Load Game, slot and hardcore) and `main_menu.tscn`
    (version label)
  - `scenes/ui/{hud.gd, hud.tscn}`: the Saved mark; the old defeat overlay is removed
  - `scenes/ui/{pause_menu.gd, pause_menu.tscn}`
  - `floor_001.tscn`: the Waystone is named "Dawnhollow Waystone"
  - **Tests:** every test now saves to `user://test_saves/`, never your real saves. combat_test and
    rpg_test pick "Rise" on the death screen.

### How to run
`godot --path . --import` once, then `godot --path .`. Saves are in Godot's user folder. On
Linux: `~/.local/share/godot/app_userdata/Aetherbound - The Last Ascent/saves/`.

### How to test
```bash
godot --headless --path . res://tests/save_test.tscn       # 91 checks (windowed: -- --shots=DIR for 6 screenshots)
godot --headless --path . res://tests/story_test.tscn      # 56
godot --headless --path . res://tests/boss_test.tscn       # 73
godot --headless --path . res://tests/world_test.tscn      # 119
godot --headless --path . res://tests/rpg_test.tscn        # 131
godot --headless --path . res://tests/combat_test.tscn     # 65
godot --headless --path . res://tests/smoke_test.tscn      # 28
godot --headless --path . res://tests/flow_test.tscn       # 9
```
The save test covers:
- the GameState round trip through JSON, plus clamping and dropping junk
- no slot means no files
- the arrival, quest and timed autosaves, and the Saved mark
- Waystone rest: heals, saves, the backup; refused in a fight
- the file format, damaged main files falling back to backups, unreadable slots
- loading to the exact spot with the saved state
- the death screen on Floor 1 and in the crypt (cause, cost, choices, Load, Return to town)
- hardcore (erased on death, title only)
- the title screen (Continue, the Load panel, two-press delete, a new hardcore climber in slot 2)
- Save and Return to Title, then Continue

Manual walkthrough:
1. Begin the Ascent, pick a slot, and tick Hardcore if you dare.
2. Walk to the Waystone and press E to rest: the ✦ Saved mark shows.
3. Wander off, quit from the pause menu, and press Continue: you're back where you stood.
4. Die to a Sentinel: read the death screen and try each choice.
5. Load Game lists your slots. Delete needs two presses.

### Test results (2026-12-07)
- **Headless:** save 91/91, story 56/56, boss 73/73, world 119/119, rpg 131/131, combat
  65/65, smoke 28/28, flow 9/9.
- **Windowed** (Intel iGPU): the save test passes. Screenshots of the Saved mark, the death
  screen, the hardcore screen, the Load Game panel and the create panel with slot and Hardcore
  were reviewed. That review led to two fixes: the HUD now hides behind the death screen, and the
  Saved mark moved away from the controls panel.
- **The real save folder stayed empty through every test run.**

### Known issues / limitations
- **Enemies, dropped loot and boss fights are not saved.** Enemies respawn from their spawners, and
  items lying on the ground when you quit are lost. Pick them up first.
- **No checksum or migration table yet.** Damaged files are caught by JSON and structure checks
  (falling back to `.bak`), and only version 1 exists.
- **Hardcore graves** (a memorial list of fallen climbers) from the original design are not built.
- **No skill cooldowns, buffs or durability** are part of a save; none of them persist beyond a
  fight anyway.

---

## ✅ Milestone 8 – Polish, audio and expansion (complete)

### Completed features
- **Sound and music (48 original files):**
  - Every sound is synthesised by `tools/make_audio.py` (numpy, SciPy, ffmpeg → Ogg Vorbis). No
    recordings or third-party samples are used.
  - 36 effects:
    - combat: footsteps on grass and stone, swings, hits, crits, blocks, parries, guard breaks,
      dodges, landing
    - enemies and bosses: skeleton rise, bones, boss roar, slam, area-attack warning
    - world: gate, lever, chest
    - rewards and UI: pickups, quest start and complete, level-up, lore, Waystone rest, drinking,
      UI hover and click
  - 6 music loops: title, Dawnhollow, the wilds, dungeon, boss and the Highlands.
  - 5 ambience loops: wind, meadow, dungeon, rain and the Highlands.
- **`AudioManager` autoload:**
  - Music, SFX, Ambience and UI buses, with pooled 3D and 2D voices (24 + 10) and random pitch
    and variants.
  - Music and ambience cross-fade by area: town music in safe zones, wild music outside.
  - The boss theme starts when a boss engages and stops when it resets or dies.
  - Every button clicks.
  - Master, music, effects and ambience volume sliders are in Settings (saved).
- **Visual effects (`Effects` autoload):**
  - CPU particles for hit sparks, dust (landing, slams, dodges), skill bursts, level-up, the
    Waystone rest swirl and bone dust when skeletons fall.
  - Particles use a soft round sprite generated in code.
- **Day and night:**
  - The in-game clock runs (1 real minute = 1 hour by default). The sun arcs, and light, sky and
    fog colours move through dawn, golden hour, dusk and a moonlit night.
  - The HUD shows ☀ / ☾ and the time.
  - The clock and weather are saved.
- **Weather:**
  - Clear, cloudy, rain and mist, rolled every few minutes from each floor's
    `weather_weights`, and blended over several seconds.
  - Rain falls around the camera with its own sound. A notice announces each change.
  - Dungeons have no weather.
- **Device-aware prompts (`InputHints` autoload):**
  - The last device used (keyboard, Xbox, PlayStation or Nintendo pad) changes the prompts on the
    HUD, cutscenes, dialogue, the shop and the character menu (E ↔ A / Cross / B …).
- **Floor 2, the Ironvein Highlands:**
  - A new outdoor floor built from the Floor 1 template, recommended level 6:
    - Ironvein Camp, a safe zone with the Ironvein Waystone
    - Rustfall Quarry
    - Frostmere Tarn
    - the Ironvein Pass
    - a stepped road up to the Cinder Ridge and the sealed Second Gate
  - Two new enemies, tinted variants of the KayKit skeletons: the Rustbone Thrall (Lv 7) and the
    Ironbound Sentinel (Lv 8, axe and shield).
  - Seven spawners, two new NPCs (Pell the cartographer and Hadda the smith, a merchant), three
    quests, four new items (Ironvein Longsword, Highland Mantle, Ironheart Charm, Iron Ore) and
    three lore stones.
  - An arrival cutscene. Floor-specific music, ambience and stone footsteps.
- **Waystone travel:**
  - Once a second floor is open, using any Waystone opens a menu: Rest and save, travel to any
    unlocked floor, or Leave.
  - Travel goes through the loading screen and arrives at that floor's Waystone (autosaved).
- **Fix:** the journal counts only the current floor's unread inscriptions
  (`LoreEntry.floor_number`).

### Files
- **New:**
  - Autoloads: `autoload/audio_manager.gd`, `autoload/effects.gd`, `autoload/input_hints.gd`
  - `scenes/world/common/atmosphere.gd` (day, night, weather)
  - `scenes/ui/waystone_menu.gd`
  - `assets/audio/{sfx,music,ambience}/*.ogg` (48 files)
  - Tools:
    - `tools/make_audio.py` regenerates the audio.
    - `tools/make_floor2.py` regenerates the Floor 2 scene and data.
  - `scenes/world/floors/floor_002/floor_002.tscn`, `data/floors/floor_002.tres`
  - Skeleton models: `scenes/characters/enemies/skeleton/{rustbone,ironbound}_model.tscn`
  - Floor 2 data:
    - enemies `data/enemies/{rustbone_thrall,ironbound_sentinel}.tres`, with loot tables of the
      same names
    - the four items above
    - `data/merchants/hadda.tres`
    - `data/dialogue/{pell,hadda}.tres`
    - `data/quests/{highland_welcome,rustfall_quarry,second_gate}.tres`
    - `data/lore/{ironvein_camp,rustfall,second_gate_seal}.tres`
    - `data/story/{events,cutscenes}/floor2_arrival.tres`
  - `tests/expansion_test.{gd,tscn}`
- **Modified:**
  - `project.godot`: three autoloads, audio buses
  - `settings.gd` and `settings_panel.{gd,tscn}`: the volume sliders
  - `game_state.gd`: `time_of_day` and `weather`, saved
  - `floor_data.gd`: music, ambience, footsteps, outdoors, weather weights
  - `floor_base.gd`: Atmosphere, WaystoneMenu, footstep surface
  - `character_model.gd`: `tint`
  - `player.gd`, `enemy.gd`, `gate.gd`, `lever.gd`, `chest.gd`, `aoe_telegraph.gd`: sounds and
    effects
  - `waystone_rest.gd`: opens the travel menu
  - `hud.gd`, `cutscene_player.gd`, `dialogue_box.gd`, `shop_menu.gd`, `character_menu.gd`:
    device-aware prompts and the clock
  - `lore_entry.gd`: `floor_number`
  - `data/dialogue/maren.tres`: mentions Waystone travel
  - `main_menu.tscn`: version label
  - `world_test.gd` and `story_test.gd`: counts for the new content

### How to run
`godot --path . --import` once (it imports the new audio), then `godot --path .`. To reach Floor 2
quickly, defeat Varkhal on Floor 1 and take the First Gate. After that, any Waystone can take you
between the floors.

### How to test
```bash
godot --headless --path . res://tests/expansion_test.tscn  # 99 checks (windowed: -- --shots=DIR for 9 screenshots)
godot --headless --path . res://tests/save_test.tscn       # 91
godot --headless --path . res://tests/story_test.tscn      # 56
godot --headless --path . res://tests/boss_test.tscn       # 73
godot --headless --path . res://tests/world_test.tscn      # 122
godot --headless --path . res://tests/rpg_test.tscn        # 131
godot --headless --path . res://tests/combat_test.tscn     # 65
godot --headless --path . res://tests/smoke_test.tscn      # 28
godot --headless --path . res://tests/flow_test.tscn       # 9
```
The expansion test covers:
- **Audio:** every audio file loads with the right length and looping, the buses and volumes, the
  music for town, wild, dungeon and boss, ambience, and that combat, pickups and level-ups make
  their sounds.
- **Effects:** each effect spawns and frees itself.
- **Day and weather:** the clock, dawn / noon / dusk / night light, rain and mist (fog, light,
  particles, sound, notices) and the save round trip.
- **Prompts:** keyboard, Xbox and PlayStation labels, and switching devices on real input events.
- **Floor 2:**
  - the data, loading, terrain heights, and the road from the camp to the ridge being walkable
    (no step over 3 m per 4 m)
  - NPCs, spawners and enemy levels, Hadda's shop, and all three quests played through
  - the sealed Second Gate
- **Waystone travel:** the menu, its buttons, travel both ways and the arrival saves.

Manual walkthrough:
1. Open Settings and move the volume sliders.
2. Stand in Dawnhollow and then step outside: the music changes.
3. Wait a few minutes for dusk and night, and for the weather to turn.
4. Plug in a controller and press a button: the prompts change.
5. After the First Gate, explore the Highlands and use the Ironvein Waystone to travel back.

### Test results (2026-12-07)
- **Headless:** expansion 99/99, save 91/91, story 56/56, boss 73/73, world 122/122, rpg
  131/131, combat 65/65, smoke 28/28, flow 9/9. 674 checks in total, with no script errors and
  no leaks at exit.
- **Windowed** (Intel iGPU): the expansion test passes. The day, noon, dusk, night, rain, Floor 2
  camp, quarry, Second Gate and Waystone menu screenshots were reviewed. That review led to four
  fixes:
  - particles became soft round motes instead of squares
  - rain streaks were made denser and more visible
  - the Waystone menu now fits its buttons
  - a test race with real mouse input was fixed

### Known issues / limitations
- **Only Floor 2 was built.** The original plan named Floors 2–5; Floors 3–5 are not built. The
  floor template, FloorData, the generator script and Waystone travel make each one a content
  task.
- **Floor 2 has no boss yet.** The Second Gate stays sealed ("whatever sleeps beyond it has not
  been woken yet"), so no floor beyond 2 unlocks.
- **The synthesised audio is functional rather than orchestral.** Any file in `assets/audio` can be
  replaced by a better CC0 or original recording with the same name.
- **The new enemies reuse skeleton animations** with tints and other weapons. They don't have new
  models or new attack patterns.
- **Weather is per floor, not per zone,** and there is no snow or lightning.
- **Prompts are text labels** (A, Cross, LB …), not button icons.

---

## ✅ Milestone 9 – Multiplayer path (complete)

### Completed features
- **Host or join:**
  - Pause → Multiplayer hosts a game on a UDP port (24680 by default), or joins one by address.
    It uses Godot's high-level multiplayer over ENet.
  - Up to 8 climbers. The host plays too.
  - For quick tests: `godot --path . -- --host[=PORT]` and `-- --join=ADDRESS[:PORT]` connect as
    soon as the first floor loads.
  - Going back to the title leaves the game.
- **The host is in charge:**
  - **Joining:** clients send a hello. The host checks the protocol version and the player limit,
    makes names unique ("Ana (2)"), and sanitises names, levels and looks.
  - **Movement:** a state that moves faster than a climber can run is refused, and the client is
    corrected back to its last good spot. A respawn, load or scene change is marked as a
    teleport, so it passes the check.
  - **Bad messages** (wrong types, junk, NaN positions) are dropped.
  - **Routing:** every message to another player goes through the host. Clients never talk to
    each other directly.
- **Other climbers in your world:**
  - Anyone in the same scene appears as their own knight, with their helmet, cape, shield and
    weapon, and a nameplate showing name and level.
  - They are interpolated 0.12 s behind the network, so they move smoothly at 12 updates a
    second.
  - They play the same animations, including the layered walk-and-guard.
  - Party members' nameplates are green and show through walls.
  - They disappear when they change scene or leave.
- **Chat:**
  - Press Enter to type, Enter to send and Esc to cancel. The player stands still while typing,
    and story events wait.
  - Channels: everyone, or `/p` for the party.
  - Commands: `/invite <name>`, `/accept`, `/decline`, `/leave`, `/who` and `/help`.
  - The host strips markup, cuts messages to 200 characters, and allows 5 messages per 5 seconds.
  - Joins, leaves and party news appear in the chat.
- **Parties:**
  - Invite from chat or from the Multiplayer panel's player list. Accept or decline in chat or
    with the panel's buttons. Up to 4 members.
  - The leader is marked with ★. The lead passes on if the leader leaves, and a party of one
    disbands.
  - The HUD party frame shows each member's name, level, health and where they are (here, or
    which floor).
  - **Shared quest kills:** a party member's kill in your scene counts for your kill quests, with a
    notice.
- **HUD status** (top right): Hosting / Online and the number of climbers.

### Files
- **New:**
  - `scripts/net/net_session.gd`: NetSession (transport, roster, host checks, chat, parties)
  - `autoload/net.gd`: the game's session, the command-line flags, logging, level updates
  - `scenes/characters/remote/remote_climber.gd`
  - `scenes/world/common/net_avatars.gd`
  - `scenes/ui/social_hud.gd` (chat, party frame, status)
  - `scenes/ui/multiplayer_panel.gd`
  - `tests/net_test.{gd,tscn}`
- **Modified:**
  - `project.godot`: the Net autoload and the `chat` action (Enter)
  - `floor_base.gd`: adds NetAvatars and SocialHud
  - `pause_menu.gd`: the Multiplayer button and panel
  - `character_model.gd`: `clip_state()` / `apply_clip_state()`
  - `story_director.gd`: waits while the player types
  - `hud.tscn`: the controls panel lists Chat
  - README: controls

### How to run
- **On one PC (two windows):**
  ```bash
  godot --path . -- --host
  godot --path . -- --join=127.0.0.1
  ```
  Then pick Continue or New Climber in each window. Use different save slots, or two
  climbers.
- **Across a network:** one player picks Pause → Multiplayer → Host a game. The others type the
  host's LAN address and press Join. Over the internet, the host forwards UDP port 24680.

### How to test
```bash
godot --headless --path . res://tests/net_test.tscn        # 107 checks (windowed: -- --shots=DIR for 5 screenshots)
godot --headless --path . res://tests/expansion_test.tscn  # 99
godot --headless --path . res://tests/save_test.tscn       # 91
godot --headless --path . res://tests/story_test.tscn      # 56
godot --headless --path . res://tests/boss_test.tscn       # 73
godot --headless --path . res://tests/world_test.tscn      # 122
godot --headless --path . res://tests/rpg_test.tscn        # 131
godot --headless --path . res://tests/combat_test.tscn     # 65
godot --headless --path . res://tests/smoke_test.tscn      # 28
godot --headless --path . res://tests/flow_test.tscn       # 9
```
- **Setup:** the net test hosts on the loopback address while Floor 1 runs. Two more NetSession
  nodes join as clients "Bram" and "Cora" over real UDP sockets in the same process.
- **What it covers:**
  - Hosting from the pause menu, joining, the roster, name clashes, version refusal and junk
    messages.
  - Remote climbers appear only in the same scene, with name, level, looks and animation. Their
    movement is smooth, and they disappear when they change scene.
  - The speed check, corrections, teleports and NaN positions.
  - Chat: markup, length and rate limits, and the chat box keys and commands.
  - Parties from chat and from the panel: party chat privacy, shared kill credit (same scene
    only), leaving and disbanding.
  - A client leaving, the host stopping, and returning to the title.
- **Also checked by hand:** two separate headless game processes, one with `--host` and one with
  `--join`. The client joined, both logged it, and the host logged the client leaving.

### Test results (2026-12-07)
- **Headless:** net 107/107, expansion 99/99, save 91/91, story 56/56, boss 73/73, world 122/122,
  rpg 131/131, combat 65/65, smoke 28/28, flow 9/9. That is 781 checks, with no script errors
  and no leaks at exit.
- **Windowed** (Intel iGPU, about 17 fps): the net test passes. The panel, remote climbers, chat,
  party frame and invite screenshots were reviewed. That review led to three fixes:
  - nameplates were shrunk to the NPC size
  - "Floor 0" became "arriving"
  - two test timings were fixed for slow frame rates

### Known issues / limitations
- **Each game runs its own enemies, loot and bosses.** Climbers see each other, chat, party and
  share kill credit, but they don't fight the same skeleton. Shared, host-simulated enemies are
  the next step.
- **No player-versus-player and no collision between climbers.** Remote climbers are visual only.
- **Saves stay local:** each climber keeps their own progress. There are no accounts, guilds,
  trading or server-side persistence. They are designed in ARCHITECTURE §10 but need a hosted
  backend.
- **Movement is trusted within the speed limit:** the host checks speed, not walls or terrain.
- **No NAT traversal or lobby browser.** You join by address.
- **Controller players can read chat but can't type** (no on-screen keyboard). Invites can be
  answered from the Multiplayer panel with a controller.

---

## ✅ Milestone 10 – The Second Gate and Korrath (complete)

### Completed features
- **The Cold Seal** (Hadda; after The Second Gate, level 8):
  - Ironbound Sentinels now drop **Cinder Cores**, coals from the old forge. That works out to
    about one per two Sentinels.
  - Bring Hadda three. She forges the heat that wakes the seal (world flag
    `second_gate_unsealed`), and the gate on the Cinder Ridge opens.
  - The sealed gate's text now points to Hadda.
- **The Cinder Forge,** a new arena beyond the Second Gate:
  - Built with the dungeon builder in forge colours, with Floor 2's Rustbone and Ironbound
    skeletons in the approach.
  - An arena gate, a lore stone (the Forge Tally) and a golden hoard chest after the fight.
- **Korrath, Warden of the Second Gate:**
  - Level 10 with 1,800 health, hitting harder than Varkhal. He wears an axe and shield, and
    rusted iron is riveted into his bones.
  - Three phases: The Forge Wakes, Rivets Glowing and White Heat.
  - Ground slams and rings of fire grow with each phase. He calls Rustbone Thralls in phases 2
    and 3.
  - He enrages at 4½ minutes and resets if you leave the arena.
  - When he falls: two epic (or better) drops from a new loot table, Floor 3 unlocked, and the
    hoard appears.
- **The Iron Warden** quest: Hadda sends you through, and Pell takes the report and gives the
  epic Sigil of the Second Gate.
- **New items:** Korrath's Cinderblade (greatsword), the Ironwarden Aegis (shield), the Sigil of
  the Second Gate and Cinder Cores.
- **Three cutscenes:**
  - the seal waking on the ridge
  - Korrath's introduction (KORRATH · Warden of the Second Gate)
  - FLOOR 3 UNLOCKED
- **Dialogue:** Pell and Hadda have new lines before, during and after.
- **Test maintenance:** story_test and world_test now count Floor 1's own content, so new floors
  don't break them.

### Files
- **All content is written by `tools/make_floor2.py`,** now extended:
  - `data/bosses/iron_warden.tres`
  - `scenes/characters/enemies/skeleton/iron_warden_model.tscn`
  - `scenes/world/dungeon/cinder_forge.tscn`, `data/floors/cinder_forge.tres`
  - `data/loot/{iron_warden,forge_hoard}.tres`
  - four items
  - `data/quests/{the_cold_seal,the_iron_warden}.tres`
  - `data/story/{events,cutscenes}/{second_gate_wakes,korrath_wakes,second_gate_open}.tres`
  - `data/lore/forge_tally.tres`
  - updated: Pell's and Hadda's dialogue, the Ironbound loot table, and the Floor 2 scene (the
    gate now leads into the forge)
- **New test:** `tests/forge_test.{gd,tscn}`
- **Updated tests:** `tests/story_test.gd`, `tests/world_test.gd`

### How to run
Play Floor 2 through The Second Gate, then talk to Hadda. Collect three cores from Ironbound
Sentinels in the quarry and on the pass, and the gate opens.

### How to test
```bash
godot --headless --path . res://tests/forge_test.tscn   # 68 checks (windowed: -- --shots=DIR for 4 screenshots)
```
The forge test covers:
- the data
- the quest chain through real dialogue
- the gate leading into the forge
- the whole fight: waking, phases, summons, defeat, loot and the hoard
- leaving, Pell's reward, and Korrath staying dead
- each cutscene becoming due at the right moment

### Test results (2026-12-09)
- **Headless:** all 11 suites pass. forge 68, net 107, expansion 99, save 91, story 56, boss 73,
  world 123, rpg 131, combat 65, smoke 28, flow 9: **850 checks**.
- **Windowed:** the forge test passes. The gate, forge, Korrath and victory screenshots were
  reviewed.

### Known issues / limitations
- **Korrath reuses the Warden's attack set** (cleave, sweep, spin) with his own phases, colours and
  summons. He doesn't have unique animations.
- **Until Milestone 11, Floor 3 was unlocked but not yet built.** Milestone 11 built it.

---

## ✅ Milestone 11 – Floors 3, 4 and 5 (complete)

### Completed features
- **A floor generator,** `tools/floorgen.py`. One Python description of a floor writes everything:
  - FloorData, and the scene: terrain, sky, camp, Waystone, zones, landmarks, props, grass,
    lakes, enemy camps, NPCs, lore stones and the sealed gate
  - two enemy types with tinted KayKit skeleton models and loot tables, and the floor's items
  - a guide and a merchant with dialogue and a shop, and four quests
  - lore entries, four story events (arrival, the gate waking, the boss's introduction, the gate
    opening)
  - the boss arena (dungeon builder) and the boss (three phases, summons, epic loot, a hoard)
  - Every floor uses Floor 2's proven layout. Each road is pinned to an even ramp by a chain of
    small plateaus, so it is always a walkable climb, whatever the terrain noise does.
- **Floor 3, Thornwild** (level 10+): a dense forest.
  - Camp: Briarhold. Guide: Wren Holloway. Herbalist and merchant: Odo Brack.
  - Thornbound Thralls and Briar Sentinels.
  - The Bramble Maze, Hollowroot (a sunken grove with a pond), the Thorn Crown.
  - Boss: **Vexis, Warden of the Third Gate**, in the Briar Throne (level 14, 2,600 health).
- **Floor 4, Mirrorfall Lakes** (level 13+): misty lakes with waterlilies.
  - Camp: Stillwater Landing. Guide: Sister Ilse. Ferrywoman and merchant: Tamsin Reed.
  - Drowned Thralls and Mirror Sentinels.
  - The Glass Shallows, Mirrorfall Mere, the Weeping Ridge.
  - Boss: **Ysolde, Warden of the Fourth Gate**, in the Drowned Chapel (level 17, 3,500 health,
    fast and shieldless).
- **Floor 5, the Sunken Dunes** (level 16+): sand dunes over a buried city, with no grass or
  rain.
  - Camp: the Oasis of Kesh, with a pool. Guide: Marek Sallow. Glass trader and merchant: Zara
    Quell.
  - Sandscour Thralls and Dune Sentinels.
  - The Buried Bazaar, Kesh Sinkhole (a tower sunk into the sand), the Sunspire Dune.
  - Boss: **Ankharet, Warden of the Fifth Gate**, in the Sunken Vault (level 20, 4,600 health).
- **Each floor has four quests:**
  1. **Welcome** (guide): meet the merchant and look at the first site.
  2. **Hunt** (merchant): kill six Thralls and two Sentinels and bring four of the floor's
     material (Briar Hearts, Mirror Shards, Sun Glass).
  3. **Survey** (guide): find the second site, climb to the ridge and examine the sealed gate.
     On the turn-in the guide opens the seal, and a cutscene shows the gate waking.
  4. **Warden** (guide): go through the gate and defeat the boss. The reward is an epic sigil.
- **The unlock chain:** Vexis unlocks Floor 4, Ysolde unlocks Floor 5. Ankharet's fall ends with
  FLOOR 5 CLEARED. Content honestly ends there: the last lore stone reads "CONTENT ENDS HERE".
- **The Waystone** lists and travels to all five floors.
- **New gear:** 25 items, including a superior healing draught (150 health), and weapons, shields,
  helmets, cloaks and sigils that scale with each floor.
- **12 lore entries,** 12 story events, 6 new NPC dialogues.
- **New audio:** music and ambience for each floor (Thornwild in F Lydian, Mirrorfall bells in
  E-flat, the Dunes in D Phrygian dominant), synthesised by `tools/make_audio.py`.

### Files
- **New tools:** `tools/floorgen.py`, `tools/make_floors_3_5.py`
- **Updated tool:** `tools/make_audio.py` (`floors_3_5()`, appended so the earlier sounds are
  unchanged)
- **Generated content:**
  - scenes: `scenes/world/floors/floor_00{3,4,5}/`,
    `scenes/world/dungeon/{briar_throne,drowned_chapel,sunken_vault}.tscn`, and 9 skeleton
    models in `scenes/characters/enemies/skeleton/`
  - `data/floors/` (6), `data/enemies/` (6), `data/bosses/` (3), `data/loot/` (12),
    `data/items/` (25), `data/merchants/` (3), `data/dialogue/` (6), `data/quests/` (12),
    `data/lore/` (12), `data/story/{events,cutscenes}/` (12 each)
- **Audio:** `assets/audio/{music,ambience}/{thornwild,mirrorfall,dunes}.ogg`
- **New test:** `tests/floors_test.{gd,tscn}`
- **Updated:** `scenes/menus/main_menu.tscn` (build label), README, ARCHITECTURE

### How to run
Play on from Floor 2: after Korrath falls, rest at a Waystone and travel to Floor 3. Each guide
starts the floor's quest chain.

### How to test
```bash
godot --headless --path . res://tests/floors_test.tscn   # 253 checks (windowed: -- --shots=DIR for 16 screenshots)
python3 tools/make_floors_3_5.py                         # regenerates Floors 3–5
```
The floors test plays each floor in turn:
- the data
- arriving at the Waystone, the camp, the music, and every enemy camp filled with the floor's
  own skeletons
- walkable roads to the ridge and to both sites
- all four quests through real dialogue, kills and zones
- the sealed gate, the guide opening it, the arena and the whole boss fight
- the unlock, the return, the sigil and the merchant's shop
- every cutscene becoming due at the right moment
- Waystone travel to all five floors

### Test results (2026-12-09)
- **Headless:** all 12 suites pass. floors 253, forge 68, net 107, expansion 99, save 91,
  story 56, boss 73, world 136, rpg 131, combat 65, smoke 28, flow 9: **1,116 checks**, with no
  errors or leaks.
- **Windowed:** the floors test passes. Camp, gate, site and boss screenshots of all three floors
  were reviewed.

### Known issues / limitations
- **All three bosses reuse the Warden's attack set** (cleave, sweep, spin). Each has its own
  phases, colours, tint, weapon and summons, but no unique animations.
- **The floors share one layout** (camp south, sites east and west, the gate north) with
  different terrain, colours, props, weather and buildings. Hand-made layouts would vary more.
- **Lakes are flat water planes.** Enemies near the shore can stand ankle-deep in them.
- **Footsteps on Floors 3–5 use the grass sounds,** including on sand.

---

## ✅ Milestone 12 – Shared enemies (complete)

### Completed features
- **The host runs the enemies of its scene for everyone there.** About 10 times a second, each
  other player in that scene gets a snapshot of the enemies within 110 m of them: position,
  facing, animation, health, and for bosses the phase, fight and enrage state.
- **Clients show copies.** A client in the host's scene empties its own enemy camps and shows
  `NetEnemy` copies of the host's enemies. The copies are drawn 0.12 s behind and interpolated, as
  other players are. They are ordinary enemies to the rest of the game: lock-on, health bars,
  damage numbers, and the boss bar with phases and enrage.
- **Hits are checked by the host.** A client's hit on a copy goes to the host, which checks:
  - the types and that the numbers are finite
  - a size between 0 and 1,500
  - at most 10 hits a second
  - that the enemy exists and is alive
  - that the player stands within 7 m of it

  The hit is then applied to the real enemy, which turns on that player. Parries work the same way.
- **Enemies fight every player.** Enemies target *climbers*: the nearest one they can fight (alive,
  not in a safe zone, not in a cutscene). On the host every other player is a climber with a
  hurtbox. An enemy's hit on a client goes to that client's game, where their own player takes it,
  so blocking, parrying and dodging work exactly as offline.
- **Boss ground attacks** are relayed and play in each client's game, where they can hurt that
  player.
- **Kill credit:** everyone who hit a shared enemy, and their party members in the scene, earns the
  kill: XP, their own loot roll, quest progress, and for a boss the defeat flag and the next floor.
  A player who didn't fight (and isn't in a fighter's party) earns nothing. Nobody is credited
  twice.
- **Leaving:** when the host leaves the scene or the game, the copies go and the client's own camps
  fill again. In scenes the host isn't in, each game runs its own enemies, as before.
- **Protocol version 2.** The movement state also says whether the player is in a safe zone or a
  cutscene. Games of different versions refuse each other, as before.

### Files
- **New:**
  - `scenes/world/common/net_enemies.gd` (host and client logic)
  - `scenes/characters/enemies/net_enemy.{gd,tscn}` (the client's copy)
  - `tests/shared_test.{gd,tscn}`, `tests/shared_client.{gd,tscn}`
- **Changed:**
  - `scripts/net/net_session.gd` (protocol 2: `_c_hit`, `_c_parry`, `_s_enemies`, `_s_hurt`,
    `_s_aoe`, `_s_credit`, `party_of`, `host_scene`)
  - `scenes/characters/enemies/enemy.gd` (climber targeting, kill-credit tracking, `data_path`)
  - `scenes/characters/enemies/boss.gd` (climber targeting, `aoe_spawned`)
  - `scenes/characters/player/player.gd` (a climber, `can_be_targeted`)
  - `scenes/characters/remote/remote_climber.gd` (targetable on the host: hurtbox, velocity, safe)
  - `scenes/world/common/net_avatars.gd` (the safe flag, `climber_hurt`, `mark_teleport`, no party
    message for shared kills)
  - `scenes/world/common/enemy_spawner.gd` (`suspend` / `resume`)
  - `scenes/world/common/floor_base.gd` (adds NetEnemies)
  - `scenes/ui/boss_bar.gd` (shows a boss copy too)
  - `autoload/event_bus.gd` (`aoe_spawned`)
  - `scenes/menus/main_menu.tscn` (build label), README, ARCHITECTURE

### How to run
Host a game, and have a second game join it. Both go to the same scene as the host, for example
Floor 1:
```bash
godot --path . -- --host
godot --path . -- --join=127.0.0.1
```
The second game's skeletons are now the host's. Fight the same skeleton from both games.

### How to test
```bash
godot --headless --path . res://tests/shared_test.tscn   # 63 checks; starts a second game process
```
The shared test has three parts:
1. **A client session in the same process** checks the protocol:
   - snapshots, only in range and only in the host's scene
   - the skeleton turning on the client, and its hits arriving as hurts
   - hits applied, and seven kinds of bad hit refused (too big, NaN, wrong types, missing fields,
     unknown enemy, negative, too far away), plus the rate limit
   - a parry, and a relayed ground attack
   - kill credit for the fighter only, then shared with the party, never twice
2. **A second Godot process joins as a real game.** Its camps empty and copies appear. The host's
   skeletons hurt it, and it kills one with XP and kill credit while the host earns nothing.
   Leaving brings its own skeletons back. Its 14 checks are written to a file and reported by the
   host.
3. **A boss copy:** the boss bar, phases, enrage, and the defeat credit (flag and floor unlock).

### Test results (2026-12-10)
- **Headless:** all 13 suites pass. shared 63, floors 253, forge 68, net 107, expansion 99,
  save 91, story 56, boss 73, world 136, rpg 131, combat 65, smoke 28, flow 9: **1,179 checks**,
  with no errors or leaks. After two test-only timing fixes, the shared test passed every run
  (10 runs in a row: 9 headless, 1 windowed).
- **Windowed:** the shared test passes with the host in a window.

### Known issues / limitations
- **Enemies are shared only in the host's scene.** Elsewhere each game runs its own. A dedicated
  server running every occupied scene would lift this.
- **The host is trusted.** A client trusts its own player's health (as in Milestone 9), so a
  modified client could ignore hurts. Fixing this needs a server that owns every player's health.
- **A client's damage number shows its raw hit.** If the host's enemy blocks it, the health bar
  shows the smaller loss a moment later.
- **Loot is personal.** Each earner rolls their own; nothing is split or traded.
- **Chests, gates, levers and quest state** stay per game.
- **Host-side hits use the client's last reported position** (up to about 0.1 s old), so the reach
  check allows 7 m.

---

## ✅ Milestone 13 – Polish: button icons and the hardcore Memorial (complete)

### Completed features
- **Button prompts are drawn as icons** for the device in use, and switch the moment you change
  device:
  - keyboard: key caps, with long names shortened (Esc, Space, Del)
  - mouse: a mouse with the pressed button lit
  - Xbox: the coloured A / B / X / Y buttons
  - PlayStation: cross, circle, square and triangle in their colours
  - Nintendo: lettered buttons
  - every controller: shoulders, triggers, sticks, the d-pad (with the pressed arm lit) and the
    small menu buttons (View, Menu, Share, Options, − and +)

  All of them are drawn in code (`ButtonIcon`), so there are no image files and they scale to
  any size.
- **Where the icons appear:**
  - the interact prompt above the action bar ("[icon] Talk to Elder Maren")
  - the dialogue box (Continue)
  - cutscenes (skip)
  - the character menu (tabs and close)
  - the shop (Leave)

  Each is a `PromptRow` template such as `"{interact}  Talk to Pell"`. Its `text` gives the same
  line in words.
- **The Memorial.** When a hardcore climber falls, their line is carved before the save is
  erased: name, level, floor and place, what felled them, foes and bosses defeated, time in the
  Spire, and the date.
  - It is kept in its own file next to the saves, newest first, at most 100 names. A damaged file
    or bad entry never breaks the game.
  - The title screen gets **The Memorial** (shown once there is a name), listing them.
  - The hardcore death screen says the name is carved on the Memorial.

### Files
- **New:**
  - `scenes/ui/button_icon.gd`, `scenes/ui/prompt_row.gd`
  - `tests/polish_test.{gd,tscn}`
- **Changed:**
  - `autoload/input_hints.gd` (`icon_spec`, `short_key`)
  - `scenes/ui/hud.gd` and `hud.tscn` (the prompt is a PromptRow)
  - `scenes/ui/dialogue_box.gd`, `cutscene_player.gd`, `character_menu.gd`, `shop_menu.gd`
  - `autoload/save_manager.gd` (`record_fallen`, `memorial`, `memorial_line`)
  - `scenes/ui/death_screen.gd`
  - `scenes/menus/main_menu.gd` and `.tscn` (the Memorial button and panel, build label)
  - `tests/world_test.gd` (reads the new prompt)
  - README, ARCHITECTURE

### How to run
- **Button icons:** walk up to an NPC. Pick up a controller and the prompt changes to its button;
  touch the keyboard and it changes back.
- **The Memorial:** start a hardcore climber, fall, and return to the title. The Memorial lists
  the climber.

### How to test
```bash
godot --headless --path . res://tests/polish_test.tscn   # 54 checks (windowed: -- --shots=DIR for 7 screenshots)
```
The polish test covers:
- the icon for each kind of button on every device
- icon sizes and redraws, and the PromptRow templates
- each game prompt following the device
- an icon sheet of all four devices (a screenshot)
- the Memorial: recorded on a hardcore death and not on an ordinary one; newest first; bad
  entries and damaged files; the 100-name cap; the title screen panel

### Test results (2026-12-10)
- **Headless:** all 14 suites pass. polish 54, shared 63, floors 253, forge 68, net 107,
  expansion 99, save 91, story 56, boss 73, world 137, rpg 131, combat 65, smoke 28, flow 9:
  **1,234 checks**, with no errors or leaks.
- **Windowed:** the polish test passes. I reviewed the icon sheet, the HUD prompt on PlayStation
  and on keyboard, the dialogue hint, the character menu, the hardcore death screen and the
  Memorial.

### Known issues / limitations
- **The F1 controls panel is still text.** It lists keyboard and controller side by side, which
  reads better as words.
- **Some in-menu buttons keep a short key name in their text** ("Drop (Del / X)").
- **The Memorial is per computer.** It lives next to the saves and isn't shared online.
- **A damaged Memorial file reads as empty,** and the next fallen climber starts a new list.

---

## ✅ Milestone 14 – Floors 6 to 20 (complete)

### Completed features
- **Fifteen new floors,** from the story bible:
  - 6 Frosthold
  - 7 Emberdeep
  - 8 the Kingdom of Aldmere
  - 9 Gloamwood
  - 10 the Bastion of the First Ten
  - 11 the Saltcliff Coast
  - 12 the Crystal Caverns
  - 13 the Sky Bridges
  - 14 the Sporewild
  - 15 the Clockwork City
  - 16 the Sunken Cathedral
  - 17 the Salt Flats
  - 18 the Storm Peaks
  - 19 the Twin-Moon Marsh
  - 20 the Hall of Echoes
- **Each floor has its own:**
  - look: sky, fog, ground, flowers, sun and weather
  - props: snow firs, volcanic spires, jungle canopy, crystal pillars, sea stacks, salt flats
  - camp layout, guide and merchant
  - two enemy types and a three-phase boss with its own arena
  - four quests, four lore entries and four cutscenes
  - a set of gear and a sigil
- **Floor 10 is the first landmark.** Aurek, Last of the First Ten, is the first "echo" of the
  story bible: a founder of the Bastion who never left. He has 60% more health than the template,
  with his own lore, arrival and introduction. Floor 20's Chorus is also stronger.
- **Difficulty rises steadily.** The recommended level goes from 16 on Floor 5 to 29 on Floor 20,
  on a curve that reaches about 98 at Floor 100. Every boss is tougher than the one below
  (landmarks tougher still), and gear, XP, gold and rewards grow with the floor. A new **Elixir of
  the Ascent** (300 health) is sold from Floor 11.
- **Snow** joins the weather (soft drifting flakes); it falls on Frosthold and the Storm Peaks.
- **New audio:** seven music and ambience pairs, shared by floors of a kind: frost, ember,
  kingdom, gloam, bastion, coast and crystal.
- **The Waystone list scrolls** (eight rows at a time, following the focused floor).
- **Floor 5 now continues.** Ankharet opens Floor 6, Marek points the way, and the vault's "content
  ends here" is chiselled away. The end of the content moves to Floor 20, whose ending says the
  Spire is still being built.

### Files
- **New:**
  - `tools/make_floors.py` (the themes and the scaling; builds every floor from 3)
  - `tests/ascent_test.{gd,tscn}`
  - `tests/floor_manifest.json` (generated)
  - Floors 6–20: 15 floor scenes and 15 arenas, plus their data (about 600 generated files)
  - 14 audio files
- **Changed:**
  - `tools/make_floors_3_5.py` (Floor 5 leads on; its build moved to `make_floors.py`)
  - `tools/make_audio.py` (`floors_6_20()`, appended)
  - `scenes/world/common/atmosphere.gd` (snow), `autoload/effects.gd` (`soft_dot()`)
  - `scenes/ui/waystone_menu.gd` (scrolling list)
  - `tests/floors_test.gd` (reads the manifest; plays 3–6, 10 and 20, or `--floors=all`)
  - the build label, README, ARCHITECTURE (themes, roadmap rows 14–17)

### How to run
Climb from Floor 5: Ankharet now opens Floor 6. To look around, rest at a Waystone once floors are
open. The list goes up to Floor 20.

### How to test
```bash
godot --headless --path . res://tests/ascent_test.tscn                 # 64 checks: every floor, 1 to 20
godot --headless --path . res://tests/floors_test.tscn                 # 497 checks: 3, 4, 5, 6, 10, 20 in full
godot --headless --path . res://tests/floors_test.tscn -- --floors=all # every floor from 3 in full (about 7 minutes)
python3 tools/make_floors.py                                           # regenerates Floors 3-20
```
- **ascent_test** loads every floor and checks it quickly:
  - its data, the unlock chain and the ending
  - that its boss is tougher than the floor below
  - quests, lore, events and sigil
  - the Waystone, camp, guide and merchant
  - enemy camps, the sealed gate, walkable roads and music
  - its arena and boss
  - snow on Frosthold
- **floors_test** plays a floor's quests, gate and boss fight in full.

### Test results (2026-12-14)
- **Headless:** all 15 suites pass with no errors or leaks: **1,602 checks**.

  | Suite | Checks |
  |---|---|
  | ascent | 64 |
  | floors | 497 |
  | polish | 54 |
  | shared | 63 |
  | forge | 68 |
  | net | 107 |
  | expansion | 99 |
  | save | 91 |
  | story | 56 |
  | boss | 73 |
  | world | 197 |
  | rpg | 131 |
  | combat | 65 |
  | smoke | 28 |
  | flow | 9 |

- **The full climb:** the floors test with `--floors=all` plays all 18 floors (3 to 20) end to
  end: 1,469 checks, all passing.
- **Windowed:** ascent_test passes. A camp and an arena screenshot of every new floor, and the snow,
  were reviewed.

### Known issues / limitations
- **The arenas share one layout** (the dungeon builder's arena) in each floor's colours, and the
  floors share one overworld layout. They differ in terrain, palette, props, buildings, weather and
  music.
- **Every model comes from the same KayKit packs,** so enemies are tinted skeletons, and buildings
  repeat between floors.
- **Writing:** Floors 6–8 and 10 have hand-written lore; the others' lore, and most dialogue, is
  built from each theme's lines, so it reads more alike.
- **Music:** seven tracks are shared among the fifteen floors.
- **Balance:** the numbers follow a formula; a full balance pass from level 1 to 100 is planned
  for Milestone 17.

---

## ✅ Milestone 15 – Floors 21 to 50 (complete)

### Completed features
- **Thirty new floors,** following the story bible's bands:
  - **21–30:** the Autumn Vineyards, the Bone Deserts, the Floating Archipelago, the Mirror Maze,
    the Vanguard's Wall, the Glass Forest, the Lava Terraces, the Library of Lost Names, the
    Aurora Tundra and the Colosseum.
  - **31–40:** the Cherry-Blossom Valley, the Rust Wastes, the Coral Kingdom, the Haunted Manor
    District, the Giant's Garden, the Inverted Castle, the Starlit Plains, the Plague Village, the
    Wind Temples and the Dragon Roost.
  - **41–50:** the Obsidian Canyon, the Moth Forests, the Frozen Sea, the Sand-Buried Metropolis,
    the Clocktower, the Elder Grove, the Thunder Steppes, the Dream Orchard, the Lumen Remnant and
    the Revelation.
- **Each new floor has its own:**
  - look, props and weather
  - camp, guide and merchant
  - two enemy types and a boss
  - quests, lore, cutscenes and gear
- **Floor 25, the Vanguard's betrayal** (landmark, hand-written). Varek Holt, the hero of the
  Vanguard of the Dawn, sealed the Twenty-Fifth Gate in a bargain with the Undercurrent so his
  guild alone could go free. The camp is held by the Refusers who stayed behind. Burning his
  banners breaks the bargain, and the boss is what the Undercurrent left of Varek.
- **Floor 49, the Lumen Remnant:** the old world shows through the cracks, with flickering light,
  "glitched" enemies and the Debugger's notes.
- **Floor 50, Mira's revelation** (landmark, hand-written). Mira Solenne, the Waystone keeper
  since Dawnhollow, admits she is an echo of a Lumen tester, number forty-two. She chooses the
  climbers' side and opens the gate, and the boss is the Undertow, the Voice of the Undercurrent.
- **More landmarks:** Floor 30 (the Colosseum) and Floor 40 (the Dragon Roost) also get stronger
  bosses.
- **Difficulty keeps rising.** Floor 50 is level 55. Every boss is tougher than the one below,
  landmark bosses tougher still.
- **New audio:** six music and ambience pairs (autumn, bloom, wastes, haunt, high wind and Lumen),
  with Floors 21–50 also reusing the earlier tracks.
- **Number words to 100** ("Forty-Second Gate") for gates, sigils and dialogue.
- **The generator checks itself.** It refuses to write if an ID is used twice or a lore entry
  breaks the game's format rule.
- **Content now ends after Floor 50,** and its ending says the Spire is still being built.

### Files
- **New:**
  - `tools/themes_21_50.py`
  - Floors 21–50: 30 floor scenes and 30 arenas, plus their data (about 1,300 generated files)
  - 12 audio files
- **Changed:**
  - `tools/make_floors.py` (`LAST = 50`, landmarks, number words, defaults for theme writing,
    the self-check)
  - `tools/make_audio.py` (`floors_21_50()`, appended)
  - `tests/floors_test.gd` (plays 3–6, 10, 25 and 50; reads the guide's short name)
  - `tests/ascent_test.gd`
  - Floor 20 (no longer the last floor), the build label, README, ARCHITECTURE

### How to run
Climb on from Floor 20: the Chorus now opens Floor 21. The Waystone list scrolls to every floor
you have opened.

### How to test
```bash
godot --headless --path . res://tests/ascent_test.tscn                 # 154 checks: every floor, 1 to 50
godot --headless --path . res://tests/floors_test.tscn                 # 578 checks: 3, 4, 5, 6, 10, 25, 50 in full
godot --headless --path . res://tests/floors_test.tscn -- --floors=all # every floor from 3 in full
python3 tools/make_floors.py                                           # regenerates Floors 3-50
```

### Test results (2026-12-14)
- **Headless:** all 15 suites pass with no errors or leaks: **1,893 checks**.

  | Suite | Checks |
  |---|---|
  | ascent | 154 |
  | floors | 578 |
  | polish | 54 |
  | shared | 63 |
  | forge | 68 |
  | net | 107 |
  | expansion | 99 |
  | save | 91 |
  | story | 56 |
  | boss | 73 |
  | world | 317 |
  | rpg | 131 |
  | combat | 65 |
  | smoke | 28 |
  | flow | 9 |

- **The full climb:** `--floors=all` plays all 48 floors (3 to 50) end to end: **3,899 checks**,
  all passing.
- **Windowed:** ascent_test passes. I reviewed a camp and an arena screenshot of each of Floors
  21–50.

### Known issues / limitations
- **The same limits as Milestone 14:**
  - one overworld layout and one arena layout, in each floor's colours
  - KayKit models only (tinted skeletons, repeating buildings)
  - formula balance
- **Writing:** only the landmark floors (10, 25, 50) and Floor 49 have fully hand-written lore and
  scenes. The others' lore, arrival and boss lines come from each theme's names and places, and
  read alike.
- **Music:** thirteen tracks are shared among the forty-five floors from 6 to 50.
- **Some themes are suggested rather than built.** The Coral Kingdom is lagoons, not underwater.
  The Inverted Castle and the Clocktower are named and coloured that way, but use the shared
  layout.

---

## ✅ Milestone 16 – Floors 51 to 90 (complete)

### Completed features
- **Forty new floors,** following the story bible's bands:
  - **51–60:** the Stitched Floors, the Gravity Islands, the Abyssal Trench, the Painted World,
    the Beast Kingdom, the Silent City of Echoes, the Crystal Sea, the Phantom Railway, the Ash
    Cathedral, the Undercurrent Breach.
  - **61–70:** the Sky Whale Migration, the Mechanical Forest, the Labyrinth of Doors, the
    Volcanic Archipelago, the Moonlit Monastery, the Lumen Forge Office, the Tidal Fortress, the
    Mirror of the Past, the Black-Ice Peaks, the Twin Wardens.
  - **71–80:** the Overgrown Wreckage, the Nightmare Carnival, the Cloud Citadel, the Sunless
    Jungle, Corin's Workshop, the Dragon Graveyard, the Citadel of Guilds, the World-Tree Roots,
    the Frozen Time, the Floor of the Fallen.
  - **81–90:** the Heaven's Gate Meadows, the Collapsing Floors, the Starfall Desert, the Silver
    Kingdom, the Prison of the Undercurrent, the Hall of Every Boss, the Ocean of Glass, the Last
    Town, the Storm of Memories, the Keystone Approach.
- **Hand-written landmarks:**
  - **60, the Undercurrent Breach.** The Lanternbearers hold the last line at a crack in the Spire;
    the boss is the Breach itself.
  - **66, the Lumen Forge Office.** The meta floor: the studio that built the Spire, with Corin's
    desk, the whiteboard plan and the unclosed bug report: TESTERS IN LUMEN NOT WAKING UP.
  - **75, Corin found.** Corin Ashvale, the Architect, is the floor's guide. He explains the
    announcement and the Keystone override, and the boss is the Undercurrent's copy of him.
  - **80, the Floor of the Fallen.** Every fallen climber's echo gathers here. The vigil book is
    the in-world end of the hardcore Memorial, and the boss is made of every climber who fell.
  - **88, the Last Town.** The Final Waystone: a warm town like Dawnhollow grown old, where the
    boss is the homesickness that wants you to stay. It plays the Dawnhollow theme.
- **More stronger bosses:** Floors 70 (the Twin Wardens) and 90 (the Keystone Approach).
  Floor 90 is level 90.
- **Five new music and ambience pairs:** undercurrent, carnival, heaven, machine and abyss.
- **A theme can name its own ambience** (the Last Town uses the Dawnhollow music with the meadow
  ambience).
- **The self-check earned its keep.** It caught four IDs used twice and a lore title over the
  limit before anything was written.
- **Content now ends after Floor 90,** and its ending says the Spire is still being built.

### Files
- **New:**
  - `tools/themes_51_90.py`
  - Floors 51–90: 40 floor scenes and 40 arenas, plus their data (about 1,700 generated files)
  - 10 audio files
- **Changed:**
  - `tools/make_floors.py` (`LAST = 90`, landmarks, more name prefixes, per-theme ambience,
    shorter default lore titles)
  - `tools/make_audio.py` (`floors_51_90()`, appended)
  - `tests/floors_test.gd` (also plays 75 and 90)
  - Floor 50 (no longer the last floor), the build label, README, ARCHITECTURE

### How to run
Climb on from Floor 50: the Undertow now opens Floor 51.

### How to test
```bash
godot --headless --path . res://tests/ascent_test.tscn                 # 274 checks: every floor, 1 to 90
godot --headless --path . res://tests/floors_test.tscn                 # 740 checks: 3-6, 10, 25, 50, 75, 90 in full
godot --headless --path . res://tests/floors_test.tscn -- --floors=all # every floor from 3 in full (about 40 minutes)
python3 tools/make_floors.py                                           # regenerates Floors 3-90
```

### Test results (2026-12-14)
- **Headless:** all 15 suites pass with no errors or leaks: **2,335 checks**.

  | Suite | Checks |
  |---|---|
  | ascent | 274 |
  | floors | 740 |
  | world | 477 |
  | rpg | 131 |
  | net | 107 |
  | expansion | 99 |
  | save | 91 |
  | boss | 73 |
  | forge | 68 |
  | combat | 65 |
  | shared | 63 |
  | story | 56 |
  | polish | 54 |
  | smoke | 28 |
  | flow | 9 |

- **The full climb** (`--floors=all`, all 88 floors from 3 to 90, about 40 minutes) ran 7,139
  checks. 7,136 passed. The 3 failures were all on Floor 88: the test assumed every floor's
  ambience matches its music, and the Last Town deliberately pairs the Dawnhollow music with the
  meadow ambience. The test now reads the ambience from the manifest. Floors 87–89 and the default
  sample pass on the final build; the full climb has not been rerun since that fix.

### Known issues / limitations
- **The same limits as Milestones 14 and 15:**
  - one overworld layout and one arena layout
  - KayKit models only
  - formula balance
  - generated lore and dialogue on non-landmark floors
- **Music:** eighteen tracks are shared among the 85 floors from 6 to 90.
- **Themes are suggested by names, colours, props and writing.** The Gravity Islands don't change
  gravity, the Frozen Time doesn't stop time, and the Labyrinth of Doors has no doors.

---

## ✅ Milestone 17 – Floors 91 to 100, the Keystone and the balance pass (complete)

### Completed features
- **The trials, Floors 91–99.** The Undercurrent replays earlier floors as it remembers them:
  - the Verdant Reach, the Ironvein Highlands, Thornwild, Mirrorfall, the Sunken Dunes,
    Frosthold, Emberdeep and the Bastion
  - then a last trial of the Undercurrent itself

  Each is darker and purpler, plays the original floor's music over the Undercurrent's ambience,
  and is guarded by an **Unmade** echo of that floor's warden: Varkhal, Korrath, Vexis, Ysolde,
  Ankharet, Isolde, Gorrak, Aurek, and on Floor 99 Varek Holt. All of it is hand-written: lore
  that answers the floor you remember, and endings for Aurek and Varek.
- **Floor 100, the Keystone.**
  - Corin guides the last floor, and the Lanternbearers' last stores are there.
  - The boss is the Undercurrent itself, "That Which Kept Them", with 2.2× health.
  - **The ending:** "THE KEYSTONE TURNS · Everyone wakes up". Light runs down the Spire, the login
    lock breaks, forty thousand people wake, and so do the echoes (Mira fades, and somewhere a
    tester called Solenne wakes up).
- **A measured balance pass, Floor 3 to Floor 100:**
  - The generator models the climber who arrives on each floor using the game's own formulas,
    and sets enemy health and damage to target fight lengths.
  - Each floor's XP carries the climber to the next floor's level.
  - Before the pass, the climber pulled ahead badly: a thrall died in 3 hits on Floor 6 and in
    1.2 on Floor 96, bosses shrank from 39 hits to 13, and each floor gave about 5 levels (the
    cap would have come around Floor 20).
  - **After:**

    | Measure | Range |
    |---|---|
    | Thrall: hits to kill | 4.0 – 5.5 |
    | Thrall: hits to survive | 15 – 12 |
    | Sentinel: hits to kill | 7 – 10 |
    | Sentinel: hits to survive | 11 – 8 |
    | Boss: hits to kill | 45 – 70 (154 for the Keystone) |
    | Boss: hits to survive | 8 – 3.7 |
    | Levels per floor | about 1 (3.7 on Floors 3–4, where the curve jumps) |

  - A simulated climb on XP alone reaches level 22 by Floor 10, 58 by Floor 50 and 100 at
    Floor 98. It is never behind the next floor's level, and at most 3 ahead.
- **The game is complete from Floor 1 to Floor 100.**

### Files
- **New:**
  - `tools/themes_91_100.py`
  - `tests/balance_test.{gd,tscn}`
  - Floors 91–100 (10 floor scenes, 10 arenas, their data)
- **Changed:**
  - `tools/make_floors.py` (`LAST = 100`, the Keystone ending, `rebalance()` and the climber
    model, gate IDs without spaces)
  - every generated floor's enemy, boss and quest XP numbers (Floors 3–100; Floors 1–2 are the
    hand-tuned tutorial)
  - `tests/floors_test.gd` (also plays Floor 100), `tests/ascent_test.gd` (the Keystone ending,
    landmark comparison)
  - the build label, README, ARCHITECTURE

### How to run
Climb on from Floor 90, or open the Waystone list once the floors are unlocked. Floor 100's
ending plays when you return through the Keystone gate after the fight.

### How to test
```bash
godot --headless --path . res://tests/balance_test.tscn                 # 13 checks, plus the table of all 100 floors
godot --headless --path . res://tests/ascent_test.tscn                  # 304 checks: every floor, 1 to 100
godot --headless --path . res://tests/floors_test.tscn                  # 821 checks: 3-6, 10, 25, 50, 75, 90, 100 in full
godot --headless --path . res://tests/floors_test.tscn -- --floors=all  # every floor from 3 in full (about 45 minutes)
python3 tools/make_floors.py                                            # regenerates Floors 3-100
```

### Test results (2026-12-15)
- **Headless:** all 16 suites pass with no errors or leaks: **2,499 checks**.

  | Suite | Checks |
  |---|---|
  | floors | 821 |
  | world | 517 |
  | ascent | 304 |
  | rpg | 131 |
  | net | 107 |
  | expansion | 99 |
  | save | 91 |
  | boss | 73 |
  | forge | 68 |
  | combat | 65 |
  | shared | 63 |
  | story | 56 |
  | polish | 54 |
  | smoke | 28 |
  | balance | 13 |
  | flow | 9 |

- **The full climb** (`--floors=all`, Floors 3–100) was not rerun after the balance pass. The
  default sample (3–6, 10, 25, 50, 75, 90, 100) and Floors 99–100 were played in full on the final
  build, and ascent_test loads and checks all 100 floors.

### Known issues / limitations
- **The same limits as the earlier floor milestones:**
  - one overworld layout and one arena layout
  - KayKit models only
  - landmark and trial floors are hand-written, the rest built from each theme's lines
- **The balance is a model,** not play-testing. It assumes a climber who spends points 40%
  strength and 40% vitality and wears that floor's Common shop gear. Rarer drops, skills, blocking
  and dodging all make fights easier than the table says, and different builds will feel
  different.
- **Floors 1 and 2 (the tutorial) are not rebalanced.** They level a new climber quickly by
  design.
- **The ending is a cutscene.** The game carries on after it, so you can climb back down.
  (Milestone 18 added the end credits after it.)

---

## ✅ Milestone 18 – Release: builds, the release check and the end credits (complete)

### Completed features
- **Linux and Windows builds.** `export_presets.cfg` has a Linux and a Windows Desktop preset
  (x86_64, release). Both leave the tests, tools and docs out of the game data.
  `tools/export.sh` builds both into `build/` and adds a `README.txt` (how to run, where saves
  live, the multiplayer port) and `licenses/` beside the game: the Godot Engine, Cinzel and
  KayKit licences. It then zips each one as `build/Aetherbound-1.0-<os>-x86_64.zip`. `build/`
  is git-ignored.
- **Export templates.** The official Godot 4.7.2 templates, from the godotengine/godot GitHub
  release. Only `linux_release.x86_64` and `windows_release_x86_64*.exe` are installed.
- **The release check.** Release templates won't load a scene named on the command line. So a
  third preset, "Linux (release check)", sets the feature tag `release_check`, and
  `project.godot`'s `run/main_scene.release_check` makes `tests/export_check.tscn` the main
  scene in that build only. `tools/export.sh check` builds it and runs it. Inside the exported
  game it:
  - checks all 100 floors are in the pack
  - loads the title screen
  - creates a character and loads Floor 1
  - saves to a test folder, returns to the title, and loads the save again
  - travels to Floor 100 and plays the Keystone ending through to the credits
  - returns to the title
  - deletes its test saves afterwards
- **End credits.** The Keystone ending now fades to black after Corin's farewell and rolls the
  credits (`CreditsRoll`, about 45 seconds), then fades back into the game.
  - Hold interact to speed it up; pause ends it.
  - It is a new cutscene command, `credits`. Skipping the whole ending skips the roll too.
- **One credits list.** `scripts/story/credits.gd` holds the credits. The main menu's Credits
  panel and the end roll both read it. It lists every KayKit pack the game ships (the old menu
  text named two of the four), the font, the engine and the audio's source. The roll's farewell
  is left off the menu.
- **Open sky above Floor 100.** Every floor draws the next floor's island overhead, and the top
  of the Spire did too, against its own arrival line ("nothing above you but sky"). The
  generator now leaves it out on the last floor.
- **Fixes:**
  - The README said 54 sound files; there are 90.
  - The main menu label now reads "Version 1.0".

### Files
- **New:**
  - `export_presets.cfg`
  - `tools/export.sh`
  - `.gitignore` (`build/`)
  - `scripts/story/credits.gd`
  - `scenes/ui/credits_roll.gd`
  - `tests/release_test.{gd,tscn}`
  - `tests/export_check.{gd,tscn}`
- **Changed:**
  - `scenes/ui/cutscene_player.gd` and `scripts/story/cutscene.gd` (the `credits` command)
  - `scenes/menus/main_menu.{gd,tscn}` (shared credits, a taller panel, the version label)
  - `project.godot` (the release-check main scene)
  - `tools/make_floors.py` (credits in the ending; no island above Floor 100)
  - `tools/floorgen.py` (`floor_above`)
  - Floor 100's scene and story data (regenerated)
  - README, ARCHITECTURE

### How to run
```bash
tools/export.sh                  # build/linux/Aetherbound.x86_64 and build/windows/Aetherbound.exe, plus zips
build/linux/Aetherbound.x86_64   # play the Linux build
```
On Windows, unzip `Aetherbound-1.0-windows-x86_64.zip` and run `Aetherbound.exe`.

### How to test
```bash
godot --headless --path . res://tests/release_test.tscn   # credits, the roll, the credits command, presets
tools/export.sh check                                      # the exported game, end to end (add SHOTS=DIR for screenshots)
godot --headless --path . res://tests/floors_test.tscn -- --floors=all   # every floor from 3 in full
```

### Test results (2026-12-15)
- **Headless:** all 17 suites pass with no errors or leaks: **2,556 checks**.

  | Suite | Checks |
  |---|---|
  | floors (default sample) | 821 |
  | world | 517 |
  | ascent | 304 |
  | rpg | 131 |
  | net | 107 |
  | expansion | 99 |
  | save | 91 |
  | shared | 77 |
  | boss | 73 |
  | forge | 68 |
  | combat | 65 |
  | story | 56 |
  | polish | 54 |
  | release (new) | 43 |
  | smoke | 28 |
  | balance | 13 |
  | flow | 9 |

  Shared's 77 includes the 14 checks the host makes of what the client process reports (they were
  left out of Milestone 17's count of 63). Nothing in it changed.
- **The full climb, finally rerun on the balanced build:** `floors_test -- --floors=all` played
  every floor from 3 to 100 in full with **7,949 checks, all passing**, no errors or leaks.
- **The release check in the exported Linux build** (`tools/export.sh check`): **21 checks, all
  passing**. Screenshots were taken of the title, Floor 1, Floor 100, THE KEYSTONE TURNS (now with
  open sky) and the credits roll.
- **Builds:** `build/Aetherbound-1.0-linux-x86_64.zip` (57 MB) and
  `build/Aetherbound-1.0-windows-x86_64.zip` (66 MB). Neither export logged an error or warning.
- **Windowed:** release_test also passes in a window. The first windowed run failed 2 roll checks
  because the test assumed a frame rate; it now waits on time instead. The screenshot showed
  the taller credits panel over the menu subtitle and version label, which is also fixed.

### Known issues / limitations
- **The Windows build was exported but not run.** This machine is Linux. It uses the same game
  data as the Linux build, which the release check ran, but nobody has started it on Windows.
- **No icon or version details in the Windows .exe.** Changing them needs `rcedit`, which isn't
  installed, so `application/modify_resources` is off and the .exe has Godot's default icon.
- **Unsigned builds.** Windows SmartScreen may warn on first launch.
- **Linux and Windows x86_64 only.** No macOS (it needs signing and notarisation on a Mac) and no
  ARM builds.
- **Skipping the ending skips the credits.** They are still in the main menu.
- **The rest is as in Milestone 17:**
  - one overworld layout and one arena layout
  - KayKit models only
  - the balance is a model, not play-testing

---

## Later
- Version 1.0 is built. Also possible:
  - a test of the Windows build on real hardware
  - an .exe icon (needs rcedit)
  - more overworld and arena layouts
  - a dedicated server (enemies shared in every scene)
  - unique boss attack sets
  - accounts, guilds and trading
