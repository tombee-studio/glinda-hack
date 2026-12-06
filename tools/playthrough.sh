#!/bin/sh
# Play the tutorial screen and stages 1-4 with tools/solution.py in a built game
# folder (make release / make package) and save one screenshot per run.
#
#   sh tools/playthrough.sh <game folder> <screenshot folder>
#
# Each run must exit with 0 and save its screenshot. SDL_VIDEODRIVER=offscreen
# runs it without a display (CI). PYTHON picks the interpreter (default: python3,
# then python).
set -eu

game_dir=$1
shot_dir=$2
tools_dir=$(cd "$(dirname "$0")" && pwd)
PYTHON=${PYTHON:-$(command -v python3 >/dev/null 2>&1 && echo python3 || echo python)}
exe=./glinda-hack
[ -f "$game_dir/glinda-hack.exe" ] && exe=./glinda-hack.exe

mkdir -p "$shot_dir" "$game_dir/build"
shot_dir=$(cd "$shot_dir" && pwd)
export GH_NOCRT=1

run() {  # run <name> <stage> <frame> <typed>
    rm -f "$game_dir/build/screenshot.bmp"
    status=0
    (cd "$game_dir" && GH_STAGE=$2 GH_SCREENSHOT=$3 GH_TYPE=$4 timeout 300 "$exe") || status=$?
    if [ "$status" -ne 0 ] || [ ! -f "$game_dir/build/screenshot.bmp" ]; then
        echo "playthrough: $1 failed (exit $status)" >&2
        exit 1
    fi
    "$PYTHON" "$tools_dir/bmp2png.py" "$game_dir/build/screenshot.bmp" "$shot_dir/$1.png"
    echo "playthrough: $1 ok (frame $3)"
}

run tutorial 0 300 ""
for st in 1 2 3 4; do
    end=$("$PYTHON" "$tools_dir/solution.py" "$st" --frames | awk '/^end/ {print $2}')
    run "stage$st" "$st" "$end" "$("$PYTHON" "$tools_dir/solution.py" "$st")"
done
rm -rf "$game_dir/build"
