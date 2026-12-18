#!/bin/zsh
set -euo pipefail
cd "${0:A:h}"
movie="${1:-../平滑循环 · 5K 60fps.mp4}"
target="${2:-../平滑循环 5K · 连播.saver}"
[[ -f "$movie" ]] || { echo "无法找到原片 $movie" >&2; exit 1; }
[[ ! -e "$target" ]] || { echo "目标已存在，请使用新路径 $target" >&2; exit 1; }
out="$target/Contents"
res="$out/Resources"
mkdir -p "$out/MacOS" "$res"
plutil -lint Info.plist
cp Info.plist "$out/"
xcrun clang -arch arm64 -mmacosx-version-min=13.0 -O2 -fobjc-arc -Wall -bundle -framework ScreenSaver -framework AppKit -framework QuartzCore -framework AVFoundation -framework CoreMedia -framework Foundation PrecisionLoop.m -o "$out/MacOS/PrecisionLoop"
cp "$movie" "$res/Loop.mp4"
"${FF:-ffmpeg}" -nostdin -v error -i "$movie" -frames:v 1 -q:v 2 "$res/poster.jpg"
for size in 240 480; do
   suffix=""
   if [[ "$size" == 480 ]]; then suffix="@2x"; fi
   "${FF:-ffmpeg}" -nostdin -v error -ss 0.8 -i "$movie" -frames:v 1 -vf scale=$size:-2 "$res/thumbnail$suffix.png"
done
codesign --force --sign - --timestamp=none "$target"
codesign --verify --strict --verbose=2 "$target"
cmp "$movie" "$res/Loop.mp4"
