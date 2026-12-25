// TT_CINEMA {"id":"TT-021","doi":"10.1098/rsos.230530","scenes":["reveal","carry","watch","pair","seeds","entry","lift","occupied","control","eye","depart","maze","choice"]}
// Independent, illustrative macro cinematography for Galvez 2023.
// Distances in mm. Individual postures, timing, light and routes are artistic.
// No measured ant trajectories, predation, germination or seed destinations.
// g++ -std=c++17 -O3 -fopenmp toad.cpp -o toad
// ./toad reveal 1080 1920 0 84 84  > reveal.rgb
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include <cstdint>
using namespace std;
constexpr float PI=3.14159265359f,TW=2*PI;
float sq(float x){return x*x;}
float sat(float v){return min(1.f,max(0.f,v));}
float frac(float t){return t-floorf(t);}
float ease(float x){x=sat(x);return x*x*(3-2*x);}
float smooth(float a,float b,float t){return ease((t-a)/(b-a));}
float bell(float x){return 1.f/(1+x*x);}
float pulse(float x){return sq(bell(x));}
float ridge(float x,float s){return pulse((frac(x+.5f)-.5f)*s);}
uint32_t scramble(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;return x^(x>>16);}
float rng(uint32_t x){return (scramble(x)&0xffffff)/16777216.f;}
float lut[512][512];
float noise(float x,float y){
 int u=int(floorf(x)),v=int(floorf(y));
 float a=x-u,b=y-v;a=a*a*(3-2*a);b=b*b*(3-2*b);
 auto *s=lut[v&511],*t=lut[(v+1)&511];
 int i=u&511,j=(u+1)&511;
 return (s[i]+(s[j]-s[i])*a)*(1-b)+(t[i]+(t[j]-t[i])*a)*b;
}
struct V{
 float x,y,z;
 constexpr V(float f=0):x(f),y(f),z(f){}
 constexpr V(float x,float y,float z):x(x),y(y),z(z){}
 V operator+(V v)const{return {x+v.x,y+v.y,z+v.z};}
 V operator-(V v)const{return {x-v.x,y-v.y,z-v.z};}
 V operator-()const{return {-x,-y,-z};}
 V operator*(V v)const{return {x*v.x,y*v.y,z*v.z};}
 V operator*(float t)const{return {x*t,y*t,z*t};}
 V operator/(float t)const{return *this*(1.f/t);}
 V &operator+=(V v){return *this=*this+v;}
};
V operator*(float t,V a){return a*t;}
V mix(V a,V b,float u){return a+(b-a)*u;}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float len(V v){return sqrtf(dot(v,v));}
V unit(V a){return a*(1/sqrtf(max(1.e-14f,dot(a,a))));}
const V X(1,0,0),Y(0,1,0),Z(0,0,1),K=unit({-.72,-.47,.84}),Rim=unit({.7,.35,.55}),Fill=unit({.42,-.75,.3});
V rz(V a,float t){float c=cosf(t),s=sinf(t);return {a.x*c-a.y*s,a.x*s+a.y*c,a.z};}
V ry(V a,float t){float c=cosf(t),s=sinf(t);return {a.x*c+a.z*s,a.y,a.z*c-a.x*s};}
V bz(V a,V b,V c,float u){return mix(mix(a,b,u),mix(b,c,u),u);}
float highlight(float k,float p){return pulse(max(0.f,1-k)*p);}
enum Mat {AIR,EARTH,LEAF,LITTER,VEIN,BARK,DROP,MOSS,
 SKIN,THROAT,BROW,EYERIM,IRIS,TYMPANUM,LIP,NOSE,SPINE,
 ANT,HEAD,GASTER,LEG,JAWS,COMPOUND,HAIR,SEED,PULP,
 WIRE,BAND,GLASS,LID,LAB,ACRYLIC,PELLET};
struct Vertex{V p,n;float u,v;};
struct Coord{float x,y,z;};
struct Face{int a,b,c,m;};
struct Input{Coord d,s;V n;float u,v;};
struct Fragment{V n;float u,v,d;int m;};
int W,H;float timep,T;string shot;
V C,lookAxis,right0,up,origin;
float span,D,focus,blur,focal;
struct Rig{
 V at,dx=X,dy=Y,dz=Z;
 V direction(V p)const{return dx*p.x+dy*p.y+dz*p.z;}
 V world(V p)const{return at+direction(p);}
} rig;
const V sx=unit(cross(K,Z)),sy=cross(sx,K);
constexpr int S=1024;
float shadow[S*S],zoom;
vector<Input> vertices;
vector<Face> faces;
vector<Fragment> pixels;
vector<V> hdr,work;
vector<int> radius;
vector<unsigned char> outputBytes;
void camera(V center,float az,float el,float width,float distance,float fstop,V target){
 C=center;span=width;D=distance;focal=W*D/span;
 lookAxis={-sinf(az)*cosf(el),cosf(az)*cosf(el),-sinf(el)};
 right0=unit(cross(lookAxis,Z));up=cross(right0,lookAxis);
 origin=C-lookAxis*D;focus=dot(target-origin,lookAxis);blur=fstop;
 zoom=S/(span*2.08f);
}
void vertex(Vertex a){
 V p=rig.world(a.p),delta=p-origin;
 float d=dot(delta,lookAxis),s=focal/max(.01f,d);
 Coord screen{W*.5f+s*dot(delta,right0),H*.5f-s*dot(delta,up),d};
 Coord sun{S*.5f+zoom*dot(p-C,sx),S*.5f+zoom*dot(p-C,sy),dot(C-p,K)};
 vertices.push_back({screen,sun,rig.direction(a.n),a.u,a.v});
}
template<class F> void patch(int n,int m,int mat,F fn){
 int row=vertices.size();
 for(int i=0;i<=n;i++)for(int j=0;j<=m;j++){
  vertex(fn(i/float(n),j/float(m)));
  int k=row+(m+1)*i+j;
  if(i&&j){
   faces.push_back({k-m-2,k-m-1,k,mat});
   faces.push_back({k-m-2,k,k-1,mat});
  }
 }
}
template<class F> void swept(int n,int m,int mat,F fn){
 patch(n,m,mat,[&](float u,float v){
  V p=fn(u,v),a=fn(u+.0003f,v)-fn(u-.0003f,v),b=fn(u,v+.0003f)-fn(u,v-.0003f);
  return Vertex{p,unit(cross(a,b)),u,v};
 });
}
void oval(V p,V r,int mat,int n=9,float yaw=0,float tilt=0,float pinch=0){
 auto turn=[&](V d){return rz(ry(d,tilt),yaw);};
 patch(n,n*2,mat,[&](float u,float v){
  float t=PI*(u-.5f),x=sinf(t),q=cosf(t),a=v*TW,f=1+pinch*x;
  V b(x,q*cosf(a),q*sinf(a));
  V normal{(x-pinch*q*q/f)/r.x,b.y/(f*r.y),b.z/(f*r.z)};
  return Vertex{p+turn(b*r*V(1,f,f)),unit(turn(normal)),x,a};
 });
}
void link(V a,V b,float r,float e,int mat,int sides=8){
 V d=unit(b-a),x=unit(cross(d,abs(d.z)>.94f?Y:Z)),y=cross(d,x);
 float k=(r-e)/max(.001f,len(a-b));
 patch(1,sides,mat,[&](float u,float v){
  V axis=x*cosf(TW*v)+y*sinf(TW*v);
  return Vertex{mix(a,b,u)+axis*(r+(e-r)*u),unit(axis+d*k),u,v};
 });
}
void bend(V a,V b,V c,float r,float e,int mat,int n=7,int sides=8){
 V v0=unit(cross(b-a,c-a));
 if(len(v0)<.5f)v0=unit(cross(c-a,abs(unit(c-a).z)>.93f?Y:Z));
 patch(n,sides,mat,[&](float u,float v){
  V p=bz(a,b,c,u),axis=unit(mix(b-a,c-b,u));
  V normal=v0*cosf(TW*v)+cross(axis,v0)*sinf(TW*v);
  return Vertex{p+normal*(r+(e-r)*u),normal,u,v};
 });
}
void limb(V a,V b,float r,float e,int mat){
 link(a,b,r,e,mat,15);oval(a,V(r),mat,8);oval(b,V(e),mat,8);
}
// Opaque mesh and light-depth pass. Perspective-correct per-pixel attributes.
template<bool light> void draw(){
 int w=light?S:W,h=light?S:H;
 if(light)fill(shadow,shadow+S*S,1e8f);
 for(Face f:faces){
  const Input &A=vertices[f.a],&B=vertices[f.b],&E=vertices[f.c];
  Coord a=light?A.s:A.d,b=light?B.s:B.d,c=light?E.s:E.d;
  if(!light&&min({a.z,b.z,c.z})<.013f)continue;
  if(light&&(f.m==LAB||f.m==DROP||f.m==GLASS||f.m==HAIR))continue;
  int i0=max(0,(int)ceilf(min({a.x,b.x,c.x}))),i1=min(w-1,(int)floorf(max({a.x,b.x,c.x})));
  int j0=max(0,(int)ceilf(min({a.y,b.y,c.y}))),j1=min(h-1,(int)floorf(max({a.y,b.y,c.y})));
  if(i1<i0||j1<j0)continue;
  float det=(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
  if(abs(det)<1e-8f)continue;
  float su=(c.y-a.y)/det,tu=(a.x-c.x)/det,sv=(a.y-b.y)/det,tv=(b.x-a.x)/det;
  float da=light?a.z:1/a.z,db=light?b.z:1/b.z,dc=light?c.z:1/c.z;
  for(int j=j0;j<=j1;j++){
   float ua=(j-a.y)*tu,va=(j-a.y)*tv;
   for(int i=i0;i<=i1;i++){
    float u=ua+(i-a.x)*su,v=va+(i-a.x)*sv,r=1-u-v;
    if(min({u,v,r})<-.00001f)continue;
    int o=j*w+i;
    float depth=da*r+u*db+v*dc;
    if(light)shadow[o]=min(shadow[o],depth);
    else if(depth>pixels[o].d){
     float k=1/depth;
     u*=db*k;v*=dc*k;r=1-u-v;
     pixels[o]={A.n*r+B.n*u+E.n*v,A.u*r+B.u*u+E.u*v,A.v*r+B.v*u+E.v*v,depth,f.m};
    }
   }
  }
 }
}
float shadeMap(V p){
 V rel=p-C;
 int x=S/2+int(dot(rel,sx)*zoom),y=S/2+int(dot(rel,sy)*zoom);
 if(min(x,y)<2||max(x,y)>=S-2)return 1;
 float z=-dot(rel,K)-1.9f/zoom;
 int id=x+y*S;
 float dark=(shadow[id]<z)+(shadow[id-2]<z)+(shadow[id+2]<z)+(shadow[id+2*S]<z)+(shadow[id-2*S]<z);
 return 1-dark*.143f*sat(min(min(x,y),S-max(x,y))*.024f);
}
// Rhinella alata. A continuous asymmetric skull, gular and dorsal surface,
// with a low cranial rim, postorbital glands and a row of smaller tubercles.
V eyeCenter(int side){return {6.35f*side,-13.21f,15.78f+.093f*sinf(T*1.35f)};}
V gaze(int side){return unit({.53f*side,-.84f,.021f});}
void eye(int side,bool small){
 V p=eyeCenter(side),n=gaze(side),right=unit(cross(Z,n)),top=cross(n,right);
 // Glassy cornea over a reticulated olive iris. The horizontal pupil
 // stays aligned to the head through camera moves.
 float blink=shot=="eye"?pulse((timep-.68f)*32):shot=="watch"?pulse((timep-.57f)*38):0;
 patch(small?7:38,small?24:88,IRIS,[&](float u,float v){
  float a=v*TW,r=u*1.025f;
  float x=r*cosf(a),y=r*sinf(a);
  float q=sqrtf(max(0.f,1-.86f*r*r));V off=right*x+top*y;
  return Vertex{p+off*2.39f+n*(2.29f*q),unit(off*.963f+n*q),x,y};
 });
 // Eyelid sockets follow the outside curve of the cornea.
 patch(small?32:108,small?7:18,BROW,[&](float u,float v){
  float a=u*TW,b=v*TW,w=.4f+.41f*sat(sinf(a));
  V e=right*cosf(a)+top*sinf(a),s=e*cosf(b)+n*sinf(b);
  return Vertex{p+e*(2.47f+.12f*sinf(a))+n*.77f+s*w,s,u,v};
 });
 if(blink>.009f)patch(36,18,EYERIM,[&](float u,float v){
  float x=2*u-1,span=sqrtf(max(0.f,1-x*x)),y=span*(1-v*blink*2.1f);
  float d=sqrtf(max(0.f,1-.86f*(x*x+y*y)));V off=right*x+top*y;
  return Vertex{p+off*2.38f+n*(2.29f*d+.051f),unit(off*.96f+n*d),u,v};
 });
 for(int j=0;j<10;j++){
  float a=(.06f+.094f*j)*PI;
  V p0=p+2.94f*(right*cosf(a)+top*sinf(a))+n*1.01f;
  oval(p0,V(.14f+.16f*rng(j+31)),SPINE,4);
 }
}
void toad(V origin0,float az,bool small=false){
 rig={origin0,rz(X,az),rz(Y,az),Z};
 float breath=sinf(T*3.97f)+.29f*sinf(T*7.7f);
 auto profile=[&](float t,float a){
  float y=-18.7f+43.1f*t;
  float fore=smooth(-4,-17,y),rump=smooth(9,24.4f,y);
  float pin=sqrtf(sat((y+18.7f)/8.5f))*sqrtf(sat(1-sq(sat((y-10)/14.4f))));
  float wide=pin*(11.11f+1.91f*smooth(-1,11,y)-.62f*fore+.14f*breath*smooth(-10,1,y));
  float mid=9.56f+1.1f*fore-4.19f*rump;
  float radius=pin*(8.44f-2.63f*fore-3.1f*rump+.21f*breath);
  float x=wide*cosf(a);
  float z=mid+radius*sinf(a)+.11f*fore*sinf(T*1.35f);
  z+=1.38f*fore*pulse((y+12.45f)*.21f)*pulse((abs(x)-5.8f)*.34f)*sat(sinf(a)*2);
  z-=fore*sat(-sinf(a)*1.2f)*(.73f+.5f*breath);
  z+=.19f*pin*sinf(a)*noise(x*2.7f,y*2.63f);
  return V(x,y,z);
 };
 swept(small?34:132,small?32:140,SKIN,[&](float u,float v){return profile(u,v*TW);});
 for(int side:{-1,1}){
  float s=side;
  V E=eyeCenter(side);
  oval(E+V(-.77f*s,1.21f,-.19f),{3.39,3.23,3.21},SKIN,small?10:29);
  eye(side,small);
  bend(E+V(-.13f*s,-.69f,2.4f),{9.12f*s,-9.6f,19.1},{8.9f*s,-4.3f,15},.68,.37,BROW,12);
  bend(E+V(-.41f*s,-.77f,2.41f),{2.3f*s,-17.65f,15.87f},{1.91f*s,-17.83f,13.43f},.47,.24,BROW,10);
  oval({9.11f*s,-2.62,13.32},{2.15,5.08,2.04},BROW,14,.08f*s);
  oval({10.2f*s,-7.26,11.56},{.81,2.39,2.54},BROW,12,-.06f*s);
  oval({10.88f*s,-7.38,11.48},{.26,1.79,1.95},TYMPANUM,18,-.06f*s);
  // Raised nostril, crease, matching skin border at each side of the mouth.
  V nose={2.25f*s,-17.71f,12.88f+.095f*sinf(T*1.35f)};
  oval(nose,{.69,.55,.44},BROW,13,s*.17f,.27f*s);
  oval(nose+V(.03f*s,-.443f,.18),{.33,.142,.135},NOSE,10,s*.17f,.27f*s);
  V prev;
  for(int j=0;j<=32;j++){
   float t=j/32.f;
   V pt=profile(.001f+.32f*t,(side>0?0:PI)-s*(.12f+.21f*t));
   pt+=V(.061f*s,-.027,-.03);
   if(!j){link(V(0,-18.68f,10.64f+.11f*sinf(T*1.35f)),pt,.115,.115,LIP);}
   if(j){
    link(prev,pt,.115,.115,LIP);
    link(prev-Z*.24f,pt-Z*.24f,.135,.135,THROAT);
   }
   prev=pt;
  }
  // Folded hind leg, metatarsus and five slender digits.
  V heel={14.54f*s,20.2f,2.37},knee={15.32f*s,4.13f,5.05};
  oval({12.2f*s,12.19,7.37},{5.97,10.48,6.51},SKIN,16,-.19f*s);
  limb(knee,heel,3.03,1.94,SKIN);
  V instep={19.8f*s,7.4,1.01};limb(heel,instep,1.93,1.11,SKIN);
  for(int j=0;j<5;j++){
   V pt=instep+V((j-1)*1.37f*s,-3.3f-(j==3?4.f:j*.57f),-.68);
   bend(instep,mix(instep,pt,.53f)+V(.66f*s,0,.49),pt,.48,.21,BROW,5);
   oval(pt,{.28,.53,.27},SKIN,5);
  }
  // Weight-bearing forearm, articulated wrist and four unwebbed fingers.
  V arm={9.1f*s,-2.85f,8.35f},elbow={14.17f*s,.83f,5.09f},wrist={13.94f*s,-10.78f,1.67};
  limb(arm,elbow,2.8,2.47,SKIN);limb(elbow,wrist,2.39,1.27,SKIN);
  oval(wrist+V(.25f*s,-1.23f,-.76f),{1.96,2.29,.89},SKIN,11,-.16f*s);
  for(int j=0;j<4;j++){
   const float k[]={3.11f,4.63f,7.51f,5.38f};
   V root=wrist+V((j-1.4f)*.69f*s,-1.53,-.42);
   V tip=root+V((j-1.15f)*2.21f*s,-k[j],-.9);
   V knuckle=mix(root,tip,.59f)+V(-.63f*s,0,.018);
   bend(root,mix(root,knuckle,.4f)+V(.24f*s,0,.28),knuckle,.58,.41,SKIN,6);
   bend(knuckle,mix(knuckle,tip,.53f)-Z*.38f,tip,.42,.23,BROW,5);
   oval(tip,{.34,.59,.32},SKIN,7,.21f*s*j);
  }
  for(int j=0;j<13;j++){
   V pt=profile(.38f+.024f*j,(side>0?0:PI)+s*(.49f+.09f*sinf(j*13)));
   link(pt,pt+V(.26f*s,.11,.39f),.39,.06,SPINE);
  }
 }
 if(!small)for(int j=0;j<490;j++){
  float a=-.28f+3.69f*rng(53+j),u=.047f+.91f*rng(607+j);
  V pt=profile(u,a);float r=.093f+.44f*sq(rng(2231+j));
  if(abs(pt.x)>2||pt.y>-14)oval(pt,{r,r*1.13f,r*.7f},j%7?SKIN:SPINE,4);
 }
 rig={};
}
// Guava seeds retain ragged moist pulp where they were separated from fruit.
void seed(V p,float rot,int id,bool fine=true,float tilt=0){
 auto tr=[&](V a){return p+rz(ry(a,tilt),rot);};
 swept(fine?25:10,fine?37:16,SEED,[&](float u,float v){
  float a=TW*v,b=(u-.5f)*PI,s=sinf(b),d=cosf(b)*(1+.17f*cosf(3*a+1.5f*s)+.059f*sinf(9*a+id));
  return tr({1.47f*s,.99f*d*cosf(a)+.28f*s*s,.81f*d*sinf(a)});
 });
 for(int i=0;i<(fine?13:5);i++){
  float a=rng(60*i+id)*TW,b=rng(i+id*173)*1.6f-.8f;
  float q=.11f+.28f*rng(91*id+i);
  oval(tr(V(b*1.32f,.92f*cosf(a),.73f*sinf(a))*sqrtf(1-b*b*.76f)),V(q*1.53f,q,q*.87f),PULP,fine?8:4,rot,tilt);
 }
}
// Ectatomma ruidum worker, about 8 mm. Both antennae, one petiolar
// node, sculptured integument, segmented tarsi and alternating tripods.
void worker(V at,float heading,float travel,float load,bool lifting=false){
 rig={at,rz(X,heading),rz(Y,heading),Z};
 float stride=4.21f,phase=travel/stride,step=TW*phase;
 float z=1.67f+.063f*sinf(2*step);
 V g={-2.46f,0,z+.061f*sinf(step)};
 oval(g,{1.44,.95,.94},GASTER,25,0,-.17f, .22);
 oval({-1.42f,0,z+.15f},{.88,.97,1},ANT,18,0,.15);
 oval({-.67f,0,z+.02f},{.34,.34,.32},LEG,10);
 oval({-.38f,0,z+.29f},{.31,.38,.63},ANT,13,0,.11);
 oval({.18,0,z+.14f},{.61,.51,.53},ANT,17,0,-.21);
 oval({.69,0,z+.34f},{.67,.61,.64},ANT,20,0,-.35f);
 oval({1.39,0,z+.57f},{.82,.81,.76},ANT,22,0,-.12f);
 link({1.75,0,z+.55f},{2.51,0,z+.45f},.39,.38,LEG,11);
 float down=lifting?(1-load)*smooth(.18f,.43f,timep):0;
 float turn=.035f*sinf(T*5.2f),nod=.043f*cosf(T*7)+.33f*down-.24f*load;
 V h={2.91f,0,z+.52f-.64f*down+.09f*sinf(2*step+.8f)};
 auto H=[&](V v){return h+rz(ry(v,nod),turn);};
 oval(h,{1.03,.96,.79},HEAD,26,turn,nod,-.06);
 for(int sign:{-1,1}){
  float s=sign;
  oval(H({-.15f,.86f*s,.07f}),{.39,.177,.347},COMPOUND,17,turn+.11f*s,nod);
  V a=H({.71f,s*.51f,-.21}),b=H({1.21f,s*(.42f-.041f*load),-.24}),c=H({1.5f,s*(.12f+.07f*load),-.38f});
  oval(a,{.341,.22,.215},JAWS,11,turn,nod);
  bend(a,b+V(.34f,s*.14f,-.09),c,.198,.04,JAWS,9);
  for(int j=0;j<4;j++){
   V q=mix(b,c,j*.197f);link(q,q+V(.04f,-.142f*s,-.033f),.062,.006,JAWS,6);
  }
  for(int j=0;j<2;j++){
   V p=H({.54f,.22f*s,-.46f});
   bend(p,p+V(.3f,.14f*s,-.29f),H({1.24f,.27f*s,-.48f+.1f*sinf(T*11+sign+j)}),.043,.013,LEG,6,6);
  }
  V base=H({.53f,s*.34f,.48f});
  V elbow=H({1.49f+.29f*cosf(T*4+s),s*(1.46f+.34f*sinf(4*T+s)),1.54f+.36f*sinf(5*T+2*s)});
  V tip=H({3.22f+.34f*sinf(T*4+s),s*(1.73f+.59f*cosf(4.2f*T+2*s)),.55f+.77f*cosf(T*5.4f+2*s)});
  V control=mix(elbow,tip,.58f)+V(.41f,.39f*s,.62f);
  link(base,elbow,.046,.078,LEG,11);
  oval(base,V(.11),ANT,8);oval(elbow,V(.096),ANT,8);
  for(int j=0;j<11;j++){
   V v=bz(elbow,control,tip,(j+.99f)/11.f);
   float r=.051f+.021f*smooth(0,10,j);
   link(bz(elbow,control,tip,j/11.f),v,r*.72f,r,LEG,8);
   oval(v,V(r*.72f),j==10?HAIR:ANT,5);
  }
  for(int j=0;j<3;j++){
   float dir=j-1,cur=frac(phase+(((sign>0)+j)%2)*.5f);
   float splay=cur<.57f?.285f-cur:-.285f+.57f*ease((cur-.57f)/.43f);
   float up=cur<.57f?0:sq(sinf((cur-.57f)/.43f*PI));
   V base={.47f+j*.52f,s*.368f,z+.22f*j-.073f};
   V hip=base+V(.27f*dir,s*.42f,-.24f);
   V foot={base.x+2.86f*dir+splay*stride,s*(2.55f-.42f*dir+.19f*up),.025f+.66f*up};
   V knee=mix(hip,foot,.39f)+V(-.56f,.31f*s,1.67f-.54f*dir+.24f*up);
   V ankle=mix(knee,foot,.72f)+V(-.22f*dir,.26f*s,-.35f);
   auto segment=[&](V p,V q,float r){
    V m=mix(p,q,.61f);
    link(p,m,r*.77f,r,LEG,10);link(m,q,r,r*.65f,LEG,10);
    oval(p,V(r*.93f),ANT,7);oval(q,V(r*.73f),ANT,7);
    for(int k=0;k<11;k++){
     V n=unit(cross(q-p,{rng(521+k),sinf(k*13.f),cosf(k*17.f)}));
     V st=mix(p,q,(k+.83f)/12.f)+n*r*.84f;
     link(st,st+n*(.073f+.072f*rng(k+124))+(q-p)*.023f,.009,.001,HAIR,4);
    }
   };
   link(base,hip,.18,.148,ANT,10);segment(hip,knee,.156);segment(knee,ankle,.11);
   V prev=ankle;
   for(int k=1;k<=5;k++){
    float q=k*.2f;
    V part=mix(ankle,foot,q)+V(-.08f*dir,-.091f*s,-.075)*sinf(q*PI);
    link(prev,part,.069f-.006f*k,.053f-.006f*k,LEG);prev=part;
   }
   for(float h:{-.1f,.1f})bend(foot,foot+V(.08f*dir,.034f*s,.12),foot+V(.18f*(dir==0?1:dir),h,0),.035,.007,JAWS,4,5);
  }
  link({1.23f,s*.48f,z+1.1f},{1.13f,s*.68f,z+1.44f},.165,.013,ANT);
 }
 for(int j=0;j<197;j++){
  float a=rng(731+j)*TW,q=2*rng(622+j)-1,f=sqrtf(1-q*q);
  V n={q,f*cosf(a),f*sinf(a)},root;
  if(j<110)root=g+ry(n*V(1.42,.959f*(1+.22f*q),.949f*(1+.22f*q)),-.17f);
  else root=H(n*V(1.02f,.96,.784f));
  link(root,root+n*(.073f+.115f*rng(512+j))-.054f*X,.008f,.0009f,HAIR,4);
 }
 if(lifting||load>.01f){
  V grip=H({2.37,0,-.42});
  if(lifting)grip=mix(V(5.23f+4.8f*(1-smooth(.02,.42,timep)),0,1.054f),grip,load);
  seed(grip,-.14f+turn,11,true,-.24f*load);
 }
 rig={};
}
// The understory is geometrically layered. Leaves have rolled margins,
// true center ribs, curved vein relief, scattered water and torn tips.
void leaf(V a,float L,float width,float yaw,float curl,int mat,int id,int detail=14,float roll=0){
 V u=rz(X,yaw),v=rz(Y,yaw);
 auto shape=[&](float t,float k){
  float b=2*k-1;
  float width0=width*powf(max(.0001f,sinf(PI*t)),.73f)*(1.12f-.24f*t);
  float q=b*width0*(1+.024f*sinf(38*t+id+3*b)+.018f*cosf(77*t-b));
  float rib=.027f*width*(1-abs(b))*(1-pulse(8*b));
  float height=curl*t+width*(.171f*sinf(PI*t)+.112f*b*b+.06f*sinf(9*t+id)*b+.025f*sinf(39*t+2*b)*b);
  return a+u*(L*t)+v*(q+.049f*width*sinf(5*t))+Z*(height+rib+q*roll);
 };
 swept(detail,max(5,detail/2),mat,shape);
 if(detail>9){
  for(int k=0;k<9;k++)link(shape(k/9.f,.5f)+Z*.008f,shape((k+1)/9.f,.5f)+Z*.008f,width*.013f,width*.012f,mat==LITTER?BARK:VEIN,5);
 }
 if(detail>22&&mat==LEAF)for(int j=0;j<12;j++){
  float r=width*(.009f+.054f*sq(rng(911+j+id)));
  oval(shape(.09f+.82f*rng(821+j+id),.15f+.71f*rng(671+j+id))+Z*(.31f*r),{r,r,r*.82f},DROP,7);
 }
}
void fern(V start,float L,float yaw,float raise,int id){
 V along=rz(X,yaw);
 V h=start+along*L*.38f+Z*L*(raise+.16f),end=start+along*L+Z*L*raise;
 bend(start,h,end,L*.009f,.001f,VEIN,16,5);
 for(int j=0;j<11;j++){
  float t=.05f+.083f*j,l=L*(.055f+.14f*sinf(PI*sqrtf(t)));
  for(int d:{-1,1}){
   V p=bz(start,h,end,t);
   leaf(p,l,l*.116f,yaw+d*(1.36f-t*.73f),l*(.27f+.11f*sinf(j*3+id)),LEAF,id+j,7,.21f*d);
  }
 }
}
void floor0(V center,float width){
 patch(12,12,EARTH,[&](float u,float v){
  return Vertex{center+V((u-.5f)*width,(v-.5f)*width,-.04),Z,u,v};
 });
}
void forest(float w,bool macro=false){
 floor0({},w*5);
 for(int j=0;j<125;j++){
  float x=w*(rng(721+j)*2-1),y=w*(1.42f*rng(111+j)-.52f);
  if(abs(x)<.31f*w&&y<.38f*w)continue;
  if(shot=="pair"&&abs(x)<.47f*w&&abs(y)<.58f*w)continue;
  float size=w*(.017f+.088f*rng(184+j));
  if(j%3==0)oval({x,y,0},{size,size*.65f,size*.36f},j%5?BARK:MOSS,6,j);
  else leaf({x,y,0},size*2.7f,size*.65f,j*3.76f,size*.53f,j%5?LITTER:LEAF,j,7,j%2?.13f:-.21f);
 }
 for(int j=0;j<27;j++){
  float x=w*(rng(512+j)*2-1),y=w*(.53f+.67f*rng(410+j));
  float L=w*(.43f+.41f*rng(666+j)),wind=.042f*sinf(3*timep+j);
  V base={x,y,0};
  if(j%5==0)link(base,base+V(wind*w*.6f,-w*.16f,w*1.93f),L*.14f,L*.071f,BARK);
  else leaf(base,L,L*(.23f+.29f*rng(332+j)),j*.211f+wind,L*(.71f+.33f*rng(443+j)),LEAF,j,14,j%2?.3f:-.23f);
 }
 for(int s:{-1,1}){
  fern({s*w*.49f,w*.33f,0},w*.62f,(s<0?.35f:PI-.25f)+.037f*sinf(3*timep+s),.88f,27*s+99);
  if(shot!="entry")fern({s*w*.52f,-w*.16f,.12f},w*.32f,s<0?-.64f:PI+.72f,.41f,53*s+134);
 }
 for(int j=0;j<103;j++){
  float a=TW*rng(52+j),r=w*(.36f+.23f*rng(810+j));
  V p={r*cosf(a),r*sinf(a)*.64f,.064f};
  if(shot=="pair"||shot=="occupied"||shot=="control"||shot=="reveal"||shot=="carry"||shot=="entry")continue;
  float height=w*(.013f+.13f*sq(rng(334+j)));
  V tip=p+height*V(.2f*cosf(j),.13f*sinf(j*2.2f),1);
  bend(p,mix(p,tip,.33f)+Y*height*.11f,tip,w*.00171f,w*.00046f,MOSS,4,4);
  if(j%4==0)oval(tip,V(w*.0038f),DROP,5);
 }
 if(macro)for(int j=0;j<62;j++){
  float x=26*rng(211+j)-13,y=18*rng(583+j)-9;
  if(abs(y)<3.15f||shot=="carry")continue;
  float r=.044f+.31f*sq(rng(514+j));
  oval({x,y,.04},{r,r*.81f,r*.87f},j%3?BARK:DROP,5);
 }
}
void disc(V a,float r,int mat,int n=76){
 patch(1,n,mat,[&](float u,float v){
  return Vertex{a+V(cosf(TW*v),sinf(TW*v),0)*(r*u),Z,u,v};
 });
}
void ring(V a,float r,float band,int mat,int n=80){
 patch(n,9,mat,[&](float u,float v){
  V e={cosf(u*TW),sinf(u*TW),0},q=e*cosf(v*TW)+Z*sinf(v*TW);
  return Vertex{a+e*r+q*band,q,u,v};
 });
}
void cylinder(V a,float r,float height,int mat,int n=76){
 patch(n,1,mat,[&](float u,float v){
  V e={cosf(u*TW),sinf(u*TW),0};
  return Vertex{a+e*r+Z*(v*height),e,u,v};
 });
}
void dish(V ctr,bool fine){
 disc(ctr+Z*.83f,45,LID,128);
 cylinder(ctr,45,2.4f,GLASS);
 ring(ctr+Z*2.39f,45,.41f,GLASS,126);ring(ctr+Z*.91f,43.91f,.42f,GLASS);
 // In each 90 mm lid, exactly ten seeds in a slightly irregular 2 x 5 grid.
 for(int i=0;i<10;i++){
  V p=ctr+V((i%5-2)*12.f+1.53f*(rng(541+i)-.5f),(i/5-.5f)*16.f+1.97f*(rng(i+792)-.5f),1.85f);
  seed(p,rng(i+45)*PI,i+716,fine);
 }
}
// Open-roof view for visibility. Two 50 cm circular mesh cages with
// a 10 cm gap. One dead leaf and one ten-seed dish in each.
void cage(V c,bool occupied,bool pair){
 const float r=250;
 for(int k=0;k<16;k++){
  float z=k*7.f;
  ring(c+Z*z,r,k==0?1.38f:.53f,WIRE,120);
 }
 ring(c+Z*110,r,2.24f,BAND,168);
 for(int j=0;j<224;j++){
  float a=j*TW/224;V p=c+V(r*cosf(a),r*sinf(a),0);
  link(p,p+Z*110,.54,.54,WIRE,5);
 }
 for(int j=0;j<10;j++){
  float a=j*TW/10;V p=c+V((r+.51f)*cosf(a),(r+.51f)*sinf(a),0);
  link(p,p+Z*110,1.8,1.8,BAND);
 }
 leaf(c+V(-165,49,.7f),191,52,.51,18,LITTER,88,26,-.04);
 dish(c+V(33,-5,0),false);
 if(occupied)toad(c+V(-28,17,0),.55f,pair);
}
void maze(bool close,float u){
 // The faeces-only test in 2.3. A cutaway lets the viewer see the
 // worker in the tunnel. This illustrates one side allocation, not
 // a measured route, apparatus dimensions, or the choice of exit.
 float walk=close?0:32.f*(1-ease(u));
 V center={0,-7.7f-walk,0};
 if(close)camera({0,-4.95f,1.1f},.23f-.42f*u,1.03f+.19f*u,18.3f-5.3f*u,39,.047f,{0,-5,1.9f});
 else camera({0,-1.7f+u*6,0},-.17f+.2f*u,1.15f+.19f*u,128-9*u,241,.012,{0,0,0});
 patch(1,1,LAB,[](float a,float b){return Vertex{{300*(a-.5f),440*(b-.5f),-3.4f},Z,a,b};});
 auto duct=[&](V a,V b){
  V e=unit(b-a),x=cross(e,Z);
  patch(2,27,ACRYLIC,[&](float t,float v){
   float ang=(v-.5f)*PI;
   V n=x*sinf(ang)-Z*cosf(ang);
   return Vertex{mix(a,b,t)+Z*6.39f+n*6.39f,-n,t,v};
  });
 };
 duct({0,-58,0},{0,-1,0});disc({0,0,-.012},8,ACRYLIC);
 for(int s:{-1,1}){
  V dest=V(s*38,36,0),axis=unit(dest),x=cross(axis,Z);
  duct({},dest);
  V a={s*6.4f,-58,6.4f},b={s*6.4f,-2.69f,6.4f};
  link(a,b,.46,.46,GLASS);link(b,dest+x*(s*6.4f)+Z*6.4f,.49,.49,GLASS);
  link({0,8.82,6.4},dest-x*(s*6.4f)+Z*6.4f,.49,.49,GLASS);
  V cup=dest+axis*5.9f;
  disc(cup+Z*.02f,12.61,LID);
  ring(cup+Z*.36f,12.73f,.62,GLASS);
  ring(cup+Z*6.43f,12.73f,.54,GLASS);
  if(s>0){
   oval(cup+Z*1.35f,{3.24,1.67,1.39},PELLET,17,.34,.1,.12);
   for(int j=0;j<23;j++){
    float a=TW*rng(841+j),b=(rng(139+j)-.5f)*PI;
    V pos=rz({2.95f*sinf(b),1.51f*cosf(b)*cosf(a),1.33f*cosf(b)*sinf(a)},.34);
    oval(cup+pos+Z*1.4f,V(.31f+.22f*rng(550+j)),PELLET,5);
   }
  }
 }
 worker(center,PI*.5f,32.f-walk,0);
}
bool setup(float u){
 vertices.clear();faces.clear();rig={};timep=u;T=u*3.4f;
 if(shot=="maze"||shot=="choice"){maze(shot=="choice",u);return true;}
 if(shot=="reveal"){
  float rise=smooth(.03,.94,u);
  camera({0,3.8,7.14f+rise*1.9f},-.03f+.084f*u,.072f+.054f*u,19.1f+rise*4.4f,45,.032f,
         mix(V(0,-6,2),V(0,10,15),smooth(.36,.92,u)));
  forest(58);
  toad({0,24,0},.06f);
  worker({-3.63f+5.73f*u,-6.11f,0},-.051f,5.73f*u,1);
  leaf({-24,-8,.42},16,3.4f,.18,2.01,LEAF,5,24);
 }else if(shot=="watch"||shot=="eye"){
  bool close=shot=="eye";
  if(close){
   V e=eyeCenter(1)+gaze(1)*1.71f;
   camera(e+V(.041f,0,-.15f),.49f+.39f*u,.13f+.09f*sinf(PI*u),8.43f-2.13f*u,21,.065f,e);
  }else camera({.24f,-7,8.41f},.71f-.66f*u,.163f+.11f*u,39-7*u,86,.061f,{4,-13,14});
  forest(63);
  toad({},0);
 }else if(shot=="carry"||shot=="lift"||shot=="depart"||shot=="entry"){
  bool lift=shot=="lift",end=shot=="depart",mesh=shot=="entry";
  float run=lift?4.8f*smooth(.02,.42,u)+1.2f*smooth(.77,1,u):mesh?15*u:end?20*u:17*u;
  V pos=V(lift?-10.03f:mesh?-7.4f:end?-4.1f:-9.1f,0,0)+rz(X,end?.72f:0)*run;
  if(lift){
   camera({-2.61f+1.36f*u,-.28f,1.17f},-.37f+.53f*u,.22f+.094f*u,10.96f-3.12f*u,22,.087f,{-1.3f,0,1.8f});
   floor0({},105);
   disc({0,31,-.011},45,LID);
   for(int j=0;j<3;j++)seed({float(j-1)*11,13,1.01},.28f*j,316+j);
  }else if(mesh){
   camera({-2.14f+u*5.31f,0,2.3},-.97f+.32f*u,.24f,19.2f-2*u,39,.051f,pos);
   forest(41,true);
   for(int j=-7;j<=7;j++){
    V p={0,j*7.f+3.5f,-.5f};
    link(p,p+Z*41,.5,.5,WIRE,10);
   }
   for(int j=0;j<=6;j++){
    V p={-.16f,-50,j*7.f-.53f};
    for(int k=0;k<10;k++)link(p+Y*k*10,p+Y*(k+1)*10,.49,.49,WIRE,10);
   }
  }else if(end){
   camera({-1+9.4f*u,2+u*5,1.48f},.23f+.11f*u,.21f+.24f*u,16.2f+5.23f*u,30,.091f,pos+Z*1.5f);
   forest(42,true);
   leaf({2,20,.07},23,6,-.92,12,LEAF,39,34,.17f);
   leaf({10,11,0},23,7,.38,16,LEAF,71,29,.28);
  }else{
   camera(pos+V(1.05f,-.53f,1.19f),.4f-.53f*u,.13f+.14f*u,14.61f-1.11f*sinf(u*PI),35,.064f,pos+V(1,-.38,1.9));
   forest(48,true);
   patch(8,12,LEAF,[](float u,float v){
    return Vertex{{51*(u-.5f),11.7f*(v-.5f),-.007f},Z,u,v};
   });
   for(int i=0;i<76;i++){
    float r=.032f+.32f*sq(rng(518+i)),j=i%2?1.f:-1.f;
    oval({rng(i+401)*31-15.5f,j*(3.46f+1.86f*rng(23+i)),.27f*r},{r,r,.83f*r},DROP,7);
   }
  }
  worker(pos,end?.72f:0,run,lift?smooth(.45,.78,u):mesh?0.f:1.f,lift);
 }else if(shot=="seeds"){
  camera({-4+7*u,0,1.1f},.24f-.33f*u,.92f+.21f*u,76-11*u,143,.082f,{0,0,1});
  forest(251);dish({},true);
 }else if(shot=="pair"){
  V axis=unit(V(.382f,.924f,0))*300;
  camera({},.11f-.21f*u,1.09f+.23f*u,921-49*u,1910,.025,{});
  forest(1260);
  cage(-axis,false,true);cage(axis,true,true);
 }else if(shot=="occupied"||shot=="control"){
  bool animal=shot=="occupied";
  camera({-7,1,5},-.33f+.46f*u,.73f-.36f*u,160-35*u,264,.042,{-11,0,6});
  forest(371);cage({},animal,false);
 }else return false;
 return true;
}
struct BokehDot{float x,y,r;V color;};
vector<BokehDot> bokeh;
// Backlit canopy seen through the distant lens plane and in the eye.
V canopy(float x,float y){
 float n=noise(x*4.9f+y*2,y*4)*.64f+noise(x*17,y*9)*.36f;
 float sun=bell((x+.38f)*3.1f)*bell((y-.51f)*4.2f);
 V c=mix({.009,.05,.056},{.049,.32,.196},sq(n));
 c+=V(.47,.52,.131)*(sun*(.19f+.97f*n));
 c+=V(.023,.16,.152)*smooth(.1,.7,x);
 return c;
}
V environment(V r){
 float a=noise(r.x*6+r.z*3,r.y*8-r.z*3);
 V c=mix({.021,.067,.042},{.24,.47,.23},sq(a));
 float up=sat(.3f+r.z);
 c+=V(.31,.44,.49)*(up*up*noise(r.x*13,r.y*12));
 c+=V(.97,.94,.71)*(1.79f*highlight(dot(r,K),19)+.6f*highlight(dot(r,Rim),56));
 c+=V(.59,.83,.86)*pulse((r.z-.41f+r.x*.16f)*26)*sat(-r.y);
 return c;
}
V color(const Fragment& f,V p,V dir,float shadowing){
 int m=f.m;V n=unit(f.n);
 if(dot(n,dir)>0)n=-n;
 float u=f.u,v=f.v,face=sat(-dot(dir,n)),fres=sq(1-face);
 float key=sat(dot(n,K)),rim=sat(dot(n,Rim)),bounce=sat(dot(n,Fill));
 V reflected=dir+n*(2*face);
 float dk=dot(reflected,K),dr=dot(reflected,Rim),df=dot(reflected,Fill);
 float a=p.x+.37f*p.y,b=p.z+.79f*p.y-.27f*p.x;
 float spec=.27f,sharp=56;
 V base{.52,.42,.29};
 if(m==IRIS){
  float r=sqrtf(u*u+v*v);
  float q=atan2f(v,u);
  float rays=noise(q*25,r*6),fine=noise(q*92,r*19),halo=noise(u*19,v*21);
  float rimlight=pulse((r-.78f)*13);
  float eye=sq(u/.722f)+sq(v/.227f);
  float seam=ridge(1.43f*r+1.53f*rays+.39f*fine,14)+ridge(9.7f*r+1.01f*halo,19);
  V lime=mix({.28,.39,.16},{.92,.88,.37},sat(.16f+.84f*rays+.4f*v));
  lime+=V(.27,.29,.12)*(fine*.48f+rimlight*.41f);
  lime=lime*(1-.41f*sat(seam))*(.15f+.85f*smooth(.969,.721f,r));
  lime+=V(.22,.24,.086)*pulse((eye-1.13f)*4);
  base=mix({.004,.012,.014},lime,smooth(.94,1.061,eye));
  V glint=environment(reflected)*(.18f+.3f*fres);
  glint+=V(1,.99,.87)*highlight(dk,77)*1.31f+V(.74,.97,1)*highlight(df,168)*.78f;
  glint+=V(.93,.99,.99)*pulse(len(V(u+.37f,v-.37f,0))*11);
  glint+=V(.83,.96,1)*pulse(len(V(u+.17f,v-.44f,0))*35);
  return base*(.63f+.24f*key+.11f*sat(v))+glint+V(.19,.127,.044)*pulse((r-.88f)*41);
 }
 if(m==NOSE)return {.043,.014,.006};
 if(m==LIP)return V(.097,.037,.019)*(.64f+.37f*key);
 if(m==SKIN||m==THROAT||m==BROW||m==EYERIM||m==SPINE||m==TYMPANUM){
  float patches=noise(a*.28f,b*.33f),mid=noise(a*1.41f,b*1.66f),rough=noise(a*5.7f,b*5.2f);
  float grain=noise(a*21,b*23);
  float warts=smooth(.41f,.84f,mid*.63f+rough*.37f);
  float wrinkle=noise(a*2.7f,b*2.21f+patches);
  float mottled=.61f*patches+.34f*mid+.23f*rough+.12f*grain-.18f;
  base=mix({.137,.045,.026},{.71,.454,.206},smooth(.053f,.93f,mottled));
  base=mix(base,V(.122,.061,.033),sat((patches-.46f)*3)*smooth(.53,.87,mid));
  base+=V(.74,.54,.29)*(.13f*grain+.21f*warts+.13f*wrinkle);
  base=base*(1-.31f*pulse((mid-.44f+.091f*rough)*21));
  float belly=smooth(.17,-.66,n.z)*smooth(13,5.3,p.z);
  base=mix(base,V(.72,.56,.34)*(.54f+.58f*grain),belly);
  if(m==BROW||m==SPINE)base=base*V(1.2,1.18,1.03);
  if(m==EYERIM)base=base*V(.64,.62,.48);
  if(m==THROAT)base=V(.74,.61,.41)*(.82f+.39f*rough);
  if(m==TYMPANUM)base=base*.39f+V(.11,.071,.036);
  if(m==SKIN&&n.z>.5f&&p.z>14&&abs(p.x)<.28f)
   base+=V(.28,.29,.13)*pulse(p.x*7);
  n=unit(n+V(mid+grain-.95f,rough+wrinkle-1,grain-rough)*.23f);
  key=sat(dot(n,K));rim=sat(dot(n,Rim));
  V r=dir-n*(2*dot(n,dir));dk=dot(r,K);dr=dot(r,Rim);df=dot(r,Fill);
  spec=.19f+.32f*warts+.23f*grain;sharp=64;
 }
 if(m==ANT||m==HEAD||m==GASTER||m==JAWS||m==LEG||m==COMPOUND){
  float puncture=noise(u*22,v*9);
  float groove=ridge(u*18+noise(u*12,v*4)*1.38f+v*.31f,8);
  base=mix({.089,.024,.016},{.38,.13,.057},puncture*.65f+.22f*groove);
  spec=.52f+.33f*puncture;
  if(m==JAWS||m==LEG){
   base=V(.61,.21,.062)*(.55f+.42f*sinf(u*PI)+.17f*puncture);
   spec=.49;
  }
  if(m==GASTER){
   float band=u+.033f*cosf(v*2)+.026f*cosf(v*3);
   float seam=pulse((band+.74f)*36)+pulse((band+.41f)*36)+pulse((band+.08f)*39);
   base=base*.79f+V(.59,.42,.21)*seam;
   spec=.61f;
  }
  if(m==COMPOUND){
   float dots=ridge(u*29+.3f*sinf(19*v),6)*ridge(v*13,6);
   base=V(.016,.017,.013)+V(.16,.18,.17)*dots+environment(reflected)*.25f;sharp=126;spec=.86f;
  }
  base+=V(.13,.04,.021)*(rim+fres);
 }
 if(m==HAIR)return V(.78,.58,.29)*(.4f+.41f*fres+.34f*key);
 if(m==PULP||m==SEED){
  float grain=noise(u*47,v*43),cells=noise(u*16,v*21);
  base=V(.97,.63,.24)*(.69f+.31f*cells+.21f*grain)+V(.084,.061,.038);
  if(m==PULP)base=V(.98,.26,.115)*(.69f+.41f*grain)+V(.17,.18,.09)*fres;
  spec=m==PULP?.83f:.38f;sharp=40;
  base+=V(.26,.12,.02)*rim;
 }
 if(m==EARTH||m==BARK||m==MOSS||m==PELLET){
  if(span>84){a/=9;b/=9;}
  float grit=noise(19*a,21*b),clay=noise(a*2.9f,b*3.1f),moss=noise(.41f*a,.48f*b);
  float h=(.46f*clay+.21f*grit+.26f*moss+.17f);
  base=mix({.061,.026,.014},{.44,.253,.11},h*h);
  if(m==MOSS||m==EARTH)base=mix(base,V(.24,.42,.072)*(.26f+.9f*h),m==MOSS?.95f:smooth(.48,.85,moss-.14f*clay));
  if(m==PELLET)base=base*.72f;
  spec=.087f*sq(grit);key*=.44f+h*.62f;
 }
 if(m==LAB){
  return mix({.039,.109,.13},{.26,.439,.41},sat(.49f+.003f*p.y+.2f*noise(a*.021f,b*.022f)))*(.4f+.6f*shadowing);
 }
 if(m==ACRYLIC||m==LID){
  float fog=noise(a*2.3f,b*2.4f);
  if(m==ACRYLIC)base=V(.56,.78,.8)*(.68f+.13f*fog+.14f*ridge(v*2+.21f,19));
  else base=V(.77,.836,.74)*(.79f+.14f*fog);
  spec=.37;sharp=31;
 }
 if(m==GLASS){
  return environment(reflected)*.43f+V(.24,.4,.42)*(.51f+.49f*n.z)+V(.68,.87,.96)*(.24f*fres+highlight(dk,27)+.56f*highlight(dr,22));
 }
 if(m==WIRE||m==BAND){
  base=m==WIRE?V(.26,.333,.301):V(.082,.154,.142);
  spec=.53;sharp=31;
 }
 if(m==DROP){
  V col=environment(reflected)*(.32f+.65f*fres)+V(.32,.43,.128)*(.62f-.31f*n.z);
  col+=V(1,.98,.79)*(1.62f*highlight(dk,42)+.47f*highlight(dr,77));
  col+=V(.66,.93,.95)*(highlight(df,99)+.39f*pulse((n.z+.1f)*8));
  return col;
 }
 if(m==LEAF||m==LITTER||m==VEIN){
  float b=abs(v-.5f)*2,n1=noise(u*8,v*6),n2=noise(39*u,28*v),n3=noise(u*116,v*71);
  float phase=u-.18f*b-.039f*b*b+.021f*n2;
  float primary=ridge(phase*9.41f,17),secondary=ridge(phase*33-4*v+.34f*n3,21);
  float spine=pulse(b*41);
  base=mix({.023,.139,.068},{.39,.641,.109},sat(.49f*n1+.31f*n2+.34f*n3-.15f));
  if(m==LITTER)base=V(.65,.29,.061)*(.31f+.46f*n1+.24f*n2+.17f*n3);
  base+=V(.37,.37,.11)*(.67f*spine+.25f*primary+.19f*secondary);
  if(m==VEIN)base={.37,.54,.099};
  base+=V(.33,.31,.043)*sat(rim-.21f);
  spec=.13f+.24f*n2;sharp=24;
 }
 V c=base*(V(.34,.32,.31)+V(.96,.84,.68)*(key*shadowing)+V(.29,.49,.5)*rim+V(.47,.41,.37)*bounce);
 c+=V(.96,.91,.77)*(spec*shadowing*highlight(dk,sharp));
 c+=V(.49,.81,.9)*(spec*(highlight(dr,sharp*.6f)+.46f*highlight(df,sharp)));
 c+=V(.86,.64,.31)*(fres*.23f*sat(.28f+n.z+rim)*(.26f+spec));
 c+=V(.59,.89,.98)*(sat(rim-.12f)*fres*(.26f+spec*.5f));
 return c;
}
// Soft out-of-focus canopy highlights at a distant plane, close to the
// entrance pupil shape. Dust flecks in the sun at a separate depth.
void lightflecks(){
 bool lab=shot=="maze"||shot=="choice";
 if(lab)return;
 for(int k=0;k<201;k++){
  bool dust=k<43;
  float u=rng(k+9521)*1.44f-.73f+.22f*lookAxis.x+.118f*C.x/span;
  float v=rng(1134+k)*1.62f-.48f+.16f*lookAxis.z+.022f*sinf(timep*2.7f+k);
  if(dust){u+=.13f*timep;v-=timep*.21f;}
  float r=dust?.0009f+.004f*rng(k+552):.006f+.094f*sq(rng(99+k));
  V tint=k%5==1?V(1,.75,.22):k%3==0?V(.58,.93,.53):V(.22,.6,.35);
  tint=tint*(.053f+.49f*sq(rng(661+k)));
  int x=W*(.5f+u),y=H*.5f-v*W;float rad=max(1.f,W*r),ir=1/sq(rad);
  for(int j=max(0,int(y-rad-1));j<=min(H-1,int(y+rad+1));j++)for(int i=max(0,int(x-rad-1));i<=min(W-1,int(x+rad+1));i++){
   int id=i+j*W;
   if(pixels[id].d>0&&(!dust||1/pixels[id].d<focus*.85f))continue;
   float t=(sq(i-x)+sq(j-y))*ir;
   if(t<1)hdr[id]+=tint*(smooth(1.f,dust?.08f:.63f,t)*(.76f+.24f*t*t));
  }
 }
}
void dof(){
 for(int pass=0;pass<4;pass++){
  bool vertical=pass&1;
  int outer=vertical?W:H,count=vertical?H:W,stride=vertical?W:1;
  #pragma omp parallel num_threads(2)
  {
   vector<V> sums(count+1);
   #pragma omp for schedule(static)
   for(int i=0;i<outer;i++){
    int root=vertical?i:i*W;
    for(int j=0;j<count;j++)sums[j+1]=sums[j]+hdr[root+j*stride];
    for(int j=0;j<count;j++){
     int id=root+j*stride,r=(radius[id]+(pass<2?1:0))/2;
     int a=max(0,j-r),b=min(count,j+r+1);
     V out=(sums[b]-sums[a])/(b-a);
     if(!r&&pass<2&&j>0&&j+1<count)out=out*.59f+(hdr[id-stride]+hdr[id+stride])*.205f;
     work[id]=out;
    }
   }
  }
  hdr.swap(work);
 }
}
unsigned char encode(float c,float grain){
 c=1.09f*c-.016f;
 if(c>.8f)c=1.f-.2f/(1+5*(c-.8f));
 return (unsigned char)(255.99f*sat(c+grain));
}
void render(int index){
 fill(pixels.begin(),pixels.end(),Fragment{});
 #pragma omp parallel sections num_threads(2)
 {
  #pragma omp section
  draw<true>();
  #pragma omp section
  draw<false>();
 }
 #pragma omp parallel for schedule(dynamic,8) num_threads(2)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int id=y*W+x;
  float a=(x-W*.5f)/W,b=(H*.5f-y)/W;
  Fragment f=pixels[id];
  V dir=lookAxis+(right0*a+up*b)*(span/D);
  if(f.d==0&&dir.z<-.018f&&origin.z>0&&shot!="maze"&&shot!="choice")
   f={Z,a,b,-dir.z/origin.z,EARTH};
  if(f.d==0){
   hdr[id]=canopy(a+.2f*lookAxis.x,b+.21f*lookAxis.z);
   radius[id]=max(1,W/107);continue;
  }
  float depth=1/f.d;
  V p=origin+dir*depth;
  float shadowing=shadeMap(p);
  V c=color(f,p,unit(dir),shadowing);
  float near=0;
  if(x>14&&x<W-15&&y>14&&y<H-15&&f.m!=IRIS){
   for(int k:{-4,4,-4*W,4*W,11*W+7,-11*W-7,7*W-12,12-7*W}){
    float delta=(pixels[id+k].d-f.d)*depth*D/span;
    near+=smooth(.001f,.014f,delta)*smooth(.13f,.032f,delta);
   }
  }
  c=c*(1-.048f*near*sat((min(min(x,W-1-x),min(y,H-1-y))-15)*.055f));
  if(f.m==EARTH||f.m==LEAF||f.m==BARK||f.m==LITTER){
   float ds=11.4f/span;
   float gap=noise((p.x+p.z*.69f)*ds+timep*.51f,(p.y+p.z*.31f)*ds);
   c=c*mix(V(.61,.78,.85),V(1.1,1.08,.96),smooth(.21f,.81f,gap));
  }
  float haze=smooth(.6f,3.8f,(depth-focus)/span);
  if(haze>0){
   c=mix(c,canopy(a,b),.39f*haze);
   float shaft=a-.53f*b+.08f*timep;
   c+=V(.99,.88,.52)*(haze*(.075f*bell(9*(shaft+.28f))+.038f*bell(31*(shaft+.13f))));
  }
  float CoC=abs(focus*f.d-1)*blur*W;
  radius[id]=int(min(W*.044f,CoC)+.5f);
  hdr[id]=c;
 }
 lightflecks();
 dof();
 #pragma omp parallel for num_threads(2)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int id=y*W+x;
  float a=(x-W*.5f)/W,b=(H*.5f-y)/W;
  V c=hdr[id]*(1-.34f*sat(1.47f*a*a+b*b));
  c=c*V(1.028,1.014,.99)+V(.004,.016,.027);
  float grain=(rng(id+11731*index)-.5f)*.012f;
  outputBytes[3*id]=encode(c.x,grain);
  outputBytes[3*id+1]=encode(c.y,grain);
  outputBytes[3*id+2]=encode(c.z,grain);
 }
}
int main(int argc,char** argv){
 if(argc!=7)return 2;
 shot=argv[1];W=atoi(argv[2]);H=atoi(argv[3]);
 int first=atoi(argv[4]),count=atoi(argv[5]),total=atoi(argv[6]);
 if(W<1||W>4096||H<1||H>4096||count<1||first<0||total<1||total>100000||first>total-count)return 2;
 for(int j=0;j<512;j++)for(int i=0;i<512;i++)lut[j][i]=rng(j*512+i);
 pixels.resize(W*H);hdr.resize(W*H);work.resize(W*H);outputBytes.resize(3*W*H);radius.resize(W*H);
 vertices.reserve(177000);faces.reserve(285000);
 for(int i=first;i<first+count;i++){
  if(!setup((i+.5f)/total))return 3;
  render(i);
  if(fwrite(outputBytes.data(),1,outputBytes.size(),stdout)!=outputBytes.size())return 4;
 }
 return 0;
}
