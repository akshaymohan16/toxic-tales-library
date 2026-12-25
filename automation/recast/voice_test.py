import production_pilot as v
from pathlib import Path
import json
a=v.Voice()
for ep,lines in json.loads(Path("automation/recast/voice.json").read_text()).items():
    out=Path('audition')/ep
    out.mkdir(parents=True,exist_ok=True)
    total=0
    for i,(l,k,e,t) in enumerate(lines):
        s=dict(speech=l.replace('|',' '),captions=l.split('|'),shots=[dict(kind=k)],pause_after=t)
        try:
            _,caps,audit,d=a.make(dict(id=ep,production=dict(voice_speed=.98,segments=[s])),out)
            print('HEARD',ep,i,round(d,3),audit[0]['transcript'], flush=True)
            (out/'narration.wav').rename(out/f'spoken-{i:02}.wav')
            total+=d
        except ValueError as exc:
            print("REVISE",ep,i,str(exc),flush=True)
    print("seconds",ep,total)
