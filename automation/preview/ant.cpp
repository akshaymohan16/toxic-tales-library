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
enum {LEAF,RIM,NECTAR,WATER,CUTICLE,THORAX,HEAD,JOINT,EYE,SET,MANDIBLE,LEG,DARK,LIP,VEIN,GOLD};
struct Vertex{V p,n;float a=0,b=0;};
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
void ell(V c,V size,unsigned mat,int r=10,float tilt=0,float twist=0,float turn=0,float pinch=0);
float time0,imp,tfall,fall,fallamt,sway,xb;V tumbling,offset;float spin;
bool ant=false;
V rotAnt(V p){return rot(ry(rz(p,.07),.022*sway),tumbling,spin);}
V world(V p){return ant?rotAnt(p)+offset:p;}
V normal(V p){return ant?rotAnt(p):p;}
void ell(V c,V size,unsigned mat,int r,float tilt,float twist,float turn,float pinch){
 auto rot0=[=](V p){return rz(ry(rx(p,twist),tilt),turn);};
 mesh(r,2*r,mat,[&](float u,float v){
  float t=(u-.5)*PI,a=v*tau;
  float x=sinf(t),q=cosf(t),fac=1+pinch*x;
  V b(x,q*cosf(a),q*sinf(a)); V p=b*size*V(1,fac,fac);
  V n=V((x-pinch*q*q/fac)/size.x,b.y/size.y/fac,b.z/size.z/fac);
  return Vertex{world(c+rot0(p)),normal(norm(rot0(n))),x,a};
 });
}
void tube(V a,V b,float ra,float rb,unsigned mat,int res=8){
 V d=norm(b-a),u=norm(cross(d,abs(d.z)>.94?V(0,1,0):V(0,0,1))),v=cross(d,u);float diff=(ra-rb)/len(b-a);
 mesh(1,res,mat,[&](float t,float w){V s=u*cosf(tau*w)+v*sinf(tau*w);return Vertex{world(mix(a,b,t)+s*(ra+(rb-ra)*t)),normal(norm(s+d*diff)),t,w};});
}
void arc(V p,V q,V r,float a,float b,int mat,int count=6,int res=8){
 V s=p;float last=a;for(int i=1;i<=count;i++){float u=float(i)/count;V next=mix(mix(p,q,u),mix(q,r,u),u);float z=a+u*(b-a);tube(s,next,last,z,mat,res);s=next;last=z;}
}
float disp(float t){return t<0?0:-1.06f*sinf(t*10.8f)*expf(-2.95f*t);}
float leaf(float x,float y){
 float a=x+.32f,b=y-1.6f;
 return disp(imp)*(1+.115f*x)+.036f*x-.018f*b*b-.017f*a*a+.04f*sinf(x*1.7f+y*.9f)+.008f*sinf(y*6.7f+x*2.7f)+.013f*cosf(x*4.8f-b*1.4f);
}
float edge(float x){return 1.65f-3.85f*sqrtf(max(0.f,1-sq((x+1.5f)/6.7f)))+.067f*cosf(4*x+.6f)+.018f*cosf(13*x);}
void foliage(){
 auto pt=[](float u,float v){float x=-7.65+12.8*u,y=edge(x)*(1-v)+v*5.7;return V(x,y,leaf(x,y));};
 mesh(270,115,LEAF,[&](float u,float v){
  V p=pt(u,v);V n=norm(cross(pt(u+.0001,v)-pt(u-.0001,v),pt(u,v+.0001)-pt(u,v-.0001)));
  return Vertex{p,n,u,v};
 });
 mesh(260,12,RIM,[&](float u,float v){V n={0,cosf(tau*v),sinf(tau*v)};return Vertex{pt(u,0)+n*(.042f+.009f*cosf(36*u)),n,u,v};});
 for(int j=0;j<20;j++){
  float x=-5+.49f*j+.21f*rand1(815+j),y=edge(x)+.035f;float r=.015+.068*powf(rand1(997+j),3);
  ell({x,y,leaf(x,y)+.025f},{r,r,r*.75f},WATER,7);
 }
 for(int j=0;j<125;j++){
  float x=-4+8*rand1(12+j),y=edge(x)+.14f+rand1(174+j)*4.7;
  float r=.013f+powf(rand1(384+j),7)*.115f;
  bool under=j%4==0;
  if(under&&abs(y)<.85&&abs(x)<2)continue;
  ell({x,y,leaf(x,y)+(under?-.23f:.26f)*r},{r*1.07f,r,r*.86f},under?NECTAR:WATER,8);
 }
}
void arthropod(){
 ant=true;
 float t=time0,f=sm(3.92,4.11,t),swing=4.8f*min(1.75f,t)+max(0.f,t-3.25f)*1.1f;
 // Dark tapered gaster, intersegmental membranes and thoracic waist.
 V g={-1.02f,0,-.038f-.037f*sinf(2*swing)};
 ell(g,{.665,.419,.415},CUTICLE,32,-.09,0,0,.26);
 ell({-.464,0,.045},{.167,.137,.134},JOINT,15,-.31);
 ell({-.321,0,.072},{.14,.097,.109},THORAX,12,.07);
 ell({-.197,0,.014},{.108,.118,.15},DARK,11,-.29);
 ell({-.056,0,-.025},{.206,.184,.198},THORAX,19,.17);
 ell({.14,0,.013},{.253,.187,.178},THORAX,21,-.10);
 ell({.337,0,.022},{.244,.228,.226},THORAX,20,-.06);
 ell({.53,0,.071},{.195,.132,.128},DARK,16,-.16);
 // The head moves toward the substrate as the palps test it.
 float nod=.055f*sinf(t*5.8f)-.025f,turn=-.14f+.034f*cosf(6*t);
 V h={.90,0,.045f+.033f*cosf(swing)};
 auto H=[&](V p){return h+rz(ry(p,nod),turn);};
 ell(h,{.425,.394,.383},HEAD,34,nod,0,turn,-.05);
 for(int side:{-1,1}){
  float k=side;
  V eye=H({.108,k*.343f,-.074});ell(eye,{.135,.069,.132},EYE,24,nod,-k*.20,turn-k*.22);
  V a=H({.242,k*.191f,.18}),b=H({.4,k*.159f,.232}),c=H({.529,k*.031f,.21f+.017f*cosf(6*t)});
  ell(a,{.161,.126,.112},MANDIBLE,14,-.3,0,turn);
  tube(a,b,.086,.073,MANDIBLE,12);arc(b,b+V(.132,0,.077),c,.077,.007,MANDIBLE,8,12);
  for(int j=0;j<4;j++){V w=mix(b,c,.18f*j);tube(w,w+V(.045,-k*.056f,.008),.022,.003,DARK,6);}
  for(int j=0;j<2;j++){a=H({.33f,k*(.086f+.029f*j),.212});b=a+V(.11f,k*.12f,.109f+.034f*cosf(t*17+j));c=b+V(.08f,-k*.073f,.061f);arc(a,b,c,.016,.009,LEG);ell(c,V(.012),JOINT,6);}
  // Elbowed antenna with tapering flagellum and three-segment club.
  a=H({.33f,.175f*k,-.05f});
  b=H({.69f+.06f*sinf(t*7+k),k*(.56f+.13f*sinf(5*t+k)),-.25f+.129f*cosf(7*t+2*k)-f*.21f});
  c=H({1.07f+.12f*sinf(8*t+k),k*(.68f+.11f*cosf(t*10+k)),.22f+.2f*sinf(9*t+2*k)-f*.29f});
  ell(a,{.057,.06,.062},DARK,10);tube(a,b,.023,.032,LEG,11);ell(b,V(.035),JOINT,9);
  V q=mix(b,c,.6f)+V(.086,k*.04f,-.12),last=b;
  for(int j=1;j<=10;j++){float u=j/10.f;V next=mix(mix(b,q,u),mix(q,c,u),u);float r=.019f+.008f*(j>7);
   tube(last,next,r*.76,r,LEG,10);ell(next,V(r*.91),j==10?GOLD:JOINT,6);last=next;}
  for(int j=0;j<3;j++){
   float z=1-2*(int(j+side+1)%2);
   float phase=swing*2.24f+(j%2)*PI+(k>0?PI:0);
   float s=cosf(phase),up=max(0.f,-sinf(phase)),dx=j==0?-.98f:j==1?.04f:.94f;
   V base={.057f+.206f*j,k*.121f,.029};
   V hip=base+V(.111f*dx,k*.166f,.101);
   V knee=hip+V(.43f*dx+.043f*s,k*(.32f+.088f*j),-.265f-.12f*up+(j==2?.31f:0.f));
   V foot={base.x+.922f*dx+.102f*s,k*(.79f+.072f*(1-j)),0};
   V fp=world(foot);foot.z=leaf(fp.x,fp.y)-max(offset.z,leaf(xb,0)-.75f)-.025f-.175f*up+.020f*foot.x*sway;
   foot.z=foot.z*(1-f)+f*(.565f+.285f*cosf(t*11+phase));
   foot.x+=f*.21f*sinf(t*12+phase);
   float tipSign=j==0?-1.f:1.f;
   V ankle=mix(knee,foot,.72f)+V(.044f*dx,k*.119f,.035f);
   auto joint=[](V a,float r){ell(a,V(r),JOINT,9);};
   auto segment=[](V a,V b,float r,float e,float l,V dn){
    V m=mix(a,b,.36f)+dn;tube(a,m,r,e,LEG,10);tube(m,b,e,l,LEG,10);
    for(int j=1;j<=13;j++){float q=j/14.f;V p=mix(a,b,q)+dn*sinf(q*PI);float w=rand1(53*j);V n=norm(cross(b-a,V(w,sinf(j),cosf(j))));V h=p+n*.024f;tube(h,h+n*(.025f+w*.051f)+(b-a)*.024f,.003f,.0002f,SET,4);}
   };
   joint(base,.081);tube(base,hip,.075,.056,THORAX,12);joint(hip,.059);
   segment(hip,knee,.055,.066,.042,{0,0,-.025f});joint(knee,.046);
   segment(knee,ankle,.032,.039,.034,{.013f*dx,0,.007f});joint(ankle,.035);
   V prev=ankle;
   for(int l=1;l<=5;l++){float q=l*.2f;V p=mix(ankle,foot,q)+V(-.034f*tipSign,.022f*k,.037f)*sinf(q*PI);tube(prev,p,.025-.002*l,.021-.001*l,LEG);joint(p,.019);prev=p;}
   for(int l:{-1,1})arc(foot,foot+V(.04f*tipSign,.024f*l,.077),foot+V(.098f*tipSign,.041f*l,.018f),.018,.002,MANDIBLE,4,6);
  }
  for(int j=0;j<2;j++)tube({-.04f,.116f*k,-.11f},{-.24f,(.20f+.033f*j)*k,-.28f},.036f,.003f,THORAX,7);
 }
 for(int j=0;j<400;j++){
  float a=rand1(j+9001)*tau,b=rand1(j+2369)*2-1;
  V d={b,sqrtf(1-b*b)*cosf(a),sqrtf(1-b*b)*sinf(a)};
  V p=j<280?g+ry(d*V(.64f,.409f*(1+.26f*b),.409f*(1+.26f*b)),-.09f):H(d*V(.416,.384,.378));
  tube(p,p+d*(.035f+.042f*rand1(j+113))+V(j<280?-.033f:.02f,0,0),.0032,.0002,SET,4);
 }
 ant=false;
}
float targetX=.38,targetY=.055;
void rain(){
 if(time0<1.75)return;
 float c=max(0.f,imp),travel=-min(0.f,imp);
 float r=1.145;
 float w=.021*sinf(9*time0);
 if(c<.235){
  float t=sm(0,.255,c),f=.234+.766*(1-t);
  V sz=V(r*(1+w),r*(1+w),r*(1-2*w))*V(1/sqrtf(f),1/sqrtf(f),f);
  ell({targetX-.52f*travel,targetY,leaf(targetX,targetY)+sz.z+travel*(3.28f-.36f*travel)-.031f-.205f*t},sz,WATER,52,0,0,0,-.015f);
 }
 if(c<=0)return;
 float x0=targetX,y0=targetY;
 if(c<.74){
 auto point=[&](float u,float v){
  float a=tau*u,progress=sm(0,.35,c),d=min(1.f,c/.49f),flute=.21f*sinf(13*a+1.6f)+.073f*sinf(24*a)+.098f*sinf(7*a);
  float radial=.56+2.32f*powf(d,.73f)+.37f*v+.16f*sinf(PI*v)+.25f*v*flute;
  float x=x0+cosf(a)*radial,y=y0+sinf(a)*radial;
  float h=(.13f+1.33f*(.74f+flute)*sinf(PI*sm(-.08,.7,c)))*sm(0,.16,c)*sm(.74,.52,c);
  return V(x,y,leaf(x,y)-.04+v*h+.06f*v*progress);
 };
 mesh(224,16,WATER,[&](float u,float v){
  V p=point(u,v);V n=norm(cross(point(u+.0002,v)-point(u-.0002,v),point(u,v+.0002)-point(u,v-.0002)));
  return Vertex{p,n,0,0};});
 for(int j=0;j<56;j++){
  float u=j/56.f;V p=point(u,1);float z=(.04+.063*rand1(j+2336))*sm(.7f,.45f,c);
  if(z>.01)ell(p,{z,z,z*1.25f},WATER,6);
 }
 }
 for(int i=0;i<64;i++){
  float t=c-.02f-.14f*rand1(i+301);if(t<0)continue;
  float a=tau*rand1(i+58),v0=2.73f+4.8f*rand1(47+i),r=.02f+.12f*sq(rand1(i+109));
  float d=.92+t*(1.55+3.1*rand1(i+400));
  float x=x0+cosf(a)*d,y=y0+sinf(a)*d,z=.04+disp(c-t)+t*v0-5.22*t*t;
  if(z<leaf(x,y)&&y>edge(x))continue;
  ell({x,y,z},{r,r,r*(1+.69f*sm(.36f,.04f,t))},WATER,10,.64f*cosf(a),-.57f*sinf(a));
 }
 if(c<1.5)ell({targetX-.38f*c,targetY,leaf(targetX,targetY)-.008f},{1.37f,1.08f,.50f*expf(-c*4)+.065f},WATER,24);
}
V center,fwd0,right0,up;float width,distance0,lens;
void setup(float t){
 vs.clear();ts.clear();time0=t;imp=t-3.85;tfall=max(0.f,t-3.955f);float u=tfall;
 sway=sinf(t*13.4);tumbling=norm({.53,-1,.37});
 spin=u*(3.42f+.51f*u);
 xb=-.35f+.48f*min(1.75f,t)+.052f*max(0.f,t-1.75f);
 float z=leaf(xb,0)-.672f+.023f*sway;
 float last=disp(.105f)-.736f;
 fall=4.5f*u+1.81f*u*u;
 offset={xb-.42f*u,0,u>0?last-fall:z};
 float elevation,yaw;
 if(t<1.75){
  width=4.73f-(.27f*t);center={xb+.13f,-.176,-1.35f+.03f*t};
  elevation=.038+.02f*t;yaw=.305f-.35f*t;distance0=11;lens=.171;
 }else if(t<3.25){
  float dt=t-1.75f;width=4.41f+.375f*dt;
  float h=1.08f+(3.85f-t)*(3.28f-.36f*(3.85f-t));
  center={targetX-.52f*(3.85f-t),0,h*(.87f-.048f*dt)};
  elevation=-.41f+.18f*dt;yaw=.29f-.19f*dt;distance0=12;lens=.48;
 }else{
  float g=max(0.f,t-3.25f);
  center={.37f-.19f*u,0,-.96f-.67f*sm(0,.48f,u)-min(6.9f,.77f*fall)};
  yaw=.15f-.081f*g;elevation=-.031f+.050f*sm(0,.94f,u);distance0=14;
  width=6.77f-.48f*g;lens=.18;
 }
 fwd0=norm(V(-sinf(yaw)*cosf(elevation),cosf(yaw)*cosf(elevation),sinf(elevation)));
 right0=norm(cross(fwd0,V(0,0,1)));up=cross(right0,fwd0);
 foliage();arthropod();rain();build();
}
struct Disc{float u,v,r,blur;V col;};
constexpr int X=1080,Y=1792;V backbuf[X*Y];
void initbg(){
 vector<Disc> bs;
 for(int i=0;i<190;i++){
  float x=rand1(i+811),y=rand1(i+238),r=.002+.065f*powf(rand1(i+1234),2);
  V base=rand1(137+i)<.71?V(.33,.51,.22):V(1,.79,.34);
  V c=base*(.03f+.38f*powf(rand1(i+600),3))*(.34f+.66f*sm(.08f,.32f,fabsf(x-.57f)));
  bs.push_back({x,y,r,.003f+.024f*rand1(i+200),c});
 }
 #pragma omp parallel for schedule(dynamic)
 for(int y=0;y<Y;y++)for(int x=0;x<X;x++){
  float u=x/float(X),v=y/float(Y);
  float w=noise(u*5+v*1.6,v*3)*.65+noise(8*u-1.9*v,v*7)*.29+.12*noise(u*11,v*11);
  float sun=expf(-sq((u-.17f)/.22f)-sq((v-.23f)/.25f));
  V c=mix({.009,.057,.058},{.02,.325,.203},sq(w));
  c+=V(.47,.51,.104)*(sun*(.24+.87*w));
  c+=V(.009,.17,.165)*(sm(.59,.87,u)*(.44+.51*w));
  for(Disc d:bs){
   float a=(u-d.u)*.64,b=v-d.v;
   float t2=a*a+b*b;if(t2>sq(d.r+d.blur))continue;
   float f=sqrtf(t2);
   c+=d.col*(sm(d.r+d.blur,d.r-.7f*d.blur,f)*(.84f+.23f*sm(d.r-.75*d.blur,d.r,f)));
  }
  backbuf[y*X+x]=c;
 }
}
V background(float x,float y){
 float du=.52f+(.60f*x)+.027f*center.x+.23f*fwd0.x,dv=.5f+.37f*y-.009f*center.z+.13f*fwd0.z;
 float px=du*(X-1),py=dv*(Y-1);
 int ix=max(0,min(X-2,(int)px)),iy=max(0,min(Y-2,(int)py));
 V *b=backbuf+iy*X+ix;
 return mix(mix(b[0],b[1],sat(px-ix)),mix(b[X],b[X+1],sat(px-ix)),sat(py-iy));
}
V reflect(V d,V n){return d-2*dot(n,d)*n;}
inline float glint(V d,V l,float p){return expf((dot(d,l)-1)*p);}
const V key=norm({-.71,-.54,.48}),rim=norm({-.8,.6,-.14}),warm=norm({.98,-.19,-.12}),top=norm({-.49,.11,.95});
V sky(V dir){
 float f=noise(dir.x*4+dir.z*2+5,dir.y*3-dir.z*2);
 V sky=mix({.008,.056,.055},{.25,.44,.17},sq(f));
 sky+=V(.22,.26,.23)*sm(.01,.9,dir.z)+V(.44,.49,.42)*sm(.65,1,dir.z);
 sky+=V(.9,.95,1)*(glint(dir,key,20)*1.5f+glint(dir,rim,48)*2.1f);
 sky+=V(1,.79,.39)*glint(dir,warm,29)*1.7;
 sky+=V(.38,.47,.54)*expf(-sq((dir.y+.8f)*14))*sm(.1,.45,dir.z);
 sky+=V(1,.96,.80)*expf(-sq((dir.z-.64f)*18))*sm(-.1,-.38,dir.x);
 float horizon=sm(-.46f,.65f,dir.z); float bush=noise(dir.x*7.+dir.y*3.47,dir.y*5.2+dir.z*4.1);
 sky+=V(.29,.50,.53)*(sm(.38,.68,bush)*sm(.07,.82,horizon)*(.47+.53*noise(dir.x*24+dir.z*3,dir.y*16)));
 sky+=V(.44,.55,.66)*expf(-sq((dir.z-.25f-.12f*dir.x)*17))*sm(-.06,.35,dir.x);
 return sky;
}
float linefloat(float t,float b){float a=t-floorf(t+.5);return expf(-sq(a/b));}
V leaf_col(V p,float u,float v,V n,V d){
 float x=p.x,y=p.y,core=1.23f+.093f*x+.067f*sinf(x*1.1);
 float b=abs(y-core),q=x-1.03f*b+.146f*b*b+.11f*sinf(x+b*.7);
 float j=noise(x*4,y*6),m=noise(12*x+j,14*y),s=noise(x*83,y*76);
 float l=q*1.11f+.045f*j;
 float v1=linefloat(l,.041f),v2=linefloat(l*4.9f+3.55f*b+.21f*m,.043f);
 float vein0=expf(-b*9),distEdge=fabsf(y-edge(p.x));
 float v3=linefloat(15*x-3*y+j*1.9f+.21*m,.061f);
 float vein=.55f*v1+.25f*v2+.16f*v3+.65f*vein0;
 float lum=.05f+.60f*noise(x*.7,y*.71f)+.31f*j+.21*m+.16*s;
 float blade=sm(-2.87,2.52,x+.5f*y);
 V c=mix({.14,.36,.065},{.69,.86,.159},sat(lum*.78f-.31f*blade+.08f));
 c+=V(.19,.132,.095)*vein;
 c=mix(c,V(.80,.37,.075),.81f*sm(.103f,.009f,distEdge));
 c+=V(.22,.17,.04)*expf(-sq((distEdge-.157f)*24));
 float gleam=glint(reflect(d,n),top,10);
 c+=V(.36,.41,.30)*gleam*(.48f+.48f*m);
 float so=expf(-sq((x-.31f)*1.05f)-sq(y*1.34f))*sm(1.1f,.0f,abs(imp));
 V color=mix(c,c*V(.55,.61,.57),so);
 if(n.z<0){
  color=color*V(.82,.92,.72);
  if(time0<4.2) {
   Ray sh(p+V(0,0,-.001f),norm(V(.37,-.21,-.91)),1.12f);
   rtcIntersect1(scene,&sh,nullptr);
   if(sh.geom!=~0u)color=color*(.63f+.37f*sm(.01,.90,sh.far));
   color=color*(1-.22f*expf(-sq((p.x-xb)*.62f)-sq(p.y*.93f))*(1-sm(3.97,4.2,time0)));
  }
 }
 float edgeLight=sm(.4,.0,distEdge);color+=V(.157,.162,.021)*edgeLight;
 return color;
}
V shade(Ray &b,int depth,float sx,float sy){
 rtcIntersect1(scene,&b,nullptr);
 if(b.geom==~0u)return !depth?background(sx,sy):sky(b.d);
 Tri tri=ts[b.prim];Vertex a=vs[tri.x],q=vs[tri.y],s=vs[tri.z];
 float u=a.a+(q.a-a.a)*b.u+(s.a-a.a)*b.v;
 float v=a.b+(q.b-a.b)*b.u+(s.b-a.b)*b.v;
 V d=b.d,p=b.o+d*b.far;
 V n=norm(a.n+(q.n-a.n)*b.u+(s.n-a.n)*b.v);
 int mat=tri.mat; bool inside=dot(n,d)>0;if(inside)n=-n;
 V R=reflect(d,n);float front=sat(-dot(d,n)),fres=powf(1-front,2.4);
 if(mat==LEAF)return leaf_col(p,u,v,n,d);
 if(mat==RIM)return mix(V(.43,.076,.033),V(1,.70,.16),.29f+.19f*n.z+.34f*fres+.12f*noise(u*113,v*4))+V(.4,.24,.1)*glint(R,key,16);
 if(mat==WATER||mat==NECTAR){
  float ratio=inside?1.333f:1/1.333f;
  float cost=1-ratio*ratio*(1-front*front);
  V rd=cost>0?norm(d*ratio+n*(ratio*front-sqrtf(cost))):R;
  V trans;
  if(depth>=3)trans=sky(rd);
  else{Ray secondary(p+rd*.00064f,rd);trans=shade(secondary,depth+1,sx,sy);}
  if(inside&&cost>0)return trans*.94;
  float refl=.083f+.84f*powf(1-front,3.8f);
  V env=sky(R);
  V c=mix(trans,env,refl);
  c+=V(.9,.97,1)*(1.55f*glint(R,key,68)+.71f*glint(R,rim,34)+.65f*glint(R,top,83));
  c+=V(.59,.83,.62)*(.35f*glint(R,warm,40)+.16f*fres);
  c+=V(.04,.087,.07)*sm(.15f,.85f,n.z);
  if(mat==NECTAR)c=c*V(1.1,.71,.24)+V(.17,.067,.002);
  return c;
 }
 V base(.46,.19,.04);float spec=.47,power=59,edge0=.55;
 float rough=noise(75*(p.x+p.y),83*(p.z-p.y));
 if(mat==LEG){base={.61,.26,.046};base=base*(.78f+.22f*sinf(PI*u));spec=.42;edge0=.84;}
 if(mat==JOINT||mat==DARK){base={.175,.048,.018};spec=.46;edge0=.47;}
 if(mat==THORAX||mat==HEAD){base=mat==HEAD?V(.42,.112,.018):V(.55,.166,.024);base=base*(.89f+.19f*rough);power=39;spec=.42;}
 if(mat==MANDIBLE){base={.378,.088,.017};spec=.60;}
 if(mat==GOLD){base={.94,.45,.04};}
 if(mat==SET)return V(.84,.59,.22)*(.46+.49*fres);
 if(mat==CUTICLE){
  float h=u+.045f*cosf(v*2)+.026f*cosf(v*3);
  float ac=.1f+.09f*sinf(h*14);
  float line=expf(-sq((h+.73f)*36))+expf(-sq((h+.48f)*31))+expf(-sq((h+.19f)*29))+expf(-sq((h-.18f)*29));
  float rim2=h<.32f?linefloat((h+.019f)*3.2f+.62f,.074f):0;
  base=V(.25,.069,.018)*(.74f+ac+.12f*rough)+V(.35,.18,.047)*line;
  base=base*(1-.46f*rim2);
  spec=.66f*(1-.39f*line);power=83;edge0=.66;
 }
 if(mat==EYE){base={.029,.025,.021};float facet=.55f+.4f*linefloat(u*24+.4f*sinf(58*v),.34f);spec=.70f*facet;power=126;edge0=.20;}
 float k=sat(dot(n,key)),m=sat(dot(n,rim)),r=sat(dot(n,warm));
 float refl=spec*(.61f*glint(R,key,power)+.38f*glint(R,rim,1.5f*power)+.39f*glint(R,warm,power));
 float ao=1;
 if(depth<1&&k>.02){
  Ray occ(p+n*.001f,key,1.15f);rtcOccluded1(scene,&occ,nullptr);if(occ.far<0)ao=.37;
 }
 V env=sky(R);
 float edge1=sm(.35,1,m)+sm(.2,.90,r);
 float metal=mix(V(.62),V(1),rough).x;
 V C=base*(V(.38,.36,.32)+V(.79,.74,.57)*(k*ao)+V(.93,.68,.44)*r+V(.36,.40,.48)*m);
 C+=V(1,.88,.62)*(.9f*refl+edge0*fres*.35f)*metal;
 C+=V(.92,.56,.14)*(edge1*.39f+fres*.28f)*edge0;
 C+=env*(.142f+.29f*fres)*metal;
 if(mat==EYE) C=C*.57+V(1,.97,.91)*(1.7f*glint(R,norm(V(-.35f,-.89f,.24f)),75)+.96f*glint(R,key,130)+.14f*glint(R,top,12));
 C+=V(.19,.09,.03)*sm(.33f,-.8f,n.z)*edge0;
 return C;
}
int main(int argc,char**argv){
 int start=atoi(argv[1]),end=atoi(argv[2]),W=atoi(argv[3]),H=W*16/9,n=atoi(argv[4]);
 dev=rtcNewDevice("threads=5");omp_set_num_threads(5);
 initbg();
 vector<unsigned char> data(3*W*H);double begin=omp_get_wtime();
 for(int i=start;i<=end;i++){
  double m=omp_get_wtime();setup((i+.16f)/24.f);
  #pragma omp parallel for schedule(dynamic,4)
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
   V color;float px=(x+.5f-W*.5f)/W,py=(y+.5f-H*.5f)/W;
   unsigned seed=(x+W*y)*1057;
   float angle=rand1(seed)*tau;
   for(int j=0;j<n;j++){
    float a=(j+.5f)/n-.5f,b=fmodf(.5f+(j-(n-1)*.5f)*.61803398875f+9,1.f)-.5f;
    float ds=cosf(angle),ss=sinf(angle);float xx=px+(ds*a-ss*b)/W,yy=py+(ss*a+ds*b)/W;
    V p=center+right0*(xx*width)-up*(yy*width);
    float rad=lens*sqrtf((j+.15f)/n),phi=angle+j*2.39996f;
    V origin=center-fwd0*distance0+(right0*cosf(phi)+up*sinf(phi))*rad;
    Ray r(origin,norm(p-origin));
    V c=shade(r,0,xx,yy);
    color+=c;
   }
   V c=color/(float)n;c=c*V(1.04f,1.01f,1.03f);
   float dark=1-.29f*sm(.41f,1,sqrtf(sq(px*1.22f)+sq(py)));
   c=c*dark;
   float grain=(rand1(seed+737*i)-.5)*.011;
   auto out=[&](float q){q=q<.78f?q:.78f+.22f*(1-expf(-4.54f*(q-.78f)));return (unsigned char)(sat(q+grain)*255.99);};
   int ofs=(x+W*y)*3;data[ofs]=out(c.x);data[ofs+1]=out(c.y);data[ofs+2]=out(c.z);
  }
  rtcReleaseScene(scene);
  fwrite(data.data(),1,data.size(),stdout);fflush(stdout);
  fprintf(stderr,"frame %d %.3fs total %.2fs\n",i,omp_get_wtime()-m,omp_get_wtime()-begin);
 }
}
