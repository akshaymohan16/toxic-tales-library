from captions import captions
import hashlib,subprocess
from pathlib import Path
assert hashlib.sha256(Path('s3.mov').read_bytes()).hexdigest()=='1e650100f1f4b9bac2cb51faadbf89b700ea2c4adaf36ccbea4527acb99b89d6'
assert hashlib.sha256(Path('logo.jpg').read_bytes()).hexdigest()=='1fc9f108600c91831e3ca3524a9f7b36ef5ff33a7a5248b403167cd78cd5b742'
captions()
graph=r"""
[0:v]setsar=1,split=4[eye][cnt1][cnt2][hero];
[eye]trim=end_frame=84,setpts=PTS-STARTPTS[start];
[hero]trim=start_frame=216:end_frame=336,setpts=PTS-STARTPTS[end];
[cnt1]trim=start_frame=96:end_frame=198,setpts=PTS-STARTPTS,scale=144:256,gblur=sigma=6,scale=720:1280,drawbox=c=0x021922@0.72:t=fill[data1];
[cnt2]trim=start_frame=96:end_frame=216,setpts=PTS-STARTPTS,hflip,scale=144:256,gblur=sigma=5,scale=720:1280,drawbox=c=0x031E29@0.68:t=fill[data2];
[1:v]setsar=1,setpts=PTS-STARTPTS[street];
[2:v]setsar=1,setpts=PTS-STARTPTS[glass];
[3:v]split=3[ctrl][tr][filt];
"""
for stream,ss,x,y,frames in [('ctrl',8.00,0,0,42),('tr',7.90,720,540,108),('filt',8.50,720,0,72)]:
    graph+=f'[{stream}]trim=start={ss},setpts=PTS-STARTPTS,crop=720:480:{x}:{y},setsar=1,fps=24,trim=end_frame={frames},split=2[{stream}fg][{stream}bg];\n'
    graph+=f'[{stream}bg]scale=128:228:flags=area,gblur=sigma=11,scale=720:1280,setsar=1,drawbox=c=0x031822@0.90:t=fill[{stream}blur];\n'
    graph+=f'[{stream}blur][{stream}fg]overlay=x=0:y=308:shortest=1,setsar=1,format=yuv420p[{stream}out];\n'
overlay=r"""nullsrc=s=720x1280:r=24:d=0.04,format=yuva420p,geq=lum=16:cb=126:cr=123:a='min(178,max(0,(Y-690)*0.66))+min(122,max(0,(275-Y)*0.45))'[shade];
[sequence][shade]overlay=x=0:y=0[sc];
[4:v]scale=88:88:flags=lanczos,format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*clip(43.95-hypot(X-43.5,Y-43.5),0,1)'[logo];
[sc][logo]overlay=44:98,ass=screen.ass,format=yuv420p[final]"""
graph+=r"""[start][street][ctrlout][trout][data1][glass][filtout][data2][end]concat=n=9:v=1:a=0,setsar=1,fps=24[sequence];
"""+overlay
credit='Original animation, score and narration. Silent native-speed panel crops and labels from Video S3, Coho salmon spawner mortality in western U.S. urban watersheds, by Julann A. Spromberg, David H. Baldwin, Steven E. Damm, Jenifer K. McIntyre, Michael Huff, Catherine A. Sloan, Bernadita F. Anulacion, Jay W. Davis and Nathaniel L. Scholz (2016). https://doi.org/10.1111/1365-2664.12534 | https://pmc.ncbi.nlm.nih.gov/articles/PMC5019255/ | CC BY 4.0 https://creativecommons.org/licenses/by/4.0/'
subprocess.run(['ffmpeg','-loglevel','error','-y','-filter_complex_threads','3','-i','coho.mp4','-i','road.mp4','-i','column.mp4','-i','s3.mov','-i','logo.jpg','-i','audio.wav','-filter_complex',graph,'-map','[final]','-map','5:a','-c:v','libx264','-threads','4','-crf','15','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart','-metadata','title=Toxic Tales | The road and the salmon','-metadata','artist=Toxic Tales','-metadata','comment='+credit,'salmon.mp4'],check=True)
n=subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0','salmon.mp4'])
assert int(n)==1008,n
