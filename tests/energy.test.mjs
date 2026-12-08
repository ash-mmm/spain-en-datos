import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {energyTopics,energyFormat} from '../src/lib/energy.ts';
import {buildFinancePanel,financeDefaults,financeSeries} from '../src/lib/public-finance.ts';
const panels=Object.fromEntries(energyTopics.flatMap(t=>t.panels).map(id=>[id,buildFinancePanel(JSON.parse(readFileSync(`data/processed/energy-${id}.json`,'utf8')))]));
test('eight pages have usable views and reset defaults',()=>{
 assert.equal(energyTopics.length,8);
 for(const p of Object.values(panels)){
  const result=financeSeries(p,financeDefaults(p),p.default_unit);
  assert.ok(result.series.length>0&&result.total<=60);
  assert.ok(result.series.some(s=>s.values.some(v=>v!==null)),p.id);
  assert.deepEqual(result,financeSeries(p,{},p.default_unit));
 }
});
test('regional references match technologies; unsupported demographic filters rejected',()=>{
 const p=panels['capacity-regions'];const result=financeSeries(p,{territory:[1,2],technology:[0,1]},'mw');
 assert.equal(result.total,6);assert.equal(result.series.filter(s=>s.isReference).length,2);
 assert.throws(()=>financeSeries(p,{sex:[1]},'mw'));
 assert.equal(energyFormat(null,'price'),'Sin dato');assert.equal(energyFormat(.2345,'price'),'0,2345 €/kWh');
 assert.equal(panels['electricity-households'].axes.at(-1).key,'semester');
 assert.equal(panels.generation.years.at(-1),2024);
});
