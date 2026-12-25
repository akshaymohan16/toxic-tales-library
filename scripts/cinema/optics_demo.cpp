// TT_CINEMA {"id":"TT-999","doi":"10.0000/optics-fixture","scenes":["near","rise","orbit","rim","depart"]}
// Non-postable lighting and stream fixture. Synthetic glass globule, no data.
// Arguments: scene width height firstFrame count totalFrames. stdout RGB24.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

struct Vec {
    float x,y,z;
    Vec operator+(Vec q)const{return {x+q.x,y+q.y,z+q.z};}
    Vec operator-(Vec q)const{return {x-q.x,y-q.y,z-q.z};}
    Vec operator*(float f)const{return {x*f,y*f,z*f};}
};
float dot(Vec a, Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
Vec unit(Vec a){return a*(1.f/std::sqrt(dot(a,a)));}
float sat(float v){return std::clamp(v,0.f,1.f);}
Vec mix(Vec a,Vec b,float t){return a+(b-a)*t;}
Vec light=unit({-.52f,.68f,-.5f});
float sq(float a){return a*a;}
Vec world(Vec d){
    float caustic=.5f+.5f*std::cos(8*d.x+std::sin(15*d.y));
    Vec color=mix({.007f,.022f,.018f},{.16f,.46f,.28f},sat(.37f+.48f*d.y-.23f*d.x));
    color=color*(.57f+.38f*caustic);
    float sun=sat(dot(d,light));
    return color+Vec{2.1f,2.f,1.7f}*std::pow(sun,90.f)
           +Vec{.05f,.24f,.20f}*std::pow(sun,4.f);
}
Vec sample(Vec d,Vec center,float radius){
    float l=dot(center,d);
    float det=l*l-dot(center,center)+radius*radius;
    if(det<=0) return world(d);
    Vec n=unit(d*(l-std::sqrt(det))-center);
    Vec reflect=d-n*(2.f*dot(n,d));
    float c=sat(-dot(d,n)), eta=.75f;
    Vec transmit=unit(d*eta+n*(eta*c-std::sqrt(1-eta*eta*(1-c*c))));
    Vec far=unit(n-transmit*(2*dot(n,transmit)));
    Vec outgoing=unit(transmit*(1.f/eta)+far*(c-dot(far,transmit)/eta));
    float fresnel=.02f+.98f*std::pow(1-c,5.f);
    Vec color=mix(world(outgoing),world(reflect),fresnel);
    float bloom=std::pow(sat(dot(reflect,light)),180.f);
    float crescent=std::pow(1-c,2.f)*(.5f+.5f*n.y);
    return color+Vec{1.f,.96f,.82f}*bloom+Vec{.44f,.98f,.7f}*crescent
           +Vec{.96f,.42f,.07f}*(sat(-n.y)*sq(c)*.67f);
}
unsigned char encode(float v){return (unsigned char)(255*sat(std::sqrt(std::max(0.f,v))));}
int main(int argc,char** argv){
    if(argc!=7)return 2;
    std::string scene=argv[1];
    const int w=std::atoi(argv[2]),h=std::atoi(argv[3]),first=std::atoi(argv[4]),
              count=std::atoi(argv[5]),total=std::atoi(argv[6]);
    if(w<1||h<1||first<0||count<1||total<first+count||w>4096||h>4096)return 2;
    std::vector<unsigned char> bytes(3*w*h);
    for(int k=first;k<first+count;k++){
        float p=(k+.5f)/total;
        Vec center{.2f*std::sin(4.f*p),.22f+.2f*p,4.f-.35f*p};
        if(scene=="near") center.z=4.4f-.95f*p;
        else if(scene=="rise") center.y=-.9f+2.f*p;
        else if(scene=="orbit") center.x=.65f*std::sin(6.283f*p);
        else if(scene=="rim") center={.48f+.35f*p,.22f,2.4f};
        else if(scene=="depart") center={0,.1f+2.f*p,3.f+2.f*p};
        else return 3;
        #pragma omp parallel for schedule(static)
        for(int y=0;y<h;y++)for(int x=0;x<w;x++){
            Vec d=unit({(2*x+1.f-w)/w,(h-2*y-1.f)/w,2.4f});
            Vec v=sample(d,center,.91f);
            int i=3*(y*w+x);bytes[i]=encode(v.x);bytes[i+1]=encode(v.y);bytes[i+2]=encode(v.z);
        }
        if(std::fwrite(bytes.data(),1,bytes.size(),stdout)!=bytes.size())return 4;
    }
}
