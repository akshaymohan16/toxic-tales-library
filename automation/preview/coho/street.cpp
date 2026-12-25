// Rain falling over a Pacific Northwest arterial, procedural animation.
// g++ -O3 -march=native -ffast-math -std=c++17 -fopenmp road.cpp -o road
// ./road 0 144 | ffmpeg -threads 1 -v warning -f rawvideo -s 720x1280 -r 24 -pix_fmt rgb24 -i - -c:v libx264 -preset veryfast -crf 15 -threads 1 -pix_fmt yuv420p -movflags +faststart -an road.mp4
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#include <vector>
#include <random>
#include <cstdint>
using namespace std;
constexpr int W=720,H=1280, SW=1240,SH=1230, SX=620,SY=1090;
constexpr float F=780, PI=3.14159265;
float sat(float x){return min(1.f,max(0.f,x));}
float smooth(float x){x=sat(x);return x*x*(3-2*x);}
float frac(float x){return x-floorf(x);}
float sq(float x){return x*x;}
mt19937 gen(456);
float rnd(){return gen()*(1.f/4294967296.f);}
unsigned hash1(unsigned x){x^=x>>16; x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
float hash2(int x,int y){return hash1((unsigned)x*392173u+(unsigned)y*642091u)*(1.f/4294967296.f);}
struct V{
 float x,y,z;
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator*(float f)const{return {x*f,y*f,z*f};}
 V operator*(V a)const{return {x*a.x,y*a.y,z*a.z};}
 V& operator+=(V a){return *this=*this+a;}
};
V mix(V a,V b,float s){return a+(b-a)*s;}
const V dark{.006f,.012f,.02f}, blue{.27f,.58f,.8f},white{.8f,.94f,1}, orange{1,.32f,.048f}, red{1,.012f,.003f}, aqua{.1f,1,.88f};
V screen[H][W],scene[SH][SW],soft[SH][SW],temp[SH][SW];
float opacity[SH][SW],softmask[SH][SW],prep[SH][SW];
unsigned char out[H][W][3],previous[H][W][3];
float times, camy,camz,camx,yp,cp,sp,cy,sy,focus;
struct P{float x,y,z;};
P proj(float x,float y,float z){
 x-=camx; z-=camz;
 float d=cy*z+sy*x;return {SX+F*(cy*x-sy*z)/d,SY-F*(y-camy)/d,d};
}
void dot(float x,float y,float r,V c,float alpha=1,int mode=0){
 if(r<.1f||x<-r||y<-r||x>=SW+r||y>=SH+r)return;
 float inv=1/sq(r);
 for(int j=max(0,(int)(y-r));j<=min(SH-1,(int)(y+r));j++)
 for(int i=max(0,(int)(x-r));i<=min(SW-1,(int)(x+r));i++){
   float t=(sq(i-x)+sq(j-y))*inv;
   if(t>=1)continue;
   if(mode==0){scene[j][i]=mix(scene[j][i],c,alpha*sat((1-t)*r));opacity[j][i]=1;}
   else if(mode==1)scene[j][i]+=c*(sq(1-t)/(1+t*10));
   else scene[j][i]+=c*(.8f+1.6f*t*t*t);
 }
}
void line(P a,P b,float r,V col,float alpha=1){
 if(a.z<=0||b.z<=0)return;
 float dx=b.x-a.x,dy=b.y-a.y;int n=1+(int)(max(abs(dx),abs(dy))/max(.8f,r*.8f));
 if(n>6000)return;
 for(int k=0;k<=n;k++){float u=float(k)/n;dot(a.x+dx*u,a.y+dy*u,r,col,alpha);}
}
void quad(P a,P b,P c,P d,V col,float alpha=1){
 P v[5]={a,b,c,d,a};if(min({a.z,b.z,c.z,d.z})<=0)return;
 for(int j=max(0,(int)ceil(min({a.y,b.y,c.y,d.y})));j<=min(SH-1,(int)max({a.y,b.y,c.y,d.y}));j++){
  float lo=1e6f,hi=-1e6f;
  for(int i=0;i<4;i++){P A=v[i],B=v[i+1];if((A.y<=j)==(B.y<=j))continue;
   float x=A.x+(B.x-A.x)*(j-A.y)/(B.y-A.y);lo=min(lo,x);hi=max(hi,x);}
  for(int i=max(0,(int)ceil(lo));i<=min(SW-1,(int)hi);i++){scene[j][i]=mix(scene[j][i],col,alpha);opacity[j][i]=1;}
 }
}
void lamp(P p,V c,float r,float strength=1){
 if(p.z<=0||p.x<-120||p.x>=SW+120)return;
 float bokeh=1.5+focus*8+min(3.f,115/p.z);
 float f=r*r/(sq(bokeh)+r*r);float glow=14+min(95.f,r*9);
 dot(p.x,p.y,glow*1.65,c*(strength*.21f),1,1);
 dot(p.x,p.y,glow*.52,c*(strength*.63f),1,1);
 dot(p.x,p.y,sqrt(r*r+bokeh*bokeh),c*(strength*(f*3+.4f)),1,2);
}
void city(){
 gen.seed(173);
 for(int j=0;j<SH;j++){
  float v=sat(1.f-(SY-j)/700.f);
  V base=mix({.002,.007,.026},{.055,.23,.365},v*v*v);
  for(int i=0;i<SW;i++){
   float m=1.f/(1+sq((i-560)*.004f)+sq((j-SY+90)*.007f));
   scene[j][i]=base+V{.09,.21,.23}*m;
  }
 }
 // office blocks, recessed facade windows
 for(int l=0;l<3;l++)for(int k=0;k<37;k++){
  float z=660-l*180+rnd()*60, x=(k-18)*z*.053f;
  float ht=(.06f+rnd()*.23f)*(l==0?.97f:l==1?1.28f:.67f)*z;
  float w=z*(.033f+rnd()*.04f);
  P a=proj(x,ht,z),b=proj(x+w,ht,z),c=proj(x+w,0,z),d=proj(x,0,z);
  if(a.x>SW||b.x<0)continue;
  V body=V{.019,.066,.103}*(.32f+rnd()*.55f+(2-l)*.27f);
  quad(a,b,c,d,body);quad(a,proj(x,ht+3,z),proj(x+w*.6,ht+3,z),b,body);
  quad(a,proj(x-w*.27,ht,z+w*.33),proj(x-w*.27,0,z+w*.33),d,body*.72f);
  if(rnd()<.42)dot(a.x,a.y-7,1.3,red*1.6);
  float step=4*F/z;
  for(float j=a.y+4;j<SY;j+=step){
   bool lit=rnd()<.53; V tint=rnd()<.52?V{1,.61,.27}:V{.43,.88,1};
   for(float i=a.x+2;i<b.x-2;i+=step*.75f)
    if(rnd()<(lit?.42:.08))dot(i,j,step*.19f,tint*(.22f+.93f*rnd()),.67);
  }
  if(rnd()<.24)line(a,proj(x,ht*.44f,z),1,aqua*.68);
 }
 // distant saucer observation tower
 float X=10,Z=380;
 auto Q=[&](float x,float h){return proj(X+x,h,Z);};
 V post{.022,.072,.10};
 for(int s:{-1,1}){
 line(Q(s*12,0),Q(s*3,98),3.7,post);
 line(Q(s*3,98),Q(s*9,145),3.2,post);
 }
 line(Q(0,0),Q(0,155),4.4,post);
 line(Q(0,157),Q(0,185),1.25,white*.8);
 quad(Q(-8,141),Q(8,141),Q(20,152),Q(-20,152),post);
 quad(Q(-20,152),Q(20,152),Q(8,158),Q(-8,158),V{.22,.38,.43});
 line(Q(-18,152),Q(18,152),2.3,V{1,.62,.22}*2);
 line(Q(-13,147),Q(13,147),1.2,orange*2);
 line(Q(-5,159),Q(5,159),1.1,aqua);
 lamp(Q(0,185),red,1.1,.71);
 for(int i=0;i<190;i++){
   int u=rnd()*SW,v=SY-rnd()*53;
   V tint=rnd()<.53f?orange:blue;
   dot(u,v,1+rnd()*5,tint*(.21f+rnd()*.94f),1,2);
   dot(u,v,18,tint*.16f,1,1);
 }
}
void pole(int k,int dir){
 float z=10.4f+21*k,x=dir==1?1.72:-10.5f;
 auto Q=[&](float X,float h){return proj(x-dir*X,h,z);};
 V c{.018,.049,.066};
 float r=max(1.f,F*.083f/(z-camz));
 line(Q(0,0),Q(0,5.7),r,c);
 line(Q(0,5.7),Q(.3,6.35),r*.82,c);
 line(Q(.3,6.35),Q(1,6.65),r*.69,c);
 line(Q(1,6.65),Q(2.6,6.65),r*.62,c);
 line(Q(2,6.64),Q(2.78,6.64),r*1.35,c);
 line(Q(2,6.57),Q(2.76,6.57),r*.8,white*4);
 lamp(Q(2.4,6.52),k%3==1?blue:V{1,.45,.12},r*1.6,1.6);
}
void car(float x,float z,bool rear,int variant){
 if(z-camz<.48f)return;
 float scale=F/(z-camz),h=variant%3==0?1.68f:1.41f,w=.93;
 auto Q=[&](float a,float b,float d=0.f){return proj(x+a,b,z+d);};
 if(Q(1,1).x<-150||Q(-1,1).x>SW+150)return;
 V body=V{.022,.052,.082}*(variant%2?.63f:1.55f);
 V rubber{.003,.005,.01},glass{.012,.026,.037};
 for(int s:{-1,1})quad(Q(s*w,.49),Q(s*.67,.49),Q(s*.67,0),Q(s*w,0),rubber);
 quad(Q(-w,1),Q(w,1),Q(w-.04,.24),Q(.04-w,.24),body*.53);
 quad(Q(-w,.92),Q(-.68,h),Q(.68,h),Q(w,.92),body);
 quad(Q(-.82,1),Q(-.63,h-.045),Q(.63,h-.045),Q(.82,1),glass);
 quad(Q(-.68,h),Q(.68,h),Q(.68,h,2.4),Q(-.68,h,2.4),body*1.8);
 quad(Q(.68,h),Q(.68,h,2.4),Q(.89,.84,3.8),Q(.93,.88),glass);
 quad(Q(.93,.88),Q(.89,.84,3.8),Q(.86,.21,3.8),Q(.89,.21),body);
 line(Q(.91,.83),Q(.9,.81,3.6),scale*.011,blue*.64);
 line(Q(-.91,.95),Q(.91,.95),scale*.015,blue*.43);
 line(Q(-.82,.38),Q(.82,.38),scale*.026,rubber);
 quad(Q(-.2,.69),Q(.2,.69),Q(.2,.56),Q(-.2,.56),blue*.31);
 for(int s:{-1,1}){
  V col=rear?red:V{.6,.89,1};
  line(Q(s*.92,.95),Q(s*1.05,1.01),scale*.041,body);
  line(Q(s*.84,.84),Q(s*.53,.78),scale*.055,col*3);
  line(Q(s*.84,.84),Q(s*.84,.67),scale*.045,col*2);
  lamp(Q(s*.736,.795),col,.071*scale,rear?1.5:2.9);
  if(rear)line(Q(s*.82,.42),Q(s*.7,.42),scale*.019,red*.72);
  for(int i=0;i<13;i++){
   float b=hash2(i,variant),t=frac(times*2.7f+hash2(i,28));
   P p=Q(s*(.8+b*t*.56),(.03f+.43f*b)*t,-t*.58f);
   dot(p.x,p.y,scale*(.15f+.31f*t),mix(blue,col,.29f)*(.147f*(1-t)),1,1);
  }
 }
 if(rear)line(Q(-.16,h-.08),Q(.16,h-.08),.018f*scale,red*.9);
}
void objects(){
 city();
 for(int j=SY;j<SH;j++)for(int i=0;i<SW;i++){scene[j][i]={};opacity[j][i]=0;}
 for(int i=5;i>=0;i--){
  pole(i,1);pole(i,-1);
  float z=10.4+21*i;
  for(int s:{-1,1}){
   float x=s==1?.76f:-11.f;
   auto Q=[&](float d,float h){return proj(x,h,z+d);};
   line(Q(-7,.69),Q(14,.69),max(.86f,F*.055f/(z-camz)),V{.041,.083,.11});
   line(Q(-7,.74),Q(14,.74),max(.61f,F*.009f/(z-camz)),blue*.84);
   for(int a=-6;a<14;a+=3){
    line(Q(a,0),Q(a,.69),max(.99f,F*.047f/(z-camz)),dark);
    if((a+6)%6==0)lamp(Q(a,.72),orange,.034f*F/(z+a-camz),.53);
   }
  }
 }
 struct Veh{float x,z;int n;};vector<Veh> traffic;
 for(int l=0;l<4;l++)for(int i=0;i<12;i++){
   float x=-2.18f-3.23f*l; float z=(l>=2?-1:1)*times*(10.7f+1.9f*l)+i*17.2f+(l==0?5.4f:l==1?11.f:1.f);
   z=fmodf(z+206.4f,206.4f);
   if(z>camz&&z<160)traffic.push_back({x,z,10*l+i});
 }
 sort(traffic.begin(),traffic.end(),[](Veh a,Veh b){return a.z>b.z;});
 for(auto v:traffic)car(v.x,v.z,v.x>-7,v.n);
}
void blur(){
 // Optical defocus grows as focus follows the gutter down to pavement level.
 const int R=4+int(focus*10); const float k=1.f/(2*R+1);
 for(int j=0;j<SH;j++){
  V sum={};float alpha=0;for(int i=-R;i<=R;i++){sum+=scene[j][max(0,i)];alpha+=opacity[j][max(0,i)];}
  for(int i=0;i<SW;i++){
   temp[j][i]=sum*k;prep[j][i]=alpha*k;alpha+=opacity[j][min(SW-1,i+R+1)]-opacity[j][max(0,i-R)];
   sum+=scene[j][min(SW-1,i+R+1)]-scene[j][max(0,i-R)];
  }
 }
 for(int i=0;i<SW;i++){
  V sum={};float alpha=0;for(int j=-R;j<=R;j++){sum+=temp[max(0,j)][i];alpha+=prep[max(0,j)][i];}
  for(int j=0;j<SH;j++){
   soft[j][i]=sum*k;softmask[j][i]=alpha*k;alpha+=prep[min(SH-1,j+R+1)][i]-prep[max(0,j-R)][i];
   sum+=temp[min(SH-1,j+R+1)][i]-temp[max(0,j-R)][i];
  }
 }
}
float tex[1024][1024];
float noise(float x,float y){
 int u=floorf(x),v=floorf(y);float a=x-u,b=y-v;
 const float *row=tex[v&1023],*next=tex[(v+1)&1023];
 int i=u&1023,j=(u+1)&1023;
 return (row[i]*(1-a)+row[j]*a)*(1-b)+(next[i]*(1-a)+next[j]*a)*b;
}
V readscene(float x,float y){
 x=min(float(SW-2),max(0.f,x));y=min(float(SH-2),max(0.f,y));
 int i=x,j=y;
 return mix(mix(scene[j][i],scene[j][i+1],x-i),mix(scene[j+1][i],scene[j+1][i+1],x-i),y-j);
}
struct Ripple{float x,z,str;};
Ripple rings(float x,float z,float t,float cell){
 float a=x*cell,b=z*cell;
 int i=floorf(a),j=floorf(b);
 float seed=hash2(i,j), f=frac(t+seed);
 a=a-i-.35f-.30f*frac(seed*39);b=b-j-.35f-.30f*frac(seed*913);
 float rr=sqrtf(a*a+b*b),d=(rr-f*.35f)*33.f;
 float k=(1-f)*sat(2.f-abs(d))*(1-sat(rr*2.9f));
 float s=k*d/(.06f+rr);
 return {s*a,s*b,k/(1+abs(d))};
}
V grate(float x,float z,float dx,float dz,float normal,float sx,float sz,float grain,float ripple,V ref){
 float ax=abs(x),az=abs(z),d=max(ax-.368f,az-.474f);
 float uv=frac((x+.315f)/.09f)-.5f;
 float vv=frac((z+.405f)/.27f)-.5f;
 float ux=abs(uv)*.09f-.027f,uz=abs(vv)*.27f-.117f;
 float ex=ux+.008f,ez=uz+.008f;
 float slot=max({ux,uz,ax-.309f,az-.394f});
 if(ex>0&&ez>0)slot=max(slot,sqrtf(ex*ex+ez*ez)-.008f);
 float strip=max(ax-.337f,az-.447f), outer=max(ax-.357f,az-.466f);
 V metal=V{.027,.058,.079}*(.39f+.78f*grain+.39f*normal);
 if(strip>0&&strip<.0055f)return dark*.38f;
 if(d>-.008f)return dark*.74f;
 // Cast against the inner walls below the beveled cast iron lip.
 if(slot<0){
  float tx=(.027f-copysignf(1,dx)*uv*.09f)/(.0001f+abs(dx));
  float tz=(.117f-copysignf(1,dz)*vv*.27f)/(.0001f+abs(dz));
  float depth=min(tx,tz);
  float shear=tx<tz?z:x;
  float wr=noise(shear*680,depth*42-times*18);
  float run=noise(shear*129+wr*.54f,depth*27-times*12);
  float foam=powf(sat(.19f+wr*.58f+run*.44f),6.f);
  V base=V{.0008,.003,.006}+blue*(.025f*run);
  if(depth<.12f){
   base+=blue*(expf(-depth*27)*(.035f+.13f*run+.9f*foam));
   base+=V{.5,.87,1}*(.48f*foam*sq(sat(1-depth*8)));
  }
  float sheet=sat(.58f+slot*137+normal*.44f);
  if(uv<0 && tx<tz)sheet*=.77f;
  float fall=powf(sat(.12f+.55f*wr+.57f*run),5.f)*sat(1+slot*47);
  base+=V{.37,.68,.78}*(fall*.78f);
  return base+(white*(.22f+.73f*grain)+ref*.7f)*sheet*sheet*(.2f+normal)+white*(ripple*.048f);
 }
 float bevel=sat(1-slot/.0046f)+sat(1-abs(strip+.002f)/.003f)+sat(1-abs(outer)/.0025f);
 float bolt=sqrtf(sq(ax-.324f)+sq(az-.421f));
 if(bolt<.0105f)metal=dark;
 if(bolt<.0074f)metal=blue*.22f;
 if(bolt<.004f)metal=dark*.55f;
 float flow=noise(x*144+sx*.75f,z*55+times*13);
 float run=sat((.026f-slot)*24);
 float shine=powf(sat(.28f+.47f*flow+.21f*sz+.14f*normal),6.f);
 float spec=.07f+bevel*(.18f+.3f*flow)+.51f*shine;
 V bounce=V{1,.24,.046}*(sat(1-abs(x-.103f+.014f*sx)*11)*spec*.64f);
 return metal+bounce+ref*(.5f*spec)+blue*(spec*(.5f+grain*.38f)+.23f*run*flow)+white*(ripple*.16f+bevel*shine*.8f);
}
V pavement(float x,float z,float dx,float dz,float azimuth,float vertical,float depth,float grain){
 // Separate microaggregate roughness and coherent flowing water.
 float t=times, distance=abs(x-.047f);
 float gutter=sat(1.33f-distance*2.55f);
 float far=sat((depth-1)*.27f);
 float u=x*63,v=z*42;
 float n1=noise(u*.26f,v*.31f),n2=noise(u,v);
 float n3=noise(u*3.2f,v*5.2f),n4=noise(u*8.6f,v*14.2f);
 float asphalt=(n3*.46f+n4*.54f);
 float nflow=noise(x*19,z*8-t*2.8f);
 float wave=noise(x*89+nflow*3,z*42-t*10.4f);
 float swirl=noise(x*154+wave*4,z*73-t*20);
 float moving=wave*.8f+swirl*.5f+nflow*.4f-.85f;
 float medium=(n1-.5f)+(n2-.5f)*.71f;
 float wet=sat(.49f+.29f*noise(x*5,z*5)+.46f*gutter-.48f*medium);
 Ripple ring=rings(x,z,t*2.5f,5.08f),ring2=rings(x+.231f,z+.043f,t*2.05f,3.8f);
 float sx=(asphalt-.5f)*.59f+moving*.32f+medium*.1f+.51f*(ring.x+ring2.x);
 float sz=(n2-.5f)*.7f+(swirl-.5f)*.56f+(nflow-.5f)*.82f+.67f*(ring.z+ring2.z)+.49f*(n4-.5f);
 float arg=SX+azimuth+sx*(84.f-45.f*far);
 float elev=SY-vertical*(.58f+.96f*sz)-sz*(75+210*far);
 elev=min(float(SY-1),elev);
 V ref=soft[clamp(int(elev),0,SY-1)][clamp(int(arg),0,SW-1)];
 // Defocused backscatter in the moving film of water.
 for(int i=0;i<3;i++){
  float carz=5.4f+times*10.7f-17.2f*floorf((times*10.7f+1.4f)/17.2f)+17.2f*i-.0f;

  if(carz<camz+1)continue;
  for(int j:{-1,1}){
    float slope=(-2.18f+.74f*j-camx)/(carz-camz);
    float beam=(slope-(x-camx)/max(z-camz,.2f)+sx*.095f)*17;
    float f=sat(1.f-abs(beam));
    ref+=red*(f*f*(.31f+.3f*swirl)*sat(depth*.93f)*sat(2-(z-camz)/(carz-camz)));
  }
 }
 float ripple=ring.str+ring2.str;
 if(distance<.368f&&abs(z-5.0f)<.474f)
   return grate(x-.047f,z-5,dx,dz,wave,sx,sz,asphalt,ripple,ref);
 // Tire lanes, reflective paint, aggregate edge and poured concrete shoulder.
 float ed=abs(x+.594f);
 float whiten=sat((.068f-ed)*300);
 if(x< -3 && frac(z*.105f)<.43f)
    whiten=max(whiten,sat((.063f-abs(frac((x+.18f)/3.3f+.5f)-.5f)*3.3f)*250));
 V surface=V{.011,.025,.039}*(.46f+asphalt*asphalt*2.f);
 if(x>-.37f){
   surface+=V{.04,.061,.071}*(.1f+.69f*n1+.31f*n4);
   if(abs(frac((z-5)*.436f+.5f)-.5f)>.498f)surface=dark;
 }
 if(abs(x+.37f)<.004f)surface=dark;
 surface+=white*(whiten*asphalt*.68f);
 float fres=.15f+.81f*sat(depth*.17f)+.15f*gutter;
 float spec=wet*fres*(.28f+.91f*n3);
 float streak=powf(sat(.65f*moving+.44f*sz+.67f),9.f);
 V result=surface+ref*spec+blue*(.27f*streak*gutter+min(1.f,.37f*ripple));
 // Warm reflected city lights in the near gutter, dappled by water flow.
 float warm=sat(1-abs(x-.315f+.071f*sx)*5);
 float green=sat(1-abs(x+.205f+.042f*sx)*8);
 if(green>0)result+=V{.021,.6,.77}*(green*green*(.018f+.12f*wave+streak*.56f));
 if(warm>0)result+=V{1,.38,.081}*(warm*warm*(.04f+.23f*wave+streak*.56f));
 if(x>.472f){
   float h=camy*(1-(.472f-camx)/(x-camx));
   if(h<.135){
    float rock=noise((z-.8f)*130,310*h);
    result=V{.043,.084,.093}*(rock+.24f)+ref*.088f;
    if(h<.028)result=result*(.45f+15*h)+blue*.27f*streak;
    if(h>.125)result+=blue*.29;
   }else result=result*.39f+blue*(.13f*n1);
 }
 return result;
}
// A small autumn leaf caught by the cast-iron grate. Originate the shape
// in the water plane so the primary camera and foreshortening stay shared.
V ground(float x,float z,float dx,float dz,float azimuth,float vertical,float depth,float grain){
 V base=pavement(x,z,dx,dz,azimuth,vertical,depth,grain);
 float adv=smooth((times-2.33f)/2.84f);
 float cx=.151f+.033f*sinf(times*3.2f)*(1-adv)+.0023f*sinf(times*12);
 float cz=3.82f+.814f*adv+.003f*sinf(times*9+1);
 if(abs(x-cx)>.102f||abs(z-cz)>.102f)return base;
 float angle=.6f+1.23f*adv+.14f*sinf(9*times)*(1-.8f*adv);
 float a=cosf(angle),b=sinf(angle);
 float u=((x-cx)*a-(z-cz)*b)/.056f,v=((x-cx)*b+(z-cz)*a)/.056f;
 float r=sqrtf(u*u+v*v);
 float w=atan2f(u,v);
 float theta=abs(w);
 float sector=roundf(theta/.97f);
 float ribs=theta-sector*.97f;
 float edge=(1-.116f*sector)*(1-.84f*abs(ribs))*(1-.05f*frac(13*theta));
 edge*=sat((2.61f-theta)*2.6f);
 float h=edge-r;
 if(v<0 && v>-.94f&&abs(u-.021f*sin(v*4))<.021f)return V{.31,.104,.016};
 if(h<-.08f)return base;
 if(h<0)return base*(.48f+6*(-h));
 float vein=sat(1.f-abs(ribs)*r*35);
 float crinkle=noise(12*u,18*v)*.42f+.18f*noise(63*u,61*v);
 V leaf=mix(V{.37,.042,.009},V{.94,.37,.025},sat(.6f-.17f*sector+crinkle-.4f*r));
 leaf=leaf*(.61f+.56f*crinkle+.38f*vein+.17f*cosf(ribs*7)) + blue*sat(crinkle-.37f);
 return mix(leaf,base,.12f+.17f*noise(18*u,12*v-times));
}
void render(){
 #pragma omp parallel for num_threads(2) schedule(dynamic,8)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
  float u=(i-360)/F,v=(640-j)/F;
  float y=cp*v-sp,z=cp+sp*v;
  float X=cy*u+sy*z,Z=cy*z-sy*u;
  float grain=hash2(i,j);
  V c;
  if(y>=0){
    float ax=SX+F*u/z,ay=SY-F*y/z;
    c=mix(readscene(ax,ay),soft[clamp(int(ay),0,SH-1)][clamp(int(ax),0,SW-1)],sat(.88f+focus*.6f));
    float s=sat(.4f-y*2.5f);
    c+=V{.026,.061,.095}*(.26f*s);
  }else{
    float dx=-X/y,dz=-Z/y;
    float wx=camx+camy*dx,wz=camz+camy*dz;
    float den=max(.52f,z);
    c=ground(wx,wz,dx,dz,F*u/den,-F*y/den,-camy/y,grain);
    float bx=SX+F*u/den,by=SY-F*y/den;
    if(by<SH-1&&bx>0&&bx<SW-1){
     V base=readscene(bx,by),haze=soft[int(by)][int(bx)];
     float alpha=sat(.15f*opacity[int(by)][int(bx)]+.85f*softmask[int(by)][int(bx)]+sat(1-(by-SY)/7));
     c=c*(1-alpha)+mix(base,haze,.85f);
    }
  }
  screen[j][i]=c;
 }
}
void rainline(float x,float y,float a,float b,float w,V c){
 int count=max(1,(int)(max(abs(a),abs(b))));
 for(int q=0;q<count;q++){
  float f=float(q)/count;
  float xx=x+a*f,yy=y+b*f;
  int i=int(floorf(xx)),j=int(floorf(yy));
  if(i<2||j<2||i>W-4||j>H-4)continue;
  V tint=c*(sat(6*f)*sat(6-6*f));
  float d=xx-i,e=yy-j;
  screen[j][i]+=tint*((1-d)*(1-e));screen[j][i+1]+=tint*(d*(1-e));
  screen[j+1][i]+=tint*((1-d)*e);screen[j+1][i+1]+=tint*(d*e);
  if(w>1){screen[j][i-1]+=tint*.38f;screen[j][i+1]+=tint*.35f;}
 }
}
P shot(float x,float y,float z){
 float xx=x-camx,yy=y-camy,zz=z-camz;
 float xi=cy*xx-sy*zz,zi=sy*xx+cy*zz,d=cp*zi-sp*yy;
 return {360+F*xi/d,640-F*(cp*yy+sp*zi)/d,d};
}
void rain(){
 gen.seed(1212);
 for(int i=0;i<2380;i++){
  float n=rnd(),h=rnd(),d=.3f+sq(rnd())*9, p=times*(.44f+1.6f/d);
  float x=frac(n-p*.14f),y=frac(h+p);
  float len=(6+29/d)*(1-focus*.6f);
  rainline(x*830-55,y*1460-100,-len*.095f,len,d<1?1.5f:1,white*((.01f+.15f*rnd())*sat(.89f/d+.32f)*(1-focus*.76f)));
 }
 for(int i=0;i<1570;i++){
  float x=rnd()*3-1.82f,z=rnd()*6+.2f;
  float f=frac(times*2.87f+rnd());
  if(f>.43f)continue;
  f/=.43f;
  float height=.004f+.024f*sq(rnd());
  for(int q=0;q<5;q++){
   float dx=sin(q*18.f+i)*.037f,dz=cos(q*18.f+i)*.037f;
   float t=f*(1+.08f*dx),k=4*t*(1-t)*height;
   P p=shot(x+t*dx,k,z+t*dz);
   if(p.z<.15f||p.x<0||p.x>W||p.y<0||p.y>H)continue;
   float len=max(2.f,6/p.z);
   rainline(p.x,p.y,len*dx*13,len*(t-.5f),p.z<.67f?1.1f:1,white*((1-f)*.73f));
  }
 }
}
float tone(float c){
 c=max(0.f,c);
 return sqrtf(sat(c*(1.55f*c+.28f)/(c*(1.5f*c+.88f)+.27f)));
}
void finish(int frame,int sample){
 #pragma omp parallel for num_threads(2)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
  V col=screen[j][i];
  float vign=1-.28f*sq((j-640)/640.f)-.26f*sq((i-360)/360.f);
  col=col*(vign*.63f)*V{.80,.93,1.10};float grain=(hash2(i+918*frame,j)-.5f)*3;
  out[j][i][0]=min(255.f,max(0.f,tone(col.x)*254+grain));
  out[j][i][1]=min(255.f,max(0.f,tone(col.y)*254+grain));
  out[j][i][2]=min(255.f,max(0.f,tone(col.z)*254+grain));
 }
 if(sample==0)std::copy(&out[0][0][0],&out[0][0][0]+sizeof(out),&previous[0][0][0]);
 else{
  for(int j=0;j<H;j++)for(int i=0;i<W;i++)for(int k=0;k<3;k++)out[j][i][k]=(out[j][i][k]+previous[j][i][k]+1)/2;
  fwrite(out,1,sizeof(out),stdout);
 }
}
int main(int argc,char**argv){
 for(auto& row:tex)for(float &v:row)v=rnd();
 for(int frame=argc>1?atoi(argv[1]):0;frame<(argc>2?atoi(argv[2]):144);frame++){
  for(int sample=0;sample<2;sample++){
  times=(frame+.32f*sample)/24.f;float t=times/6;
  focus=smooth((t-.35f)/.65f);
  camx=-.115f+.171f*focus;camz=4.91f*t;camy=.54f-.125f*focus;
  float pitch=.136f*(1-focus)+atan2f(camy,5.02f-camz)*focus;
  cp=cos(pitch);sp=sin(pitch);
  float yaw=-.123f*(1-focus);sy=sin(yaw);cy=cos(yaw);
  objects();blur();render();rain();finish(frame,sample);
  }
 }
}
