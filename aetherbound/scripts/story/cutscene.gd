## A scripted scene as text (data/story/cutscenes/*.tres), played by the CutscenePlayer with its
## own camera, letterbox bars and subtitles. One command per line; blank lines and # are ignored.
##
##   cut A look B                 place the camera at A looking at B
##   shot A -> B 4.0 look C [-> D] move the camera from A to B over 4 s (eased) while looking at C
##                                (or from C to D). Doesn't wait: following commands run alongside.
##   waitshot                     wait until the current shot has finished
##   wait 1.5                     wait
##   say Speaker: text            a subtitle line; waits about as long as it takes to read
##                                (interact / accept skips ahead). Without "Speaker:" it's narration.
##   title Big text | small text  a title card that fades in and out (doesn't wait)
##   fade out 0.8 / fade in 0.8   fade to or from black (waits)
##   flag name                    set a world flag (also applied when the scene is skipped)
##   anim @Path clip              play a clip once on the CharacterModel under that node
##   credits                      roll the end credits (CreditsRoll) and wait until they end
##
## Points: "x,y,z" (relative to the scene's FloorBase), "@Node/Path", "@Node/Path+x,y,z",
## "@player" or "@boss" (each with an optional "+x,y,z" offset).
class_name Cutscene
extends Resource

@export var id := ""
@export_multiline var lines := ""


## The commands as [command, rest of line] pairs.
func commands() -> Array:
	var out := []
	for raw in lines.split("\n"):
		var line := raw.strip_edges()
		if line == "" or line.begins_with("#"):
			continue
		var space := line.find(" ")
		if space < 0:
			out.append([line, ""])
		else:
			out.append([line.substr(0, space), line.substr(space + 1).strip_edges()])
	return out


## Problems in the script (unknown commands, malformed shots). Empty when valid.
func errors() -> PackedStringArray:
	var errs := PackedStringArray()
	for c in commands():
		var cmd: String = c[0]
		var rest: String = c[1]
		match cmd:
			"cut":
				if not " look " in rest:
					errs.append("cut needs 'look': %s" % rest)
			"shot":
				if not ("->" in rest and " look " in rest):
					errs.append("shot needs 'A -> B seconds look C': %s" % rest)
			"wait":
				if not rest.is_valid_float():
					errs.append("wait needs seconds: %s" % rest)
			"fade":
				var parts := rest.split(" ", false)
				if parts.size() != 2 or not parts[0] in ["in", "out"] or not parts[1].is_valid_float():
					errs.append("fade needs in|out seconds: %s" % rest)
			"credits":
				if rest != "":
					errs.append("credits takes nothing after it: %s" % rest)
			"say", "title", "flag", "anim", "waitshot":
				pass
			_:
				errs.append("unknown command '%s'" % cmd)
	return errs
