#!/bin/bash
# Run from the repository root with ffmpeg and a C++17 compiler.
set -euo pipefail
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
c++ -O3 -std=c++17 ci/genesis/Canopy.cpp -o "$temp/film"
input=(-v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1260 -r 30 -i -)
"$temp/film" 0 101 | ffmpeg "${input[@]}" -vf 'scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p' -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset medium -crf 16 -movflags +faststart -an DuoReader/Genesis.mp4
for name in BookCanopy CanopyRest; do
    frame=0
    if [[ "$name" == "CanopyRest" ]]; then frame=101; fi
    "$temp/film" "$frame" "$frame" | ffmpeg "${input[@]}" -frames:v 1 -compression_level 8 "DuoReader/Assets.xcassets/$name.imageset/$name.png"
done
