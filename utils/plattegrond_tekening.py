"""
Plattegrond van de verspaning van bovenaf (SVG), volgens het afgesproken ontwerp
(tools/ontwerp_plattegrond/plattegrond_voorbeeld.png, "voorbeeld 7"), van links naar rechts zoals in de hal.
Machines met hun plaatje en statuslamp (components/machine_tekening.py), werkende KUKA-robots
bewegen (components/robot_tekening.py). De materiaalstellingen zijn klikbaar (data-kies="rek:...").
Bak- en palletplekken worden nog leeg getekend: daar wordt nog niets in opgeslagen.
Zonder Streamlit, zodat het te testen is.
"""

from html import escape

from components import robot_tekening
from components.machine_tekening import INKT, METAAL, METAAL_DONKER, tekening
from utils.stelling_indeling import LENGTE_STELLING_M, MACHINES, REKKEN
from utils.stelling_tekening import stelling_van_boven

HAL_B, HAL_H = 1000, 690
ROOD = "#D0323A"
ROBOT = "#f28c28"
LAMP_ONBEKEND = "#9e9e9e"  # grijs: status nog niet bekend (later uit de planning)
GIETWERK_PLEKKEN = 3  # pallets "Gietwerk te wassen" (max 8; later in te stellen door de beheerder)
RUW_GIETWERK_HOOG = 3  # vak "Ruw gietwerk" naast de Star SR38-2: 3 pallets hoog
RUW_GIETWERK_BREED = 6  # aantal pallets naast elkaar (in te stellen)

# Zones: naam, x, y, breedte, hoogte, kleur (kleuren van de tekening van de gebruiker)
ZONES = [
    ("Habrama / Kasto", 16, 16, 300, 170, "#e0559a"),
    ("Eisele / robot / Emag", 332, 16, 280, 358, "#7b3fd0"),
    ("Frezen", 628, 16, 356, 358, "#f08c00"),
    ("Materiaalstellingen", 16, 202, 300, 172, ROOD),
    ("Star", 16, 390, 300, 286, "#2e9e4f"),
    ("Sprints", 332, 390, 300, 286, "#2f6db5"),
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
        onder = 16 if h < 80 else 34
        self.o.append(robot_tekening.svg(x + 3, y + 3, w - 6, h - onder - 3, soort))
        self.tekst(x + w / 2, y + h - (5 if h < 80 else 16), f"{soort} robot", 10 if h < 80 else 11.5, True, max_breed=w - 6)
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


def _star(t, breed=RUW_GIETWERK_BREED):
    """Ruw gietwerk (pallets, breed x 3 hoog) links naast de Star SR38-2; SR38-2 boven, SR38-1 onder."""
    x, y, w = 26, 418, 172
    rh = 42
    h = 22 + RUW_GIETWERK_HOOG * rh
    t.vak(x, y, w, h, "#fff", "#8d6e45", 2, 6)
    t.tekst(x + w / 2, y + 15, f"Ruw gietwerk · {breed} x {RUW_GIETWERK_HOOG}", 10.5, True, "#6d4c2a")
    kb = (w - 8) / breed
    for rij in range(RUW_GIETWERK_HOOG):  # bovenste rij = rij 3
        for kol in range(breed):
            nr = (RUW_GIETWERK_HOOG - 1 - rij) * breed + kol + 1
            t.palletplek(x + 4 + kol * kb + 1, y + 22 + rij * rh, kb - 2, rh - 4, f".{nr}")
    t.machine("Star SR38-2", 206, 418, 100, 120, "#2e9e4f")
    t.machine("Star SR38-1", 206, 546, 100, 120, "#2e9e4f")


def _sprints(t):
    """Sprints op een rij; UR10 boven de Sprint 65-3 en onder de Sprint 65-2 (beide werken)."""
    kleur = "#2f6db5"
    x, w, gat = 342, 280, 8
    mw = (w - gat * 3) / 4
    t.robot(x, 418, mw, 74, "UR10")  # boven de 65-3
    t.rij(["Sprint 65-3", "Sprint 65-2", "Sprint 65-1", "Sprint 50"], x, 498, w, 96, kleur, gat)
    t.robot(x + mw + gat, 600, mw, 70, "UR10")  # onder de 65-2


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


def bovenaanzicht(bakken, treffers=()):
    """
    Plattegrond van de verspaning van bovenaf. Op een telefoon schuif je opzij; de verhoudingen blijven gelijk.
    bakken = woordenboek locatie -> bundels; treffers = locaties van de zoekopdracht (rood omrand).
    """
    treffers = set(treffers)
    t = _Tekening()
    t.o.append(
        f'<div class="lg rekvak"><svg viewBox="0 0 {HAL_B} {HAL_H}" style="width:100%;min-width:760px;height:auto;display:block" '
        'role="img" aria-label="Plattegrond verspaning">'
    )
    t.vak(2, 2, HAL_B - 4, HAL_H - 4, "#e6e8eb", "#ddd", 2, 16)
    for zone in ZONES:
        t.zone(*zone)
    t.rij(["Habrama", "Kasto"], 26, 46, 280, 130, "#e0559a")
    _eisele(t)
    _frezen(t)
    _stellingen(t, bakken, treffers)
    _star(t)
    _sprints(t)
    _vertanden(t)
    t.o.append("</svg></div>")
    return "".join(t.o)
