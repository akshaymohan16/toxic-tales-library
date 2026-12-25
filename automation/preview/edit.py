"""Assemble the non-posting 32.5 s pilot from scratch assets, never from a release path.
Run at repository root after rendering intro.mp4 and botany.mp4. No tokens required.
"""
import json, hashlib, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from captions import subtitles
from mix import mix
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from field_footage import extract_clip
folder=Path('preview-inputs')
plan=json.loads((Path(__file__).with_name('rain.json')).read_text())
assert plan['publication_enabled'] is False and plan['release_eligible'] is False
assert hashlib.sha256((folder/'logo.jpg').read_bytes()).hexdigest()=='1fc9f108600c91831e3ca3524a9f7b36ef5ff33a7a5248b403167cd78cd5b742'
asset=dict(id='S1',creator='Bauer U, Di Giusto B, Skepper J, Grafe TU and Federle W (2012)',
    license='CC BY 2.5',license_url='https://creativecommons.org/licenses/by/2.5/',
    source_page='https://commons.wikimedia.org/wiki/File:With-a-Flick-of-the-Lid-A-Novel-Trapping-Mechanism-in-Nepenthes-gracilis-Pitcher-Plants-pone.0038951.s001.ogv',
    changes='Two separate impacts. Silent excerpts, crop, enlargement, circle, captions, second impact at half file speed.',
    sha256='290926d7ea2ad57bd9c2c5c2d3142f82793bf3490d679c9f3b0819bdf1fa7db8')
def clips():
    receipts=[]
    with TemporaryDirectory() as d:
        with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','image2pipe','-framerate','24','-i','-',
            '-map','0:v','-c:v','ffv1','-pix_fmt','bgr0','field.mkv'],stdin=subprocess.PIPE) as pipe:
            for start,speed,count in [(1.812,1,72),(32.24,.5,82)]:
                files,log=extract_clip(folder/'s1.ogv',d,asset,origin='study',start=start,count=count,
                                        speed=speed,crop=(60,40,184,156))
                receipts.append(log)
                for f in files:pipe.stdin.write(f.read_bytes())
            pipe.stdin.close()
            if pipe.wait():raise RuntimeError('Decode failure')
        assert 89 in receipts[0]['source_frame_indices'] and 983 in receipts[1]['source_frame_indices']
        Path('source-usage.json').write_text(json.dumps(receipts,indent=2))
filters = r"""
[0:v]setsar=1,split=2[begin][r];
[r]trim=start_frame=71:end_frame=134,setpts=(PTS-STARTPTS)*76/63,fps=24,trim=end_frame=76[return];
[1:v]setsar=1,split=3[b][c][d];
[d]trim=start_frame=537:end_frame=555,setpts=PTS-STARTPTS[ripple];
[b]trim=end_frame=225,setpts=PTS-STARTPTS[reveal];
[c]trim=start_frame=379:end_frame=537,setpts=PTS-STARTPTS[quiz];
[2:v]split=2[f][fb];
[fb]scale=128:228:flags=area,gblur=sigma=13,scale=720:1280,setsar=1,colorchannelmixer=rr=.16:gg=.33:bb=.32[blur];
[f]scale=720:610:flags=lanczos,setsar=1[film];
[blur][film]overlay=x=0:y=184:shortest=1,format=yuv420p,setsar=1[archive];
[begin][reveal][archive][quiz][return][ripple]concat=n=6:v=1:a=0,setsar=1,fps=24[sequence];
nullsrc=s=720x1280:r=24:d=32.5,format=yuva420p,geq=lum=16:cb=126:cr=123:a='min(165,max(0,(Y-698)*0.63))+min(110,max(0,(240-Y)*0.46))'[shade];
[sequence][shade]overlay=x=0:y=0:shortest=1[sc];
[3:v]scale=88:88:flags=lanczos,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip(43.95-hypot(X-43.5,Y-43.5),0,1)'[logo];
[sc][logo]overlay=44:98,ass=screen.ass:fontsdir=preview-inputs/fonts,format=yuv420p[final]
"""
def assemble():
    clips()
    mix()
    subtitles()
    subprocess.run(['ffmpeg','-v','error','-y','-filter_complex_threads','3',
        '-i',folder/'intro.mp4','-i',folder/'botany.mp4','-i','field.mkv',
        '-i',folder/'logo.jpg','-i','review-mix.wav','-filter_complex',filters,
        '-map','[final]','-map','4:a','-c:v','libx264','-threads','4','-crf','15','-preset','fast',
        '-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
        '-c:a','aac','-b:a','192k','-movflags','+faststart','-metadata','title=Toxic Tales | A trap powered by rain',
        '-metadata','artist=Toxic Tales','-metadata','comment=Unpublished pilot. Animated reconstruction with two silent, cropped, enlarged, annotated excerpts from Bauer et al. (2012), Video S1, DOI 10.1371/journal.pone.0038951.s001. Second excerpt at half speed. '+asset['creator']+' | '+asset['source_page']+' | CC BY 2.5 '+asset['license_url'],
        'pilot.mp4'],check=True)
    total=subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0','pilot.mp4'])
    if int(total.strip())!=780:raise RuntimeError(f'Check edit length {total}')
if __name__=='__main__':assemble()
