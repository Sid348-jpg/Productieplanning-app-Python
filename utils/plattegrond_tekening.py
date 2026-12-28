"""
Plattegrond van de verspaning van bovenaf (SVG), volgens het afgesproken ontwerp
(tools/ontwerp_plattegrond/plattegrond_voorbeeld.png, "voorbeeld 7"), van links naar rechts zoals in de hal.
Machines met hun plaatje en statuslamp (components/machine_tekening.py), werkende KUKA- en UR10-robots
bewegen (components/robot_tekening.py). Klikbaar (components/klikbare_tekening.py): de machines
(data-kies="machine:naam"), de materiaalstellingen ("rek:VSA") en de bak- en palletplekken ("loc:HALF-01",
ook de pallets ruw gietwerk "loc:RG-01-1");
een gevulde plek toont de bak of pallet met artikelnummer en aantal.
Zonder Streamlit, zodat het te testen is.
"""

from html import escape

from components import robot_tekening
from components.machine_tekening import INKT, METAAL, METAAL_DONKER, tekening
from utils.plek_prio import merk_tekst, stijl_van
from utils.ruw_gietwerk import BREED_STANDAARD, HOOG, plekcode
from utils.stelling_indeling import (
    FREESMACHINES, GEREED_PLEKKEN, GIETWERK_PLEKKEN, LENGTE_STELLING_M, MACHINES, P200_BAKKEN, REKKEN, VLOERPLEKKEN, WAS_BAKKEN,
    UITBESTEED_PLEKKEN, bakgroep_van, item_titel,
)
from utils.stelling_tekening import drager, stelling_van_boven

LINKS = 500  # extra strook links onderin: CTX400, HEC500D 1 met Broots erboven, breed looppad, ruw gietwerk
PAD = 60  # breed heftruckpad over de hele breedte, tussen de bovenste en de onderste rij
ONDER_Y = 390 + PAD  # bovenkant van de onderste rij
ONDER_H = 286 + 156  # onderste rij, hoger voor het wasgedeelte bij Vertanden
HAL_B, HAL_H = 1000 + LINKS, ONDER_Y + ONDER_H + 14
ZOOMBALK_H = 46  # zoomknoppen boven de tekening (40 px + 6 px marge, CSS .zoomknoppen)
MIN_BREED = 1100  # smaller scherm: opzij schuiven, de tekening wordt niet smaller dan dit
ROOD = "#D0323A"
ROBOT = "#f28c28"
LAMP_ONBEKEND = "#9e9e9e"  # grijs: status nog niet bekend (later uit de planning)

# Zones: naam, x, y, breedte, hoogte, kleur (kleuren van de tekening van de gebruiker)
ZONES = [
    ("Habrama / Kasto", 16, 16, 300, 170, "#e0559a"),
    ("Eisele / robot / Emag", 332, 16, 280, 358, "#7b3fd0"),
    ("Frezen", 628, 16, 356, 358, "#f08c00"),
    ("Materiaalstellingen", 16, 202, 300, 172, ROOD),
    ("Star", 16, ONDER_Y, 200, ONDER_H, "#2e9e4f"),
    ("Sprints", 232, ONDER_Y, 400, ONDER_H, "#2f6db5"),
    ("Vertanden", 648, ONDER_Y, 336, ONDER_H, "#e8b400"),
]
STELLINGVLAK = (16, 202, 300, 172)
GANG = "#d3d7dc"  # lichtgrijs looppad tussen de kaarten (zones)
# Looppaden tussen de kaarten: x, y, breedte, hoogte (hele hal; het rechterdeel begint op x = LINKS)
GANGEN = [
    (LINKS - 16, ONDER_Y, 32, ONDER_H),  # tussen ruw gietwerk en Star
    (LINKS + 16, 186, 300, 16),  # tussen Habrama / Kasto en materiaalstellingen
    (LINKS + 316, 16, 16, 358),  # tussen Habrama/stellingen en Eisele
    (LINKS + 612, 16, 16, 358),  # tussen Eisele en Frezen
    (LINKS + 216, ONDER_Y, 16, ONDER_H),  # tussen Star en Sprints
    (LINKS + 632, ONDER_Y, 16, ONDER_H),  # tussen Sprints en Vertanden
]


class _Tekening:
    """Verzamelt SVG-stukken."""

    def __init__(self, bakken=None, treffers=(), toestand=None, merken=None, kaart_apart=False):
        self.kaart_apart = kaart_apart
        self.o = []
        self.bakken = bakken or {}
        self.treffers = set(treffers)
        self.toestand = toestand or {}
        self.merken = merken or {}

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
        stand = self.toestand.get(naam) or {}
        lamp = stand.get("lamp") or LAMP_ONBEKEND
        orders = stand.get("orders") or []
        self.o.append(
            f'<g class="mach" data-kies="machine:{escape(naam)}" tabindex="0" role="button" '
            f'aria-label="{escape(naam)}: orders, storing of onderhoud">'
            f"<title>{escape(naam)}{' · ' + code if code else ''}"
            f"{' · order ' + ', '.join(po for po, _a in orders) if orders else ''} (tik voor orders, storing of onderhoud)</title>"
        )
        if h < 60:
            self.vak(x, y, w, h, "#fff", kleur, 2, 6, 'class="rand"')
            self.plaatje(soort, x + 2, y + 2, w - 4, h - 16, lamp)
            self.tekst(x + w / 2, y + h - 4, naam, 9.5, True, max_breed=w - 4)
        else:
            self.vak(x, y, w, h, "#fff", kleur, 2, 8, 'class="rand"')
            self.plaatje(soort, x + 4, y + 4, w - 8, h - 34, lamp)
            self.tekst(x + w / 2, y + h - 16, naam, 11.5, True, max_breed=w - 6)
            self.tekst(x + w / 2, y + h - 4, code, 9.5, kleur="#666")
        self.o.append("</g>")

    def orderkaart(self, naam, x, y, w, h, nr=0, alles=True):
        """Apart kaartje onder het machinekaartje: PO-nummer en artikelnummer van de order op de machine,
        streep links in de kleur van de lamp; leeg = gestippeld "geen order". nr = welke order (freesmachines
        hebben 2 kaartjes); alles: bij meer orders dan kaartjes "+N" erbij."""
        stand = self.toestand.get(naam) or {}
        lamp = stand.get("lamp") or LAMP_ONBEKEND
        orders = stand.get("orders") or []
        # kaart_apart (TV-weergave): tik op een order opent de order in plaats van de machine
        kies = f"order:{naam}:{nr}" if self.kaart_apart and nr < len(orders) else f"machine:{naam}"
        self.o.append(f'<g class="mach" data-kies="{escape(kies)}" role="button">')
        if nr >= len(orders):
            self.vak(x, y, w, h, "#ffffff99", "#b0b6bd", 1, 5, 'class="rand" stroke-dasharray="4 3"')
            self.tekst(x + w / 2, y + h / 2 + 3.5, "geen order", 9, kleur="#9aa2ab", max_breed=w - 6)
            self.o.append("<title>Geen order gestart</title></g>")
            return
        po, artikel = orders[nr]
        extra = f" +{len(orders) - nr - 1}" if alles and len(orders) > nr + 1 else ""
        self.o.append(f"<title>Order {escape(po)} · {escape(artikel)}</title>")
        self.vak(x, y, w, h, "#fff", "#c9ced4", 1, 5, 'class="rand"')
        self.vak(x, y, 5, h, lamp, rx=2)
        if h >= 28:
            self.tekst(x + w / 2 + 2, y + h / 2 - 2, f"PO {po}{extra}", 10, True, max_breed=w - 10)
            self.tekst(x + w / 2 + 2, y + h / 2 + 10, artikel, 9.5, kleur="#444", max_breed=w - 10)
        else:
            self.tekst(x + w / 2 + 2, y + h / 2 + 3.5, f"{po}{extra} · {artikel}", 9, True, max_breed=w - 10)
        self.o.append("</g>")

    def machine_met_order(self, naam, x, y, w, h, kleur, oh=30, gat=3):
        """Machinekaartje (hoogte h - oh - gat) met eronder het orderkaartje (hoogte oh); samen hoogte h."""
        self.machine(naam, x, y, w, h - oh - gat, kleur)
        self.orderkaart(naam, x, y + h - oh, w, oh)

    def robot(self, x, y, w, h, soort="KUKA", in_aanbouw=False, naam=None):
        """Werkende robot (KUKA of UR10): beweegt (pakt links, legt rechts neer).
        in_aanbouw: geel-zwarte banner "UNDER CONSTRUCTION" over het kaartje.
        naam (sleutel in ROBOTS): klikbaar (alleen storing of onderhoud melden) en met statuslampje."""
        kleur = ROBOT if soort == "KUKA" else robot_tekening.UR_BLAUW
        klein = h < 80
        status = "under construction" if in_aanbouw else "werkt"
        if naam:
            self.o.append(
                f'<g class="mach" data-kies="machine:{escape(naam)}" tabindex="0" role="button" '
                f'aria-label="{escape(naam)}: storing of onderhoud melden">'
                f"<title>{soort} robot ({status}) · {escape(naam)} · tik voor storing of onderhoud</title>"
            )
        else:
            self.o.append(f"<g><title>{soort} robot ({status})</title>")
        self.vak(x, y, w, h, "#fff", kleur, 2, 6 if klein else 8)
        onder = 13 if klein else 34
        bh = (10 if klein else 16) if in_aanbouw else 0  # ruimte voor de banner onder het plaatje
        self.o.append(robot_tekening.svg(x + 2, y + 2, w - 4, h - onder - 2 - (bh + 2 if bh else 0), soort))
        if in_aanbouw:
            self.bouwbanner(x, y + h - onder - bh + (1 if klein else 2), w, bh, klein)
        self.tekst(x + w / 2, y + h - (4 if klein else 16), soort if klein else f"{soort} robot",
                   9 if klein else 11.5, True, max_breed=w - 6)
        if naam:  # statuslampje rechtsboven
            lamp = (self.toestand.get(naam) or {}).get("lamp") or LAMP_ONBEKEND
            self.o.append(
                f'<circle cx="{x + w - 8:.1f}" cy="{y + 8:.1f}" r="{4.5 if klein else 6}" fill="{lamp}" '
                f'stroke="{INKT}" stroke-width="1.2"/>'
            )
        self.o.append("</g>")

    def bouwbanner(self, x, by, w, bh, klein):
        """Geel-zwarte strook met "UNDER CONSTRUCTION" tussen het robotplaatje en de naam."""
        self.vak(x + 3, by, w - 6, bh, "#ffd400", "#212121", 1)
        self.tekst(x + w / 2, by + bh - (2.5 if klein else 4.5), "UNDER CONSTRUCTION", 6.5 if klein else 9, True,
                   max_breed=w - 10)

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

    def gang(self, x, y, w, h):
        """Lichtgrijs looppad tussen de kaarten, met een witte gestippelde middenlijn."""
        self.vak(x, y, w, h, GANG)
        if w >= h:
            lijn = f'M{x + 4:.1f} {y + h / 2:.1f} H{x + w - 4:.1f}'
        else:
            lijn = f'M{x + w / 2:.1f} {y + 4:.1f} V{y + h - 4:.1f}'
        self.o.append(f'<path d="{lijn}" stroke="#fff" stroke-width="1.5" stroke-dasharray="8 6" fill="none"/>')

    def _plek(self, code, inhoud_leeg, x, y, w, h, gedraaid=False, teken_in=False):
        """Klikbare bak- of palletplek: leeg gestippeld, gevuld met de bak/pallet (eerste regel) erop.
        Een tik opent de hele groep groot (venster, 'bakken:groep'); zonder groep de plek zelf ('loc:code').
        teken_in: achterstand of prio groot op de bak zelf (op het etiket), anders klein in de hoek."""
        groep = bakgroep_van(code)
        kies = f"bakken:{groep}" if groep else None
        items = self.bakken.get(code) or []
        titel = VLOERPLEKKEN[code][1] + ": " + (" | ".join(item_titel(i) for i in items) if items else "leeg")
        merk = self.merken.get(code)
        if merk:
            titel += f" ({merk_tekst(merk)})"
        self.o.append(
            f'<g class="plek{" zoek" if code in self.treffers else ""}" data-kies="{kies or "loc:" + code}" '
            f'tabindex="0" role="button" aria-label="{escape(titel)}"><title>{escape(titel)}</title>'
        )
        self.vak(x, y, w, h, "#ffffff01", "#9aa2ab" if not items else "none", 1.2, 3,
                 'class="rand"' + ('' if items else ' stroke-dasharray="4 3"'))
        if items:
            if gedraaid:  # kwartslag: rechtop getekend met breedte en hoogte verwisseld, dan om het midden draaien
                cx, cy = x + w / 2, y + h / 2
                self.o.append(f'<g transform="rotate(-90 {cx:.1f} {cy:.1f})">'
                              f"{drager(cx - h / 2, cy - w / 2, h, w, items[0])}</g>")
            else:
                self.o.append(drager(x + 1, y + 1, w - 2, h - 2, items[0]))
            if merk and teken_in:
                self._teken_op_bak(x, y, w, h, merk, len(items) - 1, gedraaid)
            elif len(items) > 1:
                # met een teken rechtsboven staat het aantal linksboven
                self.tekst(x + 2 if merk else x + w - 2, y + 8, f"+{len(items) - 1}", 7.5, True, ROOD,
                           anker="start" if merk else "end")
            if merk and not teken_in:
                rand, letter = stijl_van(merk)
                self.vak(x, y, w, h, "none", rand, 3, 4)
                breed = 12 + 5 * (len(merk) - 1)  # "!1" of "!12": het rondje wordt een ovaal
                midden = x + w + 3 - breed / 2
                self.vak(midden - breed / 2, y - 3, breed, 12, rand, "#fff", 1, 6)
                self.tekst(midden, y + 6, merk, 8.5, True, letter)
        else:
            inhoud_leeg()
        self.o.append("</g>")

    def _teken_op_bak(self, x, y, w, h, merk, meer, gedraaid):
        """Achterstand of prio groot op de bak; de pootjes (onder, of rechts als hij gedraaid is) blijven vrij."""
        rand, letter = stijl_van(merk)
        bw, bh = (w - 8, h) if gedraaid else (w, h - 8)
        self.vak(x, y, bw, bh, rand, "#fff", 1, 3)
        midden, grootte = y + bh / 2, 13
        self.tekst(x + bw / 2, midden + (1 if meer else 4.7), merk, grootte, True, letter, max_breed=bw - 3)
        if meer:  # nog meer orders op deze plek
            self.tekst(x + bw / 2, midden + 8.5, f"+{meer}", 7.5, True, letter)

    def palletplek(self, x, y, w, h, naam, code):
        """Palletplek van bovenaf (klein formaat), met wat er hoort te staan."""
        def leeg():
            self.vak(x + 2, y + h - 7, w - 4, 5, "none", "#c89b5e", 1, 1)
            self.tekst(x + w / 2, y + h / 2, naam, 7.5, kleur="#666", max_breed=w - 3)
        self._plek(code, leeg, x, y, w, h)

    def bakplek(self, x, y, w, h, nr, code, artikel_groot=False, gedraaid=False):
        """Plek voor een De Gier-bak (rechtop). Een tik opent de hele groep bakken groot (venster).
        gedraaid: bak een kwartslag gedraaid (pootjes rechts).
        artikel_groot: het artikelnummer over meer regels op de bak, zodat het helemaal te lezen is."""
        def leeg():
            self.tekst(x + w / 2, y + h / 2 + 3, f".{nr}", 8, kleur="#9aa2ab")
        self._plek(code, leeg, x + 2, y + 2, w - 4, h - 4, gedraaid, teken_in=not artikel_groot)
        items = self.bakken.get(code) or []
        if artikel_groot and items:
            self._etiket(x + 4, y + 9, w - 8, str(items[0].get("artikelnummer") or ""))

    def _etiket(self, x, y, w, artikel):
        """Wit etiket met het artikelnummer in hoogstens 3 regels (F.TW40 / 05 / SL06IH)."""
        delen = artikel.split(".")
        if len(delen) > 2:
            delen = [".".join(delen[:2]), ".".join(delen[2:-1]), delen[-1]]
        self.o.append('<g pointer-events="none">')  # een tik gaat naar de bak eronder
        self.vak(x, y, w, 17.5, "#fff", "#9aa2ab", 0.8, 2)
        for i, regel in enumerate(d for d in delen if d):
            self.tekst(x + w / 2, y + 5.6 + i * 5.3, regel, 5.4, True, max_breed=w - 2)
        self.o.append("</g>")


def _eisele(t):
    # boven: materiaalaanvoer van de Eisele (6 m, rollenbaan) met pijl naar de Eisele
    t.vak(342, 44, 260, 28, METAAL, INKT, 1.5, 3)
    for i in range(18):
        t.vak(347 + i * 14.2, 47, 6, 22, METAAL_DONKER, INKT, 0.8, 3)
    t.vak(400, 50, 150, 16, "#ffffffdd", rx=3)
    t.tekst(475, 62, f"aanvoer Eisele · {LENGTE_STELLING_M} m", 10.5, True, INKT)
    t.o.append(f'<path d="M590 72 v8 m-5 -5 l5 5 l5 -5" fill="none" stroke="{INKT}" stroke-width="2"/>')
    # links: vloerplek materiaal (6 m) en de buffer van de Eisele, even lang
    t.vak(342, 80, 40, 226, "#fff", ROOD, 2, 4, 'stroke-dasharray="5 4"')
    t.tekst(366, 193, f"vloer materiaal · {LENGTE_STELLING_M} m", 11, True, ROOD, draai=True)
    t.vak(388, 80, 56, 226, "#fff", ROOD, 2, 4, 'stroke-dasharray="5 4"')
    t.tekst(420, 193, f"buffer Eisele · {LENGTE_STELLING_M} m", 10.5, True, ROOD, draai=True)
    t.machine_met_order("Eisele", 452, 82, 150, 81, "#7b3fd0", 26)
    t.robot(452, 167, 150, 48, naam="KUKA Eisele")
    t.machine_met_order("Emag VL100", 452, 219, 150, 81, "#7b3fd0", 26)
    # onderin: parkeerplaats gereed product (De Gier-bakken): controle op aantal en waskwaliteit, dan naar
    # de voorraad; een bak hier plaatsen stuurt een melding naar de controleurs
    t.vak(342, 312, 260, 58, "#fff", ROOD, 2.5, 6)
    t.tekst(348, 324, "Gereed product · controle → voorraad", 9.5, True, ROOD, anker="start")
    t.tekst(596, 324, "🔔 melding", 8.5, True, "#666", anker="end")
    bw = 250 / GEREED_PLEKKEN
    for i in range(GEREED_PLEKKEN):
        t.bakplek(347 + i * bw, 327, bw, 38, i + 1, f"GEREED-{i + 1}")
    t.vak(347, 363, 250, 4, ROOD, INKT, 0.8)


def _frezen(t):
    kleur = "#f08c00"
    pb, ph = 25, 40  # klein formaat pallet
    for i, naam in enumerate(FREESMACHINES):
        x = 638 + i * 86
        t.machine(naam, x, 44, 80, 76, kleur)
        # 2 orderkaartjes onder de machine (er kunnen 2 orders tegelijk lopen), dan de pallets
        t.orderkaart(naam, x, 124, 80, 32, 0, alles=False)
        t.orderkaart(naam, x, 160, 80, 32, 1)
        py = 198
        if naam == "H50-1":  # KUKA onder de H50-1: volgend project, staat stil
            t.o.append("<g><title>KUKA robot (later)</title>")
            t.vak(x, 196, 80, 44, "#fff", ROBOT, 1.5, 6, 'stroke-dasharray="4 3"')
            t.o.append(robot_tekening.stil(x + 4, 198, 46, 38))
            t.tekst(x + 64, 222, "later", 9, True, ROBOT)
            t.o.append("</g>")
            py = 244
        code = MACHINES[naam][0]
        t.palletplek(x + 12, py, pb, ph, "Huis", f"{code}-HUIS")
        t.palletplek(x + 43, py, pb, ph, "Deksel", f"{code}-DEKSEL")


def _stellingen(t, bakken, treffers):
    x, y, w, h = STELLINGVLAK
    rekken = list(REKKEN)
    rh = (h - 46 - 8 * (len(rekken) - 1)) / len(rekken)
    for i, rek_id in enumerate(rekken):
        t.o.append(stelling_van_boven(rek_id, x + 10, y + 36 + i * (rh + 8), w - 20, rh, bakken, treffers))


def _links_onder(t, breed):
    """Linkerstrook onderin: CTX400, HEC500D 1 met Broots erboven, breed looppad, ruw gietwerk (pallets, breed x 3 hoog)."""
    y, h = ONDER_Y, ONDER_H
    t.zone("Draaibank / freesbank", 16, y, 220, h, "#6d6d6d")
    # Broots boven de HEC500D 1 (FR005); CTX400 (DR005) ernaast; elk met lamp en orderkaartje
    t.machine_met_order("Broots", 130, y + 34, 96, 132, "#6d6d6d")
    t.machine_met_order("CTX400", 26, y + 176, 96, 152, "#6d6d6d")
    t.machine_met_order("HEC500D 1", 130, y + 176, 96, 152, "#6d6d6d")
    t.looppad(248, y, 44, h, "breed looppad")
    x, w = 304, 180
    t.zone("Ruw gietwerk", x, y, w, h, "#8d6e45")
    rh, top = 66, y + 120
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


def _parkeerblok(t, naam, x, y, breed=4, hoog=2):
    """Parkeerplaats voor De Gier-bakken, bakplekken even groot als bij Gereed product (alleen getekend,
    nog zonder functie); onder elke rij een rode balk zo breed als de rij bakken (zoals Halffabricaten)."""
    bw, bh = 31.25, 38
    w, h = breed * bw + 10, 20 + hoog * bh + 6
    t.vak(x, y, w, h, "#fff", ROOD, 2.5, 6)
    t.tekst(x + 6, y + 13, f"Parkeerplaats {naam}", 9.5, True, ROOD, anker="start", max_breed=w - 10)
    nr = 0
    for r in range(hoog):
        for k in range(breed):
            nr += 1
            t.vak(x + 5 + k * bw + 2, y + 20 + r * bh + 2, bw - 4, bh - 8, "#ffffff01", "#9aa2ab", 1.2, 3,
                  'stroke-dasharray="4 3"')
            t.tekst(x + 5 + k * bw + bw / 2, y + 20 + r * bh + bh / 2 - 3, f".{nr}", 8, kleur="#9aa2ab")
        t.vak(x + 5, y + 20 + (r + 1) * bh - 5, breed * bw, 4, ROOD, INKT, 0.8)


def _kardex(t, x, y, w, h):
    """Kardex paternosterkast van bovenaf: grijze kast met dak, ventilatie en bedieningszijde (alleen getekend)."""
    t.vak(x, y, w, h, "#59646f", "#2f3740", 2, 5)
    t.vak(x + 6, y + 6, w - 12, h - 28, "#7d8995", "#2f3740", 1, 3)
    for i in range(1, 8):  # dakplaten
        lx = x + 6 + i * (w - 12) / 8
        t.o.append(f'<line x1="{lx:.1f}" y1="{y + 6}" x2="{lx:.1f}" y2="{y + h - 22}" stroke="#59646f" stroke-width="1"/>')
    for cx in (x + w * 0.27, x + w * 0.73):  # ventilatie
        t.o.append(f'<circle cx="{cx:.1f}" cy="{y + (h - 16) / 2:.1f}" r="9" fill="#59646f" stroke="#2f3740" stroke-width="1.2"/>')
        t.o.append(f'<circle cx="{cx:.1f}" cy="{y + (h - 16) / 2:.1f}" r="3" fill="#2f3740"/>')
    t.vak(x + w / 2 - 30, y + h - 18, 60, 14, "#2f3740", rx=2)  # bedieningsopening onderin
    t.vak(x + w / 2 - 24, y + h - 15, 48, 8, "#9ed0e6", rx=1)
    t.tekst(x + w / 2, y + h / 2 - 6 + 4, "KARDEX", 11, True, "#fff")


def _magazijn(t):
    """Centraal magazijn links boven, tegenover het heftruckpad: onderaan de Kardex paternosterkast, erboven een
    smal looppad, daarboven de parkeerplaatsen UB Harderij en Verzinken (elk 4 breed, 2 hoog; alleen getekend).
    De kaart stopt net rechts van die parkeerplaatsen; ernaast de kaart "Uitbesteed (nu weg)"."""
    rechts = 253.5  # net voorbij de parkeerplaatsen (110.5 + 135)
    t.zone("Centraal magazijn", 16, 16, rechts - 16, 358, "#00838f")
    _parkeerblok(t, "Verzinken", 110.5, 44)
    _parkeerblok(t, "UB Harderij", 110.5, 148)
    t.looppad(28, 253, rechts - 40, 14, "")
    t.tekst(70, 263.5, "smal looppad", 10, kleur="#8a7a2a")
    _kardex(t, 130, 270, 96, 99)
    _uitbesteed(t, rechts + 16, 484)


def _uitbesteed(t, x, rechts):
    """Kaart met de De Gier-bakken die nu weg zijn: Verzinkerij, en Harderij met een rij Sabo en een rij Bodycote."""
    t.zone("Uitbesteed (nu weg)", x, 16, rechts - x, 358, "#00838f")
    bw, bh = 31.25, 38  # zelfde bakplek als bij Gereed product
    breed = UITBESTEED_PLEKKEN * bw
    bx = x + (rechts - x - breed - 10) / 2
    for titel, y, h in (("Verzinkerij", 46, 64), ("Harderij", 148, 134)):
        t.vak(bx, y, breed + 10, h, "#fff", ROOD, 2.5, 6)
        t.tekst(bx + 6, y + 14, titel, 10, True, ROOD, anker="start")
    t.tekst(bx + 6, 177, "Sabo", 9, True, "#555", anker="start")
    t.tekst(bx + 6, 232, "Bodycote", 9, True, "#555", anker="start")
    for voorvoegsel, y in (("ZINK", 66), ("SABO", 181), ("BODY", 236)):
        for k in range(UITBESTEED_PLEKKEN):
            t.bakplek(bx + 5 + k * bw, y, bw, bh, k + 1, f"{voorvoegsel}-{k + 1}", artikel_groot=True)
        t.vak(bx + 5, y + bh - 5, breed, 4, ROOD, INKT, 0.8)


def _met_robots(t, namen, x, w, kleur, boven, onder, gat=8, in_aanbouw=False):
    """Machines op een rij met een werkende UR10 (klein kaartje) midden boven of onder een machine."""
    mw = (w - gat * (len(namen) - 1)) / len(namen)
    ym = ONDER_Y + 130  # midden in de (hogere) onderste rij
    t.rij(namen, x, ym, w, 96, kleur, gat)
    for i, naam in enumerate(namen):
        t.orderkaart(naam, x + i * (mw + gat), ym + 100, mw, 32)
    rb, rh = min(mw * 0.62, 60), 52
    for naam in boven:
        t.robot(x + namen.index(naam) * (mw + gat) + (mw - rb) / 2, ym - 6 - rh, rb, rh, "UR10", in_aanbouw, f"UR10 {naam}")
    for naam in onder:
        t.robot(x + namen.index(naam) * (mw + gat) + (mw - rb) / 2, ym + 138, rb, rh, "UR10", in_aanbouw, f"UR10 {naam}")


def _heftruckpad(t):
    """Breed heftruckpad over de hele breedte, tussen de bovenste en de onderste rij."""
    y, h = 382, PAD - 8
    t.vak(8, y, HAL_B - 16, h, "#5c6066", rx=4)
    t.vak(8, y + 3, HAL_B - 16, 3, "#f2c200")
    t.vak(8, y + h - 6, HAL_B - 16, 3, "#f2c200")
    t.o.append(f'<line x1="20" y1="{y + h / 2}" x2="{HAL_B - 20}" y2="{y + h / 2}" stroke="#fff" '
               'stroke-width="2" stroke-dasharray="18 14"/>')
    for x in (300, 760, 1220):
        t.vak(x - 85, y + h / 2 - 10, 170, 20, "#5c6066")
        t.tekst(x, y + h / 2 + 5, "⇄  heftruckpad (breed)  ⇄", 12, True, "#fff")


def _route_tijden(punten, stops, snel=60.0, wacht=2.5):
    """keyTimes, keyPoints en duur (s) voor een looproute met rechte stukken; bij elke stop even stilstaan."""
    lengtes = [abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(punten, punten[1:])]
    totaal, t, afgelegd, tijden, plekken = sum(lengtes), 0.0, 0.0, [], []
    for i in range(len(punten)):
        if i in stops:
            tijden.append(t)
            plekken.append(afgelegd / totaal)
            t += wacht
        tijden.append(t)
        plekken.append(afgelegd / totaal)
        if i < len(lengtes):
            afgelegd += lengtes[i]
            t += lengtes[i] / snel
    return ";".join(f"{x / t:.4f}" for x in tijden), ";".join(f"{x:.4f}" for x in plekken), t


def _medewerker(t):
    """
    Medewerker (van bovenaf) met een stapelkar en een De Gier-bak vol producten. Loopt over het heftruckpad:
    bakken bij de wasmachines -> parkeerplaats gereed product -> halffabricaten -> terug, en staat bij elke
    plek even stil. Alleen SVG-animatie (geen JavaScript); hele tekening in hal-coordinaten.
    """
    d = ONDER_Y + 156 - 390  # Vertanden onder het wasgedeelte (zoals in _vertanden)
    was_x, gereed_x, half_x, gang_x = LINKS + 700, LINKS + 472, LINKS + 826, LINKS + 640
    pad_y, gereed_y, was_y = 382 + (PAD - 8) * 3 / 4, 395, ONDER_Y + 45
    loop_y = 528 + d + 28  # looppad onder de halffabricaten
    punten = [(was_x, was_y), (was_x, was_y + 5), (was_x, pad_y), (gereed_x, pad_y), (gereed_x, gereed_y),
              (gereed_x, pad_y), (gang_x, pad_y), (gang_x, loop_y), (half_x, loop_y), (half_x, loop_y - 14),
              (half_x, loop_y), (gang_x, loop_y), (gang_x, pad_y), (was_x, pad_y), (was_x, was_y)]
    tijden, plekken, duur = _route_tijden(punten, {0, 4, 9})
    pad = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in punten)

    def been(y, van, naar):
        return (f'<ellipse cx="0" cy="{y}" rx="3.2" ry="1.8" fill="#37474f"><animate attributeName="cx" '
                f'values="{van};{naar};{van}" dur="0.6s" repeatCount="indefinite"/></ellipse>')

    producten = "".join(
        f'<circle cx="{17 + k * 5.2:.1f}" cy="{-4 + r * 4}" r="1.7" fill="#b0bec5" stroke="#546e7a" stroke-width="0.6"/>'
        for r in range(3) for k in range(4))
    wielen = "".join(f'<circle cx="{x}" cy="{y}" r="1.6" fill="#263238"/>' for x in (13, 37) for y in (-8, 8))
    armen = "".join(f'<line x1="0" y1="{y}" x2="9" y2="{y * 0.8:.1f}" stroke="#1e5aa8" stroke-width="2.6" '
                    'stroke-linecap="round"/>' for y in (-6, 6))
    t.o.append(
        '<g class="medewerker"><title>Medewerker met stapelkar</title><g transform="scale(1.25)">'
        # stapelkar (smal) met handgreep en een De Gier-bak met producten
        '<rect x="11" y="-8" width="28" height="16" rx="2" fill="#78909c" stroke="#263238" stroke-width="1"/>'
        f'{wielen}<line x1="10" y1="-7" x2="10" y2="7" stroke="#263238" stroke-width="2.2" stroke-linecap="round"/>'
        f'<rect x="13.5" y="-6.5" width="23" height="13" rx="1.5" fill="{ROOD}" stroke="#7f1d22" stroke-width="1"/>'
        f'<rect x="15" y="-5.2" width="20" height="10.4" fill="#8e2128"/>{producten}'
        # benen (lopen), lijf, armen naar de handgreep, hoofd met helm
        f'{been(-3, -3, 3)}{been(3, 3, -3)}'
        '<ellipse cx="0" cy="0" rx="4.5" ry="7.5" fill="#1e5aa8" stroke="#0d3570" stroke-width="0.8"/>'
        f'{armen}<circle cx="1" cy="0" r="4.2" fill="#ffca28" stroke="#c79100" stroke-width="0.8"/></g>'
        f'<animateMotion dur="{duur:.1f}s" repeatCount="indefinite" rotate="auto" calcMode="linear" '
        f'keyTimes="{tijden}" keyPoints="{plekken}" path="{pad}"/></g>'
    )


def _wassen(t):
    """Bovenin Vertanden: gietwerk te wassen (pallets) boven de wasmachines, De Gier-bakken naast WAS001."""
    y, pb = ONDER_Y, 28
    t.vak(746, y + 30, 152, 56, "#ffffff99", "#8d6e45", 1.5, 6)
    t.tekst(752, y + 43, f"Gietwerk te wassen · {GIETWERK_PLEKKEN} van max 8", 9.5, True, "#6d4c2a", anker="start",
            max_breed=140)
    for i in range(GIETWERK_PLEKKEN):
        t.palletplek(756 + i * 35, y + 47, pb, 36, f".{i + 1}", f"GIET-{i + 1}")
    breed = WAS_BAKKEN // 2  # 2 hoog
    t.vak(658, y + 92, 8 + breed * 24 + 2, 86, "#fff", "#00a0b0", 1.5, 4)
    for niveau in range(2):
        yy = y + 96 + niveau * 40
        for k in range(breed):
            nr = niveau * breed + k + 1
            t.bakplek(663 + k * 24, yy, 24, 34, nr, f"WAS001-{nr}")
        t.vak(661, yy + 34, breed * 24 + 4, 4, ROOD, INKT, 0.8)
    t.machine_met_order("WAS001", 746, y + 92, 62, 86, "#00a0b0")
    t.looppad(812, y + 92, 20, 86)
    t.machine_met_order("WAS002", 836, y + 92, 62, 86, "#00a0b0")


def _klaar_voor_p200(t, x, onder):
    """De Gier-bakken "Klaar voor P200", boven de P200 en een kwartslag gedraaid: 2 rijen naast elkaar van
    4 bakken onder elkaar, rechts van elke rij een rode balk."""
    bl, bh, rijen = 34, 26, 2
    per_rij = P200_BAKKEN // rijen
    w, h = rijen * (bl + 5) + 3, per_rij * bh + 20
    y = onder - h
    t.vak(x, y, w, h, "#fff", ROOD, 2, 6)
    t.tekst(x + w / 2, y + 11, "Klaar voor P200", 9, True, max_breed=w - 6)
    for rij in range(rijen):
        xx = x + 2 + rij * (bl + 5)
        for k in range(per_rij):
            nr = rij * per_rij + k + 1
            t.bakplek(xx, y + 16 + k * bh, bl, bh, nr, f"P200-{nr}", gedraaid=True)
        t.vak(xx + bl, y + 16, 4, per_rij * bh, ROOD, INKT, 0.8)


def _vertanden(t):
    kleur = "#e8b400"
    _wassen(t)
    d = ONDER_Y + 156 - 390  # onder het wasgedeelte
    t.robot(658, 418 + d, 84, 106, in_aanbouw=True, naam="KUKA Vertanden")  # boven de P90
    # halffabricaten: 5 De Gier-bakken breed, 2 hoog (rechtop), tussen KUKA en P200
    t.vak(748, 418 + d, 156, 106, "#fff", ROOD, 2, 6)
    t.tekst(826, 432 + d, "Halffabricaten", 10.5, True)
    for niveau in range(2):
        yy = 436 + d + niveau * 43
        for k in range(5):
            nr = niveau * 5 + k + 1
            t.bakplek(752 + k * 29.6, yy, 29.6, 36, nr, f"HALF-{nr:02d}")
        t.vak(751, yy + 36, 150, 4, ROOD, INKT, 0.8)
    _klaar_voor_p200(t, 900, 418 + d - 6)
    t.machine_met_order("P200", 910, 418 + d, 66, 106, kleur)
    t.looppad(658, 528 + d, 318, 34)
    t.machine_met_order("P90", 658, 568 + d, 84, 104, kleur)
    t.looppad(750, 568 + d, 152, 104, "breed looppad")
    t.machine_met_order("P60", 910, 568 + d, 66, 104, kleur)


def bovenaanzicht(bakken, treffers=(), breed=BREED_STANDAARD, toestand=None, merken=None, kaart_apart=False):
    """
    Plattegrond van de verspaning van bovenaf. Op een telefoon schuif je opzij; de verhoudingen blijven gelijk.
    bakken = woordenboek locatie -> wat er ligt (bundels, bakken, pallets); treffers = locaties van de zoekopdracht (rood omrand);
    breed = pallets ruw gietwerk naast elkaar;
    toestand = machinenaam -> {"lamp": kleur, "orders": [(PO-nummer, artikel)]} (lamp; orderkaartje onder de machine).
    Op een smal scherm begint de tekening in het midden (data-midden, components/klikbare_tekening.py).
    """
    treffers = set(treffers)
    t = _Tekening(bakken, treffers, toestand, merken, kaart_apart)
    t.o.append(
        f'<div class="lg rekvak" data-midden="1"><svg viewBox="0 0 {HAL_B} {HAL_H}" style="width:100%;min-width:{MIN_BREED}px;height:auto;display:block" '
        'role="img" aria-label="Plattegrond verspaning">'
    )
    t.vak(2, 2, HAL_B - 4, HAL_H - 4, "#e6e8eb", "#ddd", 2, 16)
    for gang in GANGEN:
        t.gang(*gang)
    _links_onder(t, breed)
    _magazijn(t)
    _heftruckpad(t)
    t.o.append(f'<g transform="translate({LINKS} 0)">')
    for zone in ZONES:
        t.zone(*zone)
    for i, naam in enumerate(["Habrama", "Kasto"]):
        t.machine_met_order(naam, 26 + i * 144, 46, 136, 130, "#e0559a", 32)
    _eisele(t)
    _frezen(t)
    _stellingen(t, bakken, treffers)
    # UR10 boven de SR38-2 en de 65-3, onder de SR38-1 en de 65-2
    _met_robots(t, ["Star SR38-2", "Star SR38-1"], 26, 180, "#2e9e4f", ["Star SR38-2"], ["Star SR38-1"],
                in_aanbouw=True)
    _met_robots(t, ["Sprint 65-3", "Sprint 65-2", "Sprint 65-1", "Sprint 50"], 242, 380, "#2f6db5",
                ["Sprint 65-3"], ["Sprint 65-2"])
    _vertanden(t)
    t.o.append("</g>")
    _medewerker(t)
    t.o.append("</svg></div>")
    return "".join(t.o)


def ruimte_css(sleutel):
    """CSS die vooraf de hoogte van de plattegrond vrijhoudt in st.container(key=sleutel).

    De tekening verschijnt een moment na de rest van de pagina; zonder vaste ruimte werd de
    pagina dan in stappen langer (op iPhone en iPad groeit het kader mee, het scherm knipperde).
    """
    return (
        f"<style>.st-key-{sleutel}{{container-type:inline-size}}"
        f".st-key-{sleutel}>div{{min-height:calc(max(100cqw,{MIN_BREED}px)*{HAL_H}/{HAL_B} + {ZOOMBALK_H}px)}}</style>"
    )
