#!/bin/zsh
set -eu
export CODE="${0:A:h}" DEST="${1:-${0:A:h:h}/重新输出}" ROOT="${0:A:h:h:h}"
DEST="${DEST:a}"
export WK="$DEST/.进度" BASE="$ROOT/平滑循环 · 原机位.blend"
export FILM="$DEST/平滑循环 · 5K 60fps.mp4" PACKAGE="$DEST/平滑循环 5K · 连播.saver"
export FF="${FF:-ffmpeg}" PY="${PY:-python3}" BL="${BL:-/Applications/Blender.app/Contents/MacOS/Blender}"
mkdir -p "$WK"/{gpu,finish}
cd "$WK"
mkdir .active || { echo "请检查是否已在渲染";exit 1; }
trap 'rmdir "$WK/.active"' EXIT
if [[ ! -f "$FILM" ]]; then
  for item in gpu/.task-*(N/);do rmdir "$item";done
  zsh "$CODE/start.zsh"
  if [[ $(find gpu -name '[0-9][0-9][0-9].png'|wc -l) -ne 301 ]]; then
     "$BL" -b "$BASE" --python-exit-code 1 -P "$CODE/render5k.py" -- "$WK/gpu" > retry.log 2>&1
  fi
  "$PY" "$CODE/finish5k.py" gpu finish > finish.log 2>&1
  "$PY" "$CODE/encode5k.py" finish "$FILM" > encode.log 2>&1
fi
"$PY" "$CODE/pts.py" "$FILM"
[[ -d "$PACKAGE" ]] || "$CODE/build.sh" "$FILM" "$PACKAGE"
codesign --verify --strict "$PACKAGE"
cmp "$FILM" "$PACKAGE/Contents/Resources/Loop.mp4"
xcrun clang -O2 -fobjc-arc -Wno-deprecated-declarations -framework ScreenSaver -framework AppKit -framework QuartzCore -framework AVFoundation -framework CoreMedia -framework CoreVideo -framework Foundation "$CODE/check5k.m" -o "$WK/check5k"
"$WK/check5k" "$PACKAGE" 600 3
