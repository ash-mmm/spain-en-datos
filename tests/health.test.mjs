import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {healthTopics,healthHref,healthFormat} from '../src/lib/health.ts';
import {buildFinancePanel,financeSeries,financeDefaults,financeBars} from '../src/lib/public-finance.ts';
import {chartScale} from '../src/lib/annual-chart.ts';
const panels=Object.fromEntries(healthTopics.flatMap(t=>t.panels).map(id=>[id,buildFinancePanel(JSON.parse(readFileSync(new URL(`../data/processed/health-${id}.json`,import.meta.url),'utf8')))]));
test('seven direct routes, all views have valid defaults and compact payloads',()=>{
 assert.equal(healthTopics.length,7);assert.equal(new Set(healthTopics.map(t=>healthHref(t.id))).size,7);
 for(const p of Object.values(panels)){
  const {series}=financeSeries(p,financeDefaults(p),p.default_unit);
  assert.ok(series.length>0&&series.length<=60);assert.ok(series.some(s=>s.values.some(v=>v!==null)));
  assert.ok(!JSON.stringify(p).includes('evidence'));
  assert.deepEqual(financeSeries(p,{},p.default_unit),financeSeries(p,financeDefaults(p),p.default_unit));
 }
});
test('supported filters and matching national comparisons; no invented cross-table dimensions',()=>{
 const p=panels['health-region'];const r=financeSeries(p,{territory:[5,13,13],sex:[1,2],category:[1]},'percent');
 assert.equal(r.total,6);assert.equal(r.series.filter(s=>s.isReference).length,2);
 assert.throws(()=>financeSeries(p,{age:[1]},'percent'),/Unsupported/);
 assert.throws(()=>financeSeries(panels['mental-birthplace'],{nationality:[1]},'percent'),/Unsupported/);
 assert.throws(()=>financeSeries(panels['surgical-wait'],{sex:[1]},'days'),/Unsupported/);
 const selection={territory:[5,13],specialty:[0,1]};
 assert.deepEqual(financeSeries(panels['surgical-wait'],selection,'days').series.map(s=>s.id),financeSeries(panels['surgical-wait'],selection,'count').series.map(s=>s.id));
});
test('snapshots use bars, time series retain gaps; units do not inherit EPA annotations',()=>{
 for(const p of Object.values(panels))if(p.years.length===1)assert.equal(p.bars,true);
 assert.equal(panels['surgical-wait'].years.length,9);assert.equal(panels.discharges.years.at(-1),2023);
 assert.ok(chartScale([5301878],'count').ceiling>5301878);assert.ok(chartScale([269],'change').ceiling>=269);
 assert.equal(healthFormat(null,'count'),'Sin dato');assert.equal(healthFormat(122,'days'),'122 días');assert.equal(healthFormat(20,'percent'),'20 %');
 assert.equal(financeBars([null,10]).positions[0].width,0);
 const p=panels['health-region'];const selection=Object.fromEntries(p.axes.map(a=>[a.key,a.options.map(o=>o.id)]));
 const r=financeSeries(p,selection,'percent');assert.ok(r.total>60);assert.deepEqual(r.series,[]);
});
