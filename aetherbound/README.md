# Aetherbound – The Last Ascent

A 3D fantasy MMORPG-inspired survival adventure, built with **Godot 4.7** and GDScript. Forty thousand
players are trapped inside a virtual world of one hundred floating floors, and the only way out is up.

**Status:** Milestones 1 (Foundation), 2 (Combat), 3 (RPG systems), 4 (World), 5 (Boss),
6 (Story), 7 (Save + death), 8 (Polish, audio and expansion), 9 (Multiplayer), 10 (the Second Gate), 11 (Floors 3–5), 12 (Shared enemies), 13 (Polish), 14 (Floors 6–20), 15 (Floors 21–50), 16 (Floors 51–90), 17 (Floors 91–100 and the Keystone) and 18 (Release: builds and credits) are
complete: the whole climb, from Floor 1 to Floor 100, as version 1.0 for Linux and Windows.
That covers the title screen, character creation, the Floor 1 world, third-person movement and
camera, melee combat (combos, heavies, block/parry, dodge, stamina, lock-on), two skeleton enemy
types with AI, XP and levels, attributes, a 40-slot pack with weight, equipment shown on the
knight, item rarity, loot drops, four skills and healing draughts. Milestone 4 added five NPCs
with branching dialogue, four quests with a tracker and journal, a merchant, and the Hollow Crypt
dungeon (navmesh AI, levers, gates, chests, a unique Crypt Warden). Milestone 5 added the Floor 1
boss: Varkhal, Warden of the First Gate, in Warden's Keep, with three phases, telegraphed
ground attacks, summons, enrage, a boss bar, epic loot and the Floor 2 unlock. Milestone 6 added the story layer: data-driven story events,
letterboxed cutscenes with camera rails (the intro, the crypt, the Keep seal, Varkhal and the
First Gate), a conversation camera, and six lore stones collected in the journal. Milestone 7
added saving: three slots, autosave, resting at Waystones, Continue and Load Game on the title
screen, a death screen with choices, and a one-life hardcore mode. Milestone 8 added sound, music and ambience with volume
settings, particle effects, a day and night cycle, weather, controller-aware button prompts,
Floor 2 (the Ironvein Highlands: new enemies, NPCs, a smith, three quests) and travel between
floors by Waystone. Milestone 9 added multiplayer: host or join a game, see other climbers in
your world, chat, and form parties that share quest kill credit. Milestone 10 opened the Second Gate: Hadda's
quest to wake its seal, the Cinder Forge, and Korrath, Warden of the Second Gate, who unlocks Floor 3. Milestone 11 added Floors 3, 4 and 5 (Thornwild,
Mirrorfall Lakes and the Sunken Dunes), each with its own camp, guide, merchant, enemies, four quests,
lore, a sealed gate and a boss. Milestone 12 shared
the enemies in multiplayer: in the host's scene everyone fights the same skeletons and bosses, and
everyone who fought earns the kill. Milestone 13 drew the button prompts as icons for keyboard,
mouse and Xbox, PlayStation and Nintendo controllers, and added the Memorial of fallen hardcore
climbers to the title screen. Milestone 14 took the climb to Floor 20, from Frosthold to the Hall of
Echoes, with a landmark boss on Floor 10. Milestone 15 continued to Floor 50: thirty more floors, with
the Vanguard's betrayal on Floor 25 and Mira's revelation on Floor 50. Milestone 16 climbed to Floor 90:
the Undercurrent breach, the Lumen Forge office, Corin found on Floor 75, the Floor of the Fallen and
the Last Town. Milestone 17 finished the climb: nine trial floors where the Undercurrent replays
earlier floors, Floor 100 and the Keystone ending, and a balance pass from level 1 to 100. There is also a character menu, HUD, pause menu, settings and automated tests.
See [docs/MILESTONES.md](docs/MILESTONES.md).

## Run
```bash
godot --path . --import    # first run only
godot --path .
```
Needs Godot 4.4 or newer (developed and tested on 4.7.2 stable).

## Build (Linux and Windows)
```bash
tools/export.sh            # build/linux/ and build/windows/, each zipped as build/Aetherbound-1.0-<os>-x86_64.zip
tools/export.sh check      # builds a release-check copy and runs it: title, Floor 1, save, load, Floor 100, the ending
```
Needs Godot 4.7.2's official export templates (see the top of `tools/export.sh`). Each build has
the game, its `.pck`, a `README.txt` and the third-party licences in `licenses/`. The tests,
tools and docs are left out of the game data.

## Multiplayer
Pause → Multiplayer → **Host a game**, and others **Join** your address (UDP port 24680; forward it
for play over the internet). On one PC, try two windows:
```bash
godot --path . -- --host
godot --path . -- --join=127.0.0.1
```
Enemies are shared in the scene the host is in: everyone there fights the same skeletons and
bosses, run by the host. In any other scene each player's game runs its own. Everyone who hits an
enemy (and their party members nearby) earns the kill, with their own loot. All players need the
same version of the game.

## Controls
| | Keyboard / mouse | Controller |
|---|---|---|
| Move | WASD | Left stick |
| Camera | Mouse (click to capture), arrows | Right stick |
| Zoom | Wheel | D-pad down (cycles near / middle / far) |
| Sprint / Walk | Shift / Alt | L3 / tilt lightly |
| Jump / Dodge roll | Space / Ctrl | Cross (A) / Circle (B) |
| Talk / open / pull / use stairs / use a Waystone (rest, or travel between floors) | E | Cross (A) |
| Dialogue: continue / pick a choice | E, Space, click / 1–9 or click | Cross / D-pad + Cross |
| Light / Heavy attack | Left / Right click | R1 / R2 |
| Block (parry: just before the hit) | hold Q | hold L1 |
| Lock on / switch target | Tab or middle click / flick mouse | R3 / flick right stick |
| Skills 1–4 | 1 2 3 4 | Square, Triangle, D-pad left, D-pad right |
| Drink a healing draught | R | D-pad up |
| Character and pack | I | Share (Back) |
| Drop selected item (in the menu) | Delete or X | Triangle |
| Menu tabs: Character / Journal | Q / E | L1 / R1 |
| Shop: buy or sell the selected item | double- or right-click | Cross |
| Cutscene: next line / skip | E, Space / Esc | Cross / Circle |
| Pause (and Multiplayer: host, join, invite) | Esc | Options |
| Chat (online): type, Enter to send, Esc to cancel; `/p` party, `/invite`, `/accept`, `/who`, `/help` | Enter | |
| Help / FPS / Fullscreen | F1 / F3 / F11 | |

## Tests
```bash
godot --path . res://tests/smoke_test.tscn   # gameplay checks (add: -- --shots=DIR for screenshots)
godot --path . res://tests/flow_test.tscn    # title → floor → pause → title
godot --path . res://tests/combat_test.tscn  # combat, enemies, lock-on, defeat
godot --path . res://tests/rpg_test.tscn     # XP, items, loot, skills, character menu
godot --path . res://tests/world_test.tscn   # NPCs, dialogue, quests, shop, the Hollow Crypt
godot --path . res://tests/boss_test.tscn    # Warden's Keep and the Varkhal fight
godot --path . res://tests/story_test.tscn   # story events, cutscenes, conversation camera, lore
godot --path . res://tests/save_test.tscn    # save slots, autosave, loading, death screen, hardcore
godot --path . res://tests/expansion_test.tscn  # audio, effects, day/night, weather, prompts, Floor 2, travel
godot --path . res://tests/forge_test.tscn   # the Second Gate, the Cinder Forge, Korrath
godot --path . res://tests/floors_test.tscn  # floors played in full (3–6, 10, 25, 50, 75, 90, 100; -- --floors=all for every one)
godot --path . res://tests/net_test.tscn     # multiplayer: hosting, joining, remote climbers, chat, parties
godot --path . res://tests/shared_test.tscn  # shared enemies (starts a second game process as the client)
godot --path . res://tests/polish_test.tscn  # button icons, the hardcore Memorial
godot --path . res://tests/ascent_test.tscn  # every floor, 1 to 100, checked quickly
godot --path . res://tests/balance_test.tscn # the balance of the climb, measured floor by floor
godot --path . res://tests/release_test.tscn # credits, the end-credits roll, export presets
# add --headless before --path to run without a window
# tests save to user://test_saves/, never to your real saves
```

## Docs
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): systems, folder layout, scenes, input map,
  save/multiplayer design, roadmap and story bible
- [docs/MILESTONES.md](docs/MILESTONES.md): what's done, how to test it, known issues, what's next

## Credits
- **Characters and environment models:** [KayKit](https://kaylousberg.com) Adventurers (the knight
  and the Dawnhollow NPCs), Skeletons, Medieval Hexagon and Dungeon Remastered packs by Kay
  Lousberg, CC0. They are downloaded from the KayKit GitHub repositories; each asset folder
  includes the licence.
- **Title font:** Cinzel, SIL Open Font License 1.1.
- **Audio:** all 90 sound effects, music and ambience loops are original. They are synthesised
  from code by `tools/make_audio.py` (numpy, SciPy, ffmpeg), and no samples or recordings are
  used. Re-run the script to regenerate them.
- **Engine:** Godot Engine 4.7 (MIT licence). Its licence is copied into each build's `licenses/`.
- The same credits are in the game: main menu → Credits, and the end-credits roll after the
  Keystone ending. Both read `scripts/story/credits.gd`.
- **Everything else** is original and generated in code: terrain, grass, water, clouds, weather,
  particles, waystones, islands, gates, levers, stair arches, the button icons and the UI. All dialogue, quests and
  lore are original writing.
- **Floors 2–100** are written by `tools/make_floor2.py` and `tools/make_floors.py` (Floors 3–5 are
  described in `tools/make_floors_3_5.py`, Floors 6–20 as themes in `make_floors.py`, Floors 21–50,
  51–90 and 91–100 in `tools/themes_21_50.py`, `themes_51_90.py` and `themes_91_100.py`, all built by the
  shared generator `tools/floorgen.py`). Re-run them to regenerate the floors' data and scenes.

Aetherbound is an original work. Its world, characters and story are not based on any existing franchise.
