"""Bouwt de pagina's: teksten/*.md -> uit/<naam>/index.html, en Skills + Rules -> uit/skill-<naam>/index.html."""
import html
import re
import shutil
import sys
from pathlib import Path

from markdown_it import MarkdownIt

MAP = Path(__file__).resolve().parent
APP = MAP.parent.parent
UIT = MAP / "uit"
MD = MarkdownIt("commonmark", {"html": False}).enable("table")

STIJL = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#17181a);--ink:light-dark(#1d1e20,#ececee);--zacht:light-dark(#5b5e64,#a9acb3);--vlak:light-dark(#f4f4f5,#232528);--lijn:light-dark(#dedee1,#3a3d42);--rood:#D0323A;--link:light-dark(#b3242c,#ff8a8f)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}html{scroll-padding-top:64px}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "Segoe UI",system-ui,-apple-system,Arial,sans-serif;overflow-x:clip}
header{background:var(--rood);color:#fff;padding:30px 0 26px}header>div{padding:0 16px}header>div,main,nav>div{max-width:860px;margin:auto}
header p{margin:0;max-width:62ch}header .pad{font-size:15px;margin-bottom:8px;opacity:.92}
h1{font-size:clamp(30px,6vw,44px);line-height:1.08;margin:0 0 12px;font-weight:700;text-wrap:balance}
nav{border-bottom:1px solid var(--lijn);background:var(--bg)}nav>div{display:flex;gap:4px 20px;overflow-x:auto;padding:0 16px}
nav a{flex:none;color:var(--ink);text-decoration:none;font-size:15px;padding:12px 0;min-height:44px}nav a:hover{color:var(--link);text-decoration:underline}
main{padding:8px 16px 64px}h2{font-size:27px;line-height:1.2;margin:44px 0 12px;padding-top:16px;border-top:3px solid var(--rood)}
h3{font-size:20px;line-height:1.3;margin:28px 0 8px}p,ul,ol{margin:0 0 14px}li{margin:5px 0}li>p{margin-bottom:6px}
a{color:var(--link)}code{font-size:.88em;background:var(--vlak);padding:1px 5px;border-radius:4px;overflow-wrap:anywhere}
pre{overflow-x:auto;background:var(--vlak);padding:14px;border-radius:8px;font-size:14px;line-height:1.45}pre code{padding:0;background:none}
figure{margin:18px 0 24px}figure img{display:block;max-width:100%;height:auto;max-height:78vh;border:1px solid var(--lijn);border-radius:8px;background:#fff}figure a{display:inline-block;max-width:100%}
figcaption{font-size:15px;color:var(--zacht);margin-top:8px}
blockquote{margin:18px 0;padding:14px 18px;background:var(--vlak);border-radius:8px}blockquote p:last-child{margin:0}
.scroll{overflow-x:auto;margin:0 0 18px}table{border-collapse:collapse;width:100%;font-size:16px}th,td{text-align:left;vertical-align:top;padding:9px 12px 9px 0;border-bottom:1px solid var(--lijn)}th{font-size:15px;color:var(--zacht);font-weight:600}
a:focus-visible{outline:3px solid var(--link);outline-offset:2px}
@media(min-width:900px){nav{position:sticky;top:0;z-index:2}}@media(max-width:600px){table{font-size:15px}td,th{padding-right:10px}}
"""


def anker(tekst):
    return re.sub(r"[^a-z0-9]+", "-", tekst.lower()).strip("-")[:50] or "deel"


def pagina(titel, pad, lead, zoek, body, taal="nl"):
    """Compleet HTML-document; body = HTML met h2's (die komen in de rij met links)."""
    koppen, gezien = [], set()

    def h2(m):
        naam = re.sub("<[^>]+>", "", m.group(1))
        sleutel = basis = "deel-" + anker(html.unescape(naam))
        n = 2
        while sleutel in gezien:
            sleutel, n = f"{basis}-{n}", n + 1
        gezien.add(sleutel)
        koppen.append((sleutel, naam))
        return f'<h2 id="{sleutel}">{m.group(1)}</h2>'

    body = re.sub(r"<h2>(.*?)</h2>", h2, body)
    body = body.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    links = "".join(f'<a href="#{s}">{n}</a>' for s, n in koppen)
    e = html.escape
    return (f'<!DOCTYPE html><html lang="{taal}"><head><meta charset="utf-8"><title>{e(titel)}</title>'
            f'<meta name="claude:search" content="{e(zoek[:580])}">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{STIJL}</style></head><body>'
            f'<header><div><p class="pad">{e(pad)}</p><h1>{e(titel)}</h1><p>{e(lead)}</p></div></header>'
            f'<nav aria-label="Onderdelen"><div>{links}</div></nav><main>{body}</main></body></html>')


def bouw_tekst(bron):
    """Kop van de tekst: regels 'titel:', 'pad:', 'lead:' tot de eerste lege regel. Plaatje alleen op een regel = figuur."""
    kop, tekst = bron.read_text("utf-8").split("\n\n", 1)
    velden = dict(r.split(":", 1) for r in kop.splitlines())
    velden = {k.strip(): v.strip() for k, v in velden.items()}
    doel = UIT / bron.stem
    shutil.rmtree(doel, ignore_errors=True)
    doel.mkdir(parents=True)
    body, plaatjes = MD.render(tekst), []

    def figuur(m):
        naam = Path(html.unescape(m.group(1))).name
        plaatjes.append(naam)
        return (f'<figure><a href="{naam}"><img src="{naam}" alt="{m.group(2)}" loading="lazy"></a>'
                f"<figcaption>{m.group(2)}</figcaption></figure>")

    body = re.sub(r'<p><img src="([^"]+)" alt="([^"]*)" ?/?></p>', figuur, body)
    for naam in sorted(set(plaatjes)):
        if (MAP / "plaatjes" / naam).exists():
            shutil.copy(MAP / "plaatjes" / naam, doel / naam)
        else:
            print(f"  LET OP {bron.stem}: plaatje ontbreekt: {naam}")
    body += "<p><small>De namen, orders, aantallen en bedragen op de plaatjes zijn verzonnen. Tik op een plaatje om het groot te zien.</small></p>"
    zoek = f"Werkinstructie met plaatjes en voorbeelden. {velden['lead']} Hoort bij: {velden['pad']}."
    (doel / "index.html").write_text(pagina(velden["titel"], velden["pad"], velden["lead"], zoek, body), "utf-8")
    print(f"{bron.stem}: {len(set(plaatjes))} plaatjes")


def skill_naar_md(tekst):
    """Zet de vaste indeling (KOPJE: tekst) om naar markdown, zonder de inhoud te veranderen."""
    uit, kop, in_kop, code = [], [], True, False
    for r in tekst.splitlines():
        if r.startswith("# "):
            continue
        if r.strip().startswith("```"):
            code = not code
        m = None if code else re.match(r"^([A-Z][A-Z' /()&,.-]{2,}?)(\s*\([^)]*\))?:\s*(.*)$", r)
        if m and in_kop and m.group(3) and m.group(1) in (
                "NAME", "CATEGORY", "APP VERSION", "STATUS", "NOTE", "BELONGS TO"):
            kop.append([m.group(1).capitalize(), m.group(3)])
            continue
        if in_kop and kop and r.startswith("   ") and not m:
            kop[-1][1] += " " + r.strip()
            continue
        if m:
            in_kop = False
            uit += ["", f"### {(m.group(1) + (m.group(2) or '')).capitalize()}", "", m.group(3)]
            continue
        if r.strip():
            in_kop = False
        los = None if code else re.match(r"^(\d+[a-z]+)\.\s+(.*)$", r)
        uit += ["", f"**{los.group(1)}.** {los.group(2)}"] if los else [re.sub(r"^## ", "### ", r)]
    tabel = ["| | |", "|---|---|"] + [f"| {k} | {v.replace('|', '/')} |" for k, v in kop] if kop else []
    return "\n".join(tabel + [""] + uit)


def bouw_skills():
    from skill_titels import TITELS
    for naam, (titel, uitleg) in TITELS.items():
        delen = []
        for soort in ("Skills", "Rules"):
            tekst = (APP / soort / f"{naam}.md").read_text("utf-8")
            tekst = re.sub(r"[\w.]+@(degierdrivesystems\.com|\.\.\.)", "[e-mailadres]", tekst)  # geen adressen van collega's
            delen.append(f"## {'Skill: how it works' if soort == 'Skills' else 'Rules'}\n\n" + skill_naar_md(tekst))
        body = MD.render("\n\n".join(delen))
        body = re.sub(r'<a href="(?!https?:|#)[^"]*">(.*?)</a>', r"\1", body)  # links binnen de repo werken hier niet
        body = body.replace("<thead>\n<tr>\n<th></th>\n<th></th>\n</tr>\n</thead>", "")
        doel = UIT / f"skill-{naam}"
        shutil.rmtree(doel, ignore_errors=True)
        doel.mkdir(parents=True)
        lead = f"{uitleg} De tekst is in het Engels, gelijk aan Skills/{naam}.md en Rules/{naam}.md; e-mailadressen zijn weggelaten."
        zoek = f"Skill en rules van de functie {titel} in de Productieplanning-app. {uitleg}"
        (doel / "index.html").write_text(pagina(f"Skill en rules: {titel}", "Productieplanning-app", lead, zoek, body), "utf-8")
    print(f"{len(TITELS)} skills en rules gebouwd")


VOLGORDE = ("inloggen dashboard tv kengetallen planning orders benutting gereedschap gereedschapskosten tijdsanalyse assemblage "
            "non-conformiteiten pce storingen wekelijks-onderhoud voorraad klanten machine-uurtarieven voorraadwaardering "
            "stilstandkosten gegevensbeheer gebruikers").split()


def bouw_overzicht():
    """Een pagina met links naar alle documenten (adressen uit links.txt)."""
    from skill_titels import TITELS
    adres = dict(r.split() for r in (MAP / "links.txt").read_text("utf-8").splitlines() if r.strip())
    e, body, vorige = html.escape, "", None

    def rij(naam, titel, uitleg):
        if naam not in adres:
            print(f"  LET OP: geen link voor {naam}")
            return ""
        return f'<li><a href="https://claude.ai/artifact/{adres[naam]}"><b>{e(titel)}</b></a><br>{e(uitleg)}</li>'

    for naam in VOLGORDE:
        velden = dict(r.split(":", 1) for r in (MAP / "teksten" / f"{naam}.md").read_text("utf-8").split("\n\n", 1)[0].splitlines())
        groep = velden["pad"].split("›")[0].strip()
        if groep != vorige:
            body += ("</ul>" if vorige else "") + f"<h2>{e(groep)}</h2><ul>"
            vorige = groep
        body += rij(naam, velden["titel"].strip().removeprefix("Werkinstructie "), velden["lead"].strip())
    body += "</ul><h2>Skills en rules per functie</h2><p>Per functie de skill (hoe het werkt) en de rules (de afspraken), voor wie aan de app werkt. De tekst is Engels.</p><ul>"
    body += "".join(rij(f"skill-{n}", t, u) for n, (t, u) in TITELS.items()) + "</ul>"
    doel = UIT / "overzicht"
    doel.mkdir(parents=True, exist_ok=True)
    lead = "Alle werkinstructies per pagina en alle skills en rules per functie, met een link naar elk document."
    (doel / "index.html").write_text(pagina("Overzicht werkinstructies", "Productieplanning-app", lead, lead, body), "utf-8")
    print("overzicht gebouwd")


if __name__ == "__main__":
    keuze = sys.argv[1:]
    if keuze == ["skills"]:
        bouw_skills()
    elif keuze == ["overzicht"]:
        bouw_overzicht()
    else:
        for bron in sorted((MAP / "teksten").glob("*.md")):
            if not keuze or bron.stem in keuze:
                bouw_tekst(bron)
