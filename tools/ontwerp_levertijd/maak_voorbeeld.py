import sys
from pathlib import Path
HIER=Path(__file__).resolve().parent;APP=HIER.parents[1]
sys.path.insert(0,str(APP))
from voorbeeld_berekening import *
from components.machine_tekening import tekening_img
DAG=['ma','di','wo','do','vr'];MND=['','jan','feb','mrt','apr']
def dm(d,dag=False): 
    x=date(d) if isinstance(d,int) else d
    return (DAG[x.weekday()]+' ' if dag else '')+f"{x.day} {MND[x.month]}"
R,G,O,B,I='#D0323A','#2e9e4f','#f08c00','#185fa5','#212121'
NM={'DR004':'Sprint 65-1','DR0042':'Sprint 65-2/3','VT003':'P60','FR002':'H50-2','WAS001':'Was-groen'}
STAP={'DR':('Draaien','#185fa5'),'VT':('Vertanden','#0b6f65'),'FR':('Frezen','#6d4aa8'),'WA':('Wassen','#5d7183')}
SOORT={'DR':'draaien','VT':'vertanden','FR':'frezen','WA':'wassen'}
def u(v): return f"{v:.0f}"
ND=40
def x(d): return 100*d/ND
def pil(t,a,v): return f"<span class='pil' style='background:{a};color:{v}'>{t}</span>"
rows=''
for r in res:
    late=(date(r['lever'])-r['want']).days
    p=pil('Op tijd haalbaar','#e3f4e8','#1e6b35') if late<=0 else pil(f"{late} dagen later dan gewenst",'#fbeaea','#8a1c22')
    f=r['f'];bars=''
    if r['mat']: bars+=f"<i class='b mat' style='left:{x(r['rel'])}%;width:{x(f[0][2]-r['rel'])}%'>materiaal</i>"
    for m,h,s,e,_ in f:
        n,k=STAP[m[:2]]
        wd=x(e-s+1); t=f"{n} · {m} · {h} u" if wd>18 else (f"{m} · {h} u" if wd>11 else '')
        bars+=f"<i class='b' style='left:{x(s)}%;width:{wd}%;background:{k}'>{t}</i>"
    bars+=f"<i class='lev' style='left:{x(r['lever']+1)}%'></i>"
    weeks=(r['lever'])/5
    start='Start uiterlijk' 
    rows+=f"""<div class='order'><div class='inf'><b>{r['art']}</b><span>{r['naam']} · {r['q']} stuks</span><span>Gewenst: {dm(r['want'],1)}</span></div>
<div class='baan'><div class='grid'>{"<s></s>"*8}</div>{bars}</div>
<div class='uit'><small>Voorgestelde leverdatum</small><strong>{dm(r['lever'],1)}</strong><span>levertijd {r['lever']+1} werkdagen</span>{p}</div>
<div class='acties'><span>{'Materiaal bestellen: <b>'+dm(r['rel'],1)+'</b>' if r['mat'] else 'Materiaal op voorraad'}</span><span>Eerste machine starten: <b>{dm(f[0][2],1)}</b></span><span>Wachttijd op de vloer: <b>{r['w1']} werkdag{'en' if r['w1']!=1 else ''}</b> <em>(direct starten: {r['w0']})</em></span></div></div>"""
def cel(m,i):
    a,b,c=PLAN[m][i],add[m][i],CAP[m];pc=100*(a+b)/c
    k=R if pc>100.4 else O if pc>=85 else G
    nw=f"<em>+{b:.0f} u</em>" if b>=.5 else ''
    return f"<td><div class='bak'><i style='width:{100*a/c:.0f}%;background:#aab1b9'></i><i style='width:{100*b/c:.0f}%;background:{B}'></i></div><b style='color:{ {R:R,O:'#9a4d00',G:'#1e6b35'}[k]}'>{pc:.0f}%</b>{nw}</td>"
mach=''.join(f"<tr><th><div class='pl'>{tekening_img(SOORT[m[:2]],O if m=='VT003' else G)}</div><div><b>{m} {NM[m]}</b><span>max {CAP[m]} u per week</span></div></th>{''.join(cel(m,i) for i in range(7))}</tr>" for m in CAP)
W0=[42,41,40,37,34,31,28]
new=[sum(1 for r in res if r['f'][0][2]<=i*5+4 and r['lever']>=i*5) for i in range(7)]
MX=45
wip=''.join(f"<div class='wk'><span>wk {i+2}</span><div class='bak g'><i style='width:{W0[i]/50*100}%;background:#aab1b9'></i><i style='width:{new[i]/50*100}%;background:{B}'></i><u style='left:{MX/50*100}%'></u></div><b>{W0[i]+new[i]}</b></div>" for i in range(7))
print(new)
w0=sum(r['w0'] for r in res);w1=sum(r['w1'] for r in res)
ot=sum(1 for r in res if date(r['lever'])<=r['want'])
hrs=sum(h for o in ORD for _,h in o[5])
menu=[('OVERZICHT',['Dashboard','TV-weergave','Kengetallen']),('VERSPANING',['Productieplanning','Levertijd berekenen','Productieorders','Machinebenutting','Tijdsanalyse']),('ASSEMBLAGE',['Assemblageplanning']),('LOGISTIEK',['Voorraadbeheer']),('BEHEER',['Gegevensbeheer'])]
side=''.join(f"<h6>{k}</h6>"+''.join(f"<p class='{'nu' if q=='Levertijd berekenen' else ''}'>{q}</p>" for q in v) for k,v in menu)
import base64
logo=base64.b64encode(open(APP/'assets/logo.png','rb').read()).decode()
html=f"""<!DOCTYPE html><meta charset=utf8><style>
*{{box-sizing:border-box;margin:0}}body{{font:14px 'Segoe UI','Open Sans','Liberation Sans',Arial,sans-serif;color:{I};background:#f4f5f7;display:flex;width:1500px;min-height:100vh;align-items:stretch}}
aside{{width:225px;background:#fff;border-right:1px solid #e2e2e4;padding:22px 14px;flex:none}}aside img{{width:150px;margin-bottom:14px}}
h6{{color:{R};font-size:11px;letter-spacing:.09em;border-bottom:1px solid #f0c9cb;padding-bottom:4px;margin:18px 6px 6px}}aside p{{padding:6px 10px;border-radius:4px}}aside p.nu{{border-left:3px solid {R};font-weight:700;background:#faf3f3}}
main{{flex:1;padding:26px 30px 40px;min-width:0}}h1{{font-size:32px;border-bottom:3px solid {R};padding-bottom:6px}}.cap{{color:#555;margin:8px 0 16px}}
.vb{{float:right;font-size:13px;font-weight:700;background:#fff3cd;color:#664d03;border-radius:99px;padding:5px 14px;margin-top:8px}}
.kaart{{background:#fff;border:2px solid #ddd;border-radius:16px;padding:16px 18px;margin-bottom:16px}}h2{{font-size:19px;margin-bottom:4px}}.sub{{font-size:13px;color:#666;margin-bottom:12px}}
.top{{display:flex;align-items:center;gap:16px}}.drop{{flex:1;border:2px dashed #b9bfc6;border-radius:12px;padding:12px 16px;background:#fafbfc;display:flex;justify-content:space-between;align-items:center}}
.knop{{background:{R};color:#fff;font-weight:700;border-radius:8px;padding:12px 20px;box-shadow:0 4px 0 rgba(0,0,0,.25);white-space:nowrap}}.knop.w{{background:#fff;color:{I};border:1px solid #ccc;box-shadow:0 3px 0 rgba(0,0,0,.18);padding:8px 14px;font-weight:600}}
.tegels{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px}}.t{{background:#fff;border:2px solid #ddd;border-radius:16px;padding:12px 16px}}.t span{{font-size:13px;color:#666;display:block}}.t b{{font-size:27px;line-height:1.3}}
.pil{{display:inline-block;font-size:12px;font-weight:700;border-radius:99px;padding:3px 10px}}
.wkkop,.order{{display:grid;grid-template-columns:170px 1fr 200px;column-gap:16px;align-items:center}}.wkkop div{{display:grid;grid-template-columns:repeat(8,1fr);font-size:12px;color:#666;grid-column:2}}
.wkkop b{{color:{R}}}.order{{border-top:1px solid #e3e5e8;padding:12px 0}}.inf span,.uit span:not(.pil),.uit small{{display:block;font-size:13px;color:#555}}.inf b{{font-size:16px}}
.baan{{position:relative;height:44px;background:#f7f8f9;border-radius:8px}}.grid{{position:absolute;inset:0;display:grid;grid-template-columns:repeat(8,1fr)}}.grid s{{border-left:1px solid #dcdfe3}}
.b{{position:absolute;top:8px;height:28px;border-radius:6px;color:#fff;font:600 12px/28px inherit;font-style:normal;text-align:center;white-space:nowrap;overflow:hidden;font-size:12px;line-height:28px;font-weight:600}}
.mat{{background:repeating-linear-gradient(45deg,#e4e6ea 0 6px,#f1f2f4 6px 12px);color:#444;border:1px solid #cfd3d8;line-height:26px}}.lev{{position:absolute;top:0;height:44px;width:4px;background:{R};border-radius:2px;margin-left:-2px}}
.uit strong{{font-size:22px;line-height:1.25;display:block}}.uit .pil{{margin-top:4px}}.acties{{grid-column:2;display:flex;gap:22px;font-size:13px;color:#444;margin-top:-14px}}em{{font-style:normal;color:#777}}
.leg{{display:flex;gap:18px;font-size:13px;color:#444;margin-top:10px}}.leg i{{display:inline-block;width:14px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}}
.twee{{display:grid;grid-template-columns:1fr 300px;gap:16px}}.twee .kaart{{margin:0}}table{{width:100%;border-collapse:collapse}}td,thead th{{padding:8px 5px;font-size:12.5px;text-align:left;width:11%}}thead th{{color:#666;font-weight:400}}
tbody th{{display:flex;gap:8px;align-items:center;text-align:left;font-size:13px;padding:6px 0;font-weight:400;white-space:nowrap}}tbody th span{{display:block;font-size:12px;color:#666}}.pl{{width:46px}}.pl img{{width:100%}}tr{{border-top:1px solid #eceef0}}
.bak{{height:12px;background:#eef0f3;border:1px solid #dfe2e6;border-radius:99px;overflow:hidden;display:flex;margin-bottom:3px;position:relative}}.bak i{{height:100%}}td em{{color:{B};margin-left:5px;font-weight:600}}
.wk{{display:grid;grid-template-columns:40px 1fr 26px;gap:8px;align-items:center;margin:11px 0;font-size:13px}}.bak.g{{height:16px;margin:0;border-radius:5px}}.bak u{{position:absolute;top:0;bottom:0;width:2px;background:{R}}}
.onder{{display:flex;gap:12px;align-items:center;margin-top:18px;font-size:13px;color:#555}}
</style><aside><img src="data:image/png;base64,{logo}">{side}</aside><main>
<span class=vb>Ontwerp · verzonnen gegevens</span><h1>Levertijd berekenen</h1><p class=cap>Upload de te produceren orders uit Bemet; de app stelt per order een haalbare leverdatum voor.</p>
<div class='kaart top'><div class=drop><div><b>te_produceren_orders.txt</b><br><span class=sub>{len(res)} orders gelezen · {hrs} machine-uren · planning van vandaag, ma 11 jan</span></div><span class='knop w'>Ander bestand</span></div><span class=knop>Bereken levertijden</span></div>
<div class=tegels><div class=t><span>Op tijd haalbaar</span><b>{ot} van {len(res)}</b><span>orders op de gewenste datum</span></div>
<div class=t><span>Knelpunt</span><b>VT003 P60</b><span>boven 90% tot en met week 6</span></div>
<div class=t><span>Wachttijd op de vloer</span><b>{w1} dagen</b><span>bij direct starten {w0} dagen (alle orders samen)</span></div>
<div class=t><span>WIP, hoogste week</span><b>{max(a+b for a,b in zip(W0,new))} orders</b><span>maximaal {MX}</span></div></div>
<div class=kaart><h2>Voorstel per order</h2><p class=sub>Een order start pas als de volgende machine bijna vrij is. Zo ligt er minder op de vloer te wachten.</p>
<div class=wkkop><div>{''.join(f"<span>{'<b>wk 2 (nu)</b>' if i==0 else f'wk {i+2}'}</span>" for i in range(8))}</div></div>{rows}
<div class=leg><span><i class=mat style='border:1px solid #cfd3d8'></i>Wachten op materiaal</span>{''.join(f"<span><i style='background:{k}'></i>{n}</span>" for n,k in STAP.values())}<span><i style='background:{R};width:4px'></i>Voorgestelde leverdatum</span></div></div>
<div class=twee><div class=kaart><h2>Machinebezetting met deze orders erbij</h2><p class=sub>De app plant nooit meer dan de maximale capaciteit per week.</p><table><thead><tr><th></th>{''.join(f'<th>wk {i+2}</th>' for i in range(7))}</tr></thead><tbody>{mach}</tbody></table>
<div class=leg><span><i style='background:#aab1b9'></i>Al gepland</span><span><i style='background:{B}'></i>Nieuwe orders</span></div></div>
<div class=kaart><h2>WIP op de vloer</h2><p class=sub>Aantal gestarte orders per week</p>{wip}<div class=leg style='flex-wrap:wrap;gap:6px 14px'><span><i style='background:#aab1b9'></i>Al gepland</span><span><i style='background:{B}'></i>Nieuw</span><span><i style='background:{R};width:3px'></i>Maximum {MX}</span></div></div></div>
<div class=onder><span class=knop>Download voorstel (Excel)</span>Er verandert niets in Bemet: de planner beslist en voert de datum zelf in.</div></main>"""
open(HIER/'voorbeeld.html','w').write(html)
