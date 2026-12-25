"""Versioned cinema entry point. Every prior dispatch and identity stays frozen."""
import hashlib
import json
from pathlib import Path
import re
import types

import build
import build_ant_seed as previous
import build_motion as frozen_motion
import production_cinema as cinema

DEPENDENCIES = ('scripts/build_cinema.py', 'scripts/production_cinema.py',
                'automation/field_footage.py')


def _new(episode):
    # Do not let removing a family, renderer, or plan opt a new ID out.
    identifier = (episode or {}).get('id', '')
    if not isinstance(identifier, str) or not re.fullmatch(r'TT-[0-9]{3,}', identifier):
        raise ValueError('Missing canonical episode ID')
    number = int(identifier[3:])
    if identifier != f'TT-{number:03d}' or number < 1:
        raise ValueError('Noncanonical episode ID')
    plan = episode.get('production') or {}
    marked = 'cinema' in plan or str(plan.get('scene_family', '')).startswith('cinema-')
    if number >= 22 and not marked:
        raise ValueError('TT-022 and later require cinema production')
    if number < 22 and marked:
        raise ValueError('Cinema may not replace an archived episode')
    return number >= 22


def select_renderer(episode):
    if not _new(episode):
        return previous.select_renderer(episode)
    cinema.validate_motion_spec(episode)
    return cinema


def render_fingerprint(path, evidence_path, renderer, editorial_source):
    episode = json.loads(Path(path).read_text(encoding='utf-8'))
    if _new(episode) != (renderer is cinema):
        raise ValueError('Renderer does not match the episode generation')
    if renderer is not cinema:
        return previous.render_fingerprint(path, evidence_path, renderer, editorial_source)
    cinema.validate_motion_spec(episode)
    inherited = frozen_motion.render_fingerprint(
        path, evidence_path, frozen_motion.motion_renderer, editorial_source)
    digest = hashlib.sha256(('cinema-v1\0' + inherited).encode('ascii'))
    for relative in (*DEPENDENCIES, cinema.source_name(episode)):
        content = (build.ROOT / relative).read_bytes()
        digest.update(relative.encode('utf-8') + b'\0')
        digest.update(len(content).to_bytes(8, 'big'))
        digest.update(content)
    return digest.hexdigest()


def _bind(fn, **replacements):
    namespace = dict(fn.__globals__)
    namespace.update(replacements)
    return types.FunctionType(fn.__code__, namespace, fn.__name__, fn.__defaults__, fn.__closure__)


def _motion_review(release, manifest, episode):
    checker = _bind(frozen_motion.motion_review_ok, motion_renderer=cinema,
                    validate_motion_spec=cinema.validate_motion_spec)
    return checker(release, manifest, episode)


def release_ok(release, manifest, episode=None):
    try:
        if not _new(episode):
            if str(manifest.get('scene_family', '')).startswith('cinema-'):
                return False
            return previous.release_ok(release, manifest, episode)
        # Preserve the review index requirement even when this predicate is
        # called separately from the workflow's exact-byte restore step.
        if (not isinstance(release, dict)
                or not re.fullmatch(r'[0-9a-f]{64}', release.get('encoded_review_index_sha256', ''))
                or manifest.get('editorial_style') != 'science-journalism'
                or manifest.get('editorial_standard') != build.STANDARD):
            return False
        cinema.validate_export(episode, manifest)
        return _bind(frozen_motion.release_ok, motion_review_ok=_motion_review)(release, manifest, episode)
    except (AssertionError, OSError, TypeError, KeyError, ValueError, IndexError, AttributeError):
        return False


def main():
    if build.os.environ.get('GITHUB_REPOSITORY', build.REPO) != build.REPO:
        raise ValueError('Repository boundary')
    # The workflow has already run preserve_current_releases.py using config.
    frozen_motion.preserve_legacy_releases()
    _bind(build.main, select_renderer=select_renderer, render_fingerprint=render_fingerprint,
          release_ok=release_ok)()


if __name__ == '__main__':
    main()
