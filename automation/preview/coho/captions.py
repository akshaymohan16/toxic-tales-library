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
def captions():
    out=[header]
    def event(a,b,style,line,tags,layer=2):
        out.append(f'Dialogue: {layer},{timestamp(a)},{timestamp(b)},{style},,0,0,0,,{{{tags}}}{line}\n')
    def cap(a,b,l1,l2='',n=62,y=925):
        rows=[l1]+([l2] if l2 else [])
        for i,s in enumerate(rows):
            pos=int(y+(i-(len(rows)-1)*.50)*n*.99)
            s=s.replace('*',lime,1).replace('*',white,1)
            event(a,b,'Line',s,fr'\fs{n}\move(342,{pos+10},342,{pos},0,125)\fad(52,36)\blur0.50')
    def label(a,b,s,y=142,x=149,n=24,c='FCFFFE',anchor=4):
        event(a,b,'Source',s,fr'\an{anchor}\pos({x},{y})\fs{n}\fad(59,60)\c&H{c}&\blur0.3')
    for a,b,s in [(0,9.5,'ANIMATION'),(9.5,15.75,'STUDY FILM'),(15.75,20,'STUDY RESULTS'),(20,29,'ANIMATED CUTAWAY'),(29,32,'STUDY FILM'),(32,37,'STUDY RESULTS'),(37,42,'ANIMATION')]:
        label(a,b,s)
    for a,b,tt in [(9.5,11.25,'Clean well water'),(11.25,15.75,'Untreated runoff'),(29,32,'Filtered runoff')]:
        label(a,b,'4 H EXPOSURE   /   FILMED IN CLEAN WATER',217,58,22,'48FFCF')
        event(a,b,'Line',tt,r'\an4\fs49\pos(56,262)\fad(45,34)')
        label(a,b,'Spromberg et al. 2016   /   S3   /   CC BY 4.0',823,340,21,'E0F2EE',5)
    label(13.14,15.73,'LOSS OF BALANCE',266,613,21,'48FFCF',6)
    cap(0,1.55,'How can a *road*','kill a salmon',62)
    cap(1.55,3.38,'that *never*','touches it?',66)
    cap(3.43,5.55,'In Seattle,','the clue was *rain.*',61)
    cap(5.58,6.97,'Scientists','collected water',60)
    cap(6.97,8.48,'draining off','a *highway.*',61,289)
    cap(8.48,9.50,'And they tested it',n=55,y=282)
    cap(9.5,11.22,'on adult','*coho salmon.*')
    cap(11.25,12.58,'Watch what happens',n=53)
    cap(12.58,13.91,'to the way','this fish *swims.*',60)
    cap(13.91,15.40,'Across *five trials,*',n=58)
    cap(15.40,16.75,'twenty salmon','were exposed',60)
    cap(16.75,18.16,'to *untreated* runoff.',n=54)
    cap(18.20,19.86,'*Not one* survived.',n=59)
    cap(19.91,21.58,'Now, follow that','*same runoff*',60)
    cap(21.58,22.94,'down a','different path.',60)
    cap(22.94,24.70,'Through a layer','of *bark.*',61)
    cap(24.72,26.67,'Then *sand*','and compost.',61)
    cap(26.69,28.19,'Then *gravel.*',n=64)
    cap(28.21,29.52,'Twenty *other* salmon',n=52)
    cap(29.52,31.61,'were exposed to','the *filtered runoff.*',57)
    cap(31.67,34.21,'How many survived?',n=55)
    cap(34.36,36.98,'*All twenty.*',n=72)
    cap(37.32,39.36,'Sometimes,','protecting a *river*',59)
    cap(39.36,41.90,'starts *before* the','water gets there.',58)
    fish='m 0 2 b 7 6 9 10 14 9 b 24 6 29 3 35 4 l 32 0 b 39 1 43 2 47 5 b 59 5 66 8 71 13 l 68 14 71 15 b 63 21 51 21 46 21 l 39 25 40 21 b 32 20 24 16 15 14 b 9 14 5 20 0 22 b 3 14 4 11 0 2 m 61 10 l 61 13 64 13 64 10'
    for a,release,b,kind in [(15.75,18.23,20,'UNTREATED RUNOFF'),(32,34.38,37,'FILTERED RUNOFF')]:
        label(a,b,kind,263,343,34,'FDFFFF',5)
        label(a,b,'SURVIVED THE TEST',315,343,24,'DAE8E3',5)
        for i in range(20):
            j,k=divmod(i,4)
            x=138+k*112
            y=371+62*j
            event(a+.049*j+.012*k,release,'Source',fish,fr'\p1\an7\move({x-14},{y},{x},{y},0,185)\fad(115,40)\bord0\shad0\c&HE4EBE8&')
            ink=r'\bord1.7\3a&H18&\3c&H8F938B&\1a&HFF&' if a<20 else r'\bord0\1c&H48FFCF&'
            event(release,b,'Source',fish,fr'\p1\an7\pos({x},{y})\shad0\fad(65,90)'+ink)
        label(a,b,'5 TRIALS    ×    4 SALMON',685,342,22,'DEE4E1',5)
        s='0' if a<20 else '20'
        event(a,release,'Line','?  /  20',r'\pos(342,788)\fs99\fad(145,50)')
        event(release,b,'Line',lime+s+white+'  /  20',r'\pos(342,788)\fs99\fscx84\fscy84\t(0,145,\fscx100\fscy100)\fad(65,80)')
    Path('screen.ass').write_text(''.join(out))
if __name__=='__main__':captions()
