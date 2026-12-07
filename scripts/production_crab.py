"""Original conceptual hermit-crab illustrations for the focal 2023 study."""
import copy
import math
import types
from PIL import Image, ImageDraw, ImageOps
import production_motion as motion
import production_nature as nature
from production_octopus import Visuals as PreviousVisuals
from motion_spec import motion_spec_sha256, validate_motion_spec as validate_base_spec

Voice = motion.Voice
VERSION = motion.VERSION
DECLARED_RENDERER = motion.DECLARED_RENDERER
FAMILY = 'hermit-crab-plastic-2023'
DOI = '10.3390/ani13061055'
SCENES = frozenset(["cr_question","cr_exposure","cr_start","cr_choice","cr_control","cr_plastic","cr_neither","cr_scope","cr_limits"])
ICE='#98cfd4'
GOLD='#edba73'
FILL='#173747'
SHELL='#ae8a64'

def validate_motion_spec(episode):
    if episode.get('id')!='TT-015' or episode.get('doi')!=DOI or episode.get('production',{}).get('scene_family')!=FAMILY:
        raise ValueError('Hermit crab scenes restricted to focal study')
    normalized=copy.deepcopy(episode)
    matched=set()
    for segment in normalized['production']['segments']:
        for shot in segment['shots']:
            if shot['kind'] in SCENES:
                if shot.get('motion'):
                    raise ValueError('No measured trajectories in conceptual scenes')
                matched.add(shot['kind'])
                shot['kind']='nature'
    if matched!=SCENES:
        raise ValueError('Missing source-specific hermit crab scenes')
    receipt=validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode),scene_family=FAMILY,scene_doi=DOI,animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self,episode,output,preview=False,*,timeline=None,artifact_root=None):
        namespace=dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec']=validate_motion_spec
        init=types.FunctionType(motion.Visuals.__init__.__code__,namespace,'init_crab_visuals',motion.Visuals.__init__.__defaults__,motion.Visuals.__init__.__closure__)
        init(self,episode,output,preview,timeline=timeline,artifact_root=artifact_root)

    def gradient_photo(self,key,t=0,focus=None):
        if key!='crab_reference':
            return motion.Visuals.gradient_photo(self,key,t,focus)
        im=self.background.copy()
        photo=self.photos.get(key)
        if photo is None: raise ValueError('Missing pinned hermit crab reference')
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((55,745,1025,1300),radius=30,fill=FILL,outline=ICE,width=4)
        sized=ImageOps.contain(photo,(875,510),Image.Resampling.LANCZOS)
        drift=int(8*(motion.ease(max(0,min(1,t/7)))-.5))
        im.paste(sized,((nature.W-sized.width)//2+drift,760+(510-sized.height)//2))
        self.type.text(im,'SPECIES REFERENCE · NOT A TRIAL',540,1360,30,nature.MUTED,anchor='mm')
        return im

    @staticmethod
    def _shell(d,x,y,s=1):
        def pt(a,b): return (x+a*s,y+b*s)
        d.polygon([pt(-76,42),pt(-96,-12),pt(-65,-64),pt(-18,-92),pt(38,-70),pt(79,-24),pt(78,39),pt(25,65)],fill=SHELL,outline=GOLD)
        d.ellipse((x-55*s,y-65*s,x+47*s,y+40*s),outline='#634e3e',width=max(2,int(5*s)))
        d.arc((x-31*s,y-39*s,x+23*s,y+20*s),0,290,fill='#634e3e',width=max(2,int(4*s)))
        d.ellipse((x+30*s,y+14*s,x+78*s,y+55*s),fill='#49382c')

    @classmethod
    def _crab(cls,d,x,y,s=1,t=0):
        def pt(a,b): return (x+a*s,y+b*s)
        for k in range(3):
            off=5*math.sin(t*2+k)
            d.line([pt(15+k*18,25),pt(42+k*19,58+off),pt(27+k*20,80)],fill=GOLD,width=max(2,int(7*s)))
            d.line([pt(5+k*18,5),pt(44+k*18,-10-off),pt(61+k*18,2)],fill=GOLD,width=max(2,int(6*s)))
        cls._shell(d,x-40*s,y-25*s,s)
        d.ellipse((x+5*s,y-8*s,x+76*s,y+40*s),fill='#c67d51',outline=GOLD,width=max(1,int(3*s)))
        for dx,dy in [(46,-15),(67,-20)]:
            d.line([pt(dx,5),pt(dx+6,dy)],fill=GOLD,width=max(2,int(4*s)))
            d.ellipse((x+(dx+2)*s,y+(dy-4)*s,x+(dx+11)*s,y+(dy+5)*s),fill='#10252d')
        d.line([pt(58,25),pt(98,39)],fill=GOLD,width=max(2,int(8*s)))
        d.arc((x+83*s,y+23*s,x+125*s,y+62*s),25,300,fill=GOLD,width=max(2,int(8*s)))

    def _vial(self,d,x,y,preferred):
        d.rounded_rectangle((x-86,y-86,x+86,y+90),radius=20,outline=ICE,width=5,fill='#234653')
        self._shell(d,x,y+12,.72 if preferred else .46)
        d.line((x-70,y-65,x-70,y+65),fill='#b5dce1',width=3)

    def _counts(self,im,d,count,total,label,t):
        self.type.text(im,label,540,805,39,nature.PAPER,anchor='mm')
        self.type.text(im,f'{count} OF {total}',540,908,91,ICE if label=='CONTROL' else GOLD,anchor='mm')
        for k in range(total):
            x=300+(k%8)*68; y=1010+(k//8)*63
            color=(ICE if label=='CONTROL' else GOLD) if k<count else '#45616b'
            # Every response cell is present throughout. A single sweep calls
            # attention to the fixed preferred-vial subset, not a time series.
            emphasis=motion.ease(max(0,min(1,(t-.15-k*.035)/.65))) if k<count else 0
            border=int(2+4*emphasis)
            d.rounded_rectangle((x-20,y-20,x+20,y+20),radius=10,fill=color,outline=nature.PAPER if k<count else '#bdd5d8',width=border)
        self._note(im,'RESPONDERS · FIRST TOUCH OF PREFERRED VIAL')

    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES: return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy(); d=ImageDraw.Draw(im)
        if kind=='cr_question':
            self._crab(d,455,1030,1.8,t)
            for k in range(5):
                x=770+(k%2)*77; y=850+k*77+int(9*math.sin(t+k))
                d.ellipse((x-11,y-11,x+11,y+11),fill=ICE)
            self._note(im,'ILLUSTRATION · NOT AN EXPOSURE RECORDING')
        elif kind in ('cr_exposure','cr_limits'):
            for side,(lab,num) in enumerate([('CONTROL',24),('PLASTIC',27)]):
                x=85+side*480
                self.type.text(im,lab,x+205,790,34,nature.PAPER,anchor='mm')
                self.type.text(im,f'{num} CRABS',x+205,850,42,ICE if side==0 else GOLD,anchor='mm')
                for k in range(3):
                    a=x+k*135
                    d.rounded_rectangle((a,925,a+118,1165),radius=12,fill=FILL,outline=ICE,width=3)
                    d.line((a+5,960,a+113,960),fill=ICE,width=2)
                    self._crab(d,a+59,1080,.34,t)
                    if side:
                        for m in range(4):
                            z=a+20+25*m; y=967+int(3*math.sin(t+m))
                            d.ellipse((z-5,y-5,z+5,y+5),fill=GOLD)
                self.type.text(im,'3 TANKS',x+205,1210,34,nature.PAPER,anchor='mm')
            self._note(im,'SCHEMATIC TANKS · NOT INDIVIDUAL REPLICATES')
        elif kind=='cr_start':
            self._crab(d,500,980,2,t)
            self.type.text(im,'50% OF PREFERRED WEIGHT',540,1205,39,nature.PAPER,anchor='mm')
            self._note(im,'SHELL WEIGHT · DRAWING NOT TO SCALE')
        elif kind in ('cr_choice','cr_scope'):
            d.ellipse((250,745,830,1325),fill=FILL,outline=ICE,width=4)
            self._vial(d,365,905,True); self._vial(d,715,905,False)
            d.rounded_rectangle((300,1000,430,1020),radius=3,fill='#09151b',outline=ICE,width=2)
            d.rounded_rectangle((650,1000,780,1020),radius=3,fill='#e8dfd1',outline=ICE,width=2)
            self._crab(d,535,1190,.75,t)
            # Both equal guides remain visible; only the explanatory overlay
            # advances. No crab trajectory or measured timing is implied.
            title=(shot or {}).get('title','')
            equal='Equal distance' in title
            contact=kind=='cr_scope'
            q=motion.ease(max(0,min(1,t/1.5)))
            for x in (365,715):
                d.line((540,1145,x,1035),fill=GOLD,width=4)
                if equal:
                    end=(round(540+(x-540)*q),round(1145+(1035-1145)*q))
                    d.line((540,1145,*end),fill=nature.PAPER,width=12)
                elif contact:
                    # Outline the vial surface, rather than animating shell exchange.
                    inset=round(14*(1-q))
                    d.rounded_rectangle((x-96-inset,809-inset,x+96+inset,1005+inset),
                                        radius=23+inset,outline=ICE,width=8)
                else:
                    # Two successive emphasis outlines distinguish the two
                    # shell-weight options, without changing their size or label.
                    f=motion.ease(max(0,min(1,(t-(0 if x==365 else .7))/.65)))
                    if f>0:
                        d.rounded_rectangle((x-96,809,x+96,1005),radius=23,
                                            outline=ICE if x==365 else GOLD,width=max(2,round(10*f)))
            self.type.text(im,'100%',173,870,48,ICE,anchor='mm')
            self.type.text(im,'25%',907,870,48,GOLD,anchor='mm')
            self.type.text(im,'10 CM',540,1070,36,nature.PAPER,anchor='mm')
            if equal:
                self._note(im,'EQUAL DISTANCE GUIDES · SCHEMATIC')
            elif contact:
                self._note(im,'FIRST CONTACT · NOT SHELL EXCHANGE')
            else:
                self._note(im,'SHELL WEIGHT · SIDES COUNTERBALANCED · SCHEMATIC')
        elif kind=='cr_control':
            self._counts(im,d,16,24,'CONTROL',t)
        elif kind=='cr_plastic':
            self._counts(im,d,8,25,'PLASTIC EXPOSED',t)
        elif kind=='cr_neither':
            self.type.text(im,'27 EXPOSED',540,810,43,nature.PAPER,anchor='mm')
            self.type.text(im,'25 RESPONDED',540,940,65,ICE,anchor='mm')
            self.type.text(im,'2 TOUCHED NEITHER',540,1090,48,GOLD,anchor='mm')
            self._note(im,'15-MINUTE TEST · RESPONSE COUNTS')
        return im

def render(episode,voice,output,*,media_dir=None,qa_dir=None):
    validate_motion_spec(episode)
    namespace=dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals,validate_motion_spec=validate_motion_spec)
    pipeline=types.FunctionType(motion.render.__code__,namespace,'render_crab_motion',motion.render.__defaults__,motion.render.__closure__)
    result=pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions']='Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
