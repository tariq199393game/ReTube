const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:400,height:850},deviceScaleFactor:2}); const errs=[]; p.on('pageerror',e=>errs.push(e.message));
await p.route(/fonts\./,r=>r.abort());
await p.goto('file:///home/user/retube-src/review2/index.html'); await p.waitForTimeout(500);
console.log('rows', await p.$$eval('#list li', e=>e.length), '|', await p.textContent('#cnt'));
await p.click('[data-tab="مسرحيات"]'); console.log('plays rows', await p.$$eval('#list li', e=>e.length));
await p.click('[data-tab="الكل"]'); await p.click('#list li:nth-child(2) input'); await p.click('#list li:nth-child(3) input'); console.log(await p.textContent('#cnt'));
await p.screenshot({path:'/tmp/claude-0/s/376178886081/scratchpad/review2.png'});
console.log('errors', errs); await b.close()})()
