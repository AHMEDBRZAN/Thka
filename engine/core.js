/* أساس الرسم: رياضيات، أدوات رسم، وتحويل الألوان حسب نمط الفيلم. كل شيء دالة في الزمن فقط. */
const PI=Math.PI,S=Math.sin,C=Math.cos;
const CL=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),lerp=(a,b,x)=>a+(b-a)*x,ES=x=>x*x*(3-2*x),EO=x=>1-Math.pow(1-x,3);
const P=(t,a,b)=>CL((t-a)/Math.max(1e-6,b-a)),e=(t,a,b)=>ES(P(t,a,b));
const BACK=x=>1+2.2*Math.pow(x-1,3)+1.2*Math.pow(x-1,2);
const R=i=>{const x=S(i*127.1+11.3)*43758.5453;return x-Math.floor(x)};
const winU=(t,a,b,i=.28,o=.28)=>e(t,a,a+i)*(1-e(t,b-o,b));
function K(t,k){if(!k.length)return 0;if(t<=k[0][0])return k[0][1];for(let i=1;i<k.length;i++)if(t<k[i][0]){const u=ES(P(t,k[i-1][0],k[i][0])),a=k[i-1][1],b=k[i][1];return Array.isArray(a)?a.map((v,j)=>lerp(v,b[j],u)):lerp(a,b,u)}return k[k.length-1][1]}
let W=1920,H=1080,c=null,INK='#251833',RAW=false,DEPTH=0;
const FILM={style:'cartoon',pal:{}};
const mk=(w,h)=>{const q=document.createElement('canvas');q.width=w;q.height=h;return q};
const hex=s=>{s=s.replace('#','');if(s.length==3)s=[...s].map(x=>x+x).join('');return[0,2,4].map(i=>parseInt(s.slice(i,i+2),16)||0)};
const rgba=(s,a)=>{const q=hex(s);return`rgba(${q[0]},${q[1]},${q[2]},${a})`};
const shade=(s,k)=>{if(!s||s[0]!='#')return s;const q=hex(s).map(v=>Math.round(k>0?lerp(v,255,k):v*(1+k)));return'#'+q.map(v=>CL(v,0,255).toString(16).padStart(2,'0')).join('')};
const mixc=(a,b,u)=>{const p=hex(a),q=hex(b);return'#'+p.map((v,i)=>Math.round(lerp(v,q[i],u)).toString(16).padStart(2,'0')).join('')};
/* أنماط الخطوط: كل لون يصير تعبئة داكنة وحافة مضيئة */
const warm=k=>{const q=hex(k);return q[0]>q[2]+12};
const LINE={chalk:{fill:()=>'#20413a',edge:k=>!k||k==INK?'#f4efdf':shade(k,.35),bg:'#20413a'},
 hologram:{fill:()=>'#04202f',edge:k=>!k||k==INK?'#7deaff':mixc('#4fd8ff',shade(k,.5),.22),bg:'#04202f'},
 blueprint:{fill:()=>'#143f86',edge:k=>!k||k==INK?'#e6efff':mixc('#cfe0ff',shade(k,.6),.15),bg:'#143f86'},
 neon:{fill:k=>k&&k[0]=='#'?mixc(k,'#140830',.80):'#140830',edge:k=>!k||k==INK?'#ff48c4':warm(k)?'#ff5ac8':'#36efff',bg:'#140830'}};
const LN=()=>LINE[FILM.style];
/* ظل الطبقات في نمط خيال الظل */
const SIL=['#160b1f','#3a1d3d','#6b3450','#a8556a'];
const tone=f=>{if(RAW||typeof f!='string')return f;if(FILM.style=='silhouette')return f[0]=='#'?SIL[DEPTH]:'rgba(0,0,0,0)';const n=LINE[FILM.style];if(n)return f[0]=='#'?n.fill(f):FILM.style=='neon'?f:'rgba(0,0,0,0)';return f};
const fs=(f,l,w=5)=>{const st=RAW?'':FILM.style;
 if(st=='silhouette'){c.fillStyle=SIL[DEPTH];c.strokeStyle=SIL[DEPTH];if(f)c.fill();if(l){c.lineWidth=w;c.lineJoin=c.lineCap='round';c.stroke()}return}
 if(LINE[st]){const n=LINE[st];if(f){c.fillStyle=typeof f=='string'?n.fill(f):n.bg;c.fill()}const k=l||f;if(k){c.strokeStyle=typeof k=='string'&&k[0]=='#'?n.edge(k):n.edge();c.lineWidth=l?Math.max(2,w*.6):2.5;c.lineJoin=c.lineCap='round';c.stroke()}return}
 if(f){c.fillStyle=f;c.fill()}
 if(l){if(st=='cinematic'&&l==INK){l='rgba(18,10,26,.6)';w*=.5}else if(st=='storybook'&&l==INK){l='#5a3a35';w*=.7}else if((st=='anime'||st=='documentary'||st=='chibi')&&l==INK)w*=.72;else if((st=='clay'||st=='paper')&&l==INK){l='rgba(40,22,30,.28)';w*=.5}
  c.strokeStyle=l;c.lineWidth=w;c.lineJoin='round';c.lineCap='round';c.stroke()}};
const box=(x,y,w,h,f,r=0,l,lw=5)=>{c.beginPath();c.roundRect(x,y,w,h,r);fs(f,l,lw)};
const el=(x,y,a,b,f,l,lw=5,r=0)=>{c.beginPath();c.ellipse(x,y,Math.max(.01,a),Math.max(.01,b),r,0,7);fs(f,l,lw)};
const pl=(p,f,l,lw=5,cl=true)=>{c.beginPath();p.forEach((q,i)=>c[i?'lineTo':'moveTo'](q[0],q[1]));if(cl)c.closePath();fs(f,l,lw)};
const ln=(p,l,w=5)=>pl(p,null,l,w,false);
const mid=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2];
const cv=(p,f,l,lw=5,cl=true)=>{const n=p.length;c.beginPath();if(cl){c.moveTo(...mid(p[n-1],p[0]));for(let i=0;i<n;i++)c.quadraticCurveTo(...p[i],...mid(p[i],p[(i+1)%n]));c.closePath()}else{c.moveTo(...p[0]);for(let i=1;i<n-1;i++)c.quadraticCurveTo(...p[i],...(i==n-2?p[n-1]:mid(p[i],p[i+1])))}fs(f,l,lw)};
const lg=(x0,y0,x1,y1,...s)=>{const g=c.createLinearGradient(x0,y0,x1,y1);s.forEach((q,i)=>g.addColorStop(i/(s.length-1),tone(q)));return g};
const at=(x,y,r,s,f)=>{c.save();c.translate(x,y);c.rotate(r);c.scale(s,s);f();c.restore()};
const glow=(x,y,r,col,a)=>{if(a<=0||r<=0)return;const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,rgba(col,a));g.addColorStop(.4,rgba(col,a*.35));g.addColorStop(1,rgba(col,0));c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)};
const isAr=s=>/[\u0600-\u06ff]/.test(s);
const font=(z,b=1)=>`${b?'800':'500'} ${z}px "Studio${b?'Bold':''}","DejaVu Sans",sans-serif`;
/* دفتر النصوص: مكان كل كلمة على الشاشة، يملؤه مدقق الكتابة وحده */
const AUD={on:false,g:'card',L:[]};
function audit_(s,x,y,z,w,al){if(!AUD.on||c.canvas.id!='k')return;const m=c.getTransform(),l=al=='right'?x-w:al=='left'?x:x-w/2,M9=c.measureText(s),up=M9.actualBoundingBoxAscent??z*.42,dn=M9.actualBoundingBoxDescent??z*.42,P9=[[l,y-up],[l+w,y-up],[l,y+dn],[l+w,y+dn]].map(([a,b])=>[m.a*a+m.c*b+m.e,m.b*a+m.d*b+m.f]),X=P9.map(p=>p[0]),Y=P9.map(p=>p[1]);AUD.L.push({s,g:AUD.g,a:c.globalAlpha,z:z*Math.hypot(m.a,m.b),x0:Math.min(...X),x1:Math.max(...X),y0:Math.min(...Y),y1:Math.max(...Y)})}
/* لوح خلف كلمة: يُقاس مع النصوص، فلا تلمسه كلمة أخرى ولا تخرج منه كلمته */
function plate_(own,x,y,w,h){if(!AUD.on||c.canvas.id!='k')return;const m=c.getTransform(),P9=[[x,y],[x+w,y],[x,y+h],[x+w,y+h]].map(([a,b])=>[m.a*a+m.c*b+m.e,m.b*a+m.d*b+m.f]),X=P9.map(p=>p[0]),Y=P9.map(p=>p[1]);AUD.L.push({plate:1,s:String(own),g:AUD.g,a:c.globalAlpha,z:99,x0:Math.min(...X),x1:Math.max(...X),y0:Math.min(...Y),y1:Math.max(...Y)})}
/* نص بحد خارجي داكن؛ يعيد القياس حتى لا يخرج عن العرض */
function txt(s,x,y,z,f,o={}){s=String(s);c.save();c.font=font(z,o.b??1);let w=c.measureText(s).width;if(o.max&&w>o.max){z*=o.max/w;c.font=font(z,o.b??1);w=o.max}
 c.textAlign=o.al||'center';c.textBaseline='middle';c.direction=isAr(s)?'rtl':'ltr';c.lineJoin='round';if(o.st){c.strokeStyle=o.st;c.lineWidth=z*(o.sw||.16);c.strokeText(s,x,y)}c.fillStyle=f;c.fillText(s,x,y);audit_(s,x,y,z,w,o.al);c.restore();return w}
/* يكسر الجملة إلى أسطر حسب العرض */
function wrap(s,z,max,b=1){c.font=font(z,b);const L=[];let q='';for(const w of String(s).split(/\s+/)){const n=q?q+' '+w:w;if(q&&c.measureText(n).width>max){L.push(q);q=w}else q=n}if(q)L.push(q);return L}
function para(s,x,y,z,f,o={}){let L=wrap(s,z,o.max,o.b);while(L.length>(o.lines||4)&&z>26){z*=.9;L=wrap(s,z,o.max,o.b)}const h=z*1.35;L.forEach((q,i)=>txt(q,x,y+(i-(L.length-1)/2)*h,z,f,{...o}));return{n:L.length,z,h:L.length*h}}
function ik(a,b,l1,l2,bend){let dx=b[0]-a[0],dy=b[1]-a[1],d=Math.hypot(dx,dy),m=l1+l2-.5;if(d>m){b=[a[0]+dx/d*m,a[1]+dy/d*m];dx=b[0]-a[0];dy=b[1]-a[1];d=m}d=Math.max(d,Math.abs(l1-l2)+1);const q=Math.acos(CL((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1)),g=Math.atan2(dy,dx)+bend*q;return[[a[0]+C(g)*l1,a[1]+S(g)*l1],b]}
function limb(a,j,b,w,col,sh){const p=()=>{c.beginPath();c.moveTo(...a);c.lineTo(...j);c.lineTo(...b)};p();fs(null,INK,w+12);if(FILM.style=='silhouette')return;p();if(LN()){c.strokeStyle=LN().bg;c.lineWidth=w+4;c.stroke();return}c.strokeStyle=col;c.lineWidth=w;c.lineJoin=c.lineCap='round';c.stroke();c.save();c.translate(-w*.17,w*.10);c.strokeStyle=sh;c.lineWidth=w*.42;c.globalAlpha*=.55;c.stroke();c.restore()}
