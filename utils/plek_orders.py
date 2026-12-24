"""
Dashboard (plattegrond verspaning): welke orders uit de productieplanning op welke plek mogen, en
hoe lang een order ergens stond (wachttijd, verzameld voor de PCE). Zonder Streamlit, zodat het te testen is.

- Materiaalstelling (bundels): vrijgegeven orders (Bemet-status 6, 7 of 8 in OI_INPRO) die nog op
  geen enkele machine gestart zijn.
- Bak- en palletplekken (parkeerplekken): vrijgegeven orders (ook nog niet gestart) en orders die al
  eens gestart zijn, nog open in OI_INPRO (ook als ze nu nog op een machine lopen).
Starts met buiten_status tellen niet mee (net als bij de status in de planning).

Plekstatus (Productieplanning): wat op een plek staat, geeft de eerstvolgende niet gestarte bewerking
van die order een status (zie PLEK_STATUS_VAN). Plaatsen en weghalen bewaren de tijden voor de PCE.
"""

import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd

from utils import ruw_gietwerk as rg
from utils.stelling_indeling import ontleed

VRIJGEGEVEN = ("6", "7", "8")  # vrijgegeven voor productie, in productie gegeven, productiepapieren geprint


def _tekst(waarde):
    return "" if waarde is None or (not isinstance(waarde, str) and pd.isna(waarde)) else str(waarde).strip()


def _starts_per_order(starts):
    """{ordernummer: (aantal starts, aantal nog lopend)} uit order_starts (lijst of DataFrame)."""
    if starts is None:
        return {}
    rijen = starts.to_dict("records") if isinstance(starts, pd.DataFrame) else list(starts)
    uitkomst = {}
    for r in rijen:
        if r.get("buiten_status") is True:
            continue
        order = _tekst(r.get("productieordernr"))
        if not order:
            continue
        totaal, lopend = uitkomst.get(order, (0, 0))
        uitkomst[order] = (totaal + 1, lopend + (1 if not _tekst(r.get("gestopt_op")) else 0))
    return uitkomst


def orders_voor_stelling(orders, starts):
    """Vrijgegeven orders die nog nergens gestart zijn (voor de materiaalstelling)."""
    per_order = _starts_per_order(starts)
    return [
        o for o in orders or []
        if _tekst(o.get("statuscode")) in VRIJGEGEVEN and _tekst(o.get("ordernummer"))
        and _tekst(o.get("ordernummer")) not in per_order
    ]


def orders_parkeerplek(orders, starts):
    """Vrijgegeven orders (ook nog niet gestart) en orders die al eens gestart zijn (voor bak- en palletplekken)."""
    per_order = _starts_per_order(starts)
    return [
        o for o in orders or []
        if _tekst(o.get("ordernummer"))
        and (_tekst(o.get("statuscode")) in VRIJGEGEVEN or _tekst(o.get("ordernummer")) in per_order)
    ]


# ---------------- Plekstatus in de productieplanning ----------------

MATERIAAL_BINNEN = "Materiaal binnen"
PARK_VERTANDEN = "Parkeerplaats vertanden"
PARK_WASSEN = "Parkeerplaats wassen"
GIETWERK_ONBEWERKT = "Gietwerk onbewerkt"
GEREED_PRODUCT = "Parkeerplaats gereed controle"
RUW_GIETWERK_VOORRAAD = "Ruw gietwerk voorraad"
PLEK_STATUSSEN = [MATERIAAL_BINNEN, RUW_GIETWERK_VOORRAAD, GIETWERK_ONBEWERKT, PARK_WASSEN, PARK_VERTANDEN,
                  GEREED_PRODUCT]


def plek_status(locatie):
    """
    Welke status een plek geeft (afgesproken met de gebruiker), of None:
    VSA/VSB = Materiaal binnen, HALF + P200 = vertanden, GIET + WAS001 = wassen, HUIS/DEKSEL = gietwerk
    onbewerkt, GEREED = parkeerplaats gereed controle, RG = ruw gietwerk voorraad.
    """
    code = _tekst(locatie).upper()
    if not code:
        return None
    if code.startswith(("HALF-", "P200-")):
        return PARK_VERTANDEN
    if code.startswith(("GIET-", "WAS001-")):
        return PARK_WASSEN
    if code.endswith(("-HUIS", "-DEKSEL")):
        return GIETWERK_ONBEWERKT
    if code.startswith("GEREED-"):
        return GEREED_PRODUCT
    if rg.is_plek(code):
        return RUW_GIETWERK_VOORRAAD
    if ontleed(code):
        return MATERIAAL_BINNEN
    return None


def plek_status_per_order(rijen):
    """
    {ordernummer: status} uit wat er nu op de plekken ligt (bundels, bakken, pallets met po_nummer).
    Staat een order op meer plekken, dan wint de nieuwste plaatsing.
    """
    beste = {}
    for r in rijen or []:
        order, status = _tekst(r.get("po_nummer")), plek_status(r.get("locatie"))
        if not order or not status:
            continue
        tijd = _tekst(r.get("bijgewerkt"))
        if order not in beste or tijd >= beste[order][0]:
            beste[order] = (tijd, status)
    return {order: status for order, (_, status) in beste.items()}


def plek_sinds_per_order(rijen, status=PARK_VERTANDEN):
    """{ordernummer: tijdstip van plaatsen} voor orders waarvan de nieuwste plek deze status geeft."""
    beste = {}
    for r in rijen or []:
        order, plek = _tekst(r.get("po_nummer")), plek_status(r.get("locatie"))
        if not order or not plek:
            continue
        tijd = _tekst(r.get("bijgewerkt"))
        if order not in beste or tijd >= beste[order][0]:
            beste[order] = (tijd, plek)
    return {order: tijd for order, (tijd, plek) in beste.items() if plek == status}


def _datum(tekst):
    """'14-12-2026' -> date (voor de volgorde); onleesbaar: None."""
    try:
        return dt.datetime.strptime(_tekst(tekst), "%d-%m-%Y").date()
    except ValueError:
        return None


def volgende_bewerking(bewerkingen):
    """
    De eerstvolgende bewerking per order. bewerkingen: (order, sleutel, startVolgend 'dd-mm-jjjj', week)
    van bewerkingen die nog niet gestart en niet gereed zijn. Vroegste startdatum wint (zonder datum
    achteraan), daarna de vroegste week. Geeft {order: sleutel}.
    """
    laatst = dt.date.max
    beste = {}
    for order, sleutel, start, week in bewerkingen:
        volgorde = (_datum(start) or laatst, str(week))
        if order not in beste or volgorde < beste[order][0]:
            beste[order] = (volgorde, sleutel)
    return {order: sleutel for order, (_, sleutel) in beste.items()}


def order_label(order):
    """'PO 12345 · F1234 – omschrijving' voor de keuzelijst."""
    tekst = f"{_tekst(order.get('ordernummer'))} · {_tekst(order.get('artikelnummer'))}"
    return tekst + (f" – {_tekst(order.get('omschrijving'))}" if _tekst(order.get("omschrijving")) else "")


def zoek_order(keuzes, ingetypt, max_treffers=10):
    """
    Order bij een ingetypt PO-nummer: (order, treffers). Het hele nummer -> die order (niet nog eens
    bevestigen). Een deel van het nummer -> order None en de orders waar het in voorkomt (om op te tikken).
    """
    ingetypt = _tekst(ingetypt)
    if not ingetypt:
        return None, []
    for o in keuzes:
        if _tekst(o.get("ordernummer")) == ingetypt:
            return o, []
    return None, [o for o in keuzes if ingetypt in _tekst(o.get("ordernummer"))][:max_treffers]


def filter_artikel(keuzes, ingetypt, max_treffers=10):
    """Orders waarvan het artikelnummer (of de omschrijving) het ingetypte stuk bevat, zonder letterverschil (F.TWA38)."""
    ingetypt = _tekst(ingetypt).lower()
    if not ingetypt:
        return list(keuzes)
    return [
        o for o in keuzes
        if ingetypt in _tekst(o.get("artikelnummer")).lower() or ingetypt in _tekst(o.get("omschrijving")).lower()
    ][:max_treffers if max_treffers else None]


def naar_tijd(waarde):
    """Tijdstip uit Supabase (tekst) naar een datetime met tijdzone; None als het leeg of onleesbaar is."""
    if not waarde:
        return None
    if isinstance(waarde, dt.datetime):
        return waarde if waarde.tzinfo else waarde.replace(tzinfo=dt.timezone.utc)
    try:
        tijd = dt.datetime.fromisoformat(str(waarde).replace("Z", "+00:00"))
    except ValueError:
        return None
    return tijd if tijd.tzinfo else tijd.replace(tzinfo=dt.timezone.utc)


def duur_tekst(van, tot):
    """Duur tussen twee tijdstippen in gewone woorden: '2 d 3 u', '5 u 10 min', '20 min'."""
    van, tot = naar_tijd(van), naar_tijd(tot)
    if not van or not tot:
        return ""
    minuten = max(int((tot - van).total_seconds() // 60), 0)
    dagen, rest = divmod(minuten, 24 * 60)
    uren, minuten = divmod(rest, 60)
    if dagen:
        return f"{dagen} d {uren} u"
    if uren:
        return f"{uren} u {minuten} min"
    return f"{minuten} min"


def historie_regels(rijen, nu=None):
    """
    Wachttijd per order: één regel per plaatsing (bundel, bak of pallet) met een PO-nummer, nieuwste
    eerst. Nog staand = 'Weggehaald' leeg en de duur tot nu.
    """
    nu = nu or dt.datetime.now(dt.timezone.utc)
    regels = []
    for r in rijen or []:
        po = _tekst(r.get("po_nummer"))
        if not po:
            continue
        geplaatst, weg = naar_tijd(r.get("bijgewerkt")), naar_tijd(r.get("weggehaald_op"))
        regels.append({
            "PO-nummer": po,
            "Artikel": _tekst(r.get("artikelnummer")),
            "Plek": _tekst(r.get("locatie")),
            "Geplaatst": geplaatst,
            "Weggehaald": weg,
            "Stond": duur_tekst(geplaatst, weg or nu),
            "Weggehaald door": _tekst(r.get("weggehaald_door")),
        })
    laag = dt.datetime.min.replace(tzinfo=dt.timezone.utc)
    return sorted(regels, key=lambda r: r["Geplaatst"] or laag, reverse=True)


def _lokaal(tijd):
    """Tijdstip met tijdzone -> Nederlandse tijd zonder tijdzone (zoals de PCE rekent)."""
    return tijd.astimezone(ZoneInfo("Europe/Amsterdam")).replace(tzinfo=None) if tijd else None


def parkeertijd_per_plek(rijen, vrije_dagen=(), nu=None, vanaf=None):
    """
    Hoe lang orders op de parkeerplaatsen staan, per plekstatus (zie PLEK_STATUSSEN), binnen het
    werkrooster (zoals de wachttijd in de PCE). Alleen plaatsingen met een PO-nummer, geplaatst
    vanaf 'vanaf' (datetime met tijdzone, None = alles). Staat een order er nog, dan telt de tijd tot nu.
    Geeft per status met plaatsingen: {"Plek", "Plaatsingen", "Staat er nu", "gem", "max"}
    (gem en max in minuten roostertijd), in de volgorde van PLEK_STATUSSEN.
    """
    from utils.werktijd import rooster_minuten

    nu = nu or dt.datetime.now(dt.timezone.utc)
    per_status = {}
    for r in rijen or []:
        status = plek_status(r.get("locatie"))
        geplaatst = naar_tijd(r.get("bijgewerkt"))
        if not status or not _tekst(r.get("po_nummer")) or not geplaatst:
            continue
        if vanaf and geplaatst < vanaf:
            continue
        weg = naar_tijd(r.get("weggehaald_op"))
        minuten = rooster_minuten(_lokaal(geplaatst), _lokaal(weg or nu), vrije_dagen)
        s = per_status.setdefault(status, {"Plek": status, "Plaatsingen": 0, "Staat er nu": 0,
                                           "totaal": 0.0, "max": 0.0})
        s["Plaatsingen"] += 1
        s["Staat er nu"] += 0 if weg else 1
        s["totaal"] += minuten
        s["max"] = max(s["max"], minuten)
    uitkomst = []
    for status in PLEK_STATUSSEN:
        s = per_status.get(status)
        if s:
            s["gem"] = s.pop("totaal") / s["Plaatsingen"]
            uitkomst.append(s)
    return uitkomst
