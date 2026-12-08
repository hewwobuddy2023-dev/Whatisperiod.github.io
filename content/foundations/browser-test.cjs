const assert = require('node:assert/strict');
const {chromium} = require('playwright');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH,args:['--no-sandbox']});
  try {
    const page = await browser.newPage({viewport:{width:390,height:850}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('http://127.0.0.1:8765/content/pilot/#audio-latency/practice');
    await page.getByRole('link',{name:'Open the interactive exercise'}).click();
    await page.locator('#simulate').click();
    assert.match(await page.locator('#latency-result').innerText(),/misses its deadline/);
    await page.locator('#buffer').selectOption('256');
    await page.locator('#simulate').click();
    assert.match(await page.locator('#latency-result').innerText(),/5.33 ms.*shortest stable/);
    await page.getByRole('button',{name:'Check my motif'}).click();
    assert.match(await page.locator('#motif-result').innerText(),/Subtract seven/);
    for (const [name,value] of Object.entries({p1:57,p2:60,p3:62,t1:1,t2:2.5,t3:3.5})) {
      await page.locator(`[name=${name}]`).fill(String(value));
    }
    await page.getByRole('button',{name:'Check my motif'}).click();
    assert.match(await page.locator('#motif-result').innerText(),/Both features match/);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.getByRole('button',{name:'Play my version'}).click();
    await page.getByRole('button',{name:'Stop playback'}).click();
    assert.deepEqual(errors,[]);
    console.log('W02 browser: classroom link, buffer fail/pass, motif fail/pass, 390 px layout and playback controls passed.');
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error);process.exitCode=1;});
