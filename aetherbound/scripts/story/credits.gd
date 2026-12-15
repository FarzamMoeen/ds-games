## The game's credits, in one place: the main menu's Credits panel and the end-credits roll after
## the Keystone both read them from here, so they can't drift apart. Every third-party asset the
## game ships is listed with its author and licence; the licence files themselves are in each
## asset folder and are copied next to exported builds (see tools/export.sh).
class_name Credits
extends RefCounted

const TITLE := "Aetherbound"
const SUBTITLE := "The Last Ascent"


## [heading, [lines]] in display order.
static func sections() -> Array:
	return [
		["An original game", [
			"Built with Godot Engine 4 (MIT licence, godotengine.org).",
			"World, characters, story, dialogue, quests and lore are original.",
		]],
		["Characters and models", [
			"KayKit Adventurers Character Pack by Kay Lousberg (kaylousberg.com), CC0",
			"KayKit Character Pack: Skeletons by Kay Lousberg, CC0",
			"KayKit Medieval Hexagon Pack by Kay Lousberg, CC0",
			"KayKit Dungeon Remastered by Kay Lousberg, CC0",
		]],
		["Font", [
			"Cinzel by The Cinzel Project Authors, SIL Open Font License 1.1",
		]],
		["Music, ambience and sound", [
			"Every track, loop and sound effect is original,",
			"synthesised from code. No samples or recordings are used.",
		]],
		["Made in code", [
			"Terrain, grass, water, clouds, weather, particles,",
			"waystones, floating islands, gates and the button icons.",
			"All hundred floors are built by the game's floor generator.",
		]],
		["Thank you for climbing", [
			"The Keystone has turned. Everyone is waking up.",
			"The Spire will remember you.",
		]],
	]


## The credits as one block of text, for the main menu panel.
static func as_text() -> String:
	var parts: PackedStringArray = ["%s - %s" % [TITLE, SUBTITLE]]
	for s in sections():
		if s[0] == "Thank you for climbing":
			continue                    # the roll's farewell; it would spoil the ending on the menu
		parts.append("")
		parts.append(String(s[0]).to_upper())
		for line in s[1]:
			parts.append(String(line))
	return "\n".join(parts)
