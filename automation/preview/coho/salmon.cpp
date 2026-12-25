#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
struct V {
 float x,y,z;
 V(float a=0):x(a),y(a),z(a){} V(float a,float b,float c):x(a),y(b),z(c){}
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator-()const{return {-x,-y,-z};}
 V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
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
V mix(V a,V b,float u){return a+(b-a)*u;}
V rot(V p,V a,float r){return p*cosf(r)+cross(a,p)*sinf(r)+a*dot(a,p)*(1-cosf(r));}
V rz(V x,float a){return rot(x,{0,0,1},a);}
V ry(V x,float a){return rot(x,{0,1,0},a);}
V rx(V x,float a){return rot(x,{1,0,0},a);}
unsigned hash1(unsigned x){x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; return x^(x>>16);}
float rand1(unsigned i){return (hash1(i)&0xffffff)*5.96046448e-8f;}
float noise(float x,float y) {
 int i=floorf(x),j=floorf(y);float a=sm(0,1,x-i),b=sm(0,1,y-j); unsigned k=i+8191*j;
 return (1-b)*((1-a)*rand1(k)+a*rand1(k+1))+b*((1-a)*rand1(k+8191)+a*rand1(k+8192));
}
struct alignas(16) Ray{
 V o;float near;
 V d;float time;
 float far;unsigned mask,id,flags;
 V ng;float u,v; unsigned prim,geom,extra[40];
 Ray(V o,V d,float far=1000):o(o),near(.0005),d(d),time(0),far(far),mask(~0u),id(0),flags(0),geom(~0u){}
};
extern "C" {
void* rtcNewDevice(const char*);void* rtcNewScene(void*);void* rtcNewGeometry(void*,int);
void* rtcSetNewGeometryBuffer(void*,int,unsigned,int,size_t,size_t);
void rtcCommitGeometry(void*);unsigned rtcAttachGeometry(void*,void*);
void rtcReleaseGeometry(void*);void rtcCommitScene(void*);void rtcReleaseScene(void*);
void rtcIntersect1(void*, Ray*,void*); void rtcOccluded1(void*,Ray*,void*);
int rtcGetDeviceError(void*);
}
void *dev,*scene;
enum {SKIN,TOP,BOT,GILL,MAXIL,LIP,TOOTH,EYE,NARES,TAIL,FIN,BACK,PIKE,BED,STONE,IRIS,PLUME};
struct Vertex{V p,n;float a=0,b=0;V local;};
struct Tri{unsigned x,y,z,mat;};
vector<Vertex> vs; vector<Tri> ts;
void build(){
 scene=rtcNewScene(dev);void* geo=rtcNewGeometry(dev,0);
 V* p=(V*)rtcSetNewGeometryBuffer(geo,1,0,0x9003,12,vs.size());
 int* ix=(int*)rtcSetNewGeometryBuffer(geo,0,0,0x5003,12,ts.size());
 if(!p||!ix){fprintf(stderr,"error %d\n",rtcGetDeviceError(dev));exit(2);}
 for(size_t i=0;i<vs.size();i++)p[i]=vs[i].p;
 for(auto& a:ts){*ix++=a.x;*ix++=a.y;*ix++=a.z;}
 rtcCommitGeometry(geo);rtcAttachGeometry(scene,geo);rtcReleaseGeometry(geo);rtcCommitScene(scene);
 if(auto e=rtcGetDeviceError(dev)){fprintf(stderr,"err %d\n",e);exit(3);}
}
template<typename F> void mesh(unsigned n,unsigned m,unsigned mat,F fn){
 unsigned offset=vs.size();
 for(unsigned i=0;i<=n;i++)for(unsigned j=0;j<=m;j++){
  float u=float(i)/n,v=float(j)/m;vs.push_back(fn(u,v));
  if(i&&j){unsigned k=offset+i*(m+1)+j;ts.push_back({k-m-2,k-m-1,k,mat});ts.push_back({k-m-2,k,k-1,mat});}
 }
}
float time0,phase,beat,breath,turn,stroke,offsetX,focus,width,lens,camYaw,camElev,shotT;
int shot;
V target,forward0,right0,upward,eye0,sun;
float ler(float x,float y,float a){return x+(y-x)*a;}
float waves(float x){return sinf(phase+2.17f*x+.17f*cosf(.8f*x))*(.047f+.038f*sq(x-1.08f))+.024f*x*cosf(phase);}
V swim(V p){
 float x=p.x;
 float z=waves(x),a=(waves(x+.03f)-waves(x-.03f))/.06f;
 float ang=.043f*sinf(phase-.9f)+.04f*sinf(phase*.41f);
 float yy=p.y*cosf(ang)-p.z*sinf(ang),zz=p.z*cosf(ang)+p.y*sinf(ang);
 float f=1/sqrtf(1+sq(a)),tx=x+.055f*sq(a)*sm(0,-2.8,x);
 return V(tx-yy*a*f+offsetX,z+yy*f,zz+.088f*sinf(time0*2.7f)+.024f*x*cosf(time0*3.17f)+.048f*sinf(time0*1.5f));
}
template<typename F> void fishmesh(int n,int m,int mat,F fn,bool around=false){
 int start=vs.size();
 mesh(n,m,mat,[&](float u,float v){V p=fn(u,v);return Vertex{swim(p),V(0),u,v,p};});
 for(int i=0;i<=n;i++)for(int j=0;j<=m;j++){
  int k=start+i*(m+1)+j;
  V a=vs[k+(i<n?m+1:0)].p-vs[k-(i>0?m+1:0)].p;
  V b=vs[k+(j<m?1:around?1-m:0)].p-vs[k+(j>0?-1:around?m-1:0)].p;
  vs[k].n=norm(cross(a,b));
 }
}
struct Cross{float x,top,bot,beam;};
V section(const vector<Cross>& points,float x){
 int j=1;while(j+1<points.size()&&x>points[j].x)++j;
 auto get=[&](int i){auto &s=points[i];return V(s.top,s.bot,s.beam);};
 int l=max(0,j-2),r=min((int)points.size()-1,j+1);
 float dt=points[j].x-points[j-1].x,t=sat((x-points[j-1].x)/dt);
 V A=get(j-1),B=get(j),C=(B-get(l))*dt/(points[j].x-points[l].x),D=(get(r)-A)*dt/(points[r].x-points[j-1].x);
 return mix(A,B,t*t*(3-2*t))+C*(t*sq(1-t))-D*((1-t)*t*t);
}
const vector<Cross> fusel={
 {-2.63,.036,-.02,.015},{-2.52,.185,-.17,.063},{-2.32,.224,-.215,.096},{-2.1,.234,-.223,.13},{-1.82,.285,-.253,.166},
 {-1.35,.416,-.352,.224},{-.63,.605,-.526,.317},{.07,.765,-.62,.407},{.68,.784,-.656,.451},{1.08,.72,-.618,.449},
 {1.38,.643,-.558,.416},{1.66,.58,-.509,.395},{1.98,.516,-.448,.354},{2.15,.491,-.369,.322},{2.26,.439,-.272,.275},
 {2.35,.362,-.138,.19},{2.39,.279,.043,.09},{2.41,.2,.125,.02}};
const vector<Cross> upper={
 {2.05,.498,-.107,.306},{2.20,.49,-.02,.301},{2.36,.485,.093,.259},{2.52,.475,.205,.226},{2.67,.448,.225,.189},
 {2.8,.402,.163,.148},{2.912,.31,.053,.108},{2.973,.218,.048,.077},{2.994,.148,.113,.016}};
const vector<Cross> lower={
 {1.82,-.18,-.399,.261},{2.05,-.187,-.402,.276},{2.29,-.15,-.351,.255},{2.51,-.043,-.283,.218},{2.69,.042,-.16,.167},
 {2.785,.096,-.103,.121},{2.83,.114,-.013,.09},{2.853,.077,.042,.016}};
float gape(float x){return (-.063f+.067f*breath)*sm(1.86,2.9,x);}
float beam(float x,float z){
 V a=section(fusel,x);float d=sat((z-a.y)/(a.x-a.y));
 return a.z*sqrtf(max(0.f,4*d*(1-d)));
}
void spindle(const vector<Cross>& p,int mat,int count){
 fishmesh(count,88,mat,[&](float u,float v){
  float x=ler(p.front().x,p.back().x,u);V s=section(p,x);
  float ca=cosf(v*tau),sa=sinf(v*tau),z=ler(s.y,s.x,.5f+.5f*sa),y=ca*s.z;
  if(mat==BOT)z-=gape(x);
  if(mat==SKIN&&x>1.13&&x<1.62)y*=1-.068f*expf(-sq((x-1.36f-.15f*sq(z-.1f))*21));
  return V(x,y,z);
 },true);
}
void ocular(float k){
 float x0=2.14,z0=.177;
 V c={x0,k*beam(x0,z0),z0};
 auto O=[&,k](V p){V q=rz(rx(p,k*.212),-k*.191);return c+q;};
 fishmesh(28,92,EYE,[&](float u,float v){
  float a=u*1.83f,b=v*tau,r=.115f*sinf(a);
  return O({r*cosf(b),k*(.073f*cosf(a)+.002f),r*sinf(b)});
 },true);
 fishmesh(18,96,IRIS,[&](float u,float v){
  float a=v*tau,r=.098f+u*.077f;
  V p=O({r*cosf(a)*(1+.19f*u),k*(.033f+.008f*sinf(PI*u*1.8f)-.042f*u*u),r*sinf(a)*(.963f+.063f*u)});
  p.y=ler(p.y,k*(beam(p.x,p.z)-.002f),sm(.37,.99,u));return p;
 },true);
 fishmesh(18,36,NARES,[&](float u,float v){
  float a=u*PI,b=v*tau;
  return V(2.435f+.024f*sinf(b)*sinf(a),k*(.218f+.023f*cosf(a)),.346f+.044f*cosf(b)*sinf(a));
 },true);
 // Operculum folds that open and close with the branchial pump.
 fishmesh(62,34,GILL,[&](float u,float v){
  float z=.48-1.00*u,curve=1.36+.32f*sq((u-.47f)*1.95f);
  float x=ler(curve,1.98f-.11f*sq((u-.5f)*2),v);
  float h=(.033f+.059f*breath)*powf(1-v,2)*powf(sinf(PI*sat(u))+.00001f,.55f);
  return V(x,k*(beam(x,z)+h-.008f+.011f*sinf(PI*v)),z);
 });
 fishmesh(58,30,MAXIL,[&](float u,float v){
  float x=1.95f+.612f*u,z=-.181f+.432f*powf(u,1.32f),w=.101f*powf(max(0.f,sinf(PI*u)),.41f);
  float y=ler(.299f,.212f,u)+.044f*sinf(u*PI);
  return V(x,k*(y+.032f*cosf(tau*v)),z+w*sinf(tau*v));
 },true);
 for(int j=0;j<2;j++)fishmesh(45,12,LIP,[&](float u,float v){
  float x=ler(2.19,j?2.795f:2.895f,u);
  V a=section(j?lower:upper,x);
  float y=(j?.24f:.17f)*a.z,z=j?a.x-gape(x)-.006f:a.y+.006f;
  return V(x,k*(y+.012f*cosf(v*tau)),z+.013f*sinf(v*tau));
 },true);
 for(int j=0;j<17;j++){
  bool bot=j%2;float x0=2.29f+j*.0305f+.007f*rand1(j);
  V a=section(bot?lower:upper,x0);
  float y=.24f*a.z,z=bot?a.x-gape(x0)-.017f:a.y+.014f;
  fishmesh(3,8,TOOTH,[&](float u,float v){
    return V(x0-.018f*u+.013f*(1-u)*cosf(tau*v),k*(y+.012f*(1-u)*sinf(tau*v)),z+u*(bot?1:-1)*(.029f+.025f*rand1(j+31)));
  },true);
 }
}
void fins(){
 // Fan-shaped tail, with a notched trailing edge and travelling rays.
 fishmesh(54,73,TAIL,[](float u,float v){
  float b=2*v-1,f=sin(PI*.5*b);
  float tip=-3.289f-.283f*sq(b)+.068f*powf(b,14)+.008f*sinf(v*56);
  float x=ler(-2.234f-.15f*b*b,tip,u);
  float z=ler(.125f*b,.602f*b-.019f*b*b,u)+.043f*b*sinf(u*PI*.72f);
  return V(x,.061f*sinf(v*PI)*u+.17f*sin(phase-5.67f)*sq(u),z);
 });
 fishmesh(32,32,BACK,[](float u,float v){
  return V(ler(.36f-.91f*v,-.253f-.565f*v,u),.049f*u*cosf(phase-1.32f*v),ler(.681f-.177f*v,1.223f-.589f*v+.056f*sinf(4*v),u));
 });
 fishmesh(19,22,FIN,[](float u,float v){
  return V(-1.68f-.36f*v-.122f*u,.026f*u*cosf(phase-4.4f),.244f-.05f*v+u*(.07f+.126f*sinf(PI*v)));
 });
 fishmesh(28,26,FIN,[](float u,float v){
   return V(ler(-.98f-.557f*v,-1.59f-.249f*v,u),.092f*u*sinf(phase-2),ler(-.377f+.103f*v,-.736f+.341f*v,u));});
 for(float k:{-1.f,1.f}){
  fishmesh(34,30,PIKE,[&](float u,float v){
   float q=stroke+k*.14f+.53f*v;
   float x=ler(1.464f-.182f*v,.26f+.31f*v+.069f*sq(v),u);
   float y=ler(.319f+.024f*v,.866f+.121f*v+.123f*sinf(q),u);
   float z=ler(-.266f-.095f*v,-.421f-.379f*v+.161f*cosf(q),u)-.067f*sinf(PI*u);
   return V(x,k*y,z);});
  fishmesh(22,18,FIN,[&](float u,float v){
   return V(-.21f-.322f*v-.586f*u,k*(.086f+.282f*u+.061f*sinf(phase-2.6f)*u),-.543f+.082f*v+u*(-.425f+.23f*v+.05f*sinf(stroke)));
  });
 }
}
float bedz(float x,float y){return -2.96f+.38f*noise(.57*x,.63*y)+.19f*sinf(.42f*x-1.6f*y)+.18f*noise(1.7*x,y*1.6);}
void* terrain;vector<Vertex> tv;vector<Tri> tt;
void streambed(){
 mesh(170,165,BED,[&](float u,float v){
  float x=-15+u*44,y=-19+37*v;
  return Vertex{{x,y,bedz(x,y)},norm(V(.2f*sinf(x),.12f*cosf(4*x-3*y),1)),.0,.0,V(x,y,0)};
 });
 for(int k=0;k<2;k++){
  int count=k?5800:1900;
  for(int j=0;j<count;j++){
   int h=64169*k+2177*j;
   float x=rand1(h+64)*37-12,y=rand1(h+111)*28-14,z=bedz(x,y);
   float r=k?.085f+.191f*rand1(h+39):.216f+powf(rand1(h+15),2.f)*.78f;
   if(abs(y)<3.35&&x>-3&&x<17&&!k)r*=.89f;
   V base={x,y,z-r*(.09f+.202f*rand1(h+18))};
   V size=V(1,.54f+.44f*rand1(h+506),.53f+.38f*rand1(h+77))*r;
   float a=tau*rand1(h+741),b=(rand1(h+57)-.5f)*.827f;
   int res=k?5:9;
   mesh(res,2*res,STONE,[&](float u,float v){
    float tx=PI*(u-.5),ty=tau*v;
    V q={cosf(tx)*cosf(ty),cosf(tx)*sinf(ty),sinf(tx)};
    float w=.87f+.26f*noise(q.x*1.2f+q.y*2.9+x,q.z*2+q.y*y*.08f+y);
    V p=base+rz(ry(q*size*w,b),a);
    V n=norm(rz(ry(q*V(1,size.x/size.y,size.x/size.z),b),a));
    return Vertex{p,n,rand1(h+883),rand1(h+323),q};
   });
  }
 }
 build();terrain=scene;vs.swap(tv);ts.swap(tt);
}
void setup(int frame){
 vs.clear();ts.clear();
 time0=(frame+.19f)/24;shot=time0<4?0:time0<9?1:2;
 float t=time0-(shot==2?9:shot==1?4:0);shotT=t;
 phase=4.82f*time0+.353f*sinf(1.8f*time0)+.42f*sinf(.47f*time0);
 breath=.5f+.5f*sinf(6.78f*time0+.4f*sinf(3.8*time0));
 stroke=3.81f*time0+.81f*sinf(1.733*time0);
 offsetX=(shot==2?2.36f:1.75f)*t;
 if(shot==0){
  float f=sm(.16,3.98,t);
  float q=t/4;float yaw=.053f+.372f*f+.08f*sinf(t*1.43f);
  width=.665f+2.365f*f;
  focus=1.77f+3.16f*f;
  camYaw=yaw;camElev=-.046f+.135f*f;
  target=swim({2.113f-.321f*f,-.383f+.166f*f,.066f-.366f*f});
  lens=.049f+.053f*f;
 }else if(shot==1){
  float f=sm(.12,4.79,t);
  width=4.127f+3.87f*sm(.89,3.02,t);
  focus=7.02f+3.25f*f;
  camYaw=1.34f-1.446f*f+.074f*sinf(2.2*t);
  camElev=-.036f-.097f*sinf(PI*t*.232f);
  target=V(offsetX+1.268f-1.542f*f-.173f*sm(1.43f,2.53f,t),0,-.494f-.423f*f);
  lens=.121f;
 }else{
  float f=sm(0,4.97,t);
  camYaw=1.956f+1.721f*f+.071f*cosf(1.92f*t);
  camElev=.052f+.128f*sm(2.76,5,t);
  float dolly=sm(.02,2.77,t),out=sm(2.92,5.55,t);
  focus=8.09f-3.49f*dolly+4.4f*out;
  width=5.50f-2.46f*dolly+3.62f*out;
  float pan=sm(2.39,5.47,t);
  target=V(offsetX+1.04f+.751f*dolly-4.13f*pan,.166f*dolly,-.756f+.434f*dolly-.339f*out+1.062f*sm(4.09,5.06,t));
  lens=.148f-.061f*dolly+.066f*out;
 }
 forward0=norm({-sinf(camYaw)*cosf(camElev),cosf(camYaw)*cosf(camElev),sinf(camElev)});
 right0=norm(cross(forward0,V(0,0,1)));upward=cross(right0,forward0);
 eye0=target-forward0*focus;
 sun=norm(V(.48f*forward0.x-.365f*right0.x,.48f*forward0.y-.365f*right0.y,.89f));
 spindle(fusel,SKIN,139);spindle(upper,TOP,39);spindle(lower,BOT,47);
 ocular(-1);ocular(1);fins();build();
}
V reflect(V d,V n){return d-2*dot(n,d)*n;}
inline float glint(V d,V l,float p){return expf((dot(d,l)-1)*p);}
float caustic(float x,float y,float z,float t){
 x=1.64f*x+.69f*z;y=1.82f*y-.54f*z;
 float a=x+.49f*sinf(y*.94f+t*.88f)+.21f*cosf(3.1f*y-.97f*t+x+.42f);
 float b=y+.38f*sinf(.89f*x-1.29f*t)+.18f*cosf(2.71f*x+1.33f*t-.52f*y);
 float f=sinf(a*2.47f+.58f*t)+.87f*sinf(b*2.38f-.47f*t)+.36f*sinf(2.82f*a+2.17f*b-.13f*t);
 float g=cosf(.66f*a-.66f*b)+.52f*sinf(.87f*b+.42f*t);
 return (.14f+.86f*sm(-1.6f,.96f,g))*(.21f*expf(-sq(1.89*f))+.54f*expf(-sq(6.8f*f))+.26f*expf(-sq(19.2f*f)));
}
float streak(float x,float y){
 float c=.47f*noise(4*x,3*y)+.29f*noise(11*x,8*y)+.23f*noise(24.*x,27.*y);
 return .35f+.82f*sm(.12f,.75f,c);
}
V watery(V d,V p,float sx,float sy){
 float t=time0;
 V c;
 float wave=sinf(p.x*2.1-p.y*1.5+t*1.6)+.31f*sinf(3*p.x+6*p.y-2.93*t);
 float a=noise(.76*p.x+t*.37+.083*wave,.9*p.y);
 float b=noise(2.5*p.x-.49*t+.78*a,4.24*p.y+wave*.39);
 float fine=noise(7*p.x+1.9*b,10*p.y+.58*wave-t);
 float q=a*.46f+b*.39f+fine*.15f;
 float light=expf(-sq((sx+.207f)*1.77f)-sq((sy+.63f)*2.87f));
 float f=sm(.26,.64,q);
 c=mix({.022,.19,.243},{.42,.85,.77},f*.68f+.32f*sm(-.16f,.74f,d.z));
 c+=V(.78,.97,.86)*((.13f+.94f*sm(.41f,.77f,q))*light);
 c+=V(.72,.93,.91)*sm(.63,.78,q)*(.2f+.88f*light);
 c+=V(.42,.64,.59)*expf(-sq((q-.51f)*42))*.32f;
 return c;
}
V pebble(V p,V n,V l,float h,float a,int mat,V d){
 float m1=noise(p.x*4+1.3f*p.z,p.y*3.1f+p.z);
 float m2=noise(p.x*19,p.y*18-p.z*22),f=noise(p.y*79+p.z*4,p.x*81);
 float stripe=sm(.032f,.001f,fabsf(.53f*m1+.22f*m2+.12f*f-.46f));
 V col=mix({.105,.18,.191},{.59,.48,.317},sm(.08,.72,h));
 col=mix(col,V(.34,.436,.439),sm(.64,.93,h));
 col=mix(col,V(.58,.68,.67),.36f*stripe);
 col=col*(.54f+.39f*m1+.26f*m2+.25f*f);
 if(mat==BED)col=V(.144,.165,.118)*(.3f+.67f*m2+.57f*f);
 float ca=caustic(p.x,p.y,p.z,time0);
 float lgt=sat(dot(n,sun)+.21f*m1);
 float cavity=mat==BED?.61f:.55f+.45f*sm(-.63f,.73f,l.z);
 float shadow=expf(-sq((p.x-offsetX-.15f)*.42f)-sq((p.y+.52f)*.82f));
 float light=streak(p.x*.122f,p.y*.148f+.05f*time0);
 V c=col*(V(.27,.46,.54)+V(.84,.9,.72)*((.64f+ca*2.39f)*lgt*light));
 c+=V(.49,.61,.54)*glint(reflect(d,n),sun,34)*(.11f+.56f*ca);
 return c*cavity*(1-.59f*shadow)*1.17f;
}
float fract(float x){return x-floorf(x);}
float line(float x,float softness){return expf(-sq((fract(x+.5f)-.5f)/softness));}
float spots(float x,float z,float w){
 float a=x*w,b=z*w;int j=floorf(a),k=floorf(b);
 unsigned m=j*5819+k*13;
 float X=fract(a)-.23f-.54f*rand1(m),Y=fract(b)-.27f-.46f*rand1(m+3);
 float r=.093f+.143f*sq(rand1(m+4));
 return sm(r+.041f,r-.032f,sqrtf(X*X+1.47f*Y*Y))*sm(.12,.32,rand1(m+7));
}
V cuticle(V p,V l,V n,V d,int mat,float u,float v){
 float x=l.x,z=l.z,y=abs(l.y);
 V R=reflect(d,n);float front=sat(-dot(d,n)),fres=powf(1-front,2.3f);float t=time0;
 float ca=caustic(p.x,p.y,p.z,t);
 V key=norm(-forward0*.899f+V(0,0,.532f)-right0*.365f),warm=norm(V(.49f,.41f,.86f));
 float k=sat(dot(n,key)),m=sat(dot(n,sun)),r=sat(dot(n,warm));
 if(mat==EYE){
  float a=v*tau,b=sinf(u*1.83f);
  float fx=b*cosf(a)-.054f*sinf(t*2.73f),fy=b*sinf(a)-.031f*sinf(t*1.28f);
  float rad=sqrtf(fx*fx+fy*fy),q=atan2f(fy,fx);
  float st=.43f*noise(80*q,8*rad)+.34f*noise(17*q,4*rad)+.23f*noise(9*q,6*rad);
  float amb=expf(-sq((rad-.642f)*36));
  V iris=mix({.19,.103,.015},{.99,.759,.278},sm(.19f,.8f,st));
  iris=iris*(.67f+.66f*sm(.49,-.69,fy))*(1-.81f*sm(.777,.96,rad));
  iris+=V(.89,.73,.302)*(.91f*amb+.48f*expf(-sq((rad-.85f)*53)));
  V c=mix({.004,.016,.024},iris,sm(.593,.634,rad));
  float env=sm(.13,.21,R.z+.082f*sinf(R.x*10)+.071f*sinf(14*R.y));
  c+=mix(V(.017,.036,.047),V(.212,.416,.525),env)*(.38f+.52f*noise(8*R.x,7*R.y));
  c+=V(.85,.96,1)*(.36f*expf(-sq((R.z-.58f-.037f*sinf(12*R.x))*16))*sm(.1,.6,-R.x)+1.85f*glint(R,key,228)+.87f*glint(R,sun,43));
  c+=V(1,.843,.419)*glint(R,norm(key+right0*.193f-V(0,0,.18f)),460);
  return c+V(.29,.592,.51)*fres;
 }
 float a=noise(4.3f*x+1.47f*y,4.7f*z-1.23f*y),b=noise(13*x+y*5.2,12*z-3*y),s=noise(87*x-y*12,74*z+y*31);
 float grain=noise(254*x+21*y,239*z-41*y);
 float pat=.42f*a+.31f*b+.19f*s+.08f*grain;
 float fleck=.5f*noise(23*x,24*z)+.27f*s+.23f*grain;
 float bump=0;V base={.047,.082,.065};
 float spec=.48,gloss=48,bonus=0;
 if(mat==SKIN||mat==GILL||mat==TOP||mat==BOT||mat==MAXIL||mat==IRIS){
  float tz=z/(.23f+.47f*sm(-2.51f,.11f,x));
  float crown=sm(.19,.729,tz+(pat-.5f)*.54f);
  float lineZ=.014f+.029f*cosf(x*.97f);
  float shade=.68f+.35f*pat+.27f*s+.15f*grain;
  float mc=sm(1.32f,1.98f,x+.16f*(b-.5f));
  if(mat==GILL)mc=ler(.42f*sm(.31f,.91f,v),mc,sm(.71f,.938f,v));
  V top=mix({.038,.106,.114},{.317,.324,.14},sm(.21,.76,pat));
  V flank=mix({.385,.031,.048},{.918,.199,.113},sm(.16,.78,pat+.029f*sinf(x*12.7f+1.8f*z)));
  flank=mix(flank,V(.543,.337,.216),sm(-.28f,-.89f,tz));
  base=mix(flank,top,crown);
  float chin=sm(.337f,-.326f,z+.117f*pat);
  V face=mix(top,{.031,.037,.046},chin);
  float patch=sm(1.96f,1.61f,x+.28f*(pat-.5f))*sm(-.18f,.175f,z+(pat-.51f)*.54f)*sm(.57f,.217f,z);
  face=mix(face,V(.755,.144,.069),patch);
  face+=V(.433,.301,.083)*sm(.48f,.78f,fleck)*sm(.044f,.352f,z);
  base=mix(base,face,mc);
  if(mat==IRIS){
    base+=V(.412,.339,.156)*expf(-sq((u-.152f)*13))*(.37f+1.12f*fleck);
    base+=V(.126,.201,.233)*expf(-sq((u-.32f)*5));
    spec=.82f;
  }
  if(mat==MAXIL||mat==BOT||mat==TOP){
   base=mix(V(.042,.046,.039),top,.23f+.36f*sm(.19,.42,z))*shade;
   if(mat==MAXIL)base=base*.72f+V(.32,.23,.16)*expf(-sq((v-.22f)*28));
   if(mat==TOP)base=mix(face,base,sm(2.12f,2.48f,x));
  }
  if(mat==GILL){
   base=mix(base,V(.04,.035,.038),.79f*sm(.38,.78,u+.16f*(.5f-b)));
   base+=V(.563,.204,.085)*expf(-sq((v-.027f)*33));
   base=base*(.77f+.32f*sm(.99,.52,v))*(1-.45f*expf(-sq((v-.66f+.18f*u)*31)));
   base+=V(.23,.18,.082)*expf(-sq((v-.681f+.18f*u)*29));
  }
  float spot=spots(x,z+y*.23f,6.86f)*sm(.253f,.731f,tz)*sm(2.57f,1.32f,x);
  spot+=.74f*spots(x+.218f,z+.17f*y,11.31f)*sm(.59f,.99f,tz)*sm(2.31f,1.38f,x);
  base=mix(base,V(.007,.017,.024),sat(spot));spec*=1-.78f*sat(spot);bonus=sat(spot);
  if(mat==SKIN){
   float sf=sm(1.51f,1.24f,x);
   float row=(z+.126f*y-.019f*sinf(x*1.71f))*23.1f;
   float q=fract(row)-.5f,col=(x+.02f*a)*20.42f+floorf(row)*.5f+.96f*q*q;
   float edge=line(col,.105f), ridge=line(col-.123f,.113f);
   float glitter=rand1(floorf(row)*667+(int)floorf(col));
   bump=(ridge-.83f*edge)*sf;
   base=base*(1+sf*(-.27f*edge+.23f*ridge+.19f*(glitter-.5f)));
   base+=V(.297,.332,.231)*(sm(.787,1.,glitter)*sf*ridge);
   base=base*(1-.251f*sf*expf(-sq((z-lineZ)*77)));
   base+=V(.127,.099,.037)*(sf*expf(-sq((z-lineZ+.017f)*123)));
   base=base*(1-.77f*expf(-sq((x-1.345f-.31f*sq(z-.079f))*27))*sm(.554,.249,abs(z)));
  }
  float orb=sqrtf(sq((x-2.14f)*.84f)+sq(z-.177f));
  base=base*(1-.62f*sm(.221,.117,orb));
  base=base*shade;gloss=27+49*s;
 }else if(mat==IRIS||mat==NARES){
  base=mix(V(.025,.037,.041),V(.358,.376,.178),sm(.11,.39,u))* (.67f+.54f*pat);
  base+=V(.461,.343,.142)*expf(-sq((u-.224f)*13));
  if(mat==NARES)base=mix(V(.014),V(.641,.66,.49),sm(.24,.41,u));
 }else if(mat==LIP||mat==TOOTH){base=mat==LIP?V(.416,.468,.425):V(.59,.60,.512);spec=.34;}
 else{
  float q=v*(mat==TAIL?22:14)+.087f*sinf(u*4.2f+v*3);
  float rib=line(q,.11f),extra=line(q*2,.087f)*sm(.12,.77,u);
  base=mix({.174,.043,.028},{.042,.125,.139},u*.9f+pat*.21f);
  base+=V(.224,.10,.079)*rib+V(.104,.116,.084)*extra;
  base+=V(.117,.139,.132)*sm(.86,.99,u);
  base+=V(.11,.213,.197)*(.64f+.36f*b)*sm(.28,.91,u)*.61f;
  base=base*(.84f+.23f*pat-.43f*line(q+.19f,.144f));
  if(mat==TAIL||mat==BACK)base=mix(base,V(.016,.027,.029),spots(x,z,7.36f)*(mat==TAIL?sm(.01,.19,z):1));
  spec=.16f;gloss=31;if(mat==PIKE||mat==FIN)base=base*.817f;
 }
 float rim=sm(.25f,.99f,fres);
 V tint=mix({.72,.92,1.0},{1,.805,.47},sm(.35,.91,n.z));
 V c=base*(V(.48,.535,.566)+V(.73,.661,.592)*k+V(.98,.947,.76)*(m*(.37f+.97f*ca)));
 float w=(.44f+.71f*pat+.269f*bump)*(1-.69f*bonus);
 float gl=glint(R,key,gloss)*.42f+glint(R,sun,gloss)*.98f+glint(R,warm,gloss*.714f)*.42f;
 c+=tint*(spec*w*gl);
 c+=V(.533,.917,.974)*(.178f*sm(.33f,.92f,R.z)+.37f*fres+.42f*sm(.66,.91,n.z)*ca)*w;
 c+=V(.53,.842,.74)*(sm(.17,.79,grain)*.061f+rim*.16f);
 c+=V(1,.754,.416)*ca*(.121f+.427f*sm(.1,.56,n.z));
 return c;
}
V view(float x,float y,float& depth,bool& fish){
 V d=norm(forward0*focus+right0*(x*width)-upward*(y*width));
 Ray ray(eye0,d,33);
 rtcIntersect1(scene,&ray,nullptr);
 fish=ray.geom!=~0u;
 if(!fish&&(shot==2||d.z<-.031f))rtcIntersect1(terrain,&ray,nullptr);
 if(ray.geom==~0u){
  depth=d.z>.11f?min(33.f,(3.45f-eye0.z)/d.z):33;
  V p=eye0+d*depth;return watery(d,p,x,y);
 }
 depth=ray.far;
 auto& ts1=fish?ts:tt; auto& vs1=fish?vs:tv;
 Tri tri=ts1[ray.prim];
 Vertex& a=vs1[tri.x];Vertex& b=vs1[tri.y];Vertex& c=vs1[tri.z];
 float u=a.a+(b.a-a.a)*ray.u+(c.a-a.a)*ray.v;
 float v=a.b+(b.b-a.b)*ray.u+(c.b-a.b)*ray.v;
 V n=norm(a.n+(b.n-a.n)*ray.u+(c.n-a.n)*ray.v);
 V p=eye0+ray.d*depth,l=a.local+(b.local-a.local)*ray.u+(c.local-a.local)*ray.v;
 if(dot(n,d)>0)n=-n;
 if(fish)return cuticle(p,l,n,d,tri.mat,u,v);
 return pebble(p,n,l,u,v,tri.mat,d);
}
V medium(float x,float y,V c,float depth,bool fish){
 float t=time0;
 float sx=x+.229f-.37f*(y+.89f);
 float slant=x-.327f*y+.036f*sinf(t*.899f);
 float beams=.56f*noise(8*slant+.17*t,t*.245f)+.29f*noise(27*slant-.58*t,t*.411f)+.15f*noise(68*slant+.27*t,t*.92f);
 float shaft=sm(.38,.724,beams)*expf(-sq(sx*1.98f))*sm(.42,-.75,y);
 float soft=expf(-sq((x+.203f)*1.87f)-sq((y+.86f)*2.09f));
 float mist=sm(.032f,.53f,-y+.022f*sinf(x*12));
 float bottom=sm(.06f,.46f,y);
 V bg=mix({.008,.129,.163},{.031,.446,.457},mist*.68f+soft*.32f);
 bg=bg*(1-.37f*bottom);
 float haze=expf(-.093f*max(0.f,depth-2.f));
 if(fish)haze=.9f+.10f*haze;
 else if(y<-.03f) haze*=(.248f+.617f*mist)*(shot==0?.64f:1.f);
 V col=mix(bg,c,haze);
 col+=V(.487,.779,.69)*(.21f*soft+.46f*shaft)*sm(.17f,9.3f,depth);
 col+=V(.21,.446,.449)*(.12f*sm(.44f,-.57f,y)*beams);
 return col;
}
int W,H;
vector<V> rgba,film;
vector<float> zdepth,blur;
void motes(){
 for(int i=0;i<2630;i++){
  unsigned k=i*167;float u=rand1(k+2),v=rand1(k+455),d=rand1(k+9);
  float z=.18f+d*1.8f;
  float px=fract(u+shotT*(shot==2?.048f:-.063f)/z+.035f*sinf(1.48f*time0+u*31)/z+.12f*camYaw/z);
  float py=fract(v+shotT*(rand1(k+33)-.76f)*.018f/z+.016f*cosf(.79f*time0+43*d));
  int x=px*W,y=py*H;if(x<1||x>=W||y<1||y>=H)continue;
  if(zdepth[x+y*W]<z*focus)continue;
  float shine=sq(rand1(k+672))*(.36f+.64f*sq(cosf(time0*1.6f+d*61+v*87)));
  float r=(.32f+.62f*rand1(k+14)+.51f*sq(z-1)+.72f*sq(sq(1/z*.41f)))*W/720.f;
  int lim=1+int(2*r);float scale=(.57f*shine+.042f)*min(1.f,.88f/r);
  V glow=mix({.79,.98,1},{1,.866,.376},sq(rand1(k+711)))*scale;
  for(int j=max(0,y-lim);j<min(H,y+lim);j++)for(int l=max(0,x-lim);l<min(W,x+lim);l++){
    float q=(sq((l+.5f-px*W)/r)+sq((j+.5f-py*H)/r));
    film[l+j*W]+=glow*(.71f*expf(-q)+.24f*sm(2.,.67f,q));
  }
 }
}
int main(int argc,char**argv){
 int start=atoi(argv[1]),end=atoi(argv[2]),n=atoi(argv[4]);W=atoi(argv[3]);H=W*16/9;
 dev=rtcNewDevice("threads=5");omp_set_num_threads(5);
 rgba.resize(W*H);film.resize(W*H);zdepth.resize(W*H);blur.resize(W*H);
 streambed();
 vector<unsigned char> data(3*W*H);double begin=omp_get_wtime();
 for(int i=start;i<=end;i++){
  double m=omp_get_wtime();setup(i);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   float px=(x+.5f-W*.5f)/W,py=(y+.5f-H*.5f)/W;
   int k=x+y*W;
   float z=0;bool fish=false;
   V c=view(px,py,z,fish);
   zdepth[k]=z;
   float rel=z*focus/sqrtf(sq(focus)+sq(px*width)+sq(py*width));
   float r=abs(1-focus/rel)*lens*W/width;
   if(fish){
     int q=max(1,n);
     for(int j=1;j<q;j++){
      bool ff;float z1=0;
      float t=(j-1)*tau/(q-1)+.473f;
      V a=view(px+.465f*cosf(t)/W,py+.465f*sinf(t)/W,z1,ff);
      c+=a;
     }
     c=c/(float)q;
     r=min(r*(shot==1?.17f:shot==2?.31f:.48f),W*.011f);
   }else r=min(.027f*W,r*.71f+W*.0038f);
   blur[k]=r;
   rgba[k]=medium(px,py,c,z,fish);
  }
  #pragma omp parallel for schedule(dynamic,8)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int k=x+y*W;
   float r=blur[k];
   V c=rgba[k];
   if(r>.61f){
    int samples=r<2.1?9:r<6.2f?17:31;
    float sum=1;
    float a=rand1(k*737)*tau;
    float s=sinf(a),f=cosf(a);
    for(int j=0;j<samples;j++){
     float u=sqrtf((j+.422f)/samples);
     int xx=min(W-1,max(0,int(x+.5f+f*u*r))),yy=min(H-1,max(0,int(y+.5f+s*u*r)));
     float h=f;f=f*(-.737369f)-s*.67549f;s=s*(-.737369f)+h*.67549f;
     int l=xx+yy*W;
     float w=blur[l]+.44f<r*u?0:1;
     sum+=w;c+=rgba[l]*w;
    }
    c=c/sum;
   }
   film[k]=c;
  }
  motes();
  #pragma omp parallel for
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   int k=x+y*W;float px=(x+.5f-W*.5f)/W,py=(y+.5f-H*.5f)/W;
   V c=film[k];
   float sun=expf(-sq((px+.179f)*3.58f)-sq((py+.807f)*4.37f));
   c+=V(.92,.933,.62)*sun*(.15f+.71f*sm(11,14,time0));
   c=c*V(1.066f,1.019f,1.047f);
   float dark=1-.39f*sm(.356f,1.11f,sqrtf(sq(px*1.23f)+sq(py)));
   c=c*dark;
   float grain=(rand1(k+737*i)-.5)*.012;
   auto out=[&](float q){q=q<.72f?q:.72f+.28f*(1-expf(-3.57f*(q-.72f)));return (unsigned char)(sat(q+grain)*255.99);};
   data[k*3]=out(c.x);data[k*3+1]=out(c.y);data[k*3+2]=out(c.z);
  }
  rtcReleaseScene(scene);fwrite(data.data(),1,data.size(),stdout);fflush(stdout);
  fprintf(stderr,"frame %d %.3fs total %.2fs\n",i,omp_get_wtime()-m,omp_get_wtime()-begin);
 }
}
