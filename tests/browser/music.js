#!/usr/bin/env node
'use strict';
// MusicLibrary browser test (needs playwright + static server on :8123: `python3 -m http.server 8123`).
// Generates 5 tone WAVs, mounts the player on a standalone page, checks import/play/shuffle/restore/remove.
const {chromium}=require('playwright'),fs=require('fs'),os=require('os'),path=require('path');
const base=process.env.BASE||'http://localhost:8123/';
const dir=process.env.TMPDIR_MUSIC||fs.mkdtempSync(path.join(os.tmpdir(),'ml-'));
function wav(freq,sec){const sr=8000,n=sr*sec,b=Buffer.alloc(44+n*2);b.write('RIFF',0);b.writeUInt32LE(36+n*2,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22);b.writeUInt32LE(sr,24);b.writeUInt32LE(sr*2,28);b.writeUInt16LE(2,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(n*2,40);
for(let i=0;i<n;i++)b.writeInt16LE(Math.round(8000*Math.sin(2*Math.PI*freq*i/sr)),44+i*2);return b;}
const files=[220,330,440,550,660].map((f,i)=>{const p=path.join(dir,'tone'+(i+1)+'_'+f+'hz.wav');fs.writeFileSync(p,wav(f,6));return p;});
const page_html='<!doctype html><meta charset=utf-8><title>t</title><body><p>page</p><div id="music"></div><script src="/app/pilot/music.js"></script><script>MusicLibrary.mount(document.getElementById("music"))</script>';
fs.writeFileSync(path.join(dir,'page.html'),page_html);
let fail=0;const ok=(c,m)=>{if(!c)fail++;console.log((c?'  ok  ':'FAIL  ')+m);};
(async()=>{const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});const ctx=await b.newContext();
const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error')errs.push(m.text());});
await p.route('**/__t.html',r=>r.fulfill({contentType:'text/html',body:page_html}));
await p.goto(base+'__t.html');
const st=()=>p.evaluate(()=>MusicLibrary.getState());
await p.setInputFiles('.ml-input-files',files);await p.waitForFunction(()=>MusicLibrary.getState().count===5);
ok((await st()).count===5,'library count 5 after import; note="'+await p.textContent('.ml-note')+'"');
ok((await st()).volume===0.5,'default volume 0.5');
await p.click('.ml-play');await p.waitForTimeout(900);
const t1=await p.evaluate(()=>document.querySelector('.ml-audio')?null:null);
const ct=await p.evaluate(()=>MusicLibrary._player().audio.currentTime);
ok(ct>0.3,'playback advances currentTime='+ct.toFixed(2));
ok(await p.getAttribute('.ml-play','aria-label')==='Pause','play button reflects state');
// duck
await p.evaluate(()=>MusicLibrary.duck(true));ok((await st()).paused,'duck(true) pauses');
await p.evaluate(()=>MusicLibrary.duck(false));await p.waitForTimeout(300);ok(!(await st()).paused,'duck(false) resumes');
// shuffle: 5 'ended' advances visit all 5 (starting track + 4 advances = 5 distinct; then 5th advance may repeat only after all played)
const seen=[(await st()).current];
for(let i=0;i<4;i++){await p.evaluate(()=>{const a=MusicLibrary._player().audio;a.dispatchEvent(new Event('ended'));});await p.waitForTimeout(150);seen.push((await st()).current);}
ok(new Set(seen).size===5,'shuffle visits all 5 before repeat: '+seen.join(','));
await p.evaluate(()=>MusicLibrary._player().audio.dispatchEvent(new Event('ended')));await p.waitForTimeout(150);
const s6=(await st()).current;ok(s6!==seen[4],'new round does not immediately repeat last track');
// sequential toggle
await p.click('.ml-shuffle');ok(await p.getAttribute('.ml-shuffle','aria-pressed')==='false','sequential toggle');
const c0=(await st()).current;await p.click('.ml-next');const c1=(await st()).current;ok(c1===(c0%5)+1,'sequential next goes to following track '+c0+'->'+c1);
await p.click('.ml-shuffle');
// real 'ended' by seeking near end
await p.evaluate(()=>{const a=MusicLibrary._player().audio;a.currentTime=a.duration-0.2;});const before=(await st()).current;await p.waitForFunction(b=>MusicLibrary.getState().current!==b,before,{timeout:5000}).then(()=>ok(true,'natural ended auto-advances'),()=>ok(false,'natural ended auto-advances'));
// reload restore
await p.reload();await p.waitForFunction(()=>MusicLibrary.getState().count>0,null,{timeout:5000}).catch(()=>{});
ok((await st()).count===5,'reload restores 5 tracks from IndexedDB');
// remove
await p.click('.ml-toggle-list');await p.click('.ml-remove >> nth=0');await p.waitForFunction(()=>MusicLibrary.getState().count===4);
ok((await st()).count===4&&await p.locator('.ml-pick').count()===4,'remove track -> 4');
await p.reload();await p.waitForFunction(()=>MusicLibrary.getState().count>0);ok((await st()).count===4,'removal persisted');
// unplayable file skipped
const bad=path.join(dir,'bad.wav');fs.writeFileSync(bad,Buffer.from('not audio at all'));
await p.setInputFiles('.ml-input-files',[bad]);await p.waitForFunction(()=>MusicLibrary.getState().count===5);
await p.evaluate(()=>{const P=MusicLibrary._player();P.shuffle=false;P.rebuildOrder();P.playId(P.tracks[P.tracks.length-1].id);});
await p.waitForFunction(()=>/Skipped unplayable/.test(document.querySelector('.ml-note').textContent),null,{timeout:5000}).then(()=>ok(true,'unplayable file skipped with note'),()=>ok(false,'unplayable note'));
// clear all
await p.click('.ml-toggle-list');await p.click('.ml-clear');await p.waitForFunction(()=>MusicLibrary.getState().count===0);ok(true,'clear all -> 0');
// 360px layout
await p.setViewportSize({width:360,height:640});const bw=await p.evaluate(()=>{const r=document.querySelector('.ml-bar');return [r.scrollWidth,r.clientWidth,r.querySelector('.ml-row').getBoundingClientRect().height];});
ok(bw[0]<=bw[1]&&bw[2]<=64,'360px: no horizontal overflow, row height '+bw[2]);
ok(errs.length===0,'no page errors'+(errs.length?': '+errs.join(' | '):''));
await b.close();process.exit(fail?1:0);})();
