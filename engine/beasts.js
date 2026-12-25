/* حيوانات بمفاصل حقيقية: صور رسم مأخوذة من مجسمات متحركة، والخطوة مربوطة بالمسافة فلا تنزلق القدم. العين والفم والمشاعر نرسمها نحن فوقها. */
const CELOK=new Set(['cartoon','anime','cinematic','storybook','comic','documentary','paper','chibi','clay','noir']),HAND=new Set(Object.keys(BEASTS));
/* طول الخطوة منسوباً إلى طول الحيوان */
const STEP={horse:[.8,1.9],donkey:[.75,1.2],zebra:[.8,1.9],cow:[.8,1.9],sheep:[.8,2.1],pig:[.8,2],deer:[1.25,1.9],fox:[.95,2.6],chicken:[.55,.9],rabbit:[1.3,2.6],turtle:[.45,.6],frog:[2.2,2.6],snake:[.6,.9],crocodile:[1.5,2],spider:[1.1,1.6],dino:[.75,1.1],triceratops:[.8,1.2],longneck:[.4,.7]};
const SWIM=new Set(['whale','shark','dolphin','fish']),FLYER=new Set(['bat','crow']),TINT={};
function readyBeasts(F){FILM.beasts=F.beasts||{};for(const k in FILM.beasts){const m=FILM.beasts[k];if(IMG['beast:'+k]&&(CELOK.has(FILM.style)||!HAND.has(k)))BEASTS[k]={...BEASTS[k],h:m.tall*.62,r:m.tall*.18,n:m.tall*.2,len:BEASTS[k]?.len||m.tall}}}
const celOf=k=>FILM.beasts?.[k]&&IMG['beast:'+k]&&(!HAND.has(k)||CELOK.has(FILM.style)||SHF_())?FILM.beasts[k]:null;
let SHPASS='';const SHF_=()=>NOSHADOW&&CELOK.has(SHPASS);
/* لون يطلبه المخرج: يتغير اللون ويبقى الظل والحبر */
function celSheet(k,col,flat){const im=IMG['beast:'+k];if(!col&&!flat)return im;const id=k+(flat||col);if(TINT[id])return TINT[id];const q=mk(im.width,im.height),x=q.getContext('2d');x.drawImage(im,0,0);const f=(op,s,a)=>{x.globalCompositeOperation=op;x.globalAlpha=a;x.fillStyle=s;x.fillRect(0,0,q.width,q.height)};
 if(flat)f('source-in',flat,1);else{const n=[1,3,5].map(i=>parseInt(col.slice(i,i+2),16)),l=(n[0]*.3+n[1]*.59+n[2]*.11)/255;f('color',col,.8);if(l>.62)f('screen','#ffffff',(l-.45)*.9);if(l<.26)f('multiply','#4a4650',.85);x.globalCompositeOperation='destination-in';x.globalAlpha=1;x.drawImage(im,0,0)}return TINT[id]=q}
function celBeast(A,m,x,v,t,run,env){const k=A.kind,TK=K(t,A.dk),d=TK>=0?1:-1,w=CL(Math.abs(v)/60),act=A.acts.find(a=>t>=a.a&&t<=a.b)||{},emo=A.emo(t),lie=['sleep','fall'].includes(act.do)?winU(t,act.a,act.b,.25,.3):0,C9=m.clips,swim=SWIM.has(k),fly=FLYER.has(k)&&(k=='bat'||w>.15||A.d.y>30||act.do=='fly');
 let cn='idle',ph=0,lift=0,rot=0,sx=1,sy=1;const loop=(q,sp=1)=>{const u=t*sp+A.bo;return q.pp?1-Math.abs(u/q.dur%2-1):u/q.dur%1};
 if(swim){cn='swim';ph=loop(C9.swim,.8+w*.9);lift=70+S(t*1.1+A.bo)*14;rot=S(t*1.1+A.bo+1.2)*.03}
 else if(fly){cn='fly';ph=loop(C9.fly,1.5);lift=k=='bat'?230+S(t*2.3+A.bo)*26:w>.15?210+S(t*2+A.bo)*18:0}
 else if(lie>.5&&C9.sleep){cn='sleep'}
 else if(w>.12){cn=run>.4&&C9.run?'run':C9.walk?'walk':'run';if(!C9[cn])cn=C9.jump?'jump':'idle';const s=(STEP[k]||[.8,1.6])[run>.4?1:0]*m.tall;ph=((x-A.x0)*d/s%1+1)%1;if(k=='frog'){lift=0}}
 else if(['jump','dodge','cheer','dance'].includes(act.do)){if(C9.jump){cn='jump';ph=((t-act.a)/C9.jump.dur)%1}else lift=Math.abs(S((t-act.a)*6))*m.tall*.16}
 else if(['roar','punch','kick','cry'].includes(act.do)&&(C9.attack||C9.howl)){cn=C9.attack?'attack':'howl';ph=((t-act.a)/C9[cn].dur)%1}
 else if(act.do=='eat'||act.do=='bow'||act.do=='dig'){if(C9.eat){cn='eat';ph=loop(C9.eat)}else rot=.07}
 else if(act.do=='sit'&&C9.sit){cn='sit';ph=loop(C9.sit)}
 else if(C9.idle){ph=k=='donkey'||k=='turtle'?0:loop(C9.idle)}
 if(cn=='idle'&&!C9.idle)cn=Object.keys(C9)[0];const q=C9[cn],ho=Math.max(0,env*(A.d.speaks||act.do=='talk'?1:0),act.do=='roar'?.9:0);
 if(['shake','scared'].includes(act.do)||emo=='scared')rot+=S(t*31)*.008;if(cn!='run'&&cn!='sleep'){sy=1+.008*S(t*2.1+A.bo);rot-=ho*.035*S(t*7)}if(lie>.5&&!C9.sleep){sy=.72;sx=1.06}
 if(TM.dim>.3)lit(x*A.s,-m.tall*.5*A.s,430*A.s,'#ffe8cc',.46);
 const i=q.i+Math.min(q.n-1,Math.floor(ph*q.n)),dh=m.tall/m.hi,dw=dh*m.w/m.h,ox=m.ox*dw,oy=m.oy*dh,sil=FILM.style=='silhouette',im=celSheet(k,sil?null:A.L.color,sil?SIL[DEPTH]:null);
 c.save();c.translate(x,0);if(!NOSHADOW&&!sil&&!swim){c.save();c.globalAlpha*=lift>60?.16:.3;const RW=RAW;RAW=true;el(0,4,dw*(lie>.5?.4:.33),Math.max(5,m.tall*.045),'#0b0714');RAW=RW;c.restore()}
 c.translate(0,-lift);c.scale(d*Math.max(.35,Math.min(1,Math.abs(TK)*1.15))*sx,sy);c.rotate(rot);c.imageSmoothingQuality='high';c.drawImage(im,(i%m.cols)*m.w,Math.floor(i/m.cols)*m.h,m.w,m.h,-ox,-oy,dw,dh);
 const P9=q.p[Math.min(q.p.length-1,i-q.i)]||[];if(!sil&&!NOSHADOW&&P9.length)m.pts.forEach((n,j)=>{const X=P9[j*2]*dw-ox,Y=P9[j*2+1]*dh-oy,r=m.er*dw*.84;
  if(n=='mouth'){if(ho>.06&&cn!='sleep'&&k!='chicken')cv([[X-r*2,Y-r*.1],[X-r*.7,Y+r*.02],[X+r*.05,Y-r*.1],[X-r*.4,Y+r*(.1+.75*ho)],[X-r*1.4,Y+r*(.1+.7*ho)]],'#6b2036',INK,Math.max(1.6,r*.2));return}
  const bl=(t+A.bo)%4.1<.12||cn=='sleep'||emo=='tired'&&(t+A.bo)%2.4<.5,lw=Math.max(2.4,r*.3),wide=emo=='scared'||emo=='surprised'?1.22:1;
  if(bl)ln([[X-r*.9,Y],[X,Y+r*.35],[X+r*.9,Y]],INK,lw);else{el(X,Y,r*wide,r*1.18*wide,'#fffdf5',INK,lw*.8);el(X+r*.26,Y+r*.06,r*.56,r*.74,'#2a1a20');el(X+r*.42,Y-r*.3,r*.2,r*.22,'#ffffff')}
  if(['angry','determined'].includes(emo))ln([[X-r*1.15,Y-r*1.9],[X+r*1.2,Y-r*1.05]],INK,lw*1.2);if(['sad','worried','cry','scared'].includes(emo))ln([[X-r*1.15,Y-r*1.1],[X+r*1.1,Y-r*1.95]],INK,lw*1.1)});
 c.restore()}
beast=(f=>(A,x,v,t,run,env)=>{const m=celOf(A.kind);m?celBeast(A,m,x,v,t,run,env):f(A,x,v,t,run,env)})(beast);
castShadows=(f=>(...a)=>{SHPASS=FILM.style;try{return f(...a)}finally{SHPASS=''}})(castShadows);
/* أسلوب الأنمي: الرسمة تثبت إطارين (12 رسمة في الثانية) والمكان ينساب، واستعداد قبل الضربة، وأثر خلفها */
const SNAP=new Set(['punch','kick','dash','raise','jump','spin','power','throw','dodge']);let SMEAR=false;
Actor.prototype.draw=(f=>function(t,env,film){if(FILM.style!='anime'&&SHPASS!='anime')return f.call(this,t,env,film);const q=Math.floor(t*12+1e-6)/12,dx=(this.X(t)-this.X(q))*this.s;
 const go=T=>{c.save();c.translate(dx,0);f.call(this,T,env,film);c.restore()};
 if(!NOSHADOW&&!SMEAR&&this.acts.some(a=>SNAP.has(a.do)&&t>a.a+.04&&t<a.a+.26)){SMEAR=true;c.save();for(const[b,a]of[[2,.14],[1,.26]]){c.globalAlpha=a;go(Math.max(0,q-b/12))}c.restore();SMEAR=false}
 const pre=this.acts.find(a=>SNAP.has(a.do)&&t>a.a-.26&&t<a.a);if(pre){const u=S(P(t,pre.a-.26,pre.a)*PI/2),x=this.wx(q);c.save();c.translate(x,0);c.transform(1+.035*u,0,(K(t,this.dk)>=0?1:-1)*.05*u,1-.07*u,0,0);c.translate(-x,0);go(q);c.restore()}else go(q)})(Actor.prototype.draw);
/* إطار الصدمة: لونان فقط لإطارين، مرة واحدة في الفيلم */
FX.sakuga=(t,p,q)=>{const u=t-(q.a??0);if(u<0||u>=2/24)return;const inv=u>=1/24,im=c.canvas,k=mk(W,H),x=k.getContext('2d');x.filter='grayscale(1) contrast(9)'+(inv?' invert(1)':'');x.drawImage(im,0,0);c.globalAlpha=1;c.drawImage(k,0,0);const X=W*(q.x??50)/100,Y=H*.52,M=Math.max(W,H);for(let i=0;i<46;i++){const a=R(i)*2*PI,w=.004+R(i+8)*.014,r=M*(.3+.16*R(i+4));pl([[X+C(a-w)*M,Y+S(a-w)*M],[X+C(a+w)*M,Y+S(a+w)*M],[X+C(a)*r,Y+S(a)*r]],inv?'#f6f3ee':'#101628')}};ONCE.add('sakuga');
