// TT_CINEMA {"id":"TT-020","doi":"10.1371/journal.pone.0061617","scenes":["breach","portrait","poise","reverse","scull","flex","launch","flight","height","stream","return"]}
// Trinidadian guppy. One procedural film, no file inputs.
// The observations guide the sequence of movements. The timings, colour pattern,
// path and splash are art direction for a slow-motion illustration.
// x points forward along the fish, z up, z=0 is the still water plane.
// Body coordinates are in arbitrary units. The software camera uses perspective.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

namespace river {
using namespace std;
struct V {
 float x,y,z;
 V(float a=0):x(a),y(a),z(a){} V(float a,float b,float c):x(a),y(b),z(c){}
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator-()const{return {-x,-y,-z};}
 V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
 V operator*(float f)const{return {x*f,y*f,z*f};}
 V operator/(float a)const{return *this*(1/a);}
 V &operator+=(V a){return *this=*this+a;}
};
V operator*(float a,V b){return b*a;}
float dot(V x,V y){return x.x*y.x+x.y*y.y+x.z*y.z;}
V cross(V x,V y){return {x.y*y.z-x.z*y.y,x.z*y.x-x.x*y.z,x.x*y.y-x.y*y.x};}
float len(V x){return sqrtf(dot(x,x));} V norm(V x){return x/max(1e-10f,len(x));}
const float PI=3.141592654f, tau=2*PI;
float sat(float x){return min(1.f,max(0.f,x));}
float sq(float x){return x*x;}
float sm(float a,float b,float x){float u=sat((x-a)/(b-a));return u*u*(3-2*u);}
float mix(float a,float b,float u){return a+(b-a)*u;}
V mix(V a,V b,float u){return a+(b-a)*u;}
V rz(V v,float a){float c=cosf(a),s=sinf(a);return {v.x*c-v.y*s,v.y*c+v.x*s,v.z};}
V pitch(V v,float a){float c=cosf(a),s=sinf(a);return {v.x*c-v.z*s,v.y,v.z*c+v.x*s};}
V roll(V v,float a){float c=cosf(a),s=sinf(a);return {v.x,v.y*c-v.z*s,v.z*c+v.y*s};}
unsigned hash1(unsigned x){x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; return x^(x>>16);}
float rand1(unsigned i){return (hash1(i)&0xffffff)*5.96046448e-8f;}
float noise(float x,float y) {
 int i=floorf(x),j=floorf(y);float a=sm(0,1,x-i),b=sm(0,1,y-j); unsigned k=i+8191*j;
 return mix(mix(rand1(k),rand1(k+1),a),mix(rand1(k+8191),rand1(k+8192),a),b);
}
float fract(float f){return f-floorf(f);}
float bell(float f){float d=1+.205f*f*f;d*=d;return 1/(d*d*d);}
float stripe(float f,float w){return bell((fract(f+.5f)-.5f)*w);}
float shine(V r,V dir,float k){return 1/sq(1+(1-dot(r,dir))*k);}
V reflect(V d,V n){return d-n*(2*dot(d,n));}
enum Mode{BREACH,PORTRAIT,POISE,REVERSE,SCULL,FLEX,LAUNCH,FLIGHT,HEIGHT,STREAM,RETURN};
const char* names[]={"breach","portrait","poise","reverse","scull","flex","launch","flight","height","stream","return"};
enum Surface{BODY,GILL,IRIS,EYE,CREASE,LIP,NOSTRIL,TAIL,FIN,PECTORAL,GONOPODIUM,SPRAY,DROP,LEAF,ROCK,FOAM,FALLS,STEM,SAND};
int W,H;
Mode mode;
float pos,T,scale,focus,camYaw,camPitch,field,bank,swivel,gill,stroke,paddle,impulse,heave,fling,beat,walk,arc,crest,splash;
V center,forward,right0,upward,lens,source,key,rim,fish,splashCenter;
bool wetPlate,waterLine,habitat;
V project(V p){
 V rel=p-lens;float d=dot(rel,forward);
 float f=scale/max(.01f,d);
 return V(.5f*W+f*dot(rel,right0),.5f*H-f*dot(rel,upward),d);
}
void camera(V target,float width,float yaw,float incline,float zoom){
 center=target;field=width;camYaw=yaw;camPitch=incline;focus=zoom;
 forward=norm(V(-sinf(yaw)*cosf(incline),cosf(yaw)*cosf(incline),sinf(incline)));
 right0=norm(cross(forward,V(0,0,1)));
 upward=cross(right0,forward);lens=center-forward*focus;scale=W*focus/width;
 source=norm(V(0,0,1)+forward*.39f-right0*.72f);
 key=norm(-forward*.945f+upward*.57f-right0*.47f);
 rim=norm(forward*.71f+upward*.52f+right0*.44f);
}
// Articulated centreline with fixed spacing along the arc. Propulsive strokes
// bend the spine. During the backward glide only the paired fins are active.
struct Frame {V o,side,up;};
constexpr int NS=224;
array<Frame,NS+1> spine;
float direction(float x){
 float taper=sm(1.47f,-2.8f,x);
 float wave=(.072f+.642f*taper)*sinf(stroke+x*1.52f);
 return swivel+walk*wave+arc*1.29f*(1.f-2.0f*sm(-1.72f,1.33f,x));
}
V axial(V v){return pitch(roll(v,bank),heave);}
void articulate(){
 for(int i=0;i<=NS;i++){
  float x=-3.6f+6.4f*i/NS,ang=direction(x);
  Frame &s=spine[i];
  s.side=axial(V(-sinf(ang),cosf(ang),0));
  s.up=axial(V(0,0,1));
  s.o=i?spine[i-1].o+axial(V(cosf(ang),sinf(ang),0))*(6.4f/NS):V(0);
 }
 V shift=fish-spine[126].o;
 for(auto& s:spine)s.o+=shift;
}
V swim(V p){
 float g=(p.x+3.6f)*(NS/6.4f);
 int i=max(0,min(NS-1,int(g)));float f=sat(g-i);
 const Frame &a=spine[i],&b=spine[i+1];
 return mix(a.o,b.o,f)+mix(a.side,b.side,f)*p.y+mix(a.up,b.up,f)*p.z;
}
void setup(float p){
 pos=p;T=p*3.48f;
 waterLine=false;wetPlate=false;habitat=false;
 gill=.5f+.5f*sinf(T*7.42f+.66f*sinf(T*2.436f));
 walk=arc=swivel=heave=fling=splash=crest=bank=0;
 stroke=T*5.2f;paddle=7.98f*T;impulse=0;
 splashCenter=V(0);
 if(mode==BREACH){
  waterLine=true;
  float z=-.63f+6.95f*p-.91f*p*p;
  bank=-.21f+.36f*sinf(tau*p*1.33f);heave=.94f+.194f*p;
  fish={.49f*z,0,z};walk=.854f;stroke=1.08f+tau*2.18f*p;impulse=1;
  splash=.12f+.73f*p;
  camera(fish+V(.02f,0,-.92f),5.41f+.42f*p,.29f-.512f*p,-.028f,16.3f);
 }else if(mode==PORTRAIT){
  wetPlate=habitat=true;
  float k=sm(.01,.94,p);
  fish={1.96f*T,0,-3.65f+.199f*sinf(T*1.84f)};walk=.82f;bank=.114f*sinf(T*2.4f);
  heave=.076f+.064f*sinf(T*2.23f);
  articulate();
  V aim=mix(swim({1.665f,-.292f,.035f}),fish+V(-.418f,0,-.792f),k);
  camera(aim,1.32f+5.25f*k,.036f+.543f*sinf(p*PI),.099f-.16f*k,3.98f+6.67f*k);
 }else if(mode==POISE){
  waterLine=true;
  fish=V(0,0,-2.61f);paddle=T*4.25f;
  camera(V(-.391f,0,-3.316f),6.93f-.69f*p,.76f-.61f*sm(0,1,p),-.119f+.105f*p,12.41f);
 }else if(mode==REVERSE){
  waterLine=true;
  fish={2.03f-3.21f*sm(.041f,.969f,p),0,-3.04f};
  paddle=8.37f*T;
  camera(V(-.153f,0,-4.02f),9.80f,0,-.043f,21.5f);
 }else if(mode==SCULL){
  wetPlate=true;fish={1.96f-3.217f*p,0,-3.04f};
  paddle=6.18f*T+.217f;
  camera(fish+V(.612f-.55f*p,-.53f,-.31f),3.29f-.523f*p,.23f-.641f*p,-.31f-.482f*p,6.12f);
 }else if(mode==FLEX){
  wetPlate=true;
  p=sat((p-.37f)/.63f);
  float a=sm(.019f,.253f,p),b=sm(.256f,.684f,p),c=sm(.67f,.972f,p);
  impulse=sm(0,.15,p);arc=a-1.947f*b+1.12f*c;heave=.42f*c;
  fish={.537f*(b+c)-.19f,0,-3.15f+.372f*c};
  camera(V(-.31f,.355f,-3.3f),6.82f-.65f*p,.029f,-1.426f+.20f*p,13.21f);
 }else if(mode==LAUNCH){
  waterLine=true;
  float v=sm(.07f,.73f,p);
  float z=-3.22f+7.86f*powf(p,1.82f);
  heave=1.235f*sm(.038f,.65f,p);bank=.283f*sinf(9.6f*p);
  arc=sin(PI*sm(0,.494,p)*2.1)*.92f;walk=.964f*sm(.352,.58,p);
  stroke=p*19.68f;impulse=sm(.016,.14,p);
  fish={-1.68f+2.356f*v+1.73f*p,0,z};splashCenter=V(1.744f,0,0);
  splash=max(0.f,(p-.438f)*1.46f);
  camera(V(fish.x-.39f*(1-v),0,z-.942f),7.44f-1.23f*p,.603f-.68f*sm(0,1,p),-.082f+.123f*p,13.64f);
 }else if(mode==FLIGHT){
  float z=4.26f+10.2f*p-2.68f*p*p;
  fish={1.85f+3.05f*p,0,z};bank=.263f*cosf(8.7f*p);
  heave=1.24f-.638f*sm(0,1,p);walk=1;impulse=1;stroke=1.32f+tau*3.25f*p;
  splash=.58f+.94f*p;
  camera(fish+V(-.168f,0,-.777f),5.433f+.517f*p,-.41f+.641f*p,.086f,13.74f);
 }else if(mode==HEIGHT){
  waterLine=true;
  float u=(p-.231f)/.541f;
  float z=u<0?-3.37f+3.37f*sq(p/.231f):15.56f*(2*u-u*u);
  fish={-4.951f+9.66f*p,0,z};
  heave=1.213f*sm(.04f,.246f,p)-1.44f*sm(.62f,.99f,p);impulse=sm(.016f,.085f,p);
  bank=.107f*sinf(p*13.4f);walk=.91f*sm(.085f,.19f,p);
  arc=.737f*sinf(tau*sm(.02,.154,p));stroke=5.28f*tau*p;
  splashCenter=V(-2.775f,0,0);splash=max(0.f,(p-.187f)*3.47f);
  camera({.067f,0,6.012f},23.84f-1.91f*p,.045f,-.038f,53.f);
 }else if(mode==STREAM){
  habitat=true;
  camera({-.73f+1.65f*p,2.24f,1.144f+.138f*p},13.04f-1.32f*p,-.083f+.231f*p,-.242f+.071f*p,20.36f-2*p);
 }else{
  wetPlate=habitat=true;
  fish={1.34f*T,.173f*sinf(1.33f*T),-3.82f+.427f*sinf(.875f*T)};
  walk=.867f;heave=.103f*sinf(1.67f*T);bank=.083f*sinf(T*2.4f);
  float k=sm(.007f,.93f,p);
  camera(fish+V(1.04f-1.36f*k,0,-.628f),4.21f+2.52f*k,1.306f-1.421f*k,.045f+.063f*sinf(1.34f*T),9.168f);
 }
 articulate();
}
// Indexed strips, with smooth normals in the displaced coordinate system.
struct Node {V q,n,p,st;float u,v;};
struct Tri {int a,b,c;Surface mat;};
vector<Node> vs;
vector<Tri> ts;
template<typename Fn>void surface(int n,int m,Surface mat,Fn fn,bool closed=false,bool animate=true){
 int first=vs.size();
 for(int i=0;i<=n;i++)for(int j=0;j<=m;j++){
  float u=float(i)/n,v=float(j)/m;V l=fn(u,v),p=animate?swim(l):l;
  vs.push_back({project(p),V(0),p,l,u,v});
 }
 for(int i=0;i<=n;i++)for(int j=0;j<=m;j++){
  int k=first+i*(m+1)+j;
  V a=vs[k+(i<n?m+1:0)].p-vs[k-(i>0?m+1:0)].p;
  V b=vs[k+(j<m?1:closed?1-m:0)].p-vs[k+(j>0?-1:closed?m-1:0)].p;
  vs[k].n=norm(cross(a,b));
  if(i&&j){ts.push_back({k-m-2,k-m-1,k,mat});ts.push_back({k-m-2,k,k-1,mat});}
 }
}
struct Cross{float x,top,bot,beam;};
const vector<Cross> fusel={
 {-2.29f,.07f,-.062f,.016f},{-2.224f,.208f,-.169f,.051f},{-2.12f,.236f,-.204f,.071f},{-1.75f,.234f,-.226f,.117f},
 {-1.43f,.279f,-.246f,.154f},{-.89f,.352f,-.313f,.196f},{-.465f,.408f,-.38f,.236f},
 {-.082f,.433f,-.463f,.26f},{.34f,.452f,-.515f,.302f},{.74f,.447f,-.49f,.342f},
 {1.01f,.421f,-.444f,.347f},{1.37f,.378f,-.365f,.316f},{1.704f,.306f,-.257f,.243f},
 {1.979f,.243f,-.153f,.196f},{2.153f,.203f,-.037f,.113f},{2.216f,.171f,.021f,.078f},{2.24f,.114f,.073f,.009f}};
V section(float x){
 int j=1;while(j+1<int(fusel.size())&&x>fusel[j].x)++j;
 auto get=[](int i){auto &s=fusel[i];return V(s.top,s.bot,s.beam);};
 int l=max(0,j-2),r=min((int)fusel.size()-1,j+1);
 float dt=fusel[j].x-fusel[j-1].x,t=sat((x-fusel[j-1].x)/dt);
 V A=get(j-1),B=get(j),C=(B-get(l))*dt/(fusel[j].x-fusel[l].x),D=(get(r)-A)*dt/(fusel[r].x-fusel[j-1].x);
 return mix(A,B,t*t*(3-2*t))+C*(t*sq(1-t))-D*((1-t)*t*t);
}
float beam(float x,float z){
 V a=section(x);float d=sat((z-a.y)/(a.x-a.y));
 return a.z*sqrtf(max(0.f,4*d*(1-d)));
}
void sizeFish(){
 surface(135,64,BODY,[](float u,float v){
  float x=mix(-2.29f,2.24f,u);V s=section(x);
  float ca=cosf(v*tau),sa=sinf(v*tau),z=mix(s.y,s.x,.5f+.5f*sa),y=ca*s.z;
  if(x>1.01f&&x<1.6f)y*=1-.063f*bell((x-1.132f-.665f*sq(z-.085f))*25.f);
  return V(x,y,z);
 },true);
 for(float k:{-1.f,1.f}){
  // Cornea, moving dark pupil and raised lip of the orbit.
  V c={1.696f,k*beam(1.696f,.071f),.071f};
  auto O=[&](V p){return c+rz(roll(p,k*.19f),-k*.178f);};
  surface(25,84,EYE,[&](float u,float v){
   float a=.0003f+u*1.76f,b=v*tau,r=.179f*sinf(a);
   return O({r*cosf(b),k*(.093f*cosf(a)+.002f),.973f*r*sinf(b)});
  },true);
  surface(15,76,IRIS,[&](float u,float v){
   float a=v*tau,r=.151f+u*.079f;
   V p=O({r*cosf(a)*(1+.12f*u),k*(.045f+.011f*sinf(PI*u*1.63f)-.057f*u*u),r*sinf(a)*(.962f+.02f*u)});
   p.y=mix(p.y,k*(beam(p.x,p.z)-.004f),sm(.37,.99,u));return p;
  },true);
  surface(14,22,NOSTRIL,[&](float u,float v){
   float a=PI*u,b=tau*v;
   return V(1.992f+.023f*sinf(a)*cosf(b),k*(.129f+.019f*cosf(a)),.184f+.019f*sinf(a)*sinf(b));
  },true);
  surface(37,20,GILL,[&](float u,float v){
   float z=.319f-.678f*u,curve=1.145f+.137f*sq((u-.505f)*1.95f);
   float x=mix(curve,1.58f-.104f*sq((u-.5f)*2),v);
   float h=(.038f+.032f*gill)*sq(1-v)*sqrtf(max(0.f,sinf(PI*u)));
   return V(x,k*(beam(x,z)+h-.008f+.011f*sinf(PI*v)),z);
  });
  for(int i=0;i<2;i++)surface(29,12,i?LIP:CREASE,[&](float u,float v){
   float x=2.013f+.224f*u,z=.038f+.066f*u*u-.009f*i*gill;
   float y=beam(x,z);
   float r=i?.018f:.01f;
   return V(x,k*(y+r*cosf(v*tau)),z+r*sinf(v*tau)-.009f*i);
  },true);
 }
 // The small rounded transparent wild-type tail and short dorsal.
 surface(39,70,TAIL,[](float u,float v){
  float b=2*v-1,tip=-3.347f+.284f*b*b+.11f*powf(b,8)+.016f*sin(72*v);
  float x=mix(-1.986f-.135f*b*b,tip,u);
  float z=mix(.137f*b,.517f*b-.007f*b*b,u)+.041f*b*sinf(u*PI*.72f);
  return V(x,.041f*sinf(v*PI)*u+.106f*walk*sin(stroke-5.67f)*sq(u),z);
 });
 surface(30,40,FIN,[](float u,float v){
  float t=sm(0,1,v);
  return V(mix(-.214f-.684f*v,-.754f-.735f*v,u),.072f*u*cosf(stroke-1.32f*v)*walk,
     mix(.38f-.115f*v,.798f-.404f*t+.055f*sinf(5*v),u));
 });
 surface(22,16,GONOPODIUM,[](float u,float v){
  float r=.056f-.046f*u;
  return V(.445f-1.09f*u,r*cosf(tau*v),-.464f-.067f*sinf(PI*u)+r*sinf(tau*v)-.036f*u);
 },true);
 for(float k:{-1.f,1.f}){
  surface(15,20,FIN,[&](float u,float v){
   return V(.622f-.11f*v-.551f*u,k*(.084f+.085f*u),-.387f-.055f*v-u*(.262f-.166f*v));});
  surface(34,39,PECTORAL,[&](float u,float v){
   float a=paddle+.73f*v-.07f*k;
   float scull=.84f+.71f*sinf(a);
   if(mode==POISE)scull=.65f+.23f*sinf(a);
   if(mode==PORTRAIT||mode==RETURN)scull=.57f+.475f*sinf(a);
   scull=mix(scull,.124f,impulse);
   float span=(.944f-.19f*sq(2*v-1))*(.953f+.011f*sinf(v*47));
   float x=mix(1.113f,1.069f,v)-u*span*cosf(scull);
   float y=.303f+.055f*u+u*span*sinf(scull)+.086f*sinf(PI*u);
   float z=-.081f-.117f*v+u*(.154f-.525f*v-.153f*cosf(a))-.028f*sinf(PI*u);
   return V(x,k*y,z);
  });
 }
}
float wave(float x,float y){
 float d=sqrtf(sq(x-splashCenter.x)+sq(y));
 float a=.018f*sinf(2.24f*x+.584f*y+T*1.48f)+.014f*sinf(3.55f*y-1.61f*T+.86f*x);
 if(mode==STREAM)a*=3.7f;
 if(splash>0)a+=sm(.0f,.144f,splash)*sm(1.24f,.58f,splash)*(.086f*sinf(4.761f*d-splash*17.82f)+.031f*sinf(9.14f*d-splash*29.12f)+.014f*sinf(18.9f*x+7.61f*T))*bell((d-2.44f*splash)*.813f);
 return a;
}
void bead(V c,float r,float elong,float angle,Surface mat=DROP){
 int res=r>.076f?9:5;
 surface(res,2*res,mat,[&](float u,float v){
  float a=(u-.5f)*PI,b=v*tau,q=r*cosf(a);
  return c+pitch(V(q*cosf(b),q*sinf(b),r*elong*sinf(a)),angle);
 },true,false);
}
void jet(){
 float c=splash;if(c<=0||c>2.42f)return;
 float x0=splashCenter.x;
 // A transient water bell with a scalloped rim and widening neck.
 if(c<1.03f&&mode!=FLIGHT){
  auto spray=[&](float u,float v){
   float a=tau*u,d=.45f+1.23f*c;
   float flute=.31f*sinf(8*a+1.14f)+.17f*sinf(18*a-.64f)+.26f*sinf(5*a);
   float h=(.89f+.49f*flute+.511f*cosf(a))*2.14f*sinf(PI*sm(-.082f,1.004f,c));
   float r=d-.56f*v+.16f*sinf(PI*v*2)+.141f*v*flute+.034f*sinf(12*a+18*v)*v;
   float x=x0+r*cosf(a)+v*h*.27f,y=r*sinf(a);
   return V(x,y,wave(x,y)-.12f+v*h);
  };
  surface(182,33,SPRAY,spray,false,false);
  for(int k=0;k<62;k++){
   float w=k/62.f;
   bead(spray(w,1),.027f+.071f*rand1(k+79),1.321f*cosf(w*12)*.26f+1.35f,.48f*cosf(tau*w));
  }
 }
 // Free-flying beads follow individual trajectories under gravity.
 for(int i=0;i<194;i++){
  float t=c-.024f-.281f*rand1(i+381);if(t<0)continue;
  float a=tau*rand1(i+541),v=4.46f+8.13f*rand1(i+278);
  float d=.36f+t*(.49f+3.99f*rand1(i+981));
  float x=x0+d*cosf(a)+.18f*t*v,y=d*sinf(a),z=.04f+t*v-6.46f*t*t;
  float r=.011f+.079f*sq(rand1(i+2025));
  if(mode==FLIGHT){
   v=6.72f+10.133f*rand1(i+31);
   z=.011f+t*v-6.81f*t*t;
   x=x0+d*.75f*cosf(a)+.228f*t*v;
  }
  if(y<0&&fabsf(x-fish.x)<.572f&&fabsf(z-fish.z)<2.06f&&rand1(56+i)<.814f)continue;
  if(z>.01f)bead({x,y,z},r,1+.581f*sm(.41f,.08f,t),-.534f*cosf(a));
 }
 if(mode==BREACH||mode==FLIGHT||mode==LAUNCH)for(int i=0;i<39;i++){
  float q=rand1(i+1228),x=2.21f-5.124f*q,a=rand1(i+1117)*tau;
  V r=section(max(x,-2.16f)),p=swim({x,r.z*cosf(a),mix(r.y,r.x,.5f+.5f*sinf(a))});
  if(p.z>.25f)bead(p,.012f+.024f*rand1(i+91),1.12f,.17f);
 }
}
void cobble(float x,float y,float z,float r,int k){
 float a=rand1(k+45)*tau,spin=.607f*(rand1(k+411)-.5f);
 float ratio=.52f+rand1(k+996)*.383f;
 V size=V(1,.68f+.32f*rand1(k+42),ratio)*r;
 int n=r>.75f?10:6;
 int first=vs.size();
 surface(n,2*n,ROCK,[&](float u,float v){
  float tx=PI*(u-.5f),ty=tau*v;
  V q={cosf(tx)*cosf(ty),cosf(tx)*sinf(ty),sinf(tx)};
  float j=.851f+.344f*noise(q.x*1.52f+q.y*2.9f+x,q.z*2+q.y*y*.08f+y);
  return V(x,y,z)+rz(pitch(q*size*j,spin),a);
 },true,false);
 for(int j=first;j<(int)vs.size();j++)vs[j].u=rand1(k+117);
}
void frond(V base,V dir,float wide,int k,bool spear=false){
 const float seed=rand1(k+71234);
 float sag=(spear?.018f:.412f)*len(dir),drift=.144f*sinf(.895f*T+seed*11.39f);
 V normal=norm(cross(dir,V(0,-1,.477f))),other=norm(cross(normal,dir));
 int first=vs.size();
 surface(17,8,LEAF,[&](float u,float v){
  float tip=2*v-1,span=powf(max(.00003f,sinf(u*PI)),.686f)*wide;
  V axis=base+u*dir+V(drift*u*u,.094f*sinf(u*4.7f+seed)*u,-sag*u*u);
  return axis+normal*(span*tip*(1+.043f*sinf(31*u+seed)))+other*(span*(-.311f*abs(tip)+tip*.243f*sinf(4*u+seed*2)+.051f*sinf(27*u)));
 },false,false);
 for(int j=first;j<(int)vs.size();j++)vs[j].st=V(seed);
}
void fern(V stem,float sign,float height,int k){
 auto centerline=[&](float u){
  return stem+height*V(sign*u,.36f*u,1.26f*u-.74f*u*u)+V(.023f*sinf(T*1.25f+k)*u,0,0);
 };
 surface(23,5,STEM,[&](float u,float v){
  return centerline(u)+V(0,.026f*cosf(v*tau),.026f*sinf(v*tau))*(1-.82f*u);
 },true,false);
 for(int i=0;i<18;i++)for(int side:{-1,1}){
  float u=(i+1.f)/19;
  V p=centerline(u);
  float q=height*(.18f+.13f*sinf(u*PI))*(1-.68f*sq(u));
  frond(p,V(sign*(.34f+.45f*u),.32f*side,.61f*side-.16f*u)*q,.056f*q+height*.011f,k+13*i+side);
 }
}
void decorate(){
 bool falls=mode==STREAM;
 float bed=falls?-.81f:-7.68f;
 if(!falls)surface(27,30,SAND,[&](float u,float v){
  float x=-12.f+33.f*u,y=-10.f+27.f*v;
  return V(x,y,bed+.264f+.045f*sinf(x*3+y*7));
 },false,false);
 // Layered stones and blades in the foreground and on the far bank.
 for(int i=0;i<(falls?187:207);i++){
  int k=i*91;
  float x=-11.53f+rand1(k+27)*(falls?23.6f:31.6f),y=-9.2f+rand1(k+382)*16.781f;
  float size=.36f+1.15f*sq(rand1(k+368));
  if(falls){
   if(abs(x)<3.9f&&y<3.48f)continue;
   else if(y>=3.48f||abs(x)>(5.f+.132f*y))size*=1.644f;
  }
  cobble(x,y,bed+.38f*size,size,k);
 }
 if(!falls){
  for(int j=0;j<21;j++){
   int k=126*j;
   float x=-10.f+27.f*rand1(k+62),y=3.87f+5.66f*rand1(k+31);
   for(int l=0;l<3;l++){
    k+=3;
    frond(V(x,y,bed),V((rand1(k+1)-.5f)*3.3f,.6f,3.219f+rand1(k+88)*3.94f),.216f+.331f*rand1(k+5),k,true);
   }
  }
  for(int j:{-1,1})for(int i=0;i<7;i++){
   int k=i*127+j*14;
   frond(V(4.713f*j+3.312f,-2.62f,bed),V(-j*1.716f*rand1(k+993),-.94f,1.934f+1.861f*rand1(k+7)),.26f,k,true);
  }
  return;
 }
 for(int j=0;j<49;j++){
  float x=-12.f+rand1(j+42)*24.f,y=5.41f+rand1(j+354)*4.28f;
  cobble(x,y,1.035f+rand1(j+76)*1.24f,1.46f+.822f*rand1(j+84),273*j);
 }
 for(int j=0;j<25;j++){
  float x=-13.f+rand1(j+427)*25.64f,y=8.102f+rand1(j+27)*5.31f;
  for(int n=0;n<6;n++){
   int k=41*j+n;
   frond(V(x,y,2.08f),V((rand1(k+9)-.5f)*7.58f,-3.3f*rand1(k+31),3.7f+rand1(k+2117)*10.44f),
         .461f+.67f*rand1(k+14),k);
  }
 }
 for(int j:{-1,1}){
  fern(V(j*5.61f,1.7f,.28f),-j,3.87f,87+j);
  fern(V(j*4.511f,-5.411f,-.21f),-j,2.795f,11+j);
  fern(V(j*5.643f,6.311f,3.99f),-j,4.291f,62+j);
  for(int i=0;i<17;i++){
   int k=32*i+55*j;
   frond(V(j*6.41f,-.05f,.28f),V(-j*3.48f*rand1(k+9),-.11f-rand1(k+55)*3.3f,3.19f+5.15f*rand1(k+471)),.611f,k);
  }
 }
 // Small cascade through a gap in the rocks, no fish crossing is depicted.
 for(int j=0;j<29;j++){
  float x0=-3.48f+.241f*j+.081f*rand1(j+32);
  float h=3.463f+.32f*rand1(j+81);
  float y0=4.92f+cosf(j*.51f)*.39f;
  surface(21,8,FALLS,[&](float u,float v){
   float t=T-1.11f*u,w=(.233f+.271f*rand1(52+j))*(1.11f+.181f*u);
   float rip=.221f*noise(v*4+t*8,u*16-15*T);
   return V(x0+w*v+.212f*sinf(u*1.87f+j)+rip,y0-2.656f*u+v*.164f-.29f*rip,h-(h+.123f)*u*u+.15f*rip);
  },false,false);
 }
 for(int j=0;j<301;j++){
  float x=-3.65f+rand1(j+723)*7.436f,y=1.644f+rand1(j+531)*1.514f;
  float q=fract(rand1(j+603)+1.72f*T);
  float z=q*(1-q)*2.419f-.046f;
  bead(V(x,y-q*.893f,z),.027f+.217f*sq(rand1(j+32))*(1-q),.894f,-.07f,FOAM);
 }
}
// Distant canopy beyond the focal plane. Bokeh discs are sampled at a
// variety of defocus radii. The camera moves through this layer in parallax.
constexpr int BW=624,BH=963;
vector<V> canopy(BW*BH);
void backdrop(){
 bool deep=wetPlate||mode==POISE||mode==REVERSE;
 #pragma omp parallel for
 for(int y=0;y<BH;y++)for(int x=0;x<BW;x++){
  float u=(x+.5f)/BW,v=(y+.5f)/BH;
  float pat=.48f*noise(u*5+v*1.3f,v*3)+.29f*noise(8*u-1.9f*v,v*7)+.22f*noise(u*15,v*15);
  float sun=bell((u-.237f)*5.321f)*bell((v-.184f)*3.926f);
  V base=deep?mix({.004,.038,.071},{.011,.353,.411},sq(pat)):mix({.004,.047,.063},{.107,.388,.253},sq(pat));
  if(mode==HEIGHT)base=base*.745f;
  base+=V(.061,.227,.296)*(sm(.49,.87,u)*(.14f+.74f*pat));
  base+=(deep?V(.168,.661,.571):V(1.09,.701,.198))*(sun*(.14f+1.172f*pat));
  canopy[x+y*BW]=base;
 }
 for(int i=0;i<539;i++){
  float cx=rand1(i+773)*BW,cy=rand1(i+282)*BH;
  float rad=.67f+58.46f*sq(sq(rand1(i+724))),blur=.883f+rad*(.17f+.546f*rand1(i+421));
  float power=(.045f+.733f*sq(sq(rand1(i+985))))*(.17f+.57f*sm(.38,.075,cy/BH)+.55f*sm(.14,.41,fabsf(cx/BW-.56f)));
  if(mode==POISE||mode==REVERSE||mode==SCULL||mode==FLEX)power*=.29f;
  V col=rand1(i+54)<.62f?V(.41,.948,.714):V(1.10,.787,.29);
  if(deep)col=mix(col,V(.31,.591,.825),.47f);
  int lx=max(0,int(cx-rad-blur-2)),hy=min(BH,int(cy+rad+blur+2));
  for(int y=max(0,int(cy-rad-blur-2));y<hy;y++)for(int x=lx;x<min(BW,int(cx+rad+blur+2));x++){
   float d=sqrtf(sq(x-cx)+sq(y-cy));
   canopy[x+y*BW]+=col*(sm(rad+blur,rad-.8f*blur,d)*(.81f+.38f*sm(rad-.883f*blur,rad,d))*power);
  }
 }
}
V back(float x,float y){
 float du=.496f+.674f*x+.013f*center.x+.048f*forward.x,dv=.484f+.411f*y-.009f*center.z+.063f*forward.z;
 float px=du*(BW-1),py=dv*(BH-1);
 int ix=max(0,min(BW-2,(int)px)),iy=max(0,min(BH-2,(int)py));
 V *b=canopy.data()+iy*BW+ix;
 return mix(mix(b[0],b[1],sat(px-ix)),mix(b[BW],b[BW+1],sat(px-ix)),sat(py-iy));
}
float caustic(float x,float y,float z){
 x=1.41f*x+.84f*z;y=1.39f*y-.57f*z;
 float a=x+.49f*sinf(y*.94f+T*.88f)+.21f*cosf(3.1f*y-.97f*T+x+.42f);
 float b=y+.38f*sinf(.89f*x-1.29f*T)+.18f*cosf(2.71f*x+1.33f*T-.52f*y);
 float f=sinf(a*2.47f+.58f*T)+.87f*sinf(b*2.38f-.47f*T)+.36f*sinf(2.82f*a+2.17f*b-.13f*T);
 return (.24f+.76f*sm(-1.6f,.96f,cosf(.66f*a-.66f*b)+.52f*sinf(.87f*b+.42f*T)))*
    (.21f*bell(1.89f*f)+.63f*bell(6.8f*f)+.26f*bell(19.2f*f));
}
V sky(V dir){
 float f=noise(dir.x*4+dir.z*2+5,dir.y*3-dir.z*2);
 V c=mix({.008,.056,.055},{.25,.44,.17},sq(f));
 c+=V(.22,.26,.23)*sm(.01,.9,dir.z)+V(.44,.49,.42)*sm(.65,1,dir.z);
 c+=V(.9,.95,1)*(shine(dir,key,18)*1.7f+shine(dir,rim,48)*2.1f);
 c+=V(1,.79,.39)*shine(dir,source,25)*1.7f;
 c+=V(.38,.47,.54)*bell((dir.y+.8f)*14)*sm(.1,.45,dir.z);
 c+=V(1,.96,.80)*bell((dir.z-.64f)*18)*sm(-.1,-.38,dir.x);
 return c;
}
struct Pixel{V rgb;float z,blur;};
vector<Pixel> framebuffer;
vector<V> result;
vector<float> surfaceLine;
float shaft(float x,float y){
 float slant=x-.338f*y+.036f*sinf(T*.899f);
 float beams=.54f*noise(8*slant+.17f*T,T*.245f)+.29f*noise(27*slant-.58f*T,T*.411f)+.17f*noise(68*slant+.27f*T,T*.92f);
 return sm(.36,.773,beams)*bell((x+.229f-.37f*(y+.89f))*2.14f)*sm(.59,-.76,y);
}
void illuminate(){
 for(int x=0;x<W;x++){
  float u=(x+.5f-W*.5f)/W,p=center.x+u*field;
  surfaceLine[x]=project({p,0,wave(p,0)}).y;
 }
 #pragma omp parallel for schedule(static)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  float sx=(x+.5f-W*.5f)/W,sy=(y+.5f-H*.5f)/W;
  V bg=back(sx,sy);
  if(wetPlate||mode==STREAM){
   float glow=bell((sx+.137f)*2.22f)*bell((sy+.773f)*3.17f);
   float light=shaft(sx,sy);
   bg+=V(.273,.637,.629)*(.553f*glow+.468f*light);
   if(mode==FLEX){
    float ca=caustic(3*sx,4*sy,0);
    bg=mix(bg,V(.011,.147,.201),.483f)+V(.154,.307,.281)*ca;
   }else if(wetPlate){
    float layer=sm(.25f,.76f,-sy);
    float m=noise(9*sx+T*.463f,27*sy);
    float q=noise(14*sx-.411f*T,56*sy+.57f*m);
    bg+=V(.296,.605,.593)*(layer*(.144f+.966f*sq(.62f*m+.38f*q))*(.51f+glow));
   }else if(y>int(.364f*H)){
    // Reflect the sky and canopy in a choppy stream at the foot of the falls.
    float p=sy+.281f,s=1/(.093f+p);
    float w=noise(13*sx+T*.63f,48*s+T);
    float h=noise(27*sx-.322f*T,.63f*w+97*s+1.41f*T);
    float m=.54f*w+.46f*h;
    V refl=mix(V(.009,.058,.032),V(.204,.349,.116),w*h);
    refl+=V(.383,.832,.848)*(.082f+.691f*sm(.571,.931,m));
    refl+=V(1.05,.797,.467)*(sm(.53,.87,m)*bell(6.85f*(sx+.21f)));
    float foam=bell((sy+.046f)*26.14f)*sm(.28,.136,abs(sx));
    refl+=V(.639,.893,.839)*(foam*(.347f+.837f*m)+.67f*sm(.506f,.857f,m)*bell(sx*5.41f)*bell((sy-.126f)*4.35f));
    bg=mix(bg,refl,sm(.364f,.463f,float(y)/H));
   }
  }else if(waterLine){
   float gap=(y-surfaceLine[x])*field/W;
   float t=sm(-.014f,.002f,gap);
   float light=shaft(sx,sy);
   float a=bell(gap*1.436f);
   V deep=V(.006,.068,.116)+V(.024,.307,.314)*bell(gap*.269f)+V(.098,.328,.295)*light;
   if(gap>-.114f){
    float r=noise(sx*11+T*.842f,gap*6.43f-T);
    float g=noise(sx*21-T*.411f+1.81f*r,gap*21.431f-T);
    float w=.56f*r+.44f*g;
    deep+=V(.173,.544,.492)*((.211f+.721f*w)*a);
    deep+=V(.118,.353,.319)*sm(.37,.69,w)*(.087f+.487f*bell(gap*.68f));
    deep+=V(.073,.164,.149)*sm(.283,.763,r)*bell(gap*.584f);
    if(waterLine&&gap<.65f){
     V ref=back(sx+.049f*g,-.412f+.292f*w);
     V col=mix(ref,V(.237,.83,.797),.046f+.66f*sm(.33f,.829f,w));
     deep=mix(deep,col,sm(.341f,.102f,gap));
     deep+=V(.91,1,.931)*(bell((gap-.015f)*115)*(.16f+.64f*g)+.41f*bell((gap-.062f-.064f*r)*63));
     deep+=V(.636,.962,.95)*sm(.61f,.84f,w)*bell(gap*3.59f);
    }
    bg=mix(bg,deep,t);
   }
   bg+=V(1,.964,.801)*(bell((gap+.006f)*70)*(.185f+.387f*light));
  }
  framebuffer[x+y*W]={bg,1e4f,0};
 }
}
float blob(float x,float z,float x0,float z0,float rx,float rz,float s){
 return sm(1.17f,.781f,sq((x-x0)/rx)+sq((z-z0)/rz)+s);
}
V shadeFish(V p,V l,V n,V d,Surface mat,float u,float v,V bg){
 float x=l.x,z=l.z,y=abs(l.y);
 V R=reflect(d,n);float face=sat(-dot(d,n)),fres=sq(1-face);
 float k=sat(dot(n,key)),m=sat(dot(n,source)),r=sat(dot(n,rim));
 if(mat==EYE){
  float a=v*tau,b=sinf(.0003f+u*1.76f);
  float fx=b*cosf(a)-.051f*sinf(T*2.15f),fy=b*sinf(a)-.024f*sinf(T*.961f);
  float rad=sqrtf(fx*fx+fy*fy),q=atan2f(fy,fx);
  float st=.43f*noise(81*q,8*rad)+.34f*noise(21*q,4*rad)+.23f*noise(9*q,6*rad);
  V iris=mix({.19,.103,.015},{1,.771,.275},sm(.19f,.8f,st));
  iris=mix(iris,V(.363,.819,.882),.82f*sm(-.27,.45,fy)*(.46f+st));
  iris=iris*(.69f+.45f*sm(.48f,-.69f,fy))*(1-.83f*sm(.839f,.977f,rad));
  iris+=V(.92,.837,.597)*(.98f*bell((rad-.687f)*42)+.47f*bell((rad-.852f)*41));
  V c=mix({.003,.009,.023},iris,sm(.613,.662,rad));
  float env=sm(.13,.21,R.z+.082f*sinf(R.x*10)+.071f*sinf(14*R.y));
  c+=mix(V(.017,.036,.047),V(.212,.416,.525),env)*(.38f+.52f*noise(8*R.x,7*R.y));
  c+=V(.85,.96,1)*(.36f*bell((R.z-.58f-.037f*sinf(12*R.x))*16)*sm(.1,.6,-R.x)+2.22f*shine(R,key,114)+1.4f*shine(R,source,43));
  c+=V(1,.843,.419)*shine(R,norm(key+right0*.209f-upward*.212f),258);
  return c+V(.29,.592,.51)*fres;
 }
 float a=noise(6.3f*x+1.47f*y,8.7f*z-1.23f*y),b=noise(23*x+y*5.2f,24*z-3*y),s=noise(103*x-y*12,114*z+y*31);
 float grain=noise(269*x+21*y,239*z-41*y);
 float pat=.42f*a+.31f*b+.19f*s+.08f*grain;
 float fleck=.5f*noise(35*x,34*z)+.27f*s+.23f*grain;
 float ca=1;
 if(mat==TAIL||mat==PECTORAL||mat==FIN||mat==GONOPODIUM){
  float cnt=mat==TAIL?19:mat==FIN?11:12;
  float tr=v*cnt+.064f*sinf(u*6.21f+v*3.4f);
  float rib=stripe(tr,13.871f),thin=stripe(2*tr,10.64f)*sm(.24f,.75f,u);
  float edge=sm(.927f,.996f,u)+sm(.041f,.002f,min(v,1-v));
  float dark=mat==TAIL?blob(u,v,.44f,.642f,.086f,.107f,(pat-.5f)*1.3f)+blob(u,v,.696f,.319f,.061f,.063f,(pat-.5f)*1.2f):0;
  float orange=mat==TAIL?blob(u,v,.416f,.315f,.266f,.114f,pat-.5f)+blob(u,v,.74f,.781f,.19f,.082f,pat-.5f):0;
  V col=mix({.089,.224,.252},{.391,.595,.736},.24f+.384f*pat+.322f*u);
  col=mix(col,V(1,.38,.032),orange);
  col+=V(.534,.786,.986)*(.246f*thin+.411f*rib)+V(1,.83,.541)*(.366f*edge+.26f*rib);
  col+=V(.312,.466,.37)*shine(R,key,20);
  col=mix(col,V(.012,.023,.047),sat(dark));
  float opacity=.35f+.42f*rib+.24f*thin+.33f*edge+.76f*sat(dark+orange);
  if(mat==PECTORAL){opacity+=.21f;col+=V(.111,.148,.178)*(1.01f-u*.714f);}
  if(mat==GONOPODIUM){opacity=.86f;col=V(.687,.491,.24)*(.47f+.44f*pat);}
  return mix(bg,col,sat(opacity));
 }
 if(mat==CREASE||mat==NOSTRIL)return V(.026,.017,.031)+V(.249,.219,.153)*fres;
 if(mat==LIP)return V(.778,.501,.187)*(.58f+.48f*k)+V(.39,.507,.488)*fres;
 // Structural blue and violet change with the view. Melanin and orange
 // pigment remain fixed in local coordinates across the entire stroke.
 float row=(z+.126f*y-.019f*sinf(x*1.71f))*11.98f;
 float q=fract(row)-.5f,col=(x+.019f*a)*9.81f+floorf(row)*.5f+1.18f*q*q;
 float edge=stripe(col,9.78f),ridge=stripe(col-.157f,8.97f);
 float chance=rand1(unsigned(39044+int(floorf(row))*667+int(floorf(col))));
 float bands=sm(1.18f,.76f,x);
 float tint=.5f+.5f*sinf(20.37f*face+3.46f*x+4.72f*z+.8f*(2*pat-1));
 float top=sm(.046f,.432f,z+.14f*(pat-.5f));
 V silver=mix({.078,.264,.478},{.287,.716,.697},.03f+.667f*pat+.379f*tint);
 silver=mix(silver,V(.534,.432,.787),.466f*sm(.53,.95,tint));
 V base=mix(silver,mix({.114,.144,.139},{.676,.518,.172},sm(.29,.77,pat)),top);
 base=mix(base,V(.541,.452,.261),.76f*sm(-.136f,-.52f,z));
 float j=(pat-.5f)*1.31f+.121f*sinf(31*x-12*z)+.072f*sinf(47*z+19*x);
 float orange=blob(x,z-.16f*x,.792f,-.079f,.294f,.147f,j)+blob(x,z+.082f*x,-.237f,.135f,.468f,.128f,j)
             +blob(x,z,-1.454f,-.037f,.325f,.093f,j)+blob(x,z,-2.047f,.101f,.135f,.092f,j);
 float ink=blob(x,z,.341f,-.093f,.154f,.137f,j)+blob(x,z,-.873f,.067f,.126f,.107f,j)+blob(x,z,-2.067f,-.061f,.123f,.092f,j);
 float blue=blob(x,z,.108f,.016f,.271f,.147f,j)+blob(x,z,-.963f,.013f,.345f,.208f,j)+blob(x,z,-1.817f,-.031f,.268f,.171f,j);
 base=mix(base,V(.015,.599,.936),sat(blue)*(.75f+.23f*tint));
 base=mix(base,mix({.896,.108,.011},{1.223,.635,.019},sm(.21,.777,pat)),sat(orange));
 base=mix(base,V(.014,.019,.036)*(.51f+.45f*pat),sat(ink));
 base=base*(1+bands*(-.286f*edge+.114f*ridge+.182f*(chance-.5f)));
 float gran=sm(.637f,.931f,fleck);
 base+=V(.38,.281,.151)*gran;
 if(x>1.1f){
  V cheek=mix({.164,.234,.266},{.821,.679,.348},sm(.155,.749,pat));
  cheek+=V(.36,.571,.735)*sm(.03,-.21,z)*(.31f+.46f*tint);
  base=mix(base,cheek,sm(1.035,1.437,x));
  if(mat==GILL){
   base=mix(base,V(.633,.253,.194),.627f*blob(x,z-.31f*(x-1.32f),1.37f,-.086f,.159f,.136f,j*1.382f));
   base+=V(.491,.748,.998)*bell((v-.027f)*27)*(.36f+.57f*pat);
   base=base*(1-.187f*bell((v-.54f+.14f*u)*31));
  }
  if(mat==IRIS){
   base+=V(.573,.764,.873)*bell((u-.264f)*11)*(.226f+.92f*fleck);
   base=base*(.53f+.47f*u);
  }
  base=base*(1-.867f*bell((x-1.105f-.55f*sq(z-.079f))*33)*sm(.397,.258,abs(z)));
 }
 float gloss=21+48*s;
 float metallic=.46f+.61f*pat+.44f*bands*(ridge-.66f*edge);
 V shade=base*(V(.415,.403,.387)+V(.648,.609,.584)*k+V(.863,.94,.787)*(.46f*m));
 float shine0=.48f*shine(R,key,gloss)+.97f*shine(R,source,gloss)+.85f*shine(R,rim,gloss*1.14f);
 ca=caustic(p.x,p.y,p.z);
 shade+=V(.76,.968,.913)*(metallic*(shine0+.24f*sm(.49,.92,R.z)+.38f*fres));
 shade+=V(.793,.922,.978)*((.132f+metallic*.213f)*gran+.063f*s+.171f*fres);
 shade+=V(.647,.974,1)*(.371f*bands*ridge*sm(.642,.93,chance));
 if(p.z<0)shade+=V(.68,.95,.828)*(ca*(.083f+.443f*sm(.14,.58,n.z)));
 else shade+=V(.811,.946,.978)*(.673f*shine(R,key,127)+.061f*r);
 return shade*(1-.797f*sat(ink));
}
V material(V p,V l,V n,V d,Surface mat,float u,float v,V bg,float depth){
 if(dot(n,d)>0)n=-n;
 if(mat<=GONOPODIUM){
  V col=shadeFish(p,l,n,d,mat,u,v,bg);
  if(waterLine){
   float wet=sm(.061f,-.062f,p.z);
   col=mix(col,col*V(.893,.969,.994)+V(.004,.045,.066),wet);
   col+=V(.409,.762,.815)*bell(p.z*34.f);
  }
  return col;
 }
 if(mat==DROP||mat==SPRAY){
  float f=sat(-dot(d,n)),fres=sq(1-f),eta=.751f;
  V R=reflect(d,n),T0=d*eta+n*(eta*f-sqrtf(1-eta*eta*(1-f*f)));
  V out=T0;
  if(mat==DROP){
   V far=norm(n-T0*(2*dot(n,T0)));
   out=T0/eta+far*(f-dot(far,T0)/eta);
  }
  V ref=sky(R),trans=sky(out);
  V col=mix(trans,ref,.128f+.82f*fres);
  col+=V(.924,.988,1)*(2.33f*shine(R,key,46)+1.08f*shine(R,rim,27)+.712f*shine(R,source,56));
  col+=V(.469,.731,.747)*(.372f*shine(R,-key,31)+.396f*fres+.111f*sm(.12,.87,n.z));
  return mix(bg,col,sat((mat==DROP?.748f:.27f)+.664f*fres+.34f*shine(R,key,46)));
 }
 float k=sat(dot(n,source)),q=sat(dot(n,key));
 V c;
 if(mat==SAND){
  float q=noise(p.x*3,p.y*3);
  return V(.071,.117,.127)*(.61f+.81f*q)+V(.154,.173,.108)*(q*noise(p.x*12,p.y*11));
 }
 if(mat==ROCK){
  float a=noise(p.x*2.7f+p.z,p.y*3.1f+p.z);
  float b=noise(p.x*16,p.y*18-p.z*22),f=noise(p.y*79+p.z*4,p.x*81);
  V stone=mix({.091,.127,.148},{.499,.354,.217},sm(.08,.72,u));
  stone=mix(stone,V(.29,.347,.378),sm(.64,.93,u));
  stone=stone*(.54f+.39f*a+.27f*b+.25f*f);
  if(p.z>0)stone=mix(stone,V(.116,.271,.019)*(.641f+.857f*b),sm(.25,.65,a+.51f*n.z-.21f));
  float ca=caustic(p.x,p.y,p.z),light=sat(k+.21f*a);
  c=stone*(V(.27,.46,.54)+V(.911,.949,.725)*((.588f+ca*1.14f)*light));
  c+=V(.485,.629,.54)*shine(reflect(d,n),source,18)*(.162f+.91f*ca);
  if(p.z<0&&mode==STREAM)c=mix(c,bg,.32f+.68f*sm(.016f,-.155f,p.z));
 }else if(mat==STEM)c=V(.269,.365,.061)*(.471f+k);
 else if(mat==LEAF){
  float b=abs(v-.5f),j=noise(u*13+2*b,v*11);
  float branch=stripe(10.38f*u-1.583f*b+.364f*b*b,12);
  float veins=branch*.32f+.68f*bell(b*72.56f);
  c=mix({.019,.098,.039},{.227,.474,.061},sat(.41f*l.x+.35f*j+.21f*u+.11f*branch));
  c=c*(.731f+.55f*q+.971f*k)+V(.378,.381,.036)*veins;
  c+=V(.169,.281,.036)*sm(.447,.54,b);
  if(mode!=STREAM)c=c*V(.67,.894,.916)+V(.006,.049,.043);
 }else{
  float a=noise(v*12.69f+u*1.32f,u*7.31f-T*8.01f);
  float b=noise(v*24.75f,u*19.4f-T*18.77f);
  c=mix({.168,.335,.37},{1.03,1.249,1.134},.53f*a+.317f*b+.101f*u);
  if(mat==FALLS)c=mix(bg,c,.58f+.368f*sm(.09,.84,a));
 }
 float mist=sm(focus-2,focus+13,depth);
 if(mode==STREAM)mist*=.611f;
 return mix(c,mode==STREAM?V(.024,.218,.173):V(.008,.144,.172),(.11f+.451f*mist));
}
struct Triangle {
 int i;
 int x0,x1,y0,y1;
 float a,b,c,d;
};
void render(){
 // Bin triangles into independent horizontal strips for deterministic parallel
 // coverage. Perspective-correct interpolants keep markings attached to skin.
 const int size=24;
 vector<vector<Triangle>> strips((H+size-1)/size);
 for(int i=0;i<(int)ts.size();i++){
  Tri t=ts[i];V A=vs[t.a].q,B=vs[t.b].q,C=vs[t.c].q;
  if(min(A.z,min(B.z,C.z))<.2f)continue;
  int lx=max(0,(int)floorf(min(A.x,min(B.x,C.x)))),rx=min(W-1,(int)floorf(max(A.x,max(B.x,C.x))));
  int ly=max(0,(int)floorf(min(A.y,min(B.y,C.y)))),ry=min(H-1,(int)floorf(max(A.y,max(B.y,C.y))));
  if(lx>rx||ly>ry)continue;
  float det=(B.x-A.x)*(C.y-A.y)-(B.y-A.y)*(C.x-A.x);
  if(fabsf(det)<.00001f)continue;
  Triangle e{i,lx,rx,ly,ry,(C.y-A.y)/det,(A.x-C.x)/det,(A.y-B.y)/det,(B.x-A.x)/det};
  for(int s=ly/size;s<=ry/size;s++)strips[s].push_back(e);
 }
 #pragma omp parallel for schedule(dynamic,1)
 for(int s=0;s<(int)strips.size();s++){
  for(auto &e:strips[s]){
   Tri t=ts[e.i];const Node &A=vs[t.a],&B=vs[t.b],&C=vs[t.c];
   int lo=max(e.y0,size*s),hi=min(e.y1,size*s+size-1);
   const float ia=1/A.q.z,ib=1/B.q.z,ic=1/C.q.z;
   for(int y=lo;y<=hi;y++){
    float my=y+.5f-A.q.y;
    for(int x=e.x0;x<=e.x1;x++){
     float mx=x+.5f-A.q.x;
     float b=mx*e.a+my*e.b,c=mx*e.c+my*e.d,a=1-b-c;
     if(min(a,min(b,c))<-.00001f)continue;
     float depth=1/(a*ia+b*ib+c*ic);Pixel &pix=framebuffer[y*W+x];
     if(depth>pix.z)continue;
     a*=ia*depth;b*=ib*depth;c*=ic*depth;
     V n=norm(A.n*a+B.n*b+C.n*c);
     V p=A.p*a+B.p*b+C.p*c,l=A.st*a+B.st*b+C.st*c;
     float u=A.u*a+B.u*b+C.u*c,v=A.v*a+B.v*b+C.v*c;
     V d=norm(p-lens);
     pix.rgb=material(p,l,n,d,t.mat,u,v,pix.rgb,depth);
     pix.z=depth;
     float radius=fabsf(1-focus/depth)*W/field;
     if(t.mat<=GONOPODIUM)pix.blur=min(radius*.057f,W*.0056f);
     else if(t.mat==DROP||t.mat==SPRAY)pix.blur=min(radius*.113f,W*.0135f);
     else pix.blur=min(radius*.331f+(mode==STREAM?.00129f:.0063f)*W,.026f*W);
    }
   }
  }
 }
}
void depthPass(){
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int k=x+y*W;Pixel p=framebuffer[k];V c=p.rgb;
  float r=p.blur;
  if(r>.63f){
   int samples=r<2.1f?6:r<5.7f?9:13;float sum=1;
   float a=rand1(k*737)*tau;
   float s=sinf(a),f=cosf(a);
   for(int j=0;j<samples;j++){
    float u=sqrtf((j+.422f)/samples);
    int xx=min(W-1,max(0,int(x+.5f+f*u*r))),yy=min(H-1,max(0,int(y+.5f+s*u*r)));
    float h=f;f=f*(-.737369f)-s*.67549f;s=s*(-.737369f)+h*.67549f;
    const Pixel &t=framebuffer[xx+yy*W];
    if(t.z<p.z&&t.blur+.44f<r*u)continue;
    sum+=1;c+=t.rgb;
   }
   c=c/sum;
  }
  result[k]=c;
 }
}
void plankton(){
 if(!wetPlate&&!waterLine)return;
 for(int i=0;i<2366;i++){
  unsigned k=i*167;float u=rand1(k+2),v=rand1(k+455),d=rand1(k+9);
  float z=.18f+d*1.8f;
  float px=fract(u+T*(mode==PORTRAIT||mode==RETURN?-.052f:-.009f)/z+.022f*sinf(1.48f*T+u*31)/z+.12f*camYaw/z);
  float py=fract(v+T*(rand1(k+33)-.76f)*.018f/z+.016f*cosf(.79f*T+43*d));
  int x=px*W,y=py*H;if(x<1||x>=W||y<1||y>=H)continue;
  if(framebuffer[x+y*W].z<z*focus||(waterLine&&y<surfaceLine[x]))continue;
  float glow=sq(rand1(k+672))*(.36f+.64f*sq(cosf(T*1.6f+d*61+v*87)));
  float r=(.32f+.62f*rand1(k+14)+.51f*sq(z-1)+.72f*sq(sq(1/z*.41f)))*W/720.f;
  int lim=1+int(2*r);float scale=(.57f*glow+.042f)*min(1.f,.88f/r);
  V col=mix({.79,.98,1},{1,.866,.376},sq(rand1(k+711)))*scale;
  for(int j=max(0,y-lim);j<min(H,y+lim);j++)for(int l=max(0,x-lim);l<min(W,x+lim);l++){
    float q=sq((l+.5f-px*W)/r)+sq((j+.5f-py*H)/r);
    result[l+j*W]+=col*(.71f*expf(-q)+.24f*sm(2,.67f,q));
  }
 }
}
void encode(vector<unsigned char> &out,int frame){
 #pragma omp parallel for schedule(static)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int k=x+y*W;float px=(x+.5f-W*.5f)/W,py=(y+.5f-H*.5f)/W;
  V c=result[k];
  float shine=bell((px+.179f)*3.58f)*bell((py+.807f)*4.37f);
  c+=V(.984,.893,.62)*shine*(.174f+.33f*(mode==STREAM||mode==FLIGHT));
  if(mode==STREAM)c+=V(.721,.944,.61)*(.168f*shaft(px,py));
  c=c*V(1.043f,1.019f,1.047f);
  float dark=1-.446f*sm(.356f,1.18f,sqrtf(sq(px*1.23f)+sq(py)));
  c=c*dark;
  float grain=(rand1(k+737*frame)-.5f)*.011f;
  auto byte=[&](float q){q=q<.72f?q:.72f+.28f*(1-expf(-3.57f*(q-.72f)));return (unsigned char)(sat(q+grain)*255.99f);};
  out[k*3]=byte(c.x);out[k*3+1]=byte(c.y);out[k*3+2]=byte(c.z);
 }
}
int film(int argc,char** argv){
 if(argc!=7)return 2;
 string scene=argv[1];
 W=atoi(argv[2]);H=atoi(argv[3]);
 int first=atoi(argv[4]),count=atoi(argv[5]),total=atoi(argv[6]);
 if(W<1||H<1||W>4096||H>4096||first<0||count<1||total<1||count>total||first>total-count)return 2;
 int index=0;
 while(index<11&&scene!=names[index])++index;
 if(index>=11)return 3;
 mode=Mode(index);setup(0);
 framebuffer.resize(W*H);result.resize(W*H);surfaceLine.resize(W);
 vector<unsigned char> pixels(W*H*3);
 backdrop();
 for(int k=first;k<first+count;k++){
  vs.clear();ts.clear();setup((k+.5f)/total);
  if(habitat)decorate();
  if(mode!=STREAM)sizeFish();
  if(splash>0)jet();
  illuminate();render();depthPass();plankton();encode(pixels,k);
  if(fwrite(pixels.data(),1,pixels.size(),stdout)!=pixels.size())return 4;
 }
 return 0;
}
} // namespace river
int main(int argc,char** argv){return river::film(argc,argv);}
