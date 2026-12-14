"""Original conceptual fish-noise response illustrations for Voellmy et al. 2014."""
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
FAMILY='fish-noise-antipredator-2014'
DOI='10.1371/journal.pone.0102946'
SCENES=frozenset(('no_playback','no_order','no_gull','no_sample','no_endpoint','no_stickleback','no_minnow','no_mechanism','no_scope','no_pair'))
ICE='#9bd8e1'
GOLD='#ffd48b'
DARK='#183845'
WATER='#1d5966'
LINE='#5f8c94'
SILVER='#c2d6c9'

def validate_motion_spec(episode):
    if episode.get('id')!='TT-017' or episode.get('doi')!=DOI or episode.get('production',{}).get('scene_family')!=FAMILY:
        raise ValueError('Noise response illustrations restricted to focal study')
    normalized=copy.deepcopy(episode)
    matched=set()
    for segment in normalized['production']['segments']:
        for shot in segment['shots']:
            if shot['kind'] in SCENES:
                if shot.get('motion'):
                    raise ValueError('No fabricated response-time measurement or trajectory')
                matched.add(shot['kind'])
                shot['kind']='nature'
    if matched!=SCENES:
        raise ValueError('Missing source-specific noise comparison scene')
    receipt=validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode),scene_family=FAMILY,scene_doi=DOI,animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self,episode,output,preview=False,*,timeline=None,artifact_root=None):
        namespace=dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec']=validate_motion_spec
        init=types.FunctionType(motion.Visuals.__init__.__code__,namespace,'init_noise_visuals',motion.Visuals.__init__.__defaults__,motion.Visuals.__init__.__closure__)
        init(self,episode,output,preview,timeline=timeline,artifact_root=artifact_root)
        self._contained={}

    def _photo(self,im,key,box,t=0):
        if key not in self.photos:
            raise ValueError('Missing exact species reference '+key)
        left,top,right,bottom=box
        size=(right-left-18,bottom-top-8)
        cached=(key,size)
        if cached not in self._contained:
            self._contained[cached]=ImageOps.contain(self.photos[key],size,Image.Resampling.LANCZOS)
        photo=self._contained[cached]
        drift=int(6*(motion.ease(max(0,min(1,t/7)))-.5))
        im.paste(photo,(left+(right-left-photo.width)//2+drift,top+(bottom-top-photo.height)//2))

    def gradient_photo(self,key,t=0,focus=None):
        if key not in ('stickleback_reference','minnow_reference'):
            return motion.Visuals.gradient_photo(self,key,t,focus)
        im=self.background.copy()
        self._photo(im,key,(52,540,1028,1320),t)
        self.type.text(im,'SPECIES REFERENCE - NOT STUDY FOOTAGE',540,1365,28,nature.MUTED,anchor='mm')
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
    def _fish(d,x,y,scale=1,t=0):
        # A generic schematic symbol, not a reconstruction of fish anatomy or recorded motion.
        w=78*scale; h=25*scale
        flutter=8*math.sin(5*t)*scale
        d.polygon([(x-w*.77,y),(x-w*1.35,y-h*.85+flutter),(x-w*1.35,y+h*.85+flutter)],fill=LINE,outline=ICE)
        d.ellipse((x-w,y-h,x+w,y+h),fill=SILVER,outline=ICE,width=max(2,int(3*scale)))
        d.ellipse((x+w*.57-4*scale,y-7*scale,x+w*.57+4*scale,y+1*scale),fill=DARK)

    @staticmethod
    def _speaker(d,x,y):
        d.rounded_rectangle((x-47,y-28,x+47,y+28),radius=10,fill=DARK,outline=ICE,width=4)
        d.ellipse((x-16,y-16,x+16,y+16),outline=GOLD,width=5)

    @staticmethod
    def _gull(d,x,y):
        d.polygon([(x,y+18),(x-120,y-23),(x-180,y+8),(x-78,y-2),(x,y+48),(x+78,y-2),(x+180,y+8),(x+120,y-23)],fill=SILVER,outline=ICE)
        d.ellipse((x-15,y-13,x+15,y+25),fill=nature.PAPER)

    def _tank(self,d,x1=112,y1=795,x2=968,y2=1230):
        d.rounded_rectangle((x1,y1,x2,y2),radius=28,fill=WATER,outline=ICE,width=4)
        d.line((x1+8,y1+30,x2-8,y1+30),fill=ICE,width=3)

    def _note_at(self,im,words):
        self._note(im,words)

    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES:
            return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy()
        d=ImageDraw.Draw(im)
        q=motion.ease(max(0,min(1,t/2.5)))
        if kind=='no_pair':
            self._photo(im,'stickleback_reference',(78,505,1002,840),t)
            self._label(im,'THREE-SPINED STICKLEBACK',540,875,33,ICE)
            self._photo(im,'minnow_reference',(78,915,1002,1250),t)
            self._label(im,'EUROPEAN MINNOW',540,1282,33,ICE)
            self._note_at(im,'SPECIES REFERENCES - NOT STUDY FOOTAGE')
        elif kind=='no_playback':
            for x,label,col in ((310,'AMBIENT',ICE),(770,'ADDED SHIP NOISE',GOLD)):
                d.rounded_rectangle((x-210,585,x+210,735),radius=24,fill=DARK,outline=col,width=3)
                self._label(im,label,x,627,32,col)
                if x>500:
                    d.polygon([(x-65,674),(x+65,674),(x+42,695),(x-44,695)],fill=GOLD)
                    d.rectangle((x-16,650,x+24,674),fill=GOLD)
                else:
                    d.line((x-65,684,x+65,684),fill=ICE,width=5)
                self._arrow(d,x,737,540,796,col,5)
            self._tank(d,110,810,970,1240)
            self._speaker(d,540,1170)
            for k in range(3):
                rad=55+40*k+15*math.sin(t*2-k)
                d.arc((540-rad,1160-rad,540+rad,1160+rad),195,345,fill=ICE,width=5)
            self._fish(d,540,945,1.35,t)
            self._label(im,'UNDERWATER SPEAKER',540,1275,32,ICE)
            self._note_at(im,'SCHEMATIC - NO MEASURED SOUND FIELD')
        elif kind=='no_order':
            for i,(first,second,c1,c2) in enumerate((('AMBIENT','SHIP NOISE',ICE,GOLD),('SHIP NOISE','AMBIENT',GOLD,ICE))):
                y=785+i*255
                self._fish(d,160,y,0.70,t)
                for x,label,col in ((410,first,c1),(810,second,c2)):
                    d.rounded_rectangle((x-145,y-66,x+145,y+66),radius=24,fill=DARK,outline=col,width=4)
                    self._label(im,label,x,y,31,col)
                self._arrow(d,566,y,646,y,ICE,6)
            self._label(im,'BOTH ORDERS USED',540,1230,39,ICE)
            self._note_at(im,'SAME INDIVIDUAL IN EACH ROW - NOT A TIME SCALE')
        elif kind=='no_gull':
            self._tank(d,110,820,970,1240)
            # Movement above the water, not measured speed or an actual attack.
            x=305+470*q
            self._gull(d,x,735)
            d.line((220,680,850,680),fill=LINE,width=4)
            self._arrow(d,310,680,780,680,ICE,6)
            self._fish(d,540,1030,1.45,t)
            d.rounded_rectangle((794,925,900,995),radius=12,fill=DARK,outline=GOLD,width=3)
            d.ellipse((833,942,864,973),outline=GOLD,width=4)
            d.line((794,960,630,1030),fill=LINE,width=4)
            self._label(im,'MODEL ABOVE WATER',540,800,33,ICE)
            self._label(im,'FIRST STARTLE OR FREEZE',540,1190,35,nature.PAPER)
            self._note_at(im,'CONCEPTUAL APPARATUS - NOT EXPERIMENT FOOTAGE')
        elif kind=='no_sample':
            for x,number,name,col in ((300,'35','STICKLEBACKS',ICE),(780,'27','MINNOWS',GOLD)):
                d.rounded_rectangle((x-210,755,x+210,1200),radius=32,fill=DARK,outline=col,width=4)
                self._fish(d,x,865,1.12,t)
                self._label(im,number,x,1020,116,col)
                self._label(im,name,x,1145,34,nature.PAPER)
            self._note_at(im,'FOCAL FISH - TWO TRIALS PER INDIVIDUAL')
        elif kind=='no_endpoint':
            self._fish(d,540,765,1.3,t)
            for x,label in ((300,'RESPONDED'),(780,'NO RESPONSE')):
                self._arrow(d,540,820,x,920,ICE,6)
                d.rounded_rectangle((x-210,925,x+210,1060),radius=24,fill=DARK,outline=ICE,width=4)
                self._label(im,label,x,992,35,nature.PAPER)
            self._label(im,'NO CLEAR NOISE EFFECT',540,1200,43,GOLD)
            self._note_at(im,'OCCURRENCE ONLY - NO PROPORTIONS SHOWN')
        elif kind in ('no_stickleback','no_minnow'):
            key='stickleback_reference' if kind=='no_stickleback' else 'minnow_reference'
            self._photo(im,key,(95,510,985,885),t)
            self._label(im,'SPECIES REFERENCE',540,914,29,nature.MUTED)
            # Treatment icons are categorical; there is no position, duration or axis for latency.
            for x,label,col in ((300,'AMBIENT',ICE),(780,'SHIP NOISE',GOLD)):
                d.rounded_rectangle((x-205,955,x+205,1070),radius=24,fill=DARK,outline=col,width=3)
                self._label(im,label,x,1010,38,col)
            if kind=='no_stickleback':
                self._arrow(d,780,1073,780,1118,GOLD,7)
                self._label(im,'EARLIER RESPONSE',540,1200,54,GOLD)
            else:
                self._label(im,'NO CLEAR CHANGE',540,1195,52,ICE)
            self._note_at(im,'QUALITATIVE RESULT - NO RESPONSE SECONDS SHOWN')
        elif kind=='no_mechanism':
            self._fish(d,540,805,1.65,t)
            self._label(im,'EARLIER RESPONSE',540,900,40,ICE)
            self._arrow(d,540,940,540,1012,LINE,6)
            self._label(im,'?',540,1100,132,GOLD)
            self._label(im,'GREATER ALERTNESS?',540,1210,43,nature.PAPER)
            self._note_at(im,'POSSIBLE EXPLANATION - NOT ESTABLISHED')
        elif kind=='no_scope':
            self._tank(d,105,805,480,1165)
            self._fish(d,292,985,0.83,t)
            self._gull(d,292,750)
            self._label(im,'TANK + MODEL',292,1215,33,ICE)
            d.line((540,730,540,1240),fill=LINE,width=4)
            for k in range(4):
                y=830+k*84
                pts=[(x,y+10*math.sin(x/47+t)) for x in range(620,975,8)]
                d.line(pts,fill=LINE,width=4)
            self._label(im,'?',790,975,110,GOLD)
            self._label(im,'OPEN WATER',790,1155,35,ICE)
            self._label(im,'NOT TESTED',790,1210,34,GOLD)
            self._note_at(im,'REAL PREDATION AND SURVIVAL NOT MEASURED')
        return im

def render(episode,voice,output,*,media_dir=None,qa_dir=None):
    validate_motion_spec(episode)
    namespace=dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals,validate_motion_spec=validate_motion_spec)
    pipeline=types.FunctionType(motion.render.__code__,namespace,'render_noise_motion',motion.render.__defaults__,motion.render.__closure__)
    result=pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions']='Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
