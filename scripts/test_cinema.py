"""Offline bridge tests. No network, episode, release or account writes."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops, ImageFont

import build_cinema as bridge
import production_cinema as c
import motion_spec

DEMO = Path(__file__).parent / 'cinema/optics_demo.cpp'


def fixture(root):
    cpp = root/'scripts/cinema/tt_999_v1.cpp'
    cpp.parent.mkdir(parents=True)
    shutil.copyfile(DEMO, cpp)
    evidence = root/'evidence/spec.md'
    evidence.parent.mkdir()
    evidence.write_text('10.0000/optics-fixture\n', encoding='utf-8')
    digest = c.nature.sha(cpp)
    scenes = ['near', 'rise', 'orbit', 'rim', 'depart', 'near', 'rise']
    plan = dict(renderer='nature-motion-10', scene_family='cinema-tt-999-v1',
                cinema=dict(version=1, cpp_sha256=digest, cover_scene='near', cover_progress=.35),
                motion=dict(schema_version=1, evidence_sha256=c.nature.sha(evidence)),
                cover_title='Optics test',
                assets=[dict(id='code', creator='Fixture', source_page='https://example.org/source',
                             license='Test', license_url='https://example.org/license',
                             changes='Rendered with native lighting', sha256=digest, media_type='text/x-c++')],
                segments=[dict(speech='Glass in motion.', captions=['Glass in motion.'],
                               shots=[dict(kind='cg:'+name, emphasis='motion')]) for name in scenes])
    ep = dict(id='TT-999', doi='10.0000/optics-fixture', evidence_file='evidence/spec.md',
              production=plan, posts=[], publication_enabled=False)
    return ep, cpp, evidence


class CinemaTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = root = Path(temp.name).resolve()
        self.ep, self.cpp, self.evidence = fixture(root)
        for obj in [c, motion_spec]:
            p = patch.object(obj, 'ROOT', root)
            p.start()
            self.addCleanup(p.stop)

    def test_native_stream_and_cover_match_and_move(self):
        executable = self.root/'render'
        c._compile(self.cpp, executable)
        frames = list(c._plates(executable, 'near', 0, 3, 3, 90, 160))
        cover, = c._plates(executable, 'near', 1, 1, 3, 90, 160)
        self.assertEqual(len(frames), 3)
        self.assertIsNone(ImageChops.difference(frames[1], cover).getbbox())
        self.assertIsNotNone(ImageChops.difference(frames[0], frames[-1]).getbbox())
        for name in ['no_such_scene', '../invalid']:
            with self.assertRaises(ValueError):
                list(c._plates(executable, name, 0, 1, 2, 90, 160))

    def test_equivalent_signature_and_tamper(self):
        ep = self.ep
        receipt = c.validate_motion_spec(ep)
        self.assertEqual(receipt['spec_sha256'], motion_spec.motion_spec_sha256(ep))
        self.assertIs(bridge.select_renderer(ep), c)
        self.assertFalse(bridge.release_ok(None, {}, ep))
        self.cpp.write_bytes(self.cpp.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'source missing'):
            bridge.select_renderer(ep)

    def test_mismatch_and_unavailable_scene(self):
        for key, value in [('id', 'TT-022'), ('doi', '10.1000/unrelated')]:
            with self.assertRaises(ValueError):
                bridge.select_renderer({**self.ep, key:value})
        shot = self.ep['production']['segments'][0]['shots'][0]
        for bad in [dict(kind='cg:impossible'), dict(start=.2), dict(kind='study', asset='code'),
                    dict(motion={'value':4}), dict(caption_position='right'), dict(speed=4),
                    dict(emphasis='absent'), dict(fx=[{'kind':'bad', 'at':0}])]:
            original = shot.copy()
            shot.update(bad)
            with self.assertRaises(ValueError):
                c.validate_motion_spec(self.ep)
            shot.clear()
            shot.update(original)

    def test_require_cinema_from_022_and_keep_the_real_021_fingerprint(self):
        root = Path(__file__).resolve().parents[1] / 'quality/history/pre-cinema-020-021'
        original = root/'episodes/tt-021.json'
        historical = json.loads(original.read_text(encoding='utf-8'))
        evidence = root/historical['evidence_file']
        source = bridge.build.validate_pre_render(historical, evidence.read_text(encoding='utf-8'))
        with patch.object(motion_spec, 'ROOT', root):
            renderer = bridge.select_renderer(historical)
            self.assertIs(renderer, bridge.previous.select_renderer(historical))
            fingerprint = bridge.render_fingerprint(original, evidence, renderer, source)
        self.assertEqual(fingerprint, '5500548de051b551bb1a0e51e9cd7c88c51bfa4e58797c217b6c5438c34b6fab')
        for identity in ['TT-022', 'TT-023', 'TT-1234']:
            forged = dict(historical, id=identity, production={'renderer':'nature-motion-10'})
            future = self.root/'future.json'
            future.write_text(json.dumps(forged))
            with self.assertRaisesRegex(ValueError, 'require cinema'):
                bridge.select_renderer(forged)
            with self.assertRaisesRegex(ValueError, 'require cinema'):
                bridge.render_fingerprint(future, evidence, renderer, source)
            with patch.object(bridge.previous, 'release_ok', return_value=True) as fallback:
                self.assertFalse(bridge.release_ok({}, {}, forged))
                fallback.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'archived episode'):
            bridge.select_renderer(dict(self.ep, id='TT-021'))

    def test_cinema_mux_does_not_trim_reordered_frames(self):
        video, audio = self.root/'picture.mp4', self.root/'narration.wav'
        output = self.root/'final.mp4'
        c.nature.sh(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=90x160:r=24',
                     '-frames:v','51','-an','-c:v','libx264','-bf','3',video])
        c.nature.sh(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc=r=24000:cl=mono',
                     '-t','2.1',audio])
        inherited = c.nature.render.__globals__['sh']
        mux = c._cinema_encoder().render.__globals__['sh']
        self.assertIs(c.nature.render.__globals__['sh'], inherited)
        self.assertIsNot(mux, inherited)
        mux(['ffmpeg','-v','error','-i',video,'-i',audio,'-map','0:v:0','-map','1:a:0',
             '-c:v','copy','-c:a','aac','-ar','48000','-ac','2','-shortest',output])
        with patch.object(c, 'W', 90), patch.object(c, 'H', 160):
            self.assertEqual(c._mux_receipt(output, 2.1)['picture_frames'], 51)
            with self.assertRaisesRegex(ValueError, 'lost or gained'):
                c._mux_receipt(output, 2.25)
        with self.assertRaisesRegex(ValueError, 'unexpected legacy mux'):
            mux(['ffmpeg','-i',video,'-shortest',output])

    def test_partial_loudness_block_uses_exact_input_samples(self):
        video, audio = self.root/'picture.mp4', self.root/'narration.wav'
        output = self.root/'final.mp4'
        c.nature.sh(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=90x160:r=24',
                     '-frames:v','85','-an','-c:v','libx264','-bf','3',video])
        c.nature.sh(['ffmpeg','-v','error','-f','lavfi','-i','sine=r=24000:f=380',
                     '-t','3.501',audio])
        mux = c._cinema_encoder().render.__globals__['sh']
        mux(['ffmpeg','-v','error','-i',video,'-i',audio,'-map','0:v:0','-map','1:a:0',
             '-c:v','copy','-af','loudnorm=I=-16:TP=-2.5:LRA=7','-c:a','aac',
             '-ar','48000','-ac','2','-shortest',output])
        with patch.object(c, 'W', 90), patch.object(c, 'H', 160):
            receipt = c._mux_receipt(output, 3.501)
            self.assertLess(abs(receipt['audio_seconds'] - 3.501), 0.002)
            self.assertEqual(receipt['picture_frames'], 85)

    def test_fingerprint_changes_with_decoder_only_on_new_path(self):
        path = self.root/'tt-999.json'
        path.write_text(json.dumps(self.ep))
        for rel in bridge.DEPENDENCIES:
            target = self.root/rel
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(b'fixture')
        def identity():
            return bridge.render_fingerprint(path, self.evidence, c, 'verified')
        with patch.object(bridge.build, 'ROOT', self.root), patch.object(
                bridge.frozen_motion, 'render_fingerprint', return_value='a'*64):
            before = identity()
            (self.root/'automation/field_footage.py').write_bytes(b'modified')
            self.assertNotEqual(before, identity())
        historical = {'id':'TT-021', 'production':{'scene_family':'toad-ant-seeds-2023'}}
        with patch.object(bridge.previous, 'select_renderer', return_value='old') as prior:
            self.assertEqual(bridge.select_renderer(historical), 'old')
            prior.assert_called_once_with(historical)
        self.assertFalse(bridge.release_ok({}, {'scene_family':'cinema-tt-999-v1'}, historical))

    def test_subshot_timeline_captions_and_added_sound(self):
        # The first frame belongs to the first shot even for a fractional cut.
        spans = [c._frame_span(x) for x in [{'start':0, 'end':.561}, {'start':.561, 'end':1}]]
        self.assertEqual(spans, [(0,14), (14,24)])
        class TestType:
            wrap = c.nature.Typography.wrap
            def font(self, size, face, weight):
                return ImageFont.load_default(size=size)
        a = Image.new('RGB', (1080,1920))
        b = a.copy()
        for i, frame in enumerate([a,b]):
            c._captions(frame, TestType(), 'Easy to see', {'emphasis':'see'}, .5*i)
        self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
        self.assertTrue(1200 < a.getbbox()[1] < a.getbbox()[3] < 1600)
        for effect in c._FX:
            sound = c._sound({'kind':effect}, 24000, .2, c.np.random.default_rng(42))
            self.assertGreater(abs(sound).max(), 0)
            self.assertLessEqual(len(sound), 4800)

    def test_real_field_decode_and_manifest(self):
        movie = self.root/'source.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                        'testsrc2=size=128x96:rate=24:duration=1', '-an', '-c:v', 'libx264', movie],
                       check=True)
        a = dict(self.ep['production']['assets'][0], id='field', media_type='video/mp4',
                 url='https://example.org/video.mp4', sha256=hashlib.sha256(movie.read_bytes()).hexdigest())
        self.ep['production']['assets'].append(a)
        shot = dict(kind='study', source_start=.125, speed=.5, crop=[8, 8, 80, 80],
                    replay=True, asset='field')
        self.ep['production']['segments'][1]['shots'] = [shot]
        receipt = c.validate_motion_spec(self.ep)
        visual = c._Cinema.__new__(c._Cinema)
        visual.job = dict(tmp=self.root, clips=[])
        visual.assets, visual.info, visual.next_frame = {'field':movie}, {'field':a}, 24
        visual._begin(shot, 24)
        self.assertTrue('Replay' in visual.label and '0.5' in visual.label)
        self.assertEqual(len(visual.paths), 24)
        self.assertLess(len(set(visual.paths)), 24)
        plan = self.ep['production']
        manifest = dict(shots=[{**s['shots'][0], 'start':i, 'end':i+1}
                               for i,s in enumerate(plan['segments'])], duration=len(plan['segments']),
                        cinema_mux=dict(fps=24, picture_frames=168, video_seconds=7., audio_seconds=7.),
                        asset_receipts=[{**a, 'download_sha256':a['sha256']} for a in plan['assets']],
                        scene_family=receipt['scene_family'], scene_doi=self.ep['doi'],
                        native_dimensions=[1080,1920], technical_passed=True,
                        motion_provenance=dict(program=receipt['program'],cpp_sha256=receipt['cpp_sha256'],
                                               plate_generator='C++17 RGB24'),
                        field_clips=visual.job['clips'])
        c.validate_export(self.ep, manifest)
        for key, value in [('origin','reference'), ('speed',1), ('output_count', 23), ('crop_xywh',[0]*4)]:
            changed = copy.deepcopy(manifest)
            changed['field_clips'][0][key] = value
            with self.assertRaises(ValueError):
                c.validate_export(self.ep, changed)
        self.assertFalse(bridge.release_ok(None, manifest, self.ep))


if __name__ == '__main__':
    unittest.main()
