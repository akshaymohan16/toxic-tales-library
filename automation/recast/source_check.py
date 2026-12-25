from pathlib import Path
import urllib.request as web, urllib.parse as parse, hashlib, json
from xml.etree import ElementTree as xml
root=Path("research/fulltext/PMC3629028")
d=root.joinpath("article.xml").read_text()
assert "10.1371/journal.pone.0061617" in d
out=Path('checked')
out.mkdir()
bucket="https://pmc-oa-opendata.s3.amazonaws.com/"
entries=xml.fromstring(web.urlopen(bucket+"?list-type=2&prefix=PMC3629028.",timeout=30).read())
for k in entries.findall(".//{*}Key"):
    filename=k.text.split('/')[-1]
    if filename not in ['pone.0061617.s001.wmv','pone.0061617.s002.wmv'] or filename not in d:continue
    url=bucket+k.text
    raw=web.urlopen(url,timeout=45).read(32_000_000)
    assert 4000<len(raw)<32_000_000
    item=dict(url=url,size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    print(json.dumps(item))
    (out/filename).write_bytes(raw)
    (out/(filename+'.json')).write_text(json.dumps(item))
assert list(out.glob('*.wmv'))
