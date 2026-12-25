"""Only produce non-postable inputs. No tokens, social posting, site or queue."""
import hashlib, json, pathlib, sys, urllib.request, urllib.parse
from pathlib import Path
src=Path('automation/preview/coho')
p=json.loads((src/'film.json').read_text())
assert p['publication_enabled'] is False and p['release_eligible'] is False
assert p['doi']=='10.1111/1365-2664.12534' and p['pmcid']=='PMC5019255'
sha=lambda b: hashlib.sha256(b).hexdigest()
assert sha(Path('research/fulltext/PMC5019255/article.txt').read_bytes())=='4bb8b2ac6f2efa50cafaf5ae0f3b543cd5ccd8738767f700813699a451f3ba50'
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
    import zipfile,io
    url='https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5019255/supplementaryFiles'
    try:
        z=zipfile.ZipFile(io.BytesIO(get(url,95000000,['ebi.ac.uk','europepmc.org'])))
        movie=next(n for n in z.namelist() if n.lower().endswith(('s008.mov','videos3.mov')))
        if z.getinfo(movie).file_size>35000000: raise ValueError('bad movie size')
        b=z.read(movie)
    except Exception as e:
        print('Supplementary package',type(e).__name__,getattr(e,'code',''))
        url='https://onlinelibrary.wiley.com/doi/suppl/10.1111/1365-2664.12534/supinfo/jpe12534-sup-0008-videos3.mov'
        b=get(url,35000000,['wiley.com','wileycdn.com','amazonaws.com'])
        movie='jpe12534-sup-0008-VideoS3.mov'
    if not any(k in b[:64] for k in [b'ftyp',b'mdat',b'moov']):raise ValueError('Invalid file')
    (out/'s3.mov').write_bytes(b)
    (out/'source.json').write_text(json.dumps(dict(author='Spromberg et al. (2016)',url=url,member=movie,sha256=sha(b),license='CC BY 4.0',doi=p['doi'],clip='Video S3'),indent=2))
    print(movie,len(b),sha(b))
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
        audio,sr=a.create(line,voice='af_heart',speed=.988,lang='en-us')
        sf.write(out/f'line{i:02}.wav',audio,sr)
        print(i,round(len(audio)/sr,3))
