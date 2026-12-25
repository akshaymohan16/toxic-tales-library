"""Decode a rights-checked local asset for a *new* episode renderer only.

    frames, receipt = extract_clip(source, out, asset, origin="study",
        start=1.5, count=72, speed=0.5, replay=True, crop=(100, 0, 900, 1080))

Use one call per shot. start is seconds from the first video frame. count is
the exact number of 24 fps output frames. speed is relative to the supplied
movie (which might already be slow motion). crop is (x,y,width,height) in
native pixels. Use frames[i] in order with 0 <= i < count. No wrap or hold.
Keep receipt with the render manifest, show its disclosure in the shot and
include source timing, attribution and changes in the research record. A
replay is a separate, identified shot. Check media rights and scientific
context independently. Never infer reuse rights from paper access.

Requires local ffmpeg/ffprobe. Uses the first square-pixel, unrotated video
stream. Samples existing frames by timestamp without motion interpolation.
The caller owns the temporary render directory and its eventual cleanup.
"""
import bisect
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile

FPS = 24
INPUT = ["-loglevel", "error", "-threads", "2", "-max_pixels", "16777216",
         "-protocol_whitelist", "file", "-format_whitelist",
         "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpeg,mpegts,ogg"]


def _digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _run(args, cwd=None):
    return subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, check=True,
                          stdout=subprocess.PIPE, timeout=120).stdout


def _timeline(path):
    info = json.loads(_run(["ffprobe", *INPUT, "-select_streams", "v:0",
        "-read_intervals", "%+#18000", "-show_frames", "-show_streams", "-show_entries",
        "stream=width,height:stream_disposition=attached_pic:stream_tags=:stream_side_data=rotation:"
        "frame=width,height,best_effort_timestamp_time,duration_time,pkt_duration_time,"
        "sample_aspect_ratio:frame_side_data=", "-of", "json", "-i", path]))
    frames = info.get("frames", [])
    if len(frames) < 2:
        raise ValueError("No motion footage")
    stream = info["streams"][0]
    w, h = stream["width"], stream["height"]
    if (stream.get("disposition", {}).get("attached_pic")
            or any(d.get("rotation") for d in stream.get("side_data_list", []))
            or any((f["width"], f["height"]) != (w, h) or
                   f.get("sample_aspect_ratio") not in (None, "1:1", "0:1") for f in frames)):
        raise ValueError("Expected fixed geometry, square pixels and no rotation")
    pts = [float(f["best_effort_timestamp_time"]) for f in frames]
    if not all(map(math.isfinite, pts)) or any(b <= a for a, b in zip(pts, pts[1:])):
        raise ValueError("Need increasing presentation timestamps")
    pts = [t - pts[0] for t in pts]
    typical = statistics.median(b - a for a, b in zip(pts, pts[1:]))
    last = frames[-1]
    duration = float(last.get("duration_time", last.get("pkt_duration_time", 0)))
    # An unverified tail never supplies missing time.
    stop = pts[-1] + (duration if 0 < duration <= 1.5 * typical + .002 else 0)
    return w, h, pts, typical, stop


def extract_clip(source, out, asset, *, origin, start, count, speed=1, replay=False, crop=None):
    """Return (ordered PNG paths, JSON-ready evidence). Any error fails the shot."""
    required = ("id", "creator", "license", "license_url", "source_page", "changes", "sha256")
    if any(not isinstance(asset.get(k), str) or not asset[k].strip() for k in required):
        raise ValueError("Missing video provenance")
    if origin not in ("study", "reference") or type(replay) is not bool:
        raise ValueError("Specify study/reference origin and a boolean replay flag")
    if (type(count) is not int or not 1 <= count <= FPS * 12
            or type(start) not in (float, int) or not 0 <= start <= 600
            or type(speed) not in (float, int) or not .25 <= speed <= 4):
        raise ValueError("Check start, duration (max 12 s) or playback speed (0.25–4)")
    source = Path(source).resolve(strict=True)
    if not source.is_file() or source.stat().st_size > 512 * 1024**2 or _digest(source) != asset["sha256"]:
        raise ValueError("Invalid, oversized or unpinned video file")

    width, height, pts, typical, stop = _timeline(source)
    end = start + speed * count / FPS
    if end > stop + .000002:
        raise ValueError("Requested range exceeds verified source footage")
    indices = [bisect.bisect_right(pts, start + speed * i / FPS + .000002) - 1
               for i in range(count)]
    for i in range(indices[0], min(bisect.bisect_left(pts, end), len(pts) - 1)):
        if pts[i+1] - pts[i] > min(.25, 1.5 * typical + .002):
            raise ValueError("Gap in source timestamps")
    if crop is None:
        crop = (0, 0, width, height)
    if (not isinstance(crop, (tuple, list)) or len(crop) != 4
            or any(type(c) is not int for c in crop)):
        raise ValueError("Expected integer crop (x, y, width, height)")
    x, y, w, h = crop
    if min(x, y) < 0 or min(w, h) < 2 or x+w > width or y+h > height:
        raise ValueError("Crop outside the native picture")
    scale = min(1, 1920 / max(w, h))
    ow, oh = round(w * scale), round(h * scale)
    unique = sorted(set(indices))
    if min(ow, oh) < 2 or ow * oh * len(unique) > 540_000_000:
        raise ValueError("Use a shorter shot or smaller crop")
    select = "+".join(f"eq(n,{n})" for n in unique)
    filters = (f"select='{select}',format=rgb24,crop={w}:{h}:{x}:{y}:exact=1,"
               f"scale={ow}:{oh}:flags=lanczos,setsar=1")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="field-", dir=out.resolve()))
    try:
        _run(["ffmpeg", *INPUT, "-xerror", "-noautorotate", "-i", source, "-map", "0:v:0",
              "-an", "-sn", "-dn", "-filter_threads", "1", "-vf", filters, "-vsync", "0",
              "-threads", "2", "-frames:v", str(len(unique)), "-compression_level", "3",
              "frame-%04d.png"], cwd=folder)
        paths = sorted(folder.glob("frame-*.png"))
        if len(paths) != len(unique) or _digest(source) != asset["sha256"]:
            raise ValueError("Incomplete decode or changed source")
        lookup = dict(zip(unique, paths))
        disclosure = ["Study footage" if origin == "study" else "Reference footage"]
        if replay:
            disclosure.append("Replay")
        if speed != 1:
            disclosure.append(f"{speed:g}× source speed")
        receipt = {"asset": {k: asset[k] for k in required}, "origin": origin,
                   "disclosure": " · ".join(disclosure), "replay": replay, "speed": speed,
                   "source_seconds_from_first_frame": [start, end], "audio": False, "fps": FPS,
                   "native_wh": [width, height], "crop_xywh": list(crop), "output_wh": [ow, oh],
                   "source_frame_indices": indices, "source_pts_seconds": [pts[i] for i in indices],
                   "decoded": [{"index": n, "name": p.name, "sha256": _digest(p)}
                               for n, p in lookup.items()]}
        (folder / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        return tuple(lookup[i] for i in indices), receipt
    except BaseException:
        shutil.rmtree(folder)
        raise
