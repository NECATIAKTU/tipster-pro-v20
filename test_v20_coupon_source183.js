'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),C=require('./v20_coupon_source183');
const row={engine:'PUSULA X',id:'1',choice:'2.5 UST'};
const g={coupon_id:'POWER:2026-12-14',created_at:'2026-12-14T06:00:00Z',production:false,publication_blocked:true,rows:[row],expected_engines:['PUSULA X']};
const state={schema_version:1,production:false,publication_blocked:true,archives:{banko:{},foryou:{},power:{'2026-12-14':g}}};
test('canonical archive merges with earlier dates without mutating sources',()=>{const old={'2026-12-13':{rows:[row]}};const x=C.merge('power',old,state);assert.equal(Object.keys(x).length,2);assert.equal(Object.keys(old).length,1)});
test('same day conflicting coupon never silently replaces old archive',()=>{assert.throws(()=>C.merge('power',{'2026-12-14':{rows:[{...row,id:'2'}]}},state));assert.equal(C.merge('power',{'2026-12-14':{rows:[row]}},state)['2026-12-14'],g)});
test('unknown schema or production flags fail closed, missing canonical supports old releases',()=>{assert.throws(()=>C.merge('power',{}, {...state,publication_blocked:false}));const legacy={'x':{rows:[]}};assert.equal(C.merge('power',legacy,null),legacy)});
