const assert = require('node:assert/strict');
const {chromium} = require('playwright');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
  try {
    const page = await browser.newPage({viewport:{width:390,height:850}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    const base = 'http://127.0.0.1:8766/';
    await page.goto(base + '#lesson-24');
    assert(await page.getByText('Prerequisite required',{exact:true}).isVisible());
    await page.evaluate(() => {
      // Supply a completed legacy fixture to exercise existing gate and rendering paths.
      for (const lesson of LESSONS) {
        S.lessons[lesson.id] = {best:lesson.questions.length,practice:true,note:'Fixture practice completed in the existing course.',history:[]};
      }
      for (const module of MODULES) S.exams[module] = {history:[{passed:true,score:100,total:100}]};
      for (const [id,total] of Object.entries(LAB_COUNTS)) {
        S.labs[id] = [{schema:1,id,at:1,passed:true,score:total,total,checks:Array.from({length:total},()=>({ok:true,name:'fixture'}))}];
      }
      view('lesson','24');
    });
    let summary = page.locator('.applied-study summary');
    await summary.click();
    const first = page.locator('.applied-study fieldset button').first();
    await first.click();
    assert.match(await page.locator('.applied-study fieldset [role=status]').first().innerText(),/Correct|Try again/);
    await page.getByRole('button',{name:'Check envelope'}).click();
    assert(await page.getByText('Revise: Keep the sustained level',{exact:false}).isVisible());
    await page.getByLabel('Sustain',{exact:true}).selectOption('.65');
    await page.getByRole('button',{name:'Check envelope'}).click();
    assert(await page.getByText('Pass: Keep the sustained level',{exact:false}).isVisible());
    await page.getByRole('button',{name:'Play bass note'}).click();
    assert.match(await page.getByText('Note-off at', {exact:false}).innerText(),/326 ms/);
    await page.getByRole('button',{name:'Stop',exact:true}).click();
    for(const id of ['06','08','19','31','36','38','40']){
      await page.evaluate(id => view('lesson',id),id);
      await summary.waitFor();
      await summary.click();
      assert(await page.locator('.applied-study fieldset').count() > 0,id);
      if (id === '40') {
        const study = page.locator('.applied-study');
        await study.getByRole('button',{name:'Measure mix'}).click();
        assert.match(await study.getByText(/^Peak /).innerText(),/Revise: Leave at least/);
        await study.getByLabel('Bass insert trim (dB)').fill('-6');
        await study.getByLabel('Lead insert trim (dB)').fill('-6');
        await study.getByRole('button',{name:'Measure mix'}).click();
        assert.doesNotMatch(await study.getByText(/^Peak /).innerText(),/Revise/);
        await study.getByRole('button',{name:'Play mix quietly'}).click();
        await study.getByText('Playing at reduced monitor level.',{exact:false}).waitFor();
        await study.getByRole('button',{name:'Stop mix'}).click();
      }
      if (id === '36') {
        const study = page.locator('.applied-study');
        await study.getByRole('button',{name:'Check arrangement'}).click();
        assert.match(await study.locator('[data-status]').innerText(),/Revise: Leave bars/);
        await study.getByLabel('Bar 2 lead').selectOption('short');
        await study.getByLabel('Bar 3 lead').selectOption('rest');
        await study.getByRole('button',{name:'Check arrangement'}).click();
        assert.doesNotMatch(await study.locator('[data-status]').innerText(),/Revise/);
        await study.getByRole('button',{name:'Play arrangement'}).click();
        assert.match(await study.locator('[data-status]').innerText(),/Playing four bars/);
        await study.getByRole('button',{name:'Stop arrangement'}).click();
      }
    }
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(errors,[]);
    console.log('Canonical reader: prerequisite lock, eight existing routes, responsive rendering, answer feedback plus bass, arrangement and mixing controls passed.');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode=1; });
