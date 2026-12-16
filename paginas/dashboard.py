import datetime as dt
import html

import pandas as pd
import streamlit as st

from components.overgeslagen_lijst import alle_overgeslagen, binnen
from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, juiste_plaats
from utils.controle import bereken_bevindingen
from utils.opslag import ONTHOUDEN, data_versie, laad_gegevens
from utils.pce import AMS, bereken_pce, kleur_pce, toon_dagen, toon_pce
from utils.overgeslagen import voeg_routes_samen
from utils.pce_route import (
    bereken_routes,
    geplande_plaatsen,
    in_periode,
    plek_duren,
    productie_gereed_datums,
    routes_html,
    splits_compleet,
    totaal_pce,
)
from utils.vrije_dagen import laad_vrije_dagen
from utils.status import GEPLAND, GEREED, GESTOPT, IN_PRODUCTIE, _haal_tabel, status_per_bewerking
from utils import kaart_stijl as ks
from utils import stelling_opslag
from utils.menu import pagina_kop

ks.pagina_stijl()
pagina_kop("paginas/dashboard.py")

# Hoeveel tegels er naast elkaar passen (meer = smaller)
TEGELS_PER_RIJ = 6
ROOD = "#D0323A"
ORANJE_TEKST = "#a35a00"
STILSTAND_ONGEPLAND_KLEUR = "#a32d2d"
STILSTAND_GEPLAND_KLEUR = "#185fa5"

# PCE-tegel: over hoeveel dagen (zelfde als "Laatste maand" op de PCE-pagina)
PCE_DAGEN = 30
PCE_BUFFER_DAGEN = 90

# Benutting: zelfde kleurgrenzen als op de Benutting-pagina
BENUT_GROEN_VANAF = 80
BENUT_ORANJE_VANAF = 50

is_beheerder = st.session_state.get("is_beheerder", False)

# Opmaak: een onzichtbare knop ligt over de hele tegel heen.
# De namen "tegel_..." en "knop_..." kiezen we zelf, zodat dit altijd werkt.
st.html(
    f"""
    <style>
    [class*="st-key-tegel_"] {{
        position: relative;
    }}
    [class*="st-key-knop_"] {{
        position: absolute !important;
        inset: 0 !important;
        z-index: 5;
        margin: 0 !important;
        width: 100% !important;
        height: 100% !important;
    }}
    [class*="st-key-knop_"] div,
    [class*="st-key-knop_"] button {{
        width: 100% !important;
        height: 100% !important;
        min-height: 0 !important;
    }}
    [class*="st-key-knop_"] button {{
        opacity: 0;
        cursor: pointer;
    }}
    [class*="st-key-tegel_"]:hover .dg-tegel {{
        box-shadow: 0 3px 10px rgba(0,0,0,0.12);
    }}
    </style>
    """
)


# =====================================================================
# Hulpfuncties
# =====================================================================

def getal(waarde):
    """Zet een waarde om naar een getal; lukt dat niet, dan 0."""
    if waarde is None:
        return 0.0
    if isinstance(waarde, (int, float)):
        if isinstance(waarde, float) and pd.isna(waarde):
            return 0.0
        return float(waarde)
    tekst = str(waarde).replace("€", "").replace(" ", "").strip()
    if tekst == "":
        return 0.0
    # Nederlandse notatie: 1.234,56 -> 1234.56
    if "," in tekst:
        tekst = tekst.replace(".", "").replace(",", ".")
    try:
        return float(tekst)
    except ValueError:
        return 0.0


def als_lijst(data):
    """Zorgt dat we altijd een lijst hebben (ook als er nog niets is geïmporteerd)."""
    if isinstance(data, list):
        return data
    return []


def toon_procent(p):
    return f"{p:.1f}".replace(".", ",") + "%"


def toon_euro(bedrag):
    tekst = f"{bedrag:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"€ {tekst}"


def toon_stilstand(dagen):
    tekst = f"{dagen:.1f}".replace(".", ",")
    return f"{tekst} dag" if tekst == "1,0" else f"{tekst} dagen"


def kleur_benutting(p):
    if p is None:
        return ks.GRIJS
    if p >= BENUT_GROEN_VANAF:
        return ks.GROEN
    if p >= BENUT_ORANJE_VANAF:
        return ks.ORANJE
    return ks.ROOD


def kleur_afkeur(p):
    if p < 5:
        return ks.GROEN
    if p < 10:
        return ks.ORANJE
    return ks.ROOD


def tegel(titel, waarde, kleur=ks.INKT, regel1="", regel1_kleur="#555", regel2=""):
    """Tegel in de nieuwe stijl (witte kaart, rand in de kleur van het getal)."""
    extra = ""
    if regel1:
        extra += f"<div style='font-size:13px; color:{regel1_kleur}'>{html.escape(regel1)}</div>"
    if regel2:
        extra += f"<div style='font-size:11px; color:#888'>{html.escape(regel2)}</div>"
    return (
        f"<div class='dg-tegel ks-teller' style='border-color:{kleur}; height:100%; "
        "box-sizing:border-box; transition:box-shadow 0.15s'>"
        f"<div style='font-size:13px; font-weight:700; color:{ks.INKT}'>{html.escape(titel)}</div>"
        f"<div class='ks-groot' style='color:{kleur}'>{waarde}</div>"
        f"{extra}</div>"
    )


def toon_tegel(naam, tegel_html, pagina):
    """Klikbare tegel: een onzichtbare knop over de tegel opent de pagina.
    Zonder pagina (None) is het een gewone tegel die alleen cijfers toont."""
    if pagina is None:
        st.html(tegel_html)
        return
    with st.container(key=f"tegel_{naam}"):
        st.html(tegel_html)
        if st.button(naam, key=f"knop_{naam}"):
            st.switch_page(pagina)


# =====================================================================
# Zware berekeningen: 5 minuten onthouden
# =====================================================================

@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def pce_per_order(vandaag, dagen, versie):
    """
    PCE per order voor de laatste 'dagen' dagen, plus extra dagen ervoor, zodat orders
    die eerder begonnen ook hun eerste bewerkingen hebben.
    'vandaag' is alleen de datum (bijv. 2026-11-26), zodat de vraag de hele dag hetzelfde
    is en het antwoord onthouden kan worden. De PCE-tegel en "PCE per route" (1 maand)
    gebruiken dezelfde uitkomst, zodat die maar één keer wordt uitgerekend.
    'versie' (data_versie): na een wijziging in de app wordt opnieuw gerekend.
    """
    begin_vandaag = dt.datetime.combine(
        dt.date.fromisoformat(vandaag), dt.time(0, 0), tzinfo=dt.timezone.utc
    )
    vanaf = (begin_vandaag - dt.timedelta(days=dagen + PCE_BUFFER_DAGEN)).isoformat()
    return bereken_pce(vanaf, laad_vrije_dagen())


def pce_cijfers(vandaag):
    """
    PCE-cijfers voor de tegel over de laatste maand.
    Geeft None terug als er de laatste maand geen orders waren.
    """
    nu = dt.datetime.now(AMS).replace(tzinfo=None)
    periode_start = nu - dt.timedelta(days=PCE_DAGEN)
    per_order = pce_per_order(vandaag, PCE_DAGEN, data_versie())
    in_periode = [po for po in per_order.values() if po["laatste_stop"] >= periode_start]
    if not in_periode:
        return None

    tot_bew = sum(po["bewerking"] for po in in_periode)
    tot_door = sum(po["wacht"] + po["op_machine"] + po["voorloop"] for po in in_periode)
    return {
        "pce": tot_bew / tot_door * 100 if tot_door > 0 else None,
        "wacht": sum(po["wacht"] for po in in_periode) / len(in_periode),
        "aantal": len(in_periode),
    }


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def route_cijfers(vandaag, dagen, versie):
    """PCE per route over de laatste 'dagen' dagen (zie utils/pce_route.py)."""
    nu = dt.datetime.now(AMS).replace(tzinfo=None)
    per_order = pce_per_order(vandaag, dagen, versie)
    gereed = productie_gereed_datums()
    # Alleen complete orders: alle geplande bewerkingen en Inboeken ingevuld
    bewaarde_routes, _ = laad_gegevens("routes")
    weekbezetting, _ = laad_gegevens("weekbezetting")
    gepland = geplande_plaatsen(voeg_routes_samen(bewaarde_routes, weekbezetting))
    compleet, niet_compleet = splits_compleet(in_periode(per_order, dagen, nu), gepland, gereed)
    vrije_dagen = laad_vrije_dagen()
    # Hoe lang de orders op de parkeerplaatsen stonden (plaatsingen van de laatste 90 dagen)
    duren = plek_duren(stelling_opslag.historie(), vrije_dagen)
    return bereken_routes(compleet, gereed, vrije_dagen, duren), niet_compleet


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def controle_cijfers(versie):
    """Aantal bevindingen en hoeveel daarvan rood zijn."""
    bevindingen = bereken_bevindingen()
    aantal = len(bevindingen)
    aantal_rood = sum(1 for b in bevindingen if b.get("rood"))
    return aantal, aantal_rood


@st.cache_data(ttl=60, show_spinner=False)
def stilstand_cijfers(_supabase):
    """
    Stilstand dit jaar in dagen, net als op de pagina Storingen.
    Geeft per soort (Storing = ongepland, Onderhoud = gepland) [dagen, aantal meldingen].
    1 minuut onthouden, zodat een nieuwe melding snel zichtbaar is.
    """
    rijen = (
        _supabase.table("storingen")
        .select("soort, start_tijd, eind_tijd")
        .execute()
        .data
        or []
    )
    nu = dt.datetime.now(AMS)
    jaar_start = nu.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    uitkomst = {"Storing": [0.0, 0], "Onderhoud": [0.0, 0]}
    for r in rijen:
        soort = r.get("soort")
        if soort not in uitkomst or not r.get("start_tijd"):
            continue
        start = pd.to_datetime(r["start_tijd"], utc=True).tz_convert(AMS)
        if r.get("eind_tijd"):
            eind = pd.to_datetime(r["eind_tijd"], utc=True).tz_convert(AMS)
            eind = min(eind, nu)
        else:
            eind = nu
        start = max(start, jaar_start)
        dagen = (eind - start).total_seconds() / 86400
        if dagen <= 0:
            continue
        uitkomst[soort][0] += dagen
        uitkomst[soort][1] += 1
    return uitkomst


# =====================================================================
# 1. Orders
# =====================================================================

orders, _ = laad_gegevens("orders")
orders = als_lijst(orders)
tegel_orders = tegel("Productieorders", str(len(orders)), regel1="Openstaande orders")


# =====================================================================
# 2. Voorraad onder minimum
# =====================================================================

voorraad, _ = laad_gegevens("voorraad")
voorraad = als_lijst(voorraad)

onder_minimum = 0
for artikel in voorraad:
    minimum = getal(artikel.get("minimum"))
    vrij = getal(artikel.get("voorraad"))
    if minimum > 0 and vrij < minimum:
        onder_minimum += 1

tegel_voorraad = tegel(
    "Voorraad onder minimum",
    str(onder_minimum),
    kleur=ROOD if onder_minimum > 0 else ks.INKT,
    regel1=f"van {len(voorraad)} artikelen",
)


# =====================================================================
# 3. Productieplanning (status per bewerking)
# =====================================================================

try:
    planning = status_per_bewerking()
    if planning.empty:
        tegel_planning = tegel("Productieplanning", "-", regel1="Geen planning geladen")
    else:
        telling = planning["app_status"].value_counts().to_dict()
        in_productie = telling.get(IN_PRODUCTIE, 0)
        gestopt = telling.get(GESTOPT, 0)
        gepland = telling.get(GEPLAND, 0)
        gereed = telling.get(GEREED, 0)
        tegel_planning = tegel(
            "In productie",
            str(in_productie),
            kleur=ks.GROEN,
            regel1=f"Gestopt: {gestopt}",
            regel1_kleur="#ad1457",  # roze, zoals de pil Gestopt
            regel2=f"Gepland: {gepland} · Gereed: {gereed}",
        )
except Exception:
    tegel_planning = tegel("Productieplanning", "-", regel1="Laden mislukt")


# =====================================================================
# 4. Benutting (laatste geïmporteerde week)
# =====================================================================

try:
    geproduceerd, _ = laad_gegevens("geproduceerd")
    geproduceerd = als_lijst(geproduceerd)

    uren_per_week_plaats = {}
    for regel in geproduceerd:
        week = str(regel.get("jaarWeek") or "").strip()
        if not week or week == "None":
            continue
        plaats = juiste_plaats(regel.get("bewerkingsplaats") or "")
        sleutel = (week, plaats)
        uren_per_week_plaats[sleutel] = uren_per_week_plaats.get(sleutel, 0) + getal(regel.get("uren"))

    weken = sorted({week for week, _ in uren_per_week_plaats})
    if not weken:
        tegel_benutting = tegel("Machinebenutting", "-", regel1="Geen uren geladen")
    else:
        laatste_week = weken[-1]
        totaal_capa = 0.0
        totaal_uren = 0.0
        for b in BEWERKINGSPLAATSEN:
            if b["week_capa"] > 0:
                # Reservemachine: uren tellen mee, capaciteit niet
                if not b.get("reserve"):
                    totaal_capa += b["week_capa"]
                totaal_uren += uren_per_week_plaats.get((laatste_week, b["plaats"]), 0)
        benut_pct = totaal_uren / totaal_capa * 100 if totaal_capa > 0 else None
        uren_tekst = f"{totaal_uren:.0f} van {totaal_capa:.0f} uur"
        tegel_benutting = tegel(
            "Machinebenutting",
            toon_procent(benut_pct) if benut_pct is not None else "-",
            kleur=kleur_benutting(benut_pct),
            regel1=uren_tekst,
            regel2=f"week {laatste_week}",
        )
except Exception:
    tegel_benutting = tegel("Machinebenutting", "-", regel1="Laden mislukt")


# =====================================================================
# 5. Afkeur (alle registraties, zoals op de Afkeur-pagina)
# =====================================================================

try:
    kostprijs_per = {}
    for artikel in voorraad:
        kostprijs_per[str(artikel.get("artikelnummer") or "").strip()] = getal(artikel.get("kostprijs"))

    afkeur_tabel = _haal_tabel("afkeur_registraties")
    registraties = afkeur_tabel.to_dict("records") if not afkeur_tabel.empty else []

    totaal_goed = 0
    totaal_afkeur = 0
    totaal_kosten = 0.0
    for r in registraties:
        afkeur_stuks = int(getal(r.get("totaal_afkeur")))
        goed_stuks = int(getal(r.get("aantal_goed")))
        artikel = str(r.get("artikelnummer") or "").strip()
        totaal_goed += goed_stuks
        totaal_afkeur += afkeur_stuks
        totaal_kosten += afkeur_stuks * kostprijs_per.get(artikel, 0)

    if totaal_goed + totaal_afkeur == 0:
        tegel_afkeur = tegel("Non-conformiteiten", "-", regel1="Nog geen registraties")
    else:
        afkeur_pct = totaal_afkeur / (totaal_goed + totaal_afkeur) * 100
        tegel_afkeur = tegel(
            "Non-conformiteiten",
            toon_procent(afkeur_pct),
            kleur=kleur_afkeur(afkeur_pct),
            regel1=f"{totaal_afkeur} stuks afkeur",
            regel2=f"Kosten {toon_euro(totaal_kosten)}",
        )
except Exception:
    tegel_afkeur = tegel("Non-conformiteiten", "-", regel1="Laden mislukt")


# =====================================================================
# 6. PCE (laatste maand) - onthouden, zie pce_cijfers hierboven
# =====================================================================

try:
    vandaag = dt.datetime.now(AMS).date().isoformat()
    cijfers = pce_cijfers(vandaag)
    if cijfers is None:
        tegel_pce = tegel("PCE", "-", regel1="Geen orders laatste maand")
    else:
        tegel_pce = tegel(
            "PCE",
            toon_pce(cijfers["pce"]),
            kleur=kleur_pce(cijfers["pce"]),
            regel1=f"Gem. wachttijd {toon_dagen(cijfers['wacht'])}",
            regel1_kleur=ORANJE_TEKST,
            regel2=f"{cijfers['aantal']} orders, laatste maand",
        )
except Exception:
    tegel_pce = tegel("PCE", "-", regel1="Laden mislukt")


# =====================================================================
# 7. Stilstand dit jaar (ongepland en gepland) - alleen cijfers, niet klikbaar
# =====================================================================

try:
    stilstand = stilstand_cijfers(st.session_state.supabase)
    ongepland_dagen, ongepland_aantal = stilstand["Storing"]
    gepland_dagen, gepland_aantal = stilstand["Onderhoud"]
    tegel_ongepland = tegel(
        "Ongeplande stilstand",
        toon_stilstand(ongepland_dagen),
        kleur=STILSTAND_ONGEPLAND_KLEUR,
        regel1=f"{ongepland_aantal} meldingen",
        regel2="dit jaar",
    )
    tegel_gepland = tegel(
        "Geplande stilstand",
        toon_stilstand(gepland_dagen),
        kleur=STILSTAND_GEPLAND_KLEUR,
        regel1=f"{gepland_aantal} meldingen",
        regel2="dit jaar",
    )
except Exception:
    tegel_ongepland = tegel("Ongeplande stilstand", "-", regel1="Laden mislukt")
    tegel_gepland = tegel("Geplande stilstand", "-", regel1="Laden mislukt")


# =====================================================================
# Gereedschap testen: tests deze maand en de beste t.o.v. de benchmark
# =====================================================================

try:
    from utils import gereedschap_opslag as gereedschap_op
    from utils.gereedschap_overzicht import dashboard_cijfers

    gt_maand, gt_totaal, gt_beste = dashboard_cijfers(
        gereedschap_op.laad_tests(), dt.date.today()
    )
    tegel_gereedschap = tegel(
        "Gereedschap test", str(gt_maand),
        regel1=gt_beste,
        regel1_kleur="#1a7f37" if gt_beste.startswith("Beste") else "#555",
        regel2=f"tests deze maand · {gt_totaal} totaal",
    )
except Exception:
    tegel_gereedschap = tegel("Gereedschap test", "-", regel1="Laden mislukt")


# =====================================================================
# Overgeslagen stappen (iedereen): groep F niet gestart, order wel verder
# =====================================================================

try:
    ovs_week = len(binnen(alle_overgeslagen(), 7))
    ovs_maand = len(binnen(alle_overgeslagen(), 30))
    if ovs_maand == 0:
        tegel_overgeslagen = tegel(
            "Overgeslagen stappen", "0", kleur=ks.GROEN,
            regel1="Alle stappen gestart", regel2="laatste 30 dagen",
        )
    else:
        tegel_overgeslagen = tegel(
            "Overgeslagen stappen", str(ovs_maand), kleur=ROOD,
            regel1=f"{ovs_week} in de laatste 7 dagen",
            regel1_kleur=ROOD if ovs_week else "#555",
            regel2="laatste 30 dagen (bijv. Wassen)",
        )
except Exception:
    tegel_overgeslagen = tegel("Overgeslagen stappen", "-", regel1="Laden mislukt")


# =====================================================================
# 8. Controle (alleen beheerder) - onthouden, zie controle_cijfers hierboven
# =====================================================================

tegel_controle = None
if is_beheerder:
    try:
        aantal, aantal_rood = controle_cijfers(data_versie())
        if aantal == 0:
            tegel_controle = tegel(
                "Controle", "0", kleur=ks.GROEN, regel1="Alles netjes ingevuld"
            )
        else:
            tegel_controle = tegel(
                "Controle",
                str(aantal),
                kleur=ROOD if aantal_rood > 0 else ORANJE_TEKST,
                regel1=f"waarvan {aantal_rood} rood",
                regel1_kleur=ROOD if aantal_rood > 0 else "#555",
                regel2="Niet (volledig) afgerond",
            )
    except Exception:
        tegel_controle = tegel("Controle", "-", regel1="Laden mislukt")


# =====================================================================
# Tegels tonen (pagina None = niet klikbaar, alleen cijfers)
# =====================================================================

alle_tegels = [
    ("orders", tegel_orders, "paginas/orders.py"),
    ("voorraad", tegel_voorraad, "paginas/voorraad.py"),
    ("planning", tegel_planning, "paginas/planning.py"),
    ("benutting", tegel_benutting, "paginas/benutting.py"),
    ("afkeur", tegel_afkeur, "paginas/afkeur.py"),
    ("pce", tegel_pce, "paginas/pce.py"),
    ("stilstand_ongepland", tegel_ongepland, None),
    ("stilstand_gepland", tegel_gepland, None),
    ("gereedschap", tegel_gereedschap, "paginas/gereedschap.py"),
    ("overgeslagen", tegel_overgeslagen, "paginas/pce.py"),
]
if tegel_controle is not None:
    alle_tegels.append(("controle", tegel_controle, "paginas/beheer.py"))

for begin in range(0, len(alle_tegels), TEGELS_PER_RIJ):
    rij = alle_tegels[begin:begin + TEGELS_PER_RIJ]
    kolommen = st.columns(TEGELS_PER_RIJ)
    for kolom, (naam, tegel_html, pagina) in zip(kolommen, rij):
        with kolom:
            toon_tegel(naam, tegel_html, pagina)

# =====================================================================
# PCE per route: per route de stappen met hun score en de wachttijd ertussen
# =====================================================================

ROUTE_PERIODES = {"1 maand": 30, "3 maanden": 91, "6 maanden": 182}

@st.fragment
def pce_per_route():
    """Een andere periode kiezen laadt alleen dit blok opnieuw, niet het hele dashboard."""
    with st.container(key="ks_kaart_pce_route"):
        _pce_per_route_inhoud()


def _pce_per_route_inhoud():
    st.subheader("PCE per route")
    periode = st.segmented_control(
        "Periode", list(ROUTE_PERIODES), default="1 maand", key="route_periode",
        label_visibility="collapsed",
    ) or "1 maand"
    try:
        vandaag = dt.datetime.now(AMS).date().isoformat()
        routes, niet_compleet = route_cijfers(vandaag, ROUTE_PERIODES[periode], data_versie())
        totaal = totaal_pce(routes)
        aantal_orders = sum(r["orders"] for r in routes.values())
        st.html(
            f"<div style='font-size:14px; margin-bottom:6px'>Totale PCE: "
            f"<b style='font-size:18px; color:{kleur_pce(totaal)}'>{toon_pce(totaal)}</b>"
            f" <span style='color:#888'>· {aantal_orders} orders · laatste {periode}</span></div>"
        )
        st.html(routes_html(routes, kleur_pce, toon_pce, toon_dagen))
        st.caption(
            "PCE van een stap = bewerkingstijd ÷ (wachttijd vóór de stap + tijd op de machine). "
            "Tussen de stappen: gemiddelde wachttijd in werkdagen. "
            "Inboeken = einde laatste bewerking tot de datum Productie gereed (Bemet). "
            "Alleen complete orders: elke geplande bewerking is in de app gestart, gestopt en "
            "gereedgemeld, en de order is in Bemet productie gereed gemeld"
            + (f" ({niet_compleet} orders in deze periode nog niet compleet; die staan wel op de "
               "PCE-pagina)." if niet_compleet else ".")
        )
    except Exception:
        st.info("PCE per route kon niet worden geladen.")


pce_per_route()
