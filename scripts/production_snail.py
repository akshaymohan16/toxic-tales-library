"""Original conceptual great ramshorn snail odor/light illustrations; no measured paths."""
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
FAMILY='ramshorn-odor-light-2024'
DOI='10.1371/journal.pone.0313814'
SCENES=frozenset(('sn_cue','sn_order','sn_light','sn_measure','sn_wall','sn_speed','sn_direction','sn_nodirection','sn_scope'))
ICE='#a1d9e1'
GOLD='#ffd48b'
DARK='#183845'
WATER='#1b5360'
LINE='#5f8c94'
SHELL='#ae8b63'
BODY='#c3aa80'

def validate_motion_spec(episode):
    if episode.get('id')!='TT-018' or episode.get('doi')!=DOI or episode.get('production',{}).get('scene_family')!=FAMILY:
        raise ValueError('Ramshorn illustrations restricted to focal study')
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
        raise ValueError('Missing source-specific snail comparison scene')
    receipt=validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode),scene_family=FAMILY,scene_doi=DOI,animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self,episode,output,preview=False,*,timeline=None,artifact_root=None):
        namespace=dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec']=validate_motion_spec
        init=types.FunctionType(motion.Visuals.__init__.__code__,namespace,'init_snail_visuals',motion.Visuals.__init__.__defaults__,motion.Visuals.__init__.__closure__)
        init(self,episode,output,preview,timeline=timeline,artifact_root=artifact_root)
        self._contained=ImageOps.contain(self.photos['ramshorn_reference'],(950,740),Image.Resampling.LANCZOS)
    def gradient_photo(self,key,t=0,focus=None):
        if key!='ramshorn_reference':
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
    def _snail(d,x,y,s=1,t=0):
        # Stylized snail icon, not an observed trial or exact anatomical reconstruction.
        d.ellipse((x-61*s,y+13*s,x+91*s,y+49*s),fill=BODY,outline=ICE,width=max(2,int(3*s)))
        d.ellipse((x-58*s,y-65*s,x+54*s,y+47*s),fill=SHELL,outline=GOLD,width=max(2,int(4*s)))
        points=[]
        for i in range(80):
            a=i/79*math.tau*2.15
            r=(5+43*i/79)*s
            points.append((x-2*s+r*math.cos(a),y-9*s+r*math.sin(a)))
        d.line(points,fill=DARK,width=max(2,int(5*s)))
        d.ellipse((x+44*s,y-8*s,x+86*s,y+30*s),fill=BODY)
        for k in (-1,1):
            d.line((x+69*s,y+2*s,x+(105+4*math.sin(t*2))*s,y+(k*22-20)*s),fill=BODY,width=max(2,int(4*s)))
    def _arena(self,d,box,lit=True,band=False):
        x1,y1,x2,y2=box
        d.rounded_rectangle(box,radius=18,fill=WATER if lit else DARK,outline=ICE if lit else LINE,width=4)
        if band:
            d.rounded_rectangle((x1+21,y1+21,x2-21,y2-21),radius=10,outline=GOLD,width=5)
    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES:
            return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy()
        d=ImageDraw.Draw(im)
        q=motion.ease(max(0,min(1,t/2.5)))
        if kind=='sn_cue':
            for x,label,col in ((300,'CONTROL',ICE),(780,'FISH ODOR',GOLD)):
                d.rounded_rectangle((x-205,650,x+205,1135),radius=30,fill=DARK,outline=col,width=4)
                self._label(im,label,x,697,36,col)
                self._arena(d,(x-165,790,x+165,1060))
                self._snail(d,x-10,940,.85,t)
                if x>500:
                    for k in range(8):
                        xx=x-115+((k*47+q*65)%230)
                        yy=825+(k*37)%175
                        d.ellipse((xx-5,yy-5,xx+5,yy+5),fill=GOLD)
            self._label(im,'SAME LETTUCE WATER',540,1210,38,ICE)
            self._note(im,'CONCEPTUAL CUE - NO LIVE PREDATOR')
        elif kind=='sn_order':
            self._label(im,'36 INDIVIDUAL SNAILS',540,625,52,GOLD)
            for i,(a,b,c1,c2) in enumerate((('CONTROL','FISH ODOR',ICE,GOLD),('FISH ODOR','CONTROL',GOLD,ICE))):
                y=815+i*240
                self._snail(d,155,y,.58,t)
                for x,label,col in ((410,a,c1),(810,b,c2)):
                    d.rounded_rectangle((x-145,y-65,x+145,y+65),radius=24,fill=DARK,outline=col,width=4)
                    self._label(im,label,x,y,32,col)
                self._arrow(d,566,y,646,y,ICE,5)
            self._label(im,'BOTH ORDERS USED',540,1220,37,ICE)
            self._note(im,'SAME SNAIL IN BOTH TRIALS')
        elif kind=='sn_light':
            lit=(int(t/1.8)%2==0)
            d.rounded_rectangle((474,570,606,637),radius=12,fill=GOLD if lit else DARK,outline=ICE,width=4)
            if lit:
                for x in (480,540,600):
                    d.line((540,640,x,730),fill=GOLD,width=3)
            self._label(im,'LIGHT' if lit else 'DARK',540,675,32,GOLD if lit else ICE)
            self._arena(d,(300,760,780,1240),lit)
            self._snail(d,540,985,1.05,t)
            d.rounded_rectangle((820,885,930,955),radius=12,fill=DARK,outline=ICE,width=3)
            d.ellipse((855,900,896,941),outline=ICE,width=4)
            d.line((820,920,650,990),fill=LINE,width=3)
            self._label(im,'15 MIN PER LIGHT PERIOD',540,1280,32,ICE)
            self._note(im,'SCHEMATIC - LIGHT SWITCH TIMING NOT TO SCALE')
        elif kind=='sn_measure':
            self._arena(d,(100,705,600,1205),True,True)
            self._snail(d,182,960,.60,t)
            self._arrow(d,160,770,123,770,GOLD,4)
            self._label(im,'WITHIN 0.8 CM',350,1240,34,GOLD)
            d.rounded_rectangle((655,755,970,1165),radius=24,fill=DARK,outline=ICE,width=3)
            self._snail(d,800,875,.70,t)
            self._arrow(d,712,1000,910,1000,ICE,6)
            self._label(im,'MOVEMENT',812,1075,31,ICE)
            self._label(im,'SPEED',812,1120,35,ICE)
            self._note(im,'ILLUSTRATIVE ZONE AND SPEED - NOT MEASURED PATH')
        elif kind=='sn_wall':
            for x,label,col in ((300,'CONTROL',ICE),(780,'FISH ODOR',GOLD)):
                self._label(im,label,x,680,38,col)
                self._arena(d,(x-205,745,x+205,1155),True,x>500)
                self._snail(d,x,940,.8,t)
                if x>500:
                    shade=GOLD if q>.3 else ICE
                    d.rounded_rectangle((x-184,766,x+184,1134),radius=12,outline=shade,width=7)
            self._label(im,'MORE TIME NEAR WALL',540,1225,47,GOLD)
            self._note(im,'QUALITATIVE LIGHT x ODOR RESULT - NO DURATION SHOWN')
        elif kind=='sn_speed':
            for x,label,col in ((300,'DARK',ICE),(780,'LIGHT',GOLD)):
                d.rounded_rectangle((x-205,675,x+205,1030),radius=24,fill=DARK,outline=col,width=4)
                self._label(im,label,x,730,40,col)
                self._snail(d,x,860,.90,t)
                self._arrow(d,x-85,955,x+85,955,col,6)
            self._label(im,'LIGHT: FASTER',540,1110,49,GOLD)
            self._label(im,'ODOR: NO CLEAR CHANGE',540,1220,40,ICE)
            self._note(im,'QUALITATIVE RESULT - NO SPEED SCALE')
        elif kind in ('sn_direction','sn_nodirection'):
            d.ellipse((210,670,810,1270),fill=WATER,outline=ICE,width=4)
            d.ellipse((250,710,770,1230),outline=LINE,width=4)
            self._snail(d,510,970,.95,t)
            d.rounded_rectangle((855,885,930,1055),radius=14,fill=GOLD,outline=ICE,width=4)
            for y in (910,970,1030):
                d.line((850,y,780,y),fill=GOLD,width=4)
            self._label(im,'SIDE LAMP',892,1100,27,GOLD)
            if kind=='sn_direction':
                self._arrow(d,620,970,745,970,ICE,5)
                self._arrow(d,410,970,280,970,ICE,5)
                self._label(im,'7 CM EXIT RADIUS',510,700,34,ICE)
            else:
                self._label(im,'NO CLEAR BIAS',510,800,45,GOLD)
                self._label(im,'TOWARD OR AWAY',510,1160,37,ICE)
            self._note(im,'SCHEMATIC - NOT RECORDED TRACKS')
        elif kind=='sn_scope':
            self._arena(d,(160,710,600,1150),True,True)
            self._snail(d,250,925,.95,t)
            self._arrow(d,620,930,725,930,LINE,6)
            self._label(im,'?',850,910,132,GOLD)
            self._label(im,'DEFENSE?',850,1030,36,ICE)
            self._label(im,'WALL PROXIMITY',380,1200,36,GOLD)
            self._note(im,'POSSIBLE FUNCTION - SURVIVAL NOT MEASURED')
        return im

def render(episode,voice,output,*,media_dir=None,qa_dir=None):
    validate_motion_spec(episode)
    namespace=dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals,validate_motion_spec=validate_motion_spec)
    pipeline=types.FunctionType(motion.render.__code__,namespace,'render_snail_motion',motion.render.__defaults__,motion.render.__closure__)
    result=pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions']='Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
