import base64
import datetime as dt
import html
import math

import streamlit as st

from data.afkeur_oorzaken import AFKEUR_OORZAKEN
from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    groep_van,
    volgorde_van,
)
from utils.pce import (
    AMS,
    VOORLOOP_DAGEN,
    bereken_pce,
    kleur_pce,
    streamlit_kleur_pce,
    toon_dagen,
    toon_pce,
    toon_tijd,
)
from components.overgeslagen_lijst import toon_overgeslagen_tab
from utils.pce_route import ROUTES, route_van, stap_van
from utils import kaart_stijl as ks
from utils import plek_orders, stelling_opslag
from utils.vrije_dagen import laad_vrije_dagen
from utils.menu import pagina_kop

PERIODES = {
    "maand": ("Laatste maand", 30),
    "3maanden": ("Laatste 3 maanden", 92),
    "12maanden": ("Laatste 12 maanden", 365),
    "alles": ("Alles", None),
}
# Extra marge bij het ophalen, zodat bewerkingen die eerder begonnen zijn ook compleet zijn
BUFFER_DAGEN = 90
PAGINA = 25

SORTERINGEN = {
    "pce-laag": "Slechtste PCE eerst",
    "pce-hoog": "Beste PCE eerst",
    "wacht-hoog": "Langste wachttijd eerst",
    "order": "Ordernummer",
}


def toon_periode(o):
    """Van de eerste start tot de laatste stop van een bewerkingsstap, bijv. 16-11 06:15 – 17-11 14:30."""
    return f"{o['eerste_start']:%d-%m %H:%M} – {o['laatste_stop']:%d-%m %H:%M}"


def toon_datum(d):
    """datetime -> '19-06-2026', anders '-'."""
    return f"{d:%d-%m-%Y}" if d else "-"


def route_tekst(po):
    """Route uit 'PCE per route' (Dashboard) waarin de order past, bijv. 'Route 1 · Draaien + vertanden'."""
    nr = route_van({stap_van(o["plaats"]) for o in po["ops"]} - {None})
    if nr is None:
        return "Geen route"
    route = next(r for r in ROUTES if r["nr"] == nr)
    return f"Route {route['nr']} · {route['naam']}"


def met_inkoop(po):
    """True als de voorbereiding van deze order uit de echte inkoopdatums komt."""
    return po.get("voorbereiding_bron") == "Inkoop" and bool(po.get("inkoop"))


def inkoop_regel(po):
    """Eén regel tekst met de inkoopdatums en de leverancier."""
    ink = po["inkoop"]
    ontvangen = toon_datum(ink.get("ontvangen")) if ink.get("ontvangen") else "nog niet alles binnen"
    tekst = (
        f"Inkoop besteld {toon_datum(ink.get('inkoop_besteld'))} · "
        f"verwacht {toon_datum(ink.get('verwacht'))} · "
        f"ontvangen {ontvangen} · "
        f"materiaal klaar {toon_datum(ink.get('materiaal_klaar'))}"
    )
    if ink.get("leverancier"):
        tekst += f" · leverancier {html.escape(ink['leverancier'])}"
    return tekst


def order_kaart_html(po):
    """Volledige tijdlijn van één productieorder (alle bewerkingen)."""

    def breedte(minuten):
        return (minuten / po["doorlooptijd"] * 100) if po["doorlooptijd"] > 0 else 0

    voorbereiding = toon_dagen(po["vooraf1"])
    aanmaken = toon_dagen(po["vooraf1"])
    materiaal = toon_dagen(po["vooraf2"])
    inkoop = met_inkoop(po)
    materiaal_naam = "Wachten op materiaal" if inkoop else "Wachten op materiaal (standaard)"

    # Tijdlijnbalk
    balk = (
        f"<div title='Invoer order: {aanmaken}' "
        f"style='width:{breedte(po['vooraf1']):.2f}%; background:#cfd3d8'></div>"
        f"<div title='{materiaal_naam}: {materiaal}' "
        f"style='width:{breedte(po['vooraf2']):.2f}%; background:#f5b56b'></div>"
    )
    for o in po["ops"]:
        aandeel = min(1, o["bewerking"] / o["op_machine"]) if o["op_machine"] > 0 else 0
        if o["wacht"] > 0:
            balk += (
                f"<div title='Wachttijd voor {html.escape(o['plaats'])}: {toon_dagen(o['wacht'])}' "
                f"style='width:{breedte(o['wacht']):.2f}%; background:#ef8a17'></div>"
            )
        balk += (
            f"<div title='{html.escape(o['plaats'])} op machine: {toon_tijd(o['op_machine'])}' "
            f"style='width:{breedte(o['op_machine']):.2f}%; background:#bcd5f5; position:relative'>"
            f"<div style='position:absolute; left:0; top:0; bottom:0; width:{aandeel * 100:.1f}%; "
            f"background:#1e6fd9'></div></div>"
        )

    def chip(kleur, tekst):
        return (
            f"<span style='display:inline-flex; align-items:center; gap:6px; margin-right:14px'>"
            f"<i style='width:12px; height:12px; border-radius:3px; background:{kleur}; display:inline-block'></i>"
            f"{tekst}</span>"
        )

    legenda = (
        chip("#cfd3d8", f"Invoer order: {aanmaken}")
        + chip("#f5b56b", f"{materiaal_naam} (wachttijd): {materiaal}")
        + chip("#ef8a17", "Wachttijd")
        + chip("#bcd5f5", "Op de machine")
        + chip("#1e6fd9", "Bewerkingstijd")
    )

    # Periodes van de voorbereiding (alleen bekend bij echte inkoopdatums)
    if inkoop:
        ink = po["inkoop"]
        start = po.get("invoerdatum")
        periode_aanmaken = (
            f"{start:%d-%m} – {ink['inkoop_besteld']:%d-%m}" if start else "-"
        )
        periode_materiaal = f"{ink['inkoop_besteld']:%d-%m} – {ink['materiaal_klaar']:%d-%m}"
    else:
        periode_aanmaken = "-"
        periode_materiaal = "-"

    # Stappentabel
    stappen = (
        "<tr><td>Invoer order</td>"
        f"<td style='white-space:nowrap'>{periode_aanmaken}</td>"
        f"<td class='r'>{aanmaken}</td><td class='r'>-</td><td class='r'>-</td><td class='r'>-</td></tr>"
        f"<tr><td>{materiaal_naam}</td>"
        f"<td style='white-space:nowrap'>{periode_materiaal}</td>"
        f"<td class='r' style='color:#a35a00; font-weight:600'>{materiaal}</td><td class='r'>-</td><td class='r'>-</td><td class='r'>-</td></tr>"
    )
    for i, o in enumerate(po["ops"]):
        door = o["wacht"] + o["op_machine"]
        pce_stap = o["bewerking"] / door * 100 if door > 0 else None
        wacht_stijl = "color:#a35a00; font-weight:600" if o["wacht"] > 0 else ""
        stappen += (
            f"<tr><td>{i + 1}. {html.escape(o['plaats'])}</td>"
            f"<td style='white-space:nowrap'>{toon_periode(o)}</td>"
            f"<td class='r' style='{wacht_stijl}'>{toon_dagen(o['wacht'])}</td>"
            f"<td class='r'>{toon_tijd(o['op_machine'])}</td>"
            f"<td class='r'>{toon_tijd(o['bewerking'])}</td>"
            f"<td class='r'>{toon_pce(pce_stap)}</td></tr>"
        )
    stappen += (
        "<tr style='font-weight:600'><td>Totaal</td><td></td>"
        f"<td class='r'>{toon_dagen(po['wacht'] + po['vooraf2'])} + {voorbereiding} voorb.</td>"
        f"<td class='r'>{toon_tijd(po['op_machine'])}</td>"
        f"<td class='r'>{toon_tijd(po['bewerking'])}</td>"
        f"<td class='r' style='color:{kleur_pce(po['pce'])}'>{toon_pce(po['pce'])}</td></tr>"
    )

    route = " → ".join(html.escape(o["plaats"]) for o in po["ops"])

    return f"""
    <style>
    .kaart {{ border:1px solid #ddd; border-radius:12px; padding:14px; background:#fff; max-width:820px; }}
    .kaart table {{ width:100%; border-collapse:collapse; font-size:13px; }}
    .kaart td, .kaart th {{ padding:6px 4px; border-bottom:1px solid #eee; text-align:left; }}
    .kaart th {{ color:#666; font-size:11px; font-weight:400; }}
    .kaart .r {{ text-align:right; }}
    </style>
    <div class='kaart'>
      <div style='display:flex; justify-content:space-between; gap:8px; margin-bottom:12px'>
        <div>
          <div style='font-size:12px; color:#666'>Productieorder {html.escape(po['nr'])}</div>
          <div style='font-size:15px; font-weight:600'>{html.escape(po['artikel'])}</div>
          <div style='font-size:12px; color:#666'>{route}</div>
          <div style='font-size:12px; color:#666'>{html.escape(route_tekst(po))}</div>
        </div>
        <div style='text-align:right'>
          <div style='font-size:22px; font-weight:600; color:{kleur_pce(po['pce'])}'>{toon_pce(po['pce'])}</div>
          <div style='font-size:12px; color:#666'>PCE hele order</div>
        </div>
      </div>
      <div style='display:flex; height:34px; border-radius:6px; overflow:hidden; border:1px solid #ddd; margin-bottom:10px'>
        {balk}
      </div>
      <div style='font-size:12px; color:#555; margin-bottom:12px'>{legenda}</div>
      <table>
        <tr><th>Stap</th><th>Periode</th><th class='r'>Wachttijd / duur</th><th class='r'>Op machine</th>
            <th class='r'>Bewerkingstijd</th><th class='r'>PCE stap</th></tr>
        {stappen}
      </table>
    </div>
    """


def week_grafiek_html(weken, selectie_naam):
    """Staven met de PCE per week, als plaatje (st.html laat losse SVG niet door)."""
    hoogste = max([0] + [w["pce"] or 0 for w in weken])
    schaal_max = max(50, math.ceil(hoogste / 10) * 10)
    staven = ""
    for i, w in enumerate(weken):
        hoogte = 0 if w["pce"] is None else min(60, w["pce"] / schaal_max * 60)
        kleur = "#1e6fd9" if i == len(weken) - 1 else "#bcd5f5"
        staven += (
            f"<rect x='{i * 28 + 4}' y='{70 - hoogte:.1f}' width='20' height='{hoogte:.1f}' "
            f"rx='2' fill='{kleur}'/>"
        )
        if w["pce"] is not None:
            staven += (
                f"<text x='{i * 28 + 14}' y='{67 - hoogte:.1f}' font-size='8' text-anchor='middle' "
                f"fill='#444'>{w['pce']:.0f}%</text>"
            )
        if i % 3 == 0 or i == len(weken) - 1:
            staven += (
                f"<text x='{i * 28 + 14}' y='84' font-size='9' text-anchor='middle' "
                f"fill='#888'>w{w['week']}</text>"
            )
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 340 92' width='340' height='92' "
        "font-family='Segoe UI, Roboto, Arial, sans-serif'>"
        "<line x1='0' y1='70' x2='340' y2='70' stroke='#999' stroke-width='0.5' />"
        f"{staven}</svg>"
    )
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        "<div class='ks-kaart'>"
        f"<div class='ks-titel'>PCE per week</div><div class='ks-sub' style='margin-bottom:6px'>"
        f"Laatste 12 weken, {html.escape(selectie_naam)}</div>"
        f"<img src='data:image/svg+xml;base64,{data}' alt='PCE per week' "
        "style='width:100%; aspect-ratio:340/92; display:block'></div>"
    )


def tegel(titel, waarde, kleur=ks.INKT):
    """Teller in de nieuwe stijl (wit, rand in de kleur van het getal)."""
    return (
        f"<div class='ks-teller' style='border-color:{kleur}'>"
        f"<div class='ks-sub'>{html.escape(titel)}</div>"
        f"<div class='ks-groot' style='color:{kleur}'>{waarde}</div></div>"
    )


def groep_tegel(naam, pce, wacht_tekst, aantal):
    """Tegel per machinegroep: PCE groot, daaronder gemiddelde wachttijd en aantal orders."""
    return (
        f"<div class='ks-teller' style='border-color:{kleur_pce(pce)}'>"
        f"<div class='ks-titel' style='font-size:15px'>{html.escape(naam)}</div>"
        f"<div style='font-size:20px; font-weight:800; color:{kleur_pce(pce)}'>PCE {toon_pce(pce)}</div>"
        f"<div style='font-size:13px; color:#a35a00'>Gem. wachttijd {wacht_tekst}</div>"
        f"<div style='font-size:11px; color:#888'>{aantal} orders</div></div>"
    )


# =====================================================================
# PCE
# =====================================================================
@st.fragment
def toon_parkeertijd(periode_start):
    """Hoe lang orders op de digitale parkeerplaatsen staan (per plek). Alleen ophalen als iemand het
    aanzet, zodat de pagina niet trager wordt. Telt nog niet mee in de PCE."""
    if not st.toggle("Tijd op parkeerplaatsen", key="pce_parkeren"):
        return
    rijen = stelling_opslag.historie()
    if rijen is None:
        st.warning("De historie van de plekken kon niet worden gelezen.")
        return
    grens = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=stelling_opslag.HISTORIE_DAGEN)
    if periode_start:
        grens = max(grens, periode_start.replace(tzinfo=AMS))
    regels = plek_orders.parkeertijd_per_plek(rijen, laad_vrije_dagen(), vanaf=grens)
    st.caption(
        "Orders met een PO-nummer die op een plek van de plattegrond zijn gezet, binnen de gekozen periode "
        f"(max. de laatste {stelling_opslag.HISTORIE_DAGEN} dagen). Tijd binnen het rooster, van plaatsen tot "
        "weghalen of starten op een machine; staat de order er nog, dan tot nu. Telt nog niet mee in de PCE."
    )
    if not regels:
        st.write("Nog geen orders op de parkeerplaatsen gezet in deze periode.")
        return
    st.dataframe(
        [{"Plek": r["Plek"], "Plaatsingen": r["Plaatsingen"], "Staat er nu": r["Staat er nu"],
          "Gem. tijd": toon_dagen(r["gem"]), "Langste": toon_dagen(r["max"])} for r in regels],
        hide_index=True,
    )


def toon_pce_tab():
    st.caption(
        "PCE = bewerkingstijd gedeeld door doorlooptijd, maal 100%. "
        "Bewerkingstijd = insteltijd + cyclustijd × alle onderdelen (goed plus afkeur). "
        "Doorlooptijd = voorbereiding + wachttijden + tijd op de machine. "
        "Voorbereiding = invoer order (startdatum tot inkoop besteld). Wachten op materiaal "
        "(inkoop besteld tot materiaal klaar = datum verwacht, of datum ontvangen als die later "
        "is) telt als wachttijd. Zonder inkoopregel: standaard max. "
        f"{math.ceil(VOORLOOP_DAGEN)} werkdagen na de startdatum (1 dag invoer order, de rest "
        "wachten op materiaal). Bij Frezen geen voorbereiding en geen wachten op materiaal. "
        "Daarna wachttijd = materiaal klaar (of einde voorbereiding) tot start 1e bewerking, en "
        "steeds stop vorige bewerking tot start volgende. Wachttijd in werkdagen (1 dag = 14,75 uur "
        "binnen het rooster). Met een filter op machinegroep of bewerkingsplaats: alleen de gekozen "
        "stappen (wachttijd vóór die stap + tijd op die machine). Wassen: bewerkingstijd = tijd op de "
        "wasmachine (starten tot stoppen), zonder gereedmelding. Samen gewassen orders delen de "
        "bewerkingstijd; de doorlooptijd telt voor elke order de volle tijd."
    )

    # ---------- Filters ----------
    # Groep F (Overige) erbij voor het wassen (telt mee met alleen starten en stoppen)
    groep_letters = sorted({l for l in AFKEUR_OORZAKEN if l in GROEP_NAMEN} | {"F"})
    periode_kolom, groep_kolom, machine_kolom = st.container(key="ks_kaart_pce_filters").columns(3)
    with periode_kolom:
        periode = st.selectbox(
            "Periode",
            list(PERIODES.keys()),
            index=1,
            format_func=lambda p: PERIODES[p][0],
            key="pce_periode",
        )
    with groep_kolom:
        groep = st.selectbox(
            "Machinegroep",
            ["alle"] + [GROEP_NAMEN[l] for l in groep_letters],
            format_func=lambda g: "Alle groepen" if g == "alle" else g,
            key="pce_groep",
        )
    machine_lijst = sorted(
        [
            b
            for b in BEWERKINGSPLAATSEN
            if b["groep"] in groep_letters
            and (groep == "alle" or GROEP_NAMEN[b["groep"]] == groep)
        ],
        key=lambda b: volgorde_van(b["plaats"]),
    )
    omschrijving_per = {b["plaats"]: b["omschrijving"] for b in machine_lijst}
    with machine_kolom:
        machine = st.selectbox(
            "Bewerkingsplaats",
            ["alle"] + [b["plaats"] for b in machine_lijst],
            format_func=lambda p: "Alle machines"
            if p == "alle"
            else f"{p} - {omschrijving_per.get(p, '')}",
            key="pce_machine",
        )

    # ---------- Gegevens ----------
    nu = dt.datetime.now(AMS).replace(tzinfo=None)
    dagen = PERIODES[periode][1]
    periode_start = nu - dt.timedelta(days=dagen) if dagen else None
    vanaf = None
    if dagen:
        vanaf = (
            dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dagen + BUFFER_DAGEN)
        ).isoformat()

    try:
        with st.spinner("PCE berekenen..."):
            per_order = bereken_pce(vanaf)
    except Exception as fout:
        st.error(f"Laden mislukt: {fout}")
        return

    # Alleen orders in de gekozen periode
    in_periode = [
        po
        for po in per_order.values()
        if not (periode_start and po["laatste_stop"] < periode_start)
    ]

    gefilterd = groep != "alle" or machine != "alle"

    def past_bij(plaats):
        groep_ok = groep == "alle" or GROEP_NAMEN.get(groep_van(plaats)) == groep
        machine_ok = machine == "alle" or plaats == machine
        return groep_ok and machine_ok

    # ---------- Regels: zonder filter de hele order, met filter alleen de gekozen stappen ----------
    rijen = []
    for po in in_periode:
        sel = [o for o in po["ops"] if past_bij(o["plaats"])] if gefilterd else po["ops"]
        if not sel:
            continue
        bewerking = sum(o["bewerking"] for o in sel)
        op_machine = sum(o["op_machine"] for o in sel)
        # wachttijd: wachten op materiaal (alleen zonder filter) + wachttijden van de stappen
        wacht = sum(o["wacht"] for o in sel) + (0 if gefilterd else po["vooraf2"])
        # in de doorlooptijd telt de voorbereiding (invoer order) wel mee (alleen zonder filter)
        voorbereiding = 0 if gefilterd else po["vooraf1"]
        door = wacht + op_machine + voorbereiding
        rijen.append(
            {
                "po": po,
                "sel": sel,
                "bewerking": bewerking,
                "op_machine": op_machine,
                "wacht": wacht,
                "door": door,
                "pce": bewerking / door * 100 if door > 0 else None,
            }
        )

    if not rijen:
        st.info(
            "Geen orders gevonden in deze selectie met een afgeronde start en stop en de "
            "ingevulde insteltijd en cyclustijd. Die vul je in bij het gereedmelden "
            "(wassen: alleen starten en stoppen)."
        )
        toon_parkeertijd(periode_start)
        return

    # ---------- Samenvatting ----------
    tot_bew = sum(r["bewerking"] for r in rijen)
    tot_door = sum(r["door"] for r in rijen)
    selectie_pce = tot_bew / tot_door * 100 if tot_door > 0 else None
    gem_wacht = sum(r["wacht"] for r in rijen) / len(rijen)
    if machine != "alle":
        selectie_naam = machine
    elif groep != "alle":
        selectie_naam = groep
    else:
        selectie_naam = "totaal"

    st.html(
        "<div class='ks-tegels drie'>"
        + tegel(f"PCE {selectie_naam}", toon_pce(selectie_pce), kleur_pce(selectie_pce))
        + tegel("Orders", str(len(rijen)))
        + tegel("Gem. wachttijd", toon_dagen(gem_wacht), "#a35a00")
        + "</div>"
    )

    # ---------- Per machinegroep (altijd alle groepen, binnen de gekozen periode) ----------
    groep_tegels = ""
    for letter in groep_letters:
        bew = wacht = op = 0.0
        aantal = 0
        for po in in_periode:
            sel = [o for o in po["ops"] if groep_van(o["plaats"]) == letter]
            if not sel:
                continue
            aantal += 1
            bew += sum(o["bewerking"] for o in sel)
            wacht += sum(o["wacht"] for o in sel)
            op += sum(o["op_machine"] for o in sel)
        door = wacht + op
        pce_groep = bew / door * 100 if door > 0 else None
        wacht_tekst = toon_dagen(wacht / aantal) if aantal else "-"
        groep_tegels += groep_tegel(GROEP_NAMEN[letter], pce_groep, wacht_tekst, aantal)

    st.html(
        "<div class='ks-kaart'><div class='ks-titel'>Per machinegroep</div>"
        "<div class='ks-sub' style='margin-bottom:8px'>PCE en gemiddelde wachttijd vóór en tijdens "
        "de bewerkingen in die groep</div>"
        "<div class='ks-raster smal' style='grid-template-columns:repeat(auto-fill,minmax(150px,1fr))'>"
        + groep_tegels + "</div></div>"
    )

    # ---------- Hoeveel orders hebben een startdatum en echte inkoopdatums ----------
    met_start = sum(1 for r in rijen if r["po"].get("met_invoerdatum"))
    aantal_inkoop = sum(1 for r in rijen if met_inkoop(r["po"]))
    if met_start < len(rijen):
        tekst_start = (
            f"Startdatum gevonden voor {met_start} van {len(rijen)} orders "
            "(bij de andere is wachttijd 1 onbekend). "
        )
    else:
        tekst_start = f"Startdatum gevonden voor alle {len(rijen)} orders. "
    st.caption(
        tekst_start
        + f"Echte inkoopdatums gebruikt bij {aantal_inkoop} van {len(rijen)} orders; "
        "bij de andere de standaard voorbereiding (of geen bij Frezen)."
    )

    # ---------- Trend: PCE per week (laatste 12 weken) ----------
    weken = []
    for i in range(11, -1, -1):
        jaar, week, _ = (nu - dt.timedelta(days=7 * i)).isocalendar()
        weken.append({"sleutel": (jaar, week), "week": week, "bew": 0.0, "door": 0.0, "pce": None})
    per_sleutel = {w["sleutel"]: w for w in weken}
    for r in rijen:
        jaar, week, _ = r["po"]["laatste_stop"].isocalendar()
        w = per_sleutel.get((jaar, week))
        if w:
            w["bew"] += r["bewerking"]
            w["door"] += r["door"]
    for w in weken:
        w["pce"] = w["bew"] / w["door"] * 100 if w["door"] > 0 else None
    st.html(week_grafiek_html(weken, selectie_naam))

    toon_parkeertijd(periode_start)

    # ---------- Sorteren ----------
    lijst = st.container(key="ks_kaart_pce_orders")
    sortering = lijst.selectbox(
        "Sorteren",
        list(SORTERINGEN.keys()),
        format_func=lambda s: SORTERINGEN[s],
        key="pce_sortering",
    )
    if sortering == "wacht-hoog":
        rijen.sort(key=lambda r: -r["wacht"])
    elif sortering == "order":
        rijen.sort(key=lambda r: r["po"]["nr"])
    elif sortering == "pce-laag":
        rijen.sort(key=lambda r: r["pce"] if r["pce"] is not None else float("inf"))
    else:
        rijen.sort(key=lambda r: -(r["pce"] if r["pce"] is not None else float("-inf")))

    # Bij een ander filter of andere sortering: terug naar het begin van de lijst
    kenmerk = (periode, groep, machine, sortering)
    if st.session_state.get("pce_kenmerk") != kenmerk:
        st.session_state.pce_kenmerk = kenmerk
        st.session_state.pce_zichtbaar = PAGINA
    zichtbaar = st.session_state.get("pce_zichtbaar", PAGINA)

    lijst.caption("Tik op een order voor de stappen")

    for r in rijen[:zichtbaar]:
        po = r["po"]
        kleur = streamlit_kleur_pce(r["pce"])
        kop = (
            f"**{po['nr']}** · wachttijd {toon_dagen(r['wacht'])} · "
            f"bewerkingstijd {toon_tijd(r['bewerking'])} · "
            f"PCE :{kleur}[**{toon_pce(r['pce'])}**]"
        )
        with lijst.expander(kop):
            regels = [
                f"<div style='color:#555'>{html.escape(po['artikel'])} · "
                + " → ".join(html.escape(o["plaats"]) for o in po["ops"])
                + "</div>",
                f"<div>{html.escape(route_tekst(po))}</div>",
            ]

            # Startdatum met bron
            if po.get("invoerdatum"):
                bron = po.get("startbron") or ""
                regels.append(
                    f"<div>Startdatum: {po['invoerdatum']:%d-%m-%Y}"
                    + (f" ({html.escape(bron)})" if bron else "")
                    + "</div>"
                )
            else:
                regels.append(
                    "<div style='color:#a35a00'>Startdatum onbekend: "
                    "standaard voorbereiding gebruikt, wachttijd 1 onbekend</div>"
                )

            # Voorbereiding: uit inkoop, standaard of geen
            if met_inkoop(po):
                if not gefilterd:
                    regels.append(
                        f"<div>Voorbereiding (uit inkoop): invoer order {toon_dagen(po['vooraf1'])} "
                        "(telt mee in de doorlooptijd, niet in de wachttijd)</div>"
                    )
                    regels.append(
                        f"<div>Wachten op materiaal (uit inkoop): {toon_dagen(po['vooraf2'])} "
                        "(telt als wachttijd)</div>"
                    )
                regels.append(f"<div style='color:#555'>{inkoop_regel(po)}</div>")
            elif not gefilterd:
                if po.get("voorbereiding_bron") == "Geen (op voorraad)":
                    regels.append("<div>Voorbereiding: geen (materiaal op voorraad)</div>")
                else:
                    regels.append(
                        f"<div>Voorbereiding (standaard, geen inkoopregel): invoer order "
                        f"{toon_dagen(po['vooraf1'])} (telt mee in de doorlooptijd, niet in de "
                        "wachttijd)</div>"
                    )
                    regels.append(
                        f"<div>Wachten op materiaal (standaard): {toon_dagen(po['vooraf2'])} "
                        "(telt als wachttijd)</div>"
                    )

            for i, o in enumerate(r["sel"]):
                door = o["wacht"] + o["op_machine"]
                pce_stap = o["bewerking"] / door * 100 if door > 0 else None
                regels.append(
                    f"<div><b>{html.escape(o['plaats'])}</b> ({toon_periode(o)}): "
                    f"wachttijd {toon_dagen(o['wacht'])} ({toon_tijd(o['wacht'])}) · "
                    f"op machine {toon_tijd(o['op_machine'])} · "
                    f"bewerkingstijd {toon_tijd(o['bewerking'])} · PCE stap {toon_pce(pce_stap)}</div>"
                )
            st.html(
                "<div style='font-size:13px; line-height:1.7'>" + "".join(regels) + "</div>"
            )
            if st.toggle("Volledige tijdlijn tonen", key=f"pce_tijdlijn_{po['nr']}"):
                st.html(order_kaart_html(po))

    lijst.caption(f"Toont {min(zichtbaar, len(rijen))} van {len(rijen)} orders")
    if len(rijen) > zichtbaar:
        if lijst.button(f"Toon volgende {PAGINA}"):
            st.session_state.pce_zichtbaar = zichtbaar + PAGINA
            st.rerun()


# =====================================================================
# Pagina
# =====================================================================
ks.pagina_stijl()
pagina_kop("paginas/pce.py")

tab_pce, tab_overgeslagen = st.tabs(["PCE", "Overgeslagen stappen"])
with tab_pce:
    toon_pce_tab()
with tab_overgeslagen:
    toon_overgeslagen_tab()
