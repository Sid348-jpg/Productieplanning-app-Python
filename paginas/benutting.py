import html

import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    juiste_plaats,
    volgorde_van,
)
from utils.opslag import laad_gegevens
from utils.menu import pagina_kop

# Kleurgrenzen in procent. Pas ze hier aan als je andere grenzen wilt.
GROEN_VANAF = 80
ORANJE_VANAF = 50
AANTAL_BLOKJES = 10  # elk blokje is 10%


def kleur(percentage):
    if percentage is None:
        return "#9ca3af"
    if percentage >= GROEN_VANAF:
        return "#16a34a"
    if percentage >= ORANJE_VANAF:
        return "#f59e0b"
    return "#dc2626"


def getal(waarde):
    """Getal met 1 decimaal en een komma, bijvoorbeeld 12,5."""
    return f"{waarde:.1f}".replace(".", ",")


def blokjes(percentage):
    """10 blokjes van 10%; het aantal gekleurde blokjes hoort bij het percentage."""
    gevuld = int(min(percentage, 100) / 10 + 0.5)
    html_blokjes = ""
    for i in range(AANTAL_BLOKJES):
        achtergrond = kleur(percentage) if i < gevuld else "#e5e7eb"
        html_blokjes += (
            f"<span style='display: inline-block; width: 13px; height: 13px; "
            f"margin-right: 2px; border-radius: 2px; background: {achtergrond}'></span>"
        )
    return f"<div style='white-space: nowrap'>{html_blokjes}</div>"


pagina_kop("paginas/benutting.py")

data, bijgewerkt = laad_gegevens("geproduceerd")

if not data:
    st.info(
        "Nog geen geproduceerde uren geladen. "
        "Ga naar Beheer en importeer AO_TIJDR.txt."
    )
    st.stop()

try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}")
except Exception:
    pass

geproduceerd = pd.DataFrame(data)
geproduceerd["uren"] = pd.to_numeric(geproduceerd["uren"], errors="coerce").fillna(0)
geproduceerd["bewerkingsplaats"] = geproduceerd["bewerkingsplaats"].map(juiste_plaats)
geproduceerd["jaarWeek"] = geproduceerd["jaarWeek"].astype(str).str.strip()

weken = sorted(w for w in geproduceerd["jaarWeek"].unique() if w and w != "None")

if not weken:
    st.info("Er staan geen weken in de geproduceerde uren.")
    st.stop()

# ---------------- Filters ----------------
week_kolom, groep_kolom, machine_kolom = st.columns(3)

with week_kolom:
    gekozen_week = st.selectbox("Week", weken, index=len(weken) - 1)

with groep_kolom:
    groep_opties = ["alle"] + list(GROEP_NAMEN.keys()) + ["geen"]
    gekozen_groep = st.selectbox(
        "Machinegroep",
        groep_opties,
        format_func=lambda g: "Alle groepen"
        if g == "alle"
        else ("Geen groep" if g == "geen" else f"{g} - {GROEP_NAMEN[g]}"),
    )

# ---------------- Berekening ----------------
# 1. Uren per bewerkingsplaats optellen voor de gekozen week
deze_week = geproduceerd[geproduceerd["jaarWeek"] == gekozen_week]
uren_per_plaats = deze_week.groupby("bewerkingsplaats")["uren"].sum().to_dict()

# 2. Plaatsen met uren die niet in de lijst staan, toch meenemen
bekend = {b["plaats"] for b in BEWERKINGSPLAATSEN}
onbekend = [
    {
        "plaats": plaats,
        "groep": "",
        "omschrijving": "(niet in Bewerkingsplaatsen)",
        "week_capa": 0,
    }
    for plaats in uren_per_plaats
    if plaats not in bekend
]

# 3. Per plaats uren en percentage uitrekenen
alle_regels = []
for b in BEWERKINGSPLAATSEN + onbekend:
    uren = uren_per_plaats.get(b["plaats"], 0)
    percentage = uren / b["week_capa"] * 100 if b["week_capa"] > 0 else None
    if b["week_capa"] > 0 or uren > 0:
        alle_regels.append({**b, "uren": uren, "percentage": percentage})

alle_regels.sort(key=lambda r: volgorde_van(r["plaats"]))

# Filter op groep
if gekozen_groep == "alle":
    groep_regels = alle_regels
elif gekozen_groep == "geen":
    groep_regels = [r for r in alle_regels if r["groep"] == ""]
else:
    groep_regels = [r for r in alle_regels if r["groep"] == gekozen_groep]

with machine_kolom:
    machine_opties = ["alle"] + [r["plaats"] for r in groep_regels]
    omschrijvingen = {r["plaats"]: r["omschrijving"] for r in groep_regels}
    gekozen_machine = st.selectbox(
        "Machine",
        machine_opties,
        format_func=lambda p: "Alle machines"
        if p == "alle"
        else f"{p} - {omschrijvingen.get(p, '')}",
    )

if gekozen_machine == "alle":
    regels = groep_regels
else:
    regels = [r for r in groep_regels if r["plaats"] == gekozen_machine]

# ---------------- Totaal ----------------
# Reservemachines: uren tellen mee, capaciteit niet.
met_capa = [r for r in regels if r["week_capa"] > 0]
totaal_capa = sum(r["week_capa"] for r in met_capa if not r.get("reserve"))
totaal_uren_met_capa = sum(r["uren"] for r in met_capa)
totaal_uren = sum(r["uren"] for r in regels)
totaal_pct = totaal_uren_met_capa / totaal_capa * 100 if totaal_capa > 0 else None

totaal_tekst = f"<b>Totaal selectie:</b> {getal(totaal_uren)} uur geproduceerd"
if totaal_pct is not None:
    totaal_tekst += (
        f" van {getal(totaal_capa)} uur capaciteit = "
        f"<b style='color: {kleur(totaal_pct)}'>{getal(totaal_pct)}%</b>"
    )
st.html(f"<p style='font-size: 16px'>{totaal_tekst}</p>")

reserve_regels = [r for r in regels if r.get("reserve")]
if reserve_regels:
    namen = ", ".join(f"{r['plaats']} ({r['omschrijving']})" for r in reserve_regels)
    reserve_uren = sum(r["uren"] for r in reserve_regels)
    st.caption(
        f"Reservemachine: {namen}. De geproduceerde uren ({getal(reserve_uren)} uur) "
        "tellen mee in het totaal, de capaciteit niet."
    )

# ---------------- Tabel ----------------
stijl = """
<style>
.benut { width: 100%; border-collapse: collapse; font-size: 14px; }
.benut th { text-align: left; padding: 8px; border-bottom: 2px solid #d1d5db; background: #f3f4f6; }
.benut td { padding: 8px; border-bottom: 1px solid #e5e7eb; text-align: left; }
.benut .rechts { text-align: right; }
</style>
"""

kop = (
    "<tr><th>Groep</th><th>Bewerkingsplaats</th><th>Omschrijving</th>"
    "<th class='rechts'>Capaciteit (uur)</th>"
    "<th class='rechts'>Geproduceerd (uur)</th>"
    "<th class='rechts'>Benutting</th><th></th></tr>"
)

rijen = ""
for r in regels:
    pct = r["percentage"]
    capa_tekst = getal(r["week_capa"]) if r["week_capa"] > 0 else "-"
    pct_tekst = "-" if pct is None else f"{getal(pct)}%"
    balk = blokjes(pct) if pct is not None else ""
    rijen += (
        "<tr>"
        f"<td>{html.escape(r['groep'] or '-')}</td>"
        f"<td>{html.escape(r['plaats'])}</td>"
        f"<td>{html.escape(r['omschrijving'])}{' <i>(reserve)</i>' if r.get('reserve') else ''}</td>"
        f"<td class='rechts'>{capa_tekst}</td>"
        f"<td class='rechts'>{getal(r['uren'])}</td>"
        f"<td class='rechts' style='font-weight: bold; color: {kleur(pct)}'>{pct_tekst}</td>"
        f"<td>{balk}</td>"
        "</tr>"
    )

st.html(f"{stijl}<table class='benut'>{kop}{rijen}</table>")