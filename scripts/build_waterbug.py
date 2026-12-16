"""Additive TT-019 dispatch; delegate all prior fingerprints and releases unchanged."""
import hashlib
import types
import build
import build_motion as frozen_motion
import build_snail as previous
import production_waterbug as waterbug

DEPENDENCIES = ('scripts/production_waterbug.py', 'scripts/build_waterbug.py')
def select_renderer(episode):
    if (episode or {}).get('production', {}).get('scene_family') == waterbug.FAMILY:
        waterbug.validate_motion_spec(episode)
        return waterbug
    return previous.select_renderer(episode)
def render_fingerprint(path,evidence_path,renderer,editorial_source):
    if renderer is not waterbug:
        return previous.render_fingerprint(path,evidence_path,renderer,editorial_source)
    inherited=frozen_motion.render_fingerprint(path,evidence_path,frozen_motion.motion_renderer,editorial_source)
    digest=hashlib.sha256(('waterbug-clothianidin-2017\\0'+inherited).encode('ascii'))
    for relative in DEPENDENCIES:
        content=(build.ROOT/relative).read_bytes()
        digest.update(relative.encode('utf-8')+b'\\0')
        digest.update(len(content).to_bytes(8,'big'))
        digest.update(content)
    return digest.hexdigest()
def waterbug_motion_review_ok(release,manifest,episode):
    namespace=dict(frozen_motion.motion_review_ok.__globals__)
    namespace.update(validate_motion_spec=waterbug.validate_motion_spec,motion_renderer=waterbug)
    checker=types.FunctionType(frozen_motion.motion_review_ok.__code__,namespace,'waterbug_motion_review_ok',frozen_motion.motion_review_ok.__defaults__,frozen_motion.motion_review_ok.__closure__)
    return checker(release,manifest,episode)
def release_ok(release,manifest,episode=None):
    if not episode or episode.get('production',{}).get('scene_family')!=waterbug.FAMILY:
        if manifest.get('scene_family')==waterbug.FAMILY:
            return False
        return previous.release_ok(release,manifest,episode)
    if manifest.get('scene_family')!=waterbug.FAMILY or manifest.get('scene_doi')!=waterbug.DOI:
        return False
    namespace=dict(frozen_motion.release_ok.__globals__)
    namespace['motion_review_ok']=waterbug_motion_review_ok
    checker=types.FunctionType(frozen_motion.release_ok.__code__,namespace,'snail_release_ok',frozen_motion.release_ok.__defaults__,frozen_motion.release_ok.__closure__)
    return checker(release,manifest,episode)
def main():
    assert build.os.environ.get('GITHUB_REPOSITORY',build.REPO)==build.REPO
    frozen_motion.preserve_legacy_releases()
    namespace=dict(build.main.__globals__)
    namespace.update(select_renderer=select_renderer,render_fingerprint=render_fingerprint,release_ok=release_ok)
    pipeline=types.FunctionType(build.main.__code__,namespace,'build_waterbug_pipeline',build.main.__defaults__,build.main.__closure__)
    pipeline()
if __name__=='__main__':
    main()
