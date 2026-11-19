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
from utils.controle import TYPES, bereken_bevindingen, datum_tekst, sinds_tekst
from utils.pce import (
    AMS,
    VOORLOOP_DAGEN,
    bereken_pce,
    kleur_pce,
    streamlit_kleur_pce,
    toon_pce,
    toon_tijd,
)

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


def order_kaart_html(po):
    """Volledige tijdlijn van één productieorder (alle bewerkingen)."""

    def breedte(minuten):
        return (minuten / po["doorlooptijd"] * 100) if po["doorlooptijd"] > 0 else 0

    vooraf_dagen = math.ceil(VOORLOOP_DAGEN)

    # Tijdlijnbalk
    balk = (
        f"<div title='Order aanmaken en inkoop' style='width:{breedte(po['vooraf1']):.2f}%; background:#cfd3d8'></div>"
        f"<div title='Wachten op materiaal' style='width:{breedte(po['vooraf2']):.2f}%; background:#b3b8bf'></div>"
    )
    for o in po["ops"]:
        aandeel = min(1, o["bewerking"] / o["op_machine"]) if o["op_machine"] > 0 else 0
        if o["wacht"] > 0:
            balk += (
                f"<div title='Wachttijd voor {html.escape(o['plaats'])}: {toon_tijd(o['wacht'])}' "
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
        chip("#cfd3d8", f"Vooraf: {vooraf_dagen} dagen")
        + chip("#ef8a17", "Wachttijd")
        + chip("#bcd5f5", "Op de machine")
        + chip("#1e6fd9", "Bewerkingstijd")
    )

    # Stappentabel
    stappen = (
        "<tr><td>Vooraf (aanmaken, inkoop, materiaal)</td><td>-</td>"
        f"<td class='r'>{vooraf_dagen} dagen</td><td class='r'>-</td><td class='r'>-</td><td class='r'>-</td></tr>"
    )
    for i, o in enumerate(po["ops"]):
        door = o["wacht"] + o["op_machine"]
        pce_stap = o["bewerking"] / door * 100 if door > 0 else None
        wacht_stijl = "color:#a35a00; font-weight:600" if o["wacht"] > 0 else ""
        stappen += (
            f"<tr><td>{i + 1}. {html.escape(o['plaats'])}</td>"
            f"<td style='white-space:nowrap'>{toon_periode(o)}</td>"
            f"<td class='r' style='{wacht_stijl}'>{toon_tijd(o['wacht'])}</td>"
            f"<td class='r'>{toon_tijd(o['op_machine'])}</td>"
            f"<td class='r'>{toon_tijd(o['bewerking'])}</td>"
            f"<td class='r'>{toon_pce(pce_stap)}</td></tr>"
        )
    stappen += (
        "<tr style='font-weight:600'><td>Totaal</td><td></td>"
        f"<td class='r'>{toon_tijd(po['wacht'])}</td>"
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
        <tr><th>Stap</th><th>Periode</th><th class='r'>Wachttijd</th><th class='r'>Op machine</th>
            <th class='r'>Bewerkingstijd</th><th class='r'>PCE stap</th></tr>
        {stappen}
      </table>
    </div>
    """


def week_grafiek_html(weken, selectie_naam):
    hoogste = max([0] + [w["pce"] or 0 for w in weken])
    schaal_max = max(50, math.ceil(hoogste / 10) * 10)
    staven = ""
    for i, w in enumerate(weken):
        hoogte = 0 if w["pce"] is None else min(60, w["pce"] / schaal_max * 60)
        kleur = "#1e6fd9" if i == len(weken) - 1 else "#bcd5f5"
        staven += (
            f"<rect x='{i * 28 + 4}' y='{70 - hoogte:.1f}' width='20' height='{hoogte:.1f}' "
            f"rx='2' fill='{kleur}'><title>week {w['week']}: {toon_pce(w['pce'])}</title></rect>"
        )
        if i % 3 == 0 or i == len(weken) - 1:
            staven += (
                f"<text x='{i * 28 + 14}' y='84' font-size='9' text-anchor='middle' "
                f"fill='#888'>w{w['week']}</text>"
            )
    return (
        "<div style='border:1px solid #ddd; border-radius:12px; padding:10px; "
        "background:#fff; max-width:720px; margin-bottom:6px'>"
        f"<div style='font-size:12px; color:#666; margin-bottom:6px'>"
        f"PCE per week (laatste 12 weken, {html.escape(selectie_naam)})</div>"
        "<svg viewBox='0 0 340 92' width='100%'>"
        "<line x1='0' y1='70' x2='340' y2='70' stroke='#999' stroke-width='0.5' />"
        f"{staven}</svg></div>"
    )


def tegel(titel, waarde, kleur="#222"):
    return (
        "<div style='border:1px solid #ddd; border-radius:8px; padding:10px; background:#fff'>"
        f"<div style='font-size:12px; color:#666'>{html.escape(titel)}</div>"
        f"<div style='font-size:22px; font-weight:600; color:{kleur}'>{waarde}</div></div>"
    )


# =====================================================================
# Tab PCE
# =====================================================================
def toon_pce_tab():
    st.caption(
        "PCE = bewerkingstijd gedeeld door doorlooptijd, maal 100%. "
        "Bewerkingstijd = insteltijd + cyclustijd × alle onderdelen (goed plus afkeur). "
        f"Zonder filter: doorlooptijd = standaardtijd vooraf ({math.ceil(VOORLOOP_DAGEN)} dagen) "
        "+ wachttijd tussen de bewerkingen + tijd op de machine. Met een filter op machinegroep "
        "of bewerkingsplaats: alleen de gekozen stappen, dus wachttijd vóór die stap + tijd op "
        "die machine. Alles binnen het rooster (zonder vrije dagen), plus de onbemande uren."
    )

    # ---------- Filters ----------
    groep_letters = sorted(l for l in AFKEUR_OORZAKEN if l in GROEP_NAMEN)
    periode_kolom, groep_kolom, machine_kolom = st.columns(3)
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

    gefilterd = groep != "alle" or machine != "alle"

    def past_bij(plaats):
        groep_ok = groep == "alle" or GROEP_NAMEN.get(groep_van(plaats)) == groep
        machine_ok = machine == "alle" or plaats == machine
        return groep_ok and machine_ok

    # ---------- Regels: zonder filter de hele order, met filter alleen de gekozen stappen ----------
    rijen = []
    for po in per_order.values():
        if periode_start and po["laatste_stop"] < periode_start:
            continue
        sel = [o for o in po["ops"] if past_bij(o["plaats"])] if gefilterd else po["ops"]
        if not sel:
            continue
        bewerking = sum(o["bewerking"] for o in sel)
        op_machine = sum(o["op_machine"] for o in sel)
        wacht = sum(o["wacht"] for o in sel)
        if not gefilterd:
            wacht += po["voorloop"]
        door = wacht + op_machine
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
            "ingevulde insteltijd en cyclustijd. Die vul je in bij het gereedmelden."
        )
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
        "<div style='display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:8px; "
        "max-width:720px; margin-bottom:6px'>"
        + tegel(f"PCE {selectie_naam}", toon_pce(selectie_pce), kleur_pce(selectie_pce))
        + tegel("Orders", str(len(rijen)))
        + tegel("Gem. wachttijd", toon_tijd(gem_wacht))
        + "</div>"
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

    # ---------- Sorteren ----------
    sortering = st.selectbox(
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

    st.caption("Klik op een order voor de stappen")

    for r in rijen[:zichtbaar]:
        po = r["po"]
        kleur = streamlit_kleur_pce(r["pce"])
        kop = (
            f"**{po['nr']}** · wachttijd {toon_tijd(r['wacht'])} · "
            f"bewerkingstijd {toon_tijd(r['bewerking'])} · "
            f"PCE :{kleur}[**{toon_pce(r['pce'])}**]"
        )
        with st.expander(kop):
            regels = [
                f"<div style='color:#555'>{html.escape(po['artikel'])} · "
                + " → ".join(html.escape(o["plaats"]) for o in po["ops"])
                + "</div>"
            ]
            if not gefilterd:
                regels.append(
                    f"<div>Vooraf: {math.ceil(VOORLOOP_DAGEN)} dagen "
                    "(standaard, in de wachttijd meegeteld)</div>"
                )
            for o in r["sel"]:
                door = o["wacht"] + o["op_machine"]
                pce_stap = o["bewerking"] / door * 100 if door > 0 else None
                regels.append(
                    f"<div><b>{html.escape(o['plaats'])}</b> ({toon_periode(o)}): "
                    f"wachttijd {toon_tijd(o['wacht'])} · "
                    f"op machine {toon_tijd(o['op_machine'])} · "
                    f"bewerkingstijd {toon_tijd(o['bewerking'])} · PCE stap {toon_pce(pce_stap)}</div>"
                )
            st.html(
                "<div style='font-size:13px; line-height:1.7'>" + "".join(regels) + "</div>"
            )
            if st.toggle("Volledige tijdlijn tonen", key=f"pce_tijdlijn_{po['nr']}"):
                st.html(order_kaart_html(po))

    st.caption(f"Toont {min(zichtbaar, len(rijen))} van {len(rijen)} orders")
    if len(rijen) > zichtbaar:
        if st.button(f"Toon volgende {PAGINA}"):
            st.session_state.pce_zichtbaar = zichtbaar + PAGINA
            st.rerun()


# =====================================================================
# Tab Controle
# =====================================================================
def toon_controle_tab():
    st.caption(
        "Orders die niet (volledig) zijn afgerond of niet goed zijn ingevuld, oudste bovenaan. "
        "Gebruik dit om te controleren of de app goed wordt gebruikt."
    )

    try:
        with st.spinner("Controleren..."):
            bevindingen = bereken_bevindingen()
    except Exception as fout:
        st.error(f"Laden mislukt: {fout}")
        return

    if not bevindingen:
        st.success("Alles is netjes afgerond en ingevuld.")
        return

    telling = {}
    for x in bevindingen:
        telling[x["type"]] = telling.get(x["type"], 0) + 1

    soorten = [t for t in TYPES if telling.get(t)]
    gekozen_soort = st.pills(
        "Soort (klik om te filteren, nog een keer klikken voor alles)",
        soorten,
        format_func=lambda t: f"{TYPES[t]['tekst']}: {telling[t]}",
        key="controle_soort",
    )

    operators = sorted({x["operator"] for x in bevindingen if x["operator"]})
    gekozen_operator = st.selectbox(
        "Operator",
        ["alle"] + operators,
        format_func=lambda o: "Alle operators" if o == "alle" else o,
        key="controle_operator",
    )

    zichtbaar = [
        x
        for x in bevindingen
        if (not gekozen_soort or x["type"] == gekozen_soort)
        and (gekozen_operator == "alle" or x["operator"] == gekozen_operator)
    ]

    if not zichtbaar:
        st.info("Geen bevindingen voor deze keuze.")
        return

    nu = dt.datetime.now(AMS).replace(tzinfo=None)
    rijen = ""
    for x in zichtbaar:
        soort = TYPES[x["type"]]
        rood = "color:#b00020; font-weight:bold" if x["rood"] else ""
        rood_tekst = "color:#b00020" if x["rood"] else ""
        rijen += (
            "<tr>"
            f"<td><span style='display:inline-block; padding:3px 10px; border-radius:999px; "
            f"font-size:12px; font-weight:600; background:{soort['achter']}; "
            f"color:{soort['tekst_kleur']}'>{soort['tekst']}</span></td>"
            f"<td>{html.escape(x['nr'])}</td>"
            f"<td>{html.escape(x['artikel'])}</td>"
            f"<td>{html.escape(x['plaats'])}</td>"
            f"<td>{html.escape(x['machine'])}</td>"
            f"<td>{html.escape(x['operator'])}</td>"
            f"<td style='{rood}'>{datum_tekst(x['sinds'])} ({sinds_tekst(x['sinds'], nu)})</td>"
            f"<td style='{rood_tekst}'>{html.escape(x['toelichting'])}</td>"
            "</tr>"
        )

    st.html(
        """
        <style>
        .ctrl-wrap { max-height: 620px; overflow: auto; border: 1px solid #ddd; }
        .ctrl { border-collapse: collapse; min-width: 900px; width: 100%; font-size: 14px; }
        .ctrl th, .ctrl td { border: 1px solid #ddd; padding: 6px 8px; text-align: left; }
        .ctrl th { position: sticky; top: 0; background: #f6f7f9; z-index: 1; }
        </style>
        """
        + "<div class='ctrl-wrap'><table class='ctrl'>"
        "<tr><th>Controle</th><th>Productieorder</th><th>Artikelnummer</th><th>Bewerking</th>"
        "<th>Machine</th><th>Operator</th><th>Sinds</th><th>Toelichting</th></tr>"
        + rijen
        + "</table></div>"
    )


# =====================================================================
# Pagina
# =====================================================================
st.title("PCE")

tab_pce, tab_controle = st.tabs(["PCE", "Controle"])

with tab_pce:
    toon_pce_tab()

with tab_controle:
    toon_controle_tab()