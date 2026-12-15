#!/usr/bin/env bash
# Build the release versions of Aetherbound for Linux and Windows (x86_64) into build/, each with
# the third-party licences and a short read-me beside the game, then zip each one.
#
# Needs: Godot 4.7.2 on PATH (or GODOT=/path/to/godot) and its official export templates
# installed (Editor > Manage Export Templates, or extract linux_release.x86_64 and
# windows_release_x86_64*.exe from Godot_v4.7.2-stable_export_templates.tpz into
# ~/.local/share/godot/export_templates/4.7.2.stable/). Presets are in export_presets.cfg; the
# tests, tools and docs folders are left out of the game data.
#
#   tools/export.sh            # both
#   tools/export.sh linux      # one
#   tools/export.sh check      # build the release check (tests/export_check.gd) and run it
set -euo pipefail

cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
VERSION="1.0"
targets=("${@:-linux windows}")
targets=(${targets[@]})

"$GODOT" --headless --path . --import >/dev/null 2>&1 || true

for t in "${targets[@]}"; do
	case "$t" in
		linux)   preset="Linux";           out="build/linux/Aetherbound.x86_64" ;;
		windows) preset="Windows Desktop"; out="build/windows/Aetherbound.exe" ;;
		check)   preset="Linux (release check)"; out="build/check/Aetherbound.x86_64" ;;
		*) echo "unknown target: $t (linux or windows)"; exit 1 ;;
	esac
	dir="$(dirname "$out")"
	rm -rf "$dir"
	mkdir -p "$dir/licenses"
	mkdir -p build
	echo "== Exporting $preset"
	log="build/export-$t.log"
	"$GODOT" --headless --path . --export-release "$preset" "$out" >"$log" 2>&1 || true
	grep -E "ERROR|WARNING" "$log" | sed 's/^/   /' || true
	[ -f "$out" ] && [ -f "${out%.*}.pck" ] || { echo "export of $preset failed: see $log"; exit 1; }
	if [ "$t" = check ]; then
		chmod +x "$out"
		echo "== Running the release check"
		"$out" -- ${SHOTS:+--shots="$SHOTS"}
		continue
	fi

	cp assets/fonts/OFL.txt                               "$dir/licenses/Cinzel-OFL.txt"
	cp assets/characters/kaykit/LICENSE.txt               "$dir/licenses/KayKit-Adventurers.txt"
	cp assets/characters/kaykit_skeletons/LICENSE.txt     "$dir/licenses/KayKit-Skeletons.txt"
	cp assets/environment/kaykit_medieval/LICENSE.txt     "$dir/licenses/KayKit-Medieval-Hexagon.txt"
	cp assets/environment/kaykit_dungeon/LICENSE.txt      "$dir/licenses/KayKit-Dungeon-Remastered.txt"
	cat > "$dir/licenses/Godot-Engine.txt" <<'EOF'
This game uses Godot Engine, available under the following license:

Copyright (c) 2014-present Godot Engine contributors.
Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and
associated documentation files (the "Software"), to deal in the Software without restriction,
including without limitation the rights to use, copy, modify, merge, publish, distribute,
sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or
substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT
NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT
OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
EOF
	exe="$(basename "$out")"
	cat > "$dir/README.txt" <<EOF
Aetherbound - The Last Ascent ($VERSION)

Run $exe to play. Keep $(basename "${out%.*}").pck next to it.
A keyboard and mouse or a game controller both work; Settings has the controls.

Settings, and saves and the hardcore Memorial (in saves/), are kept in your user folder:
  Linux:   ~/.local/share/godot/app_userdata/Aetherbound - The Last Ascent/
  Windows: %APPDATA%\\Godot\\app_userdata\\Aetherbound - The Last Ascent\\

Multiplayer: Host or Join from the pause menu. The host's port (UDP 24680 by default)
must be reachable for players outside the local network.

Credits are in the game (main menu > Credits). Third-party licences are in licenses/.
EOF
	[ "$t" = linux ] && chmod +x "$out"
	zip_name="build/Aetherbound-$VERSION-$t-x86_64.zip"
	rm -f "$zip_name"
	(cd "$dir" && zip -qr "../$(basename "$zip_name")" .)
	echo "   $out"
	echo "   $zip_name ($(du -h "$zip_name" | cut -f1))"
done
