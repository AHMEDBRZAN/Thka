// «الراوي»: شخصية القناة. رسّام صغير يتتبع الأشعة داخل أشكال رياضية ناعمة، بلا Blender ولا كرت شاشة.
// g++ -Ofast -march=native -fopenmp narrator.cpp -o narrator ; يقرأ من الدخل سطراً لكل إطار: الملف العرض الارتفاع x0 y0 x1 y1 العيّنات ثم المعاملات بترتيب enum
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <algorithm>
#include <omp.h>
using namespace std; typedef float F;
struct V{F x,y,z;V(F a=0){x=y=z=a;}V(F a,F b,F c):x(a),y(b),z(c){}};
static inline V operator+(V a,V b){return V(a.x+b.x,a.y+b.y,a.z+b.z);}static inline V operator-(V a,V b){return V(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V operator*(V a,V b){return V(a.x*b.x,a.y*b.y,a.z*b.z);}static inline V operator*(V a,F b){return V(a.x*b,a.y*b,a.z*b);}static inline V operator*(F b,V a){return a*b;}static inline V operator/(V a,F b){return a*(1/b);}static inline V operator-(V a){return V(-a.x,-a.y,-a.z);}
static inline F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}static inline F len(V a){return sqrtf(dot(a,a));}static inline V nor(V a){return a/(len(a)+1e-12f);}
static inline V cross(V a,V b){return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}static inline V mix(V a,V b,F t){return a+(b-a)*t;}static inline F mix(F a,F b,F t){return a+(b-a)*t;}
static inline F cl(F x,F a=0,F b=1){return x<a?a:x>b?b:x;}static inline F ss(F a,F b,F x){F t=cl((x-a)/(b-a));return t*t*(3-2*t);}
static inline F smin(F a,F b,F k){F h=max(k-fabsf(a-b),0.f)/k;return min(a,b)-h*h*k*.25f;}static inline F smax(F a,F b,F k){return -smin(-a,-b,k);}
struct M3{V a,b,c;};static inline V up(const M3&m,V p){return m.a*p.x+m.b*p.y+m.c*p.z;}static inline V dn(const M3&m,V p){return V(dot(m.a,p),dot(m.b,p),dot(m.c,p));}
static M3 rot(F yaw,F pit,F rol){F a=cosf(yaw),b=sinf(yaw),c=cosf(pit),d=sinf(pit),e=cosf(rol),f=sinf(rol);auto R=[&](V p){p=V(p.x*e-p.y*f,p.x*f+p.y*e,p.z);p=V(p.x,p.y*c-p.z*d,p.y*d+p.z*c);return V(p.x*a+p.z*b,p.y,-p.x*b+p.z*a);};return{R(V(1,0,0)),R(V(0,1,0)),R(V(0,0,1))};}
static inline F ell(V p,V r){F k0=len(V(p.x/r.x,p.y/r.y,p.z/r.z)),k1=len(V(p.x/(r.x*r.x),p.y/(r.y*r.y),p.z/(r.z*r.z)));return k0<1e-4f?-min(r.x,min(r.y,r.z)):k0*(k0-1)/k1;}
static inline F cap(V p,V a,V b,F ra,F rb,F*t=0){V pa=p-a,ba=b-a;F h=cl(dot(pa,ba)/dot(ba,ba));if(t)*t=h;return len(pa-ba*h)-mix(ra,rb,h);}
static inline F box(V p,V b,F r){V q(fabsf(p.x)-b.x+r,fabsf(p.y)-b.y+r,fabsf(p.z)-b.z+r);return len(V(max(q.x,0.f),max(q.y,0.f),max(q.z,0.f)))+min(max(q.x,max(q.y,q.z)),0.f)-r;}
static inline unsigned hs(int x,int y,int z){unsigned h=x*374761393u+y*668265263u+z*2147483647u*3u+z*1274126177u;h=(h^(h>>13))*1274126177u;return h^(h>>16);}
static inline F h1(int x,int y,int z){return (hs(x,y,z)&0xffffff)/16777216.f;}
static F noi(V p){int X=floorf(p.x),Y=floorf(p.y),Z=floorf(p.z);F u=p.x-X,v=p.y-Y,w=p.z-Z;u=u*u*(3-2*u);v=v*v*(3-2*v);w=w*w*(3-2*w);F r=0;for(int i=0;i<8;i++){int a=i&1,b=i>>1&1,c=i>>2;r+=h1(X+a,Y+b,Z+c)*(a?u:1-u)*(b?v:1-v)*(c?w:1-w);}return r;}
static F fbm(V p,int n=4){F s=0,a=.5;for(int i=0;i<n;i++){s+=a*noi(p);p=V(p.y*2.03f+1.7f,p.z*2.01f-3.1f,p.x*2.05f+5.3f);a*=.5f;}return s;}
struct Rng{unsigned s;F operator()(){s^=s<<13;s^=s>>17;s^=s<<5;return (s&0xffffff)/16777216.f;}};

enum{YAW,PIT,ROL,LEAN,TW,GX,GY,LID,BRU,BRI,MW,MU,MD,MC,OPEN,LX,LY,LZ,LFX,LFY,LFZ,LNX,LNY,LNZ,RX,RY,RZ,RFX,RFY,RFZ,RNX,RNY,RNZ,CURL_L,CURL_R,GLOW,SQ,BREATH,BOOK,POINT_R,HX,HZ,WIND,WPH,NP};
enum{SKIN,EYE,HAIR,BROW,KNIT,SCARF,WOOD,PAGE,COVER,GOLD,CAV,TEETH,TONG,LASH,NAIL,LAMP,FLAME};
static F P[NP];static M3 HM;static V HP,PV(0,-.98f,-.12f);
static V Eo(.350f,.045f,.665f);static const F ER=.278f;

// ---- الشعر: خطوط مرشدة تتبع اتجاه التمشيط، وكل خصلة شريط ناعم مدبب يتأخر عن حركة الرأس. تُحفر في شبكة مسافات لكل إطار
static const V G0(-1.62f,-1.12f,-1.62f),G1(1.62f,1.72f,1.62f);static const F GS=.0105f;static int GX_,GY_,GZ_;static vector<F> G,GB;static vector<short> GT;
static F skull(V p){return ell(p-V(0,.17f,-.10f),V(1.0f,1.0f,.98f));}
static const V SC(0,.17f,-.10f);
struct Lock{V c[17],b[17],o[17];F r[17];F s;};static vector<Lock> LK,LR;static const int SG=16;static const F FLAT=.46f;
static F line_(V n){F a=atan2f(n.x,n.z);F f=fabsf(a);return f<.62f?.665f-.03f*cosf(a*5):f<1.25f?mix(.62f,-.02f,ss(.66f,1.25f,f)):f<1.75f?mix(-.02f,.12f,ss(1.25f,1.5f,f)):mix(.10f,-.52f,ss(1.75f,2.4f,f));}
// اتجاه المشط عند نقطة: فرق جانبي، يمين أكثر من يسار، ومن الخلف إلى الأسفل
static V comb(V n,F side){F back=ss(.25f,-.45f,n.z);V d=V(side*1.0f,-.10f,.34f)*(1-back)+V(side*.45f,-.9f,-.35f)*back;d=d+V(0,-1.35f,0)*ss(.75f,-.1f,n.y)+V(0,0,-.55f)*ss(.35f,.9f,fabsf(n.x))*(1-back)*ss(.6f,.0f,n.y);return nor(d-n*dot(d,n));}
static void grow(){Rng r{77123};vector<V> Q;const F PX=-.30f;
 for(int k=0;k<60000&&Q.size()<430;k++){F u=2*r()-1,a=6.2832f*r();V n(sqrtf(1-u*u)*cosf(a),u,sqrtf(1-u*u)*sinf(a));if(n.y<line_(n)+.02f)continue;bool ok=true;for(auto&q:Q)if(len(q-n)<.118f){ok=false;break;}if(ok)Q.push_back(n);}
 // الخصل القريبة من الفرق فوق البقية
 auto top=[&](V n){return n.y*1.0f-fabsf(n.x-PX)*.55f;};sort(Q.begin(),Q.end(),[&](V x,V y){return top(x)<top(y);});
 for(V n:Q){F side=n.x>PX?1:-1;bool fr=n.z>.30f&&n.y>.45f;F up=ss(-.2f,.95f,top(n));F L=mix(.62f,1.12f,up)*mix(.90f,1.12f,r());if(n.y<.12f)L=mix(.26f,.42f,r());if(side<0&&n.z>0)L*=.80f;F R=mix(.092f,.125f,r())*(n.y<.12f?.72f:1.f),lift=mix(.030f,.065f,r())+.105f*up+(fr?.05f:0.f),ph=6.28f*r(),am=mix(.006f,.024f,r());Lock K;K.s=r();
  V c=n;V dir=comb(n,side);V jit=nor(cross(n,dir))*((r()-.5f)*.22f);
  for(int i=0;i<=SG;i++){F u=(F)i/SG;V on=nor(c);dir=nor(mix(dir,comb(on,side)+jit,.45f));V b=nor(cross(on,dir));F h=.020f+lift*sinf(min(1.f,.18f+u*.95f)*3.1416f*.86f)+(u>.78f?(u-.78f)*.16f:0);V p=on*(1+h)+b*(am*sinf(ph+u*4.6f)*u);K.c[i]=SC+V(p.x,p.y,p.z*.985f);K.b[i]=b;K.o[i]=on;K.r[i]=R*(u<.16f?mix(.55f,1.f,u/.16f):powf(max(0.f,1-(u-.16f)/.84f),.50f))+.0035f;c=nor(c+dir*(L/SG));}
  LR.push_back(K);}
 // شعيرات خفيفة على الحافة
 for(int k=0;k<70;k++){int i=(int)(r()*LR.size());Lock K=LR[i];if(K.o[0].y<.3f)continue;F q=(r()-.5f)*2.4f,l=.02f+.05f*r();for(int j=0;j<=SG;j++){F u=(F)j/SG;K.c[j]=K.c[j]+K.b[j]*(K.r[j]*q)+K.o[j]*(l*u+.016f);K.r[j]=.0085f*(1-u*.7f);}K.s=r();LR.push_back(K);}
}
static F HS[4]={99,99,99,99};
static void hair(F sx,F sz,F wd,F wp){if(G.empty()){GX_=(G1.x-G0.x)/GS;GY_=(G1.y-G0.y)/GS;GZ_=(G1.z-G0.z)/GS;size_t N=(size_t)GX_*GY_*GZ_;GB.resize(N);G.resize(N);GT.resize(N);grow();
#pragma omp parallel for
  for(int z=0;z<GZ_;z++)for(int y=0;y<GY_;y++)for(int x=0;x<GX_;x++){V p=G0+V(x,y,z)*GS,n=nor(p-SC);F d=smax(skull(p)-.030f,(line_(n)-n.y)*.8f,.05f);GB[((size_t)z*GY_+y)*GX_+x]=min(.085f,d);}}
 if(HS[0]==sx&&HS[1]==sz&&HS[2]==wd&&HS[3]==wp)return;HS[0]=sx;HS[1]=sz;HS[2]=wd;HS[3]=wp;G=GB;fill(GT.begin(),GT.end(),-1);LK=LR;
 for(auto&K:LK){F st=.65f+.7f*K.s;V c0=K.c[0];for(int i=1;i<=SG;i++){F u=(F)i/SG,w=u*u*st;V o=K.o[i];F br=wd*sinf(wp+K.s*2.2f+K.c[0].x*1.7f-u*1.9f);V m=V(sx,0,sz)*w+K.b[i]*(br*w);m=m-o*min(0.f,dot(m,o))+o*(.25f*len(m)*u);K.c[i]=K.c[i]+m;}}
 const F M=.078f;int nl=LK.size();
#pragma omp parallel for schedule(static,1)
 for(int slab=0;slab<48;slab++){int za=slab*GZ_/48,zb=(slab+1)*GZ_/48-1;for(int L=0;L<nl;L++){Lock&K=LK[L];for(int i=0;i<SG;i++){V a=K.c[i],b=K.c[i+1];F ra=K.r[i],rb=K.r[i+1],m=max(ra,rb)+M;int z0=max(za,(int)((min(a.z,b.z)-m-G0.z)/GS)),z1=min(zb,(int)((max(a.z,b.z)+m-G0.z)/GS)+1);if(z0>z1)continue;int x0=max(0,(int)((min(a.x,b.x)-m-G0.x)/GS)),x1=min(GX_-1,(int)((max(a.x,b.x)+m-G0.x)/GS)+1),y0=max(0,(int)((min(a.y,b.y)-m-G0.y)/GS)),y1=min(GY_-1,(int)((max(a.y,b.y)+m-G0.y)/GS)+1);V ba=b-a;F bb=1/dot(ba,ba);V X=nor(K.b[i]+K.b[i+1]),O=nor(K.o[i]+K.o[i+1]);
   for(int z=z0;z<=z1;z++)for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){V p=G0+V(x,y,z)*GS-a;F h=cl(dot(p,ba)*bb);V q=p-ba*h;F r=mix(ra,rb,h),e=dot(q,X),f=dot(q,O),l2=max(0.f,dot(q,q)-e*e-f*f);F fr=r<.012f?r:r*FLAT;F k0=sqrtf(e*e/(r*r)+f*f/(fr*fr)+l2/(r*r)),k1=sqrtf(e*e/(r*r*r*r)+f*f/(fr*fr*fr*fr)+l2/(r*r*r*r));F d=k0<1e-3f?-fr:k0*(k0-1)/k1;d=max(d,sqrtf(dot(q,q))-r);if(d>M)continue;size_t I=((size_t)z*GY_+y)*GX_+x;if(d<G[I])GT[I]=L;G[I]=smin(G[I],d,.007f);}}}}
}
static inline F hgrid(V p){V q=(p-G0)/GS;V c(cl(q.x,0,GX_-1.01f),cl(q.y,0,GY_-1.01f),cl(q.z,0,GZ_-1.01f));F out=len(q-c)*GS;int x=c.x,y=c.y,z=c.z;F u=c.x-x,v=c.y-y,w=c.z-z;size_t i=((size_t)z*GY_+y)*GX_+x;size_t dy=GX_,dz=(size_t)GX_*GY_;
 return out+mix(mix(mix(G[i],G[i+1],u),mix(G[i+dy],G[i+dy+1],u),v),mix(mix(G[i+dz],G[i+dz+1],u),mix(G[i+dz+dy],G[i+dz+dy+1],u),v),w);}
// أقرب خصلة لهذه النقطة: اتجاهها، وموضعنا بعرضها وطولها. عليها تُرسم الشعيرات متصلة من الجذر إلى الطرف
static bool strand(V p,V&t,V&b,F&v,F&u,F&id){V q=(p-G0)/GS;int X=q.x,Y=q.y,Z=q.z;int cand[8],n=0;for(int k=0;k<8;k++){int x=min(GX_-1,max(0,X+(k&1))),y=min(GY_-1,max(0,Y+(k>>1&1))),z=min(GZ_-1,max(0,Z+(k>>2)));int L=GT[((size_t)z*GY_+y)*GX_+x];if(L<0)continue;bool h=false;for(int j=0;j<n;j++)h|=cand[j]==L;if(!h)cand[n++]=L;}
 F best=9;for(int j=0;j<n;j++){Lock&K=LK[cand[j]];for(int i=0;i<SG;i++){V a=K.c[i],ba=K.c[i+1]-a;F h=cl(dot(p-a,ba)/dot(ba,ba));V e=p-a-ba*h;F r=mix(K.r[i],K.r[i+1],h);V B=nor(mix(K.b[i],K.b[i+1],h)),O=nor(mix(K.o[i],K.o[i+1],h));F x=dot(e,B),o=dot(e,O);F d=(sqrtf(x*x/(r*r)+o*o/(r*r*FLAT*FLAT))-1)*r;if(d<best){best=d;V T0=i?K.c[i+1]-K.c[i-1]:ba,T1=i<SG-1?K.c[i+2]-a:ba;t=nor(mix(nor(T0),nor(T1),h));b=B;v=x/r;u=(i+h)/SG;id=K.s;}}}return best<9;}

// ---- الوجه
static inline F mouth2(V p,F w,F u,F d){F x=p.x,y=p.y-P[MC]*(p.x*p.x-w*w*.35f)*2.2f;if(max(u,d)<.012f){F ax=fabsf(x);return ax>=w?sqrtf((ax-w)*(ax-w)+y*y):fabsf(y)-.006f*(1-x*x/(w*w));}F ax=fabsf(x),ay=fabsf(y);F q=ax*ax/(w*w);F h=y>0?u:d;if(q<1)h=mix(h,(u+d)*.5f,expf(-y*y*5200)*ss(.35f,1.f,ax/w)*ss(1.f,.85f,ax/w));F a=w,b=h,tx=.707f,ty=.707f;for(int k=0;k<4;k++){F ex=(a*a-b*b)*tx*tx*tx/a,ey=(b*b-a*a)*ty*ty*ty/b,rx=a*tx-ex,ry=b*ty-ey,qx=ax-ex,qy=ay-ey,r=sqrtf(rx*rx+ry*ry),z=sqrtf(qx*qx+qy*qy)+1e-6f;tx=cl((qx*r/z+ex)/a);ty=cl((qy*r/z+ey)/b);F t=sqrtf(tx*tx+ty*ty)+1e-6f;tx/=t;ty/=t;}F D=sqrtf((ax-a*tx)*(ax-a*tx)+(ay-b*ty)*(ay-b*ty));return q+y*y/(h*h)<1?-D:D;}
struct Hit{F d;int m;};static inline void put(Hit&h,F d,int m){if(d<h.d){h.d=d;h.m=m;}}
static const V MO(.0f,-.455f,.80f);
static F faceb(V p){F ax=sqrtf(p.x*p.x+.0012f);V q(ax,p.y,p.z);F d=skull(p);d=smin(d,ell(q-V(.40f,-.30f,.30f),V(.50f,.46f,.52f)),.34f);d=smin(d,ell(p-V(0,-.50f,.34f),V(.50f,.40f,.52f)),.30f);d=smin(d,ell(p-V(0,-.735f,.50f),V(.215f,.17f,.22f)),.22f);
 d=smax(d,-ell(q-V(.37f,.07f,1.02f),V(.33f,.25f,.24f)),.24f);d=smin(d,ell(q-V(.34f,.42f,.64f),V(.36f,.17f,.19f)),.26f);
 F nz=cap(p,V(0,.10f,.86f),V(0,-.145f,1.02f),.062f,.098f);nz=smin(nz,len(p-V(0,-.158f,1.055f))-.098f,.07f);nz=smin(nz,len(q-V(.088f,-.185f,.965f))-.062f,.06f);d=smin(d,nz,.12f);d=smax(d,-(ell(q-V(.050f,-.245f,1.02f),V(.032f,.026f,.050f))),.03f);
 d=smax(d,-cap(p,V(0,-.265f,1.03f),V(0,-.325f,1.0f),.022f,.026f),.05f);
 // انتفاخ الخد مع الابتسامة
 F s=P[SQ];d=smin(d,ell(q-V(.47f,-.235f-.03f*(1-s),.62f),V(.23f,.18f,.20f)),.20f);return d;}
static inline V eyeL(V p,F s){return V(p.x*s,p.y,p.z)-Eo;}
static void face(V p,Hit&h){F d=faceb(p);
 for(int k=0;k<2;k++){F s=k?1:-1;V q(p.x*s,p.y,p.z);V e=q-V(1.005f,-.02f,-.02f);if(len(e)<.55f){V r(e.x*.80f-e.z*.60f,e.y,e.x*.60f+e.z*.80f);r=V(r.x,r.y,r.z);F o=ell(r-V(.05f,.02f,0),V(.105f,.265f,.205f));F in=ell(r-V(.135f,.04f,.02f),V(.085f,.195f,.135f));o=smax(o,-in,.05f);o=smin(o,len(r-V(.055f,-.02f,.115f))-.055f,.05f);d=smin(d,o,.06f);}}
 // الفم
 F w=P[MW],o=P[OPEN];V m=p-MO;m.y-=P[MC]*0;if(fabsf(m.x)<.6f&&fabsf(m.y)<.5f&&p.z>.3f){F mu=max(P[MU],.006f),md=max(P[MD],.006f);F m2=mouth2(m,w,mu,md);
  F yc=m.y-P[MC]*(m.x*m.x-w*w*.35f)*2.2f;F tp=ss(1.12f,.25f,fabsf(m.x)/w);F ru=mix(.020f,.039f,tp)*(1-.10f*expf(-m.x*m.x*420)),rl=mix(.020f,.049f,tp);F ul=ss(-.025f,.025f,yc),r=mix(rl,ru,ul),a=m2-mix(.024f,.018f,ul);F lip=sqrtf(a*a+d*d)-r;d=smin(d,lip,.045f);
  if(o>.001f)d=smax(d,-max(m2,-(p.z-.42f)),.018f);else d=smax(d,-(sqrtf(m2*m2+d*d)-.011f),.016f);
  // غمازة طرفي الفم
  V c(fabsf(m.x)-w-.028f,m.y-P[MC]*w*w*1.43f,p.z-.885f+w*.42f);d=smax(d,-(ell(c,V(.030f,.052f,.06f)))-.12f*o,.07f);
  if(o>.001f){F cz=sqrtf(max(0.f,1-m.x*m.x*1.6f));F tx=m.x/.088f;F gap=fabsf(tx-floorf(tx)-.5f);F th=box(V(m.x,m.y-(mu-.030f)-P[MC]*(m.x*m.x-w*w*.35f)*2.0f,p.z-(.845f*cz+.0f)),V(w*.86f,.058f,.030f),.022f)+.012f*ss(.40f,.5f,gap);if(w>.13f)put(h,max(th,m2-.004f),TEETH);
   F tn=ell(V(m.x,m.y+md*.98f+.02f,p.z-.70f),V(w*.66f,md*.52f+.03f,.20f));tn=smax(tn,-(cap(V(m.x,m.y+md*.44f,p.z-.70f),V(0,0,-.1f),V(0,0,.25f),.012f,.012f)),.04f);put(h,max(tn,m2+.012f),TONG);
   F cv=max(m2-.05f,fabsf(p.z-.44f)-.03f);put(h,cv,CAV);}}
 // العينان والجفون
 for(int k=0;k<2;k++){F s=k?1:-1;V e=eyeL(p,s);F l=len(e);if(l>.62f)continue;F ld=P[LID];put(h,l-ER,EYE);
  F sq=P[SQ];F ay=atan2f(e.y+.02f*e.x,e.z);F shell=fabsf(l-(ER+.022f))-.021f;F topA=mix(-.30f,.78f,ld)-.42f*e.x*e.x*4+.10f*e.x,botA=mix(-.34f,-.62f+.24f*sq,ld)+1.5f*e.x*e.x;F upl=max(shell,(topA-ay)*l*.9f),lol=max(shell,(ay-botA)*l*.9f);
  upl=smin(upl,sqrtf(powf(l-ER-.024f,2)+powf((topA-ay)*l*.9f,2))-.022f,.02f);lol=smin(lol,sqrtf(powf(l-ER-.018f,2)+powf((ay-botA)*l*.9f,2))-.016f,.02f);if(e.z<-.05f){upl+=.2f;lol+=.2f;}
  d=smin(d,upl,.050f);d=smin(d,lol,.075f);d=smax(d,-(l-ER+.004f),.004f);
  if(l<.46f){  // خط رموش واحد

   F ln=sqrtf(powf(l-ER-mix(.066f,.040f,cl(ld*1.6f)),2)+powf((topA-mix(-.035f,.045f,cl(ld*1.6f))-ay)*l*.9f,2))-(mix(.005f,.0125f,ss(-.2f,.2f,e.x))+.005f*(1-cl(ld*1.6f)));if(e.z>0)put(h,ln,LASH);}}
 put(h,d,SKIN);
 // الحاجبان
 for(int k=0;k<2;k++){F s=k?1:-1;V q(p.x*s,p.y,p.z);if(len(q-V(.38f,.48f,.82f))>.55f)continue;F bu=P[BRU]*.10f,bi=P[BRI]*.10f;V a(.150f,.478f+bu+bi,.935f),b(.36f,.530f+bu+.2f*bi,.888f),c(.60f,.435f+bu-.25f*bi,.715f);F t;F d1=cap(V(q.x,q.y,q.z),a,b,.029f,.039f,&t),d2;F u;d2=cap(q,b,c,.039f,.011f,&u);F bd=smin(d1,d2,.03f);F st=sinf((q.x*.75f+q.y*.8f)*230+noi(q*26)*7);bd+=.0024f*st;put(h,bd,BROW);}
}

// ---- الجسم والكفان
static V BO;static thread_local F TU,TV;static thread_local V TT;static thread_local F SHF;static bool NOARM=false;
struct Arm{V S,E,W;M3 m;F cu,pt;int s;};static Arm AR[2];
static void ik(){for(int k=0;k<2;k++){int o=k?RX:LX;Arm&a=AR[k];F s=k?1:-1;a.s=s;a.S=V(s*.74f,-1.74f,-.20f)+BO;a.W=V(P[o],P[o+1],P[o+2]);V f=nor(V(P[o+3],P[o+4],P[o+5])),n=V(P[o+6],P[o+7],P[o+8]);n=nor(n-f*dot(n,f));a.m={cross(f,n),f,n};a.cu=P[k?CURL_R:CURL_L];a.pt=k?P[POINT_R]:0;
 const F U=1.02f,D=.92f;V d=a.W-a.S;F L=min(len(d),U+D-.01f);V e=nor(d);a.W=a.S+e*L;F q=(U*U-D*D+L*L)/(2*L),h=sqrtf(max(0.f,U*U-q*q));V pole(s*1.0f,-.75f,-.35f);pole=nor(pole-e*dot(pole,e));a.E=a.S+e*q+pole*h;}}
static F hand(V p,const Arm&a,int*mm){V q=dn(a.m,p-a.W);F t=-a.s;q.x*=t; // الإبهام دائماً في جهة x الموجبة
 F d=ell(q-V(0,.17f,0),V(.178f,.205f,.082f));{V wa=dn(a.m,a.E-a.W);wa.x*=t;wa=nor(wa)*.15f;d=smin(d,cap(q,wa,V(0,.05f,0),.104f,.122f),.08f);}d=smin(d,ell(q-V(.10f,.09f,.035f),V(.085f,.13f,.075f)),.05f);
 static const F X[4]={.118f,.041f,-.037f,-.108f},L[4]={.165f,.185f,.172f,.135f};F nail=1;F palm=d,fd=9;for(int i=0;i<4;i++){F c=a.cu*(1+.10f*i);if(a.pt>0)c=i==0?mix(c,.06f,a.pt):mix(c,1.75f,a.pt);V r(X[i],.315f-.012f*fabsf(i-1.3f),0);F sx=X[i]*.28f;V d1=nor(V(sx,cosf(c*.55f),sinf(c*.55f))),d2=nor(V(sx*.8f,cosf(c*1.25f),sinf(c*1.25f))),d3=nor(V(sx*.4f,cosf(c*1.75f),sinf(c*1.75f)));F R=i==3?.047f:.054f;V b=r+d1*L[i],e=b+d2*(L[i]*.62f),g=e+d3*(L[i]*.44f);
  F f=cap(q,r-d1*.12f,b,R*1.02f,R);f=smin(f,cap(q,b,e,R,R*.94f),.02f);f=smin(f,cap(q,e,g,R*.94f,R*.86f),.02f);if(a.pt>0)fd=smin(fd,smin(palm,f,.028f),mix(.028f,.004f,a.pt));else d=smin(d,f,.028f);V bk=nor(cross(d3,V(1,0,0)));if(bk.z>0)bk=-bk;V nq=q-(g+bk*(R*.55f)-d3*.006f);nail=min(nail,ell(V(nq.x,dot(nq,d3),dot(nq,bk)),V(.036f,.046f,.034f)));}
 if(a.pt>0)d=min(d,fd);F c=a.cu;V r(.135f,.06f,.035f),b(.245f-.05f*c,.20f,.065f+.07f*c),e(.275f-.12f*c,.335f,.085f+.13f*c);F f=smin(cap(q,r,b,.066f,.057f),cap(q,b,e,.057f,.049f),.02f);d=smin(d,f,.05f);*mm=SKIN;if(nail<d+.0005f&&nail<.05f){*mm=NAIL;d=min(d,nail);}return d;}
static void body(V p,Hit&h,bool hands=true){V q=p-BO;F d=ell(q-V(0,-2.12f,-.24f),V(.80f,.86f,.54f));d=smin(d,ell(q-V(0,-3.05f,-.22f),V(.80f,.95f,.56f)),.45f);d=smin(d,cap(V(fabsf(q.x),q.y,q.z),V(.15f,-1.52f,-.20f),V(.70f,-1.74f,-.20f),.25f,.265f),.30f);
 F tu=atan2f(q.x,q.z+.24f)*8.6f,tv=q.y*8.4f;
 for(int k=0;k<2&&!NOARM;k++){Arm&a=AR[k];F t,u;F r=len(p-(a.S+a.W)*.5f);if(r>1.75f){put(h,r-1.6f,KNIT);continue;}F f1=cap(p,a.S,a.E,.268f,.225f,&t),f2=cap(p,a.E,a.W,.225f,.158f,&u);V A=nor(a.W-a.E);F el=len(p-a.E);F f=smin(f1,f2,.10f);f+=.012f*sinf((t-u)*15+noi(p*3.1f)*5)*expf(-el*el*3.2f);
  // الكم المقلوب
  F cu=cap(p,mix(a.E,a.W,.80f),mix(a.E,a.W,.98f),.186f,.180f);F big=min(f,cu);if(big<d){V X=nor(cross(A,V(.3f,1,.2f))),Y=cross(A,X);V z=p-(f1<f2?a.S:a.E);V ax=f1<f2?nor(a.E-a.S):A;X=nor(cross(ax,V(.3f,1,.2f)));Y=cross(ax,X);tu=atan2f(dot(z,X),dot(z,Y))*(cu<f?2.6f:3.4f);tv=dot(z,ax)*8.4f;if(cu<f)tv=99;}
  d=smin(d,f,.16f);d=min(d,cu);{F w9=len(p-a.W);if(w9<1.15f){int m;F g=hand(p,a,&m);put(h,g,m);}else put(h,w9-1.0f,SKIN);}}
 // ثنيات القماش
 d+=.020f*(fbm(V(q.x*2.1f,q.y*3.4f,q.z*2.1f),2)-.4f)*ss(-3.1f,-2.0f,q.y);if(d<h.d){TU=tu;TV=tv;}put(h,d,KNIT);
 // الرقبة والوشاح
 F nk=cap(p,V(0,-1.35f,-.20f)+BO,V(0,-.62f,-.10f)+BO*1.3f,.30f,.27f);put(h,nk,SKIN);
 V c=q-V(0,-1.20f,-.10f);F th=atan2f(c.x,c.z);for(int w=0;w<2;w++){F R1=w?.60f:.50f,R2=w?.56f:.47f,yy=w?-.215f-.10f*cosf(th-.35f):.055f-.055f*cosf(th+.5f);F rr=len(V(c.x/R1,c.z/R2,0));F rad=(rr-1)*(R1+R2)*.5f;F y=c.y-yy;F fo=.030f*sinf(th*5+w*2+y*7)+.018f*sinf(th*11+y*9+w);F tb=sqrtf(rad*rad*1.15f+y*y*.82f)-(w?.185f:.165f)-fo;tb*=.80f;if(tb<h.d){TU=th*(w?9.5f:8.f);TV=(y+rad*.4f)*13;}put(h,tb,SCARF);}
 {V a(.23f,-1.52f,.50f),b(.33f,-2.02f,.485f),e(.30f,-2.52f,.44f);F t=cl((a.y-q.y)/(a.y-e.y));V m=t<.5f?mix(a,b,t*2):mix(b,e,t*2-1);F wd=.155f+.03f*t,dx=q.x-m.x-.02f*sinf(q.y*7),dz=q.z-m.z-.030f*sinf(q.x*17+q.y*2.5f);F yc=max(q.y-a.y-.1f,e.y-q.y);F dd=max(max(fabsf(dx)-wd,fabsf(dz)-.052f),yc);dd=sqrtf(powf(max(fabsf(dx)-wd+.05f,0.f),2)+powf(max(fabsf(dz)-.012f,0.f),2)+powf(max(yc+.05f,0.f),2))-.05f;dd*=.85f;if(dd<h.d){TU=dx*13;TV=q.y*13;}put(h,dd,SCARF);
  if(q.y<e.y+.05f&&q.y>e.y-.28f&&fabsf(dx)<.25f){F fx=dx/.052f;F id=floorf(fx)+.5f;id=cl(id,-3.5f,3.5f);V z(dx-id*.052f-.012f*sinf(q.y*20+id*3),q.y-e.y,dz);F fr=cap(z,V(0,.02f,0),V(0,-.15f-.03f*h1((int)(id+9),3,1),0),.0165f,.012f);if(fr<h.d){TU=0;TV=0;}put(h,fr,SCARF);}}
 // دبوس الألف الذهبي
 {V z=q-V(-.40f,-1.98f,.315f);F g=cap(z,V(-.008f,-.085f,0),V(.006f,.085f,.0f),.018f,.023f);g=min(g,len(z-V(.012f,.145f,.0f))-.026f);V r=z-V(.012f,.145f,0);F ry=r.y-r.x*.35f;g=min(g,sqrtf(powf(len(V(r.x,r.z,0))-.046f,2)+ry*ry)-.0065f);put(h,g,GOLD);}
}
static const F TY=-3.02f;
static void scene(V p,Hit&h){
 {F d=max(max(p.y-TY,.42f-p.z),-(p.y-TY+.35f));d=box(p-V(0,TY-.12f,3.42f),V(9,.12f,3.0f),.03f);put(h,d,WOOD);}
 // الكتاب المفتوح
 {V q=p-V(0,TY,1.42f);if(len(q)<1.7f){F ax=fabsf(q.x);F cv=box(q-V(0,.030f,0),V(1.02f,.026f,.66f),.02f);put(h,cv,COVER);F f=.065f+.155f*(1-expf(-ax*8))*(1-.42f*ax*ax);F e=max(ax-.95f,fabsf(q.z)-.60f);F pg=max(max((q.y-f)*.82f,e),.05f-q.y);put(h,pg,PAGE);
  F fl=P[BOOK];if(fl>0){F a=fl*3.14159f;V w(q.x*cosf(a)+(q.y-.10f)*sinf(a),-q.x*sinf(a)+(q.y-.10f)*cosf(a),q.z);F bend=.16f*sinf(a)*w.x*(1-w.x);F s=max(max(fabsf(w.y-bend)-.006f,fabsf(w.x-.47f)-.46f),fabsf(q.z)-.59f)*.7f;put(h,s,PAGE);}}else put(h,len(q)-1.45f,PAGE);}
 // الفانوس
 {V q=p-V(-1.62f,TY,.98f);F r=len(V(q.x,q.z,0));if(r<1.2f&&q.y<1.9f){F a=atan2f(q.x,q.z);F hx=r*cosf(fmodf(a+10*1.0472f,1.0472f)-.5236f);F b=max(hx-.27f+.05f*ss(0.f,.12f,q.y),fabsf(q.y-.06f)-.06f)*.8f;b=min(b,max(hx-.24f,fabsf(q.y-.86f)-.028f)*.8f);F rf=max(hx-mix(.27f,.05f,cl((q.y-.88f)/.30f)),max(q.y-1.18f,.87f-q.y))*.7f;b=min(b,rf);b=min(b,len(q-V(0,1.21f,0))-.045f);F ry=q.y-1.345f;b=min(b,sqrtf(powf(sqrtf(q.x*q.x+ry*ry)-.105f,2)+q.z*q.z)-.014f);F sg=fmodf(a+10*1.0472f+.5236f,1.0472f)-.5236f;V z(r*sinf(sg),q.y,r*cosf(sg));b=min(b,cap(z,V(0,.10f,.235f),V(0,.86f,.215f),.016f,.016f));put(h,b,GOLD);
  F fm=ell(q-V(.006f*sinf(q.y*20),.36f,0),V(.062f,.15f,.062f));put(h,fm,FLAME);F cd=max(r-.075f,fabsf(q.y-.17f)-.07f);put(h,cd,PAGE);}else put(h,max(r-1.f,q.y-1.7f),GOLD);}
}
static Hit mapp(V p){Hit h{9e9f,0};V hc=HP+up(HM,V(0,.35f,0)-PV);F b=len(p-hc)-1.95f;if(b>.25f)put(h,b+.1f,SKIN);else{V q=dn(HM,p-HP)+PV;F e=max(fabsf(q.x)-1.3f,max(fabsf(q.y)-1.25f,-.15f-q.z));if(e>.15f){F d=skull(q);d=smin(d,ell(V(fabsf(q.x),q.y,q.z)-V(.40f,-.30f,.30f),V(.50f,.46f,.52f)),.34f);put(h,d*.95f,SKIN);}else face(q,h);F hh=hgrid(q);put(h,hh,HAIR);h.d=min(h.d,9e9f);}
 V bc=p-(V(0,-1.75f,.25f)+BO);F bb=max(fabsf(bc.x)-2.1f,max(fabsf(bc.y)-2.05f,fabsf(bc.z)-2.2f));if(bb>.25f)put(h,bb,KNIT);else body(p,h);scene(p,h);return h;}

static F solid(V p){Hit h{9e9f,0};body(p,h,false);scene(p,h);V q=dn(HM,p-HP)+PV;put(h,faceb(q),SKIN);return h.d;}
static int handpts(const Arm&a,V*o,F*R){int n=0;F t=-a.s;auto add=[&](V q,F r){q.x*=t;o[n]=a.W+up(a.m,q);R[n++]=r;};add(V(0,.17f,0),.082f);add(V(.10f,.12f,0),.082f);add(V(-.10f,.12f,0),.078f);add(V(.10f,.26f,0),.070f);add(V(-.08f,.26f,0),.070f);
 static const F X[4]={.118f,.041f,-.037f,-.108f},L[4]={.165f,.185f,.172f,.135f};for(int i=0;i<4;i++){F c=a.cu*(1+.10f*i);if(a.pt>0)c=i==0?mix(c,.06f,a.pt):mix(c,1.75f,a.pt);V r(X[i],.315f-.012f*fabsf(i-1.3f),0);F sx=X[i]*.28f;V d1=nor(V(sx,cosf(c*.55f),sinf(c*.55f))),d2=nor(V(sx*.8f,cosf(c*1.25f),sinf(c*1.25f))),d3=nor(V(sx*.4f,cosf(c*1.75f),sinf(c*1.75f)));F r0=i==3?.047f:.054f;V b=r+d1*L[i],e=b+d2*(L[i]*.62f),g=e+d3*(L[i]*.44f);add(mix(r,b,.5f),r0);add(b,r0);add(e,r0*.95f);add(g,r0*.87f);}
 F c=a.cu;add(V(.245f-.05f*c,.20f,.065f+.07f*c),.057f);add(V(.275f-.12f*c,.335f,.085f+.13f*c),.049f);return n;}
static void touch(){NOARM=true;for(int k=0;k<2;k++){int o=k?RX:LX;for(int it=0;it<24;it++){V p[32];F R[32];int n=handpts(AR[k],p,R);F worst=.0015f;V g(0);for(int i=0;i<n;i++){F pen=R[i]+.003f-solid(p[i]);if(pen>worst){worst=pen;V z=p[i];F e=.004f;g=V(solid(z+V(e,0,0))-solid(z-V(e,0,0)),solid(z+V(0,e,0))-solid(z-V(0,e,0)),solid(z+V(0,0,e))-solid(z-V(0,0,e)));g=nor(g);}}if(worst<=.0015f)break;g=nor(g*V(.25f,1,1));P[o]+=g.x*worst*.8f;P[o+1]+=g.y*worst*.8f;P[o+2]+=g.z*worst*.8f;ik();}}NOARM=false;}

// ---- الخامات: تفاصيل صغيرة تُضاف عند حساب اتجاه السطح
static inline F knit(F u,F v){if(v>90){return .6f*fabsf(sinf(u*6.5f));}F x=u-floorf(u)-.5f,y=v*1.25f+fabsf(x)*1.15f;y=y-floorf(y)-.5f;F e=1-ss(.26f,.52f,fabsf(y));F c=1-ss(.30f,.50f,fabsf(x))*.85f;c*=ss(.0f,.09f,fabsf(x))*.55f+.45f;return e*.75f*c+c*.25f;}
static F fine(V p,int m){if(m==KNIT)return -.020f*knit(TU,TV)-.003f*noi(p*70);if(m==SCARF)return -.021f*knit(TU,TV)-.004f*noi(p*60);if(m==SKIN)return .0012f*noi(p*55);if(m==COVER)return .003f*fbm(p*30,2);return 0;}
static V normal(V p,int m,F e=.0022f){const V k[4]={V(1,-1,-1),V(-1,-1,1),V(-1,1,-1),V(1,1,1)};V n(0);for(int i=0;i<4;i++){Hit h=mapp(p+k[i]*e);n=n+k[i]*(h.d+(m==KNIT||m==SCARF||m==SKIN||m==COVER?fine(p+k[i]*e,m):0));}return nor(n);}
struct Mt{V al;F ro,sp,ssb,sh;V em;};
static V lin(int r,int g,int b){auto f=[](F c){c/=255;return c<=.04045f?c/12.92f:powf((c+.055f)/1.055f,2.4f);};return V(f(r),f(g),f(b));}
static Mt mat(V p,int m,V&n){Mt o{V(.5f),.6f,.04f,0,0,V(0)};
 V q=dn(HM,p-HP)+PV;
 switch(m){
 case SKIN:case NAIL:{bool hd=q.y>-1.05f&&len(q)<1.75f;V b=lin(226,164,122);if(hd){V a(fabsf(q.x),q.y,q.z);F ck=expf(-powf(len((a-V(.50f,-.24f,.72f))*V(1,1.25f,1)),2)*9),no=expf(-powf(len(q-V(0,-.16f,1.05f)),2)*42),ea=ss(.90f,1.06f,a.x)*ss(.35f,0.f,fabsf(q.y));b=mix(b,lin(228,118,92),cl(ck*.55f+no*.42f+ea*.55f));
   // نمش خفيف
   F fr=0;V g=q*13;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++){int X=floorf(g.x)+i,Y=floorf(g.y)+j;F cx=X+h1(X,Y,7),cy=Y+h1(X,Y,8);F r=.10f+.13f*h1(X,Y,9);if(h1(X,Y,5)>.45f)fr=max(fr,1-ss(r*.4f,r,sqrtf(powf(g.x-cx,2)+powf(g.y-cy,2))));}
   F zone=expf(-powf((a.x-.30f)/.24f,2))*expf(-powf((q.y+.20f)/.13f,2))*(q.z>.5f);b=mix(b,lin(172,100,66),fr*zone*.42f);
   F m2=mouth2(q-MO,P[MW],max(P[MU],.006f),max(P[MD],.006f));F yc=q.y-MO.y-P[MC]*(q.x*q.x-P[MW]*P[MW]*.35f)*2.2f;F ul=ss(-.025f,.025f,yc),lm=q.z>.5f?(1-ss(mix(.044f,.030f,ul),mix(.082f,.062f,ul),m2))*ss(P[MW]+.050f,P[MW]-.03f,fabsf(q.x)):0;b=mix(b,lin(196,92,82),lm*.80f);b=b*(1-.30f*expf(-powf(len(V(q.x*1.2f,q.y+.445f,0)),2)*0)*0);
   F un=expf(-powf(len((a-V(.36f,-.24f,.86f))*V(.8f,2.6f,.5f)),2)*20);b=mix(b,lin(196,122,96),un*.25f);
   F st=ss(.09f,.0f,hgrid(q));b=mix(b,lin(150,96,70),st*.35f);}
  else b=mix(b,lin(226,132,104),.22f);
  o.al=m==NAIL?mix(b,lin(246,190,170),.6f):b;o.ro=m==NAIL?.25f:.42f;o.sp=.035f;o.ssb=1;break;}
 case EYE:{F s=q.x>0?1:-1;V e=nor(eyeL(q,s));F gx=P[GX]*s,gy=P[GY];V g=nor(V(sinf(gx)-.035f,sinf(gy),1));V X=nor(cross(V(0,1,0),g)),Y=cross(g,X);F ex=dot(e,X),ey=dot(e,Y),r=sqrtf(ex*ex+ey*ey);if(dot(e,g)<0)r=2;const F IR=.600f,PU=.290f;V w=mix(lin(250,246,240),lin(232,190,180),ss(.62f,1.0f,r)*.55f);if(r<IR+.03f){F a=atan2f(ey,ex);F fi=.5f+.5f*noi(V(cosf(a)*9,sinf(a)*9,r*4))*1.2f+.25f*sinf(a*34+noi(V(a*4,r*9,1))*6);F u=r/IR;V in=mix(lin(196,120,44),lin(92,44,18),ss(.45f,1.f,u));in=in*(.72f+.45f*fi);in=in*.62f;in=mix(in,lin(196,122,56),ss(.66f,.48f,u)*.40f);F lo=cl(-ey/IR*.9f+.25f);in=in*(0.55f+1.45f*lo);in=mix(in,lin(24,12,8),ss(.80f,1.0f,u)*.92f);in=mix(lin(6,4,4),in,ss(PU-.018f,PU+.022f,r));w=mix(in,w,ss(IR-.018f,IR+.024f,r));}o.al=w;o.ro=.05f;o.sp=.05f;break;}
 case HAIR:{V t(0,-1,0),bb(1,0,0);F v=0,u=.5f,id=.5f;strand(q,t,bb,v,u,id);F k=id*57.3f;F s1=noi(V(v*7+k,k,u*1.2f)),s2=noi(V(v*19+k,k+7,u*2.0f)),s3=noi(V(v*43+k,k+3,u*2.6f));F st=.40f*s1+.35f*s2+.25f*s3;t=nor(t+bb*((s2-.5f)*.16f));t=up(HM,t);V B=up(HM,bb);TT=t;F tn=ss(.18f,.86f,st);o.al=mix(lin(28,17,14),lin(94,60,42),tn*tn*.95f+.12f*id);o.al=o.al*mix(.80f,1.f,ss(.0f,.25f,u))*mix(1.f,.55f,ss(.72f,1.f,fabsf(v)));n=nor(n+B*((s2-.5f)*.85f+(s3-.5f)*.75f));SHF=(s1-.5f)*.30f+(s3-.5f)*.16f;o.ro=.35f;o.sp=.05f;break;}
 case BROW:o.al=lin(56,33,24);o.ro=.6f;break;
 case KNIT:{F k=knit(TU,TV);o.al=lin(74,50,104)*(.55f+.65f*k)*(.88f+.24f*noi(p*9));if(TV>90)o.al=lin(62,42,92)*(.6f+.5f*k);o.ro=.9f;o.sp=.015f;o.sh=.55f;break;}
 case SCARF:{F k=knit(TU,TV);V a=lin(198,134,66);o.al=a*(.50f+.65f*k)*(.90f+.2f*noi(p*8));o.ro=.9f;o.sp=.015f;o.sh=.45f;break;}
 case WOOD:{V w(p.x*.55f+.3f*noi(p*.8f),p.y,p.z*4.2f);F g=fbm(w*2.2f,4);F rg=.5f+.5f*sinf((w.z*1.4f+g*5.5f)*3.0f);o.al=mix(lin(66,34,20),lin(134,78,44),rg*.55f+g*.3f);F pl=fabsf(p.z/1.15f-floorf(p.z/1.15f)-.5f);o.al=o.al*(1-.65f*ss(.488f,.5f,pl));o.ro=.32f;o.sp=.045f;break;}
 case PAGE:{V b=p-V(0,TY,1.42f);o.al=lin(246,230,196);if(n.y>.5f&&fabsf(b.x)<.95f&&fabsf(b.z)<.6f){F ax=fabsf(b.x);F ln=b.z/.092f;F ly=fabsf(ln-floorf(ln)-.5f);int L=floorf(ln);F en=.80f-.22f*h1(L,b.x>0,4);bool pic=b.x<0&&b.z<.05f;if(!pic&&ax>.15f&&ax<en&&fabsf(b.z)<.47f){F wd=noi(V(b.x*24,L*7.3f,1))>.28f;o.al=mix(o.al,lin(92,64,50),(1-ss(.10f,.17f,ly))*wd*.75f);}
   if(pic&&ax>.18f&&ax<.80f&&b.z>-.48f&&b.z<-.02f){F u=(ax-.49f)/.31f,v=(b.z+.25f)/.23f;V sk=mix(lin(52,38,110),lin(232,140,84),cl(.5f+.5f*v));F mo=len(V(u-.35f,v+.35f,0));if(mo<.20f)sk=lin(255,226,150);if(v>.35f+.18f*sinf(u*5))sk=lin(60,40,70);o.al=sk;}
   if(fabsf(ax-.88f)<.006f||fabsf(fabsf(b.z)-.54f)<.006f)o.al=lin(206,150,60);o.al=o.al*(.72f+.28f*ss(0.f,.16f,ax));}
   else if(fabsf(n.y)<.5f)o.al=o.al*(.80f+.2f*sinf(b.y*420));o.ro=.8f;o.sp=.02f;o.ssb=.25f;break;}
 case COVER:o.al=lin(78,24,40);o.ro=.42f;break;
 case GOLD:o.al=lin(206,150,84);o.ro=.28f;o.sp=.75f;break;
 case CAV:o.al=lin(70,18,20);break;case TEETH:o.al=lin(250,244,232);o.ro=.18f;o.ssb=.3f;break;case TONG:o.al=lin(214,92,88);o.ro=.3f;o.ssb=.6f;break;case LASH:o.al=lin(18,11,10);o.ro=.5f;break;
 case FLAME:o.al=V(0);o.em=V(9.f,4.6f,1.25f)*1.1f;break;}
 return o;}
struct Li{V p;F r;V c;};static Li LS[5];static int NL=0;
static V sky(V d){F t=.5f+.5f*d.y;V c=mix(V(.20f,.115f,.075f),V(.130f,.125f,.235f),ss(.15f,.8f,t));F k=max(0.f,dot(d,nor(V(-.7f,.35f,.6f))));return c+V(.34f,.235f,.15f)*k*k*.8f;}
static F march(V o,V d,F mx,int*m,int n=150,F eps=.0009f){F t=0;for(int i=0;i<n;i++){Hit h=mapp(o+d*t);if(h.d<eps*(1+t*.06f)){*m=h.m;return t;}t+=h.d*.88f;if(t>mx)break;}return -1;}
static F shadow(V o,V d,F mx,bool lamp){F t=.012f,r=1;for(int i=0;i<44;i++){Hit h=mapp(o+d*t);if(lamp&&(h.m==FLAME||h.m==GOLD)&&h.d<.05f){t+=.05f;continue;}r=min(r,h.d*26/t+.02f);if(h.d<.0012f)return 0;t+=max(h.d*.92f,.006f);if(t>mx)break;}return cl(r);}
static inline bool bad(V v){unsigned u[3];memcpy(u,&v,12);for(unsigned k:u)if((k&0x7f800000)==0x7f800000)return true;return false;}  // -Ofast يتجاهل isnan
struct Px{V irr,al,sp,n;F a,z;int m;};
static void light(V p,V rd,int m,Px&o,Rng&R,bool prim){V n=normal(p,m),GN=n;Mt M=mat(p,m,n);if(m==HAIR){V c=HP+up(HM,SC-PV);GN=nor(GN+nor(p-c)*1.6f);}if(dot(n,rd)>0)n=nor(n-rd*dot(n,rd)*1.02f);V irr(0),sp=M.em;V v=-rd;
 for(int i=0;i<NL;i++){Li&L=LS[i];V j(R()-.5f,R()-.5f,R()-.5f);V lp=L.p+nor(j)*L.r*sqrtf(R());V l=lp-p;F D=len(l);l=l/D;F at=i<2?1.f:1.f/(.25f+D*D);F nl=dot(n,l);if(i>=2&&L.r<1.9f&&max(L.c.x,L.c.y)*at<.045f)continue;F sh=L.r>1.9f?.82f:nl>-.35f?shadow(p+(m==HAIR?GN*.085f:n*.010f),l,D-L.r*.3f,i==2):0;if(m==HAIR)sh=mix(.30f,1.f,sh);V df;if(M.ssb>0){V w(.34f*M.ssb,.13f*M.ssb,.07f*M.ssb);auto f=[&](F k){F x=cl((nl+k)/(1+k));return x*x*(1-k)+x*k;};F sm=sqrtf(sh);df=V(f(w.x)*mix(sh,sm,.65f*M.ssb),f(w.y)*mix(sh,sm,.2f),f(w.z)*sh);}else df=V(max(nl,0.f)*sh);
  if(m==HAIR){V T1=nor(TT+n*SHF);F tl=dot(T1,l),tv=dot(T1,v);F c1=sqrtf(max(0.f,1-tl*tl))*sqrtf(max(0.f,1-tv*tv))-tl*tv;V hv=nor(l+v);F g=ss(-.25f,.55f,dot(GN,l))*sh;
   // لمعة بشكل حزام ناعم يتبع استدارة الرأس، وتتقطع مع الشعيرات
   F a9=dot(nor(GN+V(0,-.52f+SHF*.9f,0)),hv),band=powf(max(a9,0.f),34.f),soft=powf(max(a9,0.f),7.f);F an=.35f+.65f*powf(max(c1,0.f),4.f);sp=sp+L.c*at*g*an*(V(.095f,.078f,.064f)*band*(.45f+1.1f*max(0.f,.5f+SHF*2.4f))+V(.030f,.018f,.012f)*soft);}
  else{V hh=nor(l+v);F a=max(M.ro*M.ro,.012f)+(i<2?.03f:.0f),nh=max(dot(n,hh),0.f),dD=a*a/(3.1416f*powf(nh*nh*(a*a-1)+1,2));F vh=max(dot(v,hh),0.f),fr=M.sp+(1-M.sp)*powf(1-vh,5)*(1-M.ro);V f0=m==GOLD?M.al*M.sp:V(fr);F nv=max(dot(n,v),.08f);if(m!=EYE)sp=sp+L.c*at*max(nl,0.f)*sh*f0*min(dD*.25f/max(nv,.25f),18.f);}
  irr=irr+L.c*at*df;}
 // ضوء محيط وارتداد واحد
 {F u=R(),a=6.2832f*R();V t=nor(cross(fabsf(n.y)<.9f?V(0,1,0):V(1,0,0),n)),b=cross(n,t);F s=sqrtf(u);V d=nor(t*(cosf(a)*s)+b*(sinf(a)*s)+n*sqrtf(1-u));int q;F tt=march(p+n*.014f,d,2.4f,&q,34,.003f);V c;if(tt<0)c=sky(d);else{static const V AL[17]={V(.62f,.33f,.20f),V(.8f),V(.05f,.03f,.02f),V(.03f),V(.10f,.03f,.20f),V(.75f,.38f,.05f),V(.12f,.05f,.02f),V(.85f,.75f,.5f),V(.08f,.01f,.02f),V(.6f,.3f,.05f),V(.2f,.02f,.02f),V(.8f),V(.5f,.1f,.1f),V(.01f),V(.8f,.5f,.4f),V(.2f),V(6,3,1)};c=AL[q]*(V(.34f,.25f,.19f)*ss(-3.2f,.8f,(p+d*tt).y)+V(.09f,.06f,.05f));}irr=irr+c*1.55f;}
 if(M.sh>0){F f=powf(1-max(dot(n,v),0.f),2.6f);sp=sp+M.al*irr*f*M.sh*1.5f;}
 if(prim&&(m==EYE||m==GOLD||m==WOOD||m==TEETH||m==NAIL||m==COVER)){V r=nor(rd-n*2*dot(rd,n)+(m==WOOD?V(R()-.5f,R()-.5f,R()-.5f)*.16f:m==GOLD?V(R()-.5f,R()-.5f,R()-.5f)*.12f:V(0)));V c=sky(r)*.8f;if(m==EYE){V L=nor(V(-4.4f,4.4f,6.8f));V X=nor(cross(V(0,1,0),L)),Y=cross(L,X);F x=dot(r,X)/max(dot(r,L),.01f),y=dot(r,Y)/max(dot(r,L),.01f);if(dot(r,L)>0){F w=max(fabsf(x)-.30f,fabsf(y)-.36f);F br=min(fabsf(x),fabsf(y));c=c+V(20,17,14)*ss(.05f,-.03f,w)*ss(.012f,.03f,br);}V L2=nor(V(3.4f,-1.6f,6));c=c+V(3.6f,2.6f,1.6f)*ss(.955f,.985f,dot(r,L2));F fr=.045f+.55f*powf(1-max(dot(n,v),0.f),5);sp=sp+c*fr;}
  else{int q;F tt=march(p+n*.012f,r,6,&q,60,.003f);if(tt>=0){Px z;static thread_local int dep=0;if(dep==0&&m!=WOOD){dep=1;light(p+r*tt,r,q,z,R,false);dep=0;c=z.irr*z.al+z.sp;}else{static const V R9[17]={V(.5f,.28f,.17f),V(.5f),V(.05f,.03f,.02f),V(.03f),V(.10f,.045f,.17f),V(.5f,.25f,.06f),V(.12f,.06f,.03f),V(.62f,.52f,.38f),V(.09f,.015f,.03f),V(.5f,.28f,.09f),V(.1f),V(.5f),V(.3f),V(.02f),V(.5f,.3f,.2f),V(.2f),V(7,3.4f,1.f)};c=R9[q];}}else if(m!=GOLD)c=c*.55f;F fr=M.sp+(1-M.sp)*powf(1-max(dot(n,v),0.f),5)*(m==GOLD?1.f:.65f);sp=sp+(m==GOLD?M.al*c*1.25f:c*fr);}}
 o.irr=irr;o.al=M.al;o.sp=sp;o.n=n;o.m=m;}

int main(){char ln[4096];while(fgets(ln,4096,stdin)){char out[512];int W,H,x0,y0,x1,y1,S;int k,c=0;if(sscanf(ln,"%500s %d %d %d %d %d %d %d%n",out,&W,&H,&x0,&y0,&x1,&y1,&S,&k)<8)continue;char*s=ln+k;for(c=0;c<NP;c++)P[c]=strtof(s,&s);
 BO=V(P[TW]*.12f,P[BREATH]*.018f-P[LEAN]*.05f,P[LEAN]*.42f);HM=rot(P[YAW],P[PIT],P[ROL]);HP=PV+BO*1.35f;ik();touch();hair(P[HX],P[HZ],P[WIND],P[WPH]);
 NL=0;LS[NL++]={V(-4.6f,4.4f,6.6f),1.7f,V(2.05f,1.66f,1.27f)*.98f};LS[NL++]={V(4.4f,3.0f,-4.6f),1.3f,V(1.05f,1.25f,2.2f)*.95f};LS[NL++]={V(-1.62f,TY+.42f,.98f),.10f,V(1.9f,.92f,.32f)*1.0f};if(P[GLOW]>0)LS[NL++]={V(0,TY+.62f,1.45f),.42f,V(2.7f,1.75f,.70f)*P[GLOW]};LS[NL++]={V(4.6f,.6f,6.0f),2.0f,V(9.f,8.6f,13.f)*.9f};
 V ro(0,1.15f,11.4f),ta(0,-.93f,.15f);V f=nor(ta-ro),r=nor(cross(f,V(0,1,0))),u=cross(r,f);F fl=3.62f;int w=x1-x0,h=y1-y0;vector<Px>B(w*h);
vector<Px>A(w*h);vector<short>cnt(w*h,0),ran(w*h,0);
 auto shot=[&](int x,int y,int s0,int s1){Px&a=A[y*w+x];Rng R{(unsigned)((x+x0)*7919+(y+y0)*104729+12345+s0*7717)*2654435761u|1u};for(int i=0;i<4;i++)R();for(int s=s0;s<s1;s++){F jx=((s*.754877f)-floorf(s*.754877f)),jy=((s*.569840f)-floorf(s*.569840f));F px=(2*(x+x0+jx)-W)/(F)H,py=-(2*(y+y0+jy)-H)/(F)H;V d=nor(r*px+u*py+f*fl);int m;ran[y*w+x]++;F t=march(ro+d*7.2f,d,9.0f,&m);if(t<0)continue;Px o;light(ro+d*(7.2f+t),d,m,o,R,true);o.sp=V(min(o.sp.x,7.f),min(o.sp.y,7.f),min(o.sp.z,7.f));if(bad(o.irr)||bad(o.sp)||bad(o.al)||bad(o.n)){ran[y*w+x]--;continue;}a.irr=a.irr+o.irr;a.al=a.al+o.al;a.sp=a.sp+o.sp;a.n=a.n+o.n;a.z+=t;if(!cnt[y*w+x]||s<S)a.m=m;cnt[y*w+x]++;}};
 auto done=[&](int i){Px a=A[i];F at=cnt[i];if(at>0){a.irr=a.irr/at;a.al=a.al/at;a.sp=a.sp/at;a.n=nor(a.n);a.z/=at;}a.a=ran[i]>0?at/ran[i]:1;B[i]=a;};
#pragma omp parallel for schedule(dynamic,2)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++){A[y*w+x]=Px{};A[y*w+x].z=0;shot(x,y,0,S);done(y*w+x);}
 // الحواف وحدها تأخذ عينات أكثر: مادة تغيّرت، أو سطح انثنى، أو لون انقلب
 vector<char>E(w*h,0);for(int y=0;y<h;y++)for(int x=0;x<w;x++){Px&p=B[y*w+x];bool e=p.a>0&&p.a<1;for(int k=0;k<4&&!e;k++){int X=x+(k==0)-(k==1),Y=y+(k==2)-(k==3);if(X<0||Y<0||X>=w||Y>=h)continue;Px&o=B[Y*w+X];if((o.a>0)!=(p.a>0)||(p.a>0&&o.m!=p.m))e=true;else if(p.a>0){F l1=dot(p.al,V(.33f))+dot(p.sp,V(.33f)),l2=dot(o.al,V(.33f))+dot(o.sp,V(.33f));if(p.m==SKIN&&dot(o.n,p.n)<.80f)e=true;if((p.m==EYE||p.m==PAGE||p.m==TEETH)&&fabsf(l1-l2)>.10f)e=true;}}E[y*w+x]=e;}
#pragma omp parallel for schedule(dynamic,2)
 for(int y=0;y<h;y++)for(int x=0;x<w;x++)if(E[y*w+x]){shot(x,y,S,S+5);done(y*w+x);}
 // تنعيم الضوء وحده، فتبقى تفاصيل النسيج والشعر حادة
 for(int it=0;it<4;it++){vector<Px>C=B;int st=1<<it;
#pragma omp parallel for
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){Px&p=B[y*w+x];if(p.a<=0)continue;V s(0),q(0);F ws=0,wq=0;static const F K[5]={.0625f,.25f,.375f,.25f,.0625f};F ln_=dot(p.irr,V(.33f));for(int j=-2;j<3;j++)for(int i=-2;i<3;i++){int X=x+i*st,Y=y+j*st;if(X<0||Y<0||X>=w||Y>=h)continue;Px&o=B[Y*w+X];if(o.a<=0||(o.m!=p.m))continue;F nd=max(dot(o.n,p.n),0.f);F wn=p.m==KNIT||p.m==SCARF||p.m==HAIR?powf(nd,5.f):powf(nd,40.f);F wz=expf(-fabsf(o.z-p.z)*16/st);F wl=expf(-fabsf(dot(o.irr,V(.33f))-ln_)*(it==0?1.2f:3.2f)*(1<<it)*.6f);F g=K[i+2]*K[j+2]*wn*wz;s=s+o.irr*(g*wl);ws+=g*wl;if(p.m!=EYE&&p.m!=HAIR&&it<2&&p.m!=GOLD){q=q+o.sp*g;wq+=g;}}if(ws>0)C[y*w+x].irr=s/ws;if(wq>0)C[y*w+x].sp=q/wq;}B.swap(C);}
 FILE*o=fopen(out,"wb");vector<F>D(w*h*4);for(int i=0;i<w*h;i++){V c=B[i].irr*B[i].al+B[i].sp;D[i*4]=c.x*B[i].a;D[i*4+1]=c.y*B[i].a;D[i*4+2]=c.z*B[i].a;D[i*4+3]=B[i].a;}fwrite(D.data(),4,D.size(),o);fclose(o);printf("%s\n",out);fflush(stdout);}}
