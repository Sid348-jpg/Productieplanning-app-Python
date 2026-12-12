"""
Tekent de verspaning van bovenaf en het vooraanzicht van een materiaalstelling als HTML,
in dezelfde stijl als de assemblage-plattegrond van de logistiek-app.
Alles wat klikbaar is heeft data-kies="soort:waarde" (components/klikbare_tekening.py).
Zonder Streamlit, zodat het te testen is. Teksten uit de database gaan door escape().
"""

from html import escape

from utils.stelling_indeling import NIVEAUS, REKKEN, VERSPANING, locatiecode, locaties_van

STOCK = "#2f6db5"

CSS = """
*{box-sizing:border-box;min-width:0}
.lg{font:15px/1.4 'Segoe UI',Roboto,system-ui,sans-serif;color:#212121}
.hal{background:#e6e8eb;border:2px solid #ddd;border-radius:16px;padding:12px;display:grid;gap:10px;
grid-template-columns:repeat(10,minmax(0,1fr));
grid-template-areas:"zaag zaag zaag ee ee ee frees frees frees frees" "stel stel stel ee ee ee frees frees frees frees"
"star star sprint sprint sprint sprint sprint vt vt vt"}
.zone{border:2px dashed #e8b400;border-radius:12px;padding:8px 10px 10px;display:flex;flex-direction:column;gap:8px;background:#ffffff66}
button{font:inherit;color:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}
.kop{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}
.kop b{font-size:1.05rem}.kop span{font-size:13px;color:#666}
.machines{display:grid;gap:6px}
.machine{background:#fff;border:2px solid #9aa2ab;border-radius:10px;padding:6px 8px;min-height:56px;
display:flex;flex-direction:column;justify-content:center}
.machine b{font-size:.95rem}.machine span{font-size:12px;color:#666}.machine.nognie{border-style:dashed;color:#666}
.tegel{display:block;text-align:left;width:100%;background:#fff;border:2px solid #ddd;border-radius:14px;padding:8px 10px}
.tegel:hover{border-color:#D0323A;box-shadow:0 3px 10px rgba(0,0,0,.15)}
.tegel.treffer{border-color:#D0323A;box-shadow:0 0 0 4px rgba(208,50,58,.25)}
.tnaam{font-weight:700}.tsub{font-size:.9rem;color:#666}
.vakken{display:grid;gap:4px;margin-top:8px}
.vak{display:flex;flex-direction:column;gap:2px;border-radius:4px;padding:2px;background:#eef0f2}
.vak.zoek{outline:3px solid #D0323A;outline-offset:1px}
.seg{height:9px;border-radius:2px;border:1px solid #9aa2ab}.seg.leeg{background:transparent;border-style:dashed}
button:focus-visible,.plek:focus-visible{outline:3px solid #D0323A;outline-offset:2px}
.rekvak{overflow-x:auto}
.plek{cursor:pointer}.plek:hover .rand{stroke:#D0323A;stroke-width:3}.plek.zoek .rand{stroke:#D0323A;stroke-width:4}
@media(max-width:900px){.hal{grid-template-columns:minmax(0,1fr);grid-template-areas:none}.hal>*{grid-area:auto!important}}
"""


def telling(rek_ids, bakken):
    """'3 van 40 plekken bezet' voor een of meer stellingen."""
    codes = [c for r in rek_ids for c in locaties_van(r)]
    return f"{sum(1 for c in codes if c in bakken)} van {len(codes)} plekken bezet"


def _tegel(rek_id, bakken, treffers):
    raak_tegel, cellen = False, []
    for vak in range(1, REKKEN[rek_id] + 1):
        codes = [locatiecode(rek_id, vak, n) for n in range(NIVEAUS, 0, -1)]
        raak = any(c in treffers for c in codes)
        raak_tegel = raak_tegel or raak
        segs = "".join(
            f'<div class="seg" style="background:{STOCK}"></div>' if c in bakken else '<div class="seg leeg"></div>'
            for c in codes
        )
        cellen.append(f'<div class="vak{" zoek" if raak else ""}" title="Vak {vak:02d}">{segs}</div>')
    return (
        f'<button class="tegel{" treffer" if raak_tegel else ""}" data-kies="rek:{rek_id}">'
        f'<div class="kop"><span class="tnaam">Stelling {rek_id}</span><span class="tsub">{REKKEN[rek_id]} vakken</span></div>'
        f'<div class="vakken" style="grid-template-columns:repeat({REKKEN[rek_id]},minmax(0,1fr))">{"".join(cellen)}</div>'
        "</button>"
    )


def _machinegroep(groep):
    machines = [
        f'<div class="machine"><b>{escape(naam)}</b><span>{escape(code)}</span></div>' for naam, code in groep["machines"]
    ] + [
        f'<div class="machine nognie"><b>{escape(naam)}</b><span>nog niet ingetekend</span></div>'
        for naam in groep.get("nog_niet", [])
    ]
    return (
        f'<div class="zone" style="grid-area:{groep["vlak"]};border-color:{groep["kleur"]}">'
        f'<div class="kop"><b>{escape(groep["naam"])}</b></div>'
        f'<div class="machines" style="grid-template-columns:repeat({len(machines)},minmax(0,1fr))">{"".join(machines)}</div></div>'
    )


def bovenaanzicht(bakken, treffers=()):
    """
    De verspaning van bovenaf: machinegroepen (niet klikbaar) en de materiaalstellingen (klikbaar).
    bakken = woordenboek locatie -> bak; treffers = locaties van de zoekopdracht (rood omrand).
    """
    treffers = set(treffers)
    groepen = "".join(_machinegroep(g) for g in VERSPANING)
    tegels = "".join(_tegel(r, bakken, treffers) for r in REKKEN)
    stelling = (
        '<div class="zone" style="grid-area:stel;border-color:#D0323A">'
        f'<div class="kop"><b>Materiaalstelling</b><span>{telling(list(REKKEN), bakken)}</span></div>{tegels}</div>'
    )
    return f'<div class="lg"><div class="hal">{groepen}{stelling}</div></div>'


def vooraanzicht(rek_id, bakken, treffers=()):
    """Vooraanzicht van één stelling met alle locaties als klikbare vakken (SVG)."""
    treffers = set(treffers)
    vakken, breed, links, boven, onder, hoog = REKKEN[rek_id], 116, 48, 16, 26, 80
    y_eind = boven + NIVEAUS * hoog
    w, h = links + vakken * breed + 16, y_eind + onder
    o = [
        f'<div class="lg rekvak"><svg viewBox="0 0 {w} {h}" style="width:100%;min-width:{min(w, 90 + vakken * 62)}px;'
        f'max-width:{w}px;height:auto;display:block" role="img" aria-label="Vooraanzicht stelling {escape(rek_id)}">',
        f'<rect x="0" y="{h - onder + 6}" width="{w}" height="{onder - 6}" fill="#e6e8eb"/>',
    ]
    for niveau in range(1, NIVEAUS + 1):
        yt = boven + (NIVEAUS - niveau) * hoog
        o.append(
            f'<text x="{links - 14}" y="{yt + hoog / 2}" text-anchor="end" font-size="15" font-weight="700" fill="#212121">{niveau}</text>'
            f'<rect x="{links}" y="{yt + hoog - 14}" width="{vakken * breed}" height="14" fill="#D0323A" stroke="#212121"/>'
        )
    for v in range(vakken + 1):
        o.append(f'<rect x="{links + v * breed - 4}" y="{boven - 6}" width="8" height="{y_eind - boven + 8}" fill="#9aa2ab" stroke="#212121"/>')
    for vak in range(1, vakken + 1):
        o.append(f'<text x="{links + (vak - 0.5) * breed}" y="{h - 6}" text-anchor="middle" font-size="13" fill="#666">vak {vak:02d}</text>')
        for niveau in range(1, NIVEAUS + 1):
            code = locatiecode(rek_id, vak, niveau)
            yt = boven + (NIVEAUS - niveau) * hoog
            x, yb, bw, bh = links + (vak - 1) * breed + 8, yt + 6, breed - 16, hoog - 20
            bak = bakken.get(code)
            label = f"Locatie {code}, " + (escape(str(bak["artikelnummer"])) if bak else "leeg")
            o.append(
                f'<text x="{x + bw / 2}" y="{yt + hoog - 3.5}" text-anchor="middle" font-size="10.5" fill="#fff" font-weight="600">{code}</text>'
                f'<g class="plek{" zoek" if code in treffers else ""}" data-kies="loc:{code}" tabindex="0" role="button" '
                f'aria-label="{label}"><title>{label}</title>'
            )
            if bak:
                nummer = escape(str(bak["artikelnummer"]))
                o.append(
                    f'<path class="rand" d="M{x} {yb + 6}h{bw}l-5 {bh - 6}h-{bw - 10}z" fill="{STOCK}" stroke="#212121" stroke-width="1.5"/>'
                    f'<rect x="{x + 6}" y="{yb + 22}" width="{bw - 12}" height="22" rx="3" fill="#fff"/>'
                    f'<text x="{x + bw / 2}" y="{yb + 37}" text-anchor="middle" font-size="11" font-weight="700" fill="#212121" '
                    f'textLength="{min(bw - 16, 8 * len(str(bak["artikelnummer"])))}" lengthAdjust="spacingAndGlyphs">{nummer}</text>'
                )
            else:
                o.append(
                    f'<rect class="rand" x="{x}" y="{yb + 4}" width="{bw}" height="{bh - 4}" rx="3" fill="transparent" '
                    f'stroke="#9aa2ab" stroke-width="1.5" stroke-dasharray="4 3"/>'
                    f'<text x="{x + bw / 2}" y="{yb + bh / 2 + 6}" text-anchor="middle" font-size="12" fill="#666">leeg</text>'
                )
            o.append("</g>")
    o.append("</svg></div>")
    return "".join(o)
