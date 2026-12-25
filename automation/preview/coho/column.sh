#!/usr/bin/env bash
set -euo pipefail
g++ -std=c++17 -O3 -ffast-math column.cpp -o column
./column $(python -c 'print(" ".join(str(i/24) for i in range(216)))') | ffmpeg -y -v error -f rawvideo -s 720x1280 -pix_fmt rgb24 -framerate 24 -i - -vf "format=yuv420p,scale=out_color_matrix=bt709,setsar=1" -threads 2 -c:v libx264 -preset fast -crf 12 -color_primaries bt709 -color_trc bt709 -colorspace bt709 column.mp4
