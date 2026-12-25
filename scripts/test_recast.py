"""Regression tests for bounded dispatch, signed inventory and archived releases."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import archive_recast as archive
import build_recast as bridge
import motion_spec
import preserve_current_releases as keep
from test_cinema import fixture

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Editions(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def edition(self, eid):
        root = self.root / eid
        ep, cpp, evidence = fixture(root)
        doi, family, name = bridge.STUDIES[eid]
        program = cpp.with_name(name)
        program.write_text(cpp.read_text().replace(ep['id'], eid).replace(ep['doi'], doi))
        evidence.write_text(doi)
        ep.update(id=eid, doi=doi)
        plan = ep['production']
        plan['scene_family'] = family
        plan['cinema']['cpp_sha256'] = plan['assets'][0]['sha256'] = keep.sha(program)
        plan['motion']['evidence_sha256'] = keep.sha(evidence)
        return root, ep, evidence

    def test_both_original_releases_still_resolve_to_identical_fingerprints(self):
        historical = ROOT / archive.HISTORY
        with patch.object(motion_spec, 'ROOT', historical):
            for old in archive._records(ROOT):
                record = keep._source_record(historical, old['id'], old['release'], bridge)
                self.assertEqual(record['fingerprint'], old['fingerprint'])
                self.assertIs(record['renderer'], bridge.prior.select_renderer(record['episode']))

    def test_exact_studies_only_and_distinct_fingerprint(self):
        for eid in bridge.STUDIES:
            root, ep, evidence = self.edition(eid)
            path = root / 'episode.json'
            path.write_text(json.dumps(ep))
            for rel in bridge.editions.DEPENDENCIES:
                target = root / rel
                target.parent.mkdir(exist_ok=True)
                target.write_bytes((ROOT / rel).read_bytes())
            with patch.object(motion_spec, 'ROOT', root), patch.object(bridge.cinema, 'ROOT', root):
                self.assertIs(bridge.select_renderer(ep), bridge.cinema)
                with self.assertRaises(ValueError):
                    bridge.prior.select_renderer(ep)
                for key, value in [('doi', '10.1000/unrelated'), ('id', 'TT-019'), ('id', 'TT-022')]:
                    with self.assertRaises(ValueError):
                        bridge.select_renderer(dict(ep, **{key: value}))
                for family in ['cinema-tt-019-v1', 'cinema-' + eid.lower() + '-v2', '']:
                    bad = copy.deepcopy(ep)
                    bad['production']['scene_family'] = family
                    with self.assertRaises(ValueError):
                        bridge.select_renderer(bad)
                    self.assertFalse(bridge.release_ok({}, {}, bad))
                with patch.object(bridge.build, 'ROOT', root), patch.object(
                        bridge.prior.frozen_motion, 'render_fingerprint', return_value='a' * 64):
                    def identity(renderer):
                        return bridge.render_fingerprint(path, evidence, renderer, 'test')
                    current = identity(bridge.cinema)
                    with self.assertRaises(ValueError):
                        identity(bridge.prior.cinema)
                    (root / 'scripts/build_recast.py').write_bytes(b'changed')
                    self.assertNotEqual(current, identity(bridge.cinema))
                old = keep._read(ROOT / archive.HISTORY / 'releases.json')[eid]
                self.assertFalse(bridge.release_ok(old, {}, ep))

    def test_only_edition_decoder_admits_asf(self):
        original, revised = bridge.prior.cinema.field, bridge.cinema.field
        self.assertIsNot(original, revised)
        self.assertNotIn('asf', original.INPUT[-1].split(','))
        self.assertEqual(revised.INPUT, [*original.INPUT[:-1], original.INPUT[-1] + ',asf'])

    def test_future_and_unrelated_episodes_keep_the_previous_route(self):
        with self.assertRaisesRegex(ValueError, 'require cinema'):
            bridge.select_renderer({'id': 'TT-022', 'production': {}})
        ep, _, _ = fixture(self.root)
        with patch.object(motion_spec, 'ROOT', self.root), patch.object(bridge.prior.cinema, 'ROOT', self.root):
            self.assertIs(bridge.select_renderer(ep), bridge.prior.cinema)
        with patch.object(bridge.prior, 'select_renderer', return_value='historical') as original:
            self.assertEqual(bridge.select_renderer({'id': 'TT-018'}), 'historical')
            original.assert_called_once()

    def test_archive_survives_replacing_current_qa_and_rejects_tampering(self):
        eid = 'TT-020'
        stem = eid.lower()
        old = self.root / 'site'
        source = self.root / 'source.json'
        source.write_bytes(b'{}')
        video = 'media/tt-020-film.mp4'
        cover = 'media/tt-020-film_cover.jpg'
        index = dict(episode_id=eid, fingerprint='a' * 64, source_episode_sha256=keep.sha(source),
                     video=dict(path=video, sha256=digest(b'video')),
                     manifest=dict(path='qa/' + stem + '.json', sha256=digest(b'{}')),
                     files={stem + '.json': digest(b'{}'), Path(cover).name: digest(b'cover')})
        raw = json.dumps(index).encode()
        record = dict(id=eid, path=source, fingerprint=index['fingerprint'],
                      release=dict(encoded_review_index_sha256=digest(raw),
                                   files={video: digest(b'video'), cover: digest(b'cover')}))
        (old / 'media').mkdir(parents=True)
        (old / 'qa').mkdir()
        (old / video).write_bytes(b'video')
        (old / cover).write_bytes(b'cover')
        bundle = old / 'qa/tt-020-review.zip'
        with ZipFile(bundle, 'w') as package:
            package.writestr('review-index.json', raw)
            package.writestr(stem + '.json', b'{}')
            package.writestr(Path(cover).name, b'cover')
        with patch.object(archive, '_records', return_value=[record]), patch.object(
                archive, 'PACKAGES', {eid: keep.sha(bundle)}), patch.object(
                    archive, '_fetch', side_effect=AssertionError('unexpected network')):
            archive.archive(self.root)
            bundle.write_bytes(b'current')
            (old / video).unlink()
            archive.archive(self.root)
            self.assertEqual(bundle.read_bytes(), b'current')
            self.assertEqual((old / video).read_bytes(), b'video')
            self.assertEqual((old / archive.ARCHIVE / 'qa/tt-020-review-index.json').read_bytes(), raw)
            archived = old / archive.ARCHIVE / 'qa/tt-020-review.zip'
            with ZipFile(archived, 'a') as package:
                package.writestr('../unsafe', b'forged')
            with self.assertRaisesRegex(ValueError, 'Unexpected'):
                archive._review(self.root, record, archived)

    def test_intake_rejects_an_old_release_before_touching_site(self):
        old = keep._read(ROOT / archive.HISTORY / 'releases.json')
        with patch.object(keep, '_setup', return_value=(old, bridge)), patch.object(
                archive, '_install') as install, patch.object(
                    archive, '_records', return_value=list(archive._records(ROOT))):
            with self.assertRaisesRegex(ValueError, 'fresh'):
                archive.intake(self.root, self.root)
            install.assert_not_called()


if __name__ == '__main__':
    unittest.main()
