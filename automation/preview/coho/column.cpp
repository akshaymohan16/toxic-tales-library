// Toxic Tales | Animated cross-section of the bioretention column. Dimensions and timing illustrative.
#include <bits/stdc++.h>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float f)const{return {x*f,y*f,z*f};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 float norm()const{return sqrtf(dot(*this));}
 V unit()const{return *this*(1.f/max(norm(),.000001f));}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
};
const float pi=3.14159265, TAU=2*pi;
float sat(float v){return min(1.f,max(0.f,v));}
float S(float x){x=sat(x);return x*x*(3-2*x);}
float Sq(float x){return x*x;}
V mix(V a,V b,float u){return a+(b-a)*sat(u);}
unsigned hash1(unsigned n){n=(n^(n>>16))*0x7feb352du;n=(n^(n>>15))*0x846ca68bu;return n^(n>>16);}
float h(int x,int y){return (hash1(x*123456791u+y*211963u)&65535)/65535.f;}
float noise(float x,float y){int i=floor(x),j=floor(y);float a=S(x-i),b=S(y-j);return (h(i,j)*(1-a)+h(i+1,j)*a)*(1-b)+(h(i,j+1)*(1-a)+h(i+1,j+1)*a)*b;}
const int W=720,H=1280;
struct Frame{
 float t,scale,cut=0,wet=0;
 V pos,eye,right,up;
 vector<V> rgb=vector<V>(W*H);
 vector<float> z=vector<float>(W*H,100);
 float ycam,a,b;
 float front(){
  if(t<1.6f)return -3.1f+2.9f*Sq(sat(t/1.6f));
  if(t<3.86f)return -.2f+.88f*S((t-1.6f)/2.26f);
  if(t<5.96f)return .68f+2.60f*S((t-3.86f)/2.10f);
  if(t<7.68f)return 3.28f+1.57f*S((t-5.96f)/1.72f);
  return 4.85f+2.45f*Sq(sat((t-7.68f)/1.40f));
 }
 Frame(float time):t(time){
  float j=S((t-.3f)/1.63f);
  a=.19f*cosf(.86f*t);b=-.25f+.25f*S((t-.5f)/2.65f);
  eye={sinf(a)*cosf(b),sinf(b),cosf(a)*cosf(b)};
  right=V{0,1,0}.cross(eye).unit();up=eye.cross(right);
  ycam=-2.79f+2.92f*j + .57f*S((t-1.94f)/1.94f)+2.53f*S((t-3.71f)/2.55f)
        +1.46f*S((t-5.88f)/2.1f) +1.03f*S((t-7.67f)/1.33f);
  scale=.96f+3.16f*j-.96f*S((t-2.45f)/1.5f)+.77f*S((t-4.76f)/1.74f)-2.11f*S((t-7.f)/2.06f);
  V target={-.10f+.12f*sinf(t),ycam,.70f};
  pos=target+eye*8;
 }
 V project(V p){V d=p-pos;float depth=-eye.dot(d),k=W*8/(scale*depth);return {W*.5f+right.dot(d)*k,H*.445f+up.dot(d)*k,depth};}
 void glow(float x,float y,float r,V c,float strength,float softness){
  int x0=max(0,(int)(x-r)),y0=max(0,(int)(y-r));
  for(int j=y0;j<min(H,int(y+r+1));j++)for(int i=x0;i<min(W,int(x+r+1));i++){
   float d=(Sq(i-x)+Sq(j-y))/(r*r);if(d>=1)continue;
   float s=S((1-d)/softness)*strength*(.76f+.24f*d);
   rgb[j*W+i]=mix(rgb[j*W+i],c,s);
  }
 }
 void forest(){
  for(int j=0;j<H;j+=3)for(int i=0;i<W;i+=3){
   float u=(i+right.z*155+6*sinf(t*.8))/W,v=(j+130*up.z)/W;
   float n=.52*noise(u*8+213,v*6+5)+.2*noise(u*16,v*14)+.28*noise(u*4+33,v*2+9);
   V col=mix({0,8,19},{11,71,82},S((n-.28)*1.5));
   col=col+V{17,91,92}*(Sq(sat(.9-v*.7-u*.35))*S((n-.35)*2.1));
   for(int a=0;a<3&&j+a<H;a++)for(int b=0;b<3;b++)rgb[(j+a)*W+i+b]=col;
  }
  for(int k=0;k<220;k++){
   float d=h(k,90);
   float x=1050*h(k,21)-170-(right.z+.66)*490*d+13*sinf(t*.64+k*9.41);
   float y=H*(1.36*h(k,41)-.18f)-265*up.z*d+6*cosf(t*.79+k);
   float r=11+79*h(k,16);
   V co=mix({33,170,192},{255,193,111},h(k,1));
   float amp=.02+.34*Sq(h(k,3))*sat(1-y/1350);
   glow(x,y,r,co,amp,.35+.65*h(k,112));
  }
  for(int k=0;k<118;k++){
   float x=980*h(k,20)-160+31*cosf(.5*t+6*k)+17*t*h(k,9)-153;
   float y=fmodf(H*h(k,4)+t*(18+22*h(k,1)),H);
   glow(x,y,.76+4*h(k,9),{255,240,179},.54f*Sq(h(k,75)),1);
  }
 }
 struct Vertex {V p,col;bool hide=false;};
 void tri(Vertex a,Vertex b,Vertex c){
  if(a.hide||b.hide||c.hide)return;
  V m=b.p-a.p,n=c.p-a.p;
  float det=m.x*n.y-m.y*n.x;if(fabsf(det)<.00001)return;
  int i0=max(0,int(floorf(min({a.p.x,b.p.x,c.p.x})))),i1=min(W-1,int(max({a.p.x,b.p.x,c.p.x})));
  int j0=max(0,int(floorf(min({a.p.y,b.p.y,c.p.y})))),j1=min(H-1,int(max({a.p.y,b.p.y,c.p.y})));
  float inverse=1/det;
  for(int j=j0;j<=j1;j++)for(int i=i0;i<=i1;i++){
   float x=i+.5-a.p.x,y=j+.5-a.p.y;
   float u=(x*n.y-y*n.x)*inverse,v=(m.x*y-m.y*x)*inverse;
   if(u<-.00001||v<-.00001||u+v>1.00001)continue;
   int ix=j*W+i;
   float depth=a.p.z+m.z*u+n.z*v;
   if(depth<z[ix]){
    z[ix]=depth;rgb[ix]=a.col*(1-u-v)+b.col*u+c.col*v;
   }
  }
 }
 template<class F> void patch(int w,int ht,F f){
  vector<Vertex> row(w+1);
  for(int j=0;j<=ht;j++){
   Vertex old{},last{};
   for(int i=0;i<=w;i++){
    Vertex a=f(i/(float)w,j/(float)ht);
    a.p=project(a.p);
    if(i>0&&j>0){tri(old,row[i],a);tri(old,last,a);}
    old=row[i];row[i]=last=a;
   }
  }
 }
 V light=V{-.55,-.67,.43}.unit();
 void stone(V c,V size,float angle,int seed,V pigment,int mat){
  if(fabs(c.y-ycam)>scale*1.35+.3)return;
  float ca=cosf(angle),sa=sinf(angle);
  int nt=mat==1?7:(mat==0?18:24);
  patch(nt,(nt+1)/2,[&](float u,float v){
   float a=TAU*u,b=pi*(v-.5);
   V n={cosf(b)*sinf(a),sinf(b),cosf(b)*cosf(a)};
   float k=noise((n.x+n.z*.5f)*4+seed,(n.y+n.z)*2+seed*3);
   float spread=1+(k-.6f)*(mat==2?.21f:.38f);
   auto shape=[&](float q){return mat!=0?q:copysignf(powf(fabsf(q),.48f),q);};
   V p=V{shape(n.x),shape(n.y),shape(n.z)}*size*spread;
   V pt={c.x+p.x*ca-p.y*sa,c.y+p.x*sa+p.y*ca,c.z+p.z};
   V nn=V{n.x*ca-n.y*sa,n.x*sa+n.y*ca,n.z}.unit();
   float gl=powf(sat(nn.dot((eye+light).unit())),18);
   float speck=h((int)(v*66+seed),(int)(u*29));
   float vein=mat==0?.23f*sinf(46*n.y+2*k):0.f;
   float lightfac=.25f+.57f*sat(nn.dot(light))+.15f*sat(nn.z);
   V col=pigment*(lightfac*(.67f+.52f*k+.34f*speck+vein))+V{219,234,223}*(gl*(mat==2?.31f:.14f));
   col=col*(sat((c.z+.74f)*.92f)+.05f);
   float wet=sat((front()-.03f-pt.y)*3);
   col=mix(col,col*V{.51f,.72f,.88f}+V{0,14,21},wet*.74f);
   return Vertex{pt,col};
  });
 }
 void section(){
  patch(24,44,[&](float u,float v){
   float x=(u-.5f)*2.77f,y=v*4.85f;
   return Vertex{{x,y,.35f},y<.56?V{46,16,6}:y<3.31?V{47,23,11}:V{24,27,32}};
  });
  // Particles in separate size classes. Bark, bioretention soil, drainage bed.
  for(int m=0;m<3;m++){
   int nr=m==0?4:m==1?50:9;
   int nc=m==0?10:m==1?52:11;
   float top=m==0?.02:m==1?.56:3.31,bot=m==0?.56:m==1?3.31:4.84;
   for(int j=0;j<nr;j++)for(int i=0;i<nc;i++){
    int k=m*1941+i*33+j*72+1;
    float x=(i+.45f+.49f*(h(k,1)-.5f))/nc*2.7f-1.35f;
    float y=top+(j+.53f+.52f*(h(k,2)-.5f))/nr*(bot-top);
    float z=.54f+.14f*h(k,4);
    float s=.68f+.51f*h(k,5);
    float d=h(k,6);
    V size=m==0?V{.21,.074,.12}:m==1?V{.048,.053,.08}:V{.186,.144,.171};
    V color=m==0?mix({78,28,12},{226,134,56},d):m==1?mix({67,29,14},{219,154,89},d):mix({57,67,81},{195,173,141},d);
    stone({x,y,z},size*s,(h(k,12)-.5f)*(m==0?1.36f:3.14f),k,color,m);
   }
  }
  for(int k=0;k<166;k++){
   float x=2.66*h(k,17)-1.33,y=.63+2.60*h(k,56);
   stone({x,y,.727f},V{.082,.054,.072}*(.5f+h(k,9)),h(k,9)*pi,k,mix({70,34,11},{250,194,103},h(k,7)),1);
  }
  for(int k=0;k<3;k++)for(int i=0;i<12;i++){
   float z=-.08f*k+.34f;
   stone({(i-5.5f)*.217f,.087f+.05f*h(k,i),z},{.173,.073,.12},(h(i,k)-.5f)*.58,i+16*k,{159,88,36},0);
  }
  // Slim rolled glass edges and perforated base.
  for(float side:{-1.f,1.f}){
   patch(48,64,[&](float u,float v){
    float angle=u*TAU;
    V p={side*(1.446f+.047f*sinf(angle)),4.99f*v-.085f,.81f+cosf(angle)*.051f};
    float a=sat(sinf(angle*3+side*.4+.4*sinf(t+v*5)));
    V col=mix({21,64,76},{176,235,227},.86f*powf(a,4)+.09f*noise(v*8,u));
    return Vertex{p,col};
   });
   patch(62,20,[&](float u,float v){
    float angle=v*TAU;
    return Vertex{{side*(.136f+1.32f*u),4.911f+.048f*sinf(angle),.695f+.086f*cosf(angle)},mix({45,80,89},{200,237,239},powf(sat(cosf(angle+1)),9))};
   });
  }
 }
 void bead(V c,float r,float sy=1){
  int quality=r>.11f?56:10;
  patch(quality,quality/2,[&](float u,float v){
   float a=u*TAU,b=(v-.5f)*pi;
   V n={cosf(b)*sinf(a),sinf(b),cosf(b)*cosf(a)};
   V p=c+n*V{r,r*sy,r};
   float edge=powf(1-sat(n.dot(eye)),1.6f);
   V refl=n*(2*n.dot(eye))-eye;
   float q=sat(.46f+refl.y*.46f+refl.x*.21f+.15f*sinf(t*3+4*n.x+n.y));
   float spec=powf(sat(refl.dot(light)),31)+.75f*powf(sat(refl.dot(V{.87,-.14,.47})),19);
   V co=mix({6,35,53},{53,205,234},q);
   co=co+V{106,85,69}*powf(q,9)+V{212,251,255}*(edge*1.09f+spec*2)+V{177,255,255}*(.45f*sat(-n.y*.91f)*sat(-refl.y));
   return Vertex{p,co};
  });
 }
 V path(int k,float y){
  float x=.31f*k+.046f*sinf(y*17+k*2)+.081f*sinf(y*7.7+k*1.1)+.027f*cosf(y*40+k*3);
  return {x*(1-S((y-4.35f)/.58f)),y,.903f+.018f*cosf(y*14+k)};
 }
 void water(){
  float f=front();
  if(t<1.78f)bead({-.02f,f,.93f},.236f,1.08f+.065f*sinf(t*13));
  if(t>1.46f)for(int k=-4;k<=4;k++){
   float head=f-.064f*abs(k)+.034f*cosf(k*25+t);
   if(head>-.06f){
    float top=max(0.f,head-3.1f),bot=min(head,4.90f);
    if(top<bot)patch(10,210,[&](float u,float v){
     float y=top+(bot-top)*v;
     float r=.012f+.006f*cosf(y*27+k-t*11)+.017f*powf(sat(sinf(y*8+k-t*5)),4);
     float a=TAU*u;
     V p=path(k,y)+V{r*sinf(a),0,r*cosf(a)};
     V col=mix({0,87,135},{90,246,250},.55f+.4f*sinf(a+1.5f*y));
     col=col+V{125,106,65}*powf(sat(cosf(a+1)),11);
     return Vertex{p,col*(.61f+.39f*S(v*4))};
    });
    if(head<4.96)bead(path(k,head),.042f,1.24f);
    for(int i=1;i<16;i++){
     float y=head-i*.198f;
     if(y>0&&y<4.8f)bead(path(k,y),.017f+.016f*h(k,i));
    }
   }
   for(int i=0;i<5;i++){
    float y=-fmodf((1.5f+.19f*i+.27f*h(k,44)-t)*1.58f+50,1.14f);
    if(y<-.03)bead({k*.314f+.03f*cosf(t*3+i),y,.92f},.017f+.013f*h(i,k),2.96f);
   }
  }
  if(t>7.23){
   float r=.137f*S((t-7.23f)/.54f);
   bead({.001f,max(4.91f,f),.76f},r,1.13f+.13f*sinf(9*t));
  }
 }
 void draw(){
  forest();section();water();
  vector<unsigned char> data(3*W*H);
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   int ix=j*W+i;V color=rgb[ix];
   float vg=1-.21f*Sq((i-W*.5f)/(W*.55f))-.25f*Sq((j-H*.5f)/(H*.6f));
   color=color*vg+V{.94,1.05,1.15}*(6.f*(h(i,j)-.31f));
   int off=ix*3;
   for(float p:{color.x,color.y,color.z})data[off++]=max(0.f,min(255.f,p));
  }
  fwrite(data.data(),1,data.size(),stdout);
 }
};
int main(int argc,char**argv){
 for(int i=1;i<argc;i++)Frame(atof(argv[i])).draw();
}
