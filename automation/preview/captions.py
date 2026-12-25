"""Write the on-screen voice track and evidence markings at phone scale."""
from pathlib import Path
import math
header=r"""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Line,Inter,63,&H00FCFFFF,&H00FCFFFF,&H6A0D1000,&H900A0800,-1,0,0,0,100,100,-1,0,1,2.4,2,5,0,0,0,1
Style: Source,Inter,23,&H00F9FFFF,&H00F9FFFF,&H980A0700,&H910A0700,-1,0,0,0,100,100,1,0,1,1.3,1,5,0,0,0,1
Style: Mark,Inter,52,&H0046FFCC,&H0046FFCC,&H55090900,&H900A0800,-1,0,0,0,100,100,0,0,1,2.2,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
lime=r"{\c&H48FFCF&}"
white=r"{\c&HF8FFFE&}"
def timestamp(t):
    c=round(t*100)
    return f'0:00:{c//100:02d}.{c%100:02d}'
def subtitles():
    out=[header]
    def event(a,b,style,line,tags,layer=2):
        out.append(f'Dialogue: {layer},{timestamp(a)},{timestamp(b)},{style},,0,0,0,,{{{tags}}}{line}\n')
    def cap(a,b,first,second='',size=64,y=925):
        x=340
        rows=[first]+([second] if second else [])
        for i,s in enumerate(rows):
            pos=int(y+(i-(len(rows)-1)*.5)*size*.99)
            s=s.replace('*',lime,1).replace('*',white,1)
            event(a,b,'Line',s,fr'\fs{size}\move({x},{pos+10},{x},{pos},0,129)\fad(63,40)\blur0.58')
    def info(a,b,s,y=142,x=149,n=26):
        event(a,b,'Source',s,fr'\an4\pos({x},{y})\fs{n}\fad(85,75)\blur0.4')
    info(0,374/24,'ANIMATION')
    info(374/24,446/24,'STUDY FILM')
    info(446/24,22,'SECOND DROP   /   ½ SPEED')
    info(22,686/24,'ANIMATION')
    info(686/24,32.5,'ANIMATED REPLAY')
    cap(0,1.75,'Watch the *ant*','under this leaf.',60)
    cap(1.75,3.21,'Now watch','*the drop.*',68)
    cap(3.21,4.32,'It hits the *top.*',size=67)
    cap(4.32,6.21,'The ant falls','off the *bottom.*',61,301)
    cap(6.21,8.03,'That leaf is the lid','of a *pitcher plant*',58)
    cap(8.03,9.08,'in *Borneo.*',size=66)
    event(7.21,9.07,'Source','Nepenthes gracilis',r'\pos(338,811)\fs32\i1\fad(138,95)')
    cap(9.08,10.88,"There's *nectar*",'underneath,',64)
    cap(10.88,13.25,'right above a pool','of *digestive fluid.*',56)
    cap(13.25,15.58,'So, did the rain','just make it *slippery?*',53)
    # The archive has a shorter native aspect ratio. Credit it outside the action.
    info(374/24,22,'Bauer et al. 2012  /  Video S1  /  CC BY 2.5',824,63,26)
    cap(374/24,17.04,'Scientists','*made it rain*',58,935)
    cap(17.04,446/24,'on *five pitchers*','in the lab.',58,935)
    cap(446/24,20.13,'About','*four in ten* ants',59,935)
    cap(20.13,22,'visiting the underside','*fell in.*',51,935)
    cap(22,23.72,'Then they turned','the rain *off.*',57)
    cap(23.72,24.97,'The plant','was *still wet.*',61)
    cap(24.97,27.23,'How many fell','*from the lid?*',65)
    event(27.23,28.58,'Mark','0',r'\pos(334,865)\fs237\fscx60\fscy60\t(0,165,0.42,\fscx100\fscy100)\fad(28,66)\blur0.4')
    event(27.31,28.58,'Source','FROM THE LID  /  NEXT 10 MIN',r'\pos(336,985)\fs27\fad(80,60)')
    cap(28.58,30.49,'The drop gives','the lid *a jolt.*',61)
    cap(30.49,32.35,'And the plant','*gets lunch.*',64,300)
    # Circle only the actual ant before the impact, with no invented trajectory.
    for a,b,cy in [(374/24+0.07,16.75,93),(446/24+.055,19.65,95)]:
        cx=round((198-60)*720/184)
        cy=round(184+(cy-40)*610/156)
        def contour(rad,sgn):
            points=[(round(cx+rad*math.cos(sgn*k*math.pi/48)),round(cy+rad*math.sin(sgn*k*math.pi/48))) for k in range(96)]
            return 'm %d %d l '%points[0]+' '.join('%d %d'%p for p in points[1:])+' '
        event(a,b+.42,'Mark',contour(50,1)+contour(46,-1),r'\pos(0,0)\an7\p1\bord0\shad0\fad(111,496)\blur0.68')
    Path('screen.ass').write_text(''.join(out),encoding='utf-8')
if __name__=='__main__':subtitles()
