"""Preserve original public films and install only independently released replacements.

No arguments: populate the immutable public archive on every build.
--intake DIR: install both reviewed replacements before normal release restoration.
--verify-live: verify old media URLs and the independent archive after deployment.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import Request
from zipfile import ZipFile

import preserve_current_releases as keep

NAME = 'pre-cinema-020-021'
ARCHIVE = 'archive/' + NAME
HISTORY = 'quality/history/' + NAME
LEDGER = '8fa02c414c81612704193bac81a7ff23ef96410681bbe444dbc58b975ba0bd63'
# Original encoded packages, recovered from the pre-replacement review artifact.
PACKAGES = {
    'TT-020': '10a7000991bf94dcb208018df09c023aaa8852eb69a6cf24f6ea918f8f12c212',
    'TT-021': '689b5910b9ecf018c3f174bddda3c80d884f00a15d52a9c04b5b863513986e73',
}
MAX_PACKAGE = 50_000_000


def _check(test, reason):
    if not test:
        raise ValueError(reason)


def _exact(path, digest, maximum=keep.MAX_MEDIA_BYTES):
    return path.is_file() and path.stat().st_size <= maximum and keep.sha(path) == digest


def _records(root):
    history = keep._safe_path(root, HISTORY)
    ledger = keep._safe_path(history, 'releases.json')
    _check(_exact(ledger, LEDGER), 'Original release history changed')
    releases = keep._read(ledger)
    for eid in PACKAGES:
        release = releases[eid]
        path = keep._safe_path(history, 'episodes/' + eid.lower() + '.json')
        episode = keep._read(path)
        evidence = keep._safe_path(history, episode['evidence_file'], 'evidence')
        _check(episode['id'] == eid and release['decision'] == 'release'
               and _exact(evidence, release['evidence_sha256'])
               and keep.validate_pre_render(episode, evidence.read_text(encoding='utf-8'))
               == release['source_sha256'], 'Archived evidence or source mismatch')
        yield dict(id=eid, path=path, release=release, fingerprint=release['fingerprint'])


def _fetch(relative, dest, digest, limit, verify=False):
    # Both original locations and the immutable namespace stay on approved Pages.
    _check(re.fullmatch(r'(?:' + re.escape(ARCHIVE) + r'/)?(?:media|qa)/[a-z0-9_.-]+', relative)
           and '..' not in relative, 'Unexpected archive path')
    url = keep.SITE_URL + relative
    # Separate the old-site bootstrap and the post-deploy check on the CDN.
    revision = os.environ.get('GITHUB_SHA', '')
    if re.fullmatch(r'[0-9a-f]{40}', revision):
        url += ('?verify=' if verify else '?restore=') + revision
    for attempt in range(3):
        try:
            with keep._open(Request(url, headers={'User-Agent': 'ToxicTalesHistoricalArchive/1'})) as stream:
                _check(stream.geturl() == url and stream.status == 200, 'Unexpected archive response')
                with dest.open('wb') as output:
                    while block := stream.read(1024 * 1024):
                        _check(output.tell() + len(block) <= limit, 'Oversized archive response')
                        output.write(block)
            _check(_exact(dest, digest, limit), 'Download hash mismatch for ' + relative)
            return
        except OSError as exc:
            if (isinstance(exc, HTTPError) and exc.code == 404) or attempt == 2:
                raise
            time.sleep(attempt + 1)


def _recover(site, temp, relative, digest, limit, prior_zips=None):
    original = keep._safe_path(site, relative)
    historical = keep._safe_path(site, ARCHIVE + '/' + relative)
    candidates = [historical, original]
    if prior_zips and relative.endswith('.zip'):
        candidates.append(keep._safe_path(prior_zips, original.name))
    for path in candidates:
        if _exact(path, digest, limit):
            return path
    target = temp / original.name
    # A cold first build bootstraps from the original public URLs. A newer
    # package at the mutable QA URL can never satisfy the archived hash.
    try:
        _fetch(ARCHIVE + '/' + relative, target, digest, limit)
    except HTTPError as exc:
        if exc.code != 404:
            raise
        _fetch(relative, target, digest, limit)
    return target


def _review(root, record, bundle):
    # Never extract untrusted paths. Verify all bytes, including every frame,
    # against the exact review index in the independently signed release.
    digest = record['release']['encoded_review_index_sha256']
    _check(bundle.is_file() and bundle.stat().st_size < MAX_PACKAGE, 'Missing or oversized review ZIP')
    with ZipFile(bundle) as archive:
        members = archive.infolist()
        _check(sum(m.file_size for m in members) < MAX_PACKAGE and all(not m.is_dir() for m in members),
               'Unsafe or oversized review package')
        raw = archive.read('review-index.json')
        _check(hashlib.sha256(raw).hexdigest() == digest, 'Unapproved encoded review index')
        index = json.loads(raw)
        inventory = keep._index_files(root, record, index)
        _check(sorted(archive.namelist()) == sorted(['review-index.json', *index['files']]),
               'Unexpected, duplicated or missing review ZIP members')
        for filename, expected in index['files'].items():
            _check(hashlib.sha256(archive.read(filename)).hexdigest() == expected,
                   'Review package member changed: ' + filename)
        manifest = archive.read(record['id'].lower() + '.json')
    return inventory, raw, manifest


def _install(site, files):
    outputs = [(source, keep._safe_path(site, relative)) for relative, source in files.items()]
    for source, target in outputs:
        target.parent.mkdir(parents=True, exist_ok=True)
        if source != target:
            shutil.copyfile(source, target)


def _current_reviews(root, site, stage):
    # The standard restore pins all review frames, but not the optional
    # standalone ZIP or HTML. Retain their exact reviewed bytes on cold builds.
    ledger = keep._read(keep._safe_path(root, 'quality/releases.json'), {})
    files = {}
    for eid in PACKAGES:
        release = ledger.get(eid, {})
        if release.get('decision') != 'release':
            continue
        for ext in ('zip', 'html'):
            digest = release.get('encoded_review_' + ext + '_sha256')
            if not digest:
                continue
            _check(keep.SHA256.fullmatch(digest), 'Invalid current companion digest')
            relative = 'qa/' + eid.lower() + '-review.' + ext
            local = keep._safe_path(site, relative)
            if not _exact(local, digest, MAX_PACKAGE):
                source = stage / ('current-' + local.name)
                _fetch(relative, source, digest, MAX_PACKAGE)
                files[relative] = source
    return files


def archive(root, prior_zips=None):
    """Archive the two old editions independently of the active release map."""
    site = keep._safe_path(root, 'site')
    files = {}
    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        for record in _records(root):
            eid = record['id']
            stem = 'qa/' + eid.lower()
            relative = stem + '-review.zip'
            bundle = _recover(site, stage, relative, PACKAGES[eid], MAX_PACKAGE, prior_zips)
            _, index, manifest = _review(root, record, bundle)
            files[ARCHIVE + '/' + relative] = bundle
            for suffix, data in [('-review-index.json', index), ('.json', manifest)]:
                target = stage / (eid.lower() + suffix)
                target.write_bytes(data)
                files[ARCHIVE + '/' + stem + suffix] = target
            for relative, digest in record['release']['files'].items():
                media = _recover(site, stage, relative, digest, keep.MAX_MEDIA_BYTES)
                files[relative] = files[ARCHIVE + '/' + relative] = media
        files.update(_current_reviews(root, site, stage))
        _install(site, files)
    _check(sum(p.stat().st_size for p in site.rglob('*') if p.is_file()) < 900_000_000,
           'Site exceeds build limit with historical editions')
    return {'preserved': sorted(files)}


def intake(root, source):
    """Check all staged files for both editions before writing any live file."""
    releases, pipeline = keep._setup(root)
    site = keep._safe_path(root, 'site')
    _check(source.is_dir() and source != site and not source.is_relative_to(site),
           'Use a separate downloaded artifact directory')
    files = {}
    for original in _records(root):
        eid = original['id']
        release = releases[eid]
        _check(release.get('decision') == 'release' and release['fingerprint'] != original['fingerprint']
               and set(release['files']).isdisjoint(original['release']['files']),
               'Replacement must have a fresh, approved export')
        record = keep._source_record(root, eid, release, pipeline)
        _check(record['episode']['production']['scene_family'] == 'cinema-' + eid.lower() + '-v1',
               'Expected the reviewed cinema edition')
        stem = 'qa/' + eid.lower()
        relative = stem + '-review.zip'
        bundle = keep._safe_path(source, relative)
        inventory, _, _ = _review(root, record, bundle)
        if 'encoded_review_zip_sha256' in release:
            _check(_exact(bundle, release['encoded_review_zip_sha256']), 'Review ZIP hash mismatch')
        files[relative] = bundle
        inventory[stem + '-review-index.json'] = release['encoded_review_index_sha256']
        if 'encoded_review_html_sha256' in release:
            inventory[stem + '-review.html'] = release['encoded_review_html_sha256']
        for relative, digest in inventory.items():
            path = keep._safe_path(source, relative)
            maximum = keep.MAX_MEDIA_BYTES if relative.startswith('media/') else keep.MAX_QA_BYTES
            _check(_exact(path, digest, maximum), 'Missing or changed staged file: ' + relative)
            files[relative] = path
        keep._manifest_ok(record, keep._read(files[stem + '.json']))
    _install(site, files)
    return [keep.verify_released_local(root, eid) for eid in PACKAGES]


def verify_live(root):
    """Supplement verify_live.py with the archive and old public URLs."""
    manifest = keep._read(keep._safe_path(root, 'expected-site/site-hashes.json'))
    _check(manifest['repository'] == keep.REPOSITORY and manifest['commit'] == os.environ['GITHUB_SHA'],
           'Wrong archive verification manifest')
    checks = {}
    for record in _records(root):
        eid = record['id']
        release = record['release']
        stem = ARCHIVE + '/qa/' + eid.lower()
        checks[stem + '-review.zip'] = PACKAGES[eid]
        checks[stem + '-review-index.json'] = release['encoded_review_index_sha256']
        checks[stem + '.json'] = manifest['files'][stem + '.json']
        for relative, digest in release['files'].items():
            checks[relative] = checks[ARCHIVE + '/' + relative] = digest
    ledger = keep._read(keep._safe_path(root, 'quality/releases.json'))
    for eid in PACKAGES:
        for ext in ('zip', 'html'):
            digest = ledger.get(eid, {}).get('encoded_review_' + ext + '_sha256')
            if digest:
                checks['qa/' + eid.lower() + '-review.' + ext] = digest
    with tempfile.TemporaryDirectory() as temp:
        for relative, digest in checks.items():
            _check(manifest['files'].get(relative) == digest, 'Historical file changed in build')
            _fetch(relative, Path(temp) / 'download', digest, keep.MAX_MEDIA_BYTES, verify=True)
    return {'verified_live': sorted(checks)}


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--intake', type=Path)
    mode.add_argument('--prior-zips', type=Path)
    mode.add_argument('--verify-live', action='store_true')
    args = parser.parse_args()
    root = keep.ROOT
    config = keep._read(keep._safe_path(root, 'automation/config.json'))
    _check(config['site_url'] == keep.SITE_URL and config['allowed_repository'] == keep.REPOSITORY
           and os.environ.get('GITHUB_REPOSITORY', keep.REPOSITORY) == keep.REPOSITORY,
           'Repository or Pages boundary')
    if args.intake:
        result = intake(root, args.intake.resolve())
    elif args.verify_live:
        result = verify_live(root)
    else:
        result = archive(root, args.prior_zips.resolve() if args.prior_zips else None)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
