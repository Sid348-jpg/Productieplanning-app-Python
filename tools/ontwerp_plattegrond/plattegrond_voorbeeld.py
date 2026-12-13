"""
Voorbeeldtekening van de plattegrond verspaning (afgesproken met de gebruiker, voorbeeld 7).
Maakt plattegrond_voorbeeld.svg. Alleen een ontwerp: de app zelf gebruikt utils/stelling_tekening.py.
De bak- en palletfuncties (_bak, _pallet) komen uit de logistiek-app (logistiek/tekening.py,
branch claude/gallant-shannon-7eq9hw). Starten vanuit de hoofdmap: python tools/ontwerp_plattegrond/plattegrond_voorbeeld.py
"""
import os
import sys
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
sys.path.insert(0, os.path.join(HIER, "..", ".."))
import robot_animatie as robot_anim
from components.machine_tekening import tekening, INKT, METAAL, METAAL_DONKER, GLAS
from html import escape
KLEUR = {"stock": "#2f6db5", "grijp": "#f08c00", "klein": "#2e9e4f"}
def _aantal(bak):
    return f"{bak.get('aantal', 0):g}"
def _etiket_regels(tekst, max_tekens=10):
    """Lang artikelnummer in twee regels, bij voorkeur bij een punt in het midden."""
    if len(tekst) <= max_tekens:
        return [tekst]
    punten = [i + 1 for i, t in enumerate(tekst) if t == "."]
    knip = min(punten, key=lambda i: abs(i - len(tekst) / 2)) if punten else len(tekst) // 2
    return [tekst[:knip], tekst[knip:]]


def _lgtekst(x, y, inhoud, grootte, kleur="#212121", vet=True, max_breed=None):
    gewicht = ' font-weight="700"' if vet else ""
    passend = ""
    if max_breed and len(inhoud) * grootte * 0.6 > max_breed:
        passend = f' textLength="{max_breed:.1f}" lengthAdjust="spacingAndGlyphs"'
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-size="{grootte}" fill="{kleur}"'
        f'{gewicht}{passend}>{escape(inhoud)}</text>'
    )


def _bak(x, y, w, h, bak, soort, nr):
    """Grijze De Gier bak op poten met wit etiket (zoals op de foto's)."""
    bx, bw, bh = x + 3, w - 6, h - 10
    if not bak:
        return (
            f'<rect class="rand" x="{bx:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="4" fill="transparent" '
            f'stroke="#9aa2ab" stroke-width="1.5" stroke-dasharray="4 3"/>'
            + _lgtekst(x + w / 2, y + h / 2 + 4, f".{nr}", 11, "#9aa2ab")
        )
    o = [
        f'<rect x="{bx + 3:.1f}" y="{y + bh - 2:.1f}" width="6" height="12" fill="#9aa2ab" stroke="#212121" stroke-width="1.2"/>',
        f'<rect x="{bx + bw - 9:.1f}" y="{y + bh - 2:.1f}" width="6" height="12" fill="#9aa2ab" stroke="#212121" stroke-width="1.2"/>',
        f'<rect class="rand" x="{bx:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" fill="#c9ced4" stroke="#212121" stroke-width="1.5"/>',
        f'<rect x="{bx:.1f}" y="{y:.1f}" width="{bw:.1f}" height="6" rx="3" fill="#9aa2ab" stroke="#212121" stroke-width="1.2"/>',
        f'<rect x="{bx + 4:.1f}" y="{y + 10:.1f}" width="{bw - 8:.1f}" height="{bh - 14:.1f}" rx="2" fill="#fff" stroke="#9aa2ab"/>',
        f'<rect x="{bx + 4:.1f}" y="{y + 10:.1f}" width="{bw - 8:.1f}" height="4" fill="{KLEUR[soort]}"/>',
    ]
    regels = _etiket_regels(bak["artikelnummer"])
    for i, regel in enumerate(regels):
        o.append(_lgtekst(x + w / 2, y + 23 + i * 9, regel, 8, max_breed=bw - 12))
    o.append(_lgtekst(x + w / 2, y + bh - 7, f"{_aantal(bak)} st.", 7.5, "#666", vet=False))
    return "".join(o)


def _pallet(x, y, w, h, bak, soort, nr):
    """Europallet met lading en wit etiket."""
    px, pw = x + 3, w - 6
    voet = y + h - 12
    if not bak:
        return (
            f'<rect class="rand" x="{px:.1f}" y="{y:.1f}" width="{pw:.1f}" height="{h:.1f}" rx="3" fill="transparent" '
            f'stroke="#9aa2ab" stroke-width="1.5" stroke-dasharray="4 3"/>'
            f'<rect x="{px:.1f}" y="{voet:.1f}" width="{pw:.1f}" height="12" fill="none" stroke="#9aa2ab" stroke-dasharray="4 3"/>'
            + _lgtekst(x + w / 2, y + h / 2, f".{nr}", 11, "#9aa2ab")
        )
    o = [
        f'<rect class="rand" x="{px + 2:.1f}" y="{y:.1f}" width="{pw - 4:.1f}" height="{h - 12:.1f}" rx="2" fill="#d9b98a" stroke="#212121" stroke-width="1.5"/>',
        f'<rect x="{px:.1f}" y="{voet:.1f}" width="{pw:.1f}" height="4" fill="#c89b5e" stroke="#212121" stroke-width="1.2"/>',
    ]
    for k in range(3):
        o.append(f'<rect x="{px + k * (pw - 10) / 2:.1f}" y="{voet + 4:.1f}" width="10" height="8" fill="#a8783f" stroke="#212121" stroke-width="1.2"/>')
    lx, lw = px + 8, pw - 16
    o.append(f'<rect x="{lx:.1f}" y="{y + 8:.1f}" width="{lw:.1f}" height="44" rx="2" fill="#fff" stroke="#9aa2ab"/>')
    o.append(f'<rect x="{lx:.1f}" y="{y + 8:.1f}" width="{lw:.1f}" height="4" fill="{KLEUR[soort]}"/>')
    for i, regel in enumerate(_etiket_regels(bak["artikelnummer"], 12)):
        o.append(_lgtekst(x + w / 2, y + 25 + i * 10, regel, 8.5, max_breed=lw - 4))
    o.append(_lgtekst(x + w / 2, y + h - 18, f"{_aantal(bak)} st.", 8, "#212121", vet=False))
    return "".join(o)



W, H = 1000, 690
GROEN, ORANJE, ROOD, GRIJS = "#43a047", "#fb8c00", "#e53935", "#9e9e9e"
o = []
def r(x, y, w, h, fill, stroke="none", sw=1, rx=0, extra=""):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')
def t(x, y, s, size=12, bold=False, fill="#212121", anchor="middle", rot=False):
    tr = f'transform="rotate(-90 {x:.1f} {y:.1f})"' if rot else ""
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" {"font-weight=\"700\"" if bold else ""} fill="{fill}" text-anchor="{anchor}" {tr}>{s}</text>')

def plaatje(soort, x, y, w, h, lamp):
    svg = tekening(soort, lamp)
    svg = svg.replace('width="100%" role', f'x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" role', 1)
    svg = svg.replace('style="display:block; max-height:96px"', "")
    o.append(svg)

def robot(x, y, w, h):
    """KUKA-robotarm in dezelfde stijl als de machineplaatjes (oranje arm, zwarte lijnen)."""
    O = "#f28c28"
    o.append(f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="0 -6 120 86">'
             f'<rect x="0" y="66" width="120" height="5" rx="2" fill="#e2e2e4"/>'
             f'<rect x="38" y="56" width="44" height="10" rx="2" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="2"/>'
             f'<rect x="48" y="46" width="24" height="10" rx="2" fill="{O}" stroke="{INKT}" stroke-width="2"/>'
             f'<path d="M56 48 L40 18 L48 14 L66 44z" fill="{O}" stroke="{INKT}" stroke-width="2" stroke-linejoin="round"/>'
             f'<path d="M42 12 L86 4 L88 12 L46 20z" fill="{O}" stroke="{INKT}" stroke-width="2" stroke-linejoin="round"/>'
             f'<circle cx="60" cy="47" r="5" fill="{METAAL}" stroke="{INKT}" stroke-width="1.6"/>'
             f'<circle cx="44" cy="16" r="6" fill="{METAAL}" stroke="{INKT}" stroke-width="1.6"/>'
             f'<rect x="86" y="4" width="8" height="12" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>'
             f'<path d="M88 16v12M92 16v12" stroke="{INKT}" stroke-width="2.5"/>'
             '</svg>')

def machine(naam, code, soort, x, y, w, h, kleur, lamp=GROEN):
    if h < 60:  # klein kaartje: plaatje en alleen de naam
        r(x, y, w, h, "#fff", kleur, 2, 6)
        plaatje(soort, x + 2, y + 2, w - 4, h - 16, lamp)
        t(x + w/2, y + h - 4, naam, 9.5, True)
        return
    r(x, y, w, h, "#fff", kleur, 2, 8)
    if soort == "robot":
        o.append(robot_anim.svg(x + 4, y + 4, w - 8, h - 34))
    else:
        plaatje(soort, x + 4, y + 4, w - 8, h - 34, lamp)
    t(x + w/2, y + h - 16, naam, 11.5, True)
    t(x + w/2, y + h - 4, code, 9.5, fill="#666")

BAK = "#2f6db5"
def bak(x, y, w, h, artikel=None):
    """De Gier-bak zoals in de logistiek-app: blauwe bak (smaller naar onder) met wit etiket."""
    if artikel:
        o.append(f'<path d="M{x:.1f} {y:.1f}h{w:.1f}l-{w*0.06:.1f} {h:.1f}h-{w*0.88:.1f}z" fill="{BAK}" stroke="{INKT}" stroke-width="1.3"/>')
        r(x + w*0.1, y + h*0.28, w*0.8, h*0.42, "#fff", rx=2)
        o.append(f'<text x="{x + w/2:.1f}" y="{y + h*0.6:.1f}" font-size="{min(9, h*0.3):.1f}" font-weight="700" fill="{INKT}" '
                 f'text-anchor="middle" textLength="{w*0.7:.1f}" lengthAdjust="spacingAndGlyphs">{artikel}</text>')
    else:
        r(x, y + 2, w, h - 2, "none", "#9aa2ab", 1.2, 2, 'stroke-dasharray="3 2"')

def pallet(x, y, w, h, vol=True):
    """Palletplaats van bovenaf: houten pallet met gietwerk erop."""
    r(x, y, w, h, "#fff", "#9aa2ab", 1.2, 3, 'stroke-dasharray="4 3"')
    if not vol:
        return
    for i in range(5):
        r(x + 3, y + 3 + i*(h - 6)/5, w - 6, (h - 6)/5 - 2, "#d9b382", "#8d6e45", 0.8)
    for gx, gy in ((0.3, 0.32), (0.7, 0.32), (0.3, 0.7), (0.7, 0.7)):
        o.append(f'<circle cx="{x + w*gx:.1f}" cy="{y + h*gy:.1f}" r="{min(w, h)*0.15:.1f}" fill="#6b7178" stroke="{INKT}" stroke-width="1"/>')
        o.append(f'<circle cx="{x + w*gx:.1f}" cy="{y + h*gy:.1f}" r="{min(w, h)*0.06:.1f}" fill="#c9ced4"/>')

def lg_groep(inhoud, cx, cy, breed, hoog, schaal, draai=0):
    """Tekening (breed x hoog, eigen maat) gecentreerd op cx,cy, geschaald en gedraaid."""
    o.append(f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({draai}) scale({schaal}) translate({-breed/2:.1f} {-hoog/2:.1f})">{inhoud}</g>')

def bakken_rek(inhoud_per_niveau, titel=None):
    """Vooraanzicht van bakken naast elkaar, niveaus boven elkaar (maat van de logistiek-app: 54 x 76)."""
    n = max(len(r) for r in inhoud_per_niveau); niv = len(inhoud_per_niveau)
    w, h = n * 54 + 8, niv * 86
    d = []
    for i, rij in enumerate(inhoud_per_niveau):  # i = 0 is bovenste niveau
        y = i * 86
        d.append(f'<rect x="0" y="{y + 76}" width="{w}" height="8" fill="#D0323A" stroke="#212121"/>')
        for k, art in enumerate(rij):
            d.append(_bak(4 + k*54, y + 2, 54, 72, {"artikelnummer": art, "aantal": 24} if art else None, "stock", k + 1))
    return "".join(d), w, h

def pallet_plek(x, y, w, h, etiket=None, aantal=0):
    """Europallet (logistiek-app) geschaald in een vak van w x h."""
    inhoud = _pallet(0, 0, 72, 96, {"artikelnummer": etiket, "aantal": aantal} if etiket else None, "stock", 1)
    s_ = min(w / 72, h / 96)
    lg_groep(inhoud, x + w/2, y + h/2, 72, 96, round(s_, 3))

def zone(naam, x, y, w, h, kleur):
    r(x, y, w, h, "#ffffff66", kleur, 2.5, 12, 'stroke-dasharray="8 5"')
    t(x + 12, y + 22, naam, 14, True, anchor="start")

def looppad(x, y, w, h, tekst="looppad"):
    r(x, y, w, h, "#f3f1e6", "#e8b400", 2, 2, 'stroke-dasharray="10 6"')
    t(x + w/2, y + h/2 + 4, tekst, 11, fill="#8a7a2a")

def rij(groep, x, y, w, h, kleur, gat=8):
    n = len(groep); mw = (w - gat*(n - 1)) / n
    for i, g in enumerate(groep):
        machine(*g[:3], x + i*(mw + gat), y, mw, h, kleur, *g[3:])

o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI,Roboto,sans-serif">')
r(2, 2, W - 4, H - 4, "#e6e8eb", "#ddd", 2, 16)
zone("Habrama / Kasto", 16, 16, 300, 170, "#e0559a")
rij([("Habrama", "VT005", "zagen"), ("Kasto", "ZG002", "zagen", ORANJE)], 26, 46, 280, 130, "#e0559a")

zone("Eisele / robot / Emag", 332, 16, 280, 358, "#7b3fd0")
# boven: materiaalaanvoer van de Eisele (6 m, rollenbaan) met pijl naar de Eisele
r(342, 44, 260, 28, METAAL, INKT, 1.5, 3)
for i in range(18):
    r(347 + i*14.2, 47, 6, 22, METAAL_DONKER, INKT, 0.8, 3)
r(400, 50, 150, 16, "#ffffffdd", rx=3)
t(475, 62, "aanvoer Eisele · 6 m", 10.5, True, INKT)
o.append(f'<path d="M590 72 v8 m-5 -5 l5 5 l5 -5" fill="none" stroke="{INKT}" stroke-width="2"/>')
# links: vloerplek materiaal (6 m) en de buffer van de Eisele
r(342, 80, 40, 284, "#fff", "#D0323A", 2, 4, 'stroke-dasharray="5 4"')
t(366, 222, "vloer materiaal · 6 m", 11, True, "#D0323A", rot=True)
r(388, 80, 56, 284, "#fff", "#D0323A", 2, 4, 'stroke-dasharray="5 4"')
t(420, 222, "buffer Eisele · 6 m", 10.5, True, "#D0323A", rot=True)
machine("Eisele", "ZG003", "zagen", 452, 82, 150, 88, "#7b3fd0")
machine("KUKA robot", "", "robot", 452, 176, 150, 88, "#f28c28")
machine("Emag VL100", "DR001", "draaien", 452, 270, 150, 94, "#7b3fd0", GRIJS)

zone("Frezen", 628, 16, 356, 358, "#f08c00")
frezen = [("HEC500D 2", "FR004", "frezen"), ("H50-3", "FR003", "frezen", ROOD), ("H50-2", "FR002", "frezen"), ("H50-1", "FR001", "frezen")]
KP_B, KP_H = 25, 40  # klein formaat pallet
for i, f in enumerate(frezen):
    x = 638 + i * 86
    machine(*f[:3], x, 44, 80, 76, "#f08c00", *f[3:])
    py = 126
    if f[0] == "H50-1":  # KUKA onder de H50-1 (volgend project), pallets daaronder
        r(x, 124, 80, 44, "#fff", "#f28c28", 1.5, 6, 'stroke-dasharray="4 3"')
        robot(x + 4, 126, 46, 38)
        t(x + 64, 150, "later", 9, True, "#f28c28")
        py = 172
    pallet_plek(x + 12, py, KP_B, KP_H, "Huis", 8)
    pallet_plek(x + 43, py, KP_B, KP_H, "Deksel", 8)
# gietwerk te wassen, boven de wasmachines: zelf pallets toevoegen, max 8
r(744, 222, 230, 76, "#ffffff99", "#8d6e45", 1.5, 6)
t(752, 237, "Gietwerk te wassen · 3 van max 8", 10.5, True, "#6d4c2a", anchor="start")
for i, (et, n) in enumerate((("VB-3001", 40), (None, 0), ("VB-3003", 25))):
    pallet_plek(750 + i*28, 246, KP_B, KP_H, et, n)
r(836, 246, 26, 40, "#fff", "#8d6e45", 1.2, 3, 'stroke-dasharray="3 2"')
t(849, 271, "+", 18, True, "#8d6e45")
t(870, 266, "pallet erbij", 9.5, fill="#6d4c2a", anchor="start")
# 3 De Gier-bakken bij WAS001, wasmachines tegen de onderrand met looppad ertussen
inh, bw_, bh_ = bakken_rek([["VB-1001", None, "VB-1003"]])
r(744, 318, 84, 50, "#fff", "#00a0b0", 1.5, 4)
lg_groep(inh, 786, 343, bw_, bh_, 0.48)
machine("WAS001", "", "wassen", 834, 316, 52, 54, "#00a0b0")
r(890, 302, 22, 68, "#f3f1e6", "#e8b400", 1.5, 2, 'stroke-dasharray="8 5"')
o.append('<text x="901" y="336" font-size="9.5" fill="#8a7a2a" text-anchor="middle" transform="rotate(-90 901 336)">looppad</text>')
machine("WAS002", "", "wassen", 916, 316, 52, 54, "#00a0b0", GRIJS)

zone("Materiaalstellingen", 16, 202, 300, 172, "#D0323A")
for i, rek in enumerate(("VSA", "VSB")):
    yy = 238 + i*66
    r(26, yy, 280, 58, "#fff", "#9aa2ab", 2, 6); t(34, yy + 15, f"Stelling {rek} · 6 m", 11.5, True, anchor="start")
    for v in range(6):
        for n in range(6):
            r(32 + v*45.3, yy + 21 + n*5.8, 41, 4.6, "#8a96a3" if (v + n + i) % 5 == 0 else "none", "#9aa2ab", 0.8, 1)

zone("Star", 16, 390, 200, 160, "#2e9e4f")
rij([("Star SR38-2", "DR0043", "langdraaien"), ("Star SR38-1", "DR0043", "langdraaien")], 26, 420, 180, 120, "#2e9e4f")
zone("Sprints", 232, 390, 400, 160, "#2f6db5")
rij([("Sprint 65-3", "DR0042", "draaien"), ("Sprint 65-2", "DR0042", "draaien", ORANJE), ("Sprint 65-1", "DR004", "draaien"),
     ("Sprint 50", "DR003", "draaien")], 242, 420, 380, 120, "#2f6db5")

zone("Vertanden", 648, 390, 336, 286, "#e8b400")
# boven de P90: KUKA-robot; halffabricaten (5 bakken x 2 hoog, recht) tussen KUKA en P200
machine("KUKA robot", "", "robot", 658, 418, 120, 106, "#f28c28")
inh, bw_, bh_ = bakken_rek([["VB-2011", "VB-2012", None, "VB-2014", None], ["VB-2001", None, "VB-2003", "VB-2004", "VB-2005"]])
r(784, 418, 120, 106, "#fff", "#D0323A", 2, 6)
t(844, 432, "Halffabricaten", 10.5, True)
lg_groep(inh, 844, 480, bw_, bh_, 0.4)
machine("P200", "VT002", "vertanden", 910, 420, 66, 100, "#e8b400")
looppad(658, 528, 318, 34, "looppad")
machine("P90", "VT004", "vertanden", 658, 570, 120, 100, "#e8b400")
looppad(786, 570, 116, 100, "breed looppad")
machine("P60", "VT003", "vertanden", 910, 570, 66, 100, "#e8b400")
o.append("</svg>")
open(os.path.join(HIER, "plattegrond_voorbeeld.svg"), "w").write("".join(o))
