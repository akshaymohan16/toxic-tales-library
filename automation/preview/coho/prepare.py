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
    with urllib.request.urlopen(request,timeout=185) as r:
        u=urllib.parse.urlparse(r.geturl())
        assert u.scheme=='https' and any(u.hostname==d or u.hostname.endswith('.'+d) for d in domains)
        b=r.read(limit+1)
        if r.status!=200 or not 1000<len(b)<=limit: raise ValueError('bad size')
        return b

if sys.argv[1]=='footage':
    import zipfile,io
    import xml.etree.ElementTree as ET, re, tarfile
    movie="JPE-53-398-s008.mov"
    assert movie in Path("research/fulltext/PMC5019255/article.xml").read_text()
    bucket="https://pmc-oa-opendata.s3.amazonaws.com/"
    sources=[]
    try:
        index=ET.fromstring(get(bucket+"?list-type=2&prefix=PMC5019255.",100000,["amazonaws.com"]))
        names=[n.text for n in index.findall(".//{*}Key") if n.text]
        print('Found',len(names),'open objects')
        for k in sorted(names,reverse=True):
            if re.fullmatch(r'PMC5019255\.\d+/[\w/.-]*JPE-53-398-s008\.mov',k,re.I):
                sources.append(bucket+k)
    except Exception as e: print('PMC index',type(e).__name__)
    sources.append(bucket+'PMC5019255.1/'+movie)
    try:
        raw=urllib.request.urlopen('https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id=PMC5019255',timeout=18).read(16000)
        for link in ET.fromstring(raw).findall('.//link'):
            f=link.get('href','')
            if f.startswith('ftp://ftp.ncbi.nlm.nih.gov/pub/pmc/oa_package/') and f.endswith('PMC5019255.tar.gz'):
                sources.append(f.replace('ftp://','https://'))
    except Exception as e: print('OA',type(e).__name__)
    sources.append('https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5019255/supplementaryFiles')
    for url in dict.fromkeys(sources):
        try:
            print('Reading',url,flush=True)
            data=get(url,125000000,['amazonaws.com','nih.gov','ebi.ac.uk','europepmc.org'])
            if url.endswith('.tar.gz'):
                with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as f:
                    m=next(x for x in f if x.isfile() and x.name.endswith('/'+movie) and x.size<35000000)
                    b=f.extractfile(m).read()
            elif url.endswith('Files'):
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    member=next(n for n in z.namelist() if n.endswith(movie))
                    if z.getinfo(member).file_size>35000000: raise ValueError('bad movie size')
                    b=z.read(member)
            else: b=data
            if len(b)>1000000 and any(x in b[:64] for x in (b'moov',b'mdat',b'ftyp',b'wide')):break
        except Exception as e:print(type(e).__name__,getattr(e,'code',''))
    else: raise RuntimeError('No valid S3 footage')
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
