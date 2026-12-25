"""Only produce non-postable inputs. No tokens, social posting, site or queue."""
import hashlib, json, pathlib, sys, urllib.request, urllib.parse
from pathlib import Path
src=Path('automation/preview')
p=json.loads((src/'rain.json').read_text())
assert p['publication_enabled'] is False and p['release_eligible'] is False
assert p['doi']=='10.1371/journal.pone.0038951' and p['pmcid']=='PMC3374759'
sha=lambda b: hashlib.sha256(b).hexdigest()
assert sha(Path('research/fulltext/PMC3374759/article.txt').read_bytes())=='061d7f056aa0d4d46abf50de210dba8a875484772887ab553d551dd4214734c4'
out=Path('preview-inputs')
out.mkdir(exist_ok=True)
def get(url,limit,domains):
    request=urllib.request.Request(url,headers={'User-Agent':'ToxicTalesReview/1.0 (academic science communication; CC BY)'})
    with urllib.request.urlopen(request,timeout=80) as r:
        u=urllib.parse.urlparse(r.geturl())
        assert u.scheme=='https' and any(u.hostname==d or u.hostname.endswith('.'+d) for d in domains)
        b=r.read(limit+1)
        if r.status!=200 or not 1000<len(b)<=limit: raise ValueError('bad size')
        return b

if sys.argv[1]=='footage':
    records=[]
    for i in [1,2,3]:
        filename=f'With-a-Flick-of-the-Lid-A-Novel-Trapping-Mechanism-in-Nepenthes-gracilis-Pitcher-Plants-pone.0038951.s00{i}.ogv'
        key=hashlib.md5(filename.encode(),usedforsecurity=False).hexdigest()
        urls=[('https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0038951.s00'+str(i)+'&type=supplementary','avi'),(f'https://upload.wikimedia.org/wikipedia/commons/{key[0]}/{key[:2]}/{filename}','ogv')]
        for url,ext in urls:
            try:
                b=get(url,30000000,['plos.org','wikimedia.org','amazonaws.com','figshare.com','plos.figshare.com'])
                if b[:4] not in [b'RIFF',b'OggS']: raise ValueError('no media')
                name=f's{i}.'+ext
                (out/name).write_bytes(b)
                records.append(dict(path=name,url=url,sha256=sha(b),author='Bauer et al. (2012)',credit='https://doi.org/'+p['doi']+f'.s00{i}',licence='CC BY 4.0' if ext=='avi' else 'CC BY 2.5',subject='ant' if i<3 else 'housefly',audio=False))
                print(name,len(b),sha(b))
                break
            except Exception as e: print('Unavailable',i,ext,type(e).__name__,getattr(e,'code',''))
    (out/'source.json').write_text(json.dumps(records,indent=2))
    if not any(r['path'].startswith('s1.') for r in records): raise RuntimeError('No verified S1')
elif sys.argv[1]=='speech':
    import soundfile as sf
    from kokoro_onnx import Kokoro
    def model(name,expected):
        path=Path(name)
        b=get('https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'+name,400000000,['github.com','githubusercontent.com'])
        assert sha(b)==expected
        path.write_bytes(b)
        return str(path)
    a=Kokoro(model('kokoro-v1.0.onnx','7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'),model('voices-v1.0.bin','bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'))
    for i,line in enumerate(p['lines']):
        audio,sr=a.create(line,voice='af_heart',speed=1.04,lang='en-us')
        sf.write(out/f'line{i:02}.wav',audio,sr)
        print(i,round(len(audio)/sr,3))
