/* Browser-local data adapter. Same synthetic SQL facts and UI, no server or network writes. */
const OtcStatic = (() => {
  const SNAPSHOT = '2026-09-30', START='2026-07-01', DAY=86400000;
  const names=['options','orders','cases','lines','invoices','allocations'];
  const dateNum = s => Date.parse(s+'T00:00:00Z');
  const dayDiff = (a,b) => Math.round((dateNum(b)-dateNum(a))/DAY);
  const shifted = (d,n) => new Date(dateNum(d)+n*DAY).toISOString().slice(0,10);
  const sum=(arr,key)=>arr.reduce((v,r)=>v+(r[key]??0),0);
  const count=(arr,test)=>arr.filter(test).length;
  const avg=(arr,key)=>{let a=arr.map(r=>r[key]).filter(v=>v!=null);return a.length?a.reduce((x,y)=>x+y,0)/a.length:null};
  const ratio=(n,d,m=100)=>d&&n!=null?Math.round((n*m/d+Number.EPSILON)*100)/100:null;
  const cmp=(a,b)=>a<b?-1:a>b?1:0;
  const group=(arr,key)=>{let g=new Map();for(let x of arr){let v=typeof key==='function'?key(x):x[key];if(!g.has(v))g.set(v,[]);g.get(v).push(x)}return g};
  const unpack=obj=>obj.rows.map(row=>Object.fromEntries(obj.columns.map((k,i)=>[k,row[i]])));
  let pending;
  function prepare(raw){
    let d={options:raw.options};for(let n of names.slice(1))d[n]=unpack(raw[n]);
    d.lineIndex=group(d.lines,'order_id');d.invoiceIndex=group(d.invoices,'order_id');
    d.allocIndex=group(d.allocations,'order_id');d.caseIndex=group(d.cases,'order_id');
    d.orderIndex=new Map(d.orders.map(x=>[x.order_id,x]));d.caseById=new Map(d.cases.map(x=>[x.exception_id,x]));
    return d;
  }
  async function load(){
    if(!pending)pending=Promise.all(names.map(async n=>{let response=await fetch('./'+n+'.json');if(!response.ok)throw Error('Snapshot unavailable');return [n,await response.json()]})).then(v=>prepare(Object.fromEntries(v))).catch(e=>{pending=null;throw e;});
    return pending;
  }
  function metrics(d,cohort,universe){
    const due=cohort.filter(x=>x.matured),dueFull=due.filter(x=>x.full_delivery),dueOntime=count(dueFull,x=>x.otif),
      accepted=cohort.filter(x=>x.status!=='cancelled'),invoiced=cohort.filter(x=>x.invoice_count>0),
      dispatch=cohort.filter(x=>x.first_ship!=null).map(x=>({days:dayDiff(x.order_date,x.first_ship)})),
      transit=cohort.filter(x=>x.full_delivery&&x.first_ship!=null).map(x=>({days:dayDiff(x.first_ship,x.last_delivery)})),
      cases=cohort.flatMap(x=>d.caseIndex.get(x.order_id)||[]),universeIds=new Set(universe.map(x=>x.order_id)),
      canonical=d.invoices.filter(x=>x.duplicate_of==null&&universeIds.has(x.order_id));
    let k={
      orders:cohort.length,accepted:accepted.length,due_orders:due.length,due_full:dueFull.length,due_ontime:dueOntime,
      throughput:count(accepted,x=>x.full_delivery),backlog:count(accepted,x=>!x.full_delivery),
      due_units:due.length?sum(due,'units'):null,delivered_due_units:due.length?sum(due,'delivered_units'):null,
      delivery_lead:avg(cohort,'delivery_days'),cash_lead:avg(cohort,'cash_days'),backlog_age:avg(cohort,'backlog_days'),
      wait_dispatch:avg(dispatch,'days'),transit_span:avg(transit,'days'),invoices:sum(cohort,'invoice_count'),
      mismatch_invoices:sum(cohort,'wrong_count'),invoiced_orders:invoiced.length,
      settled_orders:count(invoiced,x=>x.outstanding===0),
      first_pass_orders:count(invoiced,x=>x.wrong_count===0&&x.duplicate_count===0&&x.disputes===0),
      revenue:sum(cohort,'revenue'),gross_margin_proxy:invoiced.reduce((s,x)=>s+x.revenue-x.planned_cost,0),
      outstanding:sum(cohort,'outstanding'),overdue:sum(cohort,'overdue'),
      revenue_at_risk:cohort.reduce((s,x)=>s+Math.max(x.unfulfilled_value,x.open_disputes>0?x.outstanding:0),0),
      resolution_days:sum(cohort,'resolution_days'),resolved_disputes:sum(cohort,'resolved_count'),
      cases:cases.length,affected:new Set(cases.map(x=>x.order_id)).size,exception_cost:sum(cases,'cost'),
      dso_ar:sum(canonical,'outstanding'),dso_sales:sum(canonical.filter(x=>x.invoice_date>='2026-07-03'&&x.invoice_date<=SNAPSHOT),'net_sales')
    };
    Object.assign(k,{otif:ratio(k.due_ontime,k.due_orders),on_time:ratio(k.due_ontime,k.due_full),
      fill_rate:ratio(k.delivered_due_units,k.due_units),exception_rate:ratio(k.affected,k.orders),
      invoice_accuracy:ratio(k.invoices-k.mismatch_invoices,k.invoices),mismatch_rate:ratio(k.mismatch_invoices,k.invoices),
      first_pass:ratio(k.first_pass_orders,k.invoiced_orders),dispute_resolution:ratio(k.resolution_days,k.resolved_disputes,1),
      margin_pct:ratio(k.gross_margin_proxy,k.revenue),dso:ratio(k.dso_ar,k.dso_sales,90)});
    return k;
  }
  const ranks={Critical:0,High:1,Medium:2};
  let memory={};
  function state(){
    try{return JSON.parse(localStorage.getItem('otc-exception-lab-v1')||'{}')}catch(e){return memory}
  }
  function save(s){memory=s;try{localStorage.setItem('otc-exception-lab-v1',JSON.stringify(s))}catch(e){/* in-memory fallback */}}
  function calculate(d,filters={},caseState={}){
    let {start=START,end=SNAPSHOT,warehouse='',customer='',product=''}=filters;
    if(!/^\d{4}-\d{2}-\d{2}$/.test(start)||!/^\d{4}-\d{2}-\d{2}$/.test(end)||!Number.isFinite(dateNum(start))||!Number.isFinite(dateNum(end))||shifted(start,0)!==start||shifted(end,0)!==end||start>end||end>SNAPSHOT||dayDiff(start,end)>366)throw Error('Choose a valid period ending on or before 2026-09-30 (max 367 days).');
    const universe=d.orders.filter(x=>(!warehouse||x.warehouse_id===warehouse)&&(!customer||x.customer_id===customer)&&(!product||(d.lineIndex.get(x.order_id)||[]).some(l=>l.product_id===product)));
    const cohort=universe.filter(x=>x.order_date>=start&&x.order_date<=end),ids=new Set(cohort.map(x=>x.order_id)),
      duration=dayDiff(start,end)+1,prevStart=shifted(start,-duration),prevEnd=shifted(start,-1),
      prior=universe.filter(x=>x.order_date>=prevStart&&x.order_date<=prevEnd),
      cases=d.cases.filter(x=>ids.has(x.order_id)),affectedIds=new Set(cases.map(x=>x.order_id)),
      invoices=d.invoices.filter(x=>ids.has(x.order_id)&&x.duplicate_of==null&&x.outstanding>0),
      back=cohort.filter(x=>x.backlog_days!=null);
    const grouped=(arr,k,fn)=>[...group(arr,k)].map(([key,v])=>fn(key,v));
    let result={current:metrics(d,cohort,universe),previous:metrics(d,prior,universe),
      period:{start,end,previous_start:prevStart,previous_end:prevEnd,snapshot:SNAPSHOT}};
    result.pareto=grouped(cases,'type',(type,a)=>({type,cases:a.length,estimated_cost:sum(a,'cost'),exposure:sum(a,'impact')})).sort((a,b)=>b.cases-a.cases||cmp(a.type,b.type));
    result.severity=grouped(cases,'severity',(severity,a)=>({severity,cases:a.length,affected:new Set(a.map(x=>x.order_id)).size,estimated_cost:sum(a,'cost')})).sort((a,b)=>ranks[a.severity]-ranks[b.severity]);
    result.warehouses=grouped(cohort,'warehouse',(warehouse,a)=>({warehouse,orders:a.length,stockouts:count(a,x=>x.stockout_count>0),due:count(a,x=>x.matured),success:count(a,x=>x.matured&&x.otif),delivery_days:avg(a,'delivery_days')})).sort((a,b)=>cmp(a.warehouse,b.warehouse));
    let agingOrder=['Current','1–30','31–60','61–90','90+'];
    result.aging=grouped(invoices,'aging_bucket',(aging_bucket,a)=>({aging_bucket,amount:sum(a,'outstanding'),invoices:a.length})).sort((a,b)=>agingOrder.indexOf(a.aging_bucket)-agingOrder.indexOf(b.aging_bucket));
    result.monthly=grouped(cohort,x=>x.order_date.slice(0,7),(month,a)=>({month,orders:a.length,revenue:sum(a,'revenue'),overdue:sum(a,'overdue'),due:count(a,x=>x.matured),success:count(a,x=>x.matured&&x.otif)})).sort((a,b)=>cmp(a.month,b.month));
    result.backlog_buckets=grouped(back,x=>x.backlog_days<=7?'0–7':x.backlog_days<=30?'8–30':'31+',(bucket,a)=>({bucket,orders:a.length})).sort((a,b)=>['0–7','8–30','31+'].indexOf(a.bucket)-['0–7','8–30','31+'].indexOf(b.bucket));
    result.products=grouped(d.lines.filter(x=>ids.has(x.order_id)),'product',(product,a)=>({product,orders:new Set(a.map(x=>x.order_id)).size,affected:new Set(a.filter(x=>affectedIds.has(x.order_id)).map(x=>x.order_id)).size})).sort((a,b)=>b.affected-a.affected||cmp(a.product,b.product)).slice(0,12);
    result.customers=grouped(cohort,'customer',(customer,a)=>({customer,orders:a.length,affected:count(a,x=>affectedIds.has(x.order_id)),overdue:sum(a,'overdue')})).sort((a,b)=>b.overdue-a.overdue||cmp(a.customer,b.customer)).slice(0,12);
    result.queue=cases.map(x=>{let c=caseState[x.exception_id];return {...x,status:c?.status||'New',assignee:c?.assignee||x.owner,version:c?.version||0,note:c?.note??null}}).sort((a,b)=>ranks[a.severity]-ranks[b.severity]||b.impact-a.impact||cmp(a.exception_id,b.exception_id));
    return result;
  }
  const trans={New:['Assigned'],Assigned:['Investigating','Escalated'],Investigating:['Resolved','Escalated','Assigned'],Escalated:['Investigating','Resolved'],Resolved:['Investigating']};
  const owners=['Order desk','Inventory','Logistics','Billing','Credit control','Operations lead'];
  function update(d,s,body,now){
    const {exception_id,status,assignee,note,version}=body;
    if(!d.caseById.has(exception_id))throw Error('Unknown exception.');
    if(typeof note!=='string'||note.trim().length<3||note.length>500)throw Error('Add a meaningful note (3–500 characters).');
    if(!owners.includes(assignee)||!Number.isInteger(version))throw Error('Choose a known team and valid version.');
    const prev=s[exception_id]||{status:'New',version:0,history:[]};
    if(prev.version!==version)throw Error('Case changed; refresh before saving.');
    if(!trans[prev.status]?.includes(status))throw Error('Invalid case transition.');
    s[exception_id]={status,assignee,note:note.trim(),version:version+1,history:[...prev.history,{old_status:prev.status,new_status:status,assignee,note:note.trim(),changed_at:now,version:version+1}]};
    return {status,version:version+1};
  }
  async function api(url,body){
    const d=await load(),u=new URL(url,'https://demo.invalid'),s=state(),id=u.searchParams.get('id');
    if(u.pathname==='/api/options')return d.options;
    if(u.pathname==='/api/dashboard')return calculate(d,Object.fromEntries(u.searchParams),s);
    if(u.pathname==='/api/history')return s[id]?.history||[];
    if(u.pathname==='/api/order'){
      if(!d.orderIndex.has(id))throw Error('Order not found.');
      return {order:d.orderIndex.get(id),lines:d.lineIndex.get(id)||[],invoices:d.invoiceIndex.get(id)||[],allocations:d.allocIndex.get(id)||[]}
    }
    if(u.pathname==='/api/workflow'){let result=update(d,s,body,new Date().toISOString());save(s);return result;}
    throw Error('Not found.');
  }
  return {api,prepare,calculate,update};
})();
if(typeof module!=='undefined')module.exports=OtcStatic;
