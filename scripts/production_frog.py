"""Original conceptual foot-flagging frog diagrams; not recorded trials."""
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
FAMILY = 'frog-foot-flag-2013'
DOI = '10.1371/journal.pone.0055367'
SCENES = frozenset({'frog_stream','frog_flag','frog_setup','frog_call','frog_model','frog_combo','frog_response','frog_indian','frog_alert','frog_scope'})
FILL = '#203d44'
GOLD = '#edba73'
ICE = '#98cfd4'

def validate_motion_spec(episode):
    if (episode.get('id') != 'TT-013' or episode.get('doi') != DOI or
            episode.get('production', {}).get('scene_family') != FAMILY):
        raise ValueError('Frog scenes restricted to focal 2013 experiment')
    normalized = copy.deepcopy(episode)
    matched = set()
    for segment in normalized['production']['segments']:
        for shot in segment['shots']:
            if shot['kind'] in SCENES:
                if shot.get('motion'):
                    raise ValueError('No measured trajectories in conceptual frog scenes')
                matched.add(shot['kind'])
                shot['kind'] = 'nature'
    if matched != SCENES:
        raise ValueError('Frog story requires all source-specific scenes')
    receipt = validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode), scene_family=FAMILY,
                   scene_doi=DOI, animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self, episode, output, preview=False, *, timeline=None, artifact_root=None):
        namespace = dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec'] = validate_motion_spec
        init = types.FunctionType(motion.Visuals.__init__.__code__, namespace,
            'init_frog_visuals', motion.Visuals.__init__.__defaults__, motion.Visuals.__init__.__closure__)
        init(self, episode, output, preview, timeline=timeline, artifact_root=artifact_root)

    def gradient_photo(self, key, t=0, focus=None):
        if key != 'frog_reference':
            return motion.Visuals.gradient_photo(self, key, t, focus)
        im = self.background.copy()
        photo = self.photos.get(key)
        if photo is None:
            raise ValueError('Missing SHA-pinned frog reference')
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((40,600,1040,1370),radius=30,fill=FILL,outline=ICE,width=4)
        sized = ImageOps.contain(photo,(936,696),Image.Resampling.LANCZOS)
        drift = int(10 * (motion.ease(max(0,min(1,t/7)))-.5))
        im.paste(sized, ((nature.W-sized.width)//2+drift, 630+(696-sized.height)//2))
        self.type.text(im,'SPECIES REFERENCE · NOT A TRIAL',540,1400,30,nature.MUTED,anchor='mm')
        return im

    @staticmethod
    def _frog(d,x,y,s=1,flag=0,face=1,model=False,indian=False):
        # Four-limbed side-view schematic, not reconstructed kinematics.
        def pt(a,b): return (x+face*a*s,y+b*s)
        col = '#8da17c' if model else ('#b78d67' if indian else '#809b66')
        edge = '#d7dfb3'
        # Folded far limbs
        d.line([pt(-60,15),pt(-130,70),pt(-48,103)],fill='#506d54',width=max(4,int(22*s)),joint='curve')
        d.line([pt(48,22),pt(78,66),pt(102,88)],fill='#506d54',width=max(4,int(14*s)),joint='curve')
        d.ellipse((x-100*s,y-65*s,x+86*s,y+56*s),fill=col,outline=edge,width=max(2,int(4*s)))
        hx=x+face*68*s
        d.ellipse((hx-48*s,y-75*s,hx+48*s,y+10*s),fill=col,outline=edge,width=max(2,int(4*s)))
        ex=x+face*94*s
        d.ellipse((ex-15*s,y-52*s,ex+15*s,y-22*s),fill='#e5c46e')
        d.ellipse((ex-6*s,y-47*s,ex+6*s,y-27*s),fill='#19353a')
        d.line([pt(53,16),pt(75,55),pt(124,67)],fill=col,width=max(4,int(17*s)),joint='curve')
        for j in range(3):
            d.line([pt(124,67),pt(143,62+j*8)],fill=edge,width=max(2,int(4*s)))
        # Hind leg extends above and behind before returning.
        knee=(-105-35*flag,65-120*flag); ankle=(-36-156*flag,83-180*flag)
        d.line([pt(-43,30),pt(*knee),pt(*ankle)],fill=col,width=max(6,int(28*s)),joint='curve')
        for j in range(4):
            d.line([pt(*ankle),pt(ankle[0]-24-8*j,ankle[1]+(j-1)*11)],fill=('#e6dfc7' if not indian else '#b78d67'),width=max(3,int(7*s)))
        if flag>.35:
            d.polygon([pt(*ankle),pt(ankle[0]-45,ankle[1]-13),pt(ankle[0]-45,ankle[1]+25)],fill=('#e6dfc7' if not indian else '#b78d67'))

    def _waves(self,d,x,y,t,color=ICE):
        for j in range(3):
            radius=30+j*35+int((t*20)%24)
            d.arc((x-radius,y-radius,x+radius,y+radius),-55,55,fill=color,width=5)

    def _rock(self,d,x,y,s=1):
        d.polygon([(x-150*s,y+80*s),(x-120*s,y+28*s),(x+40*s,y+15*s),(x+150*s,y+80*s),(x+110*s,y+125*s),(x-130*s,y+125*s)],fill='#526362',outline='#80928b')

    def _speaker(self,d,x,y):
        d.rounded_rectangle((x-55,y-70,x+55,y+70),radius=12,fill='#172b32',outline=ICE,width=4)
        d.ellipse((x-32,y-34,x+32,y+30),outline=ICE,width=4)
        d.ellipse((x-10,y-12,x+10,y+8),fill=ICE)

    def _setup(self,im,d,t,p,kind):
        d.rounded_rectangle((65,772,1015,1245),radius=35,fill='#244952',outline=ICE,width=3)
        self._rock(d,790,1050,1.0)
        self._frog(d,810,1005,.72,face=-1)
        d.rounded_rectangle((155,1030,420,1180),radius=12,fill='#536766',outline=ICE,width=4)
        self._speaker(d,170,960)
        self._frog(d,320,990,.67,model=True)
        amount=math.sin(math.pi*max(0,min(1,p))) if kind=='frog_model' else (math.sin(math.pi*max(0,min(1,(p-.5)*2))) if kind=='frog_combo' and p>=.5 else 0)
        # Separate artificial leg, behind stationary model. String and hinge schematic.
        tip=(285-95*amount,1050-135*amount)
        d.line([(285,1050),(245,1080),tip],fill=GOLD,width=13,joint='curve')
        d.ellipse((tip[0]-12,tip[1]-8,tip[0]+12,tip[1]+8),fill=GOLD)
        d.line((tip[0],tip[1],95,1125),fill='#ded7bd',width=3)
        if kind=='frog_call' or (kind=='frog_combo' and p<.5):
            self._waves(d,222,945,t)
        self.type.text(im,'MODEL + SPEAKER',290,1205,29,nature.PAPER,anchor='mm')
        self.type.text(im,'FOCAL MALE',805,1205,29,nature.PAPER,anchor='mm')
        if kind=='frog_setup':
            d.line((440,845,690,845),fill=GOLD,width=4)
            self.type.text(im,'50 CM',565,815,30,nature.PAPER,anchor='mm')
        self._note(im,'CONCEPTUAL FIELD SETUP · NOT TO SCALE')

    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES:
            return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy()
        d=ImageDraw.Draw(im)
        f=math.sin(math.pi*max(0,min(1,p)))
        if kind=='frog_stream':
            d.rounded_rectangle((65,775,1015,1245),radius=32,fill='#234d55',outline=ICE,width=4)
            for j in range(16):
                x=95+(j*83+int(t*95))%825
                y=800+(j*97)%390
                d.line((x,y,min(995,x+70),y),fill='#5b9b9d',width=5)
            self._rock(d,290,1010,1.15)
            self._rock(d,780,1050,1.15)
            self._frog(d,285,970,.78)
            self._frog(d,780,1005,.78,face=-1)
            self._note(im,'ILLUSTRATED STREAM HABITAT')
        elif kind=='frog_flag':
            self._rock(d,560,1090,2.1)
            self._frog(d,585,965,2.05,f)
            self.type.text(im,'EXTEND ABOVE AND BACK',540,785,34,nature.PAPER,anchor='mm')
            self._note(im,'ILLUSTRATED DISPLAY · NOT A MEASURED TRAJECTORY')
        elif kind in ('frog_setup','frog_call','frog_model','frog_combo'):
            self._setup(im,d,t,p,kind)
        elif kind in ('frog_response','frog_indian','frog_alert'):
            indian=kind=='frog_indian'
            self._rock(d,600,1080,1.8)
            self._frog(d,640,970,1.6,0 if indian else f,indian=indian)
            if indian:
                self._waves(d,820,870,t)
            if kind=='frog_alert':
                self._speaker(d,150,950)
                self._waves(d,210,935,t)
            label=('CALLS · NO FLAGS IN THESE TRIALS' if indian else
                   'FOOT FLAGS PREDOMINATED' if kind=='frog_response' else
                   'CALLS CAN PROMPT FOOT FLAGS')
            self.type.block(im,label,540,1190,36,nature.PAPER,width=920,anchor='mt',max_lines=2)
            self._note(im,'CONCEPTUAL RESPONSE · NOT INDIVIDUAL DATA')
        elif kind=='frog_scope':
            self.type.block(im,'TWO FIELD POPULATIONS',540,795,44,nature.PAPER,width=900,anchor='mt',max_lines=2)
            for x,lab in [(290,'BORNEO'),(790,'INDIA')]:
                self._rock(d,x,1050,1.15)
                self._frog(d,x,1000,.85,indian=lab=='INDIA')
                self.type.text(im,lab,x,1220,37,nature.PAPER,anchor='mm')
            self._note(im,'SETTINGS AND SEASONS DIFFERED')
        return im

def render(episode, voice, output, *, media_dir=None, qa_dir=None):
    validate_motion_spec(episode)
    namespace = dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals, validate_motion_spec=validate_motion_spec)
    pipeline = types.FunctionType(motion.render.__code__,namespace,'render_frog_motion',
        motion.render.__defaults__,motion.render.__closure__)
    result = pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions'] = 'Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
