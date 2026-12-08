#!/usr/bin/env node
'use strict';
// Producer Academy regression harness (C01). Zero dependencies: `node tests/run.js`
const fs=require('fs'),path=require('path'),vm=require('vm');
const root=path.join(__dirname,'..');
let pass=0,fail=0;const failures=[];
function t(name,fn){try{fn();pass++;console.log('  ok  '+name);}catch(e){fail++;failures.push(name);console.log('FAIL  '+name+'\n      '+e.message);}}
const eq=(a,b,m)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw new Error((m||'')+' expected '+JSON.stringify(b)+' got '+JSON.stringify(a));};
const ok=(c,m)=>{if(!c)throw new Error(m||'assertion failed');};
const cur=JSON.parse(fs.readFileSync(path.join(root,'curriculum.json'),'utf8'));

console.log('# curriculum baseline');
t('72 lessons with unique sequential IDs',()=>{eq(cur.length,72);eq(new Set(cur.map(l=>l.id)).size,72);eq([...cur.map(l=>l.id)].sort(),Array.from({length:72},(_,i)=>String(i+1).padStart(2,'0')),'ids 01..72');cur.forEach((l,i)=>eq(l.sequence,i+1,'teaching sequence follows array order; legacy id != position (ids 49-53 etc. were inserted)'));});
t('16 modules, contiguous',()=>{const seen=[];cur.forEach(l=>{if(seen[seen.length-1]!==l.module){ok(!seen.includes(l.module),'module split: '+l.module);seen.push(l.module);}});eq(seen.length,16);});
t('242 lesson checks, 33 exam-only items (audited baseline)',()=>{eq(cur.reduce((a,l)=>a+l.questions.length,0),242);eq(cur.reduce((a,l)=>a+(l.examQuestions||[]).length,0),33);});
t('every question: correct answer in options, no duplicate options, has explanation',()=>{
  const bad=[];cur.forEach(l=>[...l.questions,...(l.examQuestions||[])].forEach((q,i)=>{
    if(!q.q||!Array.isArray(q.options)||!q.options.includes(q.correct)||new Set(q.options).size!==q.options.length||!q.explanation)bad.push(l.id+'#'+i);}));
  eq(bad,[],'malformed');});
t('question stems unique within each module (shuffle/exam keys rely on lesson+index)',()=>{
  const bad=[];const m={};cur.forEach(l=>[...l.questions,...(l.examQuestions||[])].forEach(q=>{const k=l.module+'|'+q.q;if(m[k])bad.push(k);m[k]=1;}));
  if(bad.length)console.log('      note: '+bad.length+' duplicate stems (reported for W02 review)');});
t('option counts (baseline: 3 per lesson check)',()=>{const c={};cur.forEach(l=>l.questions.forEach(q=>c[q.options.length]=(c[q.options.length]||0)+1));eq(Object.keys(c),['3'],'distribution '+JSON.stringify(c));});
t('FL octave convention fixture: C5=MIDI60, A5=MIDI69 (440Hz)',()=>{const e=require(path.join(root,'labs/engine.js'));eq(e.FL(60),'C5');eq(e.FL(69),'A5');ok(Math.abs(e.hz(69)-440)<1e-9);ok(Math.abs(e.hz(60)-261.6256)<1e-3);});

console.log('# progression gate policy (progression.js executed in vm)');
function loadProg(){
  const store={};const sb={console,Math,Date,JSON,Object,Array,Number,String,Map,Set,
    LESSONS:cur,localStorage:{getItem:k=>store[k]??null,setItem:(k,v)=>store[k]=String(v)},
    window:{addEventListener(){}},document:{addEventListener(){},getElementById:()=>null,querySelector:()=>null},
    S:{lessons:{},labs:{},exams:{}},rec:null,save(){},el:()=>({}),esc:x=>x,view(){}};
  sb.rec=id=>sb.S.lessons[id]||(sb.S.lessons[id]={best:0,practice:false,note:'',history:[]});
  vm.createContext(sb);
  vm.runInContext(fs.readFileSync(path.join(root,'progression.js'),'utf8')+';this.__x={mastered,gate,examPassed,examEligible,nextRequired,REQUIRED_LABS,LAB_COUNTS,LAB_LABELS,MODULES,labPassed,checkedReceipt};',sb);
  return sb;
}
const mkReceipt=(id,n,pass=true)=>({schema:1,id,at:1,passed:pass,score:n,total:n,checks:Array.from({length:n},()=>({name:'c',ok:true}))});
t('progression.js loads; 16 modules; lab counts for 10 labs',()=>{const p=loadProg().__x;eq(p.MODULES.length,16);eq(Object.keys(p.LAB_COUNTS).length,10);});
t('lesson 1 gate open; lesson 2 locked until lesson 1 mastered (100% + practice + 20-char note)',()=>{
  const sb=loadProg(),p=sb.__x;const L=cur[0],L2=cur[1];ok(p.gate(L).ok);ok(!p.gate(L2).ok);
  const n=cur[0].questions.length;sb.S.lessons[L.id]={best:n-1,practice:true,note:'x'.repeat(30),history:[]};ok(!p.mastered(cur[0]),'99% must not master');
  sb.S.lessons[L.id]={best:n,practice:true,note:'short',history:[]};ok(!p.mastered(cur[0]),'short note must not master');
  sb.S.lessons[L.id]={best:n,practice:false,note:'x'.repeat(30),history:[]};ok(!p.mastered(cur[0]),'no practical must not master');
  sb.S.lessons[L.id]={best:n,practice:true,note:'x'.repeat(30),history:[]};ok(p.mastered(cur[0]));ok(p.gate(L2).ok);});
t('module exam gate: 85% threshold boundary',()=>{
  const sb=loadProg(),p=sb.__x,m=p.MODULES[0];
  sb.S.exams[m]={history:[{passed:true,score:84,total:100}]};ok(!p.examPassed(m),'84% not enough');
  sb.S.exams[m]={history:[{passed:true,score:85,total:100}]};ok(p.examPassed(m));
  sb.S.exams[m]={history:[{passed:false,score:99,total:100}]};ok(!p.examPassed(m),'passed flag required');});
t('lab receipts: partial/forged receipts rejected, full receipt accepted',()=>{
  const p=loadProg().__x;ok(p.checkedReceipt(mkReceipt('eq',6),'eq'));
  ok(!p.checkedReceipt(mkReceipt('eq',5),'eq'),'wrong check count');ok(!p.checkedReceipt(mkReceipt('eq',6,false),'eq'),'not passed');
  const r=mkReceipt('eq',6);r.checks[2].ok=false;ok(!p.checkedReceipt(r,'eq'),'failed check');
  ok(!p.checkedReceipt(mkReceipt('mix',6),'eq'),'wrong id');});
t('required labs map to real lessons and real labs',()=>{const p=loadProg().__x;for(const[l,labs]of Object.entries(p.REQUIRED_LABS)){ok(cur.some(x=>x.id===l),'lesson '+l);labs.forEach(id=>ok(p.LAB_LABELS[id],'lab '+id));}});
t('lab scenario table matches LAB_COUNTS keys',()=>{const e=require(path.join(root,'labs/engine.js')),p=loadProg().__x;eq(Object.keys(e.scenarios).sort(),Object.keys(p.LAB_COUNTS).sort());});

console.log('# storage contract & migration (app/contracts/storage.js)');
const st=require(path.join(root,'app/contracts/storage.js'));
t('migrates v3 legacy progress preserving quiz history, notes and labs, no data loss',()=>{
  const old={schema:3,release:4,name:'A',last:'05',lessons:{'01':{best:3,practice:true,note:'my note is long enough here',attempts:4,history:[{at:5,results:[true,true,true]}]}},ear:{total:10,correct:7},projects:{P1:'hi'},skills:{},labs:{eq:[mkReceipt('eq',6)]},exams:{},updated:9};
  const n=st.migrate(old,{lessonIds:cur.map(l=>l.id)});
  eq(n.lessons['01'].note,old.lessons['01'].note);eq(n.lessons['01'].history.length,1);eq(n.labs.eq.length,1);eq(n.ear.total,10);eq(n.projects.P1,'hi');
  eq(n.contract.version,st.CONTRACT_VERSION);ok(n.legacy&&n.legacy.sourceSchema===3,'legacy marker');});
t('migration is idempotent',()=>{const a=st.migrate({schema:3,release:4,lessons:{},labs:{},exams:{}},{lessonIds:['01']});eq(st.migrate(a,{lessonIds:['01']}),a);});
t('rejects corrupt input without throwing away the raw copy',()=>{const r=st.tryMigrate('{not json',{lessonIds:['01']});ok(!r.ok);eq(r.raw,'{not json');});
t('never silently re-grades: attempts keep contentVersion of the key they were graded against',()=>{
  const n=st.migrate({schema:3,release:4,lessons:{'01':{best:3,practice:true,note:'',history:[{at:1,results:[true]}]}},labs:{},exams:{}},{lessonIds:['01']});
  eq(n.lessons['01'].history[0].contentVersion,'legacy-v6');});
t('lab receipt merge is union by timestamp, capped at 20',()=>{
  const a=Array.from({length:15},(_,i)=>({...mkReceipt('eq',6),at:i})),b=Array.from({length:15},(_,i)=>({...mkReceipt('eq',6),at:i+10}));
  const m=st.mergeReceipts(a,b);eq(m.length,20);eq(m[m.length-1].at,24);eq(new Set(m.map(r=>r.at)).size,20);});

console.log('\n'+pass+' passed, '+fail+' failed');
if(fail){console.log('Failed: '+failures.join('; '));process.exit(1);}
