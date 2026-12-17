'use strict';
const fs=require('node:fs');
const read=name=>JSON.parse(fs.readFileSync('v20_data/'+name+'.json','utf8'));
const locks=read('locks');
for(const name of ['top','package','power']) {
  const {validate}=require('./v20_'+name+'_panel.js');
  const data=read(name+'_panel');
  validate(data,locks);
  require('node:assert/strict').throws(()=>validate({...data,production:true},locks));
  console.log(name+': offline contract and publication guard OK');
}
