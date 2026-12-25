"""Version 1 of the cinema compositor for a new, source-bound 3-D film.

One original C++17 scene program per episode and edition. Only trusted, reviewed
repository code is compiled. No scripts or compiler flags come from a story.
All timing is derived from the neural narration before any picture is drawn.
"""
import copy
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import types
from urllib.parse import urlsplit

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageOps

import production_motion as motion
import production_branded as branded
import production_nature as nature
from motion_spec import motion_spec_sha256, validate_motion_spec as base_spec

Voice, VERSION, DECLARED_RENDERER = motion.Voice, motion.VERSION, motion.DECLARED_RENDERER
ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = nature.W, nature.H, nature.FPS
_FLAGS = ('-std=c++17', '-O3', '-fopenmp')
_FAMILY = re.compile(r'cinema-tt-([0-9]{3,})-v([1-9][0-9]*)')
_SCENE = re.compile(r'[a-z][a-z0-9_]{0,47}')
_FX = {'rain', 'splash', 'drop', 'rush', 'rustle', 'tap'}
_VIDEO = {'reference', 'study'}
_LIME, _WHITE = '#ceff49', '#fcfff9'

# Load the project's checked decoder even when invoked via python scripts/...
_decoder = importlib.util.spec_from_file_location('tt_field_footage', ROOT / 'automation/field_footage.py')
field = importlib.util.module_from_spec(_decoder)
_decoder.loader.exec_module(field)


def _require(test, message):
    if not test:
        raise ValueError('Cinema: ' + message)


def _number(value, low=0, high=1):
    return type(value) in (float, int) and math.isfinite(value) and low <= value <= high


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def source_name(ep):
    family = ep['production'].get('scene_family', '')
    match = _FAMILY.fullmatch(family) if isinstance(family, str) else None
    _require(match and ep['id'] == 'TT-' + match[1] and int(match[1]) >= 22
             and match[1] == f'{int(match[1]):03}', 'invalid episode-scoped scene family')
    return f'scripts/cinema/tt_{match[1]}_v{match[2]}.cpp'


def _program(ep, spec):
    path = ROOT / source_name(ep)
    _require(path.is_file() and path.resolve() == path and nature.sha(path) == spec.get('cpp_sha256'),
             'reviewed C++ source missing, redirected or changed')
    source = path.read_text(encoding='utf-8')
    prefix = '// TT_CINEMA '
    _require(source.startswith(prefix), 'missing first-line TT_CINEMA source identity')
    meta = json.loads(source.splitlines()[0][len(prefix):])
    _require(meta.get('id') == ep['id'] and meta.get('doi') == ep['doi'],
             'program belongs to a different study')
    scenes = meta.get('scenes')
    _require(isinstance(scenes, list) and scenes and all(_SCENE.fullmatch(k) for k in scenes)
             and len(set(scenes)) == len(scenes), 'invalid scene names')
    # One fingerprinted translation unit, no local source includes.
    for directive in re.findall(r'(?m)^\s*#\s*include\s*(.*)$', source):
        _require(re.fullmatch(r'<[a-zA-Z0-9_.]+>\s*', directive), 'use standard headers only')
    return scenes


def _assets(plan):
    result = {}
    for a in plan['assets']:
        _require(all(_text(a.get(k)) for k in ('id', 'creator', 'license', 'license_url',
                 'source_page', 'changes', 'sha256', 'media_type')), 'incomplete rights or asset identity')
        _require(a['id'] not in result, 'duplicate asset')
        if a['media_type'] == 'text/x-c++':
            _require(a['sha256'] == plan['cinema']['cpp_sha256'], 'original code credit mismatch')
        else:
            url = urlsplit(a.get('url', ''))
            _require(url.scheme == 'https' and url.hostname and not url.username
                     and a['media_type'].startswith(('image/', 'video/')), 'expected pinned HTTPS image/video')
        result[a['id']] = a
    _require(result, 'supply at least one asset credit')
    return result


def validate_motion_spec(ep):
    plan = ep.get('production') or {}
    spec = plan.get('cinema', {})
    _require(isinstance(spec, dict) and type(spec.get('version')) is int
             and spec['version'] == 1, 'missing cinema version')
    scenes = _program(ep, spec)
    _require(spec.get('cover_scene') in scenes and _number(spec.get('cover_progress'))
             and _text(plan.get('cover_title')), 'cover scene, progress and title required')
    assets = _assets(plan)
    normalized = copy.deepcopy(ep)
    used, seen = set(), set()
    for segment in normalized['production']['segments']:
        for shot in segment['shots']:
            kind = shot['kind']
            _require(not any(shot.get(k) for k in ('title', 'subtitle', 'kicker', 'inset_cell')),
                     'legacy title overlays are not part of this compositor')
            if 'ring' in shot:
                ring = shot['ring']
                _require(kind in _VIDEO and isinstance(ring, list) and len(ring) == 5
                         and all(_number(v, 0, 16384) for v in ring[:3]) and ring[2] > 0
                         and _number(ring[3]) and _number(ring[4]) and ring[3] < ring[4],
                         'ring is [native x, native y, native radius, start fraction, end fraction]')
            _require(shot.get('caption_position', 'bottom') in ('top', 'bottom'), 'bad caption position')
            if 'emphasis' in shot:
                _require(_text(shot['emphasis']) and len(nature.norm(shot['emphasis'])) == 1
                         and nature.norm(shot['emphasis'])[0] in nature.norm(segment['speech']),
                         'emphasize one spoken word')
            _require(type(shot.get('replay', False)) is bool, 'replay must be boolean')
            for cue in shot.get('fx', []):
                _require(cue.get('kind') in _FX and _number(cue.get('at')) and cue['at'] < 1
                         and _number(cue.get('gain', .6)), 'invalid sound cue')
            if kind.startswith('cg:'):
                name = kind[3:]
                _require(name in scenes, 'unknown scene ' + name)
                seen.add(name)
                shot['kind'] = 'nature'
            elif kind in _VIDEO or kind == 'nature':
                key = shot.get('asset')
                mime = 'image/' if kind == 'nature' else 'video/'
                _require(key in assets and assets[key]['media_type'].startswith(mime), 'asset mismatch')
                used.add(key)
                if kind in _VIDEO:
                    _require(_number(shot.get('source_start'), 0, 600)
                             and _number(shot.get('speed', 1), .25, 4), 'invalid source timing')
                    crop = shot.get('crop')
                    _require(crop is None or (isinstance(crop, list) and len(crop) == 4
                             and all(type(v) is int and v >= 0 for v in crop)
                             and min(crop[2:]) >= 2), 'bad native crop')
                shot['kind'] = 'nature'
            else:
                _require(kind == 'evidence_count', 'unsupported shot ' + kind)
            if kind not in _VIDEO:
                _require(not any(k in shot for k in ('source_start', 'crop', 'speed')),
                         'source timing and crops are only for video')
            if kind != 'evidence_count':
                _require(not shot.get('motion'), 'no data series on illustrations')
    _require(seen and spec['cover_scene'] in seen, 'cover must come from this film')
    _require(all(a['media_type'] == 'text/x-c++' or k in used for k, a in assets.items()),
             'unused asset credit')
    # Keep every family-specific option in the signed original. The frozen
    # validator separately checks the common timing, evidence and metric DSL.
    receipt = base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(ep), scene_family=plan['scene_family'],
                   scene_doi=ep['doi'], cinema_version=1, cpp_sha256=spec['cpp_sha256'],
                   program=source_name(ep), scenes=sorted(seen))
    return receipt


def _compile(source, target):
    subprocess.run(['g++', *_FLAGS, str(source), '-o', str(target)],
                   check=True, timeout=100, cwd=target.parent)


def _plates(binary, scene, first, count, total, width=W, height=H):
    """Bounded-memory RGB24 stream, closed on success or a failed encode."""
    _require(_SCENE.fullmatch(scene) and count > 0 and 0 <= first < first + count <= total,
             'invalid plate range')
    command = [str(binary), scene, *map(str, (width, height, first, count, total))]
    with subprocess.Popen(command, cwd=binary.parent, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, env={'OMP_NUM_THREADS': '2', 'PATH': os.defpath}) as child:
        try:
            size = width * height * 3
            for _ in range(count):
                frame = child.stdout.read(size)
                _require(len(frame) == size, 'incomplete native plate')
                yield Image.frombytes('RGB', (width, height), frame)
            _require(not child.stdout.read(1) and child.wait(timeout=10) == 0,
                     'extra frames or unsuccessful plate renderer')
        finally:
            if child.poll() is None:
                child.kill()


def _frame_span(shot):
    return math.ceil(shot['start'] * FPS), math.ceil(shot['end'] * FPS)


def _sound(cue, sr, remaining, rng):
    """Quiet, original nonmusical sound effects only. Never copy a field soundtrack."""
    kind = cue['kind']
    length = {'rain': remaining, 'tap': .12, 'drop': .20, 'splash': .42,
              'rush': .4, 'rustle': .65}[kind]
    t = np.arange(max(1, round(sr * min(length, remaining)))) / sr
    noise = rng.standard_normal(len(t))
    env = np.sin(np.pi * t / max(length, .001)) ** 2
    if kind == 'drop':
        wave = np.sin(2 * np.pi * (620*t + 1300*t*t)) * np.exp(-31*t)
    elif kind in ('tap', 'splash'):
        wave = (.6 * np.sin(2 * np.pi * (108*t + .42*(1-np.exp(-170*t)))) + .38 * noise)
        wave *= np.exp(-t * (46 if kind == 'tap' else 12))
    elif kind == 'rush':
        wave = np.convolve(noise, np.ones(14)/6, mode='full')[:len(t)] * env
    else:
        wave = .18 * np.diff(noise, prepend=0)
        if kind == 'rustle':
            wave *= env * (.5 + .4*np.cos(123*t))
    fade = np.minimum(1, np.minimum(t*400, (len(t)/sr-t)*65))
    return wave * fade * .10 * cue.get('gain', .6)


def _mix(shots, wav):
    if not any(s.get('fx') for s in shots):
        return
    import soundfile as sf
    voice, sr = sf.read(wav, dtype='float64')
    _require(voice.ndim == 1, 'expected mono Kokoro master')
    rng = np.random.default_rng(202612)
    for shot in shots:
        for cue in shot.get('fx', []):
            start = shot['start'] + (shot['end'] - shot['start']) * cue['at']
            index = round(start * sr)
            wave = _sound(cue, sr, shot['end'] - start, rng)
            chunk = voice[index:index+len(wave)]
            chunk += wave[:len(chunk)]
    voice /= max(1., np.abs(voice).max()/.985)
    sf.write(wav, voice, sr)


def _fitted(draw, typography, text, size, width, max_lines, face='sans', weight=750):
    for trial in range(size, int(size * .75)-1, -2):
        lines = typography.wrap(text, trial, width, face, weight)
        font = typography.font(trial, face, weight)
        if 1 <= len(lines) <= max_lines and all(draw.textlength(v, font=font) <= width for v in lines):
            return lines, font
    raise ValueError('Shorten the caption or title: ' + text)


def _captions(image, typography, text, shot, elapsed):
    if not text:
        return
    draw = ImageDraw.Draw(image)
    lines, font = _fitted(draw, typography, text, 73, 868, 2)
    y = 355 if shot.get('caption_position') == 'top' else 1398
    y += round((1 - motion.ease(elapsed / .14)) * 14) - (len(lines)-1)*42
    accent = nature.norm(shot.get('emphasis', ''))
    for i, line in enumerate(lines):
        x = round(511 - draw.textlength(line, font=font)/2)
        for word in line.split():
            color = _LIME if accent and nature.norm(word) == accent else _WHITE
            draw.text((x, y + i*85), word, anchor='ls', font=font, fill=color,
                      stroke_width=5, stroke_fill='#03160e')
            x += draw.textlength(word + ' ', font=font)


def _disclosure(image, typography, label):
    draw = ImageDraw.Draw(image)
    lines, font = _fitted(draw, typography, label.upper(), 32, 695, 2)
    for i, line in enumerate(lines):
        draw.text((245, 152 + i*41), line, font=font, anchor='ls', fill=_WHITE,
                  stroke_width=3, stroke_fill='#001709')


class _Cinema(motion.Visuals):
    """Own only the art. Reuse the proven encoder, ASR checks and decoded QA."""
    def __init__(self, ep, out, *, timeline, artifact_root, job):
        self.ep, self.timeline, self.job = ep, timeline, job
        self.type = motion.Typography(artifact_root)
        image, self.brand_receipt = branded.load_brand_logo()
        self.logo = image.resize(branded.LOGO_BOX[2:], Image.Resampling.LANCZOS)
        mask = Image.new('L', (560, 560))
        ImageDraw.Draw(mask).ellipse((0, 0, 559, 559), fill=255)
        mask = mask.resize(self.logo.size, Image.Resampling.LANCZOS)
        self.logo.putalpha(ImageChops.multiply(self.logo.getchannel('A'), mask))
        self.background = Image.new('RGB', (W, H), '#062319')
        self.assets, self.photos, self._camera_masters = {}, {}, {}
        self.info = _assets(ep['production'])
        self.next_frame = 0
        for key, asset in self.info.items():
            if asset['media_type'] == 'text/x-c++':
                path = ROOT / source_name(ep)
            else:
                path = nature.download(asset['url'], nature.CACHE / 'assets' / asset['sha256'], asset['sha256'])
            _require(nature.sha(path) == asset['sha256'], 'asset bytes changed')
            self.assets[key] = path
            if asset['media_type'].startswith('image/'):
                with Image.open(path) as source:
                    self.photos[key] = ImageOps.exif_transpose(source).convert('RGB')

    def _begin(self, shot, count):
        kind = shot['kind']
        self.first = self.next_frame
        self.prior_count = getattr(self, 'kind', '') == 'evidence_count'
        self.kind = kind
        self.label = 'Animation'
        if kind.startswith('cg:'):
            self.job['stream'] = _plates(self.job['exe'], kind[3:], 0, count, count)
        elif kind in _VIDEO:
            key = shot['asset']
            self.paths, receipt = field.extract_clip(
                self.assets[key], self.job['tmp'], self.info[key], origin=kind,
                start=shot['source_start'], count=count, speed=shot.get('speed', 1),
                crop=shot.get('crop'), replay=shot.get('replay', False))
            receipt.update(output_first_frame=self.first, output_count=count)
            self.job['clips'].append(receipt)
            self.label = receipt['disclosure']
            if 'ring' in shot:
                x, y, radius, _, _ = shot['ring']
                left, top, width, height = receipt['crop_xywh']
                _require(left+radius <= x <= left+width-radius and top+radius <= y <= top+height-radius,
                         'guide ring outside native crop')
        elif kind == 'nature':
            self.label = 'Reference image'
        else:
            self.label = 'Study result'
        if kind not in _VIDEO and shot.get('replay'):
            self.label += ' · Replay'

    def _image(self, shot, index, local, count):
        kind = shot['kind']
        if kind.startswith('cg:'):
            stream = self.job['stream']
            image = next(stream)
            if index == count-1:
                _require(next(stream, None) is None, 'unexpected extra frame')
                self.job['stream'] = None
            return image
        if kind in _VIDEO:
            with Image.open(self.paths[index]) as raw:
                picture = ImageOps.contain(raw.convert('RGB'), (W, H), Image.Resampling.LANCZOS)
            image = self.background.copy()
            ox, oy = (W-picture.width)//2, (H-picture.height)//2
            image.paste(picture, (ox, oy))
            if 'ring' in shot:
                x, y, radius, start, end = shot['ring']
                if start <= index/count < end:
                    left, top, width, height = self.job['clips'][-1]['crop_xywh']
                    x = ox + (x-left) * picture.width/width
                    y = oy + (y-top) * picture.height/height
                    r = radius * picture.width/width
                    ImageDraw.Draw(image).ellipse((x-r, y-r, x+r, y+r), outline=_LIME, width=5)
            return image
        if kind == 'nature':
            return self.photograph(shot['asset'], local, shot.get('focus'))
        return self.evidence_count(shot, local)

    def frame(self, shot, t, caption='', progress=0):
        first, end = _frame_span(shot)
        number = round(t * FPS)
        _require(first <= number < end and number == self.next_frame, 'misaligned picture clock')
        if number == first:
            self._begin(shot, end-first)
        self.next_frame += 1
        local = t - shot['start']
        image = self._image(shot, number-first, local, end-first)
        # Cut on action. A whole-picture dip through neutral is reserved for
        # evidence transitions. Captions and the logo are always drawn once.
        phase = local if self.kind == 'evidence_count' or self.prior_count else .18
        if self.kind == 'evidence_count' or self._approaching_count(shot):
            phase = min(phase, shot['end']-t)
        if phase < .18:
            image = Image.blend(self.background, image, motion.ease(phase/.18))
        self.brand(image)
        _disclosure(image, self.type, self.label)
        if caption:
            entry = next(c for c in self.job['captions'] if c['start'] <= t < c['end'])
            _captions(image, self.type, caption, shot, t - entry['start'])
        return image

    def _approaching_count(self, shot):
        return any(s['kind'] == 'evidence_count' and abs(s['start']-shot['end']) < 1e-5
                   for s in self.timeline)

    def cover(self):
        plan = self.ep['production']
        spec = plan['cinema']
        name = spec['cover_scene']
        shot = next(s for s in self.timeline if s['kind'] == 'cg:'+name)
        first, stop = _frame_span(shot)
        count = stop - first
        index = round((count-1) * spec['cover_progress'])
        image, = _plates(self.job['exe'], name, index, 1, count)
        self.brand(image)
        _disclosure(image, self.type, 'Animation')
        draw = ImageDraw.Draw(image)
        lines, font = _fitted(draw, self.type, plan['cover_title'], 102, 890, 3, 'display', 600)
        for i, line in enumerate(lines):
            y = 1310 + (i-(len(lines)-1)/2) * 112
            draw.text((525, y), line, font=font, anchor='ms', stroke_width=6,
                      fill=_LIME if i == len(lines)-1 else _WHITE, stroke_fill='#03160e')
        return image


def _cinema_sh(command):
    """Keep the one partial final frame. FFmpeg -shortest can lose B-frames.

    The encoder already rendered ceil(narration seconds * 24) frames. Let both
    streams finish on their own clocks and check the result, without padding
    or replacing the audio, changing the loudness pass or retiming the film.
    """
    if '-shortest' in command:
        args = list(map(str, command))
        inputs = [Path(args[i+1]).name for i, flag in enumerate(args) if flag == '-i']
        _require(args[0] == 'ffmpeg' and inputs == ['picture.mp4', 'narration.wav']
                 and args[args.index('-c:v')+1] == 'copy' and args.count('-shortest') == 1,
                 'unexpected legacy mux command')
        args.remove('-shortest')
        # loudnorm can extend an incomplete 100 ms analysis block. Keep all
        # input samples and discard only that extra tail after resampling.
        if '-af' in args:
            import wave
            wav = Path(args[[i for i, flag in enumerate(args) if flag == '-i'][1]+1])
            with wave.open(str(wav), 'rb') as master:
                count, channels, rate = master.getnframes(), master.getnchannels(), master.getframerate()
            _require(count > 0 and channels == 1 and rate == 24000
                     and args[args.index('-ar')+1] == '48000'
                     and args[args.index('-af')+1] == 'loudnorm=I=-16:TP=-2.5:LRA=7',
                     'unexpected loudness pass or master')
            args[args.index('-af')+1] += (
                f',aresample=48000,atrim=end_sample={count * 2},asetpts=N/SR/TB')
        return nature.sh(args)
    return nature.sh(command)


def _cinema_encoder():
    # motion.render constructs its own copy of nature.render. Change only the
    # local command runner; the canonical nature and motion modules stay intact.
    original = nature.render
    private = types.SimpleNamespace(**vars(nature))
    private.render = types.FunctionType(original.__code__, {**original.__globals__, 'sh': _cinema_sh},
                                        original.__name__, original.__defaults__, original.__closure__)
    return private


def _mux_receipt(path, narration_seconds):
    probe = nature.sh(['ffprobe', '-v', 'error', '-count_packets', '-show_streams',
                       '-of', 'json', path])
    streams = json.loads(probe.stdout)['streams']
    _require(len(streams) == 2, 'expected exactly one picture and narration stream')
    video, audio = streams
    frames = math.ceil(narration_seconds * FPS)
    _require(video['codec_name'] == 'h264' and [video['width'], video['height']] == [W, H]
             and video['avg_frame_rate'] == f'{FPS}/1'
             and int(video['nb_frames']) == int(video['nb_read_packets']) == frames
             and abs(float(video['duration']) - frames/FPS) < .001
             and abs(float(video['start_time'])) < .001,
             'encoded picture lost or gained frames')
    _require(audio['codec_name'] == 'aac' and int(audio['sample_rate']) == 48000
             and int(audio['channels']) == 2 and abs(float(audio['start_time'])) < .001
             and abs(float(audio['duration']) - narration_seconds) <= .025,
             'encoded narration duration or format mismatch')
    return dict(picture_frames=frames, fps=FPS, video_seconds=float(video['duration']),
                audio_seconds=float(audio['duration']))


def render(ep, voice, out, *, media_dir=None, qa_dir=None):
    spec = validate_motion_spec(ep)
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cinema-', dir=out) as folder:
        job = dict(tmp=Path(folder), exe=Path(folder)/'scene', stream=None, clips=[])
        _compile(ROOT / source_name(ep), job['exe'])

        class Visuals(_Cinema):
            def __init__(self, episode, output, *, timeline, artifact_root):
                super().__init__(episode, output, timeline=timeline, artifact_root=artifact_root, job=job)

        class VoiceAndSound:
            asr = voice.asr

            def make(self, episode, output):
                result = voice.make(episode, output)
                shots, captions, _, duration = result
                motion.validate_aligned_timeline(shots, duration)
                _require(all(b > a for a, b in map(_frame_span, shots)), 'sub-frame shot')
                job['captions'] = captions
                _mix(shots, Path(output) / 'narration.wav')
                return result

        namespace = dict(motion.render.__globals__)
        namespace.update(Visuals=Visuals, validate_motion_spec=validate_motion_spec, nature=_cinema_encoder())
        pipeline = types.FunctionType(motion.render.__code__, namespace, 'cinema_render',
                                      motion.render.__defaults__, motion.render.__closure__)
        try:
            manifest = pipeline(ep, VoiceAndSound(), out, media_dir=media_dir, qa_dir=qa_dir)
        finally:
            if job['stream'] is not None:
                job['stream'].close()
        _require(nature.sha(ROOT / source_name(ep)) == spec['cpp_sha256'], 'source changed while rendering')
        target = Path(media_dir if media_dir is not None else nature.MEDIA) / (ep['slug']+'.mp4')
        manifest['cinema_mux'] = _mux_receipt(target, manifest['shots'][-1]['end'])
        manifest.update(scene_family=spec['scene_family'], scene_doi=ep['doi'],
                        field_clips=job['clips'], representation=(
                            'Original explanatory animation. Timing and proportions are illustrative. '
                            'Licensed imagery, source speed changes and replays are identified where used.'))
        manifest['motion_provenance'].update(
            plate_generator='C++17 RGB24', program=spec['program'], cpp_sha256=spec['cpp_sha256'],
            compiler=subprocess.check_output(['g++', '-dumpfullversion'], text=True).strip(),
            compiler_flags=list(_FLAGS), sound_effects='Original procedural effects where cued. No source audio.')
        manifest['motion_features'].update(
            kinetic_titles='Speech-aligned two-line kinetic captions with optional lexical emphasis.',
            transitions='Cuts on action and neutral fades around evidence counts.',
            ecological_motion='Study-specific 3-D program and explicitly disclosed footage where used.',
            camera='Scene-specific perspective in native 1080 x 1920 frames.',
            data='Spoken evidence and captions. Any count shot uses the fixed, verified denominator.')
        validate_export(ep, manifest)
        return manifest


def validate_export(ep, manifest):
    """Require the program identity and one exact usage receipt per footage shot."""
    spec = validate_motion_spec(ep)
    provenance = manifest['motion_provenance']
    _require(manifest['scene_family'] == spec['scene_family'] and manifest['scene_doi'] == ep['doi']
             and manifest['technical_passed'] is True and manifest['native_dimensions'] == [W, H]
             and provenance['program'] == spec['program'] and provenance['cpp_sha256'] == spec['cpp_sha256']
             and provenance['plate_generator'] == 'C++17 RGB24', 'stale program or technical record')
    assets = _assets(ep['production'])
    _require(manifest['asset_receipts'] == [{**a, 'download_sha256':a['sha256']}
                                           for a in assets.values()], 'missing asset receipts')
    plan = [q for s in ep['production']['segments'] for q in s['shots']]
    timeline = manifest['shots']
    _require(len(timeline) == len(plan) and abs(timeline[-1]['end'] - manifest['duration']) <= .1,
             'wrong shot count or duration')
    motion.validate_aligned_timeline(timeline, timeline[-1]['end'])
    seconds = timeline[-1]['end']
    mux = manifest['cinema_mux']
    _require(mux['fps'] == FPS and mux['picture_frames'] == math.ceil(seconds*FPS)
             and abs(mux['video_seconds']-mux['picture_frames']/FPS) < .001
             and abs(mux['audio_seconds']-seconds) <= .025,
             'mux receipt does not cover the aligned film')
    clips = iter(manifest['field_clips'])
    for shot, expected in zip(timeline, plan):
        _require(all(shot.get(k) == v for k, v in expected.items() if k not in ('start', 'end')),
                 'export uses different artwork')
        if shot['kind'] not in _VIDEO:
            continue
        receipt = next(clips, None)
        first, stop = _frame_span(shot)
        source = assets[shot['asset']]
        speed = shot.get('speed', 1)
        _require(receipt and receipt['origin'] == shot['kind'] and receipt['audio'] is False
                 and receipt['fps'] == FPS and _text(receipt['disclosure'])
                 and all(receipt['asset'][k] == source[k] for k in
                         ('id', 'creator', 'license', 'license_url', 'source_page', 'changes', 'sha256'))
                 and receipt['speed'] == speed and receipt['replay'] == shot.get('replay', False)
                 and receipt['source_seconds_from_first_frame'] ==
                     [shot['source_start'], shot['source_start'] + speed * (stop-first)/FPS]
                 and receipt['crop_xywh'] == (shot.get('crop') or [0, 0, *receipt['native_wh']])
                 and receipt['output_first_frame'] == first and receipt['output_count'] == stop-first
                 and len(receipt['source_frame_indices']) == len(receipt['source_pts_seconds']) == stop-first
                 and {x['index'] for x in receipt['decoded']} == set(receipt['source_frame_indices']),
                 'incomplete footage trail')
    _require(next(clips, None) is None, 'extra footage receipts')
