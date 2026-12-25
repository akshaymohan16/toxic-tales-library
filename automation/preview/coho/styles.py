from captions import header,timestamp
from pathlib import Path
import subprocess
out=[header]
def cue(a,b,s,tags,layer=3):
    out.append(f'Dialogue: {layer},{timestamp(a)},{timestamp(b)},Line,,0,0,0,,{{{tags}}}{s}\n')
def plate(a,b,x,y,w,h,ink,alt=''):
    cue(a,b,f'm 0 0 l {w} 0 {w} {h} 0 {h}',fr'\an7\pos({x},{y})\bord0\shad0\p1\c&H{ink}&'+alt,1)
a,b,c=5.5,11,16.5
cue(0,a,'A    LIVING PROOF',r'\pos(345,1090)\fs27\fsp3')
ink='393C11'
ochre='215DC3'
green='50410C'
def note(x,y,s,n,t=a,u=b,f='DM Mono',color=ink,extra=''):
    cue(t,u,s,fr'\an4\pos({x},{y})\fs{n}\bord0\shad0\b0\fn{f}\c&H{color}&'+extra)
plate(a,b,46,213,628,2,ink)
plate(a,b,46,803,628,2,ink)
plate(a,b,46,1049,628,2,ink)
note(154,141,'B   FIELD NOTES',35,f='DM Mono',extra=r'\fsp3')
note(493,141,'Animation',23)
note(46,262,'Oncorhynchus kisutch',41,a,9,'Cormorant Garamond',green,r'\i1\b1')
note(46,262,'Seattle, Washington',41,9,b,'Cormorant Garamond',green,r'\i1\b1')
note(46,1090,'TOXIC TALES    /    PACIFIC NORTHWEST',23)
for i in range(63):
    plate(a,b,46+10*i,805,2,15 if i%5==0 else 6,ink)
note(46,887,'How can a road kill',69,a,7.05,'Cormorant Garamond',ink,r'\b1\fad(85,30)')
note(46,960,'a salmon',69,a,7.05,'Cormorant Garamond',ochre,r'\i1\b1\fad(85,30)')
note(46,887,'that never',69,7.05,9,'Cormorant Garamond',ink,r'\b1\fad(85,30)')
note(46,960,'touches it?',69,7.05,9,'Cormorant Garamond',ochre,r'\i1\b1\fad(85,30)')
note(46,887,'In Seattle,',69,9,b,'Cormorant Garamond',ink,r'\b1\fad(85,30)')
note(46,960,'the clue was rain.',69,9,b,'Cormorant Garamond',ochre,r'\i1\b1\fad(85,30)')
plate(b,c,46,218,156,6,'2166FF')
cue(b,c,'C   AFTER DARK',r'\an4\pos(152,140)\fnBarlow Condensed\fs42\fsp2\bord0\shad0')
cue(b,c,'ANIMATION',r'\an4\pos(475,140)\fnDM Mono\fs25\bord0\shad0\b0')
def noir(a,b,line,y,n,orange=False):
    col='2166FF' if orange else 'EBF8FC'
    cue(a,b,line,fr'\an4\move(20,{y},46,{y},0,164)\fnBebas Neue\fs{n}\fscx92\bord0\shad0\c&H{col}&\b0\fad(45,0)')
noir(b,12.55,'HOW CAN A ROAD',884,92)
noir(b,12.55,'KILL A SALMON',987,120,True)
noir(12.55,14.5,'THAT NEVER',884,92)
noir(12.55,14.5,'TOUCHES IT?',987,120,True)
noir(14.5,c,'IN SEATTLE,',884,92)
noir(14.50,c,'THE CLUE WAS RAIN.',987,96,True)
plate(b,c,46,1101,597,2,'C9B482')
Path('styles.ass').write_text(''.join(out))
graph=r"""
[0:v]trim=end_frame=132,setsar=1,setpts=PTS-STARTPTS[first];
[1:v]trim=end_frame=84,setsar=1,setpts=PTS-STARTPTS[fish];
[2:v]trim=end_frame=48,setsar=1,setpts=PTS-STARTPTS[city];
[fish][city]concat=n=2:v=1:a=0,setsar=1,fps=24,split=2[art][crime];
[art]crop=720:570:0:270,scale=628:490,setsar=1,split=2[s][d];
[s]format=gray,edgedetect=low=.046:high=.16,negate,format=gbrp[edge];
[d]hue=s=.48,eq=contrast=1.18:brightness=.06,format=gbrp[ill];
[ill][edge]blend=all_mode=normal:all_opacity=.59,colorchannelmixer=rr=.97:gg=.91:bb=.75,noise=alls=8:allf=u,format=yuv420p[drawing];
color=c=0xF5E9CE:s=720x1280:r=24:d=5.5,noise=alls=6:allf=u[paper];
[paper][drawing]overlay=46:308:shortest=1[sketch];
[crime]split=2[image][ink];
[image]eq=contrast=1.36:brightness=-.086:saturation=.65,colorchannelmixer=rr=.62:gg=1.08:bb=1.28,format=gbrp[blue];
[ink]edgedetect=low=.068:high=.18,colorchannelmixer=rr=.05:gg=.95:bb=1,format=gbrp[inc];
[blue][inc]blend=all_mode=screen:all_opacity=.58,drawbox=y=0:h=220:t=fill:c=0x030C12@.94,drawbox=y=793:h=490:t=fill:c=0x030A0F@.92,format=yuv420p[dark];
[sketch][dark]concat=n=2:v=1:a=0[parts];
[3:v]scale=88:88:flags=lanczos,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip(43.95-hypot(X-43.5,Y-43.5),0,1)'[logo];
[parts][logo]overlay=44:98,setsar=1[p];
[first][p]concat=n=2:v=1:a=0,fps=24,ass=styles.ass,format=yuv420p[final];
[4:a]atrim=duration=5.5,asetpts=PTS-STARTPTS,afade=t=out:st=5.28:d=0.22,aloop=loop=2:size=264000[sound]
"""
subprocess.run(['ffmpeg','-loglevel','error','-y','-filter_complex_threads','3','-i','salmon.mp4','-i','coho.mp4','-i','road.mp4','-i','logo.jpg','-i','audio.wav','-filter_complex',graph,'-map','[final]','-map','[sound]','-c:v','libx264','-threads','4','-crf','16','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart','-metadata','title=Toxic Tales | Three openings','-metadata','artist=Toxic Tales','styles.mp4'],check=True)
