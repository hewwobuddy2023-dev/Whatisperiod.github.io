#!/usr/bin/env node
'use strict';
// UI-driven EQ lab grading: default must fail, +6 and +9 dB high shelf pass (alternative solutions), +12 is an over-correction near-miss that must fail.
// Then the receipt must satisfy the pilot gate (labPassed). Needs playwright + `python3 -m http.server 8123`.
const {chromium}=require('playwright');const P=require('../../app/pilot/pilot.js').logic;
(async()=>{const b=await chromium.launch();const p=await b.newPage();let fail=0;const chk=(n,c)=>{console.log((c?'  ok  ':'FAIL  ')+n);if(!c)fail++;};
await p.goto((process.env.BASE||'http://localhost:8123')+'/labs/index.html?id=eq');
const submit=async hs=>{await p.locator('[aria-label="High shelf"]').evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));},hs);
 await p.fill('#reason','Muffled top end; adjusted high shelf, compared bypass at matched level, headroom kept.');await p.click('#submit');await p.waitForTimeout(250);return(await p.textContent('#feedback')).slice(0,12);};
chk('default (0 dB) fails',!/^6\/6/.test(await submit(0)));
chk('+6 dB passes',/^6\/6/.test(await submit(6)));chk('+9 dB passes (alternative solution)',/^6\/6/.test(await submit(9)));
chk('+12 dB over-correction fails',!/^6\/6/.test(await submit(12)));
const store=JSON.parse(await p.evaluate(()=>localStorage.getItem('producer-academy-v3-lab-receipts')));
chk('stored receipts include passing ones usable by pilot gate',P.labPassed({activity:'eq'},P.fresh(),store));
await b.close();process.exit(fail?1:0);})();
