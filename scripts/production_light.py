"""Original conceptual insect flight-orientation illustrations, Fabian et al. 2024."""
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
FAMILY='insect-light-orientation-2024'
DOI='10.1038/s41467-024-44785-3'
SCENES=frozenset(('li_sky','li_bank','li_track','li_orbit','li_invert','li_canopy','li_scope'))
ICE='#9bd8e1'
GOLD='#ffd48b'
BODY='#c98f59'
WING='#a8c9c4'
DARK='#183845'

def validate_motion_spec(episode):
    if episode.get('id')!='TT-016' or episode.get('doi')!=DOI or episode.get('production',{}).get('scene_family')!=FAMILY:
        raise ValueError('Flight orientation scenes restricted to focal study')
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
        raise ValueError('Missing source-specific flight orientation scenes')
    receipt=validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode),scene_family=FAMILY,scene_doi=DOI,animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self,episode,output,preview=False,*,timeline=None,artifact_root=None):
        namespace=dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec']=validate_motion_spec
        init=types.FunctionType(motion.Visuals.__init__.__code__,namespace,'init_light_visuals',motion.Visuals.__init__.__defaults__,motion.Visuals.__init__.__closure__)
        init(self,episode,output,preview,timeline=timeline,artifact_root=artifact_root)

    def gradient_photo(self,key,t=0,focus=None):
        if key!='darter_reference':
            return motion.Visuals.gradient_photo(self,key,t,focus)
        im=self.background.copy()
        photo=self.photos.get(key)
        if photo is None: raise ValueError('Missing pinned Common Darter reference')
        # Large intact portrait, without an empty enclosing panel; retain wings and abdomen.
        sized=ImageOps.contain(photo,(990,930),Image.Resampling.LANCZOS)
        drift=int(6*(motion.ease(max(0,min(1,t/7)))-.5))
        im.paste(sized,((nature.W-sized.width)//2+drift,450+(930-sized.height)//2))
        self.type.text(im,'SPECIES REFERENCE - NOT STUDY FOOTAGE',540,1410,29,nature.MUTED,anchor='mm')
        return im

    def cover(self):
        # The inherited 112px cover title wraps into the enlarged reference photo.
        # Use the same safe title band as the opening, without touching shared renderers.
        plan=self.ep['production']
        im=self.gradient_photo(plan['cover_asset'],0,plan.get('cover_focus'))
        self.brand(im)
        self.type.text(im,plan['cover_kicker'].upper(),82,270,27,nature.ICE,weight=750)
        self.type.block(im,plan['cover_title'],74,335,78,nature.PAPER,width=920,
                        face='display',weight=600,leading=1.02,max_lines=1)
        self.type.block(im,plan['cover_subtitle'],82,1490,46,nature.PAPER,width=880,
                        weight=600,max_lines=2)
        return im

    @staticmethod
    def _lamp(d,x,y,r=42):
        for j in range(12):
            a=j*math.tau/12
            d.line((x+math.cos(a)*(r+14),y+math.sin(a)*(r+14),x+math.cos(a)*(r+36),y+math.sin(a)*(r+36)),fill=GOLD,width=5)
        d.ellipse((x-r,y-r,x+r,y+r),fill=GOLD,outline=nature.PAPER,width=4)

    def _rear(self,d,x,y,angle,t,scale=1):
        # Rear view: body roll and the dorsal vector rotate together.
        c,s=math.cos(angle),math.sin(angle)
        def pt(a,b): return (x+scale*(a*c-b*s),y+scale*(a*s+b*c))
        for side in (-1,1):
            wing=10*math.sin(11*t)*side
            d.polygon([pt(side*20,0),pt(side*158,-37+wing),pt(side*180,-12+wing),pt(side*65,19),pt(side*20,11)],fill=WING,outline=ICE)
            d.polygon([pt(side*16,9),pt(side*135,40-wing),pt(side*150,61-wing),pt(side*48,27),pt(side*16,17)],fill=WING,outline=ICE)
            d.line([pt(side*15,20),pt(side*25,48),pt(side*43,53)],fill=BODY,width=5)
        d.ellipse((x-28*scale,y-28*scale,x+28*scale,y+28*scale),fill=BODY,outline=GOLD,width=4)
        a,b=pt(0,-29); u,v=pt(0,-145)
        self._arrow(d,a,b,u,v,ICE,8)

    def _top(self,d,x,y,angle,t,scale=1):
        # Dorsal view, head points along the direction of illustrative travel.
        c,s=math.cos(angle),math.sin(angle)
        def pt(a,b): return (x+scale*(a*c-b*s),y+scale*(a*s+b*c))
        for side in (-1,1):
            flutter=9*math.sin(12*t)
            for yy in (-12,20):
                d.polygon([pt(side*9,yy),pt(side*95,yy+flutter),pt(side*112,yy+15+flutter),pt(side*21,yy+16)],fill=WING,outline=ICE)
        d.line((pt(0,68),pt(0,-30)),fill=BODY,width=max(5,int(19*scale)))
        a,b=pt(0,-42)
        d.ellipse((a-14*scale,b-13*scale,a+14*scale,b+13*scale),fill=GOLD,outline=BODY,width=3)

    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES: return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy(); d=ImageDraw.Draw(im)
        q=motion.ease(max(0,min(1,t/2.5)))
        if kind in ('li_sky','li_bank','li_invert'):
            # Direction is conceptual. No calibrated roll angle or rate.
            d.rounded_rectangle((90,755,990,1290),radius=35,fill=DARK,outline=ICE,width=3)
            x,y=540,1030
            if kind=='li_sky':
                for xx in range(250,831,145):
                    d.rounded_rectangle((xx-58,785,xx+58,815),radius=12,fill=GOLD)
                # Second shot demonstrates correction of roll, not a measured angle or rate.
                angle=math.radians(24)*(1-q) if shot and shot.get('title')=='Which way is up?' else 0
                self._rear(d,x,y,angle,t,1.08)
                self.type.text(im,'LIGHT ABOVE',540,850,33,GOLD,anchor='mm')
                self.type.text(im,'BACK TOWARD SKY',540,1220,37,ICE,anchor='mm')
            elif kind=='li_bank':
                self._lamp(d,840,1030)
                self._rear(d,470,1030,q*math.pi/2,t,1.05)
                self.type.text(im,'SIDE LIGHT',838,1150,30,GOLD,anchor='mm')
                self.type.text(im,'BACK TILTS TOWARD LIGHT',540,1240,34,ICE,anchor='mm')
            else:
                self._lamp(d,540,1210,31)
                self._rear(d,540,945,q*math.pi,t,.83)
                self.type.text(im,'LIGHT BELOW',780,1210,31,GOLD,anchor='mm')
                self.type.text(im,'BACK CAN TURN DOWN',540,810,34,ICE,anchor='mm')
            self._note(im,'CONCEPTUAL REAR VIEW - BLUE ARROW: DORSAL DIRECTION')
        elif kind=='li_track':
            d.rounded_rectangle((115,770,965,1280),radius=34,fill=DARK,outline=ICE,width=3)
            self._top(d,540,1045,0,t,1.65)
            for x,y in ((520,1010),(560,1010),(520,1055)):
                d.ellipse((x-10,y-10,x+10,y+10),fill=GOLD,outline=nature.PAPER,width=2)
            for i,(x,y) in enumerate(((190,830),(890,830),(190,1200),(890,1200))):
                d.rounded_rectangle((x-31,y-20,x+31,y+20),radius=7,fill=ICE)
                d.line((x,y,540,1035),fill='#567a83',width=3)
                if i<=int(q*4):
                    d.ellipse((x-12,y-12,x+12,y+12),fill=GOLD)
            self.type.text(im,'THORAX MARKERS',540,1205,34,nature.PAPER,anchor='mm')
            self._note(im,'SCHEMATIC MOTION CAPTURE - NOT EXACT APPARATUS')
        elif kind=='li_orbit':
            cx,cy,r=540,930,190
            self._lamp(d,cx,cy,40)
            d.ellipse((cx-r,cy-r,cx+r,cy+r),outline='#547d86',width=5)
            a=-.65+q*1.65
            x,y=cx+r*math.cos(a),cy+r*math.sin(a)
            self._top(d,x,y,a+math.pi,t,.77)
            # Tangent velocity and radial light direction, both schematic.
            self._arrow(d,x,y,x-118*math.sin(a),y+118*math.cos(a),ICE,8)
            self._arrow(d,x,y,cx+(x-cx)*.35,cy+(y-cy)*.35,GOLD,7)
            self.type.text(im,'BLUE: FLIGHT DIRECTION',540,1240,30,ICE,anchor='mm')
            self.type.text(im,'GOLD: TOWARD LIGHT',540,1280,30,GOLD,anchor='mm')
            self._note(im,'CONCEPTUAL TOP VIEW - NOT A MEASURED FLIGHT PATH')
        elif kind=='li_canopy':
            for xx in range(150,931,130):
                d.rounded_rectangle((xx-49,775,xx+49,812),radius=9,fill=GOLD)
            self.type.text(im,'DIFFUSE OVERHEAD LIGHT',540,865,37,GOLD,anchor='mm')
            x=245+590*q
            d.line((155,1080,925,1080),fill='#547d86',width=5)
            self._top(d,x,1080,math.pi/2,t,.95)
            self._arrow(d,x,1080,min(965,x+120),1080,ICE,8)
            self.type.text(im,'MORE DIRECT FLIGHT',540,1230,37,ICE,anchor='mm')
            self._note(im,'CONCEPTUAL VIEW - NOT A MEASURED FLIGHT PATH')
        elif kind=='li_scope':
            self._lamp(d,310,1015,35)
            d.ellipse((160,865,460,1165),outline=ICE,width=4)
            self._top(d,310+125*math.cos(q*2),1015+125*math.sin(q*2),q*2+math.pi,t,.55)
            self.type.text(im,'LOCAL FLIGHT',310,1210,36,ICE,anchor='mm')
            d.line((540,820,540,1260),fill='#567a83',width=4)
            self.type.text(im,'?',770,1000,130,GOLD,anchor='mm')
            self.type.text(im,'FAR AWAY',770,1130,34,nature.PAPER,anchor='mm')
            self.type.text(im,'NOT TESTED',770,1190,35,GOLD,anchor='mm')
            self._note(im,'NOT A DISTANCE SCALE - SPECIES DIFFER')
        return im

def render(episode,voice,output,*,media_dir=None,qa_dir=None):
    validate_motion_spec(episode)
    namespace=dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals,validate_motion_spec=validate_motion_spec)
    pipeline=types.FunctionType(motion.render.__code__,namespace,'render_light_motion',motion.render.__defaults__,motion.render.__closure__)
    result=pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions']='Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
