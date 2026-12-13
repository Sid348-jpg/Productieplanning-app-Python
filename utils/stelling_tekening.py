"""
Tekent de verspaning van bovenaf (echte plattegrond, SVG) en het vooraanzicht van een
materiaalstelling met de bundels erin: elke staaf als cirkel (kopse kant), zoals het er echt ligt.
Alles wat klikbaar is heeft data-kies="soort:waarde" (components/klikbare_tekening.py).
Zonder Streamlit, zodat het te testen is. Teksten uit de database gaan door escape().
"""

import math
from html import escape

from utils.stelling_indeling import (
    LENGTE_STELLING_M, NIVEAUS, REKKEN, VERSPANING, bundel_kenmerk, bundel_regels, getal, locatiecode, locaties_van, maat,
)

STOCK = "#2f6db5"
MAX_CIRKELS = 40  # meer staven in één bundel worden niet allemaal getekend (het aantal staat eronder)
STAAL = (
    '<defs><radialGradient id="staal" cx="38%" cy="35%" r="70%">'
    '<stop offset="0" stop-color="#f4f6f8"/><stop offset=".55" stop-color="#b9c0c8"/>'
    '<stop offset="1" stop-color="#7d8792"/></radialGradient></defs>'
)
ROOD = "#D0323A"

CSS = """
*{box-sizing:border-box;min-width:0}
.lg{font:15px/1.4 'Segoe UI',Roboto,system-ui,sans-serif;color:#212121}
.rekvak{overflow-x:auto;-webkit-overflow-scrolling:touch}
.plek,.rek{cursor:pointer;-webkit-tap-highlight-color:transparent}
.plek:hover .rand,.rek:hover .rand{stroke:#D0323A;stroke-width:3}
.plek.zoek .rand,.rek.zoek .rand{stroke:#D0323A;stroke-width:4}
.plek:focus-visible,.rek:focus-visible{outline:3px solid #D0323A;outline-offset:2px}
"""

# Plattegrond van de hal (x, y, breedte, hoogte) in tekeneenheden; van links naar rechts zoals in de hal.
HAL_B, HAL_H = 1000, 560
VLAKKEN = {
    "zaag": (16, 16, 300, 170), "ee": (332, 16, 280, 358), "frees": (628, 16, 356, 358),
    "stel": (16, 202, 300, 172),
    "star": (16, 390, 200, 154), "sprint": (232, 390, 460, 154), "vt": (708, 390, 276, 154),
}


def telling(rek_ids, bakken):
    """'3 van 72 plekken bezet' voor een of meer stellingen."""
    codes = [c for r in rek_ids for c in locaties_van(r)]
    return f"{sum(1 for c in codes if c in bakken)} van {len(codes)} plekken bezet"


def _tekst(x, y, tekst, grootte=12, dik=False, kleur="#212121", anker="middle", max_breed=None):
    passend = ""
    if max_breed and len(tekst) * grootte * 0.58 > max_breed:
        passend = f' textLength="{max_breed:.0f}" lengthAdjust="spacingAndGlyphs"'
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-size="{grootte}"{" font-weight=\"700\"" if dik else ""} fill="{kleur}"'
        f' text-anchor="{anker}"{passend}>{escape(tekst)}</text>'
    )


def _machinegroep(groep):
    x, y, w, h = VLAKKEN[groep["vlak"]]
    machines = [(naam, code, False) for naam, code in groep["machines"]] + [
        (naam, "nog niet ingetekend", True) for naam in groep.get("nog_niet", [])
    ]
    o = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#ffffff66" stroke="{groep["kleur"]}" '
        f'stroke-width="2.5" stroke-dasharray="8 5"/>',
        _tekst(x + 12, y + 24, groep["naam"], 15, True, anker="start"),
    ]
    n, gat = len(machines), 8
    mw = (w - 20 - gat * (n - 1)) / n
    mh = min(h - 46, 110)
    my = y + 36 + (h - 46 - mh) / 2
    for i, (naam, code, nog_niet) in enumerate(machines):
        mx = x + 10 + i * (mw + gat)
        o.append(
            f'<rect x="{mx:.1f}" y="{my:.1f}" width="{mw:.1f}" height="{mh:.1f}" rx="8" fill="#fff" '
            f'stroke="{"#9aa2ab" if nog_niet else groep["kleur"]}" stroke-width="2"{" stroke-dasharray=\"5 4\"" if nog_niet else ""}/>'
            + _tekst(mx + mw / 2, my + mh / 2 - 2, naam, 12.5, True, "#666" if nog_niet else "#212121", max_breed=mw - 10)
            + _tekst(mx + mw / 2, my + mh / 2 + 14, code, 10.5, kleur="#666", max_breed=mw - 10)
        )
    return "".join(o)


def _stelling_van_boven(rek_id, x, y, w, h, bakken, treffers):
    """Eén stelling van bovenaf: de vakken naast elkaar, per vak de niveaus als streepjes."""
    codes = locaties_van(rek_id)
    bezet = sum(1 for c in codes if c in bakken)
    o = [
        f'<g class="rek{" zoek" if any(c in treffers for c in codes) else ""}" data-kies="rek:{rek_id}" tabindex="0" '
        f'role="button" aria-label="Stelling {rek_id}, {bezet} van {len(codes)} plekken bezet">'
        f'<title>Stelling {rek_id} ({LENGTE_STELLING_M} m): {bezet} van {len(codes)} bezet</title>'
        f'<rect class="rand" x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#fff" stroke="#9aa2ab" stroke-width="2"/>',
        _tekst(x + 8, y + 15, f"Stelling {rek_id} · {LENGTE_STELLING_M} m", 11.5, True, anker="start"),
        _tekst(x + w - 8, y + 15, f"{bezet}/{len(codes)}", 11, kleur="#666", anker="end"),
    ]
    vakken = REKKEN[rek_id]
    vb = (w - 16) / vakken
    seg_h = (h - 26) / NIVEAUS
    for vak in range(1, vakken + 1):
        vx = x + 8 + (vak - 1) * vb
        for niveau in range(1, NIVEAUS + 1):
            code = locatiecode(rek_id, vak, niveau)
            sy = y + 20 + (NIVEAUS - niveau) * seg_h
            vol = code in bakken
            rand = ROOD if code in treffers else "#9aa2ab"
            o.append(
                f'<rect x="{vx + 2:.1f}" y="{sy + 1:.1f}" width="{vb - 4:.1f}" height="{seg_h - 2:.1f}" rx="1.5" '
                f'fill="{STOCK if vol else "transparent"}" stroke="{rand}" stroke-width="{2 if code in treffers else 1}"'
                f'{"" if vol else " stroke-dasharray=\"3 2\""}/>'
            )
    o.append("</g>")
    return "".join(o)


def bovenaanzicht(bakken, treffers=()):
    """
    Plattegrond van de verspaning van bovenaf: machinegroepen (niet klikbaar) en de materiaalstellingen
    (klikbaar). Op een telefoon schuif je opzij; de verhoudingen blijven gelijk.
    bakken = woordenboek locatie -> bundel; treffers = locaties van de zoekopdracht (rood omrand).
    """
    treffers = set(treffers)
    o = [
        f'<div class="lg rekvak"><svg viewBox="0 0 {HAL_B} {HAL_H}" style="width:100%;min-width:760px;height:auto;display:block" '
        'role="img" aria-label="Plattegrond verspaning">',
        f'<rect x="2" y="2" width="{HAL_B - 4}" height="{HAL_H - 4}" rx="16" fill="#e6e8eb" stroke="#ddd" stroke-width="2"/>',
    ]
    o += [_machinegroep(g) for g in VERSPANING]
    x, y, w, h = VLAKKEN["stel"]
    o.append(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#ffffff66" stroke="{ROOD}" stroke-width="2.5" stroke-dasharray="8 5"/>'
        + _tekst(x + 12, y + 24, "Materiaalstellingen", 15, True, anker="start")
    )
    rekken = list(REKKEN)
    rh = (h - 46 - 8 * (len(rekken) - 1)) / len(rekken)
    for i, rek_id in enumerate(rekken):
        o.append(_stelling_van_boven(rek_id, x + 10, y + 36 + i * (rh + 8), w - 20, rh, bakken, treffers))
    o.append("</svg></div>")
    return "".join(o)


def _pakking(aantal, breed, hoog):
    """Kolommen en straal waarmee 'aantal' cirkels zo groot mogelijk in breed x hoog passen (gestapeld)."""
    beste = (1, 0.0)
    for kolommen in range(1, aantal + 1):
        rijen = math.ceil(aantal / kolommen)
        r = min(breed / (2 * kolommen + (1 if rijen > 1 else 0)), hoog / (2 + (rijen - 1) * math.sqrt(3)))
        if rijen > kolommen + 1:  # een bundel ligt plat: liever iets kleiner dan een hoog torentje
            r *= 0.75
        if r > beste[1]:
            beste = (kolommen, r)
    return beste


def _cirkels(aantal, x, y, breed, hoog):
    """Staven als cirkels (kopse kant), van onder naar boven gestapeld, elke rij midden in het vlak."""
    aantal = max(1, min(int(round(aantal)), MAX_CIRKELS))
    kolommen, r = _pakking(aantal, breed, hoog)
    r = min(r, 16)
    rijen = math.ceil(aantal / kolommen)
    links = x + breed / 2 - (kolommen - 1) * r - (r / 2 if rijen > 1 else 0)
    o = []
    for rij in range(rijen):
        in_rij = min(kolommen, aantal - rij * kolommen)
        eerste = (kolommen - in_rij) // 2  # een onvolle bovenste rij ligt in het midden
        cy = y + hoog - r - rij * r * math.sqrt(3)
        for k in range(eerste, eerste + in_rij):
            cx = links + k * 2 * r + (r if rij % 2 else 0)  # om en om een halve staaf opzij, zoals gestapeld
            o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 0.6:.1f}" fill="url(#staal)" stroke="#4a525b" stroke-width="0.9"/>')
    return "".join(o)


def _bundel_titel(bak):
    regel1, regel2 = bundel_regels(bak)
    return " · ".join(t for t in (regel1, regel2, bundel_kenmerk(bak)) if t)


def vooraanzicht(rek_id, bakken, treffers=()):
    """
    Vooraanzicht van één stelling: alle plekken als klikbare vakken, met de bundels erin.
    bakken = locatie -> lijst bundels. Elke staaf is een cirkel; onder elke bundel diameter en aantal x lengte.
    """
    treffers = set(treffers)
    vakken, breed, links, boven, onder, hoog = REKKEN[rek_id], 168, 48, 16, 26, 132
    y_eind = boven + NIVEAUS * hoog
    w, h = links + vakken * breed + 16, y_eind + onder
    o = [
        f'<div class="lg rekvak"><svg viewBox="0 0 {w} {h}" style="width:100%;min-width:{min(w, 90 + vakken * 100)}px;'
        f'max-width:{w}px;height:auto;display:block" role="img" aria-label="Vooraanzicht stelling {escape(rek_id)}">',
        STAAL,
        f'<rect x="0" y="{h - onder + 6}" width="{w}" height="{onder - 6}" fill="#e6e8eb"/>',
    ]
    for niveau in range(1, NIVEAUS + 1):
        yt = boven + (NIVEAUS - niveau) * hoog
        o.append(
            f'<text x="{links - 14}" y="{yt + hoog / 2}" text-anchor="end" font-size="15" font-weight="700" fill="#212121">{niveau}</text>'
            f'<rect x="{links}" y="{yt + hoog - 14}" width="{vakken * breed}" height="14" fill="{ROOD}" stroke="#212121"/>'
        )
    for v in range(vakken + 1):
        o.append(f'<rect x="{links + v * breed - 4}" y="{boven - 6}" width="8" height="{y_eind - boven + 8}" fill="#9aa2ab" stroke="#212121"/>')
    for vak in range(1, vakken + 1):
        o.append(f'<text x="{links + (vak - 0.5) * breed}" y="{h - 6}" text-anchor="middle" font-size="13" fill="#666">vak {vak:02d}</text>')
        for niveau in range(1, NIVEAUS + 1):
            code = locatiecode(rek_id, vak, niveau)
            yt = boven + (NIVEAUS - niveau) * hoog
            x, yb, bw, bh = links + (vak - 1) * breed + 8, yt + 4, breed - 16, hoog - 18
            bundels = bakken.get(code) or []
            label = f"Locatie {code}, " + (
                escape(" | ".join(_bundel_titel(b) for b in bundels)) if bundels else "leeg")
            o.append(
                f'<text x="{x + bw / 2}" y="{yt + hoog - 3.5}" text-anchor="middle" font-size="10.5" fill="#fff" font-weight="600">{code}</text>'
                f'<g class="plek{" zoek" if code in treffers else ""}" data-kies="loc:{code}" tabindex="0" role="button" '
                f'aria-label="{label}"><title>{label}</title>'
                f'<rect class="rand" x="{x}" y="{yb}" width="{bw}" height="{bh}" rx="4" fill="{"#fff" if bundels else "transparent"}" '
                f'stroke="#9aa2ab" stroke-width="1.5"{"" if bundels else " stroke-dasharray=\"4 3\""}/>'
            )
            if bundels:
                sw = bw / len(bundels)
                for i, bak in enumerate(bundels):
                    sx = x + i * sw
                    regel1, _ = bundel_regels(bak)
                    onder_tekst = " × ".join(t for t in (f"{getal(bak.get('aantal')):g}", maat(bak.get("lengte"))) if t)
                    o.append(
                        f'<g><title>{escape(_bundel_titel(bak))}</title>'
                        + _cirkels(getal(bak.get("aantal")), sx + 3, yb + 4, sw - 6, bh - 34)
                        + _tekst(sx + sw / 2, yb + bh - 17, regel1.split(" ")[0], 11, True, max_breed=sw - 6)
                        + _tekst(sx + sw / 2, yb + bh - 5, onder_tekst, 9.5, kleur="#444", max_breed=sw - 6)
                        + "</g>"
                    )
                    if i:
                        o.append(f'<line x1="{sx:.1f}" y1="{yb + 4}" x2="{sx:.1f}" y2="{yb + bh - 4}" stroke="#ddd"/>')
            else:
                o.append(f'<text x="{x + bw / 2}" y="{yb + bh / 2 + 4}" text-anchor="middle" font-size="12" fill="#666">leeg</text>')
            o.append("</g>")
    o.append("</svg></div>")
    return "".join(o)
