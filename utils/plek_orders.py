"""
Dashboard (plattegrond verspaning): welke orders uit de productieplanning op welke plek mogen, en
hoe lang een order ergens stond (wachttijd, verzameld voor de PCE). Zonder Streamlit, zodat het te testen is.

- Materiaalstelling (bundels): vrijgegeven orders (Bemet-status 6, 7 of 8 in OI_INPRO) die nog op
  geen enkele machine gestart zijn.
- Bak- en palletplekken (parkeerplekken): orders tussen twee machines: al eens gestart, nu op geen
  enkele machine bezig (alle starts gestopt) en nog open in OI_INPRO.
Starts met buiten_status tellen niet mee (net als bij de status in de planning).
"""

import datetime as dt

import pandas as pd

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


def orders_tussen_machines(orders, starts):
    """Orders die al gestart zijn maar nu op geen machine bezig zijn (voor bak- en palletplekken)."""
    per_order = _starts_per_order(starts)
    uitkomst = []
    for o in orders or []:
        totaal, lopend = per_order.get(_tekst(o.get("ordernummer")), (0, 0))
        if totaal and not lopend:
            uitkomst.append(o)
    return uitkomst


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
