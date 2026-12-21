"""
Productieorders (paginas/orders.py) in de nieuwe stijl (utils/kaart_stijl.py):
tellers bovenaan, de orders verdeeld over Leverdatum verstreken / Deze week / Later,
en per order een tegel met een voortgangsring.
"""

import pandas as pd

from utils import kaart_stijl as ks
from utils.status import IN_PRODUCTIE
from utils.tabel_stijl import PIL_STATUS

VERSTREKEN = "Leverdatum verstreken"
DEZE_WEEK = "Deze week"
LATER = "Later"
GROEPEN = [VERSTREKEN, DEZE_WEEK, LATER]
GROEP_KLEUR = {VERSTREKEN: ks.ROOD, DEZE_WEEK: ks.ORANJE, LATER: ks.GRIJS}
NIET_GEPLAND = "Niet in de planning"


def lever_groep(leverdatum, vandaag):
    """In welke groep een order valt: leverdatum vóór vandaag = verstreken; in dezelfde
    week als vandaag = deze week; anders (of geen datum) = later."""
    if leverdatum is None or pd.isna(leverdatum):
        return LATER
    datum = pd.Timestamp(leverdatum).normalize()
    vandaag = pd.Timestamp(vandaag).normalize()
    if datum < vandaag:
        return VERSTREKEN
    if datum.isocalendar()[:2] == vandaag.isocalendar()[:2]:
        return DEZE_WEEK
    return LATER


def tellingen(tabel, vandaag):
    """Getallen voor de tellers bovenaan (over alle orders, zonder filters)."""
    vandaag = pd.Timestamp(vandaag).normalize()
    return {
        "open": len(tabel),
        "verstreken": int((tabel["leverdatum"] < vandaag).sum()),
        "in_productie": int((tabel["planstatus"] == IN_PRODUCTIE).sum()),
        "niet_gepland": int((tabel["planstatus"] == "").sum()),
    }


def tellers_html(t):
    def teller(titel, waarde, kleur, sub):
        return (f"<div class='ks-teller' style='border-color:{kleur}'><div class='ks-sub'>{titel}</div>"
                f"<div class='ks-groot' style='color:{kleur}'>{waarde}</div><div class='ks-sub'>{sub}</div></div>")
    return ("<div class='ks-tegels'>"
            + teller("Open orders", t["open"], ks.INKT, "in de orderlijst")
            + teller("Leverdatum verstreken", t["verstreken"], ks.ROOD, "actie nodig")
            + teller("In productie", t["in_productie"], ks.GROEN, "nu op een machine")
            + teller(NIET_GEPLAND, t["niet_gepland"], "#455a64", "nog niet ingepland")
            + "</div>")


def ring(pct):
    """Voortgangsring (CSS, geen SVG: st.html laat losse SVG niet door)."""
    pct = max(0, min(100, round(pct)))
    return (f"<div style='flex:none;width:56px;height:56px;border-radius:50%;"
            f"background:conic-gradient({ks.ROOD} {pct * 3.6}deg,#eef0f3 0);display:flex;"
            "align-items:center;justify-content:center'><div style='width:42px;height:42px;"
            "border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;"
            f"font-size:{11 if pct == 100 else 13}px;font-weight:700;color:{ks.INKT}'>{pct}%</div></div>")


def order_tegel(rij, verstreken):
    status = rij["planstatus"] or NIET_GEPLAND
    achter, voor = PIL_STATUS.get(status, ("#eceff1", "#455a64"))
    tekst = status
    for teken in ["🟢 ", "🟠 ", "🟣 ", "✅ ", "🔴 ", "🔧 "]:
        tekst = tekst.replace(teken, "")
    datum = rij["leverdatum"]
    datum_tekst = datum.strftime("%d-%m-%Y") if not pd.isna(datum) else "onbekend"
    chips = ks.chip(f"Leverdatum {datum_tekst}", "rood" if verstreken else "")
    if rij["totaal"] > 0:
        chips += ks.chip(f"<b>{ks.getal(rij['gereed'], 0)}</b> van {ks.getal(rij['totaal'], 0)} gereed")
    chips += ks.chip(f"nog {ks.getal(rij['aantal'], 0)} te produceren")
    uitbesteed_tekst, te_laat = rij.get("uitbesteed") or ("", False)
    if uitbesteed_tekst:
        chips += ks.chip(f"Uitbesteed: {ks.e(uitbesteed_tekst)}", "rood" if te_laat else "")
    return (f"<div class='ks-tegel' style='display:flex;gap:14px;align-items:center;border-left:1px solid #e3e5e8'>"
            f"{ring(rij['voortgang'])}<div style='flex:1;min-width:0'><div class='ks-tegelkop'><div>"
            f"<div class='ks-art'>{ks.e(rij['artikelnummer'])}</div>"
            f"<div class='ks-sub'>{ks.e(rij['omschrijving'])} · order {ks.e(rij['ordernummer'])}</div></div>"
            f"<div class='ks-pillen'>{ks.pil(tekst, achter, voor)}</div></div>"
            f"<div class='ks-chips'>{chips}</div></div></div>")


def groep_kaart(groep, regels, week_nummer):
    """Kaart met alle orders van één groep (regels: DataFrame, al gesorteerd)."""
    kleur = GROEP_KLEUR[groep]
    titel = f"{DEZE_WEEK} (wk {week_nummer})" if groep == DEZE_WEEK else groep
    aantal = len(regels)
    sub = f"{aantal} order{'s' if aantal != 1 else ''}" + (" · eerst oppakken" if groep == VERSTREKEN else "")
    tegels = "".join(order_tegel(rij, groep == VERSTREKEN) for _, rij in regels.iterrows())
    return (f"<div class='ks-kaart' style='border-color:{kleur}'><div class='ks-kaartkop'>"
            f"<span class='ks-stip' style='background:{kleur}'></span><div><div class='ks-titel'>{ks.e(titel)}</div>"
            f"<div class='ks-sub'>{sub}</div></div></div>{tegels}</div>")
