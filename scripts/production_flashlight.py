"""Original conceptual flashlight fish diagrams; not recorded trials."""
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
FAMILY = 'flashlight-prey-2017'
DOI = '10.1371/journal.pone.0170489'
SCENES = frozenset(["fl_organ","fl_blink","fl_groups","fl_hatch","fl_expose","fl_frequency","fl_compare","fl_scope","fl_payoff"])
FILL = '#203d44'
GOLD = '#edba73'
ICE = '#98cfd4'

def validate_motion_spec(episode):
    if (episode.get('id') != 'TT-014' or episode.get('doi') != DOI or
            episode.get('production', {}).get('scene_family') != FAMILY):
        raise ValueError('Flashlight fish scenes restricted to focal 2017 experiment')
    normalized = copy.deepcopy(episode)
    matched = set()
    for segment in normalized['production']['segments']:
        for shot in segment['shots']:
            if shot['kind'] in SCENES:
                if shot.get('motion'):
                    raise ValueError('No measured trajectories in conceptual flashlight fish scenes')
                matched.add(shot['kind'])
                shot['kind'] = 'nature'
    if matched != SCENES:
        raise ValueError('Flashlight fish story requires all source-specific scenes')
    receipt = validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode), scene_family=FAMILY,
                   scene_doi=DOI, animation_timing_represents_measurement=False)
    return receipt


class Visuals(PreviousVisuals):
    def __init__(self, episode, output, preview=False, *, timeline=None, artifact_root=None):
        namespace = dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec'] = validate_motion_spec
        init = types.FunctionType(motion.Visuals.__init__.__code__, namespace,
            'init_flashlight_visuals', motion.Visuals.__init__.__defaults__, motion.Visuals.__init__.__closure__)
        init(self, episode, output, preview, timeline=timeline, artifact_root=artifact_root)

    def gradient_photo(self, key, t=0, focus=None):
        if key != 'flashlight_reference':
            return motion.Visuals.gradient_photo(self, key, t, focus)
        im = self.background.copy()
        photo = self.photos.get(key)
        if photo is None:
            raise ValueError('Missing SHA-pinned fish reference')
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((55,745,1025,1300), radius=30, fill=FILL, outline=ICE, width=4)
        sized = ImageOps.contain(photo, (790,510), Image.Resampling.LANCZOS)
        drift = int(10*(motion.ease(max(0,min(1,t/7)))-.5))
        im.paste(sized, ((nature.W-sized.width)//2+drift, 760+(510-sized.height)//2))
        self.type.text(im,'SPECIES REFERENCE · NOT A TRIAL',540,1360,30,nature.MUTED,anchor='mm')
        return im

    @staticmethod
    def _fish(d,x,y,s=1,visible=1,luminous=True):
        # Original side-view schematic, not an observed fish trajectory.
        def pt(a,b): return (x+a*s,y+b*s)
        edge='#91b6bc'; body='#456a76'
        d.polygon([pt(-110,0),pt(-196,-72),pt(-177,0),pt(-196,72)],fill=body,outline=edge)
        d.polygon([pt(-50,-45),pt(8,-100),pt(42,-48)],fill=body,outline=edge)
        d.ellipse((x-140*s,y-65*s,x+125*s,y+65*s),fill=body,outline=edge,width=max(2,int(4*s)))
        d.polygon([pt(-20,25),pt(-50,78),pt(38,42)],fill='#294c59',outline=edge)
        d.ellipse((x+58*s,y-39*s,x+102*s,y+5*s),fill='#b9d1c9',outline=edge)
        d.ellipse((x+71*s,y-28*s,x+91*s,y-8*s),fill='#101f2a')
        d.line([pt(103,21),pt(125,14)],fill=edge,width=max(2,int(3*s)))
        # Emitted light is hidden by the rotating organ, not extinguished bacteria.
        h=max(3,19*visible)*s
        d.ellipse((x+52*s,y+14*s-h/2,x+109*s,y+14*s+h/2),fill=('#87f1e8' if luminous and visible>.13 else '#28414d'),outline=edge,width=max(1,int(2*s)))

    def _tank(self,d):
        d.rounded_rectangle((65,755,1015,1275),radius=30,fill='#143443',outline=ICE,width=3)

    def _larvae(self,d,t):
        for j in range(6):
            x=660+(j*57)%280; y=860+(j*73)%280+8*math.sin(t*2+j)
            d.arc((x-14,y-10,x+14,y+10),0,290,fill=GOLD,width=4)
            d.line((x+7,y-7,x+17,y-18),fill=GOLD,width=3)

    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES:
            return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy(); d=ImageDraw.Draw(im)
        if kind=='fl_organ':
            self._fish(d,545,1030,2.1)
            d.line((715,1060,880,1170),fill=GOLD,width=5)
            self.type.text(im,'LIGHT ORGAN',795,1205,34,nature.PAPER,anchor='mm')
            self._note(im,'CONCEPTUAL SIDE VIEW')
        elif kind=='fl_blink':
            v=.1+.9*(.5+.5*math.cos(t*2.7))
            self._fish(d,545,1030,2.1,v)
            self.type.text(im,'ROTATE TO HIDE LIGHT',540,1210,38,nature.PAPER,anchor='mm')
            self._note(im,'SCHEMATIC ROTATION · NOT MEASURED SPEED')
        elif kind=='fl_groups':
            self._tank(d)
            self.type.text(im,'5 LUMINOUS',290,810,34,nature.PAPER,anchor='mm')
            self.type.text(im,'3 NON-LUMINOUS',780,810,32,nature.PAPER,anchor='mm')
            for j,(x,y) in enumerate([(200,920),(390,920),(200,1055),(390,1055),(290,1190)]):
                self._fish(d,x,y,.43,1,True)
            for x,y in [(730,920),(880,1055),(730,1190)]:
                self._fish(d,x,y,.43,1,False)
            self._note(im,'ONE SHARED AQUARIUM · EIGHT FISH')
        elif kind in ('fl_hatch','fl_expose','fl_payoff'):
            self._tank(d)
            x=340+18*math.sin(t*1.1)
            self._fish(d,x,1030,1.25,1)
            self._larvae(d,t)
            if kind!='fl_hatch':
                d.line((x+140,1048,645,1048),fill=ICE,width=4)
            lab={'fl_hatch':'LIVE SHRIMP LARVAE','fl_expose':'LIGHT ORGAN EXPOSED','fl_payoff':'POSSIBLE PREY DETECTION'}[kind]
            self.type.text(im,lab,540,1215,33,nature.PAPER,anchor='mm')
            self._note(im,'CONCEPTUAL VIEW · NOT EXPERIMENT FOOTAGE')
        elif kind=='fl_frequency':
            self.type.text(im,'NO FOOD IN DARKNESS',540,835,35,nature.PAPER,anchor='mm')
            self.type.text(im,'100%',540,915,72,ICE,anchor='mm')
            d.line((195,985,885,985),fill=ICE,width=3)
            self.type.text(im,'INITIAL LIVE-PREY PERIOD',540,1050,35,nature.PAPER,anchor='mm')
            self.type.text(im,'~19%',540,1145,76,GOLD,anchor='mm')
            self._note(im,'RELATIVE FREQUENCY · NOT TIME LIT')
        elif kind=='fl_compare':
            self._tank(d)
            self._fish(d,545,965,1.8,1,False)
            self.type.block(im,'NO SAME BLINK SHIFT · FEWER PREY',540,1130,37,nature.PAPER,width=900,anchor='mt',max_lines=2)
            self._note(im,'NON-LUMINOUS GROUP · QUALITATIVE COMPARISON')
        elif kind=='fl_scope':
            self._fish(d,290,1030,1.1,1,True)
            self._fish(d,815,1030,1.1,1,False)
            self.type.text(im,'LUMINOUS',290,1180,32,nature.PAPER,anchor='mm')
            self.type.text(im,'NON-LUMINOUS',780,1180,32,nature.PAPER,anchor='mm')
            self._note(im,'ORGANS ALREADY DEGENERATED · NO RANDOM SWITCH-OFF')
        return im

def render(episode, voice, output, *, media_dir=None, qa_dir=None):
    validate_motion_spec(episode)
    namespace = dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals, validate_motion_spec=validate_motion_spec)
    pipeline = types.FunctionType(motion.render.__code__,namespace,'render_flashlight_motion',
        motion.render.__defaults__,motion.render.__closure__)
    result = pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions'] = 'Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
