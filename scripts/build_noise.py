"""Additive TT-017 dispatch; delegate all prior fingerprints and releases unchanged."""
import hashlib
import types
import build
import build_motion as frozen_motion
import build_light as previous
import production_noise as noise

DEPENDENCIES = ('scripts/production_noise.py', 'scripts/build_noise.py')
def select_renderer(episode):
    if (episode or {}).get('production', {}).get('scene_family') == noise.FAMILY:
        noise.validate_motion_spec(episode)
        return noise
    return previous.select_renderer(episode)
def render_fingerprint(path,evidence_path,renderer,editorial_source):
    if renderer is not noise:
        return previous.render_fingerprint(path,evidence_path,renderer,editorial_source)
    inherited=frozen_motion.render_fingerprint(path,evidence_path,frozen_motion.motion_renderer,editorial_source)
    digest=hashlib.sha256(('fish-noise-antipredator-2014\\0'+inherited).encode('ascii'))
    for relative in DEPENDENCIES:
        content=(build.ROOT/relative).read_bytes()
        digest.update(relative.encode('utf-8')+b'\\0')
        digest.update(len(content).to_bytes(8,'big'))
        digest.update(content)
    return digest.hexdigest()
def noise_motion_review_ok(release,manifest,episode):
    namespace=dict(frozen_motion.motion_review_ok.__globals__)
    namespace.update(validate_motion_spec=noise.validate_motion_spec,motion_renderer=noise)
    checker=types.FunctionType(frozen_motion.motion_review_ok.__code__,namespace,'noise_motion_review_ok',frozen_motion.motion_review_ok.__defaults__,frozen_motion.motion_review_ok.__closure__)
    return checker(release,manifest,episode)
def release_ok(release,manifest,episode=None):
    if not episode or episode.get('production',{}).get('scene_family')!=noise.FAMILY:
        if manifest.get('scene_family')==noise.FAMILY:
            return False
        return previous.release_ok(release,manifest,episode)
    if manifest.get('scene_family')!=noise.FAMILY or manifest.get('scene_doi')!=noise.DOI:
        return False
    namespace=dict(frozen_motion.release_ok.__globals__)
    namespace['motion_review_ok']=noise_motion_review_ok
    checker=types.FunctionType(frozen_motion.release_ok.__code__,namespace,'light_release_ok',frozen_motion.release_ok.__defaults__,frozen_motion.release_ok.__closure__)
    return checker(release,manifest,episode)
def main():
    assert build.os.environ.get('GITHUB_REPOSITORY',build.REPO)==build.REPO
    frozen_motion.preserve_legacy_releases()
    namespace=dict(build.main.__globals__)
    namespace.update(select_renderer=select_renderer,render_fingerprint=render_fingerprint,release_ok=release_ok)
    pipeline=types.FunctionType(build.main.__code__,namespace,'build_noise_pipeline',build.main.__defaults__,build.main.__closure__)
    pipeline()
if __name__=='__main__':
    main()
