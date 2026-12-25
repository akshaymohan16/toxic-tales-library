#!/usr/bin/env bash
# Run in a disposable checkout, from the repository root.
set -euo pipefail
mkdir -p preview-inputs/fonts
python - <<'PY'
import base64, json, hashlib
from pathlib import Path
assert json.loads(Path("automation/preview/rain.json").read_text())["publication_enabled"] is False
data=json.loads(Path("assets/branding/toxic-tales-logo.json").read_text())
raw=base64.b64decode(data["data_base64"])
assert hashlib.sha256(raw).hexdigest()==data["sha256"]
Path("preview-inputs/logo.jpg").write_bytes(raw)
PY
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp automation/preview/ant.cpp -l:libembree4.so.4 -o macro
export OMP_NUM_THREADS=5
./macro 0 148 720 18 2>progress.log | ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgb24 -s 720x1280 -framerate 24 -i pipe:0 -vf "scale=out_color_matrix=bt709,format=yuv420p,setsar=1" -c:v libx264 -threads 1 -preset fast -crf 12 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart preview-inputs/intro.mp4
g++ -O3 -ffast-math -std=c++17 automation/preview/botany.cpp -o plant
./plant $(python -c 'print(" ".join(str(i/24) for i in [*range(149,686),*range(762,780)]))') | ffmpeg -y -v error -threads 2 -f rawvideo -pix_fmt rgb24 -s 720x1280 -r 24 -i - -vf "scale=out_color_matrix=bt709" -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:v libx264 -preset veryfast -crf 12 -threads 2 -pix_fmt yuv420p preview-inputs/botany.mp4
python automation/preview/edit.py
ffmpeg -v error -xerror -i pilot.mp4 -map 0 -f null -
sha256sum pilot.mp4
