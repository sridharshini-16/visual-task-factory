"""Static, self-contained gallery UI (Vibrant Indigo-Teal Light/Dark palette) -> index.html"""
import json

HTML = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Visual Task Factory — ChartTrap Twins</title><style>
:root{color-scheme:light;--bg:#F6F8FC;--card:#FFFFFF;--tint:#EEF2FF;--border:#DCE3F0;--primary:#4F46E5;--teal:#0EA5E9;--ink:#0F172A;--muted:#475569;--alert:#E11D48;--alert-bg:#FFE4E6;--badge-ink:#3730A3;--alert-ink:#9F1239}
body.dark{color-scheme:dark;--bg:#0B1120;--card:#111827;--tint:#1E293B;--border:#334155;--primary:#6366F1;--teal:#38BDF8;--ink:#F8FAFC;--muted:#CBD5E1;--alert:#FB7185;--alert-bg:#4C0519;--badge-ink:#E0E7FF;--alert-ink:#FFE4E6}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,sans-serif;transition:background .2s,color .2s}
header{background:linear-gradient(135deg,#4F46E5 0%,#0EA5E9 100%);color:#FFFFFF;padding:26px 5vw;display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
body.dark header{background:linear-gradient(135deg,#312E81 0%,#0369A1 100%)}
header h1{margin:0;font-size:26px;color:#FFFFFF}header p{margin:4px 0 0;color:#E0F2FE}
.tbtn{border:1px solid rgba(255,255,255,.45);background:rgba(255,255,255,.16);color:#FFFFFF;padding:8px 14px;border-radius:10px;cursor:pointer;font-weight:600}
.tbtn:hover{background:rgba(255,255,255,.26)}
main{padding:20px 5vw;max-width:1300px;margin:auto}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}
.stat{background:var(--card);border:1px solid var(--border);border-top:3px solid var(--primary);border-radius:14px;padding:14px;color:var(--muted);box-shadow:0 2px 8px rgba(15,23,42,.04)}.stat b{font-size:24px;color:var(--primary);display:block}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.chips button{border:1px solid var(--border);background:var(--card);color:var(--ink);padding:6px 14px;border-radius:99px;cursor:pointer;font-weight:500}
.chips button.on{background:var(--primary);color:#FFFFFF;border-color:var(--primary);font-weight:600}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:14px;display:flex;flex-direction:column;gap:8px;box-shadow:0 2px 10px rgba(15,23,42,.04)}
.card img{width:100%;border-radius:10px;display:block;border:1px solid var(--border)}
body.dark .card img{filter:invert(.925) hue-rotate(180deg) saturate(1.15)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.pair figure{margin:0}.pair figcaption{font-size:12px;color:var(--muted);font-weight:600;margin-top:4px}.wide{grid-column:1/-1}
.q{font-weight:600;color:var(--ink)}.ans{background:var(--tint);border:1px solid var(--border);border-radius:8px;padding:6px 10px;color:var(--ink)}.meta{font-size:12px;color:var(--muted)}
.b{display:inline-block;font-size:11px;padding:2px 8px;border-radius:99px;background:var(--tint);color:var(--badge-ink);border:1px solid var(--border);margin-right:4px;margin-top:3px;font-weight:600}
.b.t{background:var(--alert-bg);color:var(--alert-ink);border-color:var(--alert)}
.panel{background:var(--card);border:1px solid var(--border);border-radius:16px;padding:18px;margin:18px 0;overflow-x:auto;box-shadow:0 2px 10px rgba(15,23,42,.04)}
table{border-collapse:collapse;width:100%;font-size:13px;color:var(--ink)}th{background:var(--tint);color:var(--badge-ink);padding:8px 10px;border-bottom:2px solid var(--border);text-align:left}td{padding:7px 10px;border-bottom:1px solid var(--border);text-align:left}
section{margin:26px 0}h2{color:var(--ink);margin-top:0}.note{font-size:13px;color:var(--muted)}
</style><header><div><h1>Visual Task Factory: ChartTrap Twins</h1><p>Synthetic chart questions with twin trap pairs, answers recomputed from data and verified from pixels (no AI judge).</p></div><button class="tbtn" id="tbtn" onclick="document.body.classList.toggle('dark');this.textContent=document.body.classList.contains('dark')?'Light Mode':'Dark Mode'">Dark Mode</button></header>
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
