#!/usr/bin/env python3
"""Build docs/index.html: a fully static dashboard (no CDN, no login).
Embeds the aggregated cube + repeat-rate combos produced by analysis.py,
so it works on GitHub Pages and offline."""
import json, os
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
cube = pd.read_csv(os.path.join(ROOT, "data", "dashboard_cube.csv"))
repeat = json.load(open(os.path.join(ROOT, "data", "repeat_combos.json")))
S = json.load(open(os.path.join(ROOT, "data", "summary.json")))

payload = {
    "cube": cube.round(2).to_dict("records"),
    "repeat": repeat,
    "answers": {
        "margin_night": S["margin_night"]["margin_per_order"],
        "margin_day": S["margin_day"]["margin_per_order"],
        "worst_city": S["worst_city_night"],
        "city_night_margin": {c: v["margin_per_order"]
                              for c, v in S["city_night_margin"].items()},
        "lift": S["experiment"]["lift_pct"],
        "refund_night": S["refund_rate_night_pct"],
        "refund_day": S["refund_rate_day_pct"],
        "repeat_night": S["night_repeat_pct"],
        "forecast_next_week": S["bonus_forecast"]["next_4_weeks"][0]["forecast_night_orders"],
    },
}

html = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zippto Night Owl — Dashboard</title>
<style>
:root{--ink:#14213d;--mut:#5b6b82;--bg:#f4f6fb;--card:#fff;--acc:#2456c8;--bad:#c0392b;--good:#1e8449}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{background:var(--ink);color:#fff;padding:22px 5vw}header h1{margin:0 0 6px;font-size:26px}
header p{margin:0;color:#c9d6f2;font-size:14px}header a{color:#ffd166}
main{padding:18px 5vw 40px;max-width:1240px;margin:auto}
.filters{display:flex;flex-wrap:wrap;gap:12px;background:var(--card);padding:14px;border-radius:12px;box-shadow:0 1px 4px #0001}
label{font-size:12px;color:var(--mut);display:block;margin-bottom:4px}
select,input{padding:8px 10px;border:1px solid #ccd4e0;border-radius:8px;font-size:14px;background:#fff}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:16px 0}
.kpi{background:var(--card);border-radius:12px;padding:16px;box-shadow:0 1px 4px #0001}
.kpi .v{font-size:26px;font-weight:700}.kpi .l{font-size:12px;color:var(--mut);margin-top:2px}
.neg{color:var(--bad)}.pos{color:var(--good)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px}
.card{background:var(--card);border-radius:12px;padding:16px;box-shadow:0 1px 4px #0001}
.card h3{margin:0 0 10px;font-size:15px}
.bar-row{display:grid;grid-template-columns:110px 1fr 92px;gap:8px;align-items:center;font-size:13px;margin:7px 0}
.bar{height:16px;background:#e6ebf5;border-radius:4px;position:relative}
.bar i{position:absolute;inset:0 auto 0 0;background:var(--acc);border-radius:4px}
.bar i.negbar{background:var(--bad)}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:7px 6px;border-bottom:1px solid #e6ebf5;text-align:right}
th:first-child,td:first-child{text-align:left}
.ask{display:flex;gap:8px;flex-wrap:wrap}.ask input{flex:1;min-width:240px}
button{background:var(--acc);color:#fff;border:0;border-radius:8px;padding:9px 16px;font-size:14px;cursor:pointer}
#askOut{margin-top:10px;font-size:14px;line-height:1.5}
small{color:var(--mut);line-height:1.6;display:block;margin-top:16px}
.clickable{cursor:pointer}.clickable:hover{text-decoration:underline}
</style></head><body>
<header><h1>Zippto Night Owl: are late-night orders making or losing money?</h1>
<p>Data Analyst (Gen AI) · Build · Since launch 28 Sep–22 Nov 2026 · Night = 00:00–04:00 IST ·
<a href="report.pdf">Full report (PDF)</a></p>
<p style="margin-top:8px"><b>Verdict: night orders lose Rs 21.52 per order</b> after rider, packaging and night store costs.
Day orders make Rs 97.17. Bengaluru is near break-even (−Rs 1.77); Hyderabad (−Rs 52.14) and Gurugram (−Rs 50.65) drive the loss.</p></header>
<main>
<div class="filters">
 <div><label>City</label><select id="fCity"></select></div>
 <div><label>Hour band</label><select id="fBand"></select></div>
 <div><label>Week starting</label><select id="fWeek"></select></div>
 <div><label>Experiment group</label><select id="fGroup"></select></div>
</div>
<div class="kpis" id="kpis"></div>
<div class="grid">
 <div class="card"><h3>Orders by city (click a city to drill down)</h3><div id="byCity"></div></div>
 <div class="card"><h3>Margin per order by city (Rs)</h3><div id="marginCity"></div></div>
 <div class="card"><h3>Orders by week</h3><div id="byWeek"></div></div>
 <div class="card"><h3>Orders by hour band</h3><div id="byBand"></div></div>
</div>
<div class="card" style="margin-top:12px"><h3>Drill-down: city × hour band (current filters)</h3>
<div style="overflow-x:auto"><table id="drill"></table></div></div>
<div class="card" style="margin-top:12px"><h3>Ask the data</h3>
<div class="ask"><input id="askIn" placeholder="Try: margin, worst city, experiment lift, refund, repeat, forecast, break-even">
<button id="askBtn">Ask</button></div><div id="askOut"></div></div>
<small>Definitions: cleaned delivered orders since launch (173,726). Margin = 22% × (GMV − discount) + delivery fee
− rider cost by IST hour − Rs 7 packaging − night store cost (16 stores × Rs 2,300 × 56 nights = Rs 20,60,800,
allocated over each city-night's orders; no city-night had zero orders). Repeat rate = % of customers in the
selected segment with 2+ orders in that segment. On-time = delivered within promised minutes
(night promise 15 min, day promise 10 min). There are no orders between 04:00 and 06:00.
Full method, 12 answers with queries, experiment readout and CFO memo are in the report PDF.</small>
</main>
<script>
const DATA = __PAYLOAD__;
const $=id=>document.getElementById(id);
const fmt=n=>Math.round(n).toLocaleString('en-IN');
const rs=n=>(n<0?'−Rs ':'Rs ')+Math.abs(n).toFixed(2);
function opts(id,vals){$(id).innerHTML=vals.map(v=>`<option>${v}</option>`).join('')}
const cities=['All',...new Set(DATA.cube.map(r=>r.city))].sort((a,b)=>a=='All'?-1:b=='All'?1:a.localeCompare(b));
const bands=['All','Night 00-04','Early 04-06','Day 06-22','Late 22-24'];
const weeks=['All',...new Set(DATA.cube.map(r=>r.week))].sort();
opts('fCity',cities);opts('fBand',bands);opts('fWeek',weeks);opts('fGroup',['All','free_delivery','control']);
function sel(){return{city:$('fCity').value,band:$('fBand').value,week:$('fWeek').value,group:$('fGroup').value}}
function rows(s,ignore){return DATA.cube.filter(r=>
 (ignore=='city'||s.city=='All'||r.city==s.city)&&
 (ignore=='band'||s.band=='All'||r.hour_band==s.band)&&
 (ignore=='week'||s.week=='All'||r.week==s.week)&&
 (ignore=='group'||s.group=='All'||r.group==s.group))}
function agg(rs_){const o=rs_.reduce((a,r)=>({orders:a.orders+r.orders,gmv:a.gmv+r.gmv,margin:a.margin+r.margin,ontime:a.ontime+r.ontime}),{orders:0,gmv:0,margin:0,ontime:0});
 o.aov=o.orders?o.gmv/o.orders:0;o.mpo=o.orders?o.margin/o.orders:0;o.ontimePct=o.orders?100*o.ontime/o.orders:0;return o}
function bars(el,items,format,clickCity){
 const max=Math.max(...items.map(i=>Math.abs(i.value)),1);
 $(el).innerHTML=items.map(i=>`<div class="bar-row"><span class="${clickCity?'clickable':''}" ${clickCity?`onclick="drillCity('${i.label}')"`:''}>${i.label}</span>
 <span class="bar"><i class="${i.value<0?'negbar':''}" style="width:${100*Math.abs(i.value)/max}%"></i></span>
 <span>${format(i.value)}</span></div>`).join('')||'<p>No orders in this segment.</p>'}
function drillCity(c){$('fCity').value=c;render()}
function groupBy(rs_,key){const m={};rs_.forEach(r=>{(m[r[key]]=m[r[key]]||[]).push(r)});return m}
function render(){
 const s=sel(),a=agg(rows(s));
 const rep=DATA.repeat[[s.city,s.band,s.week,s.group].join('|')]||[0,0];
 const repPct=rep[1]?100*rep[0]/rep[1]:0;
 const kpi=(v,l,cls='')=>`<div class="kpi"><div class="v ${cls}">${v}</div><div class="l">${l}</div></div>`;
 $('kpis').innerHTML=
  kpi(fmt(a.orders),'Orders')+kpi('Rs '+fmt(a.gmv),'GMV')+kpi(rs(a.aov),'Avg order value')+
  kpi(rs(a.mpo),'Margin / order',a.mpo<0?'neg':'pos')+
  kpi(repPct.toFixed(1)+'%','Repeat rate (2+ orders)')+
  kpi(a.ontimePct.toFixed(1)+'%','On-time %');
 const byC=groupBy(rows(s,'city'),'city');
 bars('byCity',Object.keys(byC).sort().map(c=>({label:c,value:agg(byC[c]).orders})),v=>fmt(v),true);
 bars('marginCity',Object.keys(byC).sort().map(c=>({label:c,value:agg(byC[c]).mpo})),v=>rs(v),false);
 const byW=groupBy(rows(s,'week'),'week');
 bars('byWeek',Object.keys(byW).sort().map(w=>({label:w.slice(5),value:agg(byW[w]).orders})),v=>fmt(v),false);
 const byB=groupBy(rows(s,'band'),'hour_band');
 bars('byBand',bands.slice(1).map(b=>({label:b,value:byB[b]?agg(byB[b]).orders:0})),v=>fmt(v),false);
 const drill=groupBy(rows(s), 'city');
 let t='<tr><th>City</th><th>Orders</th><th>GMV (Rs)</th><th>AOV (Rs)</th><th>Margin/order (Rs)</th><th>On-time %</th></tr>';
 Object.keys(drill).sort().forEach(c=>{const x=agg(drill[c]);
  t+=`<tr><td>${c}</td><td>${fmt(x.orders)}</td><td>${fmt(x.gmv)}</td><td>${x.aov.toFixed(2)}</td>
  <td class="${x.mpo<0?'neg':'pos'}">${x.mpo.toFixed(2)}</td><td>${x.ontimePct.toFixed(1)}</td></tr>`});
 $('drill').innerHTML=t;
}
['fCity','fBand','fWeek','fGroup'].forEach(id=>$(id).addEventListener('change',render));
function ask(){
 const q=$('askIn').value.toLowerCase(),A=DATA.answers,s=sel(),a=agg(rows(s));let out;
 if(q.includes('worst')||q.includes('city'))out=`<b>${A.worst_city}</b> has the most negative night margin: ${rs(A.city_night_margin[A.worst_city])} per night order. Bengaluru is closest to break-even at ${rs(A.city_night_margin['Bengaluru'])}.`;
 else if(q.includes('experiment')||q.includes('lift')||q.includes('free'))out=`Free delivery lifted night orders per assigned user by <b>+${A.lift.toFixed(2)}%</b> (0.7467 vs 0.6501), but conversion barely moved and the lift faded to ~0% by the last week. Margin per assigned user was lower with free delivery (Rs 27.82 vs Rs 40.30 before store cost).`;
 else if(q.includes('refund'))out=`Refund rate since launch: night <b>${A.refund_night.toFixed(2)}%</b> of GMV vs day ${A.refund_day.toFixed(2)}% (refunds classified by the base order).`;
 else if(q.includes('repeat')||q.includes('habit'))out=`<b>${A.repeat_night.toFixed(2)}%</b> of night customers placed 2+ night orders — strong habit among a small base (8,968 customers).`;
 else if(q.includes('forecast')||q.includes('next'))out=`Weekly night orders are trending down (~52/week). Next-week forecast ≈ <b>${fmt(A.forecast_next_week)}</b> night orders. See the report for the interval and caveats.`;
 else if(q.includes('break'))out=`Night break-even needs ~755 night orders per night at today's margin before store cost (Rs 48.71/order) vs ~524 actual — about <b>+44%</b> more night orders, or +Rs 21.52/order from fees/AOV/cost cuts.`;
 else if(q.includes('margin')||q.includes('lose')||q.includes('losing')||q.includes('profit'))out=`Night margin is <b>${rs(A.margin_night)} per order</b>; day margin is ${rs(A.margin_day)}. In your current filter selection: ${fmt(a.orders)} orders at ${rs(a.mpo)} margin/order.`;
 else out=`In the current selection there are <b>${fmt(a.orders)} orders</b>, AOV ${rs(a.aov)}, margin ${rs(a.mpo)}/order, on-time ${a.ontimePct.toFixed(1)}%. Try asking about margin, worst city, experiment lift, refunds, repeat rate, forecast or break-even.`;
 $('askOut').innerHTML=out;
}
$('askBtn').addEventListener('click',ask);
$('askIn').addEventListener('keydown',e=>{if(e.key=='Enter')ask()});
render();
</script></body></html>
"""

out = html.replace("__PAYLOAD__", json.dumps(payload))
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
with open(os.path.join(ROOT, "docs", "index.html"), "w") as fh:
    fh.write(out)
print("docs/index.html bytes:", len(out), "| cube rows:", len(payload["cube"]),
      "| repeat combos:", len(repeat))
