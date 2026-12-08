import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {transportTopics,transportFormat,transportHref} from '../src/lib/transport.ts';
import {buildFinancePanel,financeDefaults,financeSeries,financeBars} from '../src/lib/public-finance.ts';
const panels=Object.fromEntries(transportTopics.flatMap(t=>t.panels).map(id=>[id,buildFinancePanel(JSON.parse(readFileSync(`data/processed/transport-${id}.json`,'utf8')))]));
test('all nine routes have real data and valid defaults',()=>{
 assert.equal(transportTopics.length,9);assert.equal(new Set(transportTopics.map(t=>transportHref(t.id))).size,9);
 for(const p of Object.values(panels)){
  const r=financeSeries(p,financeDefaults(p),p.default_unit);
  assert.ok(r.total>0&&r.total<=60);assert.ok(r.series.some(s=>s.values.some(v=>v!==null)),p.id);
  assert.deepEqual(r,financeSeries(p,{},p.default_unit));
  for(const unit of p.units)assert.ok(financeSeries(p,financeDefaults(p),unit.key).series.length);
 }
});
test('regional comparison deduplicates Spain, city has no false national reference',()=>{
 const r=financeSeries(panels.bus,{territory:[0,1,2,2]},'thousand-passengers');assert.equal(r.total,3);assert.equal(r.series.filter(s=>s.isReference).length,1);
 assert.equal(panels.city.reference,null);
 assert.throws(()=>financeSeries(panels.bus,{sex:[0]},'thousand-passengers'));
});
test('demographic filters combine only within the published snapshot',()=>{
 const p=panels['safety-demographics'];const r=financeSeries(p,{sex:[0,1],age:[0,1]},'people');assert.equal(r.total,4);
 assert.deepEqual(r.series.map(s=>s.values[0]),[18,147,11,46]);
 assert.throws(()=>financeSeries(p,{nationality:[0]},'people'));
 assert.equal(p.years.length,1);assert.ok(p.bars);
});
test('units preserve selections, missing values and count scale',()=>{
 const p=panels.airports;const selection={airport:[0,1]};
 const a=financeSeries(p,selection,'passengers'),b=financeSeries(p,selection,'kg');
 assert.deepEqual(a.series.map(s=>s.id),b.series.map(s=>s.id));assert.notDeepEqual(a.series.map(s=>s.values),b.series.map(s=>s.values));
 assert.equal(transportFormat(null,'kg'),'Sin dato');assert.match(transportFormat(1200,'km'),/1.200 km/);
 assert.equal(financeBars([1000,2000,null]).positions[1].width,100);
 assert.ok(panels.city.series.some(s=>s.values['thousand-passengers'][0]===null));
 assert.ok(panels.airports.series.some(s=>s.values.passengers.some(v=>v===null)));
 assert.equal(financeSeries(panels.ports,{port:panels.ports.axes[0].options.map(o=>o.id),category:[0,1,2]},'passengers').total,87);
});
