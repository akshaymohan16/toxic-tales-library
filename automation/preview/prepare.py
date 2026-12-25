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
    # Use the exact Commons copy timed in the edit. The AVI has different timestamps.
    record={"path":"s1.ogv","url":"https://upload.wikimedia.org/wikipedia/commons/3/3b/With-a-Flick-of-the-Lid-A-Novel-Trapping-Mechanism-in-Nepenthes-gracilis-Pitcher-Plants-pone.0038951.s001.ogv","sha256":"290926d7ea2ad57bd9c2c5c2d3142f82793bf3490d679c9f3b0819bdf1fa7db8","author":"Bauer et al. (2012)","credit":"https://doi.org/10.1371/journal.pone.0038951.s001","licence":"CC BY 2.5","subject":"ant","audio":False}
    b=get(record['url'],30000000,['wikimedia.org'])
    if b[:4]!=b'OggS' or sha(b)!=record['sha256']:
        raise RuntimeError('Source variant changed. Do not silently substitute another file.')
    (out/record['path']).write_bytes(b)
    (out/'source.json').write_text(json.dumps([record],indent=2))
    print(record['path'],len(b),sha(b))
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
