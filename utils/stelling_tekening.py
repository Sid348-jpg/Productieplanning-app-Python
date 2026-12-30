"""
Tekent een stelling van bovenaf (voor de plattegrond, utils/plattegrond_tekening.py) en het vooraanzicht van een
materiaalstelling met de bundels erin: elke staaf als cirkel (kopse kant), zoals het er echt ligt.
Alles wat klikbaar is heeft data-kies="soort:waarde" (components/klikbare_tekening.py).
Zonder Streamlit, zodat het te testen is. Teksten uit de database gaan door escape().
"""

import math
from html import escape

from utils.plek_prio import ACHTERSTAND, achterstand_tekst, merk_tekst, stijl_van
from utils.stelling_indeling import (
    DRAGER_NAAM, LENGTE_STELLING_M, NIVEAUS, REKKEN, aantal_dragers, bundel_regels, getal, item_titel, kaart_naam,
    locatiecode,
    locaties_van,
    maat, soort_van,
)

STOCK = "#2f6db5"
KLEUR_SOORT = {"materiaal": STOCK, "bak": "#7d8792", "pallet": "#c89b5e"}  # van bovenaf: wat er ligt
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
.rekvak{overflow-x:auto}
.zoomknoppen{display:flex;justify-content:flex-end;gap:6px;height:40px;margin-bottom:6px}
.zoomknoppen button{width:40px;height:40px;border-radius:8px;border:1px solid #c9ced4;background:#fffe;
 font:700 22px/1 system-ui,sans-serif;color:#212121;cursor:pointer;box-shadow:0 1px 3px #0002;
 -webkit-tap-highlight-color:transparent;touch-action:manipulation;padding:0}
.zoomknoppen button:disabled{color:#bbb;cursor:default}
.zoomknoppen button:not(:disabled):hover{border-color:#D0323A;color:#D0323A}
.plek,.rek,.mach{cursor:pointer;-webkit-tap-highlight-color:transparent}
.plek:hover .rand,.rek:hover .rand,.mach:hover .rand{stroke:#D0323A;stroke-width:3}
.plek.zoek .rand,.rek.zoek .rand{stroke:#D0323A;stroke-width:4}
.plek:focus-visible,.rek:focus-visible,.mach:focus-visible{outline:3px solid #D0323A;outline-offset:2px}
.bakgroep{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.bak{cursor:pointer;-webkit-tap-highlight-color:transparent;border:2px dashed #9aa2ab;border-radius:10px;
 padding:8px 10px;background:#fff;min-height:96px}
.bak.vol{border:2px solid #7d8792;background:#eef0f3}
.bak:hover,.bak.zoek{border-color:#D0323A}
.bak.gekozen{border:3px solid #D0323A;box-shadow:0 0 0 3px #D0323A33}
.bak:focus-visible{outline:3px solid #D0323A;outline-offset:2px}
.bak-kop{display:flex;justify-content:space-between;font-weight:700;margin-bottom:4px}
.bak-kop span{font-weight:400;color:#666;font-size:13px}
.bak-item+.bak-item{border-top:1px solid #c9ced4;margin-top:6px;padding-top:6px}
.bak-art{font-weight:700;font-size:17px;word-break:break-all}
.bak-klein{font-size:13px;color:#555}
.bak-leeg{color:#9aa2ab}
"""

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


def stelling_van_boven(rek_id, x, y, w, h, bakken, treffers):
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
            vol = bool(bakken.get(code))
            rand = ROOD if code in treffers else "#9aa2ab"
            kleur = KLEUR_SOORT[soort_van(bakken[code][0])] if vol else "transparent"
            o.append(
                f'<rect x="{vx + 2:.1f}" y="{sy + 1:.1f}" width="{vb - 4:.1f}" height="{seg_h - 2:.1f}" rx="1.5" '
                f'fill="{kleur}" stroke="{rand}" stroke-width="{2 if code in treffers else 1}"'
                f'{"" if vol else " stroke-dasharray=\"3 2\""}/>'
            )
    o.append("</g>")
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
    return item_titel(bak)


def bakken_groot(codes, bakken, gekozen=None, treffers=(), duur_van=lambda item: "", merken=None,
                 achterstand=None):
    """
    De bakken of pallets van één groep groot (venster op het dashboard): per bak een kaart met artikel, omschrijving,
    PO-nummer, aantal en hoe lang hij er staat. Tik op een kaart -> 'loc:code'. Op de telefoon schuiven
    de kaarten onder elkaar (2 naast elkaar), zodat alles leesbaar blijft.
    """
    o = ['<div class="lg bakgroep">']
    for code in codes:
        items = bakken.get(code) or []
        klassen = "bak" + (" vol" if items else "") + (" gekozen" if code == gekozen else "") + (
            " zoek" if code in treffers else "")
        label = f"{code}: " + (" | ".join(item_titel(i) for i in items) if items else "leeg")
        rand, teken = "", ""
        if merk := (merken or {}).get(code):
            kleur, letter = stijl_van(merk)
            kort = merk if merk.startswith(ACHTERSTAND) else merk_tekst(merk).capitalize()  # "!2" past op de kaart
            label += f" ({merk_tekst(merk)})"
            rand = f' style="outline:4px solid {kleur};outline-offset:1px"'  # neemt geen ruimte in
            teken = (f'<b style="background:{kleur};color:{letter};border-radius:999px;padding:0 5px;'
                     f'font-size:13px;margin-left:auto;margin-right:3px;align-self:flex-start;white-space:nowrap">{escape(kort)}</b>')
        o.append(f'<div class="{klassen}"{rand} data-kies="loc:{escape(code)}" tabindex="0" role="button" '
                 f'aria-label="{escape(label)}">')
        o.append(f'<div class="bak-kop">{escape(kaart_naam(code))}{teken}<span>{escape(code)}</span></div>')
        for item in items:
            delen = [f"PO {item['po_nummer']}" if item.get("po_nummer") else "",
                     aantal_dragers(soort_van(item), item.get("aantal")) if soort_van(item) in DRAGER_NAAM else ""]
            o.append('<div class="bak-item">'
                     f'<div class="bak-art">{escape(str(item.get("artikelnummer") or item_titel(item)))}</div>')
            if item.get("omschrijving"):
                o.append(f'<div class="bak-klein">{escape(str(item["omschrijving"]))}</div>')
            o.append(f'<div>{escape(" · ".join(d for d in delen if d))}</div>')
            if beurt := achterstand_tekst(achterstand, code, item.get("po_nummer")):
                o.append(f'<div class="bak-klein" style="color:{ROOD};font-weight:700">{escape(beurt).replace('-', '&#8209;').replace(' · ', '<br>')}</div>')
            if duur := duur_van(item):
                o.append(f'<div class="bak-klein">staat er {escape(duur)}</div>')
            o.append("</div>")
        if not items:
            o.append('<div class="bak-leeg">leeg</div>')
        o.append("</div>")
    o.append("</div>")
    return "".join(o)


def drager(x, y, w, h, item):
    """
    Gevulde bak (grijze De Gier-bak op poten) of europallet met lading, met wit etiket:
    artikelnummer en het aantal bakken/pallets. Zelfde stijl als de logistiek-app (logistiek/tekening.py).
    """
    soort = soort_van(item)
    artikel = str(item.get("artikelnummer") or "")
    aantal = int(getal(item.get("aantal")))
    meer = DRAGER_NAAM[soort][1 if aantal != 1 else 0]
    o = [f'<g><title>{escape(item_titel(item))}</title>']
    lw = w - 8
    if soort == "bak":
        bh = h - 8
        o += [
            f'<rect x="{x + 4:.1f}" y="{y + bh - 2:.1f}" width="{max(w * 0.12, 2):.1f}" height="10" fill="#9aa2ab" stroke="#212121" stroke-width="1"/>',
            f'<rect x="{x + w - 4 - max(w * 0.12, 2):.1f}" y="{y + bh - 2:.1f}" width="{max(w * 0.12, 2):.1f}" height="10" fill="#9aa2ab" stroke="#212121" stroke-width="1"/>',
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{bh:.1f}" rx="3" fill="#c9ced4" stroke="#212121" stroke-width="1.3"/>',
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="5" rx="2" fill="#9aa2ab" stroke="#212121" stroke-width="1"/>',
        ]
        ly, lh = y + 8, bh - 12
    else:
        voet = y + h - 9
        o += [
            f'<rect x="{x + 2:.1f}" y="{y:.1f}" width="{w - 4:.1f}" height="{h - 9:.1f}" rx="2" fill="#d9b98a" stroke="#212121" stroke-width="1.3"/>',
            f'<rect x="{x:.1f}" y="{voet:.1f}" width="{w:.1f}" height="3" fill="#c89b5e" stroke="#212121" stroke-width="1"/>',
        ]
        for k in range(3):
            o.append(f'<rect x="{x + k * (w - 6) / 2:.1f}" y="{voet + 3:.1f}" width="6" height="6" fill="#a8783f" stroke="#212121" stroke-width="1"/>')
        ly, lh = y + 4, h - 17
    if lh > 8 and lw > 6:
        o.append(f'<rect x="{x + 4:.1f}" y="{ly:.1f}" width="{lw:.1f}" height="{lh:.1f}" rx="2" fill="#fff" stroke="#9aa2ab"/>')
        grootte = max(6.0, min(11.0, lh / 3.2))
        o.append(_tekst(x + w / 2, ly + lh / 2 - 1, artikel, grootte, True, max_breed=lw - 2))
        o.append(_tekst(x + w / 2, ly + lh / 2 + grootte, f"{aantal} {meer}", grootte * 0.85, kleur="#444", max_breed=lw - 2))
    o.append("</g>")
    return "".join(o)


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
                    if soort_van(bak) != "materiaal":
                        o.append(drager(sx + 4, yb + 6, sw - 8, bh - 10, bak))
                        if i:
                            o.append(f'<line x1="{sx:.1f}" y1="{yb + 4}" x2="{sx:.1f}" y2="{yb + bh - 4}" stroke="#ddd"/>')
                        continue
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
