#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -O3 -march=native -ffast-math -std=c++17 -fopenmp street.cpp -o road
./road 0 144 | ffmpeg -threads 1 -v warning -f rawvideo -s 720x1280 -r 24 -pix_fmt rgb24 -i - -c:v libx264 -preset veryfast -crf 15 -threads 1 -pix_fmt yuv420p -movflags +faststart -an -y road.mp4
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,nb_frames,duration road.mp4
