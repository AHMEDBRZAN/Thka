/* الممثلون: إنسان بمفاصل ووجه يدور ككرة، وحيوان بأربع قوائم. مبني على محرّك «سليم» الخاص بالقناة. */
const SKINS={light:'#f8cda6',medium:'#f3b98f',tan:'#d99a6c',brown:'#a86a45',dark:'#7a4a34'};
const LOOK0={skin:'medium',hair:'#4a2b45',hairStyle:'spiky',outfit:'shirt',top:'#5fa3c4',pants:'#3f5f8a',shoe:'#a8433f',hat:'none',hatColor:'#fff4dc',beard:'none',glasses:false,scale:1};
const LONG=new Set(['thobe','robe','abaya','dress']);
/* المشي: القدم المرتكزة ثابتة على الأرض لأن الطور يُحسب من المسافة */
const DLEN=270;
const stand=(x,d=1,sp=26)=>[[x-sp*d,0,0],[x+sp*d,0,0]];
function gait(x,x0,v,d,run){const D=DLEN*(1+run*.8),ph=((x-x0)*d/D%1+1)%1,w=ES(CL(Math.abs(v)/110)),f=[],fl=lerp(.5,.36,run);for(let i=0;i<2;i++){const q=(ph+i*.5)%1,A=D*fl/2;let ox,oy=0,r=0;if(q<fl){ox=lerp(A,-A,q/fl);r=q>fl*.76?-(q-fl*.76)*2.6:0}else{const u=(q-fl)/(1-fl);ox=lerp(-A,A,ES(u));oy=-lerp(46,122,run)*Math.pow(S(u*PI),lerp(1,.8,run));r=lerp(-.42,.28,u)*S(u*PI)*(1+run)}const st=i?22:-22;f.push([x+d*lerp(st,ox,w),oy*w,r*w])}
 return{feet:f,bob:Math.abs(S(ph*2*PI))*lerp(9,26,run)*w,sw:C(ph*2*PI)*w,w}}
/* سلوك: يجمع الحركات المكتوبة في السيناريو على خط زمن الممثل */
const EMO={neutral:{},happy:{eye:{open:.95,brow:.5},mouth:{w:22,c:1.4}},sad:{eye:{open:.78,brow:.1,ang:-.8},mouth:{w:13,c:-1},tilt:.12},cry:{eye:{open:.5,brow:.1,ang:-1,tear:1},mouth:{w:15,c:-1.2,open:.12},tilt:.16},angry:{mark:'vein',eye:{open:.8,brow:-.4,ang:-1.1*-1},mouth:{w:14,c:-.9}},scared:{mark:'sweat',eye:{open:1.34,pupil:.52,brow:1.4,ang:-.6},mouth:{w:13,open:.55}},surprised:{mark:'excl',eye:{open:1.36,pupil:.7,brow:1.6},mouth:{w:11,open:.75}},proud:{eye:{open:.8,brow:.5},mouth:{w:19,c:1.1},tilt:-.1},shy:{eye:{open:.72,brow:.5,ang:-.5},mouth:{w:9,c:.8},tilt:.16},smug:{eye:{open:.58,brow:.4,ang:.3},mouth:{w:17,c:1.2},tilt:.06},worried:{mark:'sweat',eye:{open:1,brow:.6,ang:-.9},mouth:{w:12,c:-.8}},curious:{eye:{open:1.12,brow:.8},mouth:{w:10,c:.3},tilt:.1},tired:{mark:'gloom',eye:{open:.45,brow:-.2,ang:-.3},mouth:{w:12,c:-.4},tilt:.08},determined:{eye:{open:.86,brow:-.2,ang:.6},mouth:{w:15,c:.1}}};
const mixo=(a,b,u)=>{const r={...a};for(const k in b)r[k]=typeof b[k]=='number'?lerp(a[k]??(k=='open'&&a===r?1:k=='pupil'?1:0),b[k],u):b[k];return r};
class Actor{
 constructor(d,look,X,dur){this.d=d;this.L={...LOOK0,...look};this.kind=look.kind||'human';const pm=this.kind=='puppet'&&FILM.puppets?.[look.puppet];this.s=(this.L.scale||1)*(pm?pm.h/560:1);const s=this.s;let x=X(d.x??50)/s,t0=0;this.xk=[[0,x]];let dir=d.dir=='left'?-1:1;this.dk=[[0,dir]];this.runs=[];this.dashes=[];this.moves=[];this.acts=[];
  const face=(t,q,quick)=>{if(q!=dir){this.dk.push([Math.max(this.dk.at(-1)[0]+.001,t-.12),dir],[Math.max(this.dk.at(-1)[0]+.002,t+(quick?.26:.62)),q]);dir=q}};
  for(const a of (d.actions||[]).slice().sort((p,q)=>p.a-q.a)){let to=a.to;
   if(a.do=='enter'){const L=a.from!='right';x=X(L?-22:122)/s;this.xk=[[0,x]];dir=L?1:-1;this.dk=[[0,dir]];to=a.to??(d.x??(L?35:65))}
   if(a.do=='exit')to=a.side=='left'?-30:130;
   if(['walk','run','enter','exit','flee','dash','sneak'].includes(a.do)&&to!=null){const T=X(to)/s,a0=Math.max(a.a,this.xk.at(-1)[0]+.01),need=Math.abs(T-x)/(a.do=='dash'?1500:a.do=='run'||a.do=='flee'?820:a.do=='sneak'?190:400),b=Math.max(a.b??0,a0+Math.min(need,Math.max(.6,dur-a0)));face(a0,T>=x?1:-1,a.do!='sneak');this.xk.push([a0,x],[b,T]);const sp=Math.abs(T-x)/(b-a0);if(sp>520||['run','flee','dash'].includes(a.do))this.runs.push([a0,b]);if(a.do=='dash')this.dashes.push([a0,b]);this.moves.push([a0,b,T>=x?1:-1]);x=T}
   else if(a.do=='dodge'){const a0=Math.max(a.a,this.xk.at(-1)[0]+.01),T=x-dir*165;this.xk.push([a0,x],[a0+.5,T]);this.hop=[a0,a0+.5];x=T}
   else if(a.do=='turn')['back','camera'].includes(a.dir)||face(a.a,a.dir=='left'?-1:a.dir=='right'?1:-dir);
   this.acts.push({...a,b:a.b??dur})}
  this.x0=this.xk[0][1];this.bo=R((d.id||'').length*7+(d.x||0))*3}
 X(t){return K(t,this.xk)}
 wx(t){return this.X(t)*this.s}
 draw(t,env,film){const s=this.s;c.save();if(this.d.ghost)c.globalAlpha=.5+.08*S(t*3);c.scale(s,s);if(this.d.y)c.translate(0,-this.d.y/s);
  const x=this.X(t),v=(this.X(t+.02)-this.X(t-.02))/.04,run=this.runs.reduce((m,r)=>Math.max(m,winU(t,r[0],r[1],.25,.25)),0);
  if(this.kind=='puppet'){puppet(this,x,v,t,run,env);c.restore();return}
  if(this.kind!='human'&&this.kind!='shadow'){beast(this,x,v,t,run,env);c.restore();return}
  const hp=this.hop&&t>this.hop[0]&&t<this.hop[1]?S(P(t,this.hop[0],this.hop[1])*PI):0,turn=K(t,this.dk),dir=turn>=0?1:-1,g=gait(x,this.x0,hp?0:v,dir,run);
  const m=md(),hs=HIP0()/257,ts=m.tor,xs=m.leg<.7?.7:1,lean=(.07*g.w+.3*run)*dir,hip=257*hs-19*g.w*hs+g.bob-10*run,sx=x+S(lean)*150*ts,sy=-hip-150*ts;
  const swing=lerp(74,96,run)*xs,lift=lerp(m.leg<.7?172:190,96,run)*(m.leg<.7?ts:1),cr=1+run*.5;
  /* العين تسبق، ثم الرأس، ثم الجسم بنحو ثلث ثانية، ثم الشعر */const tb=K(t-lerp(.34,.09,Math.max(g.w,run)),this.dk),eyeL=K(t+.16,this.dk),yS=lerp(lerp(.66,1.12,g.w),1.32,run),bS=lerp(lerp(.5,1.22,g.w),1.36,run),lagT=K(t-.24,this.dk);
  const p={x,hip,lean,feet:g.feet,dir,turn:turn*.92,fd:turn,hair:g.bob*.5,v,byaw:tb*bS,yawS:yS/.92,spin:0,lag:CL((this.X(t-.02)-this.X(t-.24))*-.5-(turn-lagT)*34+S(t*1.3+this.bo)*2.5,-78,78),look:[CL(turn*.55+(eyeL-turn)*.9,-1,1),0],hands:[[sx-52*xs*m.w*dir+dir*(8*g.w+g.sw*swing),sy+lift-Math.abs(g.sw)*30],[sx+60*xs*m.w*dir+dir*(6*g.w-g.sw*swing),sy+lift-Math.abs(g.sw)*22]],bend:[1,1],eye:{open:1,brow:0,ang:0,pupil:1},mouth:{w:16,c:.35,open:0},tilt:0,fxs:[]};
  // استعداد قبل الحركة واستقرار بعدها: الجسم يسبق الخطوة ولا يتوقف فجأة
  for(const[a0,b0,d0]of this.moves){const u=winU(t,a0-.30,a0+.08,.2,.18),z=winU(t,b0-.06,b0+.42,.12,.3);p.lean-=.10*d0*u;p.hip-=11*u;p.lean+=.09*d0*z*S((t-b0)*9+1);p.hip-=9*z}
  if(run>.4)p.fist=[1,1];
  const em=EMO[this.emo(t)]||{};p.eye=mixo(p.eye,em.eye||{},1);p.mouth=mixo(p.mouth,em.mouth||{},1);p.tilt+=em.tilt||0;p.mark=em.mark;p.markT=t-this.emoAt;if(p.markT>2.6)p.mark=em.mark=='gloom'?'gloom':0;if(p.mouth.open)p.mouth.open*=1-.92*e(t,this.emoAt+.7,this.emoAt+1.3);if(p.eye.open>1.2)p.eye.open=lerp(p.eye.open,1.14,e(t,this.emoAt+1,this.emoAt+1.8));
  let talk=0;for(const a of this.acts){const u=winU(t,a.a,a.b);if(u<=0)continue;const f=POSE[a.do];if(f)f(p,u,t,a,this,dir);if(a.do=='talk'||a.say)talk=Math.max(talk,u)}
  if(this.d.speaks)talk=1;
  if(talk>0&&env>.03){const o=env*talk;p.mouth.open=Math.max(p.mouth.open||0,CL(.16+o*(.62+.34*Math.abs(S(t*12.5+S(t*5))))));p.mouth.w=lerp(p.mouth.w,13+4*S(t*17),.6);p.tilt+=S(t*2.7)*.03;p.hip-=o*3;const k=.5+.5*S(t*1.9+this.bo);if(!p.busy&&g.w<.3){p.hands[1][0]+=dir*(34+20*S(t*2.3))*talk;p.hands[1][1]-=(70+40*k)*talk;if(k>.55)p.hands[0][1]-=(k-.55)*120*talk}}
  if(hp){p.gy=-120*hp;p.feet=p.feet.map((f,i)=>[f[0]+dir*(i?70:40)*hp,f[1]-120*hp+i*26*hp,-.3*hp]);p.hands=[[x-dir*70,-p.hip-190-120*hp],[x+dir*150,-p.hip-200-120*hp]];p.lean=-.22*dir*hp;p.eye.open=1.3;p.mouth.open=.7;p.busy=1}
  if(this.d.carry&&!p.held&&PROPS[this.d.carry]&&!p.sit){const h=p.busy?0:1,hx=p.x+dir*(h?92:-84),hy=-p.hip-(h?34:10)+(p.gy||0)+S(t*2.1)*4;p.hands[h]=[hx,hy];p.held=heldOf(this.d.carry,1,h,t);if(['lantern','lamp','bulb'].includes(this.d.carry))lit(hx*s,hy*s+50,760*s,'#ffb35c',.95*(1+.05*S(t*13)))}
  if(p.sit&&['bread','halves','cup','book'].includes(this.d.carry)&&!p.held){p.hands[1]=[p.x+dir*96,-p.hip-74+S(t*2)*3];p.hands[0]=[p.x+dir*74,-p.hip-66];p.held=heldOf(this.d.carry,1,1,t)}
  if(this.L.flour)p.fxs.push(()=>{const q=RAW;RAW=true;for(let i=0;i<9;i++)el(p.x+(R(i+3)-.5)*78,-p.hip-14-R(i+9)*110,4+R(i)*9,3+R(i+5)*6,'rgba(255,255,255,.72)');RAW=q});
  // نفَس وحركة دقيقة حتى لا يتجمد أحد
  p.hands[0][1]+=S(t*1.7+this.bo)*3;p.hands[1][1]+=S(t*1.7+1+this.bo)*3;p.hip+=S(t*1.5+this.bo)*2;p.tilt+=S(t*.9+this.bo)*.018;p.look=[p.look[0]+.12*S(t*.55+this.bo),p.look[1]];
  if(p.lie){/* النائم يتوسط مكانه، فلا يخرج رأسه من الكادر */c.translate(x-dir*headY()*.5*p.lie,-60);c.rotate(-PI/2*dir*p.lie);c.translate(-x,p.lie*20)}
  if(TM.dim>.3)lit(x*s,headY()*.62*s,520*s,'#d5dcff',.34);
  for(const a of this.acts)if(['lantern','lamp','bulb','fire'].includes(a.prop)){const u=winU(t,a.a,a.b);if(u>0)lit((x+dir*(a.do=='raise'?150:100))*s,-(a.do=='raise'?490:330)*s,820*s,'#ffb35c',1.05*u*(1+.05*S(t*13)))}
  p.yaw=p.turn*p.yawS+p.spin;p.byaw+=p.spinB??p.spin;p.fd=p.spin?S(p.byaw)||.01:p.fd;const dash=this.dashes.reduce((q,r)=>Math.max(q,winU(t,r[0],r[1],.1,.2)),0);if(dash>0)streaks(p,dash,t,dir);for(const f of p.fxs)if(f.back)f(p,t);
  if(this.kind=='shadow'){const st=FILM.style,q=SIL[DEPTH];SIL[DEPTH]='#0c0916';FILM.style='silhouette';if(p.lie)c.globalAlpha*=.9;human(p,t,{...this.L,glasses:false},{bo:this.bo,noShadow:1});FILM.style=st;SIL[DEPTH]=q}else human(p,t,this.L,{bo:this.bo});for(const f of p.fxs)if(!f.back)f(p,t);c.restore()}
 emo(t){let m=this.d.emotion||'neutral',best=-1;this.emoAt=0;for(const a of this.acts)if(a.emotion&&t>=a.a&&a.a>best){m=a.emotion;best=a.a;this.emoAt=a.a}return m}}
const setH=(p,i,x,y,u)=>{const m=md(),h=-hipY(p);if(y<h)y=h+(y-h)*(178*m.tor-20*m.head)/158;if(m.leg<.7)x=p.x+(x-p.x)*.74;p.hands[i]=[lerp(p.hands[i][0],x,u),lerp(p.hands[i][1],y,u)];if(u>.3)p.busy=1};
const POSE={
 wave(p,u,t,a,A,d){setH(p,1,p.x+d*168+S(t*11)*22,-hipY(p)-262,u);p.mouth.c=lerp(p.mouth.c||0,1.3,u)},
 point(p,u,t,a,A,d){const q=a.dir=='up'?[d*150,-300]:a.dir=='left'?[-190,-190]:a.dir=='right'?[190,-190]:[d*190,-190];setH(p,1,p.x+q[0],-hipY(p)+q[1],u);p.look=[Math.sign(q[0])*.9,a.dir=='up'?-.8:-.1]},
 think(p,u,t,a,A,d){setH(p,1,p.x+d*52,-hipY(p)-176,u);setH(p,0,p.x+d*46,-hipY(p)-74,u);p.look=[d*.5,-.8*u];p.tilt+=.09*u;p.eye.brow=lerp(p.eye.brow,.6,u)},
 cheer(p,u,t,a,A,d){const j=Math.abs(S(t*6));setH(p,0,p.x-d*158,-hipY(p)-286-j*20,u);setH(p,1,p.x+d*158,-hipY(p)-286-j*20,u);p.gy=(p.gy||0)-46*j*u;p.feet=p.feet.map(f=>[f[0],f[1]-46*j*u,f[2]]);p.mouth={w:22,c:1.4,open:.5*u};p.fist=[1,1]},
 clap(p,u,t,a,A,d){const k=22+34*Math.abs(S(t*9));setH(p,0,p.x+d*70-k*.6,-hipY(p)-120,u);setH(p,1,p.x+d*84+k*.6,-hipY(p)-120,u)},
 jump(p,u,t,a){const q=P(t,a.a,Math.min(a.b,a.a+1)),y=S(q*PI)*150;p.gy=(p.gy||0)-y;p.feet=p.feet.map((f,i)=>[f[0]+(i?14:-14),f[1]-y,.2]);p.hands=p.hands.map((h,i)=>[h[0]+(i?40:-40)*S(q*PI),h[1]-y-90*S(q*PI)])},
 sit(p,u,t,a,A,d){if(!CLOSED.has(PLACE)){/* لا كرسي في الشارع ولا في السجن: يجلس على الأرض */p.hip=lerp(p.hip,58,u);p.feet=[[p.x+d*104,0,0],[p.x+d*150,0,0]].map((f,i)=>f.map((v,j)=>lerp(p.feet[i][j]||0,v,u)));p.lean=lerp(p.lean,.05*d,u);if(!p.busy){setH(p,0,p.x+d*74,-112,u);setH(p,1,p.x+d*112,-116,u);p.busy=0}p.sit=u>.5;return}p.hip=lerp(p.hip,150,u);p.feet=[[p.x+d*96,0,0],[p.x+d*130,0,0]].map((f,i)=>f.map((v,j)=>lerp(p.feet[i][j]||0,v,u)));p.lean=lerp(p.lean,-.03*d,u);if(!p.busy){setH(p,0,p.x+d*70,-178,u);setH(p,1,p.x+d*96,-182,u);p.busy=0}p.sit=u>.5;const x=p.x;c.save();c.globalAlpha*=u;box(x-74,-128,150,24,'#8a5640',8,INK,7);box(x-60,-106,18,106,'#6d3f35',3,INK,6);box(x+44,-106,18,106,'#6d3f35',3,INK,6);c.restore()},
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
 sleep(p,u,t,a,A,d){p.lie=u;if(!A.d.y&&FILM.style!='silhouette'){const w=-headY()*.5+70,x=p.x;c.save();c.globalAlpha*=u;box(x-w,-26,w*2,24,CLOSED.has(PLACE)?'#8a5a6b':'#7d6a52',10,INK,6);box(x-d*(w-62)-58,-54,116,40,'#efe2c8',18,INK,6);c.restore()}const wk=a.wake!=null?e(t,a.wake,a.wake+.35):0;p.eye.open=1.15*wk;p.eye.brow=wk;p.mouth={w:10,open:.1+.12*wk}},
 cry(p,u,t,a,A,d){setH(p,0,p.x-d*6,-hipY(p)-236,u);setH(p,1,p.x+d*52,-hipY(p)-238,u);p.eye=mixo(p.eye,EMO.cry.eye,u);p.tilt+=.2*u*d;p.hip-=6*Math.abs(S(t*7))*u},
 bow(p,u,t,a,A,d){p.lean+=.7*d*u;p.look[1]=.9},
 pray(p,u,t,a,A,d){setH(p,0,p.x+d*58,-hipY(p)-170,u);setH(p,1,p.x+d*84,-hipY(p)-170,u);p.look[1]=-.5},
 fly(p,u,t,a,A,d){const y=u*(260+30*S(t*2));p.gy=(p.gy||0)-y;p.lean+=.5*d*u;p.feet=p.feet.map((f,i)=>[p.x-d*(90+i*30),-hipY(p)+110-y+i*20+S(t*3+i)*10,.6]);setH(p,1,p.x+d*190,-hipY(p)-250-y,u);p.fist=[1,1]},
 float(p,u,t){const y=u*(120+26*S(t*1.3));p.gy=(p.gy||0)-y;p.feet=p.feet.map((f,i)=>[f[0]+S(t+i)*14,f[1]-y+10,.4]);p.hands=p.hands.map((h,i)=>[h[0]+(i?50:-50)*u,h[1]-y-60*u+S(t*1.6+i)*16]);p.busy=1}};
/* حركات جديدة: دوران، قتال، تعبير بالجسد */
const burst=(x,y,r,u,col='#fff3c4')=>{if(u<=0||u>=1)return;c.save();const q=RAW;RAW=!LN()&&FILM.style!='silhouette';c.globalAlpha*=1-u*u;const n=11,P0=[];for(let i=0;i<n*2;i++){const a=i*PI/n+.3,k=(i%2?.42:1+R(i)*.35)*r*EO(Math.min(1,u*2.2));P0.push([x+C(a)*k,y+S(a)*k])}pl(P0,col,'#e8683f',7);el(x,y,r*.28*(1-u),r*.28*(1-u),'#fff');RAW=q;c.restore()};
function streaks(p,u,t,d){c.save();const q=RAW;RAW=!LN()&&FILM.style!='silhouette';for(let i=0;i<13;i++){const y=-30-i*42+S(t*31+i*3)*10,l=(150+R(i+Math.floor(t*24))*280)*u,x0=p.x-d*(40+R(i+5)*50);c.globalAlpha=.5*u*(1-Math.abs(i-6)/12);ln([[x0,y],[x0-d*l,y]],i%3?'#ffffff':'#bfe6ff',4+R(i)*6)}for(let i=0;i<7;i++){const k=(t*2.6+i/7)%1;c.globalAlpha=.5*u*(1-k);el(p.x-d*(50+k*260),-10-k*46-R(i)*20,16+k*38,13+k*28,'#e6dccb')}RAW=q;c.restore()}
function aura(p,u,t,col){const h=-headY()+90;c.save();const q=RAW;RAW=!LN()&&FILM.style!='silhouette';glow(p.x,-h*.5,h*.95,col,.55*u);for(let k=0;k<2;k++){const w=(k?96:142)*u,P0=[];for(let i=0;i<=16;i++){const v=i/16,a=PI*v,f=i%2?1+.22*S(t*14+i*2.1):.86;P0.push([p.x+C(a)*w*f*(1.05-.2*S(a)),6-S(a)*h*(k?.92:1.08)*f])}c.globalAlpha=(k?.42:.30)*u;c.fillStyle=k?'#ffffff':col;c.fill(pathOf(P0))}for(let i=0;i<16;i++){const v=(t*(.7+R(i)*.7)+R(i+9))%1;c.globalAlpha=(1-v)*u;const X=p.x+(R(i+3)-.5)*320;ln([[X,-v*h*1.1],[X,-v*h*1.1-22]],i%2?'#fff':col,5)}for(let i=0;i<6;i++){c.globalAlpha=.8*u;const a=R(i+Math.floor(t*12))*PI,X=p.x+C(a)*150,Y=-S(a)*h*.8;ln([[X,Y],[X+18,Y-22],[X+6,Y-30],[X+26,Y-58]],'#fff',4)}RAW=q;c.restore()}
Object.assign(POSE,{
 spin(p,u,t,a,A,d){const n=ES(P(t,a.a+.05,Math.max(a.a+.7,Math.min(a.b,a.a+1.5))));p.spin=2*PI*n*d;p.spinB=2*PI*ES(P(t,a.a,Math.max(a.a+.65,Math.min(a.b,a.a+1.4))))*d;const k=S(n*PI);p.lag=CL(p.lag-d*70*k,-88,88);setH(p,0,p.x-130*k-40,-hipY(p)-60-60*k,k);setH(p,1,p.x+130*k+40,-hipY(p)-60-60*k,k);p.hip-=6*k},
 turn(p,u,t,a,A,d){if(a.dir=='back'){const n=e(t,a.a+.06,a.a+.80)*(1-e(t,a.b-.35,a.b+.05)),m=e(t,a.a+.34,a.a+1.12)*(1-e(t,a.b-.2,a.b+.25));p.spin=(PI*.96*d-p.turn*p.yawS)*n;p.spinB=(PI*.96*d-p.byaw)*m;p.lag=CL(p.lag-d*46*S(n*PI)-d*24*S(m*PI),-88,88)}else if(a.dir=='camera'){const n=e(t,a.a+.06,a.a+.66)*(1-e(t,a.b-.3,a.b+.05)),m=e(t,a.a+.34,a.a+1.02)*(1-e(t,a.b-.2,a.b+.2));p.turn=lerp(p.turn,0,n);p.byaw=lerp(p.byaw,0,m);p.look=[lerp(p.look[0],0,e(t,a.a-.08,a.a+.2)),0];p.lag=CL(p.lag+d*22*S(m*PI),-88,88)}},
 punch(p,u,t,a,A,d){const T=(t-a.a)%1.1,w=winU(T,0,.34,.2,.06),h=winU(T,.30,.72,.07,.3);setH(p,0,p.x+d*60,-hipY(p)-150,u);setH(p,1,p.x+d*(70-110*w+150*h),-hipY(p)-(140-10*w),u);p.fist=[1,1];p.lean+=d*u*(-.16*w+.26*h);p.byaw+=d*(-.5*w+.5*h)*u;p.feet=[[p.x-d*62,0,0],[p.x+d*(48+30*h),0,0]].map((f,i)=>f.map((v,j)=>lerp(p.feet[i][j]||0,v,u)));p.hip-=20*u;Object.assign(p.eye,{ang:1.1,brow:-.4,open:.85});p.mouth={w:15,open:.45*h,c:-.3};p.fxs.push(()=>burst(p.x+d*262,-hipY(p)-140*md().tor,96,P(T,.34,.66)))},
 kick(p,u,t,a,A,d){const T=(t-a.a)%1.3,w=winU(T,0,.4,.2,.1),h=winU(T,.36,.86,.09,.3);p.lean-=d*.34*h*u;p.feet[1]=[lerp(p.feet[1][0],p.x+d*(40+175*h),u),lerp(0,-60*w-225*h*md().leg,u),-.9*h*u];p.feet[0]=[lerp(p.feet[0][0],p.x-d*8,u),0,0];setH(p,0,p.x-d*110,-hipY(p)-110,u);setH(p,1,p.x+d*70,-hipY(p)-140,u);p.fist=[1,1];Object.assign(p.eye,{ang:1,brow:-.3});p.fxs.push(()=>burst(p.x+d*262,-245*md().leg,100,P(T,.42,.76)))},
 power(p,u,t,a,A,d){setH(p,0,p.x-d*104,-hipY(p)-38,u);setH(p,1,p.x+d*108,-hipY(p)-38,u);p.fist=[1,1];p.hip-=22*u;p.feet=[[p.x-d*66,0,0],[p.x+d*66,0,0]].map((f,i)=>f.map((v,j)=>lerp(p.feet[i][j]||0,v,u)));p.x+=S(t*47)*2.2*u;p.lag=CL(p.lag+S(t*9)*10,-70,70);p.tilt-=.08*d*u;Object.assign(p.eye,{ang:1.1,brow:-.3});p.mouth={w:17,open:.6*u};const f=()=>aura(p,u,t,A.L.aura||'#5fd0ff');f.back=1;p.fxs.push(f);lit(p.x*A.s,-300*A.s,700*A.s,A.L.aura||'#5fd0ff',.9*u)},
 dance(p,u,t,a,A,d){const q=S(t*6),z=C(t*6);p.x+=q*20*u;p.lean+=q*.12*u;p.byaw+=q*.5*u;p.hip-=Math.abs(z)*20*u;p.tilt-=q*.14*u;setH(p,0,p.x-d*(110+20*z),-hipY(p)-150-90*q,u);setH(p,1,p.x+d*(110-20*z),-hipY(p)-150+90*q,u);p.feet=p.feet.map((f,i)=>[f[0]+(i?18:-18)*u,f[1]-Math.max(0,i?q:-q)*34*u,f[2]]);p.mouth=mixo(p.mouth,{w:21,c:1.4},u);p.grip=['open','open']},
 shrug(p,u,t,a,A,d){setH(p,0,p.x-d*122,-hipY(p)-104,u);setH(p,1,p.x+d*122,-hipY(p)-104,u);p.bend=[-1,1];p.grip=['open','open'];p.tilt+=.13*d*u;p.eye.brow=lerp(p.eye.brow,1,u);p.mouth.c=lerp(p.mouth.c,-.6,u);p.hip+=5*u},
 facepalm(p,u,t,a,A,d){setH(p,1,p.x+d*34,-hipY(p)-214,u);p.tilt+=.2*d*u;p.lean+=.06*d*u;p.eye.open*=1-u;p.grip=[0,'open'];p.mouth.c=lerp(p.mouth.c,-.8,u);p.turn*=1-.4*u},
 crossarms(p,u,t,a,A,d){setH(p,0,p.x+d*58,-hipY(p)-104,u);setH(p,1,p.x-d*26,-hipY(p)-92,u);p.bend=[1,1];p.fist=[u>.5,u>.5];p.lean-=.04*d*u},
 hips(p,u,t,a,A,d){setH(p,0,p.x-d*50*md().w,-hipY(p)-14,u);setH(p,1,p.x+d*50*md().w,-hipY(p)-14,u);p.bend=[1,-1];p.fist=[1,1];p.lean-=.03*d*u},
 salute(p,u,t,a,A,d){setH(p,1,p.x+d*62,-hipY(p)-248,u);p.grip=[0,'open'];p.byaw*=1-u*.6;p.turn*=1-u*.5;p.lean*=1-u},
 stumble(p,u,t,a,A,d){const q=S(P(t,a.a,Math.min(a.b,a.a+1))*PI);p.lean+=.5*d*q;setH(p,0,p.x+d*130,-hipY(p)-150+S(t*22)*40,q);setH(p,1,p.x-d*110,-hipY(p)-190-S(t*22)*40,q);p.feet[1]=[p.feet[1][0]-d*60*q,-60*q,-.5*q];p.eye=mixo(p.eye,EMO.scared.eye,q);p.mouth={w:13,open:.6*q}},
 stretch(p,u,t,a,A,d){setH(p,0,p.x-d*48,-hipY(p)-330,u);setH(p,1,p.x+d*56,-hipY(p)-330,u);p.lean-=.09*d*u;p.eye.open*=1-.8*u;p.mouth={w:12,open:.6*u};p.hip+=6*u},
 wink(p,u,t,a,A,d){p.eye.wink=u>.4;p.tilt+=.12*d*u;p.mouth=mixo(p.mouth,{w:20,c:1.5},u);p.turn*=1-.6*u},
 laugh(p,u,t,a,A,d){const q=Math.abs(S(t*11));p.eye.open*=1-.95*u;p.eye.brow=.7;p.mouth={w:22,c:1.5,open:(.5+.4*q)*u};p.lean-=.08*d*u*q;p.hip-=7*q*u;p.tilt-=.1*d*u;setH(p,0,p.x+d*30,-hipY(p)-58,u)},
 sigh(p,u,t,a,A,d){p.hip-=9*u;p.lean+=.07*d*u;p.tilt+=.18*d*u;p.look[1]=lerp(p.look[1],.8,u);p.eye.open*=1-.45*u;p.mouth={w:10,open:.22*u,c:-.5}},
 hug(p,u,t,a,A,d){setH(p,0,p.x+d*128,-hipY(p)-140,u);setH(p,1,p.x+d*140,-hipY(p)-96,u);p.lean+=.12*d*u;p.eye.open*=1-.9*u;p.mouth=mixo(p.mouth,{w:19,c:1.3},u)},
 sneak(p,u,t,a,A,d){p.hip-=46*u;p.lean+=.3*d*u;setH(p,0,p.x+d*70,-hipY(p)-120,u);setH(p,1,p.x+d*104,-hipY(p)-142,u);p.look=[S(t*2.2)*.9,0]}});
POSE.point=(f=>(p,u,...q)=>{f(p,u,...q);if(u>.4)p.grip=[0,'point']})(POSE.point);POSE.wave=(f=>(p,u,...q)=>{f(p,u,...q);p.grip=[0,'open']})(POSE.wave);POSE.scared=(f=>(p,u,...q)=>{f(p,u,...q);p.grip=['open','open']})(POSE.scared);
const hipY=p=>p.hip-(p.gy||0);
const HK={bread:.40,halves:.40,cheese:.5};/* الرغيف في اليد بحجمه على الرف */
const heldOf=(n,u,i,t)=>({i,fn:(x,y,d)=>{if(PROPS[n])at(x,y,0,(HK[n]||.62)*u,()=>{c.scale(d,1);c.translate(0,HOLD[n]??60);PROPS[n](t)})}});
/* حيوانات بأربع قوائم وطيور وروبوت */
const BEASTS={cat:{h:86,len:150,r:44,n:34,hd:44,col:'#c9803f',ear:'tri',tail:'long'},dog:{h:120,len:190,r:54,n:60,hd:50,col:'#a9743f',ear:'flop',tail:'up',sn:26},wolf:{h:150,len:230,r:62,n:70,hd:56,col:'#7c8494',ear:'tri',tail:'bush',sn:40},fox:{h:104,len:180,r:44,n:52,hd:46,col:'#e07b35',ear:'tri',tail:'bush',sn:34},lion:{h:150,len:250,r:76,n:70,hd:70,col:'#d9a24a',ear:'round',tail:'tuft',mane:'#8a4b22',sn:26},horse:{h:240,len:300,r:86,n:190,hd:58,col:'#7a4a34',ear:'tri',tail:'hair',mane:'#2a1a20',sn:60},camel:{h:260,len:280,r:84,n:190,hd:54,col:'#cfa05e',ear:'round',tail:'tuft',hump:1,sn:54},sheep:{h:104,len:170,r:76,n:40,hd:42,col:'#f4ede0',ear:'flop',tail:'none',wool:1,face:'#4a3a42',sn:22},cow:{h:170,len:270,r:90,n:70,hd:62,col:'#f1e9df',ear:'flop',tail:'tuft',spots:'#4a3038',sn:44},elephant:{h:220,len:330,r:140,n:60,hd:110,col:'#8d95a8',ear:'big',tail:'tuft',trunk:1},dino:{h:210,len:320,r:110,n:200,hd:76,col:'#6aa35c',ear:'none',tail:'thick',sn:60}};
function beast(A,x,v,t,run,env){if(TM.dim>.3)lit(x*A.s,-190*A.s,430*A.s,'#d5dcff',.34);const k=A.kind;if(k=='robot')return robot(A,x,v,t,env);if(k=='bird')return bird(A,x,v,t);
 const B={...BEASTS[k]||BEASTS.cat},col=A.L.color||B.col,c2=shade(col,-.28),d=K(t,A.dk)>=0?1:-1,D=B.h*(1.5+run),w=ES(CL(Math.abs(v)/80)),ph=((x-A.x0)*d/D%1+1)%1,gal=run>.4&&B.h>=100?run:0,bob=Math.abs(S(ph*2*PI))*(8+14*gal)*w+S(t*2)*1.5;
 const act=A.acts.find(a=>t>=a.a&&t<=a.b)||{},sleep=act.do=='sleep'||act.do=='sit'?winU(t,act.a,act.b):0,hh=(B.h)*(1-.55*sleep)+bob,emo=A.emo(t);
 c.save();c.translate(x,0);c.scale(d,1);c.save();c.globalAlpha*=.3;el(0,4,B.len*.62,14,'#0b0714');c.restore();/* العدو: الخلفيتان ثم الأماميتان، والجسم يتأرجح معهما */const rock=S(ph*2*PI+.9)*.07*gal*w;const L=B.len/2;
 const leg=(px,o,f)=>{const go=gal>.5?({0:.5,.5:.6,.75:0,.25:.1})[o]:o,fl=lerp(.5,.32,gal),q=(ph+go)%1,A0=D*fl/2;let ox,oy=0;if(q<fl)ox=lerp(A0,-A0,q/fl);else{const u=(q-fl)/(1-fl);ox=lerp(-A0,A0,ES(u));oy=-B.h*lerp(.24,.36,gal)*S(u*PI)}const F=[px+ox*w,oy*w],a=[px,-hh+B.r*.2+px*rock],[j,b]=ik(a,[F[0],F[1]-8],B.h*.505,B.h*.51,o==.5||o==.25?1:-1);limb(a,j,b,B.r*(k=='horse'?.36:.42),f?col:c2,c2);k=='horse'?pl([[F[0]-15,F[1]-26],[F[0]+13,F[1]-26],[F[0]+24,F[1]],[F[0]-17,F[1]]],'#2a1a20',INK,5):el(F[0]+6,F[1]-8,B.r*.3,11,B.face||c2,INK,5)};
 const T=t*3,tx=-L-B.r*.4,ty=-hh-B.r*.5;
 if(B.tail=='thick')cv([[-L+20,ty-40],[tx-120,ty+30+S(T)*16],[tx-230,ty+110+S(T)*30],[tx-90,ty+90],[-L+20,ty+90]],col,INK,9);else if(B.tail!='none'){const up=B.tail=='up'?-90:B.tail=='long'?-100:60;c.beginPath();c.moveTo(-L,ty);c.quadraticCurveTo(tx-50,ty+up*.3,tx-30+S(T)*18,ty+up);if(B.tail=='bush'||B.tail=='hair'){fs(null,INK,B.r*.72);fs(null,B.mane||col,B.r*.5)}else{fs(null,INK,24);fs(null,col,13)}if(B.tail=='tuft')el(tx-30+S(T)*18,ty+up,14,18,B.mane||c2,INK,5)}
 leg(L*.72,.5,0);leg(-L*.72,.25,0);
 if(B.hump)cv([[-70,-hh-B.r*.5],[-30,-hh-B.r-80],[30,-hh-B.r-80],[70,-hh-B.r*.5]],col,INK,9);
 if(B.wool)for(let i=0;i<12;i++){const a=i/12*2*PI;el(C(a)*L*.86,-hh+S(a)*B.r*.7,B.r*.5,B.r*.46,col,INK,8)}
 cv([[-L-B.r*.5,-hh],[-L,-hh-B.r],[L,-hh-B.r*1.02],[L+B.r*.5,-hh-B.r*.1],[L,-hh+B.r*.75],[-L,-hh+B.r*.75]],col,B.wool?null:INK,10);
 if(B.spots)for(const q of[[-60,-30,40,28],[40,-46,34,22],[0,20,28,18]])el(q[0],-hh+q[1],q[2],q[3],B.spots);
 leg(L*.86,0,1);leg(-L*.58,.75,1);
 const look=act.do=='look'&&act.dir=='up'?-.4:0,na=(k=='horse'?-.86+.3*gal:-.95+.2*gal)+rock+S(t*1.1)*.04+look*.3+w*.1*S(ph*4*PI)+sleep*.9,hx=L+C(na)*B.n,hy=-hh-B.r*.5+S(na)*B.n;
 if(B.mane&&k=='lion')el(hx-4,hy,B.hd*1.55,B.hd*1.6,B.mane,INK,9);
 if(k=='horse'){horseHead(A,B,L,hh,hx,hy,na,col,c2,t,act,env,emo,sleep);c.restore();return}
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
/* رقبة تتسع نحو الصدر، ورأس طويل بفك وخطم، وعرف على ظهر الرقبة */
function horseHead(A,B,L,hh,hx,hy,na,col,c2,t,act,env,emo,sleep){const r=B.r,nx=-S(na),ny=C(na),P0=(u,w)=>[lerp(L-r*.35,hx,u)+nx*w,lerp(-hh-r*.25,hy,u)+ny*w],w=S(t*3)*7;
 cv([P0(-.12,-r*.62),P0(.45,-r*.46),P0(1.02,-r*.36),P0(1.06,r*.22),P0(.5,r*.42),P0(-.05,r*.86)],col,INK,9);cv([P0(-.2,-r*.5),P0(.3,-r*.2),P0(.32,r*.3),P0(-.06,r*.7),P0(-.4,r*.3)],col);
 cv([P0(1.1,-r*.42),P0(.7,-r*.74+w),P0(.25,-r*.86-w),P0(-.12,-r*.72),P0(.12,-r*.42),P0(.55,-r*.24),P0(1.02,-r*.14)],B.mane,INK,7);
 at(hx,hy,.52+na*.25+.1+S(t*.8)*.03+sleep*.5+(act.do=='look'&&act.dir=='up'?-.35:0),1,()=>{const ear=(x,f)=>pl([[x-13,-30],[x+3,-82],[x+17,-28]],f,INK,6);ear(-20,c2);
  const ho=Math.max(0,env*(A.d.speaks||act.do=='talk'?1:0),act.do=='roar'||act.do=='shout'?.9:0);if(ho>.05)cv([[56,30],[132,24+ho*20],[120,50+ho*26],[60,48]],'#5b1e33',INK,6);
  cv([[-46,-8],[-30,-46],[14,-46],[70,-22],[138,-8],[156,14],[146,38],[104,38],[52,40],[14,54],[-30,42]],col,INK,9);cv([[104,-14],[140,-8],[153,14],[144,34],[106,34],[96,10]],shade(col,-.2));
  el(140,6,6,8,'#2a1a20');ln([[150,26],[122,26],[104,22]],INK,4);ear(4,col);cv([[-26,-54],[6,-50],[36,-26],[14,-22],[-20,-36]],B.mane,INK,5);
  if(FILM.style=='silhouette')return;if((t+A.bo)%4<.12||sleep>.6)ln([[22,-12],[44,-10]],INK,6);else{el(33,-11,12,14,'#fffdf5',INK,5);el(36,-10,7,9,'#2a1a20')}if(emo=='angry'||emo=='determined')ln([[18,-34],[48,-24]],INK,7);if(emo=='sad'||emo=='scared')ln([[18,-24],[46,-34]],INK,6)})}
function bird(A,x,v,t){const col=A.L.color||'#5fa3c4',d=K(t,A.dk)>=0?1:-1,f=S(t*(Math.abs(v)>20?13:7)),y=-520+S(t*1.4)*30;at(x,y,0,1,()=>{c.scale(d,1);cv([[-60,0],[-110,-20],[-116,24],[-56,20]],shade(col,-.25),INK,7);cv([[-10,-6],[-50,-20-f*90],[-86,-16-f*120],[-36,14]],shade(col,-.25),INK,7);cv([[-66,4],[-20,-38],[46,-34],[70,0],[30,34],[-30,34]],col,INK,9);el(56,-26,32,30,col,INK,8);pl([[84,-30],[116,-18],[84,-12]],'#ffcf57',INK,6);el(64,-32,8,10,'#fffdf5',INK,3);el(67,-31,4,5,'#2a1a20');cv([[10,-6],[-24,-14-f*96],[-60,-6-f*130],[-14,18]],col,INK,8)})}
function robot(A,x,v,t,env){/* انطفأ: لا ضوء ولا نبض ولا تمايل */const off=A.acts.reduce((m,a)=>a.do=='sleep'?Math.max(m,a.a<.3?1:winU(t,a.a,a.b,.7,.3)):m,0),col=A.L.color||'#8fb7c9',d=K(t,A.dk),w=CL(Math.abs(v)/80),b=S(t*2.2)*6*(1-off)-Math.abs(S(x*.03))*10*w;c.save();c.globalAlpha*=.3;el(x,4,96,13,'#0b0714');c.restore();at(x,b,0,1,()=>{for(const q of[-1,1]){const l=S(x*.03+(q>0?PI:0))*46*w;limb([q*34,-150],[q*36+l*.4,-84],[q*36+l,-22],26,'#5d6b80','#46526a');box(q*36+l-34+d*8,-28,68,28,'#46526a',10,INK,7)}
 for(const q of[-1,1]){const wv=A.acts.find(a=>['wave','cheer','point','raise'].includes(a.do)&&t>=a.a&&t<=a.b),u=wv&&(q==Math.sign(d)||wv.do=='cheer')?winU(t,wv.a,wv.b):0;const h=[q*lerp(118,130+S(t*10)*20,u),lerp(-190+S(t*2+q)*8,-470,u)],[j,p]=ik([q*82,-310],h,84,84,-q);limb([q*82,-310],j,p,24,'#5d6b80','#46526a');el(p[0],p[1],22,22,'#ffcf57',INK,7)}
 box(-88,-352,176,206,col,30,INK,11);box(-54,-306,108,74,'#22304a',12,INK,6);RAW=FILM.style!='silhouette'&&!LN();for(let i=0;i<5;i++){const h=4+(6+40*Math.abs(S(t*5+i*1.3))*(.3+env))*(1-off);box(-42+i*18,-238-h,11,h,'#3fc1b8',2)}RAW=false;limb([0,-352],[0,-366],[0,-382],24,'#5d6b80','#46526a');box(-98+d*6,-520,196,146,shade(col,.2),40,INK,11);box(-76+d*16,-498,152,96,'#1a2238',26,INK,6);const em=A.emo(t);if(FILM.style!='silhouette'){RAW=true;const bl=(t%3.4)<.1;for(const q of[-1,1])if(off>.02)el(q*34+d*18,-456,15,lerp(17,2.5,off),mixc('#7ff0e4','#2c3c55',off));else if(em=='happy')cv([[q*34+d*18-16,-448],[q*34+d*18,-470],[q*34+d*18+16,-448]],null,'#7ff0e4',9,false);else el(q*34+d*18,-456,13,bl?2:em=='scared'||em=='surprised'?22:17,'#7ff0e4');if(env>.05&&A.d.speaks)el(d*18,-420,18,3+env*11,'#7ff0e4');RAW=false}ln([[0,-520],[0,-560]],INK,8);el(0,-568,13,13,off>.5?'#4a5568':S(t*4)>0?'#ff6b57':'#ffcf57',INK,6)})}
