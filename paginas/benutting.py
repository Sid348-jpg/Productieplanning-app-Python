import base64
import html
import math

import pandas as pd
import streamlit as st

from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    juiste_plaats,
    volgorde_van,
)
from utils.opslag import laad_gegevens
from utils import kaart_stijl as ks
from utils.menu import pagina_kop
from utils.startscherm import soort_van

# Kleurgrenzen in procent. Pas ze hier aan als je andere grenzen wilt.
GROEN_VANAF = 80
ORANJE_VANAF = 50
AANTAL_BLOKJES = 5  # elk blokje is 20%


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


def meter_img(pct, kleur_meter):
    """Halve meter (snelheidsmeter) met het percentage, als plaatje (st.html laat losse SVG niet door)."""
    straal = 70
    half = math.pi * straal
    vol = half * max(0, min(pct, 100)) / 100
    boog = "M20 90 A70 70 0 0 1 160 90"
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 180 100' width='180' height='100'>"
        f"<path d='{boog}' fill='none' stroke='#eef0f3' stroke-width='16' stroke-linecap='round'/>"
        f"<path d='{boog}' fill='none' stroke='{kleur_meter}' stroke-width='16' stroke-linecap='round' "
        f"stroke-dasharray='{vol:.1f} {half:.1f}'/>"
        f"<text x='90' y='84' text-anchor='middle' font-family='Segoe UI, Roboto, Arial, sans-serif' "
        f"font-size='26' font-weight='800' fill='{kleur_meter}'>{getal(pct)}%</text></svg>"
    )
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"<img src='data:image/svg+xml;base64,{data}' alt='' style='width:180px;height:100px'>"


ks.pagina_stijl()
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

st.html(ks.legenda([
    (kleur(GROEN_VANAF), f"{GROEN_VANAF}% of meer"),
    (kleur(ORANJE_VANAF), f"{ORANJE_VANAF}–{GROEN_VANAF}%"),
    (kleur(0), f"onder {ORANJE_VANAF}%"),
    (kleur(None), "geen capaciteit"),
]))

totaal_tekst = f"{getal(totaal_uren)} uur geproduceerd"
if totaal_pct is not None:
    totaal_tekst += f" van {getal(totaal_capa)} uur capaciteit"
reserve_regels = [r for r in regels if r.get("reserve")]
reserve_tekst = ""
if reserve_regels:
    namen = ", ".join(f"{r['plaats']} ({r['omschrijving']})" for r in reserve_regels)
    reserve_uren = sum(r["uren"] for r in reserve_regels)
    reserve_tekst = (
        f"<div class='ks-sub'>Reservemachine: {html.escape(namen)}. De geproduceerde uren "
        f"({getal(reserve_uren)} uur) tellen mee in het totaal, de capaciteit niet.</div>"
    )
meter = meter_img(totaal_pct, kleur(totaal_pct)) if totaal_pct is not None else ""
st.html(
    "<div class='ks-kaart' style='display:flex;gap:24px;align-items:center;flex-wrap:wrap'>"
    f"{meter}<div><div class='ks-titel' style='font-size:20px'>Totaal selectie</div>"
    f"<div class='ks-sub' style='font-size:15px'>{totaal_tekst}</div>{reserve_tekst}</div></div>"
)

# ---------------- Per machinegroep een rij kaarten ----------------
def machine_kaart(r):
    """Compacte kaart per machine: naam met het nummer erachter bovenaan, daaronder links de tekening
    (lamp in de kleur van de benutting) en rechts het %, de blokjes en de uren.
    Een reservemachine telt per machine gewoon met % en krijgt een gestreepte rand."""
    pct = r["percentage"]
    reserve = bool(r.get("reserve"))
    k = kleur(pct)
    if pct is None:
        groot, balk = "-", ""
        sub = f"{getal(r['uren'])} uur"
    else:
        groot = f"{getal(pct)}%"
        balk = ks.blokjes(pct, k, AANTAL_BLOKJES)
        sub = f"{getal(r['uren'])} / {getal(r['week_capa'])} uur"
    stijl = "border-style:dashed;" if reserve else ""
    naam = html.escape(r["omschrijving"]) + (" <i>(reserve)</i>" if reserve else "")
    return (
        f"<div class='ks-kaart bm-kaart' style='border-color:{k};{stijl}'>"
        f"<div class='ks-titel bm-naam'>{naam} "
        f"<span class='ks-sub bm-plaats'>{html.escape(r['plaats'])}</span></div>"
        f"<div class='bm-rij'><div class='bm-plaatje'>{ks.machine_plaatje(soort_van(r['plaats']), k)}</div>"
        f"<div class='bm-cijfer'><div class='ks-groot bm-pct' style='color:{k}'>{groot}</div>{balk}"
        f"<div class='ks-sub bm-uren'>{sub}</div></div></div></div>"
    )


for letter in list(GROEP_NAMEN) + [""]:
    deel = [r for r in regels if r["groep"] == letter]
    if not deel:
        continue
    st.subheader(f"{letter} - {GROEP_NAMEN[letter]}" if letter else "Zonder groep")
    st.html("<div class='ks-raster bm'>" + "".join(machine_kaart(r) for r in deel) + "</div>")
