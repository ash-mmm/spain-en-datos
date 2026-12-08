import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {economyTopics,economyHref,economyFormat} from '../src/lib/economy.ts';
import {buildFinancePanel,financeSeries,financeDefaults,financeBars} from '../src/lib/public-finance.ts';
import {chartScale} from '../src/lib/annual-chart.ts';
const panels=Object.fromEntries(economyTopics.flatMap(t=>t.panels).map(id=>[id,buildFinancePanel(JSON.parse(readFileSync(new URL(`../data/processed/economy-${id}.json`,import.meta.url),'utf8')))]));
test('eleven direct routes, all views have usable defaults and strip raw evidence',()=>{
 assert.equal(economyTopics.length,11);assert.equal(new Set(economyTopics.map(t=>economyHref(t.id))).size,11);
 for(const p of Object.values(panels)){
  const {series}=financeSeries(p,financeDefaults(p),p.default_unit);
  assert.ok(series.length>0&&series.length<=60);
  assert.ok(series.some(s=>s.values.some(v=>v!==null)));
  assert.ok(!JSON.stringify(p).includes('evidence'));
 }
});
test('multiple demographics retain matching reference, units and empty defaults',()=>{
 for(const p of Object.values(panels)){
  const selection=Object.fromEntries(p.axes.map(a=>[a.key,a.options.slice(0,2).map(o=>o.id)]));
  let ids;
  for(const u of p.units){
   const s=financeSeries(p,selection,u.key).series;
   if(ids)assert.deepEqual(s.map(s=>s.id),ids);ids=s.map(s=>s.id);
  }
  assert.deepEqual(financeSeries(p,{},p.default_unit),financeSeries(p,financeDefaults(p),p.default_unit));
 }
 const p=panels['income-household'];const selected=financeSeries(p,{territory:[5,13,13],definition:[0,1]},'real');
 assert.equal(selected.total,6);assert.equal(selected.series.filter(s=>s.isReference).length,2);
 const persons=financeSeries(panels['income-person'],{sex:[1,2],age:[2,3],definition:[0]},'real');assert.equal(persons.total,4);
 assert.throws(()=>financeSeries(panels.gdp,{age:[1]},'million'),/Unsupported/);
});
test('more than 60 combinations is explicit, references deduplicated',()=>{
 const p=panels.births;const choices=Object.fromEntries(p.axes.map(a=>[a.key,a.options.map(o=>o.id)]));
 const result=financeSeries(p,choices,'count');assert.equal(result.total,8100);assert.deepEqual(result.series,[]);
 assert.equal(financeSeries(panels.gdp,{territory:[0,0]},'million').total,1);
});
test('negative growth, indices over 100, counts and euro formatting',()=>{
 assert.ok(chartScale([-10,3],'percent-change').floor<0);
 assert.ok(chartScale([150],'change').ceiling>=150);
 assert.equal(economyFormat(null,'euros'),'Sin dato');
 assert.equal(economyFormat(1234.5,'real'),'1.234,5 €');
 assert.match(economyFormat(-2,'growth'),/-2 %/);assert.match(economyFormat(20,'million'),/20 M€/);
 assert.equal(financeBars([-20,40]).positions[0].left,0);
 assert.equal(panels['per-capita'].years.at(-1),2024);
 assert.equal(panels['trade-goods'].series[2].values.million[6],null);
});
