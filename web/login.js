'use strict';
/* إرسال الكلمة من داخل الصفحة: بعض البوابات، مثل Lightning، ترفض إرسال النموذج كصفحة جديدة */
const f=document.querySelector('form');
f.addEventListener('submit',async e=>{e.preventDefault();const b=f.querySelector('button'),say=t=>{let p=f.querySelector('[role=alert]');if(!p){p=document.createElement('p');p.setAttribute('role','alert');p.style.cssText='color:#ff9a8a;margin:0 0 10px';b.before(p)}p.textContent=t};b.disabled=true;
 try{const r=await fetch('/login',{method:'POST',headers:{'X-Alf':'1'},body:new URLSearchParams({p:f.p.value})}),j=await r.json().catch(()=>null);if(r.ok&&j&&j.ok){location.replace('/');return}say(j&&j.error||(r.status==429?'محاولات كثيرة، انتظر دقيقة':'لم يصل الطلب ('+r.status+'). حدّث الصفحة وجرّب مرة ثانية'))}
 catch(x){say('انقطع الاتصال بالاستوديو. حدّث الصفحة')}b.disabled=false});
