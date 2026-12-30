'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const clone = x => JSON.parse(JSON.stringify(x));
const nfc = s => s.normalize('NFC');
const sameTitle = (a,b) => nfc(a) === nfc(b);
// Actual historical bundled source sentences; only display title is varied
// synthetically. No real data/user rename or native SwiftUI invocation.
const mist = Object.freeze({book:'雾港来信',key:'reader.sample.mist',page:0,quote:'雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。'});
const night = Object.freeze({book:'夜行手记',key:'reader.sample.night',page:0,quote:'灯塔背后的山坡挡住了镇上的灯。'});
function id(row,verb,scoped,evidence) {
  if (verb === 'open' && evidence !== null) return 'citation-'+evidence;
  if (!scoped) return (verb==='open'?'source-':'write-')+(row.page+1);
  const digest=createHash('sha256').update('atlas-pair-edition-v1\0'+nfc(row.key),'utf8').digest('hex');
  return 'atlas-pair-'+verb+'-v1-'+digest+'-p'+(row.page+1);
}
function projection(rows,{paired=true,evidence=null,qualify=true}={}) {
  const scoped=paired && evidence===null;
  const needs=qualify && scoped && rows.length===2 &&
    rows[0].key!==rows[1].key && sameTitle(rows[0].book,rows[1].book);
  return rows.map((r,i)=>{
    const qualifier=needs?'对照第 '+(i+1)+' 项':null;
    const unit=r.key.startsWith('owned.')?'段':'页';
    const openOld=scoped?'回到原文，《'+r.book+'》，第 '+(r.page+1)+' '+unit:
      evidence===null&&!r.key.startsWith('owned.')?'回到第 '+(r.page+1)+' 页':'回到原文';
    const editVerb=r.key.startsWith('owned.')&&!r.direct
      ?(r.note?'去阅读页编辑笔记':'去阅读页写笔记'):(r.note?'编辑笔记':'写笔记');
    const noteAvailable=evidence===null&&!r.sampleNoteSourceUnavailable;
    const editOld=scoped?editVerb+'，《'+r.book+'》，第 '+(r.page+1)+' '+unit:editVerb;
    const decorate=l=>qualifier?l+'，'+qualifier:l;
    return {visible:qualifier,owner:r.key,page:r.page,quoteBytes:Buffer.from(r.quote,'utf8').toString('hex'),
      openID:id(r,'open',scoped,evidence),openLabel:decorate(openOld),
      editID:noteAvailable?id(r,'write',scoped,evidence):null,editLabel:noteAvailable?decorate(editOld):null};
  });
}
const checkStable=(before,after)=>{
  assert.equal(before.length,after.length);
  for(let i=0;i<before.length;i++) for(const k of ['owner','page','quoteBytes','openID','editID']) assert.equal(after[i][k],before[i][k]);
};
let checks=0;
const test=fn=>{fn();checks++};
const dup=[{...mist,book:'同名版'},{...night,book:'同名版'}];
const frozen=clone(dup);
test(()=>{const old=projection(dup,{qualify:false}),next=projection(dup);
  assert.equal(old[0].openLabel,old[1].openLabel);assert.equal(old[0].editLabel,old[1].editLabel);
  assert.notEqual(next[0].openLabel,next[1].openLabel);assert.notEqual(next[0].editLabel,next[1].editLabel);
  assert.deepEqual(next.map(x=>x.visible),['对照第 1 项','对照第 2 项']);
  for(const x of next){assert.ok(x.openLabel.endsWith(x.visible));assert.ok(x.editLabel.endsWith(x.visible))}
  checkStable(old,next);assert.equal(new Set(next.flatMap(x=>[x.openID,x.editID])).size,4);});
test(()=>{const old=projection(dup),rev=projection([...dup].reverse());
  assert.deepEqual(rev.map(x=>x.visible),['对照第 1 项','对照第 2 项']);
  checkStable([...old].reverse(),rev);assert.ok(rev[0].openLabel.endsWith('对照第 1 项'));});
test(()=>assert.deepEqual(projection([mist,night]),projection([mist,night],{qualify:false})));
test(()=>{const sameEdition=[mist,{...mist,page:1,quote:'另一个已知测试片段'}];assert.deepEqual(projection(sameEdition),projection(sameEdition,{qualify:false}))});
test(()=>assert.deepEqual(projection([dup[0]],{paired:false}),projection([dup[0]],{paired:false,qualify:false})));
test(()=>{const actual=projection(dup,{evidence:123});assert.deepEqual(actual,projection(dup,{evidence:123,qualify:false}));assert.equal(actual[0].openID,'citation-123');assert.equal(actual[0].editID,null);assert.equal(actual[0].editLabel,null)});
test(()=>{const rows=[{...mist,book:'Cafe\u0301'},{...night,book:'Café'}];const old=projection(rows,{qualify:false}),next=projection(rows);assert.equal(next[0].visible,'对照第 1 项');assert.equal(next[1].visible,'对照第 2 项');checkStable(old,next)});
test(()=>{const rows=[{...dup[0],note:true},{...dup[1],note:false}];const old=projection(rows,{qualify:false}),next=projection(rows);assert.ok(next[0].editLabel.startsWith('编辑笔记'));assert.ok(next[1].editLabel.startsWith('写笔记'));checkStable(old,next)});
test(()=>{const rows=[dup[0],{...dup[1],page:2}];const next=projection(rows);assert.equal(next[1].visible,'对照第 2 项');checkStable(projection(rows,{qualify:false}),next)});
test(()=>{assert.deepEqual(dup,frozen);for(const row of dup){assert.ok(!projection(dup).some(x=>x.visible.includes(row.key)))}});
test(()=>{const rows=[{...dup[0],key:'owned.'+'a'.repeat(64),note:true},{...dup[1],key:'owned.'+'b'.repeat(64),direct:true}];const next=projection(rows);assert.ok(next[0].editLabel.startsWith('去阅读页编辑笔记'));assert.ok(next[1].editLabel.startsWith('写笔记'));assert.ok(next[0].openLabel.includes('第 1 段'));assert.ok(next[1].openLabel.endsWith('对照第 2 项'));checkStable(projection(rows,{qualify:false}),next)});
test(()=>{const rows=[{...dup[0],sampleNoteSourceUnavailable:true},dup[1]];const next=projection(rows);assert.equal(next[0].editID,null);assert.equal(next[0].editLabel,null);assert.ok(next[0].openLabel.endsWith('对照第 1 项'));checkStable(projection(rows,{qualify:false}),next)});
console.log('PAIR_DISPLAY_QUALIFIER_MODEL_OK controls='+checks+' native=NOT_RUN');
