const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:400,height:850}});
await p.route(/ytimg|googleapis|gstatic|jsdelivr|nocookie|iptv-org|googleusercontent|youtube|githubusercontent|wikidata|anilist|tvmaze|drive\.google/,r=>r.abort());
await p.goto('file:///home/user/retube-src/assets/index.html'); await p.waitForSelector('.tile'); await p.waitForTimeout(3000);
await p.click('.navb[data-nav="movies"]'); await p.waitForTimeout(800);
for(let i=0;i<40;i++){await p.evaluate(()=>{for(const e of document.querySelectorAll('*')){if(e.scrollHeight>e.clientHeight+50 && getComputedStyle(e).overflowY.match(/auto|scroll/)) e.scrollTop+=1500;} window.scrollBy(0,1500);}); await p.waitForTimeout(150);}
const t=await p.evaluate(()=>document.body.innerText);
for (const k of ['كلاسيكيات السينما المصرية','أفلام عربية حديثة','أفلام مغاربية','أفلام لبنانية','أفلام هندية','كوميدي','أفلام متنوعة']) console.log(k, t.includes(k));
await b.close()})()
