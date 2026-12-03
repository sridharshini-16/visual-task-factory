"""Static, self-contained gallery UI (Caffe Latte palette) -> index.html"""
import json
HTML = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Visual Task Factory</title><style>
:root{--c1:#FEF3E2;--c2:#E6C9A8;--c3:#B8946F;--c4:#7A5A3A;--c5:#3D2817}
@media (prefers-color-scheme:dark){:root{--c1:#3D2817;--c2:#4a3320;--c3:#B8946F;--c4:#E6C9A8;--c5:#FEF3E2}}
*{box-sizing:border-box}body{margin:0;background:var(--c1);color:var(--c5);font:15px/1.5 system-ui,sans-serif}
header{background:var(--c5);color:#FEF3E2;padding:28px 5vw}header h1{margin:0;font-size:26px}header p{margin:4px 0 0;color:#E6C9A8}
main{padding:20px 5vw;max-width:1300px;margin:auto}.sw{display:flex;gap:6px;margin-top:12px}.sw i{width:26px;height:26px;border-radius:7px;display:block}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}
.stat{background:var(--c2);border-radius:14px;padding:14px}.stat b{font-size:24px;color:var(--c4);display:block}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.chips button{border:1px solid var(--c3);background:transparent;color:var(--c5);padding:6px 14px;border-radius:99px;cursor:pointer}
.chips button.on{background:var(--c4);color:#FEF3E2;border-color:var(--c4)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:16px}
.card{background:var(--c2);border-radius:16px;padding:14px;display:flex;flex-direction:column;gap:8px}
.card img{width:100%;border-radius:10px;display:block}.pair{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.pair figure{margin:0}.pair figcaption{font-size:12px;color:var(--c4);font-weight:600}.wide{grid-column:1/-1}
.q{font-weight:600}.ans{background:var(--c1);border-radius:8px;padding:6px 10px}.meta{font-size:12px;color:var(--c4)}
.b{display:inline-block;font-size:11px;padding:2px 8px;border-radius:99px;background:var(--c4);color:#FEF3E2;margin-right:4px}
.b.t{background:#C8553D}table{border-collapse:collapse;width:100%;font-size:13px}td,th{padding:5px 8px;border-bottom:1px solid var(--c3);text-align:left}
section{margin:26px 0}h2{color:var(--c4)}.note{font-size:13px;color:var(--c4)}
</style><header><h1>Visual Task Factory</h1><p>Synthetic chart questions with twin trap pairs, answers recomputed from data and verified from pixels (no AI judge).</p>
<div class="sw"><i style="background:#FEF3E2"></i><i style="background:#E6C9A8"></i><i style="background:#B8946F"></i><i style="background:#7A5A3A"></i><i style="background:#3D2817;border:1px solid #B8946F"></i></div></header>
<main><div class="stats" id="stats"></div>
<section><h2>Model findings</h2><p class="note" id="enote"></p><table id="ev"></table></section>
<section><h2>Tasks</h2><div class="chips" id="chips"></div><div class="grid" id="grid"></div></section></main>
<script>const D=__DATA__;
const $=s=>document.getElementById(s);
$('stats').innerHTML=D.stats.map(s=>`<div class="stat"><b>${s[1]}</b>${s[0]}</div>`).join('');
$('enote').textContent=D.enote;
const ev=D.eval,ps=Object.keys(ev);
$('ev').innerHTML='<tr><th>Reader</th><th>Overall</th><th>Faithful twins</th><th>Trap twins</th><th>Trap susceptibility index</th></tr>'+ps.map(p=>`<tr><td>${p}</td><td>${(ev[p].accuracy*100).toFixed(1)}%</td><td>${(ev[p].faithful_acc*100).toFixed(1)}%</td><td>${(ev[p].trap_acc*100).toFixed(1)}%</td><td>${ev[p].trap_susceptibility_index.toFixed(3)}</td></tr>`).join('');
const groups={};D.tasks.forEach(t=>{const k=t.pair||t.id;(groups[k]=groups[k]||[]).push(t)});
const items=Object.values(groups);let f='all';
const kinds=['all','twin pairs','singles',...new Set(D.tasks.map(t=>t.chart))];
$('chips').innerHTML=kinds.map(k=>`<button data-k="${k}" class="${k=='all'?'on':''}">${k}</button>`).join('');
$('chips').onclick=e=>{if(e.target.dataset.k){f=e.target.dataset.k;[...$('chips').children].forEach(b=>b.classList.toggle('on',b===e.target));draw()}};
function badge(t){return `<span class="b">schema</span><span class="b">recompute</span><span class="b">pixel round-trip ${t.err.toFixed(1)}${t.chart=='pie'?'pp':'px'}</span>`}
function draw(){$('grid').innerHTML=items.filter(g=>f=='all'||(f=='twin pairs'&&g.length==2)||(f=='singles'&&g.length==1)||g[0].chart==f).map(g=>{const t=g[0];
const imgs=g.length==2?`<div class="pair wide">${g.map(x=>`<figure><img loading="lazy" src="${x.image}" alt=""><figcaption>${x.trap=='none'?'Faithful':'Trap: '+x.trap.replace(/_/g,' ')}</figcaption></figure>`).join('')}</div>`:`<img loading="lazy" src="${t.image}" alt="">`;
return `<div class="card ${g.length==2?'wide':''}">${imgs}<div class="q">${t.q}</div><div class="ans">Answer: <b>${t.a}</b> ${t.tol?'(±'+t.tol+')':'(exact)'}</div><div class="meta"><span class="b">${t.chart}</span><span class="b">${t.qtype}</span>${g.length==2?'<span class="b t">twin pair</span>':''}${badge(t)}</div></div>`}).join('')}
draw();</script></html>"""


def build(tasks, results, stats, evals, enote, path):
    data = dict(stats=stats, eval=evals, enote=enote, tasks=[dict(
        id=t["id"], pair=t["pair"], image=t["image"], chart=t["chart"], trap=t["trap"], q=t["question"]["text"], qtype=t["question"]["qtype"],
        a=t["answer"], tol=t["tolerance"], err=results[t["id"]]["max_err"]) for t in tasks])
    open(path, "w").write(HTML.replace("__DATA__", json.dumps(data)))
