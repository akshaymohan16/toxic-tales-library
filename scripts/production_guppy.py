"""Original source-specific guppy takeoff illustrations; no measured paths."""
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
FAMILY='guppy-jump-2013'
DOI='10.1371/journal.pone.0061617'
SCENES=frozenset(('gp_setup','gp_rest','gp_back','gp_bend','gp_air','gp_height','gp_sample','gp_question','gp_limit'))
ICE='#a1d9e1'
GOLD='#ffd48b'
DARK='#183845'
WATER='#1b5360'
LINE='#5f8c94'
SHELL='#ae8b63'
BODY='#8d795f'

def validate_motion_spec(episode):
    if episode.get('id')!='TT-020' or episode.get('doi')!=DOI or episode.get('production',{}).get('scene_family')!=FAMILY:
        raise ValueError('Guppy illustrations restricted to focal study')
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
        raise ValueError('Missing source-specific guppy scene')
    receipt=validate_base_spec(normalized)
    receipt.update(spec_sha256=motion_spec_sha256(episode),scene_family=FAMILY,scene_doi=DOI,animation_timing_represents_measurement=False)
    return receipt

class Visuals(PreviousVisuals):
    def __init__(self,episode,output,preview=False,*,timeline=None,artifact_root=None):
        namespace=dict(motion.Visuals.__init__.__globals__)
        namespace['validate_motion_spec']=validate_motion_spec
        init=types.FunctionType(motion.Visuals.__init__.__code__,namespace,'init_guppy_visuals',motion.Visuals.__init__.__defaults__,motion.Visuals.__init__.__closure__)
        init(self,episode,output,preview,timeline=timeline,artifact_root=artifact_root)
        self._contained=ImageOps.contain(self.photos['guppy_reference'],(950,740),Image.Resampling.LANCZOS)
    def gradient_photo(self,key,t=0,focus=None):
        if key!='guppy_reference':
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
    def _fish(d,x,y,s=1,angle=0,bend=0,fin=0):
        # Original right-facing conceptual silhouette, not a measured outline.
        a=math.radians(angle)
        def pt(u,v):
            v+=bend*(max(0,-u)/115)**2
            return (x+s*(u*math.cos(a)-v*math.sin(a)),y+s*(u*math.sin(a)+v*math.cos(a)))
        def poly(points,fill,outline=None):
            d.polygon([pt(u,v) for u,v in points],fill=fill,outline=outline)
        poly([(-90,-12),(-155,-51),(-164,0),(-155,51),(-90,12)],'#e5b46d',ICE)
        poly([(-99,-12),(-65,-25),(-20,-34),(35,-30),(72,-14),(83,0),(72,14),(35,30),(-20,34),(-65,25),(-99,12)],'#6da6a0',ICE)
        poly([(-38,-27),(-14,-63),(20,-31)],'#90c2bd',ICE)
        poly([(24,12),(0,42+fin),(45,32+fin)],GOLD,ICE)
        ex,ey=pt(59,-6)
        d.ellipse((ex-5*s,ey-5*s,ex+5*s,ey+5*s),fill='#071c22')
    def _water(self,d,line=855):
        d.rounded_rectangle((100,line,980,1260),radius=18,fill=WATER)
        d.line((105,line,975,line),fill=ICE,width=5)
    def diagram(self,kind,t,p,shot=None):
        if kind not in SCENES:
            return motion.Visuals.diagram(self,kind,t,p,shot)
        im=self.background.copy()
        d=ImageDraw.Draw(im)
        q=motion.ease(max(0,min(1,p)))
        if kind=='gp_setup':
            self._water(d,825)
            self._fish(d,540,1050,1.1)
            d.rounded_rectangle((705,620,945,755),radius=16,fill=DARK,outline=ICE,width=4)
            d.ellipse((790,646,850,706),outline=GOLD,width=5)
            self._label(im,'CAMERA',825,731,27,ICE)
            self._label(im,'WATER SURFACE',350,780,35,ICE)
            self._note(im,'CONCEPTUAL LAB VIEW - NOT THE ACTUAL APPARATUS')
        elif kind=='gp_rest':
            self._water(d,825)
            self._fish(d,565,1040,1.55)
            self._label(im,'AT REST',540,1190,44,GOLD)
            self._label(im,'WATER SURFACE',540,780,35,ICE)
            self._note(im,'ILLUSTRATION OF THE REPORTED STARTING PHASE')
        elif kind=='gp_back':
            self._water(d,825)
            self._fish(d,720-325*q,1025,1.25,fin=17*math.sin(t*7))
            self._arrow(d,730,1155,340,1155,GOLD,8)
            self._label(im,'BACKWARDS',540,1205,39,GOLD)
            self._label(im,'PECTORAL FINS',540,780,36,ICE)
            self._note(im,'CONCEPTUAL MOTION - NOT MEASURED SPEED OR DISTANCE')
        elif kind=='gp_bend':
            self._water(d,885)
            self._fish(d,430+200*q,1120-325*q,1.12,-20-50*q,bend=25*math.sin(t*12))
            self._arrow(d,235,1060,355,810,GOLD,8)
            self._label(im,'FORWARD THRUST',540,670,42,GOLD)
            self._note(im,'ILLUSTRATIVE BENDS AND TAKEOFF - NOT MEASURED PATH')
        elif kind=='gp_air':
            self._water(d,1065)
            self._fish(d,535+75*q,900-75*q,1.18,-10,bend=24*math.sin(t*12))
            self._label(im,'BODY AND TAIL MOVEMENT',540,655,38,GOLD)
            self._label(im,'WATER SURFACE',540,1180,38,ICE)
            self._note(im,'ILLUSTRATION - NO RECONSTRUCTED AERIAL TRAJECTORY')
        elif kind=='gp_height':
            self._label(im,'ONE STANDARD BODY LENGTH',540,735,36,ICE)
            d.rounded_rectangle((175,800,380,865),radius=10,fill=ICE)
            self._label(im,'REPORTED MEAN JUMP HEIGHT',540,980,36,ICE)
            d.rounded_rectangle((175,1050,897,1122),radius=10,fill=GOLD)
            self._label(im,'3.52 BODY LENGTHS',540,1210,50,GOLD)
            self._note(im,'RELATIVE LENGTHS - MEAN, NOT AN INDIVIDUAL JUMP')
        elif kind=='gp_sample':
            for j,(n,m,label) in enumerate(((5,20,'TWO VIEWS'),(4,22,'WATER PHASE ONLY'))):
                yy=700+j*270
                d.rounded_rectangle((105,yy,975,yy+230),radius=22,fill=DARK,outline=ICE,width=4)
                self._label(im,label,540,yy+35,34,ICE)
                for k in range(n):
                    self._fish(d,215+k*115,yy+115,.30)
                self._label(im,str(n)+' MALES',280,yy+185,31,ICE)
                self._label(im,str(m)+' JUMPS',805,yy+135,43,GOLD)
            self._note(im,'REPEATED JUMPS - NOT INDEPENDENT FISH')
        elif kind=='gp_question':
            for xx in (125,610):
                d.rounded_rectangle((xx,915,xx+340,1220),radius=30,fill=WATER,outline=ICE,width=4)
            self._fish(d,305,1080,.85)
            for x in range(420,640,42):
                d.ellipse((x,850,x+12,862),fill=GOLD)
            self._label(im,'?',540,750,118,GOLD)
            self._label(im,'POSSIBLE DISPERSAL',540,1260,36,ICE)
            self._note(im,'HYPOTHESIS - NO FIELD CROSSING MEASURED')
        elif kind=='gp_limit':
            for x,head,sub,color in ((300,'LAB','MOVEMENT',ICE),(780,'WILD','FUNCTION?',GOLD)):
                d.rounded_rectangle((x-210,745,x+210,1170),radius=25,fill=DARK,outline=color,width=5)
                self._label(im,head,x,820,44,color)
                self._label(im,sub,x,1015,38,color)
            self._fish(d,310,920,.72)
            self._label(im,'?',780,920,95,GOLD)
            self._note(im,'OBSERVED MECHANICS - UNTESTED ADAPTIVE BENEFIT')
        return im

def render(episode,voice,output,*,media_dir=None,qa_dir=None):
    validate_motion_spec(episode)
    namespace=dict(motion.render.__globals__)
    namespace.update(Visuals=Visuals,validate_motion_spec=validate_motion_spec)
    pipeline=types.FunctionType(motion.render.__code__,namespace,'render_guppy_motion',motion.render.__defaults__,motion.render.__closure__)
    result=pipeline(episode,voice,output,media_dir=media_dir,qa_dir=qa_dir)
    result['motion_features']['transitions']='Whole-art fade through neutral background; no overlapping claims.'
    result.update(scene_family=FAMILY,scene_doi=DOI)
    return result
