'use strict';
// Run inside GitHub Actions (Chromium via Playwright). Never mock source data.
const {chromium}=require('playwright'), assert=require('node:assert/strict');
const fs=require('node:fs'), path=require('node:path'), http=require('node:http');
const dir=path.resolve(process.argv[2]||'site195'), feed=JSON.parse(fs.readFileSync(path.join(dir,'v20_data/current_panel193.json')));
const owners=JSON.parse(fs.readFileSync(path.join(dir,'motor_ulke_dagilimi.json')));
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8'};
const server=http.createServer((req,res)=>{
 const url=new URL(req.url,'http://localhost');
 // Reproduce a GitHub project Pages site, not a root-hosted app.
 if(!url.pathname.startsWith('/tipster-pro-v20/')){res.writeHead(404).end();return}
 const file=path.resolve(dir,decodeURIComponent(url.pathname.slice('/tipster-pro-v20/'.length))||'index.html');
 if(!file.startsWith(dir+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile()){res.writeHead(404).end();return}
 res.setHeader('Content-Type',mime[path.extname(file)]||'application/octet-stream');fs.createReadStream(file).pipe(res);
});
(async()=>{
 let browser;
 try {
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const base='http://127.0.0.1:'+server.address().port+'/tipster-pro-v20/';
 browser=await chromium.launch({headless:true});
 const pages=['index.html','v20_mobile168.html','v20_banko171.html','v20_power172.html','v20_foryou173.html','v20_archive182.html','v20_match181.html','v20_live180.html','v20_lab177.html?lab=mersin','v20_lab177.html?lab=olympus','v20_research174.html','v20_audit193.html','v20_daily_source188.html','v20_e2e186.html','v20_fixture185.html','v20_owner_review187.html','v20.html',...Object.keys(owners).map(m=>'v20_motor_mobile169.html?motor='+encodeURIComponent(m)),'v20_percent176.html?motor=PUSULA%20X'];
 let checked=0;
 for(const width of [320,390,430,1280]){
  const page=await browser.newPage({viewport:{width,height:844},deviceScaleFactor:1,isMobile:width<500,hasTouch:width<500});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('response',r=>{if(r.status()>=400&&!r.url().endsWith('/favicon.ico'))errors.push(r.status()+' '+r.url())});
  async function open(route){
   errors.length=0;
   const response=await page.goto(base+route,{waitUntil:'networkidle'});
   assert.equal(response.status(),200,route);
   assert.deepEqual(errors,[],route);
   const sizes=await page.evaluate(()=>({doc:document.documentElement.scrollWidth,inner:innerWidth,body:document.body.scrollWidth}));
   assert.ok(sizes.doc<=width+1&&sizes.body<=width+1&&sizes.inner<=width+1,route+' '+width+' '+JSON.stringify(sizes));
   checked++;
  }
  for(const route of pages)await open(route);
  for(const [group,count] of [
  ['V20',10],
  ['OLYMPUS',6],
  ['MERSIN',6]
]){
  await open('v20_merkez205.html?group='+group);

  assert.equal(
    await page.locator('#motor option').count(),
    count
  );

  assert.equal(
    await page.locator('#menu button').count(),
    17
  );

  for(let i=0;i<17;i++){
    await page.locator('#menu button').nth(i).click();
  }

  assert.deepEqual(errors,[]);

  assert.ok(await page.evaluate(
    ()=>document.documentElement.scrollWidth<=innerWidth+1
  ));
}

await open('v20_merkez205.html?group=ALL');
await open('v20_merkez205.html?group=STAR');
  const active=feed.rows.find(r=>Date.parse(r.fixture.tarih)>Date.now()&&Object.hasOwn(r.predictions,r.owner));
  if(active){
   await open('v20_motor_mobile169.html?motor='+encodeURIComponent(active.owner));
   await page.locator('#search').fill(active.fixture.ev);
   const href='v20_match181.html?'+new URLSearchParams({source:'current',id:active.id,kickoff:active.fixture.tarih});
   const link=page.locator('#rows a').filter({hasText:'Tüm motorları gör'}).and(page.locator('a[href="'+href+'"]'));
   assert.equal(await link.count(),1);
   await page.locator('details summary').first().click();
   await page.getByRole('button',{name:/Doğru/}).click();
   assert.ok(await page.locator('#detail').isVisible());
   await page.getByRole('button',{name:/Yanlış/}).click();
   await open(href);
   assert.ok(await page.locator('#detail').isVisible());
   assert.equal(await page.locator('#motors .motorcard').count(),Object.keys(active.predictions).length);
   await page.locator('#motors summary').first().click();
   assert.ok(await page.locator('#motors .probgrid').first().isVisible());
  }
  await open('v20_percent176.html?motor=OLYMPUS%20LAB');
  assert.match(await page.locator('#out').innerText(),/yüzde gösterilmez/);
  await page.close();
 }
 console.log(JSON.stringify({viewport_widths:[320,390,430,1280],page_checks:checked,production:false,publication_blocked:true}));
 }finally{if(browser)await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
