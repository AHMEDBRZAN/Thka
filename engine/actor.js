/* الممثلون: إنسان بمفاصل ووجه يدور ككرة، وحيوان بأربع قوائم. مبني على محرّك «سليم» الخاص بالقناة. */
const SKINS={light:'#f8cda6',medium:'#f3b98f',tan:'#d99a6c',brown:'#a86a45',dark:'#7a4a34'};
const LOOK0={skin:'medium',hair:'#4a2b45',hairStyle:'spiky',outfit:'shirt',top:'#5fa3c4',pants:'#3f5f8a',shoe:'#a8433f',hat:'none',hatColor:'#fff4dc',beard:'none',glasses:false,scale:1};
const LONG=new Set(['thobe','robe','abaya','dress']);
function human(p,t,L,o={}){
 const SK=SKINS[L.skin]||L.skin,SK2=mixc(SK,'#a8402f',.32),HR=L.hair,TP=L.top,TP2=shade(TP,-.25),TPL=shade(TP,.55),long=LONG.has(L.outfit),PN=long?shade(TP,-.06):L.pants,PN2=shade(PN,-.25),big=FILM.style=='anime'?1.22:1;
 const {x,hip,lean=0,turn=1,feet,hands}=p,dir=p.dir??(Math.sign(turn)||1),hx=x,hy=-hip+(p.gy||0);
 const up=(d,s=0)=>[hx+S(lean)*d+C(lean)*s,hy-C(lean)*d+S(lean)*s];
 const nk=up(178),SO=lerp(50,40,Math.abs(turn)),A=[up(146,-SO*dir),up(146,SO*dir)];
 const cuff=L.outfit=='suit'?'#f6f1e6':L.outfit=='space'?'#ff8a4c':TPL;
 const arm=i=>{const h=hands[i],a=A[i],[j,b]=ik(a,h,96,92,(p.bend?.[i]??1)*dir),g=Math.atan2(b[1]-j[1],b[0]-j[0]);limb(a,j,[lerp(j[0],b[0],.86),lerp(j[1],b[1],.86)],long?52:44,TP,TP2);
  if(p.held&&p.held.i==i&&p.held.back)p.held.fn(b[0],b[1],dir);
  at(b[0],b[1],g,1,()=>{el(-10,0,13,24,cuff,INK,6);const hc=L.outfit=='space'?'#dfe6ee':SK;if(p.fist?.[i]){el(10,0,25,23,hc,INK,6);c.beginPath();for(const y of[-9,0,9]){c.moveTo(20,y);c.lineTo(31,y)}fs(null,SK2,4)}else{el(10,0,24,20,hc,INK,6);for(let q=-1;q<2;q++){c.beginPath();c.moveTo(18,q*9);c.lineTo(38-Math.abs(q)*4,q*11);fs(null,INK,20);if(FILM.style!='silhouette'){c.strokeStyle=FILM.style=='chalk'?'#20413a':hc;c.lineWidth=11;c.stroke()}}el(8,0,17,14,hc)}});
  if(p.held&&p.held.i==i&&!p.held.back)p.held.fn(b[0],b[1],dir)};
 const leg=i=>{const f=feet[i],a=[hx+(i?12:-12)*dir,hy+4],an=[f[0]-8*dir,f[1]-22],[j,b]=ik(a,an,118,114,-(p.kd??dir));limb(a,j,b,56,i?PN:PN2,PN2);at(f[0],f[1],(f[2]||0)*dir,1,()=>{const fd=p.fd??dir;c.scale((fd<0?-1:1)*Math.max(.5,Math.abs(fd)),1);cv([[-32,-4],[-30,-36],[4,-40],[40,-26],[54,-6],[48,2],[-20,2]],L.shoe,INK,6);if(!long)el(8,-26,30,9,shade(L.shoe,.55))})};
 if(!o.noShadow&&hip>60){c.save();c.globalAlpha*=.32*CL(1+(p.gy||0)/300,.25,1);el(x,4,105,13,RAW?'#0b0714':'#0b0714');c.restore()}
 if(L.outfit=='cape'||L.cape){const cp=L.cape||'#b8373f',w=S(t*3)*14+(p.v||0)*-.05;const n=up(168);cv([[n[0]-46,n[1]],[n[0]+46,n[1]],[hx+70-dir*30+w*.4,hy+20],[hx-dir*90+w+50,hy+170],[hx-dir*110+w-40,hy+180],[hx-70-dir*20,hy+30]],cp,INK,9)}
 leg(0);arm(0);leg(1);
 // الجذع
 c.save();c.translate(hx,hy);c.rotate(lean);const br=S(t*2.1)*2,T=[[-52,14],[-60,-50],[-66,-120-br],[-52,-168-br],[0,-182-br],[52,-168-br],[66,-120-br],[60,-50],[54,14],[0,24]];
 cv(T,TP,INK,12);c.save();cv(T,TP);c.clip();
 if(L.outfit=='shirt'&&L.stripes!==false){c.strokeStyle=tone(TPL);c.globalAlpha*=.4;c.lineWidth=5;for(let i=-3;i<4;i++){c.beginPath();c.moveTo(i*22+turn*6,-190);c.quadraticCurveTo(i*25+turn*16,-80,i*22+turn*6,40);c.stroke()}}
 c.restore();c.save();cv(T,TP);c.clip();c.globalAlpha*=.4;el(-42*(turn>=0?1:-1),-60,34,150,TP2);c.restore();
 const bx=turn*18;
 if(L.outfit=='suit'||L.outfit=='labcoat'){pl([[bx-26,-180],[bx,-70],[bx+26,-180]],L.outfit=='suit'?'#f6f1e6':'#8fc3cf',INK,5);if(L.outfit=='suit')pl([[bx-7,-172],[bx+7,-172],[bx+9,-96],[bx,-80],[bx-9,-96]],L.tie||'#c0392b',INK,4);pl([[bx-34,-182],[bx-8,-100],[bx-44,-120]],TPL,INK,5);pl([[bx+34,-182],[bx+8,-100],[bx+44,-120]],TPL,INK,5)}
 else if(L.outfit=='space'){box(bx-34,-128,68,54,'#c7d3df',8,INK,5);el(bx-16,-101,8,8,'#ff6b57');el(bx+6,-101,8,8,'#3fc1b8');box(bx+16,-112,10,22,'#ffcf57',2)}
 else if(L.outfit=='armor'){for(let i=0;i<4;i++){c.beginPath();c.moveTo(-60,-130+i*36);c.quadraticCurveTo(bx,-108+i*36,60,-130+i*36);fs(null,shade(TP,-.4),5)}el(bx,-140,15,15,'#ffcf57',INK,5)}
 else if(!long){for(let i=0;i<3;i++)el(turn*22,-132+i*48,5,5,TPL,INK,3);pl([[bx-34,-176],[bx+2,-140],[bx+34,-176],[bx-4,-186]],TPL,INK,5)}
 else{c.beginPath();c.moveTo(bx,-176);c.lineTo(bx+turn*4,-90);fs(null,TP2,5);if(L.outfit=='robe'){pl([[bx-40,-182],[bx-10,-60],[bx+6,16],[bx+26,16],[bx+14,-60],[bx+42,-182]],TPL,INK,5);box(-58,-34,116,24,L.belt||'#ffcf57',6,INK,5)}}
 c.restore();
 if(long&&!p.sit){const f0=Math.min(feet[0][0],feet[1][0]),f1=Math.max(feet[0][0],feet[1][0]),sw=S(t*2.2)*3,hem=(p.gy||0)-26,b=L.outfit=='dress'?26:10;const Q=[[hx-54,hy-8],[hx+54,hy-8],[lerp(hx+62,f1+34,.5),hy*.5],[f1+34+b+sw,hem],[(f0+f1)/2,hem+10],[f0-34-b+sw,hem],[lerp(hx-62,f0-34,.5),hy*.5]];cv(Q,TP,null);pl([[hx-52,hy-6],[f0-30-b+sw,hem],[(f0+f1)/2,hem+9],[f1+30+b+sw,hem],[hx+52,hy-6]],TP,null);ln([[hx-52,hy-10],[f0-30-b+sw,hem]],INK,9);ln([[hx+52,hy-10],[f1+30+b+sw,hem]],INK,9);cv([[f0-30-b+sw,hem],[(f0+f1)/2,hem+14],[f1+30+b+sw,hem]],null,INK,9,false);c.save();c.globalAlpha*=.6;ln([[hx-10,hy+10],[f0+4,hem-6]],TP2,6);ln([[hx+18,hy+10],[f1-2,hem-6]],TP2,6);c.restore()}
 // الرأس
 const hd=[nk[0]+S(lean*.6+(p.tilt||0))*84,nk[1]-C(lean*.6+(p.tilt||0))*84];p._hd=hd;
 limb(nk,[lerp(nk[0],hd[0],.3),lerp(nk[1],hd[1],.3)],[lerp(nk[0],hd[0],.45),lerp(nk[1],hd[1],.45)],38,SK2,SK2);
 at(hd[0],hd[1]+7*CL((p.tv||0)/3),lean*.75+(p.tilt||0),1.04,()=>{
  const T=CL(turn,-1,1),ey=p.eye||{},bl=(t+(o.bo||0))%3.7;let op=ey.open??1;if(bl<.14&&op>.3)op*=Math.abs(bl-.07)/.07;
  const sw=S(t*2.3)*3+(p.hair||0),Y=T*.56,sx=(f,r=88)=>r*S(f+Y),sc=f=>Math.max(0,C(f+Y)),B=-T,cover=['hijab','ghutra','helmet'].includes(L.hat),bald=L.hairStyle=='bald';
  const ear=(q,front)=>{const f=q*PI/2,X=sx(f,86),w=Math.abs(C(f+Y));el(X,12,10+9*w,23,SK,INK,7);if(front)el(X+q*-2,12,3+5*w,12,SK2)};
  const HC=L.hatColor,HC2=shade(HC,-.18);
  if(L.hat=='hijab')cv([[-112+B*8,-20],[-104+B*8,-104],[-40,-138],[40,-138],[104+B*8,-104],[112+B*8,-20],[104,70],[70,132],[-70,132],[-104,70]],HC,INK,10);
  else if(L.hat=='ghutra')cv([[-108+B*10,-20],[-100+B*8,-100],[-40,-130],[40,-130],[100+B*8,-100],[108+B*10,-20],[128+B*14,96],[98+B*18,168],[-98+B*18,168],[-128+B*14,96]],HC,INK,10);
  else if(!bald||L.hat!='none'){if(L.hairStyle=='long')cv([[-94+B*15,-20],[-104+B*13,-88],[-44+B*8,-132],[36+B*8,-132],[104+B*13,-88],[94+B*15,-20],[108+B*22+sw,70],[86+B*26+sw,150],[-86+B*26+sw,150],[-108+B*22+sw,70]],HR,INK,10);else if(L.hairStyle=='bun'){el(B*70,-112,44,40,HR,INK,9);cv([[-90+B*15,-20],[-98+B*13,-88],[-44+B*8,-128],[36+B*8,-128],[98+B*13,-88],[90+B*15,-20],[66+B*20,24],[-66+B*20,24]],HR,INK,10)}else if(L.hairStyle=='curly')for(let i=0;i<11;i++){const a=PI*(1.02-i*.104)+B*.25;el(C(a)*92+B*8,-30-S(a)*84,36,34,HR,INK,9)}else if(!bald)cv([[-90+B*15,-20],[-100+B*13,-88],[-44+B*8,-130],[36+B*8,-130],[100+B*13,-88],[90+B*15,-20],[66+B*20,34],[-66+B*20,34]],HR,INK,10)}
  if(!cover)for(const q of[-1,1])if(C(q*PI/2+Y)<=.02)ear(q,false);
  const F=[[-78+T*7,-34],[-82+T*7,18],[-64+T*11,64],[-24+T*17,94],[24+T*17,94],[64+T*11,64],[82+T*7,18],[78+T*7,-34],[40+T*6,-84],[-40+T*6,-84]];
  if(L.beard=='long')cv([[-66+T*9,20],[-62+T*14,96],[-24+T*22,150+sw*.6],[24+T*22,150+sw*.6],[62+T*14,96],[66+T*9,20]],L.beardColor||HR,INK,9);
  cv(F,SK,INK,11);c.save();cv(F,SK);c.clip();c.save();c.globalAlpha*=.5;el(-66*(T>=0?1:-1)+T*4,46,40,90,SK2);c.globalAlpha*=.7;for(const q of[-1,1])el(sx(q*.5),46,17*sc(q*.5),10,'#ef6f63');c.restore();
  if(L.beard=='short'||L.beard=='long')cv([[-96,8],[-72+T*9,34],[-40+sx(0,40),44],[sx(0,60),46],[40+sx(0,40),44],[72+T*9,34],[96,8],[96,120],[-96,120]],L.beardColor||HR);
  const sd=Math.abs(T);if(sd>.12&&!cover&&!bald){const q=T>0?-1:1,x0=q*104,x1=lerp(q*92,sx(q*PI/2)+q*12,ES(CL((sd-.12)/.6)));cv([[x0,-110],[x1,-96],[x1-q*8,-20],[x1+q*6,16],[x1+q*18,44],[x0,60]],HR,INK,7)}c.restore();cv(F,null,INK,11);
  if(!cover)for(const q of[-1,1])if(C(q*PI/2+Y)>.02)ear(q,true);
  const wk=p.look||[T*.5,0],lx=wk[0]-T*.35,sil=FILM.style=='silhouette';if(sil&&op>.14){RAW=true;for(const q of[-1,1]){const f=q*.42;el(sx(f,86)+lx*6,2,9*Math.max(.34,sc(f)),14*Math.min(op,1.3),'#fff3cf')}RAW=false}
  if(!sil)for(const q of[-1,1]){const f=q*.42,X=sx(f,86),fw=Math.max(.34,sc(f)/.913)*big,ho=29*big*Math.min(op,1.35);
   c.save();c.beginPath();c.ellipse(X,2,22*fw,Math.max(ho,2.5),0,0,7);c.fillStyle=FILM.style=='chalk'?'#20413a':'#fffdf5';c.fill();if(op>.14){c.clip();const ps=(ey.pupil??1)*big,px=X+CL(lx*13,-11,11)*fw,ir=L.eyes||'#3a2331';if(big>1){el(px,2+wk[1]*12,15*fw,20*ps,ir);el(px,8+wk[1]*12,10*fw,10*ps,shade(ir,.35))}el(px,2+wk[1]*12,(big>1?8:12)*fw*ps,(big>1?12:15)*ps,FILM.style=='chalk'?'#f4efdf':big>1?'#1b1020':ir);RAW=true;el(px+4*fw,-4+wk[1]*12,(big>1?6:4.5)*ps*fw,(big>1?7:5)*ps,'#fff');RAW=false}c.restore();
   c.beginPath();if(op<.14){c.moveTo(X-20*fw,4);c.quadraticCurveTo(X,14,X+20*fw,4)}else c.ellipse(X,2,22*fw,Math.max(ho,2.5),0,0,7);fs(null,INK,6);
   if(L.lashes&&op>.14){c.beginPath();c.moveTo(X+q*18*fw,-ho*.55);c.lineTo(X+q*32*fw,-ho*.8);fs(null,INK,6)}
   if(ey.tear>0){const u=(t*.9+(q+1)*.3)%1;c.save();c.globalAlpha*=ey.tear*(1-u*.6);el(X,ho+4+u*44,6,9,'#8fd3f5',INK,3);c.restore()}}
  if(L.glasses&&!sil){for(const q of[-1,1]){const X=sx(q*.42,90),fw=Math.max(.34,sc(q*.42)/.913);el(X,3,33*fw,34,'rgba(255,255,255,.12)',INK,7)}ln([[sx(-.12,92),0],[sx(.12,92),0]],INK,7)}
  {const nx=sx(0,92),k=T;cv([[nx-k*9-4,14],[nx+k*7,24],[nx+k*12+(1-Math.abs(k))*3,33],[nx+k*2,40],[nx-k*8-5,37]],SK);c.beginPath();c.moveTo(nx-k*5,16);c.quadraticCurveTo(nx+k*15+3*(1-Math.abs(k)),31,nx-k*3-4*(1-Math.abs(k)),38);fs(null,big>1?SK2:SK2,big>1?5:7)}
  const m=p.mouth||{},ms=sc(0)*.25+.75,mw=(m.w??16)*ms,mo=m.open||0,mx=sx(0,74),my=62;
  if(L.beard=='mustache'||L.beard=='short'||L.beard=='long')cv([[mx-34*ms,my-6],[mx-14,my-20],[mx,my-15],[mx+14,my-20],[mx+34*ms,my-6],[mx+12,my-7],[mx,my-9],[mx-12,my-7]],L.beardColor||HR,INK,4);
  if(mo>.05){el(mx,my+2,mw*.8,Math.max(3,mo*20),'#5b1e33',INK,6);if(mo>.3)el(mx,my+mo*10,mw*.45,mo*7,'#e2697a')}else{c.beginPath();c.moveTo(mx-mw,my-(m.c||0)*6);c.quadraticCurveTo(mx,my+(m.c||0)*10,mx+mw,my-(m.c||0)*6);fs(null,INK,7)}
  const top=[[-88+B*10,-36],[-98+B*10,-86],[-44+B*6,-126],[34+B*6,-127],[98+B*10,-86],[88+B*10,-36]];
  if(!cover&&!bald){const lk=[],n=L.hairStyle=='short'?4:6,dp=L.hairStyle=='short'?-62:-46;for(let i=0;i<=n;i++){const f=CL(lerp(1.1,-1.1,i/n),-1.25-Y,1.25-Y);lk.push([CL(sx(f,94),-90+B*4,90+B*4),-74]);if(i<n){const g=CL(lerp(1.1,-1.1,(i+.5)/n),-1.2-Y,1.2-Y);lk.push([CL(sx(g,94),-90+B*4,90+B*4),dp+sw*(i%2?.7:1)+(i%3)*4])}}cv([...top,...lk],HR,INK,8)}
  if(!sil)for(const q of[-1,1]){const f=q*.42,fw=Math.max(.34,sc(f)/.913),by=-37*(big>1?1.1:1)-(ey.brow||0)*12,ba=(ey.ang||0)*q,X=sx(q*.44,90);c.beginPath();c.moveTo(X-21*fw,by+ba*11);c.quadraticCurveTo(X,by-7,X+21*fw,by-ba*11);fs(null,bald||L.hat=='ghutra'?'#33182f':shade(HR,-.35),big>1?7:10)}
  const cx=B*13;
  if(L.hairStyle=='spiky'&&L.hat=='none')cv([[-22+cx,-118],[-36+cx+B*6,-150+sw],[-8+cx+B*5,-147+sw],[6+cx+B*8,-165+sw*1.4],[20+cx+B*5,-143+sw],[46+cx+B*6,-151+sw],[34+cx,-116]],HR,INK,8);
  if(!cover&&!bald&&L.hat=='none'){c.save();c.globalAlpha*=.35;cv([[-62+B*6,-90],[-20+B*6,-110],[36+B*6,-108],[10+B*6,-98],[-40+B*6,-82]],shade(HR,.4));c.restore()}
  const h=L.hat;
  if(h=='hijab'||h=='ghutra'){const O=h=='hijab'?[[-108+B*6,-20],[-100+B*6,-102],[-38,-134],[38,-134],[100+B*6,-102],[108+B*6,-20],[96,76],[50,122],[-50,122],[-96,76]]:[[-104+B*6,-20],[-98+B*6,-98],[-38,-128],[38,-128],[98+B*6,-98],[104+B*6,-20]];
   if(h=='hijab'){c.beginPath();const n=O.length;c.moveTo(...mid(O[n-1],O[0]));O.forEach((q,i)=>c.quadraticCurveTo(...q,...mid(q,O[(i+1)%n])));c.closePath();c.ellipse(T*30,12,Math.max(54,70-Math.abs(T)*8),84,0,0,7,true);if(RAW||!['silhouette','chalk'].includes(FILM.style)){c.fillStyle=HC;c.fill('evenodd')}el(T*30,12,Math.max(54,70-Math.abs(T)*8),84,null,INK,7);cv(O,null,INK,9);cv([[-60,108],[0,134],[60,108]],null,HC2,7,false)}
   else{cv([...O.slice(0,6),[84+T*16,-52],[T*20,-70],[-84+T*16,-52]],HC,INK,8);for(const q of[-1,1])if(q*T<.75)cv([[q*86+T*6,-50],[q*112+B*8,-10],[q*122+B*12,90],[q*100+B*10,150],[q*84+B*4,90],[q*84,0]],HC,INK,8);cv([[-98+T*2,-66],[T*14,-96],[98+T*2,-66]],null,'#1a1218',15,false);cv([[-94+T*2,-84],[T*14,-112],[94+T*2,-84]],null,'#1a1218',11,false)}}
  else if(h=='turban'){cv([[-98,-46],[-118,-88],[-72,-150],[0,-172],[72,-150],[118,-88],[98,-46],[T*16,-64]],HC,INK,9);for(let i=0;i<3;i++)cv([[-104+i*8,-70-i*24],[T*16,-96-i*22],[106-i*10,-84-i*20]],null,HC2,6,false);el(T*40,-104,13,16,'#ff6b57',INK,5)}
  else if(h=='tarboosh'){pl([[-62,-86],[-48,-166],[48,-166],[62,-86]],'#b5313a',INK,8);ln([[0,-166],[44*(T||1),-160],[58*(T||1),-110+sw]],'#1a1218',6)}
  else if(h=='cap'){cv([[-96,-60],[-90,-118],[-30,-142],[36,-142],[92,-118],[98,-60]],HC,INK,9);cv([[T*30-60,-66],[T*60,-80],[T*30+T*90+(1-Math.abs(T))*60,-58],[T*60,-54]],HC2,INK,8)}
  else if(h=='crown'){pl([[-70,-92],[-82,-160],[-40,-124],[0,-176],[40,-124],[82,-160],[70,-92]],'#ffcf57',INK,8);el(0,-112,10,12,'#ff6b57',INK,4)}
  else if(h=='helmet'){c.save();c.globalAlpha*=.28;el(0,-6,132,138,'#bfe9ff');c.restore();el(0,-6,132,138,null,INK,9);el(0,-6,126,132,null,'#eaf6ff',5);c.save();c.globalAlpha*=.7;cv([[-88,-60],[-60,-100],[-20,-118]],null,'#ffffff',9,false);c.restore()}
  else if(h=='warrior'){cv([[-98,-30],[-100,-104],[-36,-146],[36,-146],[100,-104],[98,-30],[70,-58],[-70,-58]],'#9aa7b5',INK,9);pl([[T*20-8,-60],[T*20+8,-60],[T*24+4,16],[T*24-4,16]],'#9aa7b5',INK,5);cv([[-10,-142],[-6-B*8,-196],[B*70+sw*3,-190],[B*88+sw*4,-120],[B*30,-138]],'#c0392b',INK,7)}});
 arm(1)}
/* المشي: القدم المرتكزة ثابتة على الأرض لأن الطور يُحسب من المسافة */
const DLEN=270;
const stand=(x,d=1,sp=26)=>[[x-sp*d,0,0],[x+sp*d,0,0]];
function gait(x,x0,v,d,run){const D=DLEN*(1+run*.55),ph=((x-x0)*d/D%1+1)%1,w=ES(CL(Math.abs(v)/110)),f=[],fl=lerp(.5,.36,run);for(let i=0;i<2;i++){const q=(ph+i*.5)%1,A=D*fl/2;let ox,oy=0,r=0;if(q<fl){ox=lerp(A,-A,q/fl);r=q>fl*.76?-(q-fl*.76)*2.6:0}else{const u=(q-fl)/(1-fl);ox=lerp(-A,A,ES(u));oy=-lerp(46,96,run)*S(u*PI);r=lerp(-.42,.28,u)*S(u*PI)*(1+run)}const st=i?22:-22;f.push([x+d*lerp(st,ox,w),oy*w,r*w])}
 return{feet:f,bob:Math.abs(S(ph*2*PI))*lerp(9,26,run)*w,sw:C(ph*2*PI)*w,w}}
/* سلوك: يجمع الحركات المكتوبة في السيناريو على خط زمن الممثل */
const EMO={neutral:{},happy:{eye:{open:.95,brow:.5},mouth:{w:22,c:1.4}},sad:{eye:{open:.78,brow:.1,ang:-.8},mouth:{w:13,c:-1},tilt:.12},cry:{eye:{open:.5,brow:.1,ang:-1,tear:1},mouth:{w:15,c:-1.2,open:.12},tilt:.16},angry:{eye:{open:.8,brow:-.4,ang:-1.1*-1},mouth:{w:14,c:-.9}},scared:{eye:{open:1.34,pupil:.52,brow:1.4,ang:-.6},mouth:{w:13,open:.55}},surprised:{eye:{open:1.36,pupil:.7,brow:1.6},mouth:{w:11,open:.75}},curious:{eye:{open:1.12,brow:.8},mouth:{w:10,c:.3},tilt:.1},tired:{eye:{open:.45,brow:-.2,ang:-.3},mouth:{w:12,c:-.4},tilt:.08},determined:{eye:{open:.86,brow:-.2,ang:.6},mouth:{w:15,c:.1}}};
const mixo=(a,b,u)=>{const r={...a};for(const k in b)r[k]=typeof b[k]=='number'?lerp(a[k]??(k=='open'&&a===r?1:k=='pupil'?1:0),b[k],u):b[k];return r};
class Actor{
 constructor(d,look,X,dur){this.d=d;this.L={...LOOK0,...look};this.s=this.L.scale||1;this.kind=look.kind||'human';const s=this.s;let x=X(d.x??50)/s,t0=0;this.xk=[[0,x]];let dir=d.dir=='left'?-1:1;this.dk=[[0,dir]];this.runs=[];this.acts=[];
  const face=(t,q)=>{if(q!=dir){this.dk.push([Math.max(this.dk.at(-1)[0]+.001,t-.12),dir],[Math.max(this.dk.at(-1)[0]+.002,t+.22),q]);dir=q}};
  for(const a of (d.actions||[]).slice().sort((p,q)=>p.a-q.a)){let to=a.to;
   if(a.do=='enter'){const L=a.from!='right';x=X(L?-22:122)/s;this.xk=[[0,x]];dir=L?1:-1;this.dk=[[0,dir]];to=a.to??(d.x??(L?35:65))}
   if(a.do=='exit')to=a.side=='left'?-30:130;
   if(['walk','run','enter','exit','flee'].includes(a.do)&&to!=null){const T=X(to)/s,a0=Math.max(a.a,this.xk.at(-1)[0]+.01),need=Math.abs(T-x)/(a.do=='run'||a.do=='flee'?820:400),b=Math.max(a.b??0,a0+Math.min(need,Math.max(.6,dur-a0)));face(a0,T>=x?1:-1);this.xk.push([a0,x],[b,T]);const sp=Math.abs(T-x)/(b-a0);if(sp>520||a.do=='run'||a.do=='flee')this.runs.push([a0,b]);x=T}
   else if(a.do=='dodge'){const a0=Math.max(a.a,this.xk.at(-1)[0]+.01),T=x-dir*165;this.xk.push([a0,x],[a0+.5,T]);this.hop=[a0,a0+.5];x=T}
   else if(a.do=='turn')face(a.a,a.dir=='left'?-1:a.dir=='right'?1:-dir);
   this.acts.push({...a,b:a.b??dur})}
  this.x0=this.xk[0][1];this.bo=R((d.id||'').length*7+(d.x||0))*3}
 X(t){return K(t,this.xk)}
 wx(t){return this.X(t)*this.s}
 draw(t,env,film){const s=this.s;c.save();if(this.d.ghost)c.globalAlpha=.5+.08*S(t*3);c.scale(s,s);if(this.d.y)c.translate(0,-this.d.y/s);
  const x=this.X(t),v=(this.X(t+.02)-this.X(t-.02))/.04,run=this.runs.reduce((m,r)=>Math.max(m,winU(t,r[0],r[1],.25,.25)),0);
  if(this.kind!='human'&&this.kind!='shadow'){beast(this,x,v,t,run,env);c.restore();return}
  const hp=this.hop&&t>this.hop[0]&&t<this.hop[1]?S(P(t,this.hop[0],this.hop[1])*PI):0,turn=K(t,this.dk),dir=turn>=0?1:-1,g=gait(x,this.x0,hp?0:v,dir,run);
  const lean=(.07*g.w+.2*run)*dir,hip=257-19*g.w+g.bob-10*run,sx=x+S(lean)*150,sy=-hip-150;
  const swing=lerp(74,58,run),lift=lerp(183,96,run);
  const p={x,hip,lean,feet:g.feet,dir,turn:turn*.92,fd:turn,hair:g.bob*.7,v,look:[turn*.6,0],hands:[[sx-60*dir+dir*(10*g.w+g.sw*swing),sy+lift-Math.abs(g.sw)*30],[sx+58*dir+dir*(6*g.w-g.sw*swing),sy+lift-Math.abs(g.sw)*22]],bend:[1,1],eye:{open:1,brow:0,ang:0,pupil:1},mouth:{w:16,c:.35,open:0},tilt:0};
  if(run>.4)p.fist=[1,1];
  const em=EMO[this.emo(t)]||{};p.eye=mixo(p.eye,em.eye||{},1);p.mouth=mixo(p.mouth,em.mouth||{},1);p.tilt+=em.tilt||0;if(p.mouth.open)p.mouth.open*=1-.92*e(t,this.emoAt+.7,this.emoAt+1.3);if(p.eye.open>1.2)p.eye.open=lerp(p.eye.open,1.14,e(t,this.emoAt+1,this.emoAt+1.8));
  let talk=0;for(const a of this.acts){const u=winU(t,a.a,a.b);if(u<=0)continue;const f=POSE[a.do];if(f)f(p,u,t,a,this,dir);if(a.do=='talk'||a.say)talk=Math.max(talk,u)}
  if(this.d.speaks)talk=1;
  if(talk>0&&env>.03){const o=env*talk;p.mouth.open=Math.max(p.mouth.open||0,o*.95);p.mouth.w=lerp(p.mouth.w,13+4*S(t*17),.6);p.tilt+=S(t*2.7)*.03;p.hip-=o*3;const k=.5+.5*S(t*1.9+this.bo);if(!p.busy&&g.w<.3){p.hands[1][0]+=dir*(34+20*S(t*2.3))*talk;p.hands[1][1]-=(70+40*k)*talk;if(k>.55)p.hands[0][1]-=(k-.55)*120*talk}}
  if(hp){p.gy=-120*hp;p.feet=p.feet.map((f,i)=>[f[0]+dir*(i?70:40)*hp,f[1]-120*hp+i*26*hp,-.3*hp]);p.hands=[[x-dir*70,-p.hip-190-120*hp],[x+dir*150,-p.hip-200-120*hp]];p.lean=-.22*dir*hp;p.eye.open=1.3;p.mouth.open=.7;p.busy=1}
  if(this.d.carry&&!p.held&&PROPS[this.d.carry]&&!p.sit){const h=p.busy?0:1,hx=p.x+dir*(h?92:-84),hy=-p.hip-(h?34:10)+(p.gy||0)+S(t*2.1)*4;p.hands[h]=[hx,hy];p.held=heldOf(this.d.carry,1,h,t);if(['lantern','lamp','bulb'].includes(this.d.carry))lit(hx*s,hy*s+50,760*s,'#ffb35c',.95*(1+.05*S(t*13)))}
  // نفَس وحركة دقيقة حتى لا يتجمد أحد
  p.hands[0][1]+=S(t*1.7+this.bo)*3;p.hands[1][1]+=S(t*1.7+1+this.bo)*3;p.hip+=S(t*1.5+this.bo)*2;p.tilt+=S(t*.9+this.bo)*.018;p.look=[p.look[0]+.12*S(t*.55+this.bo),p.look[1]];
  if(p.lie){c.translate(x,-60);c.rotate(-PI/2*dir*p.lie);c.translate(-x,p.lie*20)}
  if(TM.dim>.3)lit(x*s,-330*s,520*s,'#d5dcff',.34);
  for(const a of this.acts)if(['lantern','lamp','bulb','fire'].includes(a.prop)){const u=winU(t,a.a,a.b);if(u>0)lit((x+dir*(a.do=='raise'?150:100))*s,-(a.do=='raise'?490:330)*s,820*s,'#ffb35c',1.05*u*(1+.05*S(t*13)))}
  if(this.kind=='shadow'){const st=FILM.style,q=SIL[DEPTH];SIL[DEPTH]='#0c0916';FILM.style='silhouette';if(p.lie)c.globalAlpha*=.9;human(p,t,{...this.L,glasses:false},{bo:this.bo,noShadow:1});FILM.style=st;SIL[DEPTH]=q}else human(p,t,this.L,{bo:this.bo});c.restore()}
 emo(t){let m=this.d.emotion||'neutral',best=-1;this.emoAt=0;for(const a of this.acts)if(a.emotion&&t>=a.a&&a.a>best){m=a.emotion;best=a.a;this.emoAt=a.a}return m}}
const setH=(p,i,x,y,u)=>{p.hands[i]=[lerp(p.hands[i][0],x,u),lerp(p.hands[i][1],y,u)];if(u>.3)p.busy=1};
const POSE={
 wave(p,u,t,a,A,d){setH(p,1,p.x+d*168+S(t*11)*22,-hipY(p)-262,u);p.mouth.c=lerp(p.mouth.c||0,1.3,u)},
 point(p,u,t,a,A,d){const q=a.dir=='up'?[d*150,-300]:a.dir=='left'?[-190,-190]:a.dir=='right'?[190,-190]:[d*190,-190];setH(p,1,p.x+q[0],-hipY(p)+q[1],u);p.look=[Math.sign(q[0])*.9,a.dir=='up'?-.8:-.1]},
 think(p,u,t,a,A,d){setH(p,1,p.x+d*52,-hipY(p)-176,u);setH(p,0,p.x+d*46,-hipY(p)-74,u);p.look=[d*.5,-.8*u];p.tilt+=.09*u;p.eye.brow=lerp(p.eye.brow,.6,u)},
 cheer(p,u,t,a,A,d){const j=Math.abs(S(t*6));setH(p,0,p.x-d*158,-hipY(p)-286-j*20,u);setH(p,1,p.x+d*158,-hipY(p)-286-j*20,u);p.gy=(p.gy||0)-46*j*u;p.feet=p.feet.map(f=>[f[0],f[1]-46*j*u,f[2]]);p.mouth={w:22,c:1.4,open:.5*u};p.fist=[1,1]},
 clap(p,u,t,a,A,d){const k=22+34*Math.abs(S(t*9));setH(p,0,p.x+d*70-k*.6,-hipY(p)-120,u);setH(p,1,p.x+d*84+k*.6,-hipY(p)-120,u)},
 jump(p,u,t,a){const q=P(t,a.a,Math.min(a.b,a.a+1)),y=S(q*PI)*150;p.gy=(p.gy||0)-y;p.feet=p.feet.map((f,i)=>[f[0]+(i?14:-14),f[1]-y,.2]);p.hands=p.hands.map((h,i)=>[h[0]+(i?40:-40)*S(q*PI),h[1]-y-90*S(q*PI)])},
 sit(p,u,t,a,A,d){p.hip=lerp(p.hip,150,u);p.feet=[[p.x+d*96,0,0],[p.x+d*130,0,0]].map((f,i)=>f.map((v,j)=>lerp(p.feet[i][j]||0,v,u)));p.lean=lerp(p.lean,-.03*d,u);if(!p.busy){setH(p,0,p.x+d*70,-178,u);setH(p,1,p.x+d*96,-182,u);p.busy=0}p.sit=u>.5;const x=p.x;c.save();c.globalAlpha*=u;box(x-74,-128,150,24,'#8a5640',8,INK,7);box(x-60,-106,18,106,'#6d3f35',3,INK,6);box(x+44,-106,18,106,'#6d3f35',3,INK,6);c.restore()},
 kneel(p,u,t,a,A,d){p.hip=lerp(p.hip,138,u);p.feet=[[p.x-d*96,0,-.5],[p.x+d*66,0,0]].map((f,i)=>f.map((v,j)=>lerp(p.feet[i][j]||0,v,u)));p.lean+=.16*d*u;setH(p,1,p.x+d*112,-70,u)},
 crouch(p,u,t,a,A,d){POSE.kneel(p,u,t,a,A,d)},
 look(p,u,t,a,A,d){const q={left:[-1,0],right:[1,0],up:[d*.4,-1],down:[d*.5,1],camera:[0,0],back:[-d,0]}[a.dir||'up']||[d,0];p.look=[lerp(p.look[0],q[0],u),lerp(p.look[1],q[1],u)];if(a.dir=='camera')p.turn=lerp(p.turn,0,u);else if(['left','right','back'].includes(a.dir))p.turn=lerp(p.turn,q[0]*.85,u);if(a.dir=='up')p.tilt-=.14*u*d;if(a.dir=='down')p.tilt+=.16*u*d},
 nod(p,u,t){p.tilt+=S(t*9)*.09*u;p.look[1]+=.3*S(t*9)*u},
 shake(p,u,t){p.turn+=S(t*10)*.4*u},
 scared(p,u,t,a,A,d){p.x+=S(t*41)*2.4*u;p.lean-=.12*d*u;setH(p,0,p.x+d*70,-hipY(p)-150,u);setH(p,1,p.x+d*116,-hipY(p)-160,u);Object.assign(p.eye,{open:1.34,pupil:.52,brow:1.4,ang:-.6});p.mouth={w:13,open:.5*u}},
 hold(p,u,t,a,A,d){setH(p,1,p.x+d*104,-hipY(p)-86,u);p.held=heldOf(a.prop||'book',u,1,t)},
 give(p,u,t,a,A,d){setH(p,1,p.x+d*170,-hipY(p)-110,u);p.held=heldOf(a.prop||'box',u,1,t)},
 raise(p,u,t,a,A,d){setH(p,1,p.x+d*164,-hipY(p)-250,u);p.held=heldOf(a.prop||'lantern',u,1,t)},
 read(p,u,t,a,A,d){setH(p,0,p.x+d*66,-hipY(p)-104,u);setH(p,1,p.x+d*112,-hipY(p)-112,u);p.look=[d*.5,.9*u];p.tilt+=.12*d*u;p.held=heldOf(a.prop||'openbook',u,1,t)},
 write(p,u,t,a,A,d){setH(p,1,p.x+d*120+S(t*13)*12,-hipY(p)-60+C(t*8)*5,u);p.look=[d*.6,.8];p.lean+=.1*d*u;p.held=heldOf('pen',u,1,t)},
 push(p,u,t,a,A,d){setH(p,0,p.x+d*150,-hipY(p)-110,u);setH(p,1,p.x+d*158,-hipY(p)-90,u);p.lean+=.26*d*u},
 dig(p,u,t,a,A,d){const q=.5+.5*S(t*5);setH(p,0,p.x+d*50,-hipY(p)-40-90*q,u);setH(p,1,p.x+d*110,-hipY(p)+40-130*q,u);p.lean+=(.34-.3*q)*d*u;p.held=heldOf('shovel',u,1,t)},
 fight(p,u,t,a,A,d){const q=S(t*8);setH(p,1,p.x+d*(140+50*q),-hipY(p)-170+90*q,u);setH(p,0,p.x+d*64,-hipY(p)-110,u);p.lean+=.14*d*u;p.held=heldOf(a.prop||'sword',u,1,t);p.fist=[1,1]},
 celebrate(...q){POSE.cheer(...q)},
 fall(p,u,t,a){p.lie=ES(P(t,a.a,a.a+.7))*(a.b-t<.4?u:1);p.eye.open=.3},
 sleep(p,u){p.lie=u;p.eye.open=0;p.mouth={w:10,open:.1}},
 cry(p,u,t,a,A,d){setH(p,0,p.x-d*6,-hipY(p)-236,u);setH(p,1,p.x+d*52,-hipY(p)-238,u);p.eye=mixo(p.eye,EMO.cry.eye,u);p.tilt+=.2*u*d;p.hip-=6*Math.abs(S(t*7))*u},
 bow(p,u,t,a,A,d){p.lean+=.7*d*u;p.look[1]=.9},
 pray(p,u,t,a,A,d){setH(p,0,p.x+d*58,-hipY(p)-170,u);setH(p,1,p.x+d*84,-hipY(p)-170,u);p.look[1]=-.5},
 fly(p,u,t,a,A,d){const y=u*(260+30*S(t*2));p.gy=(p.gy||0)-y;p.lean+=.5*d*u;p.feet=p.feet.map((f,i)=>[p.x-d*(90+i*30),-hipY(p)+110-y+i*20+S(t*3+i)*10,.6]);setH(p,1,p.x+d*190,-hipY(p)-250-y,u);p.fist=[1,1]},
 float(p,u,t){const y=u*(120+26*S(t*1.3));p.gy=(p.gy||0)-y;p.feet=p.feet.map((f,i)=>[f[0]+S(t+i)*14,f[1]-y+10,.4]);p.hands=p.hands.map((h,i)=>[h[0]+(i?50:-50)*u,h[1]-y-60*u+S(t*1.6+i)*16]);p.busy=1}};
const hipY=p=>p.hip-(p.gy||0);
const heldOf=(n,u,i,t)=>({i,fn:(x,y,d)=>{if(PROPS[n])at(x,y,0,.62*u,()=>{c.scale(d,1);c.translate(0,HOLD[n]??60);PROPS[n](t)})}});
/* حيوانات بأربع قوائم وطيور وروبوت */
const BEASTS={cat:{h:86,len:150,r:44,n:34,hd:44,col:'#c9803f',ear:'tri',tail:'long'},dog:{h:120,len:190,r:54,n:60,hd:50,col:'#a9743f',ear:'flop',tail:'up',sn:26},wolf:{h:150,len:230,r:62,n:70,hd:56,col:'#7c8494',ear:'tri',tail:'bush',sn:40},fox:{h:104,len:180,r:44,n:52,hd:46,col:'#e07b35',ear:'tri',tail:'bush',sn:34},lion:{h:150,len:250,r:76,n:70,hd:70,col:'#d9a24a',ear:'round',tail:'tuft',mane:'#8a4b22',sn:26},horse:{h:240,len:290,r:80,n:170,hd:58,col:'#7a4a34',ear:'tri',tail:'hair',mane:'#2a1a20',sn:60},camel:{h:260,len:280,r:84,n:190,hd:54,col:'#cfa05e',ear:'round',tail:'tuft',hump:1,sn:54},sheep:{h:104,len:170,r:76,n:40,hd:42,col:'#f4ede0',ear:'flop',tail:'none',wool:1,face:'#4a3a42',sn:22},cow:{h:170,len:270,r:90,n:70,hd:62,col:'#f1e9df',ear:'flop',tail:'tuft',spots:'#4a3038',sn:44},elephant:{h:220,len:330,r:140,n:60,hd:110,col:'#8d95a8',ear:'big',tail:'tuft',trunk:1},dino:{h:210,len:320,r:110,n:200,hd:76,col:'#6aa35c',ear:'none',tail:'thick',sn:60}};
function beast(A,x,v,t,run,env){if(TM.dim>.3)lit(x*A.s,-190*A.s,430*A.s,'#d5dcff',.34);const k=A.kind;if(k=='robot')return robot(A,x,v,t,env);if(k=='bird')return bird(A,x,v,t);
 const B={...BEASTS[k]||BEASTS.cat},col=A.L.color||B.col,c2=shade(col,-.28),d=K(t,A.dk)>=0?1:-1,D=B.h*(1.5+run),w=ES(CL(Math.abs(v)/80)),ph=((x-A.x0)*d/D%1+1)%1,bob=Math.abs(S(ph*2*PI))*8*w+S(t*2)*1.5;
 const act=A.acts.find(a=>t>=a.a&&t<=a.b)||{},sleep=act.do=='sleep'||act.do=='sit'?winU(t,act.a,act.b):0,hh=(B.h)*(1-.55*sleep)+bob,emo=A.emo(t);
 c.save();c.translate(x,0);c.scale(d,1);c.save();c.globalAlpha*=.3;el(0,4,B.len*.62,14,'#0b0714');c.restore();const L=B.len/2;
 const leg=(px,o,f)=>{const q=(ph+o)%1,A0=D/4;let ox,oy=0;if(q<.5)ox=lerp(A0,-A0,q*2);else{const u=(q-.5)*2;ox=lerp(-A0,A0,ES(u));oy=-B.h*.24*S(u*PI)}const F=[px+ox*w,oy*w],a=[px,-hh+B.r*.2],[j,b]=ik(a,[F[0],F[1]-8],B.h*.505,B.h*.51,o==.5||o==.25?1:-1);limb(a,j,b,B.r*.42,f?col:c2,c2);el(F[0]+6,F[1]-8,B.r*.3,11,B.face||c2,INK,5)};
 const T=t*3,tx=-L-B.r*.4,ty=-hh-B.r*.5;
 if(B.tail=='thick')cv([[-L+20,ty-40],[tx-120,ty+30+S(T)*16],[tx-230,ty+110+S(T)*30],[tx-90,ty+90],[-L+20,ty+90]],col,INK,9);else if(B.tail!='none'){const up=B.tail=='up'?-90:B.tail=='long'?-100:60;c.beginPath();c.moveTo(-L,ty);c.quadraticCurveTo(tx-50,ty+up*.3,tx-30+S(T)*18,ty+up);if(B.tail=='bush'||B.tail=='hair'){fs(null,INK,B.r*.72);fs(null,B.mane||col,B.r*.5)}else{fs(null,INK,24);fs(null,col,13)}if(B.tail=='tuft')el(tx-30+S(T)*18,ty+up,14,18,B.mane||c2,INK,5)}
 leg(L*.72,.5,0);leg(-L*.72,.25,0);
 if(B.hump)cv([[-70,-hh-B.r*.5],[-30,-hh-B.r-80],[30,-hh-B.r-80],[70,-hh-B.r*.5]],col,INK,9);
 if(B.wool)for(let i=0;i<12;i++){const a=i/12*2*PI;el(C(a)*L*.86,-hh+S(a)*B.r*.7,B.r*.5,B.r*.46,col,INK,8)}
 cv([[-L-B.r*.5,-hh],[-L,-hh-B.r],[L,-hh-B.r*1.02],[L+B.r*.5,-hh-B.r*.1],[L,-hh+B.r*.75],[-L,-hh+B.r*.75]],col,B.wool?null:INK,10);
 if(B.spots)for(const q of[[-60,-30,40,28],[40,-46,34,22],[0,20,28,18]])el(q[0],-hh+q[1],q[2],q[3],B.spots);
 leg(L*.86,0,1);leg(-L*.58,.75,1);
 const look=act.do=='look'&&act.dir=='up'?-.4:0,na=-.95+S(t*1.1)*.04+look*.3+w*.1*S(ph*4*PI)+sleep*.9,hx=L+C(na)*B.n,hy=-hh-B.r*.5+S(na)*B.n;
 if(B.mane&&k=='lion')el(hx-4,hy,B.hd*1.55,B.hd*1.6,B.mane,INK,9);
 limb([L-6,-hh-B.r*.3],[lerp(L,hx,.5),lerp(-hh-B.r*.4,hy,.5)],[hx,hy],B.r*.72,B.wool?B.face:col,c2);
 if(B.mane&&k=='horse')cv([[hx-20,hy-50],[hx-50,hy],[L-30,-hh-B.r*.8],[L-70+S(t*3)*8,-hh-B.r*.6],[hx-84+S(t*3)*8,hy-6]],B.mane,INK,7);
 const fc=B.face||col,ho=Math.max(0,env*(A.d.speaks||act.do=='talk'?1:0),act.do=='roar'||act.do=='shout'?.9:0);
 at(hx,hy,S(t*.8)*.04+look,1,()=>{const h=B.hd;const ear=q=>{if(B.ear=='tri')pl([[q-14,-h*.7],[q+2,-h*1.5],[q+18,-h*.6]],fc,INK,7);if(B.ear=='round')el(q,-h*.86,h*.28,h*.3,fc,INK,7);if(B.ear=='flop')cv([[q,-h*.8],[q-26,-h*.5],[q-22,h*.1],[q,-h*.2]],c2,INK,7);if(B.ear=='big')cv([[-10,-h*.7],[-h*1.3+S(t*2)*10,-h*.8],[-h*1.3+S(t*2)*14,h*.7],[-20,h*.6]],c2,INK,9)};ear(-h*.4);
  if(B.sn){cv([[h*.3,-h*.36],[h*.8+B.sn,-h*.14],[h*.86+B.sn,h*.3],[h*.3,h*.62]],B.wool?fc:shade(col,.25),INK,8);if(ho>.05)cv([[h*.5,h*.4],[h*.7+B.sn,h*.3+ho*14],[h*.6+B.sn*.6,h*.6+ho*30],[h*.4,h*.66]],'#5b1e33',INK,6);el(h*.84+B.sn,-h*.02,9,8,'#2a1a20')}
  el(0,0,h,h*.92,fc,INK,9);if(B.sn){c.save();c.beginPath();c.ellipse(0,0,h-4,h*.92-4,0,0,7);c.clip();cv([[h*.2,-h*.34],[h*.8+B.sn,-h*.14],[h*.86+B.sn,h*.3],[h*.2,h*.62]],B.wool?fc:shade(col,.25));c.restore()}
  if(B.trunk){const q=S(t*1.4)*20;c.beginPath();c.moveTo(h*.8,h*.1);c.quadraticCurveTo(h*1.6,h*.7,h*1.2+q,h*1.7);fs(null,INK,52);fs(null,col,38)}
  if(B.ear!='big')ear(h*.22);const bl=(t+A.bo)%4<.12||sleep>.6,X=h*.34;if(FILM.style!='silhouette'){if(bl)ln([[X-10,-h*.1],[X+12,-h*.1]],INK,6);else{el(X,-h*.12,h*.2,h*.26,'#fffdf5',INK,5);el(X+4,-h*.1,h*.11,h*.16,'#2a1a20')}if(emo=='angry'||emo=='determined')ln([[X-16,-h*.5],[X+16,-h*.32]],INK,8);if(emo=='sad'||emo=='scared')ln([[X-16,-h*.34],[X+16,-h*.52]],INK,7)}
  if(!B.sn&&!B.trunk){pl([[h*.62,h*.1],[h*.84,h*.1],[h*.73,h*.24]],'#e2697a',INK,4);ln([[h*.4,h*.24],[h*1.15,h*.16]],INK,3);ln([[h*.4,h*.34],[h*1.12,h*.38]],INK,3);if(ho>.05)el(h*.68,h*.45,12,ho*16,'#5b1e33',INK,5)}});
 c.restore()}
function bird(A,x,v,t){const col=A.L.color||'#5fa3c4',d=K(t,A.dk)>=0?1:-1,f=S(t*(Math.abs(v)>20?13:7)),y=-520+S(t*1.4)*30;at(x,y,0,1,()=>{c.scale(d,1);cv([[-60,0],[-110,-20],[-116,24],[-56,20]],shade(col,-.25),INK,7);cv([[-10,-6],[-50,-20-f*90],[-86,-16-f*120],[-36,14]],shade(col,-.25),INK,7);cv([[-66,4],[-20,-38],[46,-34],[70,0],[30,34],[-30,34]],col,INK,9);el(56,-26,32,30,col,INK,8);pl([[84,-30],[116,-18],[84,-12]],'#ffcf57',INK,6);el(64,-32,8,10,'#fffdf5',INK,3);el(67,-31,4,5,'#2a1a20');cv([[10,-6],[-24,-14-f*96],[-60,-6-f*130],[-14,18]],col,INK,8)})}
function robot(A,x,v,t,env){const col=A.L.color||'#8fb7c9',d=K(t,A.dk),w=CL(Math.abs(v)/80),b=S(t*2.2)*6-Math.abs(S(x*.03))*10*w;c.save();c.globalAlpha*=.3;el(x,4,96,13,'#0b0714');c.restore();at(x,b,0,1,()=>{for(const q of[-1,1]){const l=S(x*.03+(q>0?PI:0))*46*w;limb([q*34,-150],[q*36+l*.4,-84],[q*36+l,-22],26,'#5d6b80','#46526a');box(q*36+l-34+d*8,-28,68,28,'#46526a',10,INK,7)}
 for(const q of[-1,1]){const wv=A.acts.find(a=>['wave','cheer','point','raise'].includes(a.do)&&t>=a.a&&t<=a.b),u=wv&&(q==Math.sign(d)||wv.do=='cheer')?winU(t,wv.a,wv.b):0;const h=[q*lerp(118,130+S(t*10)*20,u),lerp(-190+S(t*2+q)*8,-470,u)],[j,p]=ik([q*82,-310],h,84,84,-q);limb([q*82,-310],j,p,24,'#5d6b80','#46526a');el(p[0],p[1],22,22,'#ffcf57',INK,7)}
 box(-88,-352,176,206,col,30,INK,11);box(-54,-306,108,74,'#22304a',12,INK,6);RAW=FILM.style!='silhouette'&&FILM.style!='chalk';for(let i=0;i<5;i++){const h=10+40*Math.abs(S(t*5+i*1.3))*(.3+env);box(-42+i*18,-238-h,11,h,'#3fc1b8',2)}RAW=false;limb([0,-352],[0,-366],[0,-382],24,'#5d6b80','#46526a');box(-98+d*6,-520,196,146,shade(col,.2),40,INK,11);box(-76+d*16,-498,152,96,'#1a2238',26,INK,6);const em=A.emo(t);if(FILM.style!='silhouette'){RAW=true;const bl=(t%3.4)<.1;for(const q of[-1,1])if(em=='happy')cv([[q*34+d*18-16,-448],[q*34+d*18,-470],[q*34+d*18+16,-448]],null,'#7ff0e4',9,false);else el(q*34+d*18,-456,13,bl?2:em=='scared'||em=='surprised'?22:17,'#7ff0e4');if(env>.05&&A.d.speaks)el(d*18,-420,18,3+env*11,'#7ff0e4');RAW=false}ln([[0,-520],[0,-560]],INK,8);el(0,-568,13,13,S(t*4)>0?'#ff6b57':'#ffcf57',INK,6)})}
