import datetime as dt
import re

import pandas as pd
import streamlit as st
from st_keyup import st_keyup

from streamlit.components.v1 import html as html_component

from components.afkeur_popup import AFKEUR, gereed_venster, open_afkeur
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
from utils.plek_orders import PARK_VERTANDEN, PLEK_STATUSSEN, duur_tekst, plek_sinds_per_order
from utils.prio import klaar_volgorde, laad_handmatige_prio, prio_per_bewerking, prio_tekst, rijen_per_machine
from utils.status import (
    GEPLAND,
    GEREED,
    ONDERHOUD,
    STORING,
    _order_netjes,
    _plaatsingen,
    _sleutel,
    beschikbaar_deel,
    laad_stilstanden,
    overgeslagen_in_planning,
    status_per_bewerking,
    stilstand_nu,
)
from utils import kaart_stijl as ks
from utils.planning_kaarten import LAMP_UITLEG, capaciteit_kaart, machine_lamp, order_tegel
from utils.startscherm import GROEP_SOORT, soort_van
from utils.tabel_stijl import PIL_STATUS, pil_html
from utils.menu import pagina_kop
from utils.week_schuiven import achterstand_zonder_gereed, schuif_uren

AANTAL_WEKEN_VOORUIT = 6
PIL_MELDING = ("#fdecd8", "#9a4d00")  # oranje: melding, machine draait door


def machinenaam(plaats):
    """Machinenaam van een bewerkingsplaats (bijv. 'Sprint 50'); de code als er geen naam is."""
    return omschrijving_van(plaats) or str(plaats)


def veilige_sleutel(tekst):
    """Tekst die als sleutel van een Streamlit-onderdeel (en CSS-klasse) kan."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(tekst))


ks.pagina_stijl()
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
        # Wassen: kort venster (aantal en operator); anders het afkeurvenster
        gereed_venster(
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
        "Tik op een order om hem te starten of te stoppen."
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
planning = achterstand_zonder_gereed(planning, huidige_week)
# Uren die niet in een week passen naar een eerdere week halen
planning, geschoven = schuif_uren(planning, huidige_week)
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


def capaciteit_kaarten():
    """Per machinegroep (of machine) een kaart met tekening en een balk per week."""
    kaarten = ""
    for rij in rijen:
        capa = capaciteit.get(rij, 0)
        reserve = rij_kolom == "plaats" and rij in reserve_plaatsen
        weken = []
        for week in komende_labels:
            uren = uren_per_week.loc[rij, week]
            nu = week == huidige_label
            if capa > 0:
                beschikbaar = beschikbare_capa(rij, week)
                if beschikbaar < 0.05:
                    weken.append((week, uren, None, True, nu))  # machine de hele week stil
                else:
                    weken.append((week, uren, uren / beschikbaar * 100, False, nu))
            else:
                weken.append((week, uren, None, False, nu))
        if rij_kolom == "groep":
            soort = GROEP_SOORT.get(str(rij)[:1], "draaien")
        else:
            soort = soort_van(rij)
        kaarten += capaciteit_kaart(
            toon_naam(rij), soort, capa, reserve, uren_per_week.loc[rij, "Achterstand"], weken
        )
    return f"<div class='ks-raster'>{kaarten}</div>"


with capaciteit_vak:
    st.subheader("Capaciteit per week")
    st.html(ks.legenda([
        (ks.GROEN, "onder 85%"), (ks.ORANJE, "85–100%"),
        (ks.ROOD, "vol of achterstand"), (ks.GRIJS, "machine stil"),
    ]))
    stil_nu, stil_fout = stilstand_nu()
    if stil_fout:
        st.warning(stil_fout)
    regels = []
    for soort, kleur, tekst in [
        ("Storing", PIL_STATUS[STORING], "Nu in storing"),
        ("Onderhoud", PIL_STATUS[ONDERHOUD], "Nu in onderhoud"),
        ("Melding", PIL_MELDING, "Melding, draait door"),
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
                + "".join(pil_html(deel, kleur) for deel in delen)
                + "</div>"
            )
    if regels:
        st.html("".join(regels))
    elif not stil_fout:
        st.caption("Er staat nu geen machine stil door storing of onderhoud en er zijn geen meldingen.")
    if rijen:
        st.html(capaciteit_kaarten())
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
if "app_status_tekst" in planning.columns and "app_status_tekst" not in sleutels:
    sleutels.insert(sleutels.index("app_status") + 1, "app_status_tekst")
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


klaar_sinds = {
    _order_netjes(order): tijd for order, tijd in plek_sinds_per_order(_plaatsingen()).items()
}


VERTANDEN_GROEP = "D - Vertanden"


def klaar_tekst(rij):
    """Tekst op de pil als het materiaal op de parkeerplaats vertanden ligt, met hoe lang al."""
    duur = duur_tekst(klaar_sinds.get(_order_netjes(rij["productienummer"])), dt.datetime.now(dt.timezone.utc))
    return "Materiaal ligt klaar" + (f" · {duur}" if duur else "")


def teken_tegel(rij, plaats, voorvoegsel="", extra=""):
    """Tegel van één bewerking (tik = venster Order starten/stoppen). voorvoegsel: eigen sleutel in de lijst
    'Klaar om te vertanden'; extra: tekst achter de omschrijving."""
    global venster
    nr = _order_netjes(rij["productienummer"])
    status = rij["app_status"] if rij["app_status"] != GEPLAND else ""
    if not status and rij.get("app_status_tekst") in PLEK_STATUSSEN:
        status = rij["app_status_tekst"]  # plekstatus van de plattegrond
    gegevens_tegel = {
        "artikel": str(rij["artikel"]),
        "productienr": str(rij["productienummer"]),
        "omschrijving": f"{rij['omschrijving']} · {extra}" if extra else rij["omschrijving"],
        "status": status,
        # Tekst op de pil; bijv. 'Gestopt 120/500' als de planning die meegeeft
        "status_tekst": klaar_tekst(rij) if status == PARK_VERTANDEN else (rij.get("app_status_tekst") if status else ""),
        "prio": prio_tekst(prio_van.get(_sleutel(rij["productienummer"], plaats))),
        "overgeslagen": overgeslagen_van.get(nr, []),
        "start": rij["start_volgend"],
        "achterstand": rij["Achterstand"],
    }
    schuif = geschoven.get((plaats, str(rij["productienummer"]), str(rij["artikel"])), {})
    gegevens_tegel["naar_voren"] = [
        (week_label(week), uren) for week, uren in sorted(schuif.get("naar_voren", {}).items())
    ]
    gegevens_tegel["te_laat"] = schuif.get("te_laat", 0)
    tegel = order_tegel(
        gegevens_tegel,
        [(kolom, rij[kolom]) for kolom in week_volgorde if kolom != "Achterstand"],
        huidige_label,
    )
    sleutel = veilige_sleutel(f"{voorvoegsel}{plaats}_{rij['productienummer']}_{rij['artikel']}")
    # Tik op een tegel: venster voor starten/stoppen openen
    # (bij een gereed gemelde regel kan de beheerder daar de gereedmelding verwijderen)
    if ks.klik_tegel(sleutel, tegel) and not venster:
        gegevens = {
            "productieordernr": str(rij["productienummer"]),
            "artikelnummer": str(rij["artikel"]),
            "plaats": plaats,
            "gereed": status == GEREED,
        }
        open_order_actie(**gegevens)
        venster = (ORDER_ACTIE, gegevens)
        order_actie(**gegevens)


# Per machinegroep een blok, daarin per machine een kaart met een tegel per bewerking
for groep in tabel["groep"].unique():
    deel = tabel[tabel["groep"] == groep].reset_index(drop=True)
    totaal_uren = deel[week_kolommen].sum().sum()
    st.subheader(f"{groep}  ·  {ks.getal(totaal_uren)} uur")

    if groep == VERTANDEN_GROEP:
        klaar = deel[(deel["app_status"] == GEPLAND) & (deel["app_status_tekst"] == PARK_VERTANDEN)]
        if not klaar.empty:
            volgorde = klaar_volgorde(
                [{"artikel": r["artikel"], "achterstand": r["Achterstand"], "start": pd.to_datetime(r["start_volgend"], format="%d-%m-%Y", errors="coerce"), "i": i}
                 for i, r in klaar.iterrows()],
                voorraad_data,
            )
            with st.container(key="ks_kaart_m_klaar_vertanden"):
                st.html(ks.kaartkop(
                    "Klaar om te vertanden",
                    f"{len(volgorde)} orders met materiaal op de parkeerplaats · achterstand eerst",
                    klein=True,
                ))
                for regel in volgorde:
                    rij = klaar.loc[regel["i"]]
                    teken_tegel(rij, rij["plaats"], "klaar_", machinenaam(rij["plaats"]))

    for plaats in deel["plaats"].unique():
        regels = deel[deel["plaats"] == plaats]
        melding_plaatsen, melding_machines = stil_nu["Melding"]
        lamp = machine_lamp(
            regels["app_status"], plaats in melding_plaatsen or plaats in melding_machines
        )
        uren_machine = regels[week_kolommen].sum().sum()
        with st.container(key=f"ks_kaart_m_{veilige_sleutel(plaats)}"):
            st.html(ks.kaartkop(
                machinenaam(plaats),
                f"{ks.getal(uren_machine)} u gepland · {LAMP_UITLEG[lamp]}",
                ks.machine_plaatje(soort_van(plaats), lamp),
                klein=True,
            ))
            for _, rij in regels.iterrows():
                teken_tegel(rij, plaats)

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