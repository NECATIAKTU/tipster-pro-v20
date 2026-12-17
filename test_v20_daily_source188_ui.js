'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const data=JSON.parse(fs.readFileSync('v20_data/daily_source188_report.json','utf8'));
const source=fs.readFileSync('v20_daily_source188_ui.js','utf8');
async function render(report){
 const make=()=>({textContent:'',className:'',style:{},children:[],append(n){this.children.push(n)}});
 const nodes=Object.fromEntries(['status','summary','owners'].map(id=>[id,make()]));
 const sandbox={document:{getElementById:id=>nodes[id],createElement:make},fetch:async()=>({ok:true,json:async()=>report})};
 await vm.runInNewContext(source,sandbox);return nodes;
}
test('actual read-only report renders three owner groups and measured counts',async()=>{
 const n=await render(data);
 assert.match(n.status.textContent,/Yayın kapalı/);
 assert.equal(n.summary.children.length,8);
 assert.equal(n.owners.children.length,3);
 assert.equal(n.summary.children[0].children[0].textContent,String(data.routes.length));
});
test('production report rejected',async()=>{
 const n=await render({...data,production:true});
 assert.match(n.status.textContent,/doğrulanamadı/);
 assert.equal(n.summary.children.length,0);
});
