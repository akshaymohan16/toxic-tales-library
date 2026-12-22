"""Original source-specific forest toad / ant seed removal illustrations."""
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
FAMILY='toad-ant-seeds-2023'
DOI='10.1098/rsos.230530'
SCENES=frozenset(('at_carry','at_pair','at_seeds','at_reps','at_watch','at_result','at_visits','at_limit','at_fate'))
ICE='#a1d9e1'
GOLD='#ffd48b'
DARK='#183845'
SOIL='#284b42'
SEED='#e7be75'
ANT='#db9770'
TOAD='#9daf72'

def validate_motion_spec(episode):
    if episode.get('id')!='TT-021' or episode.get('doi')!=DOI or episode.get('production',{}).get('scene_family')!=FAMILY:
        raise ValueError('Ant seed illustrations restricted to focal study')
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
        raise ValueError('Missing source-specific ant scene')
    receipt=validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode),scene_family=FAMILY,scene_doi=DOI,animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self,episode,output,preview=False,*,timeline=None,artifact_root=None):
        namespace=dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec']=validate_motion_spec
        init=types.FunctionType(motion.Visuals.__init__.__code__,namespace,'init_ant_visuals',motion.Visuals.__init__.__defaults__,motion.Visuals.__init__.__closure__)
        init(self,episode,output,preview,timeline=timeline,artifact_root=artifact_root)
        self._contained=ImageOps.contain(self.photos['toad_reference'],(950,740),Image.Resampling.LANCZOS)
    def gradient_photo(self,key,t=0,focus=None):
        if key!='toad_reference':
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
        self.type.block(im,plan['cover_title'],74,335,76,nature.PAPER,width=920,face='display',weight=600,leading=1.02,max_lines=1)
        self.type.block(im,plan['cover_subtitle'],82,1480,49,nature.PAPER,width=880,weight=600,max_lines=2)
        return im
    def _label(self,im,words,x,y,size=36,color=None):
        self.type.text(im,words,x,y,size,color or nature.PAPER,anchor='mm')
    @staticmethod
    def _seed(d,x,y,s=1):
        d.ellipse((x-19*s,y-12*s,x+19*s,y+12*s),fill=SEED,outline=GOLD,width=max(2,int(3*s)))
        d.line((x-8*s,y+5*s,x+8*s,y-5*s),fill='#b38d4f',width=max(1,int(2*s)))
    @staticmethod
    def _ant(d,x,y,s=1,t=0,carry=False):
        # Original schematic, three body regions, six legs, two antennae.
        for j in range(3):
            u=x+(-20+20*j)*s
            for sign in (-1,1):
                wave=math.sin(t*7+j*2+sign)*8*s
                d.line((u,y,u-18*s,y+sign*37*s,u+8*s+wave,y+sign*59*s),fill=ANT,width=max(2,int(6*s)),joint='curve')
        for u,rx,ry in ((-48,32,22),(-4,20,16),(34,21,19)):
            d.ellipse((x+(u-rx)*s,y-ry*s,x+(u+rx)*s,y+ry*s),fill=ANT,outline=GOLD,width=max(2,int(3*s)))
        for sign in (-1,1):
            d.line((x+44*s,y+sign*8*s,x+66*s,y+sign*24*s,x+83*s,y+sign*12*s),fill=GOLD,width=max(2,int(4*s)))
        if carry:
            Visuals._seed(d,x+81*s,y,1.0*s)
    @staticmethod
    def _toad(d,x,y,s=1):
        # Simplified predator silhouette, not a measured outline.
        for sign in (-1,1):
            d.ellipse((x-65*s,y+sign*40*s-29*s,x+26*s,y+sign*40*s+29*s),fill='#6f815b',outline=ICE,width=max(2,int(3*s)))
            d.line((x+30*s,y+sign*28*s,x+56*s,y+sign*56*s,x+89*s,y+sign*58*s),fill=TOAD,width=max(4,int(14*s)))
        d.ellipse((x-71*s,y-45*s,x+50*s,y+45*s),fill=TOAD,outline=ICE,width=max(2,int(3*s)))
        d.ellipse((x+22*s,y-34*s,x+82*s,y+34*s),fill=TOAD,outline=ICE,width=max(2,int(3*s)))
        for sign in (-1,1):
            d.ellipse((x+57*s,y+sign*23*s-6*s,x+69*s,y+sign*23*s+6*s),fill='#162a25')
    def _dish(self,d,x,y,s=1):
        d.ellipse((x-115*s,y-65*s,x+115*s,y+65*s),fill='#49675a',outline=ICE,width=max(2,int(4*s)))
        for j in range(2):
            for k in range(5):
                self._seed(d,x+(-80+40*k)*s,y+(-22+44*j)*s,.58*s)
    def _cage(self,d,x,y,toad,s=1):
        d.rounded_rectangle((x-202*s,y-185*s,x+202*s,y+185*s),radius=22,fill=SOIL,outline=ICE,width=4)
        for k in range(1,8):
            xx=x-202*s+k*50*s
            d.line((xx,y-182*s,xx,y-160*s),fill=ICE,width=3)
            d.line((xx,y+160*s,xx,y+182*s),fill=ICE,width=3)
        d.ellipse((x-155*s,y-120*s,x-63*s,y-66*s),fill='#a18a51',outline=GOLD,width=2)
        if toad:
            self._toad(d,x+65*s,y-90*s,.70*s)
        self._dish(d,x,y+65*s,.96*s)
    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES:
            return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy()
        d=ImageDraw.Draw(im)
        q=motion.ease(max(0,min(1,p)))
        if kind=='at_carry':
            d.rounded_rectangle((100,790,980,1180),radius=35,fill=SOIL)
            self._ant(d,300+320*q,975,1.8,t,True)
            self._toad(d,785,740,.95)
            self._label(im,'ANT CARRIES SEED',540,1230,39,GOLD)
            self._label(im,'TOAD EATS ANTS',750,640,34,ICE)
            self._note(im,'CONCEPTUAL RELATIONSHIPS - NOT OBSERVED FOOTAGE')
        elif kind=='at_pair':
            self._cage(d,280,945,False)
            self._cage(d,800,945,True)
            self._label(im,'NO TOAD',280,700,42,ICE)
            self._label(im,'WITH TOAD',800,700,42,GOLD)
            self._label(im,'SAME SEEDS AND LEAF',540,1210,38,ICE)
            self._note(im,'SIMPLIFIED PAIRED CAGES - NOT TO SCALE')
        elif kind=='at_seeds':
            for xx in (280,800):
                self._dish(d,xx,920,1.45)
                self._label(im,'10 SEEDS',xx,1060,36,GOLD)
            self._ant(d,220+90*q,1200,.65,t)
            self._ant(d,740+90*q,1200,.65,t)
            self._note(im,'TEN IN EACH CAGE - ILLUSTRATIVE SEED ARRANGEMENT')
        elif kind=='at_reps':
            self._cage(d,300,930,False,.72)
            self._cage(d,780,930,True,.72)
            self._label(im,'34 PAIRED REPLICATES',540,710,51,GOLD)
            d.line((300,1075,540,1190,780,1075),fill=ICE,width=5)
            d.ellipse((490,1140,590,1240),fill=SOIL,outline=ICE,width=4)
            self._label(im,'ONE NEARBY NEST PER PAIR',540,1290,34,ICE)
            self._note(im,'REPLICATE UNIT IS THE CAGE PAIR')
        elif kind=='at_watch':
            self._dish(d,350,960,1.15)
            self._ant(d,430+210*q,1100,.95,t,True)
            d.ellipse((685,730,945,990),outline=ICE,width=6)
            d.line((815,860,815,780),fill=GOLD,width=6)
            d.line((815,860,875,890),fill=GOLD,width=6)
            self._label(im,'2 HOURS',815,1050,43,GOLD)
            self._note(im,'CHECKED EVERY FIVE MINUTES - NOT A TIME SERIES')
        elif kind=='at_result':
            # Both horizontal bars use identical zero and 100% endpoints.
            for yy,percent,label,color in ((825,25,'WITH TOAD',GOLD),(1080,32,'NO TOAD',ICE)):
                self._label(im,label,540,yy-70,39,color)
                d.rounded_rectangle((130,yy,950,yy+80),radius=16,fill=DARK,outline=ICE,width=3)
                d.rounded_rectangle((130,yy,130+820*percent/100,yy+80),radius=16,fill=color)
                self._label(im,str(percent)+'%',790,yy+40,48,nature.PAPER)
            self._label(im,'0%',130,1240,30,ICE)
            self._label(im,'100%',950,1240,30,ICE)
            self._note(im,'REPORTED REMOVAL - SAME SCALE, NOT RAW SEED COUNTS')
        elif kind=='at_visits':
            self._cage(d,280,960,False,.85)
            self._cage(d,800,960,True,.85)
            self._label(im,'CONTROL',280,735,42,ICE)
            self._label(im,'WITH TOAD',800,735,42,GOLD)
            self._label(im,'LOWER VISIT COUNTS WITH TOAD',540,1230,37,GOLD)
            self._note(im,'QUALITATIVE COMPARISON - NO INVENTED COUNTS')
        elif kind=='at_limit':
            self._toad(d,260,980,1.6)
            self._ant(d,820,980,1.6,t)
            self._label(im,'?',540,870,116,GOLD)
            self._label(im,'CAUSE UNCERTAIN',540,1190,48,ICE)
            self._note(im,'NO PREDATION WITNESSED - NOT RULED OUT')
        elif kind=='at_fate':
            self._seed(d,225,1010,2.4)
            for x in range(340,690,45):
                d.ellipse((x,1005,x+12,1017),fill=GOLD)
            self._label(im,'?',530,850,112,GOLD)
            d.line((830,1100,830,900),fill=ICE,width=9)
            d.ellipse((745,870,830,945),fill='#86ba87')
            d.ellipse((830,845,925,925),fill='#86ba87')
            self._label(im,'SEED REMOVAL',225,1200,33,ICE)
            self._label(im,'PLANT FATE?',830,1200,33,GOLD)
            self._note(im,'POSSIBLE DOWNSTREAM EFFECT - NOT MEASURED')
        return im

def render(episode,voice,output,*,media_dir=None,qa_dir=None):
    validate_motion_spec(episode)
    namespace=dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals,validate_motion_spec=validate_motion_spec)
    pipeline=types.FunctionType(motion.render.__code__,namespace,'render_ant_motion',motion.render.__defaults__,motion.render.__closure__)
    result=pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions']='Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
