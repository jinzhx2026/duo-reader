#include <bits/stdc++.h>
using namespace std;
constexpr int W=1080,H=1260;
constexpr float pi=3.14159265;
struct P {
 float x=0,y=0,z=0;
 P operator+(P b) const {return {x+b.x,y+b.y,z+b.z};}
 P operator-(P b) const {return {x-b.x,y-b.y,z-b.z};}
 P operator*(float b)const{return {x*b,y*b,z*b};}
 float dot(P b)const{return x*b.x+y*b.y+z*b.z;}
 float len()const{return sqrtf(dot(*this));}
 P unit()const{return *this*(1/max(.0001f,len()));}
};
P mix(P a,P b,float t){return a+(b-a)*t;}
float sat(float t){return min(1.f,max(0.f,t));}
float sm(float a,float b,float x){float v=sat((x-a)/(b-a));return v*v*(3-2*v);}
mt19937 rng;
float rnd(){return (rng()>>8)/16777216.f;}
float norm(){return (rnd()+rnd()+rnd()-1.5f);}
P ink[H][W],bloom[H][W],tmp[H][W],blur[H][W];
float depth[H][W];
float t,theta,up,dist,zoom;
P gold{1,.52,.13},ice{.07,.75,1.25},pearl{.8,1,1.1},blue{.08,.32,.81},amber{1,.77,.34};
P cam(P a){
 float x=a.x*cosf(theta)+a.z*sinf(theta), z=-a.x*sinf(theta)+a.z*cosf(theta);
 float y=a.y*cosf(up)-z*sinf(up), d=z*cosf(up)+a.y*sinf(up);
 float k=zoom*dist/(dist-d);
 return {540+x*k,630-y*k,d};
}
void add(int x,int y,P c,float m){ink[y][x]=ink[y][x]+c*m;}
void line(P a,P b,float r,P c,int test=0){
 int n=max(1,(int)ceilf(max(fabs(a.x-b.x),fabs(a.y-b.y))*1.2));
 float s=min(1.f,r)*sqrtf(powf(a.x-b.x,2)+powf(a.y-b.y,2))/n;
 r=max(.6f,r*.5f);
 for(int i=0;i<=n;i++){
  auto p=mix(a,b,(float)i/n);
  for(int y=max(0,int(p.y-r)); y<=min(H-1,int(p.y+r+1)); y++)
   for(int x=max(0,int(p.x-r));x<=min(W-1,int(p.x+r+1));x++){
    if(test&&depth[y][x]>p.z+.021f)continue;
    float d=hypotf(x-p.x,y-p.y);
    if(d<r+.5)add(x,y,c,s*sat(r+.5f-d)/max(1.f,r*1.6f));
   }
 }
}
void ray(P a,P b,float w,P c,int test=0){line(cam(a),cam(b),w,c,test);}
void dot(P p,float r,P c,float flare=0){
 int range=ceilf(r*(flare?7:3));
 for(int y=max(0,int(p.y-range));y<=min(H-1,int(p.y+range));y++)for(int x=max(0,int(p.x-range));x<=min(W-1,int(p.x+range));x++){
  float u=(x-p.x)/r,v=(y-p.y)/r,d=u*u+v*v;
  float m=expf(-d*1.22f)+.08f*expf(-d*.16f);
  if(flare)m+=flare*(.32f*expf(-abs(u)*6-abs(v)*.62f)+.52f*expf(-abs(v)*7-abs(u)*.51f));
  add(x,y,c,m);
 }
}
void tri(P a,P b,P c,P ca,P cb,P cc){
 float det=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);
 if(fabs(det)<.0001f)return;
 for(int y=max(0,(int)min({a.y,b.y,c.y}));y<=min(H-1,(int)max({a.y,b.y,c.y}));y++)
 for(int x=max(0,(int)min({a.x,b.x,c.x}));x<=min(W-1,(int)max({a.x,b.x,c.x}));x++){
 float u=((b.y-c.y)*(x-c.x)+(c.x-b.x)*(y-c.y))/det;
 float v=((c.y-a.y)*(x-c.x)+(a.x-c.x)*(y-c.y))/det;
 float w=1-u-v;
 if(min({u,v,w})<-.001)continue;
 float d=a.z*u+b.z*v+c.z*w;
 if(d>depth[y][x]){depth[y][x]=d;ink[y][x]=ca*u+cb*v+cc*w;}
 }
}
void book(){
 float open=sm(-.2f,1.33f,t);
 for(float dir:{-1.f,1.f})for(int leaf=-2;leaf<=13;leaf++){
  float g=leaf/13.f;
  bool cover=leaf<0;
  float swing=.62f*(1-open)+.085f*(1-open)*g+.16f*sm(.21,1,t)*(1-sm(1,1.64,t))*g;
  float radius=(cover?1.66:1.57);
  auto pos=[&](float u,float v){
   float a=swing+.016f*g;
   float h=.15f*u+(.08f+.108f*g)*sinf(pi*u)+g*(.054f+.28f*u*u)+.014f*sinf(v*3)*u;
   float x=radius*u*cosf(a)-h*sinf(a);
   float y=h*cosf(a)+radius*u*sinf(a);
   return P{dir*x,-1.51f+y,v*(cover?1.035f:.982f)};
  };
  auto color=[&](float u,float v){
   float k=sm(0,.23,u),a=.38f*k+.15f+.22f*sinf(u*4.2f+v*.4f)+.22f*sm(-1,1,v);
   float glint=expf(-powf((u-.2f-.63f*open+.08f*v)*8,2));
   P paper=mix(P{.15,.24,.34},P{.95,.66,.305},.6f+.36f*sinf(u*5.3f+v*.53f));
   P col=paper*(a*(leaf==13?1.32f:.48f))+gold*(.34f*glint)+amber*(expf(-u*10)*1.4f*open);
   return cover?P{.02,.09,.15}+gold*(.25f*glint):col*.63f;
  };
  for(int i=0;i<58;i++)for(int j=0;j<10;j++){
   float u=i/58.f,v=-1+j*.2f,U=(i+1)/58.f,V=v+.2f;
   P a=cam(pos(u,v)),b=cam(pos(U,v)),c=cam(pos(U,V)),d=cam(pos(u,V));
   P m=color(u,v),n=color(U,v),o=color(U,V),p=color(u,V);
   tri(a,b,c,m,n,o);tri(a,c,d,m,o,p);
  }
  auto trace=[&](float from,float to,float v,float w,P col){
   for(int i=0;i<48;i++)ray(pos(from+(to-from)*i/48,v),pos(from+(to-from)*(i+1)/48,v),w,col,1);
  };
  P edge=leaf==13?amber*1.6f:cover?gold*1.4f:gold*(.38f+.18f*cosf(leaf*3));
  trace(0,1,1,cover?2:1.3f,edge);trace(0,1,-1,1,edge);
  for(int i=0;i<20;i++)ray(pos(1,i*.1f-1),pos(1,i*.1f-.9f),1.2,edge,1);
  if(leaf==13){
   for(float v:{-.88f,.88f})trace(.10,.93,v,1.5,amber*.67f);
   for(int j=0;j<26;j++){
    float v=j*.063f-.79f;
    for(float u=.15f;u<.88f;u+=.065f)if(rnd()>.13)trace(u,u+.03f+rnd()*.025f,v,.95f,P{-.13,-.10,-.075});
   }
  }
 }
}
struct Node{P at;float size,light;};
vector<Node> nodes;
float prog;
void branch(P start,P axis,int lvl,float len,float age,float az){
 float span=lvl==0?.245f:.144f-lvl*.009f;
 float portion=sat((prog-age)/span);
 P end=start+axis*len;
 P bend= P{norm()*.27f,norm()*.16f,norm()*.26f}*len;
 if(!lvl)bend={.085,0,-.06};
 auto path=[&](float u){return mix(start,end,u)+bend*sinf(pi*u);};
 float thick=15.f*powf(.63f,lvl);
 float warm=sm(.45f,1.24f,end.y);
 P tint=mix(gold,ice,sat(.11f*lvl+.5f*warm));
 int count=max(2,13-3*lvl);
 float seed=rnd()*6;
 for(int strand=0;strand<count;strand++){
  auto coil=[&](float u){
    float a=seed+strand*2.4f+u*3.2f+t*.23f;
    float r=thick*.0037f*(.8f+.45f*sinf(u*5+seed))*(1-.4f*u);
    return path(u)+P{cosf(a)*r,sinf(a)*r*.3f,sinf(a)*r};
  };
  float lum=(.2+.52*rnd())*(lvl>3?.74f:.55f);
  int seg=lvl<3?14:5;
  if(portion>0)for(int i=0;i<seg;i++){
   float a=(float)i/seg,b=min((i+1.f)/seg,portion);if(a>=b)break;
   float flash=expf(-powf((prog-age-a*span)*28,2));
   ray(coil(a),coil(b),lvl<2?1.65f:.85f,tint*(lum*(1+.6f*flash)));
  }
 }
 if(portion>0&&portion<1)dot(cam(path(portion)),2.7f,pearl*2,1);
 float power=(.72f+.3f*sinf(seed+t*2))*sm(.72f,1,portion);
 nodes.push_back({end,.91f+3.9f*powf(rnd(),2)*rnd(),power});
 if(lvl==5)return;
 int nc=lvl==0?7:lvl==1?4:lvl==2?3:2;
 float seed2=rnd()*6.28f;
 for(int k=0;k<nc;k++){
  float a=az+(lvl==0?(2*pi*k/nc+.25f):((k%2==0?1:-1)*(.6f+rnd()*.95f)+k*.5f));
  float tilt=lvl==0?.96f+.38f*norm():.72f+.78f*rnd();
  P dir={cosf(a)*sinf(tilt),cosf(tilt),sinf(a)*sinf(tilt)};
  if(lvl==0&&k==1)dir={.11f,1,.065f};
  if(lvl==1&&k==0)dir={0,1,0};
  if(lvl>0)dir=(axis*.54f+dir*.86f+P{0,.12,0}).unit();
  if(end.y>.93f)dir.y*=.49;
  if(end.x*end.x+end.z*end.z>2.35)dir=dir*.5f+P{0,.16f,0};
  float length=(lvl==0?.78f:len*.74f)*(.88f+rnd()*.23f);
  float delay=rnd()*.044f;
  branch(end,dir,lvl+1,length,age+span+delay,a);
 }
}
void blurpass(int radius){
 for(int y=0;y<H;y++){P sum;for(int i=-radius;i<W;i++){
 if(i+radius<W)sum=sum+bloom[y][i+radius];if(i-radius-1>=0)sum=sum-bloom[y][i-radius-1];
 if(i>=0)tmp[y][i]=sum*(1.f/(2*radius+1));}}
 for(int x=0;x<W;x++){P sum;for(int i=-radius;i<H;i++){
 if(i+radius<H)sum=sum+tmp[i+radius][x];if(i-radius-1>=0)sum=sum-tmp[i-radius-1][x];
 if(i>=0)bloom[i][x]=sum*(1.f/(2*radius+1));}}
}
unsigned char out[H][W][3];
void frame(float now){
 t=now; rng.seed(508); nodes.clear();
 float ease=1-powf(1-sat(t/3.7f),2.7f);
 theta=-.54f+.68f*ease;up=.23f+.175f*ease;
 dist=6.3+1.7*ease;zoom=235+17*sinf(3.14f*ease);
 prog=1.12f*sat((t-.12f)/2.32f);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  depth[y][x]=-40;
  float u=(x-540)/540.f,v=(630-y)/540.f;
  float d=(u*u+v*v);
  ink[y][x]=P{.003,.026,.074}*expf(-3*d)+ice*(.049f*expf(-u*u*14-v*v*1.7f)) +gold*(.058f*expf(-9*u*u-24*(v+.53f)*(v+.53f)));
 }
 for(int i=0;i<2900;i++){
  auto p=cam({norm()*4,norm()*5,-.5f+rnd()*3-2});
  float s=.42f+1.35f*powf(rnd(),6);
  dot(p,s,(i%4==0?gold:ice)*(.023f+powf(rnd(),4)*(.62f+.36f*sinf(t*1.8f+i*32))),i%53==0?1:0);
 }
 // Fragments of inclined Keplerian orbits at different depths.
 for(int i=0;i<6;i++){
  float a0=i*2.5f+.19f*t*(i%2==0?1:-1);
  float r=1.72f+i*.093f;
  auto orbit=[&](float a){
   float b=.35f+i*.69f;
   float x=r*cosf(a),y=r*sinf(a)*cosf(b),z=r*sinf(a)*sinf(b);
   float tilt=.33f*i;
   return P{x*cosf(tilt)-y*sinf(tilt),y*cosf(tilt)+x*sinf(tilt)+.16f,z};
  };
  float span=sm(.1f,2.2f,t)*5.5f;
  for(int k=0;k<340;k++){
   float u=k/340.f;
   if(i%2==0||k%5<2)ray(orbit(a0+u*span),orbit(a0+(k+1)*span/340),.83,(i%2==0?ice:amber)*(.21f*u*u));
   if(k%87==0)dot(cam(orbit(a0+u*span)),2.85f,amber*(u*1.6f*span/5.5f),1);
  }
 }
 book();
 branch({0,-1.49f,0},{.09f,1,.018f},0,1.04f,0,-.16f);
 for(size_t i=0;i<nodes.size();i++){
  auto a=nodes[i];
  if(a.light<=0)continue;
  P c=mix(ice,amber,i%7==0?1:.045f);
  auto center=cam(a.at);
  if(i%2==0)for(size_t j=i+1;j<nodes.size();j+=3){
   auto b=nodes[j];float d=(a.at-b.at).len();
   if(d<.46f&&d>.15f)ray(a.at,b.at,.73f,c*(sm(.46,.15,d)*.57f*a.light*b.light));
  }
  dot(center,a.size*1.33f,c*(1.8f*a.light),a.size>2.15?1.6:0);
  dot(center,a.size*.7f,pearl*(a.light*3));
 }
 float power=.15f+.85f*sm(.11,.78,t);
 for(int i=0;i<1600;i++){
  float u=fmodf(rnd()+t*.25f,1);
  float a=6.28f*rnd()+u*3.8f+t*.21f;
  float r=(.14f+.98f*powf(1-u,3)+.62f*u*u)*rnd();
  float y=-1.36f+u*2.8f;
  P p={r*cosf(a),y,r*sinf(a)};
  dot(cam(p),.65f+rnd()*.9f,mix(gold,ice,u*u)*(.85f*power*sm(prog+.12f,prog-.21f,u)));
 }
 for(int i=0;i<7;i++){
  float a=2*pi*i/7+t*.6;
  auto current=[&](float u){
    float r=(1-u)*(.32f+.18f*sinf(6*u+i));
    return P{r*cosf(a+4*u),-1.46f+u*.83f,r*sinf(a+4*u)};
  };
  for(int j=0;j<30;j++)ray(current(j/30.f),current((j+1)/30.f),1,amber*power*.56f);
 }
 P seed=cam({0,-1.40f,0});
 dot(seed,12,gold*(2.8f*power),1);
 dot(seed,5,pearl*(4*power),1);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  auto a=ink[y][x];bloom[y][x]=a*sm(.21,.98,max({a.x,a.y,a.z}));blur[y][x]={};
 }
 for(int k:{3,12,36}){
  blurpass(k);blurpass(k);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++)blur[y][x]=blur[y][x]+bloom[y][x]*(k==3?.51f:k==12?.56f:.77f);
 }
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  float m=sm(0,88,min({x,y,W-x,H-y}));
  auto a=ink[y][x]+blur[y][x];
  auto chan=[&](float f,int base){return (unsigned char)clamp(base+m*(255-base)*(1-expf(-1.27f*max(f,0.f))),0.f,255.f);};
  out[y][x][0]=chan(a.x,2);out[y][x][1]=chan(a.y,6);out[y][x][2]=chan(a.z,15);
 }
 fwrite(out,1,sizeof(out),stdout);
}
int main(int argc,char**argv){int start=atoi(argv[1]),end=atoi(argv[2]);for(int i=start;i<=end;i++)frame(i/30.f);}
