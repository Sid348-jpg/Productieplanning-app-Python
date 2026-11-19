import datetime as dt
import html

import pandas as pd
import streamlit as st
from st_keyup import st_keyup

from components.afkeur_popup import afkeur_popup, bereid_afkeur
from components.order_actie import bereid_voor, order_actie
from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    groepnaam_van,
    juiste_plaats,
    omschrijving_van,
    volgorde_van,
)
from utils.opslag import laad_gegevens
from utils.status import status_per_bewerking

AANTAL_WEKEN_VOORUIT = 6

ROOD = "background-color: #f8d7da; color: #842029; font-weight: bold"
GEEL = "background-color: #fff3cd"

# Lichte kleuren voor de bewerkingsplaatsen (geen geel, dat is voor de actuele week)
PLAATS_KLEUREN = [
    "#e3f2fd",  # lichtblauw
    "#e8f5e9",  # lichtgroen
    "#f3e5f5",  # lichtpaars
    "#e0f7fa",  # lichtturquoise
    "#fce4ec",  # lichtroze
    "#ede7f6",  # lichtlila
    "#f1f8e9",  # lichtlimoen
    "#e0f2f1",  # lichtzeegroen
    "#eceff1",  # lichtgrijs
]

if "planning_teller" not in st.session_state:
    st.session_state.planning_teller = 0

st.title("Productieplanning")

# Meldingen na starten, stoppen of afkeur
if st.session_state.get("melding_planning"):
    st.success(st.session_state.pop("melding_planning"))

# Na "Is de order gereed? Ja": afkeurscherm openen
if st.session_state.get("open_afkeur"):
    gegevens = st.session_state.pop("open_afkeur")
    bereid_afkeur()
    afkeur_popup(
        gegevens["productieordernr"],
        gegevens["artikelnummer"],
        bewerkingsplaats=gegevens["bewerkingsplaats"],
        start_machine=gegevens["machine"],
        start_operator=gegevens["operator"],
        start_gereed=True,
    )

data, bijgewerkt = laad_gegevens("weekbezetting")
try:
    datum = pd.to_datetime(bijgewerkt).tz_convert("Europe/Amsterdam")
    st.caption(
        f"Laatst bijgewerkt: {datum.strftime('%d-%m-%Y %H:%M')}  ·  "
        "Klik op een regel om een order te starten of te stoppen."
    )
except Exception:
    pass

planning = status_per_bewerking()

if planning.empty:
    st.info("Er is nog geen weekbezetting geïmporteerd.")
    st.stop()

# Gegevens goed zetten
planning["plaats"] = planning["plaats"].map(juiste_plaats)
planning["groep"] = planning["plaats"].map(groepnaam_van)
planning["uren"] = pd.to_numeric(planning["uren"], errors="coerce").fillna(0)
planning["start_volgend"] = pd.to_datetime(
    planning["startVolgend"], format="%d-%m-%Y", errors="coerce"
)


# Weken bepalen
def week_code(datum):
    jaar, week, _ = datum.isocalendar()
    return f"{jaar}-{week:02d}"


vandaag = dt.date.today()
huidige_week = week_code(vandaag)
komende_weken = [
    week_code(vandaag + dt.timedelta(weeks=i))
    for i in range(AANTAL_WEKEN_VOORUIT + 1)
]
laatste_week = komende_weken[-1]


def week_label(code):
    nummer = int(code[-2:])
    if code == huidige_week:
        return f"Wk {nummer} (nu)"
    return f"Wk {nummer}"


def week_kolom(code):
    code = str(code)
    if code < huidige_week:
        return "Achterstand"
    if code > laatste_week:
        return "Later"
    return week_label(code)


planning["weekkolom"] = planning["week"].map(week_kolom)
huidige_label = week_label(huidige_week)
komende_labels = [week_label(code) for code in komende_weken]
week_volgorde = ["Achterstand"] + komende_labels + ["Later"]

# Ruimte voor de capaciteitstabel (wordt hieronder gevuld, na de filters)
capaciteit_vak = st.container()

# ---------------- Filters ----------------
groep_kolom, plaats_kolom, zoek_kolom = st.columns([1, 1, 2])
with groep_kolom:
    groep_opties = [f"{letter} - {naam}" for letter, naam in GROEP_NAMEN.items()]
    gekozen_groep = st.selectbox(
        "Machinegroep", ["Alle machinegroepen"] + groep_opties + ["Zonder groep"]
    )
if gekozen_groep != "Alle machinegroepen":
    planning = planning[planning["groep"] == gekozen_groep]

with plaats_kolom:
    plaatsen = sorted(planning["plaats"].unique(), key=volgorde_van)
    gekozen_plaats = st.selectbox(
        "Bewerkingsplaats", ["Alle bewerkingsplaatsen"] + list(plaatsen)
    )
if gekozen_plaats != "Alle bewerkingsplaatsen":
    planning = planning[planning["plaats"] == gekozen_plaats]

with zoek_kolom:
    zoekterm = st_keyup(
        "Zoeken",
        placeholder="Zoek op artikelnummer, productienummer of omschrijving",
        debounce=300,
        key="zoek_planning",
    )

# ---------------- Capaciteitstabel ----------------
capa_weken = ["Achterstand"] + komende_labels

if gekozen_groep == "Alle machinegroepen":
    rij_kolom = "groep"
    rij_naam = "Machinegroep"
    capaciteit = {}
    for b in BEWERKINGSPLAATSEN:
        naam = groepnaam_van(b["plaats"])
        capaciteit[naam] = capaciteit.get(naam, 0) + b["week_capa"]
    extra_rijen = [naam for naam, capa in capaciteit.items() if capa > 0]
    sorteer = lambda naam: naam
    toon_naam = lambda naam: naam
else:
    rij_kolom = "plaats"
    rij_naam = "Bewerkingsplaats"
    capaciteit = {b["plaats"]: b["week_capa"] for b in BEWERKINGSPLAATSEN}
    extra_rijen = [
        plaats
        for plaats, capa in capaciteit.items()
        if capa > 0
        and groepnaam_van(plaats) == gekozen_groep
        and gekozen_plaats in ("Alle bewerkingsplaatsen", plaats)
    ]
    sorteer = volgorde_van
    toon_naam = lambda plaats: f"{plaats} · {omschrijving_van(plaats)}"

uren_per_week = (
    planning[planning["weekkolom"].isin(capa_weken)]
    .groupby([rij_kolom, "weekkolom"])["uren"]
    .sum()
    .unstack("weekkolom")
)
rijen = sorted(set(uren_per_week.index) | set(extra_rijen), key=sorteer)
uren_per_week = uren_per_week.reindex(index=rijen, columns=capa_weken).fillna(0)


def capaciteit_html():
    stijl = """
    <style>
    .capa { border-collapse: collapse; width: 100%; font-size: 14px; }
    .capa th, .capa td { border: 1px solid #dcdfe3; padding: 6px 8px; text-align: center; }
    .capa th { background: #f6f7f9; font-weight: 600; }
    .capa td.naam { text-align: left; font-weight: 600; white-space: nowrap; }
    .capa .pct { font-size: 12px; }
    .capa .rood { background: #f8d7da; color: #842029; font-weight: bold; }
    .capa .geel { background: #fff3cd; }
    .capa .groen { background: #d1e7dd; }
    </style>
    """
    kop = f"<th>{rij_naam}</th><th>Capaciteit/week</th>"
    for week in capa_weken:
        kop += f"<th>{html.escape(week)}</th>"

    regels = ""
    for rij in rijen:
        capa = capaciteit.get(rij, 0)
        cellen = f"<td class='naam'>{html.escape(toon_naam(rij))}</td>"
        cellen += f"<td>{capa:.0f} u</td>"
        for week in capa_weken:
            uren = uren_per_week.loc[rij, week]
            if week == "Achterstand":
                if uren > 0:
                    cellen += f"<td class='rood'>{uren:.1f} u</td>"
                else:
                    cellen += "<td></td>"
                continue
            if capa > 0:
                pct = uren / capa * 100
                if pct > 100:
                    klasse = "rood"
                elif pct >= 85:
                    klasse = "geel"
                else:
                    klasse = "groen"
                cellen += (
                    f"<td class='{klasse}'>{uren:.1f} u<br>"
                    f"<span class='pct'>{pct:.0f}%</span></td>"
                )
            else:
                cellen += f"<td>{uren:.1f} u</td>" if uren > 0 else "<td></td>"
        regels += f"<tr>{cellen}</tr>"

    return f"{stijl}<table class='capa'><tr>{kop}</tr>{regels}</table>"


with capaciteit_vak:
    st.subheader("Capaciteit per week")
    if rijen:
        st.html(capaciteit_html())
    else:
        st.write("Geen capaciteit bekend voor deze keuze.")

# ---------------- Planningstabel ----------------
if zoekterm:
    zoek = zoekterm.lower()
    planning = planning[
        planning["artikel"].astype(str).str.lower().str.contains(zoek, regex=False)
        | planning["productienummer"].astype(str).str.lower().str.contains(zoek, regex=False)
        | planning["omschrijving"].astype(str).str.lower().str.contains(zoek, regex=False)
    ]

if planning.empty:
    st.info("Geen bewerkingen gevonden met deze filters.")
    st.stop()

# Eén regel per bewerking, met de uren per week als kolommen
sleutels = [
    "groep",
    "plaats",
    "app_status",
    "artikel",
    "productienummer",
    "omschrijving",
    "start_volgend",
]
tabel = (
    planning.groupby(sleutels + ["weekkolom"], dropna=False)["uren"]
    .sum()
    .unstack("weekkolom")
    .reset_index()
)

# Lege weekvakjes worden 0 (en later onzichtbaar gemaakt)
for kolom in week_volgorde:
    if kolom not in tabel.columns:
        tabel[kolom] = 0.0
    tabel[kolom] = tabel[kolom].fillna(0.0)

# Welke weekkolommen tonen: altijd de actuele week, verder alleen weken met uren
week_kolommen = [
    kolom
    for kolom in week_volgorde
    if kolom == huidige_label or tabel[kolom].sum() > 0
]

# Sorteren: groep, weergavevolgorde van de plaats, startdatum volgend
tabel["_volgorde"] = tabel["plaats"].map(volgorde_van)
tabel = tabel.sort_values(["groep", "_volgorde", "start_volgend"])
tabel["start_volgend"] = tabel["start_volgend"].dt.strftime("%d-%m-%Y").fillna("")

namen = {
    "app_status": "Status",
    "artikel": "Artikelnummer",
    "productienummer": "Productienr",
    "omschrijving": "Omschrijving",
    "plaats": "Bew.plaats",
    "start_volgend": "Start volgend",
}
vaste_kolommen = list(namen.values())


def toon_uren(waarde):
    """0 wordt een leeg vakje, andere getallen met 1 decimaal."""
    if pd.isna(waarde) or waarde == 0:
        return ""
    return f"{waarde:.1f}"


def maak_kleur_functie(kleur_per_plaats):
    def kleur_planning(df):
        css = pd.DataFrame("", index=df.index, columns=df.columns)

        # Eigen lichte kleur per bewerkingsplaats
        for rij_index, plaats in df["Bew.plaats"].items():
            css.loc[rij_index, :] = f"background-color: {kleur_per_plaats[plaats]}"

        # Actuele week geel
        if huidige_label in df.columns:
            css[huidige_label] = GEEL

        # Achterstand rood
        if "Achterstand" in df.columns:
            css.loc[df["Achterstand"] > 0, "Achterstand"] = ROOD

        return css

    return kleur_planning


# Per machinegroep een eigen blok
for groep in tabel["groep"].unique():
    deel = tabel[tabel["groep"] == groep].rename(columns=namen)
    deel = deel[vaste_kolommen + week_kolommen].reset_index(drop=True)
    totaal_uren = deel[week_kolommen].sum().sum()

    # Elke bewerkingsplaats in deze groep een andere kleur
    plaatsen_in_groep = list(dict.fromkeys(deel["Bew.plaats"]))
    kleur_per_plaats = {
        plaats: PLAATS_KLEUREN[i % len(PLAATS_KLEUREN)]
        for i, plaats in enumerate(plaatsen_in_groep)
    }

    st.subheader(f"{groep}  ·  {totaal_uren:.1f} uur")

    opgemaakt = deel.style.apply(
        maak_kleur_functie(kleur_per_plaats), axis=None
    ).format(toon_uren, subset=week_kolommen)
    hoogte = min(38 + 35 * len(deel), 600)

    gebeurtenis = st.dataframe(
        opgemaakt,
        width="stretch",
        height=hoogte,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=f"planning_{groep}_{st.session_state.planning_teller}",
    )

    # Klik op een regel: venster voor starten/stoppen openen
    if gebeurtenis.selection.rows:
        regel = deel.iloc[gebeurtenis.selection.rows[0]]
        st.session_state.planning_teller += 1
        bereid_voor()
        order_actie(regel["Productienr"], regel["Artikelnummer"], regel["Bew.plaats"])