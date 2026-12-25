"""Add two study-locked cinema editions while retaining the frozen dispatchers."""
import importlib.util
import json
from pathlib import Path

import build
import build_cinema as prior

STUDIES = {
    'TT-020': ('10.1371/journal.pone.0061617', 'cinema-tt-020-v1', 'tt_020_v1.cpp'),
    'TT-021': ('10.1098/rsos.230530', 'cinema-tt-021-v1', 'tt_021_v1.cpp'),
}


def _recast(episode):
    eid = (episode or {}).get('id')
    if eid not in STUDIES:
        return False
    plan = episode.get('production') or {}
    family = plan.get('scene_family', '')
    if 'cinema' not in plan and not str(family).startswith('cinema-'):
        return False
    doi, expected, _ = STUDIES[eid]
    if family != expected or episode.get('doi') != doi or not isinstance(plan.get('cinema'), dict):
        raise ValueError('Cinema edition must match the original study and exact scene family')
    return True


def _program_name(episode):
    if not _recast(episode):
        raise ValueError('Expected an authorised cinema edition')
    return 'scripts/cinema/' + STUDIES[episode['id']][2]


def _private_module(module):
    # All internal calls see the edition-specific identity in this private
    # namespace. Neither original module nor any frozen file is modified.
    spec = importlib.util.spec_from_file_location('_recast_' + module.__name__, module.__file__)
    private = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(private)
    return private


cinema = _private_module(prior.cinema)
cinema.source_name = _program_name
# TT-020 Movie S1 and S2 are WMV in ASF containers. The cinema module
# instantiates its own decoder, preserving every shared check and policy.
_flags = list(cinema.field.INPUT)
_flags[_flags.index('-format_whitelist') + 1] += ',asf'
cinema.field.INPUT = _flags
editions = _private_module(prior)
editions.cinema = cinema
editions._new = _recast
editions.DEPENDENCIES += ('scripts/build_recast.py',)


def _pipeline(episode):
    return editions if _recast(episode) else prior


def select_renderer(episode):
    return _pipeline(episode).select_renderer(episode)


def render_fingerprint(path, evidence_path, renderer, editorial_source):
    episode = json.loads(Path(path).read_text(encoding='utf-8'))
    route = _pipeline(episode)
    if (route is editions) != (renderer is cinema):
        raise ValueError('Cinema edition renderer identity mismatch')
    return route.render_fingerprint(path, evidence_path, renderer, editorial_source)


def release_ok(release, manifest, episode=None):
    try:
        return _pipeline(episode).release_ok(release, manifest, episode)
    except (AttributeError, TypeError, ValueError):
        return False


def main():
    if build.os.environ.get('GITHUB_REPOSITORY', build.REPO) != build.REPO:
        raise ValueError('Repository boundary')
    prior.frozen_motion.preserve_legacy_releases()
    prior._bind(build.main, select_renderer=select_renderer, render_fingerprint=render_fingerprint,
                release_ok=release_ok)()


if __name__ == '__main__':
    main()
