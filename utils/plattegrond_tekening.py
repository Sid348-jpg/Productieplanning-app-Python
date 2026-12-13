"""
Plattegrond van de verspaning van bovenaf (SVG), volgens het afgesproken ontwerp
(tools/ontwerp_plattegrond/plattegrond_voorbeeld.png, "voorbeeld 7"), van links naar rechts zoals in de hal.
Machines met hun plaatje en statuslamp (components/machine_tekening.py), werkende KUKA-robots
bewegen (components/robot_tekening.py). De materiaalstellingen zijn klikbaar (data-kies="rek:...").
Bak- en palletplekken worden nog leeg getekend, behalve de pallets ruw gietwerk (klikbaar, data-kies="rg:...").
Zonder Streamlit, zodat het te testen is.
"""

from html import escape

from components import robot_tekening
from components.machine_tekening import INKT, METAAL, METAAL_DONKER, tekening
from utils.ruw_gietwerk import BREED_STANDAARD, HOOG, plekcode
from utils.stelling_indeling import LENGTE_STELLING_M, MACHINES, REKKEN
from utils.stelling_tekening import stelling_van_boven

LINKS = 500  # extra strook links onderin: draaibank, freesbank, breed looppad, ruw gietwerk
HAL_B, HAL_H = 1000 + LINKS, 690
ROOD = "#D0323A"
ROBOT = "#f28c28"
LAMP_ONBEKEND = "#9e9e9e"  # grijs: status nog niet bekend (later uit de planning)
GIETWERK_PLEKKEN = 3  # pallets "Gietwerk te wassen" (max 8; later in te stellen door de beheerder)

# Zones: naam, x, y, breedte, hoogte, kleur (kleuren van de tekening van de gebruiker)
ZONES = [
    ("Habrama / Kasto", 16, 16, 300, 170, "#e0559a"),
    ("Eisele / robot / Emag", 332, 16, 280, 358, "#7b3fd0"),
    ("Frezen", 628, 16, 356, 358, "#f08c00"),
    ("Materiaalstellingen", 16, 202, 300, 172, ROOD),
    ("Star", 16, 390, 200, 286, "#2e9e4f"),
    ("Sprints", 232, 390, 400, 286, "#2f6db5"),
    ("Vertanden", 648, 390, 336, 286, "#e8b400"),
]
STELLINGVLAK = (16, 202, 300, 172)


class _Tekening:
    """Verzamelt SVG-stukken."""

    def __init__(self):
        self.o = []

    def vak(self, x, y, w, h, fill, stroke="none", sw=1, rx=0, extra=""):
        self.o.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}" {extra}/>'
        )

    def tekst(self, x, y, s, grootte=12, dik=False, kleur="#212121", anker="middle", draai=False, max_breed=None):
        extra = f' transform="rotate(-90 {x:.1f} {y:.1f})"' if draai else ""
        if max_breed and len(s) * grootte * 0.58 > max_breed:
            extra += f' textLength="{max_breed:.0f}" lengthAdjust="spacingAndGlyphs"'
        self.o.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{grootte}"{" font-weight=\"700\"" if dik else ""} '
            f'fill="{kleur}" text-anchor="{anker}"{extra}>{escape(s)}</text>'
        )

    def plaatje(self, soort, x, y, w, h, lamp=LAMP_ONBEKEND):
        svg = tekening(soort, lamp)
        svg = svg.replace('width="100%" role', f'x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" role', 1)
        self.o.append(svg.replace(' style="display:block; max-height:96px"', ""))

    def machine(self, naam, x, y, w, h, kleur):
        """Machinekaartje met plaatje, naam en bewerkingsplaats (klein kaartje: alleen de naam)."""
        code, soort = MACHINES[naam]
        self.o.append(f"<g><title>{escape(naam)}{' · ' + code if code else ''}</title>")
        if h < 60:
            self.vak(x, y, w, h, "#fff", kleur, 2, 6)
            self.plaatje(soort, x + 2, y + 2, w - 4, h - 16)
            self.tekst(x + w / 2, y + h - 4, naam, 9.5, True, max_breed=w - 4)
        else:
            self.vak(x, y, w, h, "#fff", kleur, 2, 8)
            self.plaatje(soort, x + 4, y + 4, w - 8, h - 34)
            self.tekst(x + w / 2, y + h - 16, naam, 11.5, True, max_breed=w - 6)
            self.tekst(x + w / 2, y + h - 4, code, 9.5, kleur="#666")
        self.o.append("</g>")

    def robot(self, x, y, w, h, soort="KUKA"):
        """Werkende robot (KUKA of UR10): beweegt (pakt links, legt rechts neer)."""
        kleur = ROBOT if soort == "KUKA" else robot_tekening.UR_BLAUW
        self.o.append(f"<g><title>{soort} robot (werkt)</title>")
        self.vak(x, y, w, h, "#fff", kleur, 2, 8 if h >= 60 else 6)
        onder = 13 if h < 80 else 34
        self.o.append(robot_tekening.svg(x + 2, y + 2, w - 4, h - onder - 2, soort))
        klein = h < 80
        self.tekst(x + w / 2, y + h - (4 if klein else 16), soort if klein else f"{soort} robot",
                   9 if klein else 11.5, True, max_breed=w - 6)
        self.o.append("</g>")

    def rij(self, namen, x, y, w, h, kleur, gat=8):
        mw = (w - gat * (len(namen) - 1)) / len(namen)
        for i, naam in enumerate(namen):
            self.machine(naam, x + i * (mw + gat), y, mw, h, kleur)

    def zone(self, naam, x, y, w, h, kleur):
        self.vak(x, y, w, h, "#ffffff66", kleur, 2.5, 12, 'stroke-dasharray="8 5"')
        self.tekst(x + 12, y + 22, naam, 14, True, anker="start")

    def looppad(self, x, y, w, h, tekst="looppad"):
        self.vak(x, y, w, h, "#f3f1e6", "#e8b400", 2, 2, 'stroke-dasharray="10 6"')
        if w >= h:
            self.tekst(x + w / 2, y + h / 2 + 4, tekst, 11, kleur="#8a7a2a")
        else:
            self.tekst(x + w / 2 + 3, y + h / 2, tekst, 9.5, kleur="#8a7a2a", draai=True)

    def palletplek(self, x, y, w, h, naam):
        """Lege palletplek van bovenaf (klein formaat), met wat er hoort te staan."""
        self.vak(x, y, w, h, "#fff", "#9aa2ab", 1.2, 3, 'stroke-dasharray="4 3"')
        self.vak(x + 2, y + h - 7, w - 4, 5, "none", "#c89b5e", 1, 1)
        self.tekst(x + w / 2, y + h / 2, naam, 7.5, kleur="#666", max_breed=w - 3)

    def bakplek(self, x, y, w, h, nr):
        """Lege plek voor een De Gier-bak (rechtop)."""
        self.vak(x + 2, y + 2, w - 4, h - 4, "none", "#9aa2ab", 1.2, 3, 'stroke-dasharray="3 2"')
        self.tekst(x + w / 2, y + h / 2 + 3, f".{nr}", 8, kleur="#9aa2ab")


def _eisele(t):
    # boven: materiaalaanvoer van de Eisele (6 m, rollenbaan) met pijl naar de Eisele
    t.vak(342, 44, 260, 28, METAAL, INKT, 1.5, 3)
    for i in range(18):
        t.vak(347 + i * 14.2, 47, 6, 22, METAAL_DONKER, INKT, 0.8, 3)
    t.vak(400, 50, 150, 16, "#ffffffdd", rx=3)
    t.tekst(475, 62, f"aanvoer Eisele · {LENGTE_STELLING_M} m", 10.5, True, INKT)
    t.o.append(f'<path d="M590 72 v8 m-5 -5 l5 5 l5 -5" fill="none" stroke="{INKT}" stroke-width="2"/>')
    # links: vloerplek materiaal (6 m) en de buffer van de Eisele, even lang
    t.vak(342, 80, 40, 284, "#fff", ROOD, 2, 4, 'stroke-dasharray="5 4"')
    t.tekst(366, 222, f"vloer materiaal · {LENGTE_STELLING_M} m", 11, True, ROOD, draai=True)
    t.vak(388, 80, 56, 284, "#fff", ROOD, 2, 4, 'stroke-dasharray="5 4"')
    t.tekst(420, 222, f"buffer Eisele · {LENGTE_STELLING_M} m", 10.5, True, ROOD, draai=True)
    t.machine("Eisele", 452, 82, 150, 88, "#7b3fd0")
    t.robot(452, 176, 150, 88)
    t.machine("Emag VL100", 452, 270, 150, 94, "#7b3fd0")


def _frezen(t):
    kleur = "#f08c00"
    pb, ph = 25, 40  # klein formaat pallet
    for i, naam in enumerate(("HEC500D 2", "H50-3", "H50-2", "H50-1")):
        x = 638 + i * 86
        t.machine(naam, x, 44, 80, 76, kleur)
        py = 126
        if naam == "H50-1":  # KUKA onder de H50-1: volgend project, staat stil
            t.o.append("<g><title>KUKA robot (later)</title>")
            t.vak(x, 124, 80, 44, "#fff", ROBOT, 1.5, 6, 'stroke-dasharray="4 3"')
            t.o.append(robot_tekening.stil(x + 4, 126, 46, 38))
            t.tekst(x + 64, 150, "later", 9, True, ROBOT)
            t.o.append("</g>")
            py = 172
        t.palletplek(x + 12, py, pb, ph, "Huis")
        t.palletplek(x + 43, py, pb, ph, "Deksel")
    # gietwerk te wassen, boven de wasmachines
    t.vak(744, 222, 230, 76, "#ffffff99", "#8d6e45", 1.5, 6)
    t.tekst(752, 237, f"Gietwerk te wassen · {GIETWERK_PLEKKEN} van max 8", 10.5, True, "#6d4c2a", anker="start")
    for i in range(GIETWERK_PLEKKEN):
        t.palletplek(750 + i * 28, 246, pb, ph, f".{i + 1}")
    # 3 De Gier-bakken bij WAS001, wasmachines tegen de onderrand met een looppad ertussen
    t.vak(744, 318, 84, 50, "#fff", "#00a0b0", 1.5, 4)
    for i in range(3):
        t.bakplek(750 + i * 24, 324, 24, 34, i + 1)
    t.vak(746, 360, 80, 4, ROOD, INKT, 0.8)
    t.machine("WAS001", 834, 316, 52, 54, "#00a0b0")
    t.looppad(890, 302, 22, 68)
    t.machine("WAS002", 916, 316, 52, 54, "#00a0b0")


def _stellingen(t, bakken, treffers):
    x, y, w, h = STELLINGVLAK
    rekken = list(REKKEN)
    rh = (h - 46 - 8 * (len(rekken) - 1)) / len(rekken)
    for i, rek_id in enumerate(rekken):
        t.o.append(stelling_van_boven(rek_id, x + 10, y + 36 + i * (rh + 8), w - 20, rh, bakken, treffers))


def _gietwerk_pallet(t, x, y, w, h, code, pallet, zoek):
    """Pallet ruw gietwerk van bovenaf, klikbaar; met het artikelnummer als er een pallet staat."""
    artikel = (pallet or {}).get("artikelnummer") or ""
    label = escape(f"{code}: {artikel}" if artikel else f"{code}: leeg")
    t.o.append(
        f'<g class="plek{" zoek" if zoek else ""}" data-kies="rg:{code}" tabindex="0" role="button" '
        f'aria-label="{label}"><title>{label}</title>'
    )
    if artikel:
        t.vak(x, y, w, h, "#fff", "#9aa2ab", 1.2, 3, 'class="rand"')
        t.vak(x + 2, y + 2, w - 4, h - 9, "#b08a5a", INKT, 1, 2)  # lading gietwerk
        t.vak(x + 2, y + h - 7, w - 4, 5, "#c89b5e", INKT, 0.8, 1)
        t.tekst(x + w / 2 + 3, y + (h - 7) / 2, artikel, 8, True, "#fff", draai=True, max_breed=h - 12)
    else:
        t.vak(x, y, w, h, "#fff", "#9aa2ab", 1.2, 3, 'class="rand" stroke-dasharray="4 3"')
        t.vak(x + 2, y + h - 7, w - 4, 5, "none", "#c89b5e", 1, 1)
        t.tekst(x + w / 2, y + h / 2, code[3:].replace("-", "."), 7, kleur="#888", max_breed=w - 3)
    t.o.append("</g>")


def _links_onder(t, pallets, breed, treffers):
    """Linkerstrook onderin: draaibank, freesbank, breed looppad, ruw gietwerk (pallets, breed x 3 hoog)."""
    t.zone("Draaibank / freesbank", 16, 390, 220, 286, "#6d6d6d")
    t.machine("Draaibank", 26, 470, 96, 120, "#6d6d6d")
    t.machine("Freesbank", 130, 470, 96, 120, "#6d6d6d")
    t.looppad(248, 390, 44, 286, "breed looppad")
    x, y, w, h = 304, 390, 180, 286
    t.zone("Ruw gietwerk", x, y, w, h, "#8d6e45")
    rh, top = 66, 440
    kb = (w - 20) / breed
    for rij in range(1, HOOG + 1):  # rij 1 = onder
        for kolom in range(1, breed + 1):
            code = plekcode(kolom, rij)
            _gietwerk_pallet(t, x + 10 + (kolom - 1) * kb + 1, top + (HOOG - rij) * rh, kb - 2, rh - 10,
                             code, pallets.get(code), code in treffers)
    bezet = sum(1 for c in pallets if c in {plekcode(k, r) for k in range(1, breed + 1) for r in range(1, HOOG + 1)})
    t.tekst(x + w / 2, y + h - 12, f"{breed} breed x {HOOG} hoog · {bezet} bezet", 10, kleur="#6d4c2a")


def _met_robots(t, namen, x, w, kleur, boven, onder, gat=8):
    """Machines op een rij met een werkende UR10 boven of onder een machine."""
    mw = (w - gat * (len(namen) - 1)) / len(namen)
    t.rij(namen, x, 498, w, 96, kleur, gat)
    rb, rh = min(mw * 0.62, 60), 52  # klein kaartje, midden boven/onder de machine
    for naam in boven:
        t.robot(x + namen.index(naam) * (mw + gat) + (mw - rb) / 2, 498 - 6 - rh, rb, rh, "UR10")
    for naam in onder:
        t.robot(x + namen.index(naam) * (mw + gat) + (mw - rb) / 2, 600, rb, rh, "UR10")


def _star(t):
    """Star SR38-2 links, SR38-1 rechts; UR10 boven de SR38-2 en onder de SR38-1."""
    _met_robots(t, ["Star SR38-2", "Star SR38-1"], 26, 180, "#2e9e4f", ["Star SR38-2"], ["Star SR38-1"])


def _sprints(t):
    """UR10 boven de Sprint 65-3 en onder de Sprint 65-2."""
    _met_robots(t, ["Sprint 65-3", "Sprint 65-2", "Sprint 65-1", "Sprint 50"], 242, 380, "#2f6db5",
                ["Sprint 65-3"], ["Sprint 65-2"])


def _vertanden(t):
    kleur = "#e8b400"
    t.robot(658, 418, 120, 106)  # boven de P90
    # halffabricaten: 5 De Gier-bakken breed, 2 hoog (rechtop), tussen KUKA en P200
    t.vak(784, 418, 120, 106, "#fff", ROOD, 2, 6)
    t.tekst(844, 432, "Halffabricaten", 10.5, True)
    for niveau in range(2):
        yy = 438 + niveau * 42
        for k in range(5):
            t.bakplek(790 + k * 21.6, yy, 21.6, 34, niveau * 5 + k + 1)
        t.vak(788, yy + 34, 112, 4, ROOD, INKT, 0.8)
    t.machine("P200", 910, 420, 66, 100, kleur)
    t.looppad(658, 528, 318, 34)
    t.machine("P90", 658, 570, 120, 100, kleur)
    t.looppad(786, 570, 116, 100, "breed looppad")
    t.machine("P60", 910, 570, 66, 100, kleur)


def bovenaanzicht(bakken, treffers=(), gietwerk=None, breed=BREED_STANDAARD):
    """
    Plattegrond van de verspaning van bovenaf. Op een telefoon schuif je opzij; de verhoudingen blijven gelijk.
    bakken = woordenboek locatie -> bundels; treffers = locaties/pallets van de zoekopdracht (rood omrand);
    gietwerk = woordenboek plek (RG-..) -> pallet ruw gietwerk; breed = pallets naast elkaar.
    """
    treffers = set(treffers)
    t = _Tekening()
    t.o.append(
        f'<div class="lg rekvak"><svg viewBox="0 0 {HAL_B} {HAL_H}" style="width:100%;min-width:1100px;height:auto;display:block" '
        'role="img" aria-label="Plattegrond verspaning">'
    )
    t.vak(2, 2, HAL_B - 4, HAL_H - 4, "#e6e8eb", "#ddd", 2, 16)
    _links_onder(t, gietwerk or {}, breed, treffers)
    t.o.append(f'<g transform="translate({LINKS} 0)">')
    for zone in ZONES:
        t.zone(*zone)
    t.rij(["Habrama", "Kasto"], 26, 46, 280, 130, "#e0559a")
    _eisele(t)
    _frezen(t)
    _stellingen(t, bakken, treffers)
    _star(t)
    _sprints(t)
    _vertanden(t)
    t.o.append("</g></svg></div>")
    return "".join(t.o)
