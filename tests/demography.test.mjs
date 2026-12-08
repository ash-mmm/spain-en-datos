import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {demographicDefaults,demographicSeries,pyramidRows,demographicFormat} from '../src/lib/demography.ts';
import {populationTopics} from '../src/lib/population-topics.ts';
import {lineSegments} from '../src/lib/annual-rates.ts';
import {chartScale} from '../src/lib/annual-chart.ts';
const directory=new URL('../data/processed/demography/',import.meta.url);
const panels=Object.fromEntries(readdirSync(directory).map(f=>{const d=JSON.parse(readFileSync(new URL(f,directory)));return[d.id,d];}));
test('all ten pages have real exports, supported defaults and unique coordinates',()=>{
  assert.equal(populationTopics.length,11);
  for(const topic of populationTopics.filter(t=>t.panels.length)) for(const id of topic.panels){
    const p=panels[id];assert.ok(p,id);
    assert.equal(new Set(p.series.map(s=>s.dimensions.join('/'))).size,p.series.length);
    for(const s of p.series){assert.equal(s.values.length,p.years.length);assert.ok(s.values.every(v=>v===null||Number.isFinite(v)));}
    const selected=demographicSeries(p,demographicDefaults(p));
    if(p.chart!=='pyramid'){assert.ok(!selected.tooMany,id);assert.ok(selected.series.length,id);assert.ok(selected.series.some(s=>s.values.some(v=>v!==null)),id);}
    assert.deepEqual(demographicSeries(p,{}),selected);
  }
});
test('national reference matches every other selection and is deduplicated',()=>{
  for(const id of ['nationality-groups','external-current','residence-authorisations','acquisitions-age']){
    const p=panels[id];const f={...demographicDefaults(p),territory:[5,13],sex:[1,2]};
    const chosen=demographicSeries(p,f).series;assert.equal(chosen.length, id==='external-current'?18:6);
    assert.equal(chosen.filter(s=>s.isReference).length,id==='external-current'?6:2);
    assert.equal(new Set(chosen.map(s=>s.id)).size,chosen.length);
    assert.deepEqual(demographicSeries(p,{...f,territory:[0,5,13,0]}).series,chosen);
  }
});
test('shares use the matching total and preserve unknown denominators',()=>{
  const p=panels['nationality-groups'];const f={...demographicDefaults(p),territory:[5],sex:[2],age:[2]};
  const count=demographicSeries(p,f).series,share=demographicSeries(p,f,true).series;
  const ci=p.axes.findIndex(a=>a.key==='nationality');
  for(let i=0;i<count.length;i++){
    const coords=count[i].id.split('/').map(Number);coords[ci]=0;
    const totals=p.series.find(s=>s.dimensions.join('/')===coords.join('/'));
    count[i].values.forEach((v,j)=>assert.equal(share[i].values[j],v===null||!totals.values[j]?null:v/totals.values[j]*100));
    assert.deepEqual(count[i].style,share[i].style);
  }
  const fake=structuredClone(p);fake.series.forEach(s=>{if(s.dimensions[ci]===0)s.values.fill(0);});
  assert.ok(demographicSeries(fake,f,true).series.every(s=>s.values.every(v=>v===null)));
});
test('classification breaks keep observations but never connect across the break',()=>{
  assert.deepEqual(lineSegments([1,2,3,null,5],[2]),[[{index:0,value:1},{index:1,value:2}],[{index:2,value:3}],[{index:4,value:5}]]);
  const p=panels['nationality-groups'];const b=p.breaks[0];assert.ok(b);
  const s=demographicSeries(p,{...demographicDefaults(p),[b.axis]:[b.category]}).series[0];
  assert.ok(s.breakBefore.includes(p.years.indexOf(b.year)));
  assert.equal(s.values.length,9);
});
test('pyramid has positive, disjoint five-year values with published sex totals',()=>{
  const p=panels['age-pyramid'],bands=panels['age-bands'];
  const rows=pyramidRows(p,5,2025);assert.equal(rows.length,21);
  for(const [sex,key] of [[1,'male'],[2,'female']]){
    const total=bands.series.find(s=>s.dimensions.join('/')===[5,sex,0].join('/')).values.at(-1);
    assert.equal(rows.reduce((v,r)=>v+r[key],0),total);
  }
});
test('negative balances, missing values, limits and unsupported filters',()=>{
  const p=panels['external-current'];const chosen=demographicSeries(p,demographicDefaults(p));
  assert.equal(chartScale([-100,200],'change').floor<0,true);
  assert.equal(demographicFormat(null),'Sin dato');
  assert.equal(demographicSeries(p,Object.fromEntries(p.axes.map(a=>[a.key,a.options.map(o=>o.id)]))).tooMany,true);
  assert.ok(!panels['external-nationality-in'].axes.some(a=>['sex','age'].includes(a.key)));
  assert.ok(!panels['arrivals-routes'].axes.some(a=>['sex','age','nationality'].includes(a.key)));
  assert.deepEqual(demographicSeries(p,{...demographicDefaults(p),invented:[99]}),chosen);
  assert.equal(p.years[0],2021);assert.equal(panels['external-history'].years.at(-1),2020);
});
