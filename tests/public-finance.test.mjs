import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {buildFinancePanel,financeTopics,financeHref,financeDefaults,financeSeries,financeFormat,financeBars} from '../src/lib/public-finance.ts';
import {chartScale} from '../src/lib/annual-chart.ts';
import {lineSegments} from '../src/lib/annual-rates.ts';
const ids=[...new Set(financeTopics.flatMap(t=>t.panels))];
const raw=Object.fromEntries(ids.map(id=>[id,JSON.parse(readFileSync(new URL(`../data/processed/public-finance-${id}.json`,import.meta.url),'utf8'))]));
const panels=Object.fromEntries(ids.map(id=>[id,buildFinancePanel(raw[id])]));
test('nine tabs have direct routes and usable defaults with actual source coverage',()=>{
  assert.equal(financeTopics.length,9);assert.equal(new Set(financeTopics.map(t=>financeHref(t.id))).size,9);
  for(const p of Object.values(panels)){
    const selected=financeSeries(p,financeDefaults(p),p.default_unit);
    assert.ok(selected.series.length>0);assert.ok(selected.series.every(s=>s.values.some(v=>v!==null)));
    assert.ok(!p.axes.some(a=>['age','sex','nationality'].includes(a.key)));
    assert.ok(!JSON.stringify(p).includes('source_context'));assert.ok(!JSON.stringify(p).includes('evidence'));
  }
  assert.equal(panels.destination.years.at(-1),2024);assert.equal(panels.balance.years.at(-1),2025);
  assert.equal(panels.pensions.years[0],2020);
});
test('unit switches retain combinations, empty filters use defaults, and each source value survives projection',()=>{
  for(const p of Object.values(panels)){
    const selection=financeDefaults(p);
    for(const a of p.axes) selection[a.key]=a.options.slice(0,2).map(o=>o.id);
    let identifiers;
    for(const u of p.units){
      const selected=financeSeries(p,selection,u.key);
      if(identifiers)assert.deepEqual(selected.series.map(s=>s.id),identifiers);
      identifiers=selected.series.map(s=>s.id);
      for(const s of selected.series)assert.deepEqual(s.values,p.series.find(r=>r.dimensions.join('/')===s.id).values[u.key]);
    }
    assert.deepEqual(financeSeries(p,Object.fromEntries(p.axes.map(a=>[a.key,[]])),p.default_unit),financeSeries(p,financeDefaults(p),p.default_unit));
  }
});
test('regional references match concepts and are deduplicated, rather than labelled as all Spain',()=>{
  const p=panels.regions;const selected=financeSeries(p,{territory:[5,12,5],category:[0,1]},'million');
  assert.equal(selected.total,6);assert.equal(selected.series.filter(s=>s.isReference).length,2);
  assert.equal(new Set(selected.series.map(s=>s.id)).size,6);
  assert.ok(selected.series.filter(s=>s.isReference).every(s=>s.label.startsWith('Conjunto de comunidades')));
  const over=financeSeries(p,{territory:p.axes[0].options.map(o=>o.id),category:p.axes[1].options.map(o=>o.id)},'million');
  assert.equal(over.total,144);assert.deepEqual(over.series,[]);
});
test('negative balances, debt above 100% and missing observations use suitable scales',()=>{
  const balance=financeSeries(panels.balance,{},'million').series.flatMap(s=>s.values);
  assert.ok(chartScale(balance,'change').floor<0);
  assert.ok(chartScale([100.49,120],'percent-change').ceiling>120);
  assert.equal(financeFormat(null,'million'),'Sin dato');
  assert.match(financeFormat(1.234567,'million'),/1,234567 M€/);
  const bars=financeBars([-20,40,null]);
  assert.ok(Math.abs(bars.zero-100/3)<1e-10);
  assert.equal(bars.positions[0].left,0);
  assert.equal(bars.positions[0].width,bars.zero);
  assert.equal(bars.positions[1].left,bars.zero);
  assert.ok(Math.abs(bars.positions[1].width-200/3)<1e-10);
  assert.equal(bars.positions[2].width,0);
  assert.equal(financeBars([0,10]).zero,0);
  assert.equal(lineSegments([1,null,3]).length,2);
});
test('styles remain distinct for widely separated regional combinations',()=>{
  const s=financeSeries(panels.regions,{territory:[0,7,15],category:[0,1]},'million').series;
  assert.equal(new Set(s.map(s=>JSON.stringify(s.style))).size,s.length);
});
test('unsupported filters and malformed exports fail explicitly',()=>{
  assert.throws(()=>financeSeries(panels.debt,{age:[1]},'million'),/Unsupported/);
  assert.throws(()=>financeSeries(panels.debt,{scope:[999]},'million'),/Unknown/);
  assert.throws(()=>financeSeries(panels.debt,{},'count'),/Unsupported/);
  const bad=structuredClone(raw.debt);bad.series.push(bad.series[0]);assert.throws(()=>buildFinancePanel(bad),/Duplicate/);
});
