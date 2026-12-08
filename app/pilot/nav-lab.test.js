'use strict';
const assert = require('assert'), N = require('./nav-lab.js');
const near = (a, b) => assert(Math.abs(a - b) < 1e-9, a + ' vs ' + b);
const failed = (g) => g.checks.filter(c => !c.ok).map(c => c.name);
const base = () => { const s = N.createSession(); N.openWindow(s, 'channelRack'); N.openWindow(s, 'mixer'); return s; };
function solve(ins, db, name) { const s = base(); N.assignInsert(s, 'Bass', ins); N.renameInsert(s, ins, name || 'Bass'); N.setGain(s, ins, db); N.setMode(s, 'song'); return s; }
const T = [];
const t = (n, f) => T.push([n, f]);

t('arithmetic: shared insert sums in power, mute/solo, master', () => {
  const s = N.createSession(), c = N.compute(s);
  near(c.channels.Keys.level, -10); near(c.inserts[1], 10 * Math.log10(Math.pow(10, -1) + Math.pow(10, -1.2)));
  assert.strictEqual(c.channels.Bass.level, -Infinity);
  N.toggleSolo(s, 1); N.assignInsert(s, 'Bass', 2); assert.strictEqual(N.compute(s).channels.Bass.level, -Infinity);
  const m = N.createSession(); N.setGain(m, 'master', -6); near(N.compute(m).master, N.compute(N.createSession()).master - 6);
});
t('default fails', () => { const g = N.grade(N.createSession()); assert(!g.passed); assert(g.checks.length >= 5); });
t('solution A (insert 2) passes', () => { const g = N.grade(solve(2, -6)); assert(g.passed, failed(g)); });
t('solution B (insert 3, different gain) passes', () => { const g = N.grade(solve(3, -9, 'Sub')); assert(g.passed, failed(g)); });
t('near miss gain -20 fails on range only', () => { const g = N.grade(solve(2, -20)); assert(!g.passed); assert(failed(g).some(x => /-14 and -8/.test(x))); });
t('hack: mute bass fails', () => { const s = solve(2, -6); N.toggleMute(s, 2); const g = N.grade(s); assert(!g.passed); assert(failed(g).some(x => /mute\/solo/.test(x))); });
t('master-only attempt fails', () => { const s = base(); N.assignInsert(s, 'Bass', 2); N.renameInsert(s, 2, 'Bass'); N.setMode(s, 'song'); N.setGain(s, 'master', -6); const g = N.grade(s); assert(!g.passed); assert(failed(g).some(x => /master/.test(x)) || failed(g).some(x => /-14/.test(x))); });
t('collateral damage (Keys changed) fails', () => { const s = solve(2, -6); N.assignInsert(s, 'Keys', 4); const g = N.grade(s); assert(!g.passed); assert(failed(g).some(x => /Keys and Pad/.test(x))); });
t('sharing with Keys fails', () => { const s = solve(1, -6); assert(!N.grade(s).passed); });
t('pattern mode fails; receipt shape', () => { const s = solve(2, -6); N.setMode(s, 'pattern'); assert(!N.grade(s).passed); const r = N.makeReceipt(solve(2, -6)); assert.strictEqual(r.schema, 2); assert.strictEqual(r.id, 'nav'); assert(r.passed && r.score === r.total); });

let bad = 0; T.forEach(([n, f]) => { try { f(); console.log('ok   ' + n); } catch (e) { bad++; console.log('FAIL ' + n + ': ' + e.message); } });
console.log(bad ? bad + ' failed' : 'all ' + T.length + ' passed'); process.exit(bad ? 1 : 0);
