import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {socialProtectionTopics,socialProtectionHref,socialProtectionFormat} from '../src/lib/social-protection.ts';
import {buildFinancePanel,financeDefaults,financeSeries,financeBars} from '../src/lib/public-finance.ts';
import {chartScale} from '../src/lib/annual-chart.ts';
const panels=Object.fromEntries(socialProtectionTopics.flatMap(t=>t.panels).map(id=>[id,buildFinancePanel(JSON.parse(readFileSync(`data/processed/social-protection-${id}.json`,'utf8')))]));
test('nine complete pages only, with usable default data and direct URLs',()=>{
  assert.equal(socialProtectionTopics.length,9);
  assert.equal(new Set(socialProtectionTopics.map(t=>socialProtectionHref(t.id))).size,9);
  for(const t of socialProtectionTopics) assert.ok(!['clases-pasivas','dependencia-cuidados','cese-actividad'].includes(t.id));
  for(const p of Object.values(panels)){
    const result=financeSeries(p,financeDefaults(p),p.default_unit);
    assert.ok(result.total>0&&result.total<=60,p.id);
    assert.ok(result.series.some(s=>s.values.some(v=>v!==null)),p.id);
    assert.deepEqual(result,financeSeries(p,{},p.default_unit));
    for(const u of p.units) assert.ok(financeSeries(p,financeDefaults(p),u.key).series.length);
  }
});
test('matching references deduplicate Spain and unsupported demographic joins fail',()=>{
  const p=panels['pnc-regions'];const s=financeSeries(p,{territory:[0,5,13,5],sex:[1,2],category:[1,2]},p.default_unit);
  assert.equal(s.total,12);assert.equal(s.series.filter(r=>r.isReference).length,4);
  assert.throws(()=>financeSeries(p,{age:[0]},p.default_unit));
  assert.throws(()=>financeSeries(panels['imv-nationality'],{sex:[1]},'holders'));
  assert.throws(()=>financeSeries(panels['pension-regions'],{sex:[1]},'pensions'));
  assert.throws(()=>financeSeries(panels['pensions'],{nationality:[0]},'pensions'));
});
test('units preserve filters, defaults can be restored and styles stay stable',()=>{
  const p=panels.pensions;const selection={sex:[1,2],category:[1,2]};
  const a=financeSeries(p,selection,'pensions'),b=financeSeries(p,selection,'monthly-euros');
  assert.equal(a.total,4);assert.deepEqual(a.series.map(s=>[s.id,s.style]),b.series.map(s=>[s.id,s.style]));
  assert.notDeepEqual(a.series.map(s=>s.values),b.series.map(s=>s.values));
  assert.deepEqual(financeSeries(p,{sex:[],category:[]},'pensions'),financeSeries(p,financeDefaults(p),'pensions'));
  const over=financeSeries(panels['incapacity-age'],{sex:[0,1,2],age:[0,1,2,3,4,5,6,7,8,9,10],degree:[0,1,2,3]},'pensions');
  assert.equal(over.total,132);assert.equal(over.series.length,0);
});
test('dated snapshots use bars; counts and euros have a zero-based uncapped scale',()=>{
  for(const id of ['imv-nationality','pnc-regions','unemployment-nationality']){
    assert.deepEqual(panels[id].years,[2025]);assert.equal(panels[id].bars,true);
  }
  const scale=chartScale([10354588.4,null], 'change');assert.equal(scale.floor,0);assert.ok(scale.ceiling>10354588);
  assert.equal(financeBars([1000000,null]).positions[0].width,100);
  assert.equal(socialProtectionFormat(null,'million'),'Sin dato');
  assert.match(socialProtectionFormat(1200,'monthly-euros'),/1.200 €\/mes/);
  assert.match(socialProtectionFormat(695020.75,'pensions'),/695.020,75/);
});
test('nationality is about holders or foreign recipients, never synthetic person profiles',()=>{
  const p=panels['imv-nationality'];const r=financeSeries(p,financeDefaults(p),'holders');
  assert.deepEqual(r.series.map(s=>s.values[0]),[640528,136135,261]);
  assert.deepEqual(p.axes.map(a=>a.key),['territory','nationality']);
  assert.deepEqual(panels['unemployment-nationality'].axes.map(a=>a.key),['nationality']);
});
