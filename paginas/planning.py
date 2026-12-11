import datetime as dt
import html

import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, ColumnsAutoSizeMode, GridOptionsBuilder, GridUpdateMode, JsCode
from st_keyup import st_keyup

from streamlit.components.v1 import html as html_component

from components.afkeur_popup import AFKEUR, afkeur_popup, open_afkeur
from components.order_actie import ORDER_ACTIE, open_order_actie, order_actie
from components.venster import venster_van_pagina
from data.bewerkingsplaatsen import (
    BEWERKINGSPLAATSEN,
    GROEP_NAMEN,
    groepnaam_van,
    juiste_plaats,
    omschrijving_van,
    volgorde_van,
)
from utils.opslag import laad_gegevens
from utils.prio import laad_handmatige_prio, prio_per_bewerking, prio_tekst, rijen_per_machine
from utils.status import (
    GEPLAND,
    GEREED,
    ONDERHOUD,
    STORING,
    _order_netjes,
    _sleutel,
    beschikbaar_deel,
    laad_stilstanden,
    overgeslagen_in_planning,
    status_per_bewerking,
    stilstand_nu,
)
from utils.tabel_stijl import PIL_PRIO, PIL_ROOD, PIL_STATUS, TABEL_CSS, pil_html, pil_renderer
from utils.menu import pagina_kop

AANTAL_WEKEN_VOORUIT = 6
RIJ_HOOGTE = 40  # hoger, zodat een regel op telefoon en tablet goed aan te tikken is


def machinenaam(plaats):
    """Machinenaam van een bewerkingsplaats (bijv. 'Sprint 50'); de code als er geen naam is."""
    return omschrijving_van(plaats) or str(plaats)

# Opmaak in de tabel (JavaScript voor AgGrid)
UREN = JsCode(
    "function(p) { return (p.value == null || p.value == 0) ? '' : "
    "p.value.toFixed(1).replace('.', ','); }"
)
ACHTERSTAND_STIJL = JsCode(
    "function(p) { if (p.value > 0) { return {backgroundColor: '#f8d7da', color: '#842029', "
    "fontWeight: 'bold'}; } return null; }"
)
# Gereed gemelde regel: hele regel lichtgrijs met grijze tekst
RIJ_STIJL = JsCode(
    "function(p) { var s = {background: '#ffffff', cursor: 'pointer'}; "
    "if (p.data._gereed) { s.background = '#eeeeee'; s.color = '#888888'; } "
    "if (p.data._lijn) { s.borderBottom = '3px solid #333'; } return s; }"
)
# Artikelnummer: blauw onderstreept (aanklikbaar); gereed gemeld: grijs doorgestreept
STATUS_PIL = pil_renderer(PIL_STATUS, twee_regels=True)
PRIO_PIL = pil_renderer(PIL_PRIO)
OVERGESLAGEN_PIL = pil_renderer({}, standaard=PIL_ROOD)
ARTIKEL_STIJL = JsCode(
    "function(p) { if (p.data && p.data._gereed) { return {color: '#888888', "
    "textDecoration: 'line-through', fontWeight: '500'}; } "
    "if (p.data && p.data._achterstand) { return {backgroundColor: '#f8d7da', "
    "color: '#842029', textDecoration: 'underline', fontWeight: '600'}; } "
    "return {color: '#1a4fa3', textDecoration: 'underline', fontWeight: '500'}; }"
)

if "planning_teller" not in st.session_state:
    st.session_state.planning_teller = 0

pagina_kop("paginas/planning.py")

# Meldingen na starten, stoppen of afkeur
if st.session_state.get("melding_planning"):
    st.success(st.session_state.pop("melding_planning"))

# Na "Is de order gereed? Ja": afkeurscherm openen
if st.session_state.get("open_afkeur"):
    open_afkeur(**st.session_state.pop("open_afkeur"))

# Open venster (afkeur of order starten/stoppen) bij elke keer laden opnieuw tekenen,
# zodat het open blijft met alles wat al is ingevuld, ook als de pagina helemaal
# opnieuw laadt (bijv. na het kiezen van een meetrapport op telefoon of tablet).
venster = venster_van_pagina({AFKEUR, ORDER_ACTIE})
if venster:
    naam, gegevens = venster
    if naam == AFKEUR:
        afkeur_popup(
            gegevens["productieordernr"],
            gegevens["artikelnummer"],
            bewerkingsplaats=gegevens["bewerkingsplaats"],
            start_machine=gegevens["machine"],
            start_operator=gegevens["operator"],
            start_gereed=True,
        )
    else:
        order_actie(**gegevens)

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

# Overgeslagen stappen per productieorder (rode pil op elke bewerking van die order)
try:
    overgeslagen_van = overgeslagen_in_planning(planning)
except Exception:
    overgeslagen_van = {}

# Gegevens goed zetten
planning["plaats"] = planning["plaats"].map(juiste_plaats)

# Prio 1-2-3 per machine (voorraad op of onder minimum, of vastgezet door de beheerder)
voorraad_data, _ = laad_gegevens("voorraad")
prio_van = prio_per_bewerking(
    rijen_per_machine(planning, voorraad_data, laad_handmatige_prio())
)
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
# Gekomen via Order starten / Order stoppen op het Dashboard: groep en machine staan al goed
keuze = st.session_state.pop("planning_keuze", None)
if keuze:
    st.session_state.planning_groep = keuze["groep"]
    st.session_state.planning_machine = keuze["plaats"]
    actie = "starten" if keuze.get("actie") == "starten" else "stoppen"
    st.info(
        f"Order {actie} op {keuze['machine']}: tik op de regel van de order.",
        icon=":material/touch_app:",
    )

groep_kolom, plaats_kolom, zoek_kolom = st.columns([1, 1, 2])
with groep_kolom:
    groep_opties = [f"{letter} - {naam}" for letter, naam in GROEP_NAMEN.items()]
    gekozen_groep = st.selectbox(
        "Machinegroep",
        ["Alle machinegroepen"] + groep_opties + ["Zonder groep"],
        key="planning_groep",
    )
if gekozen_groep != "Alle machinegroepen":
    planning = planning[planning["groep"] == gekozen_groep]

with plaats_kolom:
    plaatsen = set(planning["plaats"].unique())
    # Gekozen machine blijft in de lijst, ook als er (nu) niets op gepland staat,
    # zolang hij bij de gekozen groep hoort; anders terug naar alle machines
    vorige = st.session_state.get("planning_machine")
    if vorige not in (None, "Alle machines"):
        if gekozen_groep in ("Alle machinegroepen", groepnaam_van(vorige)):
            plaatsen.add(vorige)
        elif vorige not in plaatsen:
            st.session_state.planning_machine = "Alle machines"
    plaatsen = sorted(plaatsen, key=volgorde_van)
    gekozen_plaats = st.selectbox(
        "Machine",
        ["Alle machines"] + list(plaatsen),
        format_func=lambda plaats: plaats if plaats == "Alle machines" else machinenaam(plaats),
        key="planning_machine",
    )
if gekozen_plaats != "Alle machines":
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


def planning_capa(b):
    """Capaciteit voor de planning. Een reservemachine (zoals Sprint 50) telt
    met 0 uur: alles wat erop gepland staat, is extra bovenop de vaste machines."""
    return 0 if b.get("reserve") else b["week_capa"]


reserve_plaatsen = {b["plaats"] for b in BEWERKINGSPLAATSEN if b.get("reserve")}

if gekozen_groep == "Alle machinegroepen":
    rij_kolom = "groep"
    rij_naam = "Machinegroep"
    capaciteit = {}
    for b in BEWERKINGSPLAATSEN:
        naam = groepnaam_van(b["plaats"])
        capaciteit[naam] = capaciteit.get(naam, 0) + planning_capa(b)
    extra_rijen = [naam for naam, capa in capaciteit.items() if capa > 0]
    sorteer = lambda naam: naam
    toon_naam = lambda naam: naam
else:
    rij_kolom = "plaats"
    rij_naam = "Machine"
    capaciteit = {b["plaats"]: planning_capa(b) for b in BEWERKINGSPLAATSEN}
    extra_rijen = [
        plaats
        for plaats, capa in capaciteit.items()
        if (capa > 0 or plaats in reserve_plaatsen)
        and groepnaam_van(plaats) == gekozen_groep
        and gekozen_plaats in ("Alle machines", plaats)
    ]
    sorteer = volgorde_van
    toon_naam = machinenaam

uren_per_week = (
    planning[planning["weekkolom"].isin(capa_weken)]
    .groupby([rij_kolom, "weekkolom"])["uren"]
    .sum()
    .unstack("weekkolom")
)
rijen = sorted(set(uren_per_week.index) | set(extra_rijen), key=sorteer)
uren_per_week = uren_per_week.reindex(index=rijen, columns=capa_weken).fillna(0)

# Capaciteit die overblijft na storing en onderhoud (per rij en per week)
stilstanden = laad_stilstanden()
week_code_van = dict(zip(komende_labels, komende_weken))


def plaatsen_van_rij(rij):
    if rij_kolom == "groep":
        return [b for b in BEWERKINGSPLAATSEN if groepnaam_van(b["plaats"]) == rij]
    return [b for b in BEWERKINGSPLAATSEN if b["plaats"] == rij]


def beschikbare_capa(rij, week):
    code = week_code_van.get(week)
    if code is None:
        return capaciteit.get(rij, 0)
    return sum(
        planning_capa(b) * beschikbaar_deel(b["plaats"], code, stilstanden)
        for b in plaatsen_van_rij(rij)
        if planning_capa(b) > 0
    )


def capaciteit_html():
    stijl = """
    <style>
    .capa-schuif { overflow-x: auto; -webkit-overflow-scrolling: touch; }
    .capa { border-collapse: collapse; width: 100%; font-size: 14px; background: #ffffff; }
    .capa th, .capa td { border: 1px solid #dcdfe3; padding: 6px 8px; text-align: center; }
    .capa th { background: #f6f7f9; font-weight: 600; white-space: nowrap; }
    .capa td.naam { text-align: left; font-weight: 600; white-space: nowrap; }
    .capa .pct { font-size: 12px; }
    .capa .rood { background: #f8d7da; color: #842029; font-weight: bold; }
    .capa .geel { background: #fff3cd; }
    .capa .groen { background: #d1e7dd; }
    .capa .grijs { background: #e9ecef; color: #6c757d; }
    .capa .stil { font-size: 11px; display: block; }
    </style>
    """
    kop = f"<th>{rij_naam}</th><th>Capaciteit/week</th>"
    for week in capa_weken:
        kop += f"<th>{html.escape(week)}</th>"

    regels = ""
    for rij in rijen:
        capa = capaciteit.get(rij, 0)
        cellen = f"<td class='naam'>{html.escape(toon_naam(rij))}</td>"
        if rij_kolom == "plaats" and rij in reserve_plaatsen:
            cellen += "<td><i>reserve</i></td>"
        else:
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
                beschikbaar = beschikbare_capa(rij, week)
                if beschikbaar < 0.05:
                    # Machine staat de hele week stil
                    tekst = f"{uren:.1f} u<br>" if uren > 0 else ""
                    cellen += (
                        f"<td class='grijs'>{tekst}"
                        "<span class='stil'>🔧 machine stil</span></td>"
                    )
                    continue
                pct = uren / beschikbaar * 100
                if pct > 100:
                    klasse = "rood"
                elif pct >= 85:
                    klasse = "geel"
                else:
                    klasse = "groen"
                stil_tekst = ""
                if beschikbaar < capa - 0.05:
                    stil_tekst = (
                        f"<span class='stil'>🔧 {beschikbaar:.0f} u beschikbaar</span>"
                    )
                cellen += (
                    f"<td class='{klasse}'>{uren:.1f} u<br>"
                    f"<span class='pct'>{pct:.0f}%</span>{stil_tekst}</td>"
                )
            else:
                cellen += f"<td>{uren:.1f} u</td>" if uren > 0 else "<td></td>"
        regels += f"<tr>{cellen}</tr>"

    return (
        f"{stijl}<div class='capa-schuif'><table class='capa'>"
        f"<tr>{kop}</tr>{regels}</table></div>"
    )


with capaciteit_vak:
    st.subheader("Capaciteit per week")
    stil_nu, stil_fout = stilstand_nu()
    if stil_fout:
        st.warning(stil_fout)
    regels = []
    for soort, status, tekst in [
        ("Storing", STORING, "Nu in storing"),
        ("Onderhoud", ONDERHOUD, "Nu in onderhoud"),
    ]:
        stil_plaatsen, stil_machines = stil_nu[soort]
        losse = sorted(m for m in stil_machines if m not in stil_plaatsen)
        delen = [machinenaam(p) for p in sorted(stil_plaatsen, key=volgorde_van)] + [
            f"{m} (één machine)" for m in losse
        ]
        if delen:
            # Machines als pil in de kleur van de status (zoals in de tabel)
            regels.append(
                f"<div style='margin:2px 0'><b>{tekst}:</b> "
                + "".join(pil_html(deel, PIL_STATUS[status]) for deel in delen)
                + "</div>"
            )
    if regels:
        st.html("".join(regels))
    elif not stil_fout:
        st.caption("Er staat nu geen machine stil door storing of onderhoud.")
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
    "app_status_tekst",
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


def gekozen_regel(selectie):
    """De aangeklikte regel als woordenboek (of None)."""
    if selectie is None:
        return None
    if isinstance(selectie, pd.DataFrame):
        return None if selectie.empty else selectie.iloc[0].to_dict()
    if isinstance(selectie, list) and selectie:
        return selectie[0]
    return None


# Per machinegroep een eigen blok
for groep in tabel["groep"].unique():
    deel = tabel[tabel["groep"] == groep].reset_index(drop=True)
    totaal_uren = deel[week_kolommen].sum().sum()

    # Gegevens voor de tabel
    orders = deel["productienummer"].map(_order_netjes)
    overgeslagen = orders.map(lambda nr: overgeslagen_van.get(nr, []))
    grid = pd.DataFrame(
        {
            # Gepland staat niet in de planning (wel op de Voorraadpagina)
            # Gestopt met het aantal gemaakt, bijv. 'Gestopt 120/500'
            "status": deel["app_status_tekst"].where(deel["app_status"] != GEPLAND, ""),
            "overgeslagen": overgeslagen.map(
                lambda p: "" if not p else p[0] + (f" +{len(p) - 1}" if len(p) > 1 else "")
            ),
            "_overgeslagen_uitleg": overgeslagen.map(
                lambda p: "Overgeslagen stap: " + ", ".join(p) if p else ""
            ),
            "prio": [
                prio_tekst(prio_van.get(_sleutel(nr, plaats)))
                for nr, plaats in zip(deel["productienummer"], deel["plaats"])
            ],
            "artikel": deel["artikel"].astype(str),
            "productienr": deel["productienummer"].astype(str),
            "omschrijving": deel["omschrijving"],
            "machine": deel["plaats"].map(machinenaam),
            "plaats": deel["plaats"],
            "start": deel["start_volgend"],
        }
    )
    week_sleutels = {}
    for i, kolom in enumerate(week_kolommen):
        sleutel = f"wk{i}"
        grid[sleutel] = deel[kolom].round(1)
        week_sleutels[sleutel] = kolom
    # Dikke lijn onder de laatste regel van elke bewerkingsplaats
    grid["_lijn"] = grid["plaats"] != grid["plaats"].shift(-1)
    # Gereed gemelde bewerkingen grijs en doorgestreept
    grid["_gereed"] = grid["status"] == GEREED
    # Een gereed gemelde bewerking krijgt geen prio
    grid.loc[grid["_gereed"], "prio"] = ""
    # Bewerking met achterstand: vakje van het artikelnummer rood
    grid["_achterstand"] = deel["Achterstand"] > 0

    opties = GridOptionsBuilder.from_dataframe(grid)
    opties.configure_default_column(
        sortable=False, resizable=True, filter=False, suppressSizeToFit=True
    )
    opties.configure_selection("single", use_checkbox=False)
    # Artikelnummer staat vast links: blijft zichtbaar als je opzij schuift
    opties.configure_column(
        "artikel",
        header_name="Artikelnummer",
        width=160,
        minWidth=160,
        pinned="left",
        cellStyle=ARTIKEL_STIJL,
    )
    opties.configure_column(
        "status", header_name="Status", width=96, minWidth=96, cellRenderer=STATUS_PIL
    )
    # Zo smal mogelijk: rode pil met de overgeslagen stap (bijv. BR001)
    opties.configure_column(
        "overgeslagen",
        header_name="⚠",
        headerTooltip="Overgeslagen stap in deze order",
        tooltipField="_overgeslagen_uitleg",
        width=82,
        minWidth=82,
        cellRenderer=OVERGESLAGEN_PIL,
    )
    opties.configure_column("_overgeslagen_uitleg", hide=True)
    opties.configure_column(
        "prio", header_name="Prio", width=78, minWidth=78, cellRenderer=PRIO_PIL
    )
    opties.configure_column("productienr", header_name="Productienr", width=110, minWidth=110)
    opties.configure_column(
        "omschrijving",
        header_name="Omschrijving",
        flex=1,
        minWidth=240,
        suppressSizeToFit=False,
    )
    opties.configure_column("machine", header_name="Machine", width=140, minWidth=140)
    opties.configure_column("plaats", hide=True)
    opties.configure_column("start", header_name="Start volgend", width=115, minWidth=115)
    for sleutel, label in week_sleutels.items():
        cel_stijl = None
        if label == huidige_label:
            cel_stijl = {"backgroundColor": "#fff8e1"}
        elif label == "Achterstand":
            cel_stijl = ACHTERSTAND_STIJL
        opties.configure_column(
            sleutel,
            header_name=label,
            width=95,
            minWidth=95,
            type=["numericColumn"],
            valueFormatter=UREN,
            cellStyle=cel_stijl,
        )
    opties.configure_column("_lijn", hide=True)
    opties.configure_column("_gereed", hide=True)
    opties.configure_column("_achterstand", hide=True)
    opties.configure_grid_options(
        getRowStyle=RIJ_STIJL,
        suppressCellFocus=True,
        rowHeight=RIJ_HOOGTE,
        alwaysShowHorizontalScroll=True,
        tooltipShowDelay=200,
    )

    st.subheader(f"{groep}  ·  {totaal_uren:.1f} uur")

    antwoord = AgGrid(
        grid,
        gridOptions=opties.build(),
        height=min(56 + RIJ_HOOGTE * len(grid), 600),
        update_mode=GridUpdateMode.SELECTION_CHANGED,
        columns_auto_size_mode=ColumnsAutoSizeMode.NO_AUTOSIZE,
        fit_columns_on_grid_load=False,
        allow_unsafe_jscode=True,
        theme="streamlit",
        custom_css=TABEL_CSS,
        key=f"planning_grid_{groep}_{st.session_state.planning_teller}",
    )

    # Klik op een regel: venster voor starten/stoppen openen
    # (bij een gereed gemelde regel kan de beheerder daar de gereedmelding verwijderen)
    regel = gekozen_regel(antwoord.selected_rows)
    if regel and not venster:
        st.session_state.planning_teller += 1
        gegevens = {
            "productieordernr": regel["productienr"],
            "artikelnummer": regel["artikel"],
            "plaats": regel["plaats"],
            "gereed": regel.get("status") == GEREED,
        }
        open_order_actie(**gegevens)
        venster = (ORDER_ACTIE, gegevens)
        order_actie(**gegevens)

# Na opslaan/starten/stoppen: terug naar het blok van de machinegroep van die order
# (anders springt het beeld soms naar een andere groep, bijv. Frezen)
scroll_plaats = st.session_state.pop("planning_scroll", None)
if scroll_plaats and not venster:
    doel = groepnaam_van(juiste_plaats(scroll_plaats))
    html_component(
        f"""
        <script>
        const doel = {doel!r};
        function naarGroep() {{
            const kop = [...window.parent.document.querySelectorAll("h3")]
                .find(h => h.innerText.trim().startsWith(doel));
            if (kop) kop.scrollIntoView({{block: "start"}});
        }}
        // Een paar keer, omdat de tabellen even nodig hebben om op te bouwen
        [300, 1000, 2000].forEach(ms => setTimeout(naarGroep, ms));
        </script>
        """,
        height=0,
    )