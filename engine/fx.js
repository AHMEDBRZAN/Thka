/* مؤثرات على الشاشة: كلها محسوبة من الزمن فلا تختلف بين لقطة وأخرى. */
const FX={
 rain(t,p){c.strokeStyle='rgba(200,220,255,.5)';c.lineWidth=2.5;c.beginPath();for(let i=0;i<240*p;i++){const s=1500+R(i)*900,y=(R(i+90)*H*1.3+t*s)%(H*1.3)-H*.15,x=R(i+7)*W*1.2-y*.12;c.moveTo(x,y);c.lineTo(x-7,y+46)}c.stroke()},
 snow(t,p){for(let i=0;i<150*p;i++){const y=(R(i+90)*H+t*(60+R(i)*90))%(H+40)-20,x=(R(i+7)*W+S(t*.8+i)*46+W)%W;c.globalAlpha=.5+.5*R(i);el(x,y,2+R(i+3)*5,2+R(i+3)*5,'#fff')}},
 dust(t,p){for(let i=0;i<60*p;i++){c.globalAlpha=.10+.25*Math.abs(S(t*.8+i));el((R(i)*W+t*(8+R(i+5)*22))%W,H*R(i+60)+S(t*.6+i)*26,2+R(i)*3,2+R(i)*3,'#ffe9c4')}},
 fireflies(t,p){for(let i=0;i<34*p;i++){const x=R(i)*W+S(t*.5+i*2)*90,y=H*(.35+R(i+9)*.5)+C(t*.43+i)*60,a=Math.max(0,S(t*2+i*3));glow(x,y,26,'#e9ff8f',.7*a);c.globalAlpha=a;el(x,y,3.4,3.4,'#fbffd8');c.globalAlpha=1}},
 embers(t,p){for(let i=0;i<70*p;i++){const u=(R(i)+t*(.12+R(i+4)*.16))%1;c.globalAlpha=S(u*PI)*.9;el(R(i+8)*W+S(t+i)*50,H*(1.02-u),2+R(i)*4,2+R(i)*4,R(i)>.5?'#ff9a4c':'#ffd27a')}},
 leaves(t,p){for(let i=0;i<26*p;i++){const y=(R(i+90)*H*1.1+t*(70+R(i)*70))%(H*1.1)-30,x=(R(i+7)*W+S(t*.9+i)*110+t*36)%(W+60)-30;at(x,y,t*1.6+i,1,()=>el(0,0,13,6,['#d9803c','#e9b04a','#b5533c'][i%3]))}},
 petals(t,p){for(let i=0;i<34*p;i++){const y=(R(i+90)*H*1.1+t*(60+R(i)*50))%(H*1.1)-30,x=(R(i+7)*W+S(t*.9+i)*90+t*46)%(W+60)-30;at(x,y,t*1.2+i,1,()=>el(0,0,11,6,i%2?'#ffc2d4':'#ff9ab8'))}},
 fog(t,p){for(let i=0;i<7;i++){const x=((R(i)*W*1.6+t*(16+i*6))%(W*1.7))-W*.35;glow(x,H*(.62+.05*i),Math.max(W,H)*.36,'#dfe6f5',.22*p)}},
 godrays(t,p){c.globalCompositeOperation='lighter';for(let i=0;i<5;i++){c.globalAlpha=(.05+.03*S(t*.7+i*2))*p;pl([[W*(.55+i*.09),-30],[W*(.60+i*.09),-30],[W*(.16+i*.17),H],[W*(.02+i*.17),H]],'#ffe9b8')}c.globalCompositeOperation='source-over'},
 sparkles(t,p){for(let i=0;i<26*p;i++){const u=(t*.6+R(i))%1,k=Math.floor(t*.6+R(i)),r=S(u*PI)*Math.min(W,H)*.016;star4(R(i+k*13)*W,R(i+50+k*7)*H*.8,r,'#fff3c4')}},
 confetti(t,p){for(let i=0;i<90*p;i++){const y=(R(i+90)*H*1.2+t*(190+R(i)*170))%(H*1.2)-40,x=R(i+7)*W+S(t*2+i)*40;c.save();c.translate(x,y);c.rotate(t*3+i);c.scale(1,Math.abs(S(t*5+i))+.1);box(-8,-5,16,10,['#ff6b57','#ffcf57','#3fc1b8','#fff4dc'][i%4]);c.restore()}},
 bubbles(t,p){for(let i=0;i<30*p;i++){const y=H*1.1-(R(i+90)*H*1.2+t*(70+R(i)*80))%(H*1.2);c.globalAlpha=.6;el(R(i+7)*W+S(t*1.4+i)*20,y,4+R(i)*13,4+R(i)*13,'rgba(255,255,255,.12)','#dff6ff',2.5)}},
 smoke(t,p){for(let i=0;i<16;i++){const u=(R(i)+t*.14)%1;glow(W*(.5+(R(i+3)-.5)*.6)+S(t+i)*40,H*(.86-u*.7),Math.min(W,H)*(.08+u*.2),'#b9b3c6',.28*S(u*PI)*p)}},
 lightning(t,p,q){const T=q.a??0,u=(t-T);const k=u%3.1;if(u>=0&&k<.5){const f=k<.07||(k>.14&&k<.22)?1:Math.max(0,.45-k);c.fillStyle=`rgba(225,232,255,${.62*f*p})`;c.fillRect(0,0,W,H);if(k<.24){let x=W*(.25+.5*R(Math.floor(u/3.1)+5)),y=0;const L=[[x,y]];for(let i=0;i<9;i++){x+=(R(i*3+Math.floor(u/3.1))-.5)*150;y+=H*.075;L.push([x,y])}ln(L,'#cfd9ff',15);ln(L,'#fff',6)}}},
 speedlines(t,p){const n=Math.floor(t*14);c.globalAlpha=.75*p;for(let i=0;i<54;i++){const a=R(i+n)*2*PI,r=Math.max(W,H)*(.42+R(i+n+9)*.14),q=.006+R(i)*.014;pl([[W/2+C(a-q)*1.3*W,H/2+S(a-q)*1.3*W],[W/2+C(a)*r,H/2+S(a)*r],[W/2+C(a+q)*1.3*W,H/2+S(a+q)*1.3*W]],FILM.style=='anime'?'#fff':'#fff4dc')}},
 shockwave(t,p,q){const u=P(t,q.a??0,(q.a??0)+.7);if(u>0&&u<1){c.globalAlpha=1-u;el(W/2,H*.5,u*W*.6,u*W*.6,null,'#fff4dc',26*(1-u)+2)}},
 glitch(t,p){const n=Math.floor(t*16);if(R(n)>.45){for(let i=0;i<9;i++){const y=R(i+n)*H,h=8+R(i+n+7)*46;c.drawImage(c.canvas,0,y,W,h,(R(i+n+3)-.5)*90*p,y,W,h)}}},
 magic(t,p){for(let i=0;i<60*p;i++){const u=(t*.5+R(i))%1,a=R(i+4)*7+t*1.4,r=Math.min(W,H)*(.08+u*.4);c.globalAlpha=S(u*PI);star4(W/2+C(a)*r,H*.5+S(a)*r*.7-u*90,5+R(i)*11,['#c4b8ff','#ffcf57','#7ff0e4'][i%3])}},
 bokeh(t,p){for(let i=0;i<18*p;i++){c.globalAlpha=.10+.10*Math.abs(S(t*.5+i));el(R(i)*W+S(t*.2+i)*40,R(i+30)*H,20+R(i+4)*60,20+R(i+4)*60,['#ffcf57','#ff9a76','#8fd3ff'][i%3])}}};
function star4(x,y,r,f){c.beginPath();c.moveTo(x,y-r);c.quadraticCurveTo(x,y,x+r,y);c.quadraticCurveTo(x,y,x,y+r);c.quadraticCurveTo(x,y,x-r,y);c.quadraticCurveTo(x,y,x,y-r);c.fillStyle=f;c.fill()}
const BACKFX=new Set(['fog','godrays','smoke','bokeh','lightning']);
const drawFx=(q,t,T,dur)=>{const f=FX[q.name];if(!f)return;const u=winU(t,(q.a??-1),(q.b??dur+1),.4,.4);if(u<=0&&!['shockwave','lightning'].includes(q.name))return;c.save();c.setTransform(1,0,0,1,0,0);RAW=true;f(['lightning','shockwave'].includes(q.name)?t:T,(q.power??1)*(['lightning','shockwave'].includes(q.name)?1:u),q);RAW=false;c.restore()};
/* المعالجة النهائية لكل نمط */
let NOISE=null,PAPER=null,TINY=null,GRADE=[];
function prepPost(){NOISE=[0,1,2,3].map(k=>{const q=mk(480,480),x=q.getContext('2d'),d=x.createImageData(480,480);for(let i=0;i<d.data.length;i+=4){const v=R(i*.37+k*999)*255;d.data[i]=d.data[i+1]=d.data[i+2]=v;d.data[i+3]=26}x.putImageData(d,0,0);return q});
 PAPER=mk(W,H);let x=PAPER.getContext('2d');const g=x.createRadialGradient(W/2,H/2,Math.min(W,H)*.4,W/2,H/2,Math.max(W,H)*.75);g.addColorStop(0,'rgba(255,250,235,0)');g.addColorStop(.8,'rgba(236,206,150,.28)');g.addColorStop(1,'rgba(140,90,40,.62)');x.fillStyle=g;x.fillRect(0,0,W,H);for(let i=0;i<2600;i++){x.fillStyle=R(i)>.5?'rgba(90,50,20,.05)':'rgba(255,255,255,.07)';x.fillRect(R(i+1)*W,R(i+2)*H,1+R(i+3)*22,1+R(i+4)*2)}
 VIG=mk(W,H);x=VIG.getContext('2d');const v=x.createRadialGradient(W/2,H*.46,Math.min(W,H)*.42,W/2,H/2,Math.max(W,H)*.78);v.addColorStop(0,'rgba(8,5,22,0)');v.addColorStop(1,'rgba(8,5,22,.62)');x.fillStyle=v;x.fillRect(0,0,W,H);TINY=mk(Math.round(W/6),Math.round(H/6))}
let VIG=null;
function post(t){c.save();c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;const s=FILM.style,fill=(op,col,a=1)=>{c.globalCompositeOperation=op;c.globalAlpha=a;c.fillStyle=col;c.fillRect(0,0,W,H);c.globalAlpha=1;c.globalCompositeOperation='source-over'},bloom=a=>{const q=TINY.getContext('2d');q.imageSmoothingEnabled=true;q.globalCompositeOperation='copy';q.drawImage(c.canvas,0,0,TINY.width,TINY.height);q.globalCompositeOperation='multiply';q.drawImage(TINY,0,0);q.globalCompositeOperation='source-over';c.globalCompositeOperation='screen';c.globalAlpha=a;c.imageSmoothingQuality='medium';c.drawImage(TINY,-W*.004,-H*.004,W*1.008,H*1.008);c.globalAlpha=1;c.globalCompositeOperation='source-over'},noise=a=>{c.globalAlpha=a;const q=NOISE[Math.floor(t*12)%4];for(let y=0;y<H;y+=480)for(let x=0;x<W;x+=480)c.drawImage(q,x,y);c.globalAlpha=1};
 if(s=='cinematic'){bloom(.32);fill('soft-light','#1f6f8a',.32);fill('lighter','#2a1206',.35);c.drawImage(VIG,0,0);noise(.8)}
 else if(s=='anime'){bloom(.42);fill('soft-light','#ff9ac0',.16);c.globalAlpha=.5;c.drawImage(VIG,0,0);c.globalAlpha=1}
 else if(s=='storybook'){fill('multiply','#fff0d2',.7);c.drawImage(PAPER,0,0);noise(.5)}
 else if(s=='noir'){fill('saturation','#808080');fill('overlay','#777',.55);c.drawImage(VIG,0,0);c.drawImage(VIG,0,0);noise(1.4>1?1:1)}
 else if(s=='documentary'){const n=Math.floor(t*12),dx=(R(n)-.5)*3*W/1080,dy=(R(n+31)-.5)*3*W/1080;c.drawImage(c.canvas,dx-W*.003,dy-H*.003,W*1.006,H*1.006);fill('overlay','#868686',.7);c.drawImage(VIG,0,0);c.globalAlpha=.4;c.drawImage(VIG,0,0);c.globalAlpha=1;fill('saturation','#808080');fill('soft-light','#8a5f2a',.25);noise(.95);fill('source-over','#000',.05*R(n+7));if(R(n+3)>.86){c.fillStyle='rgba(255,250,235,.22)';c.fillRect(W*R(n+11),0,1.5*W/1080,H)}}
 else if(s=='pixel'){const q=TINY.getContext('2d');q.imageSmoothingEnabled=true;q.drawImage(c.canvas,0,0,TINY.width,TINY.height);c.imageSmoothingEnabled=false;c.drawImage(TINY,0,0,W,H);c.imageSmoothingEnabled=true}
 else if(s=='silhouette'){c.drawImage(PAPER,0,0);c.globalAlpha=.6;c.drawImage(VIG,0,0);c.globalAlpha=1}
 else if(s=='chalk'){noise(.9);c.drawImage(VIG,0,0)}
 else{c.globalAlpha=.62;c.drawImage(VIG,0,0);c.globalAlpha=1}c.restore()}
