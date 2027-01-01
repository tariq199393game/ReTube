const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:400,height:850}}); const errs=[]; p.on('pageerror',e=>errs.push(e.message));
await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|iptv-org|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google/,r=>r.abort());
await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(3500);
for (const [nav,q] of [['movies','غزل البنات'],['movies','عسل اسود'],['plays','ضيعة تشرين'],['plays','خباز'],['plays','مطلوب زوج']]){ await p.click('.navb[data-nav="'+nav+'"]'); await p.waitForTimeout(500);
  await p.click('#bSearch'); await p.fill('#bq',q); await p.waitForTimeout(500);
  console.log(nav,'«'+q+'»:', await p.$eval('#bBody', e=>e.innerText.replace(/\s+/g,' ').slice(0,90)));
  await p.fill('#bq',''); await p.keyboard.press('Escape'); await p.waitForTimeout(300); }
for (const nav of ['movies','plays']){ await p.click('.navb[data-nav="'+nav+'"]'); await p.waitForTimeout(700); for(let i=0;i<15;i++){await p.mouse.wheel(0,2000); await p.waitForTimeout(150);}
  console.log(nav,'rows:', await p.evaluate(()=>[...document.querySelectorAll('h2,h3,.rowt,.rt')].map(x=>x.innerText.trim()).filter(Boolean).slice(0,40).join(' | '))); }
console.log('errors', errs); await b.close()})()
