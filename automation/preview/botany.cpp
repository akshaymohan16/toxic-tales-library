// Toxic Tales | Animated reconstruction of the trap. Dimensions and timing illustrative.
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
 Frame(float time):t(time){
 float a=1.29,b=.13,y=-.65,x=0;
 scale=2.66;
 if(t>31){a=.48f;b=.69f;y=-2.43f;scale=1.51f-.31f*S((t-31.75f)/.8f);cut=1;}else if(t<9.08){
  float j=S((t-6.15f)/2.98f);
  a=1.44-.74*j;b=.055+.20*j;y=-.32f-1.11f*j;scale=2.29f+1.48f*j;
 }else if(t<10.89){
  float j=S((t-9.08f)/1.9f);
  a=.85+j*.41;b=-.42-.07*j;y=.55f-.06f*j;scale=1.12f-.24f*j;x=-.095;
 }else if(t<13.25){
  float j=S((t-10.87f)/1.6f);
  a=.84-.45*j;b=.36+.14*j;y=-.38-1.77*j;scale=2.52-.44*j;cut=S((t-11.07f)/.58f);
 }else if(t<15.65){
  float j=S((t-13.25f)/2.4f);
  a=1.48-.72*j;b=.6f-.31f*j;y=.55;scale=1.41+.84*j;wet=1;
 }else{
  float j=S((t-22.0f)/7.0f);
  a=1.19+j*.53;b=.18-.40*j;y=-.12+.48*j;scale=2.65-1.12*j;wet=1;
 }
 V target={x,y,0};
 eye={sinf(a)*cosf(b),sinf(b),cosf(a)*cosf(b)};pos=target+eye*7;
 right=V{0,1,0}.cross(eye).unit();up=eye.cross(right);
 }
 V project(V p){V d=p-pos;float depth=-eye.dot(d),k=W*7/(scale*depth);return {W*.5f+right.dot(d)*k,H*.464f-up.dot(d)*k,depth};}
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
   V col=mix({0,14,16},{17,87,68},S((n-.28)*1.5));
   col=col+V{88,111,12}*(Sq(sat(.9-v*.7-u*.35))*S((n-.35)*2.1));
   for(int a=0;a<3&&j+a<H;a++)for(int b=0;b<3;b++)rgb[(j+a)*W+i+b]=col;
  }
  for(int k=0;k<220;k++){
   float d=h(k,90);
   float x=1050*h(k,21)-170-(right.z+.66)*490*d+13*sinf(t*.64+k*9.41);
   float y=H*(1.36*h(k,41)-.18f)-265*up.z*d+6*cosf(t*.79+k);
   float r=11+79*h(k,16);
   V co=mix({53,184,147},{255,255,158},h(k,1));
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
 V light=V{-.3,.65,.7}.unit(),back=V{-.6,.68,-.46}.unit();
 V shade(V n,V c,float gloss=0,float rim=1){
  float a=n.dot(light),b=n.dot(back);
  V key=(light+eye).unit();
  V r=(back+eye).unit();
  float refl=powf(sat(n.dot(key)),55)*gloss;
  float edge=powf(sat(n.dot(r)),24)*gloss;
  return c*(.37+.64*sat(a)+.21*sat(b))+V{135,168,47}*(powf(1-fabs(n.dot(eye)),3)*.65f*rim)+V{246,255,208}*(refl+.65f*edge)+V{24,41,12}*sat(b);
 }
 V lid(float x,float z){
  return {x,.645f+.105f*z+.085f*x*x-.018f*cosf(z*5)+.032f*fabsf(x)+.016f*sinf(9*x+z*4),z};
 }
 void bead(V centre,float size,bool honey=false){
  patch(24,16,[=](float u,float v){
   float th=TAU*u,ph=pi*(v-.5);
   V n={cosf(ph)*sinf(th),sinf(ph),cosf(ph)*cosf(th)};
   float edge=1-sat(n.dot(eye));
   V nl=n*(2*n.dot(eye))-eye;
   float a=nl.y+.17*nl.x;
   float w=powf(sat(nl.dot(light)),47);
   V co=mix(honey?V{104,39,0}:V{24,64,5},honey?V{255,184,41}:V{185,214,99},sat(.25-a*.95));
   co=mix(co,{246,255,226},.53f*sat((a-.6)*6)+.73f*Sq(edge));
   co=co+V{255,255,255}*(w*2+powf(sat(nl.dot(back)),120));
   return Vertex{centre+n*V{size,size*(honey?1.09f:.73f),size},co};
  });
 }
 void plant(){
  patch(50,90,[&](float u,float v){
   float a=TAU*u;V n={sinf(a),cosf(a),0};
   V p=V{.025f*sinf(v*9),-3.90f-.51f*sinf(v*4)+3.0f*Sq(v),-.14f-4.1f*powf(v,1.3f)}+n*(.036f+.043f*powf(1-v,14));
   return Vertex{p,shade(n,{155,174,42},.26)};
  });
  patch(416,320,[&](float u,float v){
   float a=TAU*u;float sinA=sinf(a),cosA=cosf(a);
   float r=(.605+.07*cosf(v*TAU)+.055*sinf(11*v))*sqrtf(max(0.f,1-powf(v,11)));
   float wing=powf(sat(cosf(a-.27f)),240)+powf(sat(cosf(a+.27f)),240);
   r+=.052*wing*sinf(pi*v);
   float bend=.155f*Sq(v);
   V pt={r*sinA+.1f*sinf(pi*v),-3.98f*v-.29f*cosA*(1-v)+.065f*(1-v)*powf(sat(-cosA),12),r*cosA-bend};
   V n=V{sinA,-.14f*sinf(v*TAU)-powf(v,10),cosA}.unit();
   float mar=noise(a*5+5*sinf(v),v*14), speck=noise(a*21+v*5,v*51);
   float q=mar*.43+speck*.43+.14*noise(a*39,v*79);
   V green=mix({59,112,25},{212,231,74},sat(.52f+.28f*cosA+.48f*(mar-.5)+.1f*sinf(100*a+v*4)-v*.34));
   V c=mix(green,{133,35,34},S((q-.63-v*.13f)*11));
   V co=shade(n,c*(.85f+.14f*speck+.13f*wing),.18+.1*mar);
   float window=(n.dot(eye)-1+cut*.71f);
   bool hide=false;
   if(cut>0&&window>0&&v<.87&&v>.005) {
    if(window<.028||v>.86)co={248,229,118};
    else hide=true;
   }
   if(n.dot(eye)<0)co=mix({13,27,6},c*.76f,S(1-v*1.6f))*(.78f-.2f*cosA);
   return Vertex{pt,co,hide};
  });
  patch(840,32,[&](float u,float v){
   float a=u*TAU,b=v*TAU,rib=sinf(a*184);
   float radius=.674+.052*cosf(b)+.003*rib;
   V norm={cosf(b)*sinf(a),sinf(b),cosf(b)*cosf(a)};
   V p={radius*sinf(a),-.29f*cosf(a)+.062f*sinf(b)+.065f*powf(sat(-cosf(a)),12),radius*cosf(a)};
   V c=mix({120,27,16},{247,120,56},noise(u*40,1.3));
   c=mix(c,{244,204,88},sat(cosf(a*77)-.4));
   return Vertex{p,shade(norm,c*(.85f+.15f*rib),.69+.23*rib)};
  });
  patch(48,24,[&](float u,float v){
   float a=TAU*u,r=.055+.20*Sq(1-v);
   V n={sinf(a),0,cosf(a)};
   return Vertex{V{0,.23f+v*.39f,-.613f}+n*V{r,0,r*.31f},shade(n,{169,157,49},.28)};
  });
  patch(326,154,[&](float u,float v){
   float a=u*TAU,r=v*(.986+.042*cosf(3*a)+.016f*sinf(5*a)),x=.653*r*sinf(a),z=.675*r*cosf(a)+.02;
   V p=lid(x,z);V n=V{-.17f*x-.031f*cosf(9*x+z*4),1,-.105f-.09f*sinf(z*5)}.unit();
   float main=expf(-fabs(x)*85),side=.49*expf(-fabsf(sinf((z-fabsf(x)*.63-x*x*.7)*26))*11);
   p.y+=.018*main+.009*side;
   float k=noise(x*12,z*11)*.75+.25*noise(x*32,z*27);
   V c=mix({71,145,13},{208,236,48},.35f+.42f*k+.35f*r);
   if(n.dot(eye)<0)c=mix({199,209,74},{148,35,24},S((k-.55f)*7));
   c=mix(c,{198,71,24},S((v-.965f)*41));
   c=mix(c,{253,243,142},main+side);
   return Vertex{p,shade(n,c,.22f,.13f)};
  });
  for(int k=0;k<53;k++){
   float a=h(k,3)*TAU,r=sqrtf(h(k,2))*.578;
   float x=r*sin(a),z=r*cos(a);
   float radius=k==0?.070f:.009f+.019f*Sq(h(k,19));
   if(k==0)x=-.105,z=.026;
   bead(lid(x,z)-V{0,radius*.57f,0},radius,true);
  }
  if(wet)for(int i=0;i<82;i++){
   float a=h(i,200)*TAU,r=sqrtf(h(i,4))*.569;
   float x=r*sin(a),z=r*cos(a);
   float radius=i==0?.105:.006+.045*powf(h(i,8),3);
   if(i==0){x=.176;z=.264+.09f*S((t-13.25f)/2);}
   bead(lid(x,z)+V{0,radius*.21f+.005f,0},radius);
  }
  if(cut>0){
   patch(192,96,[&](float u,float v){
    float a=TAU*u,r=(.456+.090*v)*v;
    float wave=t<31?sinf(v*20-t*9+.6f*sinf(a)*v):sinf(v*24-(t-31.865f)*37)*S((t-31.865f)*13-v*6)*1.1f;
    V p={.10f+r*sinf(a),-2.43f+.009f*wave+.009f*powf(v,15),r*cosf(a)-.05f};
    V c=mix({10,76,70},{75,217,186},.5f+.41f*cosf(a)+.21f*wave);
    return Vertex{p,mix(c,{255,255,214},powf(v,29)+powf(sat(wave),18)*.22f)};
   });
   patch(168,72,[&](float u,float v){
    float a=TAU*u,r=.545-.037f*Sq(v);
    V p={.1f+r*sinf(a),-2.441f-.950f*v,r*cosf(a)-.05f};
    float pattern=noise(11*a,11*v+t*.48);
    return Vertex{p,mix({3,35,29},{35,176,132},sat(.72f-v*.8f+.17f*cosf(a*22)+pattern*.26f))};
   });
  }
 }
 void ball(V p,V scale,V color){
  patch(28,16,[=](float u,float v){
   float th=TAU*u,b=pi*(v-.5);
   V n={cosf(b)*sinf(th),sinf(b),cosf(b)*cosf(th)};
   return Vertex{p+n*scale,shade(n,color,.68,.10f)};
  });
 }
 void limb(V a,V b,float r){
  V f=(b-a).unit(),x=f.cross({0,0,1}).unit(),y=f.cross(x);
  patch(8,3,[&](float u,float v){
   V n=x*sinf(u*TAU)+y*cosf(u*TAU);
   return Vertex{mix(a,b,v)+n*r,shade(n,{80,24,7},.23,.04)};
  });
 }
 void crawler(){
  float g=S((t-23.38)/5.5);
  float iz=.465f-.344f*g;
  V p=lid(.285,iz)-V{0,.110f+.0035f*sinf(t*13),0};
  V head=p+V{0,.005,-.098};
  ball(p+V{0,-.021,.12},{.051,.051,.081},{103,31,9});
  ball(p+V{0,-.004,.051},{.018,.024,.044},{79,28,8});
  ball(p,{.029,.032,.069},{99,28,6});
  ball(head,{.047,.048,.045},{157,51,13});
  for(float k:{-1.f,1.f}){
   ball(head+V{.038f*k,-.007,-.014},{.012,.013,.012},{9,2,1});
   V elbow=head+V{.05f*k,.005f+.027f*sinf(9*t+k),-.079};
   limb(head,elbow,.005);limb(elbow,elbow+V{.019f*k,.036f+.013f*sinf(t*16),-.033f},.004);
   for(int a=-1;a<=1;a++){
    float q=t*9+k*1.57+a*pi;
    V foot=p+V{.092f*k,0,.131f*a+.02f*sinf(q)};
    foot.y=lid(foot.x,foot.z).y-.018f*sat(cosf(q));
    V knee=p+V{.065f*k,-.013f+.008f*sinf(q),.09f*a+.008f*sinf(q)};
    limb(p+V{0,0,.037f*a},knee,.007);limb(knee,foot,.005);
    limb(foot,foot+V{0,.002,-.016},.005);
   }
  }
 }
 void rain(){
  for(int k=0;k<23;k++){
   float time=t-21.678f-k*.06f;
   if(time<0||time>.324f)continue;
   float x=26+668*h(k,6),y=(time/.324f)*570;
   if(y>390&&x>=210&&x<=510)continue;
   float radius=1.2+2*h(k,11);
   for(int j=0;j<20;j++)glow(x+j*.08f,y-j*1.8f,radius,{209,250,240},.79f*Sq((20-j)*.05f),1);
  }
 }
 void send(){
  forest();plant();if(t>=22.f&&t<29.f){crawler();rain();}
  vector<unsigned char> data(3*W*H);
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   int ix=j*W+i;V color=rgb[ix];
   float vig=1-.28*Sq((i-W*.5f)/(W*.55f))-.22*Sq((j-H*.5f)/(H*.6f));
   color=color*vig+V{2,5,4}+V{1,1,1}*(3.f*(h(i,j)-.5f));
   int off=ix*3;
   for(float p:{color.x,color.y,color.z})data[off++]=max(0.f,min(255.f,p));
  }
  fwrite(data.data(),1,data.size(),stdout);
 }
};
int main(int argc,char**argv){
 for(int i=1;i<argc;i++)Frame(atof(argv[i])).send();
}
