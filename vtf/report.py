"""Static, self-contained gallery UI (Soft Nude palette) -> index.html"""
import json

HTML = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Visual Task Factory — ChartTrap Twins</title><style>
:root{--c1:#FAF5F0;--c2:#F2E6DC;--c3:#DFCBBF;--c4:#A68474;--c5:#4A372E;--alert:#C47B6B}
@media (prefers-color-scheme:dark){:root{--c1:#3B2C25;--c2:#4A372E;--c3:#7A5E52;--c4:#DFCBBF;--c5:#FAF5F0;--alert:#D99384}}
*{box-sizing:border-box}body{margin:0;background:var(--c1);color:var(--c5);font:15px/1.5 system-ui,sans-serif}
header{background:linear-gradient(135deg,#4A372E 0%,#6B4F43 100%);color:#FAF5F0;padding:28px 5vw}header h1{margin:0;font-size:26px}header p{margin:4px 0 0;color:#F2E6DC}
main{padding:20px 5vw;max-width:1300px;margin:auto}.sw{display:flex;gap:6px;margin-top:12px}.sw i{width:26px;height:26px;border-radius:7px;display:block;border:1px solid rgba(250,245,240,.35)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}
.stat{background:var(--c2);border:1px solid var(--c3);border-radius:14px;padding:14px}.stat b{font-size:24px;color:var(--c5);display:block}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.chips button{border:1px solid var(--c3);background:var(--c2);color:var(--c5);padding:6px 14px;border-radius:99px;cursor:pointer}
.chips button.on{background:var(--c4);color:#FAF5F0;border-color:var(--c4)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:16px}
.card{background:var(--c2);border:1px solid var(--c3);border-radius:16px;padding:14px;display:flex;flex-direction:column;gap:8px}
.card img{width:100%;border-radius:10px;display:block}.pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.pair figure{margin:0}.pair figcaption{font-size:12px;color:var(--c4);font-weight:600;margin-top:4px}.wide{grid-column:1/-1}
.q{font-weight:600}.ans{background:var(--c1);border:1px solid var(--c3);border-radius:8px;padding:6px 10px}.meta{font-size:12px;color:var(--c4)}
.b{display:inline-block;font-size:11px;padding:2px 8px;border-radius:99px;background:var(--c4);color:#FAF5F0;margin-right:4px;margin-top:3px}
.b.t{background:var(--alert)}
.panel{background:var(--c2);border:1px solid var(--c3);border-radius:16px;padding:16px;margin:18px 0;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:7px 10px;border-bottom:1px solid var(--c3);text-align:left}
section{margin:26px 0}h2{color:var(--c5);margin-top:0}.note{font-size:13px;color:var(--c4)}
</style><header><h1>Visual Task Factory: ChartTrap Twins</h1><p>Synthetic chart questions with twin trap pairs, answers recomputed from data and verified from pixels (no AI judge).</p>
<div class="sw"><i style="background:#FAF5F0"></i><i style="background:#F2E6DC"></i><i style="background:#DFCBBF"></i><i style="background:#A68474"></i><i style="background:#4A372E"></i></div></header>
<main><div class="stats" id="stats"></div>
<section class="panel"><h2>Model Findings &amp; Trap Susceptibility</h2><p class="note" id="enote"></p><table id="ev"></table></section>
<section class="panel"><h2>Accuracy Breakdown (Chart / Question / Trap)</h2><table id="bd"></table></section>
<section><h2>Generated Tasks</h2><div class="chips" id="chips"></div><div class="grid" id="grid"></div></section></main>
<script>const D=__DATA__;
const $=s=>document.getElementById(s);
$('stats').innerHTML=D.stats.map(s=>`<div class="stat"><b>${s[1]}</b>${s[0]}</div>`).join('');
$('enote').textContent=D.enote;
const ev=D.eval,ps=Object.keys(ev);
$('ev').innerHTML='<tr><th>Reader / Model</th><th>Tasks</th><th>Overall</th><th>Faithful twins</th><th>Trap twins</th><th>Trap Susceptibility Index</th></tr>'+ps.map(p=>`<tr><td><b>${p}</b></td><td>${ev[p].evaluated_tasks??'-'}</td><td>${(ev[p].accuracy*100).toFixed(1)}%</td><td>${(ev[p].faithful_acc*100).toFixed(1)}%</td><td>${(ev[p].trap_acc*100).toFixed(1)}%</td><td>${ev[p].trap_susceptibility_index.toFixed(3)}</td></tr>`).join('');
const dims=['chart','qtype','trap'], bdRows=[];
dims.forEach(d=>{const keys=[...new Set(ps.flatMap(p=>Object.keys((ev[p].by||{})[d]||{})))].sort();
keys.forEach(k=>{bdRows.push(`<tr><td>${d}</td><td><b>${k}</b></td>`+ps.map(p=>{const v=((ev[p].by||{})[d]||{})[k];return `<td>${v==null?'-':(v*100).toFixed(1)+'%'}</td>`}).join('')+'</tr>')})});
$('bd').innerHTML='<tr><th>Dimension</th><th>Category</th>'+ps.map(p=>`<th>${p}</th>`).join('')+'</tr>'+bdRows.join('');
const groups={};D.tasks.forEach(t=>{const k=t.pair||t.id;(groups[k]=groups[k]||[]).push(t)});
const items=Object.values(groups);let f='all';
const traps=[...new Set(D.tasks.map(t=>t.trap).filter(x=>x!=='none'))];
const kinds=['all','twin pairs','singles',...new Set(D.tasks.map(t=>t.chart)),...traps];
$('chips').innerHTML=kinds.map(k=>`<button data-k="${k}" class="${k=='all'?'on':''}">${k.replace(/_/g,' ')}</button>`).join('');
$('chips').onclick=e=>{if(e.target.dataset.k){f=e.target.dataset.k;[...$('chips').children].forEach(b=>b.classList.toggle('on',b===e.target));draw()}};
function badge(t){return `<span class="b">schema</span><span class="b">recompute</span><span class="b">pixel ${t.err.toFixed(2)}${t.chart=='pie'?'pp':'px'}</span><span class="b">decidable</span>`}
function draw(){$('grid').innerHTML=items.filter(g=>f=='all'||(f=='twin pairs'&&g.length==2)||(f=='singles'&&g.length==1)||g[0].chart==f||g.some(x=>x.trap==f)).map(g=>{const t=g[0],trapT=g.find(x=>x.trap!=='none');
const dist=trapT&&trapT.dist!==1.0?(trapT.dist<0?'axis inverted':`distortion ${trapT.dist}x`):'';
const imgs=g.length==2?`<div class="pair wide">${g.map(x=>`<figure><img loading="lazy" src="${x.image}" alt=""><figcaption>${x.trap=='none'?'Faithful':'Trap: '+x.trap.replace(/_/g,' ')}</figcaption></figure>`).join('')}</div>`:`<img loading="lazy" src="${t.image}" alt="">`;
return `<div class="card ${g.length==2?'wide':''}">${imgs}<div class="q">${t.q}</div><div class="ans">Answer: <b>${t.a}</b> ${t.tol?'(±'+t.tol+')':'(exact)'}</div><div class="meta"><span class="b">${t.chart}</span><span class="b">${t.qtype}</span>${g.length==2?'<span class="b t">twin pair</span>':''}${dist?`<span class="b t">${dist}</span>`:''}${badge(t)}</div></div>`}).join('')}
draw();</script></html>"""


def build(tasks, results, stats, evals, enote, path):
    data = dict(
        stats=stats,
        eval=evals,
        enote=enote,
        tasks=[
            dict(
                id=t["id"],
                pair=t["pair"],
                image=t["image"],
                chart=t["chart"],
                trap=t["trap"],
                dist=t.get("distortion_factor", 1.0),
                q=t["question"]["text"],
                qtype=t["question"]["qtype"],
                a=t["answer"],
                tol=t["tolerance"],
                err=results[t["id"]]["max_err"],
            )
            for t in tasks
        ],
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(HTML.replace("__DATA__", json.dumps(data)))
