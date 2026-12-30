const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const adapter = require('../docs/demo/adapter.js');
const root = path.join(__dirname,'..','docs','demo');
const names=['options','orders','cases','lines','invoices','allocations'];
const snapshot=adapter.prepare(Object.fromEntries(names.map(n=>[n,JSON.parse(fs.readFileSync(path.join(root,n+'.json'),'utf8'))])));
const fixtures=JSON.parse(fs.readFileSync(path.join(__dirname,'public_demo_fixtures.json'),'utf8'));
let checks=0;
for(let fixture of fixtures){
  let got=adapter.calculate(snapshot,fixture.filter);
  for(let period of ['current','previous']){
    for(let [key,expected] of Object.entries(fixture[period])){
      let actual=got[period][key];
      if(typeof expected==='number') assert.ok(typeof actual==='number'&&Math.abs(actual-expected)<1e-6, JSON.stringify({filter:fixture.filter,period,key,expected,actual}));
      else assert.equal(actual,expected,JSON.stringify({filter:fixture.filter,period,key}));
      checks++;
    }
  }
  assert.equal(got.queue.length,got.current.cases);
  assert.equal(got.pareto.reduce((s,x)=>s+x.cases,0),got.current.cases);
  assert.ok(Math.abs(got.aging.reduce((s,x)=>s+x.amount,0)-got.current.outstanding)<1e-6);
  checks+=3;
}
let baseline=adapter.calculate(snapshot,{start:'2026-01-01',end:'2026-09-30'});
assert.equal(baseline.current.orders,1500);
assert.equal(baseline.current.cases,1136);
assert.equal(baseline.current.otif,71.03);
const selected=baseline.queue.find(x=>x.severity==='Critical'),s={};
let body={exception_id:selected.exception_id,assignee:'Billing',note:'Synthetic evidence review',version:0};
for(let status of ['Assigned','Investigating','Escalated','Resolved']){
  adapter.update(snapshot,s,{...body,status},'2026-09-30T12:00:00Z');body.version++;
}
assert.equal(s[selected.exception_id].history.length,4);
assert.equal(s[selected.exception_id].status,'Resolved');
assert.throws(()=>adapter.update(snapshot,s,{...body,status:'Investigating',version:0},'2026-09-30T12:00:00Z'),/refresh/);
assert.equal(adapter.calculate(snapshot,{start:'2026-01-01',end:'2026-09-30'},s).current.cases,baseline.current.cases);
assert.throws(()=>adapter.calculate(snapshot,{start:'2026-10-01',end:'2026-09-30'}),/valid period/);
console.log('Public demo parity:',fixtures.length,'filters × 2 periods;',checks,'KPI/reconciliation assertions; workflow lifecycle and invalid cases passed.');
