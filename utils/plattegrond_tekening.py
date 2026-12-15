"""
Plattegrond van de verspaning van bovenaf (SVG), volgens het afgesproken ontwerp
(tools/ontwerp_plattegrond/plattegrond_voorbeeld.png, "voorbeeld 7"), van links naar rechts zoals in de hal.
Machines met hun plaatje en statuslamp (components/machine_tekening.py), werkende KUKA- en UR10-robots
bewegen (components/robot_tekening.py). Klikbaar (components/klikbare_tekening.py): de machines
(data-kies="machine:naam"), de materiaalstellingen ("rek:VSA") en de bak- en palletplekken ("loc:HALF-01",
ook de pallets ruw gietwerk "loc:RG-01-1");
een gevulde plek toont de bak of pallet met artikelnummer en aantal.
Voor de hub (utils/hub_viewer.py, hub=True) zijn ook de robots ("robot:KUKA-P90") en de zones van een
machinegroep ("groep:c") klikbaar; met groep="C" toont de tekening alleen het stuk van die machinegroep
(de rest is vaag en niet klikbaar). In de app zelf blijft alles zoals het was.
Zonder Streamlit, zodat het te testen is.
"""

from html import escape

from components import robot_tekening
from components.machine_tekening import INKT, METAAL, METAAL_DONKER, tekening
from data.bewerkingsplaatsen import groep_van
from utils.ruw_gietwerk import BREED_STANDAARD, HOOG, plekcode
from utils.stelling_indeling import (
    FREESMACHINES, GIETWERK_PLEKKEN, LENGTE_STELLING_M, MACHINES, REKKEN, VLOERPLEKKEN, item_titel,
)
from utils.stelling_tekening import drager, stelling_van_boven

LINKS = 500  # extra strook links onderin: draaibank, freesbank, breed looppad, ruw gietwerk
HAL_B, HAL_H = 1000 + LINKS, 690
ROOD = "#D0323A"
ROBOT = "#f28c28"
LAMP_ONBEKEND = "#9e9e9e"  # grijs: status nog niet bekend (later uit de planning)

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
# Zone -> machinegroep (letter uit data/bewerkingsplaatsen.py); alleen voor de hub klikbaar
ZONE_GROEP = {
    "Habrama / Kasto": "E", "Eisele / robot / Emag": "B", "Frezen": "C",
    "Star": "A", "Sprints": "A", "Vertanden": "D",
}
# Robots: id -> (soort, machine waar hij bij staat, werkt hij al). Het id staat in data-kies="robot:<id>".
ROBOTS = {
    "KUKA-Eisele": ("KUKA", "Eisele", True),
    "KUKA-H50-1": ("KUKA", "H50-1", False),
    "KUKA-P90": ("KUKA", "P90", True),
    "UR10-Star SR38-2": ("UR10", "Star SR38-2", True),
    "UR10-Star SR38-1": ("UR10", "Star SR38-1", True),
    "UR10-Sprint 65-3": ("UR10", "Sprint 65-3", True),
    "UR10-Sprint 65-2": ("UR10", "Sprint 65-2", True),
}
VAAG = "0.22"  # andere machinegroepen binnen de stippellijn van een groep
ACHTERGROND_HUB = "#fafafa"  # achtergrond van de tekening in de hub: bedekt alles buiten de uitsnede


def groep_van_machine(naam):
    """Groepsletter van een machine op de plattegrond ('' als die er (nog) niet is)."""
    return groep_van(MACHINES[naam][0]) if MACHINES.get(naam, ("",))[0] else ""


def groep_van_robot(robot_id):
    return groep_van_machine(ROBOTS[robot_id][1])


class _Tekening:
    """Verzamelt SVG-stukken."""

    def __init__(self, bakken=None, treffers=(), hub=False, groep=None):
        self.o = []
        self.bakken = bakken or {}
        self.treffers = set(treffers)
        self.hub = hub
        self.groep = groep
        self.dx = 0  # verschuiving van het deel binnen translate(LINKS 0)
        self.vlakken = []  # (groep, x, y, w, h) van machines en robots, voor het uitsnijden per groep
        self.zones = []  # (groep, x, y, w, h) van de gestippelde zones van een machinegroep

    def _anders(self, groep):
        """True als we de weergave van een andere machinegroep tekenen: dan vaag en niet klikbaar."""
        return bool(self.groep) and groep != self.groep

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
        groep = groep_van_machine(naam)
        self.vlakken.append((groep, x + self.dx, y, w, h))
        if self._anders(groep):
            self.o.append(f'<g opacity="{VAAG}">')
        else:
            uitleg = "planning en status" if self.hub else "orders, storing of onderhoud"
            self.o.append(
                f'<g class="mach" data-kies="machine:{escape(naam)}" tabindex="0" role="button" '
                f'aria-label="{escape(naam)}: {uitleg}">'
                f"<title>{escape(naam)}{' · ' + code if code else ''} (tik voor {uitleg})</title>"
            )
        if h < 60:
            self.vak(x, y, w, h, "#fff", kleur, 2, 6, 'class="rand"')
            self.plaatje(soort, x + 2, y + 2, w - 4, h - 16)
            self.tekst(x + w / 2, y + h - 4, naam, 9.5, True, max_breed=w - 4)
        else:
            self.vak(x, y, w, h, "#fff", kleur, 2, 8, 'class="rand"')
            self.plaatje(soort, x + 4, y + 4, w - 8, h - 34)
            self.tekst(x + w / 2, y + h - 16, naam, 11.5, True, max_breed=w - 6)
            self.tekst(x + w / 2, y + h - 4, code, 9.5, kleur="#666")
        self.o.append("</g>")

    def _robot_begin(self, robot_id, x, y, w, h, titel):
        groep = groep_van_robot(robot_id)
        self.vlakken.append((groep, x + self.dx, y, w, h))
        if self._anders(groep):
            self.o.append(f'<g opacity="{VAAG}"><title>{titel}</title>')
        elif self.hub:
            self.o.append(
                f'<g class="robot" data-kies="robot:{escape(robot_id)}" tabindex="0" role="button" '
                f'aria-label="{escape(robot_id)}: status"><title>{titel}</title>'
            )
        else:
            self.o.append(f"<g><title>{titel}</title>")

    def robot(self, x, y, w, h, robot_id):
        """Werkende robot (KUKA of UR10): beweegt (pakt links, legt rechts neer)."""
        soort = ROBOTS[robot_id][0]
        kleur = ROBOT if soort == "KUKA" else robot_tekening.UR_BLAUW
        klein = h < 80
        self._robot_begin(robot_id, x, y, w, h, f"{soort} robot (werkt)")
        self.vak(x, y, w, h, "#fff", kleur, 2, 6 if klein else 8, 'class="rand"')
        onder = 13 if klein else 34
        self.o.append(robot_tekening.svg(x + 2, y + 2, w - 4, h - onder - 2, soort))
        self.tekst(x + w / 2, y + h - (4 if klein else 16), soort if klein else f"{soort} robot",
                   9 if klein else 11.5, True, max_breed=w - 6)
        self.o.append("</g>")

    def rij(self, namen, x, y, w, h, kleur, gat=8):
        mw = (w - gat * (len(namen) - 1)) / len(namen)
        for i, naam in enumerate(namen):
            self.machine(naam, x + i * (mw + gat), y, mw, h, kleur)

    def robot_stil(self, x, y, w, h, robot_id):
        """Robot die nog niet werkt (volgend project): gestippeld, staat stil, "later"."""
        self._robot_begin(robot_id, x, y, w, h, "KUKA robot (later)")
        self.vak(x, y, w, h, "#fff", ROBOT, 1.5, 6, 'class="rand" stroke-dasharray="4 3"')
        self.o.append(robot_tekening.stil(x + 4, y + 2, 46, 38))
        self.tekst(x + 64, y + 26, "later", 9, True, ROBOT)
        self.o.append("</g>")

    def kader(self, groep, x, y, w, h, kleur):
        """Stippellijn om een machinegroep zonder eigen zone, alleen in de weergave van die groep."""
        if self.groep != groep:
            return
        self.zones.append((groep, x + self.dx, y, w, h))
        self.vak(x, y, w, h, "none", kleur, 2.5, 10, 'stroke-dasharray="8 5"')

    def zone(self, naam, x, y, w, h, kleur):
        groep = ZONE_GROEP.get(naam, "")
        if groep:
            self.zones.append((groep, x + self.dx, y, w, h))
        klikbaar = self.hub and groep and not self._anders(groep)
        if klikbaar:
            self.o.append(
                f'<g class="zone" data-kies="groep:{groep.lower()}" tabindex="0" role="button" '
                f'aria-label="Machinegroep {escape(naam)}"><title>{escape(naam)} (tik voor alleen deze groep)</title>'
            )
        self.vak(x, y, w, h, "#ffffff66", kleur, 2.5, 12, 'stroke-dasharray="8 5"')
        self.tekst(x + 12, y + 22, naam, 14, True, anker="start")
        if klikbaar:
            self.o.append("</g>")

    def looppad(self, x, y, w, h, tekst="looppad"):
        self.vak(x, y, w, h, "#f3f1e6", "#e8b400", 2, 2, 'stroke-dasharray="10 6"')
        if w >= h:
            self.tekst(x + w / 2, y + h / 2 + 4, tekst, 11, kleur="#8a7a2a")
        else:
            self.tekst(x + w / 2 + 3, y + h / 2, tekst, 9.5, kleur="#8a7a2a", draai=True)

    def _plek(self, code, inhoud_leeg, x, y, w, h):
        """Klikbare bak- of palletplek: leeg gestippeld, gevuld met de bak/pallet (eerste regel) erop."""
        items = self.bakken.get(code) or []
        titel = VLOERPLEKKEN[code][1] + ": " + (" | ".join(item_titel(i) for i in items) if items else "leeg")
        self.o.append(
            f'<g class="plek{" zoek" if code in self.treffers else ""}" data-kies="loc:{code}" tabindex="0" '
            f'role="button" aria-label="{escape(titel)}"><title>{escape(titel)}</title>'
        )
        self.vak(x, y, w, h, "#ffffff01", "#9aa2ab" if not items else "none", 1.2, 3,
                 'class="rand"' + ('' if items else ' stroke-dasharray="4 3"'))
        if items:
            self.o.append(drager(x + 1, y + 1, w - 2, h - 2, items[0]))
            if len(items) > 1:
                self.tekst(x + w - 2, y + 8, f"+{len(items) - 1}", 7.5, True, ROOD, anker="end")
        else:
            inhoud_leeg()
        self.o.append("</g>")

    def palletplek(self, x, y, w, h, naam, code):
        """Palletplek van bovenaf (klein formaat), met wat er hoort te staan."""
        def leeg():
            self.vak(x + 2, y + h - 7, w - 4, 5, "none", "#c89b5e", 1, 1)
            self.tekst(x + w / 2, y + h / 2, naam, 7.5, kleur="#666", max_breed=w - 3)
        self._plek(code, leeg, x, y, w, h)

    def bakplek(self, x, y, w, h, nr, code):
        """Plek voor een De Gier-bak (rechtop)."""
        def leeg():
            self.tekst(x + w / 2, y + h / 2 + 3, f".{nr}", 8, kleur="#9aa2ab")
        self._plek(code, leeg, x + 2, y + 2, w - 4, h - 4)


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
    t.robot(452, 176, 150, 88, "KUKA-Eisele")
    t.machine("Emag VL100", 452, 270, 150, 94, "#7b3fd0")


def _frezen(t):
    kleur = "#f08c00"
    pb, ph = 25, 40  # klein formaat pallet
    for i, naam in enumerate(FREESMACHINES):
        x = 638 + i * 86
        t.machine(naam, x, 44, 80, 76, kleur)
        py = 126
        if naam == "H50-1":  # KUKA onder de H50-1: volgend project, staat stil
            t.robot_stil(x, 124, 80, 44, "KUKA-H50-1")
            py = 172
        code = MACHINES[naam][0]
        t.palletplek(x + 12, py, pb, ph, "Huis", f"{code}-HUIS")
        t.palletplek(x + 43, py, pb, ph, "Deksel", f"{code}-DEKSEL")
    # gietwerk te wassen, boven de wasmachines
    t.vak(744, 222, 230, 76, "#ffffff99", "#8d6e45", 1.5, 6)
    t.tekst(752, 237, f"Gietwerk te wassen · {GIETWERK_PLEKKEN} van max 8", 10.5, True, "#6d4c2a", anker="start")
    for i in range(GIETWERK_PLEKKEN):
        t.palletplek(750 + i * 28, 246, pb, ph, f".{i + 1}", f"GIET-{i + 1}")
    # 3 De Gier-bakken bij WAS001, wasmachines tegen de onderrand met een looppad ertussen
    t.vak(744, 318, 84, 50, "#fff", "#00a0b0", 1.5, 4)
    for i in range(3):
        t.bakplek(750 + i * 24, 324, 24, 34, i + 1, f"WAS001-{i + 1}")
    t.vak(746, 360, 80, 4, ROOD, INKT, 0.8)
    t.machine("WAS001", 834, 316, 52, 54, "#00a0b0")
    t.looppad(890, 302, 22, 68)
    t.machine("WAS002", 916, 316, 52, 54, "#00a0b0")
    t.kader("F", 741, 301, 231, 70, "#00a0b0")  # F - Overige (wassen) staat binnen de zone Frezen


def _stellingen(t, bakken, treffers):
    x, y, w, h = STELLINGVLAK
    rekken = list(REKKEN)
    rh = (h - 46 - 8 * (len(rekken) - 1)) / len(rekken)
    for i, rek_id in enumerate(rekken):
        t.o.append(stelling_van_boven(rek_id, x + 10, y + 36 + i * (rh + 8), w - 20, rh, bakken, treffers))


def _links_onder(t, breed):
    """Linkerstrook onderin: draaibank, freesbank, breed looppad, ruw gietwerk (pallets, breed x 3 hoog)."""
    t.zone("Draaibank / freesbank", 16, 390, 220, 286, "#6d6d6d")
    t.machine("Draaibank", 26, 470, 96, 120, "#6d6d6d")
    t.machine("Freesbank", 130, 470, 96, 120, "#6d6d6d")
    t.looppad(248, 390, 44, 286, "breed looppad")
    x, y, w, h = 304, 390, 180, 286
    t.zone("Ruw gietwerk", x, y, w, h, "#8d6e45")
    rh, top = 66, 440
    kb = (w - 20) / breed
    zichtbaar = set()
    for rij in range(1, HOOG + 1):  # rij 1 = onder
        for kolom in range(1, breed + 1):
            code = plekcode(kolom, rij)
            zichtbaar.add(code)
            t.palletplek(x + 10 + (kolom - 1) * kb + 1, top + (HOOG - rij) * rh, kb - 2, rh - 10,
                         f"{kolom}.{rij}", code)
    bezet = sum(1 for c in zichtbaar if t.bakken.get(c))
    t.tekst(x + w / 2, y + h - 12, f"{breed} breed x {HOOG} hoog · {bezet} bezet", 10, kleur="#6d4c2a")


def _met_robots(t, namen, x, w, kleur, boven, onder, gat=8):
    """Machines op een rij met een werkende UR10 (klein kaartje) midden boven of onder een machine."""
    mw = (w - gat * (len(namen) - 1)) / len(namen)
    t.rij(namen, x, 498, w, 96, kleur, gat)
    rb, rh = min(mw * 0.62, 60), 52
    for naam in boven:
        t.robot(x + namen.index(naam) * (mw + gat) + (mw - rb) / 2, 498 - 6 - rh, rb, rh, f"UR10-{naam}")
    for naam in onder:
        t.robot(x + namen.index(naam) * (mw + gat) + (mw - rb) / 2, 600, rb, rh, f"UR10-{naam}")


def _vertanden(t):
    kleur = "#e8b400"
    t.robot(658, 418, 120, 106, "KUKA-P90")  # boven de P90
    # halffabricaten: 5 De Gier-bakken breed, 2 hoog (rechtop), tussen KUKA en P200
    t.vak(784, 418, 120, 106, "#fff", ROOD, 2, 6)
    t.tekst(844, 432, "Halffabricaten", 10.5, True)
    for niveau in range(2):
        yy = 438 + niveau * 42
        for k in range(5):
            nr = niveau * 5 + k + 1
            t.bakplek(790 + k * 21.6, yy, 21.6, 34, nr, f"HALF-{nr:02d}")
        t.vak(788, yy + 34, 112, 4, ROOD, INKT, 0.8)
    t.machine("P200", 910, 420, 66, 100, kleur)
    t.looppad(658, 528, 318, 34)
    t.machine("P90", 658, 570, 120, 100, kleur)
    t.looppad(786, 570, 116, 100, "breed looppad")
    t.machine("P60", 910, 570, 66, 100, kleur)


def _uitsnede(t, groep):
    """
    (x, y, w, h) van een machinegroep: precies de gestippelde zone(s) van die groep (met de lijn erbij).
    Een groep zonder eigen zone (F - Overige) krijgt een strakke rand om zijn machines.
    """
    vlakken = [z for z in t.zones if z[0] == groep]
    rand = 1.3  # halve lijndikte; zones liggen 16 px uit elkaar, dus de buren vallen erbuiten
    if not vlakken:
        vlakken = [v for v in t.vlakken if v[0] == groep]
        rand = 8
    if not vlakken:
        return 0, 0, HAL_B, HAL_H
    x0 = max(0, min(v[1] for v in vlakken) - rand)
    y0 = max(0, min(v[2] for v in vlakken) - rand)
    x1 = min(HAL_B, max(v[1] + v[3] for v in vlakken) + rand)
    y1 = min(HAL_H, max(v[2] + v[4] for v in vlakken) + rand)
    return x0, y0, x1 - x0, y1 - y0


def _afdekken(x, y, w, h):
    """Vier vlakken over alles buiten de uitsnede, zodat er ook bij een breder venster niets van
    andere groepen te zien is."""
    groot = 4 * (HAL_B + HAL_H)
    return "".join(
        f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="{ACHTERGROND_HUB}"/>'
        for rx, ry, rw, rh in (
            (-groot, -groot, 3 * groot, groot + y),  # boven
            (-groot, y + h, 3 * groot, groot),  # onder
            (-groot, y, groot + x, h),  # links
            (x + w, y, groot, h),  # rechts
        )
    )


def groepen_op_plattegrond():
    """Groepsletters met minstens een machine op de plattegrond, op volgorde."""
    return sorted({groep_van_machine(n) for n in MACHINES} - {""})


def bovenaanzicht(bakken, treffers=(), breed=BREED_STANDAARD, hub=False, groep=None):
    """
    Plattegrond van de verspaning van bovenaf. Op een telefoon schuif je opzij; de verhoudingen blijven gelijk.
    bakken = woordenboek locatie -> wat er ligt (bundels, bakken, pallets); treffers = locaties van de zoekopdracht (rood omrand);
    breed = pallets ruw gietwerk naast elkaar.
    hub = ook robots en groepszones klikbaar (alleen-lezen viewer van de hub);
    groep = groepsletter: alleen het stuk van die machinegroep, de rest vaag en niet klikbaar.
    """
    treffers = set(treffers)
    t = _Tekening(bakken, treffers, hub, groep)
    t.o.append(
        '<div class="lg rekvak"><svg viewBox="{viewbox}" style="width:100%;min-width:1100px;height:auto;display:block" '
        'role="img" aria-label="Plattegrond verspaning">'
    )
    t.vak(2, 2, HAL_B - 4, HAL_H - 4, "#e6e8eb", "#ddd", 2, 16)
    _links_onder(t, breed)
    t.o.append(f'<g transform="translate({LINKS} 0)">')
    t.dx = LINKS
    for zone in ZONES:
        t.zone(*zone)
    t.rij(["Habrama", "Kasto"], 26, 46, 280, 130, "#e0559a")
    _eisele(t)
    _frezen(t)
    _stellingen(t, bakken, treffers)
    # UR10 boven de SR38-2 en de 65-3, onder de SR38-1 en de 65-2
    _met_robots(t, ["Star SR38-2", "Star SR38-1"], 26, 180, "#2e9e4f", ["Star SR38-2"], ["Star SR38-1"])
    _met_robots(t, ["Sprint 65-3", "Sprint 65-2", "Sprint 65-1", "Sprint 50"], 242, 380, "#2f6db5",
                ["Sprint 65-3"], ["Sprint 65-2"])
    _vertanden(t)
    t.o.append("</g>")
    if groep:
        x, y, w, h = _uitsnede(t, groep)
        t.o.append(_afdekken(x, y, w, h))
        viewbox = f"{x:.1f} {y:.1f} {w:.1f} {h:.1f}"
    else:
        viewbox = f"0 0 {HAL_B} {HAL_H}"
    t.o.append("</svg></div>")
    t.o[0] = t.o[0].replace("{viewbox}", viewbox)
    return "".join(t.o)
