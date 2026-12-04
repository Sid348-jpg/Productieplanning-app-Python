import datetime as dt
import html

import pandas as pd
import streamlit as st
from st_keyup import st_keyup

from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, GROEP_NAMEN, groep_van, juiste_plaats, volgorde_van
from utils.opslag import laad_gegevens
from utils.tijden import (
    GRENS_GROEN,
    GRENS_ORANJE,
    geplande_tijden,
    kleur_verschil,
    overzicht,
    tijden_regels,
    verschil_procent,
)
from utils.menu import pagina_kop

PERIODES = {
    "Laatste maand": 30,
    "Laatste 3 maanden": 92,
    "Laatste 12 maanden": 365,
    "Alles": None,
}
KLEUREN = {
    "groen": "background:#d1e7dd; color:#0f5132",
    "oranje": "background:#fff3cd; color:#664d03",
    "rood": "background:#f8d7da; color:#842029; font-weight:bold",
}


def getal(waarde, decimalen=1):
    if waarde is None:
        return "-"
    return f"{waarde:.{decimalen}f}".replace(".", ",")


def verschil_cel(procent):
    if procent is None:
        return "<td class='rechts'>-</td>"
    stijl = KLEUREN.get(kleur_verschil(procent), "")
    teken = "+" if procent > 0 else ""
    return f"<td class='rechts' style='{stijl}'>{teken}{getal(procent, 0)}%</td>"


def datum_tekst(waarde):
    try:
        return pd.to_datetime(waarde, utc=True).tz_convert("Europe/Amsterdam").strftime("%d-%m-%Y")
    except Exception:
        return ""


if not st.session_state.get("is_beheerder"):
    st.error("Deze pagina is alleen voor de beheerder.")
    st.stop()

pagina_kop("paginas/tijden.py")
st.caption(
    "Werkelijke insteltijd en cyclustijd (ingevuld bij het gereedmelden) naast de geplande "
    "tijd uit Bemet, per insteller en artikelnummer. Insteltijd in minuten, cyclustijd in "
    f"seconden per stuk. Verschil: groen = sneller of tot {GRENS_GROEN}% langzamer, "
    f"oranje = tot {GRENS_ORANJE}% langzamer, rood = meer dan {GRENS_ORANJE}% langzamer."
)

supabase = st.session_state.supabase
try:
    registraties = (
        supabase.table("afkeur_registraties")
        .select("*")
        .order("aangemaakt_op", desc=True)
        .execute()
        .data
        or []
    )
except Exception as fout:
    st.error(f"Laden mislukt: {fout}")
    st.stop()

weekbezetting, _ = laad_gegevens("weekbezetting")
regels = tijden_regels(registraties, geplande_tijden(weekbezetting))

if not regels:
    st.info("Er zijn nog geen registraties met een ingevulde insteltijd of cyclustijd.")
    st.stop()

# ---------------- Filters ----------------
periode_kolom, groep_kolom, machine_kolom = st.columns(3)
periode = periode_kolom.selectbox("Periode", list(PERIODES), index=2)
groep_letters = sorted({groep_van(r["machine"]) for r in regels} - {""})
gekozen_groep = groep_kolom.selectbox(
    "Machinegroep",
    ["alle"] + groep_letters,
    format_func=lambda g: "Alle groepen" if g == "alle" else f"{g} - {GROEP_NAMEN.get(g, g)}",
)
machines = sorted(
    {juiste_plaats(r["machine"]) for r in regels if r["machine"]}
    & {b["plaats"] for b in BEWERKINGSPLAATSEN if gekozen_groep in ("alle", b["groep"])},
    key=volgorde_van,
)
omschrijving_per = {b["plaats"]: b["omschrijving"] for b in BEWERKINGSPLAATSEN}
gekozen_machine = machine_kolom.selectbox(
    "Machine",
    ["alle"] + machines,
    format_func=lambda p: "Alle machines" if p == "alle" else f"{p} - {omschrijving_per.get(p, '')}",
)

insteller_kolom, operator_kolom, zoek_kolom = st.columns([1, 1, 2])
instellers = sorted({r["insteller"] for r in regels}, key=str.lower)
gekozen_insteller = insteller_kolom.selectbox(
    "Insteller", ["alle"] + instellers, format_func=lambda o: "Alle instellers" if o == "alle" else o
)
operators = sorted({r["operator"] for r in regels}, key=str.lower)
gekozen_operator = operator_kolom.selectbox(
    "Operator", ["alle"] + operators, format_func=lambda o: "Alle operators" if o == "alle" else o
)
with zoek_kolom:
    zoekterm = st_keyup(
        "Artikelnummer", placeholder="Zoek op (een deel van) het artikelnummer", debounce=300, key="zoek_tijden"
    )

dagen = PERIODES[periode]
vanaf = (
    pd.Timestamp(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=dagen)) if dagen else None
)


def past(regel):
    if vanaf is not None:
        try:
            if pd.to_datetime(regel["datum"], utc=True) < vanaf:
                return False
        except Exception:
            return False
    machine = juiste_plaats(regel["machine"])
    if gekozen_groep != "alle" and groep_van(machine) != gekozen_groep:
        return False
    if gekozen_machine != "alle" and machine != gekozen_machine:
        return False
    if gekozen_insteller != "alle" and regel["insteller"] != gekozen_insteller:
        return False
    if gekozen_operator != "alle" and regel["operator"] != gekozen_operator:
        return False
    if zoekterm and zoekterm.lower() not in regel["artikelnummer"].lower():
        return False
    return True


gefilterd = [r for r in regels if past(r)]
if not gefilterd:
    st.info("Geen registraties voor deze keuze.")
    st.stop()

zonder_plan = sum(1 for r in gefilterd if r["plan_instel"] is None and r["plan_cyclus"] is None)
if zonder_plan:
    st.caption(
        f"{zonder_plan} van de {len(gefilterd)} registraties hebben geen geplande tijd "
        "(order niet meer in de weekbezetting en van vóór het bewaren van de geplande tijden)."
    )

# ---------------- Overzicht per operator en artikel ----------------
stijl = """
<style>
.tijd-wrap { max-height: 620px; overflow: auto; border: 1px solid #ddd; }
.tijd { border-collapse: collapse; min-width: 860px; width: 100%; font-size: 14px; background: #fff; }
.tijd th, .tijd td { border: 1px solid #ddd; padding: 6px 8px; }
.tijd th { position: sticky; top: 0; background: #f6f7f9; z-index: 1; text-align: left; }
.tijd .rechts { text-align: right; }
.tijd .info { color: #777; font-size: 13px; }
.tijd tr.dikke-lijn td { border-bottom: 3px solid #333; }
</style>
"""

st.subheader("Per insteller en artikelnummer")
st.caption("Operator = wie de afkeur heeft ingevuld (ter info). Insteller \"Onbekend\" = "
           "registratie van vóór het veld insteller.")
kop = (
    "<tr><th rowspan='2'>Insteller</th><th rowspan='2'>Artikelnummer</th>"
    "<th rowspan='2'>Operator</th><th rowspan='2'>Aantal</th>"
    "<th colspan='3'>Insteltijd (min)</th><th colspan='3'>Cyclustijd (sec/stuk)</th></tr>"
    "<tr><th>Werkelijk</th><th>Gepland</th><th>Verschil</th>"
    "<th>Werkelijk</th><th>Gepland</th><th>Verschil</th></tr>"
)
rijen = overzicht(gefilterd)
html_rijen = ""
for i, rij in enumerate(rijen):
    volgende = rijen[i + 1] if i + 1 < len(rijen) else None
    klasse = "dikke-lijn" if volgende is None or volgende["insteller"] != rij["insteller"] else ""
    html_rijen += (
        f"<tr class='{klasse}'>"
        f"<td>{html.escape(rij['insteller'])}</td>"
        f"<td>{html.escape(rij['artikelnummer'])}</td>"
        f"<td class='info'>{html.escape(', '.join(rij['operators']))}</td>"
        f"<td class='rechts'>{rij['aantal']}</td>"
        f"<td class='rechts'>{getal(rij['instel'])}</td>"
        f"<td class='rechts'>{getal(rij['plan_instel'])}</td>"
        f"{verschil_cel(rij['verschil_instel'])}"
        f"<td class='rechts'>{getal(rij['cyclus'])}</td>"
        f"<td class='rechts'>{getal(rij['plan_cyclus'])}</td>"
        f"{verschil_cel(rij['verschil_cyclus'])}"
        "</tr>"
    )
st.html(f"{stijl}<div class='tijd-wrap'><table class='tijd'>{kop}{html_rijen}</table></div>")

# ---------------- Alle registraties ----------------
with st.expander(f"Alle registraties ({len(gefilterd)})"):
    kop = (
        "<tr><th>Datum</th><th>Order</th><th>Machine</th><th>Insteller</th><th>Operator</th>"
        "<th>Artikelnummer</th>"
        "<th>Instel werkelijk</th><th>Instel gepland</th><th>Verschil</th>"
        "<th>Cyclus werkelijk</th><th>Cyclus gepland</th><th>Verschil</th></tr>"
    )
    html_rijen = ""
    for r in gefilterd:
        html_rijen += (
            "<tr>"
            f"<td>{datum_tekst(r['datum'])}</td>"
            f"<td>{html.escape(r['productieordernr'])}</td>"
            f"<td>{html.escape(r['machine'])}</td>"
            f"<td>{html.escape(r['insteller'])}</td>"
            f"<td class='info'>{html.escape(r['operator'])}</td>"
            f"<td>{html.escape(r['artikelnummer'])}</td>"
            f"<td class='rechts'>{getal(r['instel'])}</td>"
            f"<td class='rechts'>{getal(r['plan_instel'])}</td>"
            f"{verschil_cel(verschil_procent(r['instel'], r['plan_instel']))}"
            f"<td class='rechts'>{getal(r['cyclus'])}</td>"
            f"<td class='rechts'>{getal(r['plan_cyclus'])}</td>"
            f"{verschil_cel(verschil_procent(r['cyclus'], r['plan_cyclus']))}"
            "</tr>"
        )
    st.html(f"{stijl}<div class='tijd-wrap'><table class='tijd'>{kop}{html_rijen}</table></div>")
