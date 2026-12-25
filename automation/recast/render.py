"""Stage one independently reviewable cut. The real calendar, main sources and Pages are never written."""
from pathlib import Path
import json,shutil,sys,os
root=Path.cwd()
assert os.getenv('GITHUB_REPOSITORY')=='akshaymohan16/toxic-tales-library'
number=sys.argv[1]
assert number in ('020','021')
staging=root/'automation/recast/cuts'
# Move the temporary checkout copies aside, leaving the full production source intact in git.
for i,relative in enumerate(('episodes','site/media','site/qa','quality/releases.json','render-cache/index.json')):
    p=root/relative
    if p.exists():
        p.rename(root/('saved-'+str(i)))
for name in ['scripts/production_cinema.py','scripts/build_recast.py','scripts/package_review_recast.py',f'scripts/cinema/tt_{number}_v1.cpp',f'episodes/tt-{number}.json',f'evidence/tt-{number}-cinema.md']:
    dest=root/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(staging/name,dest)
sys.path.insert(0,str(root/'scripts'))
import build_recast as bridge
import package_review
pipeline=bridge.prior._bind(bridge.build.main,select_renderer=bridge.select_renderer,render_fingerprint=bridge.render_fingerprint,release_ok=bridge.release_ok)
pipeline()
package_review.current=bridge
print(package_review.package_review(episode_id='TT-'+number))
manifest=json.loads((root/f'site/qa/tt-{number}.json').read_text())
print(manifest['fingerprint'], manifest['duration'],manifest['final_audio_transcript'])
