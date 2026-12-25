#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
set -eo pipefail
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp salmon.cpp -l:libembree4.so.4 -o salmon
export OMP_NUM_THREADS=5
./salmon 0 335 720 5 2>progress.log | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 720x1280 -framerate 24 -i pipe:0 -vf "scale=out_color_matrix=bt709,format=yuv420p" -c:v libx264 -threads 1 -preset fast -force_key_frames "0,4,9" -crf 12 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart coho.mp4
ffmpeg -v error -y -i coho.mp4 -c:v copy -bsf:v h264_metadata=sample_aspect_ratio=1/1:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1 -aspect 9:16 -movflags +faststart final.mp4 && mv final.mp4 coho.mp4
