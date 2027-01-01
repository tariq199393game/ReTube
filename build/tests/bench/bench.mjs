// ReTube start-up under Node: the real app code (app.js) on the real catalog (seed.js), in happy-dom,
// from the first line to the first drawn tab. Prints a summary of what was drawn (checked by Fast Anything).
import { GlobalRegistrator } from '@happy-dom/global-registrator';
import fs from 'node:fs';
import vm from 'node:vm';

const here = new URL('.', import.meta.url).pathname;
GlobalRegistrator.register({ url: 'https://qanawat.app/', width: 400, height: 850,
  settings: { disableJavaScriptFileLoading: true, disableCSSFileLoading: true, disableIframePageLoading: true, navigator: { userAgent: 'Mozilla/5.0 (Linux; Android 14)' } } });

const shell = fs.readFileSync(here + 'shell.html', 'utf8');
document.documentElement.innerHTML = shell.replace(/^[\s\S]*?<html[^>]*>/i, '').replace(/<\/html>[\s\S]*$/i, '');
globalThis.fetch = () => Promise.reject(new Error('offline'));     // no network in the benchmark
globalThis.matchMedia ??= q => ({ matches: false, media: q, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} });
globalThis.requestIdleCallback = f => setTimeout(() => f({ timeRemaining: () => 8, didTimeout: false }), 1);
globalThis.IntersectionObserver ??= class { observe(){} unobserve(){} disconnect(){} };
globalThis.ResizeObserver ??= class { observe(){} unobserve(){} disconnect(){} };

const warm = here + 'warm.json';
if (fs.existsSync(warm) && !process.env.BENCH_COLD) for (const [k, v] of Object.entries(JSON.parse(fs.readFileSync(warm, 'utf8')))) localStorage.setItem(k, v);
const run = f => vm.runInThisContext(fs.readFileSync(here + f, 'utf8'), { filename: here + f });
const t0 = performance.now();
run('pre.js');
const tA = performance.now(); run('seed.js'); const tB = performance.now(); run('app.js'); const tC = performance.now();

// wait for the first drawn tab (rows with tiles), then report and stop
const until = Date.now() + 60_000;
const wait = () => new Promise(r => setTimeout(r, 5));
while (!document.querySelector('#bBody .tile') && Date.now() < until) await wait();
const ms = performance.now() - t0;
const tiles = [...document.querySelectorAll('#bBody .tile')];
const rows = [...document.querySelectorAll('#bBody .row h2, #bBody .row-h h2')].map(h => h.textContent.trim());
console.log('tab:', document.querySelector('.navb.on')?.dataset.nav);
console.log('rows:', rows.length, rows.slice(0, 8).join(' | '));
console.log('tiles:', tiles.length);
console.log('first:', tiles.slice(0, 12).map(t => (t.querySelector('.t-name')?.textContent || '').trim()).join(' | '));
if (process.env.BENCH_SAVE) fs.writeFileSync(warm, JSON.stringify(Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k)]))));
if (process.env.BENCH_TIME) console.error('startup ms:', ms.toFixed(0), '| seed.js', (tB-tA).toFixed(0), '| app.js top-level', (tC-tB).toFixed(0), '| to first tiles', (performance.now()-tC).toFixed(0));
process.exit(tiles.length ? 0 : 1);
