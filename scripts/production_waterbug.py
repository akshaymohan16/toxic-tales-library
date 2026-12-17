"""Original source-specific water bug feeding assay illustrations; no measured paths."""
import copy
import math
import types
from PIL import Image, ImageDraw, ImageOps
import production_motion as motion
import production_nature as nature
from production_octopus import Visuals as PreviousVisuals
from motion_spec import motion_spec_sha256, validate_motion_spec as validate_base_spec

Voice=motion.Voice
VERSION=motion.VERSION
DECLARED_RENDERER=motion.DECLARED_RENDERER
FAMILY='waterbug-clothianidin-2017'
DOI='10.1371/journal.pone.0174171'
SCENES=frozenset(('wb_prey','wb_tubs','wb_dose','wb_count','wb_result','wb_mechanism','wb_lethal','wb_formulation'))
ICE='#a1d9e1'
GOLD='#ffd48b'
DARK='#183845'
WATER='#1b5360'
LINE='#5f8c94'
SHELL='#ae8b63'
BODY='#8d795f'

def validate_motion_spec(episode):
    if episode.get('id')!='TT-019' or episode.get('doi')!=DOI or episode.get('production',{}).get('scene_family')!=FAMILY:
        raise ValueError('Water bug illustrations restricted to focal study')
    normalized=copy.deepcopy(episode)
    matched=set()
    for segment in normalized['production']['segments']:
        for shot in segment['shots']:
            if shot['kind'] in SCENES:
                if shot.get('motion'):
                    raise ValueError('No fabricated movement measurement')
                matched.add(shot['kind'])
                shot['kind']='nature'
    if matched!=SCENES:
        raise ValueError('Missing source-specific water bug scene')
    receipt=validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode),scene_family=FAMILY,scene_doi=DOI,animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self,episode,output,preview=False,*,timeline=None,artifact_root=None):
        namespace=dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec']=validate_motion_spec
        init=types.FunctionType(motion.Visuals.__init__.__code__,namespace,'init_waterbug_visuals',motion.Visuals.__init__.__defaults__,motion.Visuals.__init__.__closure__)
        init(self,episode,output,preview,timeline=timeline,artifact_root=artifact_root)
        self._contained=ImageOps.contain(self.photos['waterbug_reference'],(950,740),Image.Resampling.LANCZOS)
    def gradient_photo(self,key,t=0,focus=None):
        if key!='waterbug_reference':
            return motion.Visuals.gradient_photo(self,key,t,focus)
        im=self.background.copy()
        p=self._contained
        drift=int(6*(motion.ease(max(0,min(1,t/7)))-.5))
        im.paste(p,((1080-p.width)//2+drift,550+(760-p.height)//2))
        self.type.text(im,'SPECIES REFERENCE - NOT STUDY FOOTAGE',540,1360,28,nature.MUTED,anchor='mm')
        return im
    def cover(self):
        plan=self.ep['production']
        im=self.gradient_photo(plan['cover_asset'],0,plan.get('cover_focus'))
        self.brand(im)
        self.type.text(im,plan['cover_kicker'].upper(),82,270,27,nature.ICE,weight=750)
        self.type.block(im,plan['cover_title'],74,335,88,nature.PAPER,width=920,face='display',weight=600,leading=1.02,max_lines=1)
        self.type.block(im,plan['cover_subtitle'],82,1480,49,nature.PAPER,width=880,weight=600,max_lines=2)
        return im
    def _label(self,im,words,x,y,size=36,color=None):
        self.type.text(im,words,x,y,size,color or nature.PAPER,anchor='mm')
    @staticmethod
    def _bug(d,x,y,s=1,t=0):
        # Original top-view hemipteran icon; six legs, oval body and head.
        for sign in (-1,1):
            for j in range(3):
                yy=y+(-45+45*j)*s
                tipx=x+sign*(100+5*math.sin(t*2+j))*s
                tipy=yy+(-40 if j==0 else 35)*s
                d.line([(x+sign*24*s,yy),(x+sign*65*s,yy-18*s),(tipx,tipy)],fill=GOLD,width=max(2,int(5*s)),joint='curve')
        d.ellipse((x-47*s,y-65*s,x+47*s,y+83*s),fill=BODY,outline=ICE,width=max(2,int(4*s)))
        d.ellipse((x-28*s,y-91*s,x+28*s,y-46*s),fill=DARK,outline=GOLD,width=max(2,int(3*s)))
        d.line((x,y-50*s,x,y+70*s),fill=DARK,width=max(2,int(3*s)))
        d.line((x-40*s,y-20*s,x+34*s,y+57*s),fill=DARK,width=max(2,int(3*s)))
        d.line((x+40*s,y-20*s,x-34*s,y+57*s),fill=DARK,width=max(2,int(3*s)))
    @staticmethod
    def _prey(d,x,y,s=1):
        # Stylized snail shell, not a measured size or observed animal trajectory.
        d.ellipse((x-27*s,y+5*s,x+32*s,y+20*s),fill=SHELL)
        d.ellipse((x-22*s,y-24*s,x+20*s,y+18*s),fill=SHELL,outline=GOLD,width=max(2,int(2*s)))
        points=[]
        for i in range(45):
            a=i/44*math.tau*1.6
            r=(2+15*i/44)*s
            points.append((x+r*math.cos(a),y+r*math.sin(a)))
        d.line(points,fill=DARK,width=max(1,int(2*s)))
    def _tub(self,d,box,outline=ICE):
        d.rounded_rectangle(box,radius=18,fill=WATER,outline=outline,width=4)
    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES:
            return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy()
        d=ImageDraw.Draw(im)
        q=motion.ease(max(0,min(1,t/2.5)))
        if kind=='wb_prey':
            self._tub(d,(135,690,945,1220))
            self._bug(d,345,920,1.15,t)
            for i in range(10):
                self._prey(d,655+(i%2)*140,760+(i//2)*78,.9)
            self._label(im,'1 WATER BUG',330,1160,37,GOLD)
            self._label(im,'10 SNAILS',745,1160,37,ICE)
            self._note(im,'SCHEMATIC OF INITIAL TUB CONTENTS')
        elif kind=='wb_tubs':
            for row,lab in enumerate(('CONTROL','0.01 PPM','0.05 PPM','0.1 PPM')):
                y=700+row*145
                self._label(im,lab,235,y+35,31,ICE if row==0 else GOLD)
                for col in range(6):
                    x=425+col*88
                    self._tub(d,(x,y,x+67,y+70),GOLD if row==3 and q>.6 else ICE)
            self._label(im,'6 TUBS PER TREATMENT',540,1235,42,GOLD)
            self._note(im,'EACH SYMBOL IS ONE EXPERIMENTAL UNIT')
        elif kind=='wb_dose':
            for i,(label,value) in enumerate((('CONTROL','0'),('LOW','0.01'),('MID','0.05'),('HIGH','0.1'))):
                x=300+(i%2)*480
                y=800+(i//2)*260
                d.rounded_rectangle((x-207,y-116,x+207,y+116),radius=24,fill=DARK,outline=ICE if i==0 else GOLD,width=4)
                self._label(im,label,x,y-64,35,ICE)
                self._label(im,value+' PPM',x,y+18,57,GOLD if i else ICE)
            self._label(im,'CLOTHIANIDIN',540,1255,40,ICE)
            self._note(im,'NOMINAL TREATMENTS - NOT MEASURED TUB DOSES')
        elif kind=='wb_count':
            for j in range(4):
                x=200+j*226
                d.rounded_rectangle((x-82,715,x+82,870),radius=16,fill=DARK,outline=GOLD if q>(j+1)/5 else ICE,width=4)
                self._label(im,'DAY',x,753,28,ICE)
                self._label(im,str(j+1),x,815,59,GOLD)
            self._tub(d,(190,960,590,1210))
            self._bug(d,315,1080,.65,t)
            self._prey(d,478,1080,1.1)
            self._arrow(d,620,1085,710,1085,ICE,5)
            d.rounded_rectangle((743,975,927,1200),radius=18,fill=DARK,outline=ICE,width=4)
            self._label(im,'TOTAL',835,1040,32,GOLD)
            self._label(im,'EATEN',835,1092,32,ICE)
            self._label(im,'?',835,1155,60,GOLD)
            self._note(im,'TOTAL PREY CONSUMPTION - NOT DAILY COUNTS')
        elif kind=='wb_result':
            d.rounded_rectangle((135,685,945,1190),radius=32,fill=DARK,outline=GOLD,width=5)
            self._label(im,'0.1 PPM NOMINAL',540,750,44,ICE)
            self._label(im,'62%',540,905,150,GOLD)
            self._label(im,'FEWER SNAILS EATEN',540,1040,47,ICE)
            self._label(im,'RELATIVE TO CONTROL',540,1123,39,ICE)
            self._note(im,'FOUR-DAY TUB TOTAL - NOT MORTALITY')
        elif kind=='wb_mechanism':
            self._tub(d,(140,725,515,1150))
            self._bug(d,270,900,.8,t)
            self._prey(d,420,1025,1.2)
            self._arrow(d,545,930,650,930,LINE,6)
            d.rounded_rectangle((683,750,935,1120),radius=24,fill=DARK,outline=ICE,width=4)
            self._label(im,'WHY?',809,823,51,GOLD)
            self._label(im,'SURVIVAL?',809,940,31,ICE)
            self._label(im,'BEHAVIOR?',809,1000,31,ICE)
            self._label(im,'OTHER?',809,1060,31,ICE)
            self._label(im,'TOTAL CONSUMPTION',330,1210,32,ICE)
            self._note(im,'MECHANISM NOT RESOLVED BY THE ENDPOINT')
        elif kind=='wb_lethal':
            for x,head,value,sub,col in ((300,'48-HOUR TEST','0.079 PPM','LC50 ESTIMATE',ICE),(780,'FOUR-DAY TEST','0.1 PPM','HIGHEST NOMINAL',GOLD)):
                d.rounded_rectangle((x-207,715,x+207,1125),radius=24,fill=DARK,outline=col,width=4)
                self._label(im,head,x,774,34,ICE)
                self._label(im,value,x,910,52,col)
                self._label(im,sub,x,1035,29,ICE)
            self._label(im,'DIFFERENT EXPERIMENTS',540,1220,41,GOLD)
            self._note(im,'NOT A MORTALITY MEASUREMENT IN FEEDING TUBS')
        elif kind=='wb_formulation':
            d.rounded_rectangle((170,715,445,1125),radius=24,fill=DARK,outline=GOLD,width=5)
            self._label(im,'COMMERCIAL',307,785,29,ICE)
            self._label(im,'PRODUCT',307,840,34,GOLD)
            for k in range(15):
                x=220+(k%5)*44
                y=940+(k//5)*43
                d.ellipse((x-9,y-9,x+9,y+9),fill=GOLD if k%3 else ICE)
            self._arrow(d,472,920,610,920,ICE,6)
            self._tub(d,(650,730,945,1110))
            self._label(im,'MIXTURE',797,790,34,ICE)
            for k in range(10):
                x=680+((k*41+q*43)%235)
                y=850+(k*29)%210
                d.ellipse((x-6,y-6,x+6,y+6),fill=GOLD if k%2 else ICE)
            self._label(im,'INGREDIENT EFFECTS NOT SEPARATED',540,1220,37,GOLD)
            self._note(im,'CONCEPTUAL MIXTURE - NO INGREDIENT PROPORTIONS')
        return im

def render(episode,voice,output,*,media_dir=None,qa_dir=None):
    validate_motion_spec(episode)
    namespace=dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals,validate_motion_spec=validate_motion_spec)
    pipeline=types.FunctionType(motion.render.__code__,namespace,'render_waterbug_motion',motion.render.__defaults__,motion.render.__closure__)
    result=pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions']='Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
