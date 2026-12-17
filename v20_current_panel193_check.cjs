'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),{validate}=require('./v20_current_panel193');
const d=JSON.parse(fs.readFileSync(process.argv[2]||'v20_data/current_panel193.json','utf8'));
const owners=JSON.parse(fs.readFileSync('motor_ulke_dagilimi.json','utf8'));
const live=validate(d,owners,Date.now());
assert.equal(d.production,false);
if(process.argv[3]){
 const r=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
 assert.equal(d.receipt_sha256,r.sha256);
 assert.equal(d.as_of,r.output.as_of);
}
console.log('Current read-only feed: '+live.rows.length+' future fixtures, source scope '+d.daily_route_count);
