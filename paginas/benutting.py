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
from data.machines import machine_sleutel, machines_van
from utils import kaart_stijl as ks
from utils import planning_historie as ph
from utils.benutting_kpi import kengetallen, procent, totaal
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.planning_kaarten import machine_lamp
from utils.startscherm import soort_van
from utils.status import GEREED, machine_toestand, status_per_bewerking

# Kleur per kengetal (vast, op de hele pagina)
BELADING = ("Belading", "#2f6fb5", "hoeveel van de capaciteit is gepland.")
BENUTTING = ("Benutting", "#2e9e4f", "hoeveel van de capaciteit is geproduceerd.")
PLANBETROUWBAARHEID = ("Planbetrouwbaarheid", "#f08c00", "hoeveel van het geplande is ook gemaakt.")
KENGETALLEN = [
    ("belading",) + BELADING,
    ("benutting",) + BENUTTING,
    ("planbetrouwbaarheid",) + PLANBETROUWBAARHEID,
]
AANTAL_BLOKJES = 5  # elk blokje is 20%


def getal(waarde):
    """Getal met 1 decimaal en een komma, bijvoorbeeld 12,5."""
    return f"{waarde:.1f}".replace(".", ",")


def uren_kort(waarde):
    """Uren zo kort mogelijk: 52 of 39,1."""
    return str(int(round(waarde))) if abs(waarde - round(waarde)) < 0.05 else getal(waarde)


def meter_img(pct, kleur_meter):
    """Halve meter (snelheidsmeter) met het percentage, als plaatje (st.html laat losse SVG niet door)."""
    straal = 70
    half = math.pi * straal
    vol = half * max(0, min(pct or 0, 100)) / 100
    boog = "M20 90 A70 70 0 0 1 160 90"
    tekst = getal(pct) + "%" if pct is not None else "-"
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 180 100' width='180' height='100'>"
        f"<path d='{boog}' fill='none' stroke='#eef0f3' stroke-width='18' stroke-linecap='round'/>"
        f"<path d='{boog}' fill='none' stroke='{kleur_meter}' stroke-width='18' stroke-linecap='round' "
        f"stroke-dasharray='{vol:.1f} {half:.1f}'/>"
        f"<text x='90' y='86' text-anchor='middle' font-family='Segoe UI, Roboto, Arial, sans-serif' "
        f"font-size='30' font-weight='800' fill='{kleur_meter}'>{tekst}</text></svg>"
    )
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"<img src='data:image/svg+xml;base64,{data}' alt=''>"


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

huidige = ph.huidige_week()
weekbezetting, _ = laad_gegevens("weekbezetting")
historie, _ = laad_gegevens(ph.NAAM)

# Weken: alle weken met geproduceerde uren, plus de huidige en komende weken uit de planning
laatste_vooruit = ph.week_plus(huidige, ph.WEKEN_VOORUIT)
geplande_weken = {w for (w, _p) in ph.uren_per_week_plaats(weekbezetting) if huidige <= w <= laatste_vooruit}
weken = sorted({ph.week_code(w) for w in geproduceerd["jaarWeek"].unique()} - {None} | geplande_weken | {huidige})

# ---------------- Filters ----------------
week_kolom, groep_kolom, machine_kolom = st.columns(3)

with week_kolom:
    gekozen_week = st.selectbox("Week", weken, index=weken.index(huidige))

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
# 1. Geproduceerde en geplande uren per bewerkingsplaats voor de gekozen week
geproduceerd["week"] = geproduceerd["jaarWeek"].map(ph.week_code)
deze_week = geproduceerd[geproduceerd["week"] == gekozen_week]
uren_per_plaats = deze_week.groupby("bewerkingsplaats")["uren"].sum().to_dict()
gepland_per_plaats, plan_bron = ph.gepland_voor_week(gekozen_week, historie, weekbezetting, huidige, juiste_plaats)
# Planbetrouwbaarheid kan alleen als de planning van die week bewaard is en de week al bezig of voorbij is
plan_vergelijkbaar = plan_bron == "historie"

# Achterstand = alles wat nog open staat van vóór de huidige week; alleen bij de huidige week getoond
if gekozen_week == huidige:
    # Gereed gemelde bewerkingen zijn geen achterstand meer (zelfde regels en volgorde als weekbezetting)
    nog_open = [
        regel for regel, status in zip(weekbezetting, status_per_bewerking()["app_status"]) if status != GEREED
    ] if weekbezetting else []
    achterstand_plaats, achterstand_aantal = ph.achterstand_per_plaats(nog_open, huidige, juiste_plaats)
else:
    achterstand_plaats, achterstand_aantal = {}, 0

# 2. Plaatsen met uren die niet in de lijst staan, toch meenemen
bekend = {b["plaats"] for b in BEWERKINGSPLAATSEN}
onbekend = [
    {
        "plaats": plaats,
        "groep": "",
        "omschrijving": "(niet in Bewerkingsplaatsen)",
        "week_capa": 0,
    }
    for plaats in set(uren_per_plaats) | set(gepland_per_plaats) | set(achterstand_plaats)
    if plaats not in bekend
]

# 3. Per plaats de uren en kengetallen uitrekenen
alle_regels = []
for b in BEWERKINGSPLAATSEN + onbekend:
    uren = uren_per_plaats.get(b["plaats"], 0)
    gepland = gepland_per_plaats.get(b["plaats"], 0)
    achterstand = achterstand_plaats.get(b["plaats"], 0)
    if b["week_capa"] > 0 or uren > 0 or gepland > 0 or achterstand > 0:
        kengetal = kengetallen(b["week_capa"], gepland, uren, plan_vergelijkbaar)
        alle_regels.append({**b, "uren": uren, "gepland": gepland, "achterstand": achterstand,
                            "belading_incl": procent(gepland + achterstand, b["week_capa"]), **kengetal})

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
tot = totaal(regels, plan_vergelijkbaar)

st.html(
    "<div class='bm3-uitleg'>"
    + "".join(
        f"<div><i style='background:{kl}'></i><span><b>{naam}:</b> {uitleg}</span></div>"
        for _s, naam, kl, uitleg in KENGETALLEN
    )
    + "</div>"
)
if plan_bron is None:
    st.caption(f"Van week {gekozen_week} is geen geplande tijd bewaard (dat gebeurt sinds de invoering bij elke import).")
elif plan_bron == "actueel" and gekozen_week == huidige:
    st.caption("Van deze week is nog geen planning vastgelegd: de gepland-uren komen uit de planning van nu. "
               "Planbetrouwbaarheid volgt zodra de planning bij een import is vastgelegd.")
elif gekozen_week > huidige:
    st.caption("Deze week is nog niet begonnen: planbetrouwbaarheid is er niet.")

onder_meter = {
    "belading": f"{uren_kort(tot['gepland'])} / {uren_kort(tot['capaciteit'])} u gepland",
    "benutting": f"{uren_kort(tot['geproduceerd'])} / {uren_kort(tot['capaciteit'])} u geprod.",
    "planbetrouwbaarheid": (f"{uren_kort(tot['geproduceerd'])} / {uren_kort(tot['gepland'])} u"
                            if tot["planbetrouwbaarheid"] is not None else "niet te berekenen"),
}
reserve_regels = [r for r in regels if r.get("reserve")]
reserve_tekst = ""
if reserve_regels:
    namen = ", ".join(f"{r['plaats']} ({r['omschrijving']})" for r in reserve_regels)
    reserve_uren = sum(r["uren"] for r in reserve_regels)
    reserve_tekst = (
        f"<div class='ks-sub'>Reservemachine: {html.escape(namen)}. De geproduceerde uren "
        f"({getal(reserve_uren)} uur) tellen mee in het totaal, de capaciteit niet.</div>"
    )
meters = "".join(
    f"<div class='bm3-meter'>{meter_img(tot[sleutel], kl)}<div class='naam' style='color:{kl}'>{naam}</div>"
    f"<div class='ks-sub'>{onder_meter[sleutel]}</div></div>"
    for sleutel, naam, kl, _u in KENGETALLEN
)
achterstand_tekst = ""
if gekozen_week == huidige and tot["achterstand"] > 0:
    aantal = f" ({achterstand_aantal} bewerkingen, hele planning)" if gekozen_machine == "alle" and gekozen_groep == "alle" else ""
    achterstand_tekst = (
        f"<div class='ks-sub' style='margin-top:6px'><b>Achterstand: {uren_kort(tot['achterstand'])} uur</b>{aantal} "
        "= alles wat vóór deze week gepland stond en nog open staat. "
        f"Belading inclusief achterstand: <b>{getal(tot['belading_incl_achterstand'])}%</b>.</div>"
        if tot["belading_incl_achterstand"] is not None else
        f"<div class='ks-sub' style='margin-top:6px'><b>Achterstand: {uren_kort(tot['achterstand'])} uur</b>{aantal}.</div>"
    )
st.html(
    "<div class='ks-kaart'><div class='ks-titel' style='font-size:18px'>Totaal selectie</div>"
    f"<div class='ks-sub'>Week {html.escape(gekozen_week)}</div><div class='bm3-meters'>{meters}</div>"
    f"{achterstand_tekst}{reserve_tekst}</div>"
)

# ---------------- Lamp per machine: de status van het Dashboard ----------------
def lamp_van(plaats):
    """Lamp van een bewerkingsplaats: de ergste status van haar machines (zoals op het Dashboard)."""
    return machine_lamp([toestand.get(s, {}).get("status", "") for s in sleutels_van[plaats]])


sleutels_van = {r["plaats"]: [machine_sleutel(r["plaats"], m) for m in machines_van(r["plaats"])] for r in regels}
toestand = machine_toestand({s for lijst in sleutels_van.values() for s in lijst}) if regels else {}


# ---------------- Per machinegroep een rij kaarten ----------------
def kengetal_rij(pct, kl, uren_tekst):
    """Eén kengetal op de kaart: percentage met de uren erachter en de 5 blokjes eronder."""
    groot = f"{round(pct)}%" if pct is not None else "-"
    return (
        f"<div class='bm3-kp'><div class='bm3-kop'><b style='color:{kl}'>{groot}</b>"
        f"<span class='bm3-uren'>{uren_tekst}</span></div>{ks.blokjes(pct or 0, kl, AANTAL_BLOKJES)}</div>"
    )


def machine_kaart(r):
    """Compacte kaart per machine: naam met het nummer erachter, links de tekening (lamp = status van het
    Dashboard), rechts de drie kengetallen met uren en blokjes. Een reservemachine krijgt een gestreepte rand."""
    reserve = bool(r.get("reserve"))
    capa = uren_kort(r["week_capa"])
    rijen = (
        kengetal_rij(r["belading"], KENGETALLEN[0][2], f"{uren_kort(r['gepland'])} / {capa} u"),
        kengetal_rij(r["benutting"], KENGETALLEN[1][2], f"{uren_kort(r['uren'])} / {capa} u"),
        kengetal_rij(r["planbetrouwbaarheid"], KENGETALLEN[2][2],
                     f"{uren_kort(r['uren'])} / {uren_kort(r['gepland'])} u"),
    )
    stijl = "border-style:dashed;" if reserve else ""
    naam = html.escape(r["omschrijving"]) + (" <i>(reserve)</i>" if reserve else "")
    achter = ""
    if r["achterstand"] > 0:
        incl = f" · belading incl. {round(r['belading_incl'])}%" if r["belading_incl"] is not None else ""
        achter = f"<div class='bm3-achter'>Achterstand {uren_kort(r['achterstand'])} u{incl}</div>"
    return (
        f"<div class='ks-kaart bm-kaart bm3' style='{stijl}'>"
        f"<div class='ks-titel bm-naam'>{naam} "
        f"<span class='ks-sub bm-plaats'>{html.escape(r['plaats'])}</span></div>"
        f"<div class='bm-rij'><div class='bm-plaatje'>{ks.machine_plaatje(soort_van(r['plaats']), lamp_van(r['plaats']))}</div>"
        f"<div class='bm-cijfer'>{''.join(rijen)}</div></div>{achter}</div>"
    )


for letter in list(GROEP_NAMEN) + [""]:
    deel = [r for r in regels if r["groep"] == letter]
    if not deel:
        continue
    st.subheader(f"{letter} - {GROEP_NAMEN[letter]}" if letter else "Zonder groep")
    st.html("<div class='ks-raster bm'>" + "".join(machine_kaart(r) for r in deel) + "</div>")
