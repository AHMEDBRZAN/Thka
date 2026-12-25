/* مؤثرات فوق المشهد: دائرة باليد، لقطة تتجمد صورة، شريط أخبار، وهاتف بإشعارات. كلها رسمنا، وكلها دالة في الزمن. */
(()=>{
const RED='#e2392f',PAPER='#f6eedb';
/* خط يد: قطع ناقص يهتز قليلاً ويتجاوز بدايته، يُرسم من نقطة إلى نقطة */
const loop=(x,y,a,b,u,seed)=>{const n=72,m=Math.floor(n*CL(u)),p=[];for(let i=0;i<=m;i++){const q=i/n,g=-2.15+q*7.15,r=1+.035*S(q*9+seed)+.05*(q-.5);p.push([x+C(g)*a*r+S(q*17+seed)*2,y+S(g)*b*r+C(q*13+seed)*2])}return p};
const hand=(p,w,col)=>{if(p.length<2)return;for(const[z,k,d]of[['rgba(0,0,0,.38)',w,w*.45],[col,w,0]]){c.beginPath();p.forEach((q,i)=>c[i?'lineTo':'moveTo'](q[0]+d,q[1]+d));c.strokeStyle=z;c.lineWidth=k;c.lineCap=c.lineJoin='round';c.stroke()}};
/* أين الشيء المقصود على الشاشة الآن */
function aim(s,q,t){const o=s._o;if(o){const a=q.id&&o.actors.find(a=>a.d.id==q.id);if(a){const v=o.probe(t),m=v.act.find(m=>m.id==q.id);if(m){const top=m.top*H,h=(m.face*H-top)*2.15,fw=Math.max(m.fw*W*1.15,h*.8);return[m.sx*W,top+h*.5,fw*.72,h*.66]}}
  const p=q.prop&&(s.props||[]).find(p=>p.name==q.prop);if(p){const v=o.cam(t),z=p.scale||1,ck=p.name=='clock',h=(TALL[p.name]||130)*z*(PSM.has(p.name)?1.5:1.15),r=(ck?106*z:Math.max(70,h*.62))*v[2];return[(o.px(p,t)-v[0])*v[2]+W/2,(-(p.y||0)-(ck?90*z:h*.5)-v[1])*v[2]+H/2,r*1.05,r]}}
 return[W*(q.x??50)/100,H*(q.y??42)/100,W*(PT()?.24:.13),W*(PT()?.2:.11)]}
window.circle_=(s,t)=>{const q=s.circle;if(!q||t<q.a)return;const k=u1(),u=EO(P(t,q.a,q.a+.55)),off=1-e(t,s.dur-.35,s.dur-.05);if(off<=0)return;let[x,y,a,b]=aim(s,q,t);a=CL(a,80*k,W*.46);b=CL(b,70*k,H*(PT()?.3:.37));x=CL(x,a*.6,W-a*.6);y=CL(y,H*.14+b*.6,H*(PT()?.70:.86)-b*.8);
 c.save();c.setTransform(1,0,0,1,0,0);RAW=true;c.globalAlpha=off;const j=Math.floor(t*6)%3;hand(loop(x,y,a,b,u,s.i+j*.35),11*k,RED);
 if(q.text){const g=e(t,q.a+.45,q.a+.8),z=(PT()?62:48)*k,up=y-b-150*k>H*(PT()?.2:.13),dir=x>W/2?-1:1,side=!PT()&&!up,X=side?x+dir*(a+230*k):CL(x+dir*a*.5,W*.27,W*.73),Y=side?y-60*k:up?y-b-105*k:y+b+105*k,sy=up?1:-1;if(g>0){c.globalAlpha=off*g;const e0=side?[X,Y+z*.75]:[X,Y+sy*z*.72],e1=side?[x+dir*(a+14*k),y+b*.3]:[x+dir*a*.28,y-sy*b*1.06],m=[(e0[0]+e1[0])/2+dir*34*k,(e0[1]+e1[1])/2],pp=[];for(let i=0;i<=14*g;i++){const v=i/14;pp.push([lerp(lerp(e0[0],m[0],v),lerp(m[0],e1[0],v),v),lerp(lerp(e0[1],m[1],v),lerp(m[1],e1[1],v),v)])}hand(pp,8*k,RED);if(g>.96){const w=Math.atan2(e1[1]-m[1],e1[0]-m[0]);for(const d of[-1,1])hand([e1,[e1[0]-C(w+d*.55)*34*k,e1[1]-S(w+d*.55)*34*k]],8*k,RED)}
   at(X,Y,-.03,lerp(.8,1,BACK(g)),()=>{c.font=font(z);const w=Math.min(W*.66,c.measureText(q.text).width);box(-w/2-26*k,-z*.76,w+52*k,z*1.5,PAPER,12*k,'#2a1c14',4*k);txt(q.text,0,2*k,z,'#2a1c14',{max:W*.62})})}}
 RAW=false;c.restore()};
/* لحظة تتجمد: وميض آلة تصوير، ثم تصير اللقطة صورة ملصقة بشريطين */
let SNAP=null,SI=-1;
window.freeze_=(s,t,body)=>{const q=s.freeze;if(!q||t<q.a)return false;if(SI!=s.i||INNER){body(q.a);SNAP=SNAP||mk(W,H);const g=SNAP.getContext('2d');g.globalCompositeOperation='copy';g.drawImage(c.canvas,0,0);SI=s.i}
 const k=u1(),v=PT(),u=EO(P(t,q.a+.06,q.a+.6)),d=P(t,q.a,s.dur),sc=lerp(1,v?.70:.60,u)*(1+.045*d),b=26*k*u,low=(q.text?118:26)*k*u;c.save();c.setTransform(1,0,0,1,0,0);RAW=true;
 c.imageSmoothingQuality='high';const L=TINY.getContext('2d');L.globalCompositeOperation='copy';L.imageSmoothingQuality='high';L.drawImage(SNAP,0,0,TINY.width,TINY.height);const tw=TINY.width,th=TINY.height;L.globalCompositeOperation='source-over';for(const r of[1,2,4,7]){L.globalAlpha=.5;for(const[a,b]of[[r,0],[-r,0],[0,r],[0,-r]])L.drawImage(TINY,a,b,tw,th)}L.globalAlpha=1;L.globalCompositeOperation='source-over';c.drawImage(TINY,-W*.05,-H*.05,W*1.1,H*1.1);c.fillStyle='rgba(22,12,38,.70)';c.fillRect(0,0,W,H);
 /* في الطولي تُقص الصورة إلى مربع مائل للطول، فتبقى الترجمة تحتها */
 const ih=lerp(H,v?H*.65:H*.86,u),iy=lerp(0,v?H*.13:H*.07,u);
 at(W/2,lerp(H/2,H*(v?.42:.43),u),lerp(0,(s.i%2?1:-1)*.045,u)+.012*d,sc,()=>{const w=W,h=ih;c.globalAlpha=.45*u;box(-w/2-b+16*k,-h/2-b+24*k,w+2*b,h+b+low,'#000');c.globalAlpha=1;if(u>0)box(-w/2-b,-h/2-b,w+2*b,h+b+low,PAPER,4*k);c.drawImage(SNAP,0,iy,W,ih,-w/2,-h/2,w,h);
  if(q.text&&u>.5){c.globalAlpha=e(t,q.a+.45,q.a+.8);txt(q.text,0,h/2+low*.5,(v?84:72)*k,'#2a1c14',{max:w*.9});c.globalAlpha=1}
  for(const g of[-1,1]){const z=BACK(CL(P(t,q.a+.5+(g>0?.1:0),q.a+.75+(g>0?.1:0))));if(z>0)at(g*w*.44,-h/2-b,g*.62,1,()=>{c.globalAlpha=.86;box(-120*k*z,-30*k,240*k*z,60*k,'#e9d79c');c.globalAlpha=.25;for(let i=0;i<5;i++)box((-100+i*46)*k*z,-30*k,3*k,60*k,'#fff');c.globalAlpha=1})}});
 const f=1-P(t,q.a,q.a+.3);if(f>0){c.fillStyle=`rgba(255,252,240,${f*f})`;c.fillRect(0,0,W,H)}RAW=false;c.restore();return true};
/* شريط الأخبار: يتحرك من اليسار إلى اليمين كما تُقرأ العربية */
window.ticker_=(s,t)=>{const q=s.ticker;if(!q)return;const k=u1(),v=PT(),u=EO(P(t,.1,.6))*(1-e(t,s.dur-.3,s.dur)),h=(v?96:78)*k,y=v?H*.158:H-h*1.28,z=h*.5;if(u<=0)return;c.save();c.setTransform(1,0,0,1,0,0);RAW=true;c.translate((1-u)*W,0);box(0,y,W,h,'rgba(12,16,34,.93)');box(0,y-5*k,W,6*k,RED);c.font=font(z);const tag=q.tag||'خبر',tw=c.measureText(tag).width+56*k,part=q.text+'     ●     ',w=(c.font=font(z,0),c.measureText(part).width),A9=AUD.on;
 AUD.on=false;c.save();c.beginPath();c.rect(0,y,W-tw,h);c.clip();const x0=(t*(v?150:190)*k)%w;for(let x=W-tw-24*k+x0;x>-w;x-=w)txt(part,x,y+h*.52,z,'#f4f0e6',{al:'right',b:0});c.restore();AUD.on=A9;
 box(W-tw,y,tw,h,RED);const p=.55+.45*S(t*5);el(W-tw+20*k,y+h*.5,6*k,6*k,`rgba(255,255,255,${p})`);txt(tag,W-tw/2+8*k,y+h*.52,z,'#fff',{max:tw-40*k});RAW=false;c.restore()};
/* هاتف قريب تنزل عليه الإشعارات واحداً فوق الآخر، الجديد في الأعلى */
const HUE=['#3fa7d6','#e07a4f','#58a86b','#a06cd5','#d9a441'];
DRAWN.phone=(s,t,T)=>{const k=u1(),v=PT(),I=s.items||[],n=I.length,cu=I.map((q,i)=>s.cues?.[i]??.4+i*.9);c.setTransform(1,0,0,1,0,0);RAW=true;const g=c.createLinearGradient(0,0,W,H);g.addColorStop(0,'#2b1b52');g.addColorStop(1,'#0f0a24');c.fillStyle=g;c.fillRect(0,0,W,H);for(let i=0;i<16;i++){const r=(50+R(i)*120)*k;c.globalAlpha=.12+.1*S(T*.7+i);el(R(i+3)*W+S(T*.3+i)*30*k,R(i+8)*H+C(T*.25+i)*30*k,r,r,i%3?'#7a5bd0':'#ffcf57')}c.globalAlpha=1;
 const w=(v?800:1120)*k,h=(v?1010:800)*k,z=lerp(1,1.045,ES(P(t,0,s.dur))),hit=cu.reduce((m,a)=>m+(t>a&&t<a+.35?S((t-a)*70)*(1-(t-a)/.35):0),0),y=H*(v?.43:.44);
 at(W/2+hit*6*k,y,S(T*.8)*.008+hit*.004,z,()=>{c.globalAlpha=.45;box(-w/2+22*k,-h/2+34*k,w,h,'#000',86*k);c.globalAlpha=1;box(-w/2,-h/2,w,h,'#15131c',86*k,'#4a4658',7*k);const m=20*k;c.save();c.beginPath();c.roundRect(-w/2+m,-h/2+m,w-2*m,h-2*m,68*k);c.clip();const q=c.createLinearGradient(0,-h/2,0,h/2);q.addColorStop(0,'#3a2a78');q.addColorStop(.55,'#8a4b86');q.addColorStop(1,'#e08a5a');c.fillStyle=q;c.fillRect(-w/2,-h/2,w,h);glow(w*.2,h*.36,w*.7,'#ffd9a0',.45);
  box(-70*k,-h/2+44*k,140*k,30*k,'#0c0a12',15*k);const big=(v?150:110)*k,ty=-h/2+(v?170:142)*k;if(s.text)txt(s.text,0,ty,s.text.length>7?big*.55:big,'#fff',{max:w*.8,b:0});
  const cw=w-100*k,ch=(v?186:128)*k,gap=18*k,Y0=ty+(v?116:80)*k;for(let i=0;i<n;i++){const u=EO(P(t,cu[i],cu[i]+.42));if(u<=0)continue;let p=0;for(let j=i+1;j<n;j++)p+=EO(P(t,cu[j],cu[j]+.42));const yy=Y0+p*(ch+gap)-(1-u)*170*k,it=I[i];if(yy>h/2)continue;c.save();c.globalAlpha=u*(p>2.6?CL(3.6-p):1);at(0,yy+ch/2,0,lerp(.94,1,u),()=>{box(-cw/2,-ch/2,cw,ch,'rgba(250,247,255,.94)',38*k);const a=ch*.52,ix=cw/2-a/2-26*k;box(ix-a/2,-a/2,a,a,HUE[i%5],a*.27);txt([...(it.sub||it.text)][0],ix,a*.04,a*.6,'#fff');const X=ix-a/2-24*k,tw=X+cw/2-28*k;if(it.sub)txt(it.sub,X,-ch*.24,ch*.21,'#6b6480',{al:'right',max:tw*.7});txt('الآن',-cw/2+30*k,-ch*.24,Math.max(ch*.17,28*k),'#6b6480',{al:'left',b:0});
    const zz=ch*(v?.245:.3),ls=wrap(it.text,zz,tw),f=ls.length>2?2/ls.length:1;ls.forEach((l,j)=>txt(l,X,ch*(it.sub?.16:.02)+(j-(ls.length-1)/2)*zz*f*1.18,zz*f,'#1d1730',{al:'right',max:tw}))});c.restore()}
  c.restore();box(-90*k,h/2-46*k,180*k,9*k,'rgba(255,255,255,.75)',5*k)});RAW=false};
})();
