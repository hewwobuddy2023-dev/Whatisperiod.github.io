'use strict';
/* Producer Academy pilot reader (C02/L02). Renders content/pilot/lessons.json with staged flow, objective-linked questions,
   video checkpoint/fallback, labs/PBQs, strict progression, persisted progress. Pure logic is exported for tests. */
(function(root){
const KEY='producer-academy-pilot-v1', LAB_KEY='producer-academy-v3-lab-receipts';
const LAB_FOR={navigation:{id:'nav',kind:'inline'},chords:{id:'roll',kind:'lab',count:4},eq:{id:'eq',kind:'lab',count:6}};
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function rng(seed){let a=seed>>>0||1;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};}
function seededShuffle(arr,seed){const r=rng(seed),a=arr.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;}
function gradeQuestion(q,chosen){const ok=Array.isArray(q.answer)&&q.answer.length===1&&chosen===q.answer[0];return{ok,rationale:(q.options.find(o=>o.id===chosen)||{}).rationale||'',correct:(q.options.find(o=>o.id===q.answer[0])||{}).rationale||''};}
function receiptOk(r,id,count){if(!r||!r.passed||!Array.isArray(r.checks)||!r.checks.length||!r.checks.every(c=>c&&c.ok===true))return false;if(count&&r.checks.length!==count)return false;return r.id===id&&(r.schema===1||r.schema===2);}
function labPassed(lesson,state,labStore){const m=LAB_FOR[lesson.activity];if(!m)return true;const list=m.kind==='inline'?(state.receipts[m.id]||[]):(labStore[m.id]||[]);return list.some(r=>receiptOk(r,m.id,m.count));}
function quizPassed(lessonId,state,qs){const n=qs.filter(q=>q.lesson===lessonId).length;const r=state.quiz[lessonId];return n>0&&!!r&&r.passedAt>0;}
function mastered(lesson,state,qs,labStore){const note=(state.notes[lesson.id]||'').trim();return quizPassed(lesson.id,state,qs)&&labPassed(lesson,state,labStore)&&note.length>=20;}
function unlocked(idx,lessons,state,qs,labStore){return lessons.slice(0,idx).every(l=>mastered(l,state,qs,labStore));}
const fresh=()=>({v:1,quiz:{},notes:{},receipts:{},video:{},attempts:{},last:null});
const logic={rng,seededShuffle,gradeQuestion,receiptOk,labPassed,quizPassed,mastered,unlocked,fresh,LAB_FOR};
if(typeof module!=='undefined'&&module.exports){module.exports={logic};return;}
root.Pilot={logic};

const $=id=>document.getElementById(id);let L=[],Q=[],S=fresh(),cur=0,stage='learn';
const STAGES=[['learn','Learn'],['video','Watch'],['worked','Worked example'],['guided','Guided'],['quiz','Check'],['lab','Practical'],['reflect','Reflect']];
function load(){try{const s=JSON.parse(localStorage.getItem(KEY)||'null');if(s&&s.v===1)S=Object.assign(fresh(),s);}catch{}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S));}catch{$('status').textContent='Storage unavailable — progress will not persist.';}}
function labStore(){try{return JSON.parse(localStorage.getItem(LAB_KEY)||'{}');}catch{return{};}}
function m(l){return mastered(l,S,Q,labStore());}
function nav(){$('nav').innerHTML=L.map((l,i)=>{const lock=!unlocked(i,L,S,Q,labStore());return `<li><button data-i="${i}" ${lock?'disabled':''} aria-current="${i===cur}">${m(l)?'✓':lock?'🔒':'○'} ${esc(l.title)}<small>${l.estimatedMinutes} min${lock?' · finish the previous lesson first':''}</small></button></li>`}).join('');
 $('nav').querySelectorAll('button').forEach(b=>b.onclick=()=>{cur=+b.dataset.i;stage='learn';render();location.hash=L[cur].id;});}
function stagesBar(){return `<nav class="stages" aria-label="Lesson stages">${STAGES.map(([k,t])=>`<button data-s="${k}" aria-current="${k===stage}">${t}</button>`).join('')}</nav>`;}
function render(){const l=L[cur];S.last=l.id;save();nav();$('main').innerHTML=`<p class="eyebrow">Pilot lesson ${cur+1} of ${L.length} · ${esc(l.reviewStatus)}</p><h1>${esc(l.title)}</h1><ul class="obj">${l.objectives.map(o=>`<li><b>${esc(o.id)}</b> ${esc(o.text)}</li>`).join('')}</ul>${stagesBar()}<section id="stage"></section>`;
 $('main').querySelectorAll('.stages button').forEach(b=>b.onclick=()=>{stage=b.dataset.s;render();});
 ({learn,video,worked,guided,quiz,lab,reflect})[stage]($('stage'),l);}
function nextBtn(){const i=STAGES.findIndex(x=>x[0]===stage);return i<STAGES.length-1?`<p><button class="primary" data-go="${STAGES[i+1][0]}">Continue: ${STAGES[i+1][1]} →</button></p>`:'';}
function wire(el){el.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>{stage=b.dataset.go;render();});}
function glossary(l){return `<details><summary>Glossary</summary><dl>${Object.entries(l.glossary||{}).map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl></details>`;}
function learn(el,l){el.innerHTML=l.sections.map(s=>`<article><h2>${esc(s.title)}</h2>${s.paragraphs.map(p=>`<p>${esc(p)}</p>`).join('')}${s.figure?`<figure><img src="${esc(s.figure)}" alt="Original diagram: ${esc(s.title)}" onerror="this.parentNode.hidden=true"></figure>`:''}</article>`).join('')+glossary(l)+nextBtn();wire(el);}
function video(el,l){const v=S.video[l.id]||{};el.innerHTML=`<article><h2>Video checkpoint</h2><div class="callout"><b>No verified clip yet.</b> Media status: <code>${esc(l.mediaStatus)}</code>. A clip is embedded only after a reviewer verifies its on-screen content and timestamps (<code>verified: null</code> ⇒ text fallback, never gates progress). Use the text and diagram instead, then answer the same objective-linked checks.</div><p>Sources: ${l.sourceIds.map(esc).join(', ')}</p><label><input type="checkbox" id="vw" ${v.fallbackRead?'checked':''}> I read the text fallback for this lesson’s objectives (self-reported; not graded).</label></article>`+nextBtn();$('vw').onchange=e=>{S.video[l.id]={fallbackRead:e.target.checked};save();};wire(el);}
function worked(el,l){const w=l.workedExample;el.innerHTML=`<article><h2>${esc(w.title)}</h2><ol>${w.steps.map(s=>`<li>${esc(s)}</li>`).join('')}</ol><p><b>What you should see/hear:</b> ${esc(w.expected)}</p></article>`+nextBtn();wire(el);}
function guided(el,l){const g=l.guidedExercise;el.innerHTML=`<article><h2>Guided exercise</h2><p>${esc(g.goal)}</p><ol>${g.steps.map(s=>`<li>${esc(s)}</li>`).join('')}</ol></article>`+nextBtn();wire(el);}
function quiz(el,l){const qs=Q.filter(q=>q.lesson===l.id);if(!qs.length){el.innerHTML='<p>No reviewed questions for this lesson yet.</p>';return;}
 const passed=quizPassed(l.id,S,Q),seed=(S.attempts[l.id]||0)*7919+l.id.length*31+1;
 el.innerHTML=`<article><h2>Knowledge check</h2><p>All ${qs.length} must be correct. ${passed?'<b>Passed ✓</b> (you may retry for review).':'Wrong answers show why; retry reshuffles options.'}</p><form id="qf">${qs.map((q,i)=>`<fieldset data-q="${q.id}"><legend>${i+1}. ${esc(q.stem)} <small>(${esc(q.objective)})</small></legend>${seededShuffle(q.options,seed+i).map(o=>`<label><input type="radio" name="${q.id}" value="${o.id}"> ${esc(o.text)}</label>`).join('')}<div class="fb" aria-live="polite"></div></fieldset>`).join('')}<button class="primary" type="submit">Submit answers</button></form><div id="qr" role="status"></div></article>`;
 $('qf').onsubmit=e=>{e.preventDefault();let right=0;qs.forEach(q=>{const fs=el.querySelector(`[data-q="${q.id}"]`),c=(fs.querySelector('input:checked')||{}).value,fb=fs.querySelector('.fb');if(!c){fb.textContent='Not answered.';fb.className='fb bad';return;}const g=gradeQuestion(q,c);if(g.ok)right++;fb.className='fb '+(g.ok?'good':'bad');fb.textContent=(g.ok?'Correct. ':'Not quite. ')+g.rationale+(g.ok?'':' Correct choice: '+g.correct);});
  S.attempts[l.id]=(S.attempts[l.id]||0)+1;const prev=S.quiz[l.id]||{};S.quiz[l.id]={last:right,total:qs.length,passedAt:right===qs.length?Date.now():prev.passedAt||0,history:[...(prev.history||[]),{at:Date.now(),right}].slice(-20)};save();nav();
  $('qr').innerHTML=right===qs.length?'<b>100% — knowledge check passed.</b>'+nextBtn():`<b>${right}/${qs.length}.</b> 100% is required. Review the feedback, then <button type="button" id="retry">retry with reshuffled options</button>.`;if($('retry'))$('retry').onclick=()=>render();wire($('qr'));};}
function lab(el,l){const meta=LAB_FOR[l.activity],done=labPassed(l,S,labStore());
 if(meta.kind==='inline'){el.innerHTML=`<article><h2>Practical: fix the silent bass</h2><p>Goal and constraints only — no click path is prescribed. ${done?'<b>Passed ✓</b>':''}</p><div id="navlab" class="navlab"></div></article>`+nextBtn();wire(el);
  if(root.NavLab)root.NavLab.mount($('navlab'),r=>{const a=(S.receipts[meta.id]=S.receipts[meta.id]||[]);a.push(r);S.receipts[meta.id]=a.slice(-20);save();nav();});else $('navlab').textContent='Practical module failed to load.';}
 else{el.innerHTML=`<article><h2>Practical: ${esc(l.title)}</h2><p>Opens the studio lab <code>${meta.id}</code> in a new tab. Its receipt (${meta.count} checks, all must pass) is read from the shared lab store when you return. ${done?'<b>Passed ✓</b>':'Not yet passed.'}</p><p><a class="primary" target="_blank" rel="noopener" href="../../labs/index.html?id=${meta.id}">Launch lab ↗</a> <button id="rf">Refresh result</button></p></article>`+nextBtn();$('rf').onclick=()=>render();wire(el);}}
function reflect(el,l){const ex=l.independentExercise,msg=()=>m(l)?'<b>Lesson mastered ✓</b> — next lesson unlocked.':'Mastery needs: 100% knowledge check, practical receipt, and your written note.';
 el.innerHTML=`<article><h2>Independent transfer</h2><p><b>Scenario:</b> ${esc(ex.scenario)}</p><ul>${ex.deliverables.map(d=>`<li>${esc(d)}</li>`).join('')}</ul><details><summary>Self-check rubric</summary><ul>${ex.rubric.map(r=>`<li>${esc(r.criterion)} (${r.points} pts)</li>`).join('')}</ul></details><label for="note">Your written explanation (≥20 characters; self-reported evidence, not independently verified):</label><textarea id="note" rows="6">${esc(S.notes[l.id]||'')}</textarea><p id="mastery" role="status">${msg()}</p></article>`;
 $('note').oninput=e=>{S.notes[l.id]=e.target.value;save();nav();$('mastery').innerHTML=msg();};}
async function boot(){load();try{const[a,b]=await Promise.all([fetch('../../content/pilot/lessons.json').then(r=>r.json()),fetch('questions.json').then(r=>r.json())]);L=a.lessons;Q=b;}catch(e){$('main').textContent='Failed to load pilot content: '+e.message;return;}
 const h=location.hash.slice(1),i=L.findIndex(x=>x.id===(h||S.last));cur=i>=0&&unlocked(i,L,S,Q,labStore())?i:0;render();window.addEventListener('storage',()=>{nav();});}
if(typeof document!=='undefined')document.addEventListener('DOMContentLoaded',boot);
})(typeof window!=='undefined'?window:globalThis);
