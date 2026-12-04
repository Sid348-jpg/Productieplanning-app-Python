# Prio van productieorders in de planning.
#
# Een order in de planning krijgt automatisch een prio als de voorraad van het artikel op of
# onder de minimumvoorraad zit (alleen artikelen met een minimumvoorraad > 0):
#   Prio 1: voorraad 0 of minder
#   Prio 2: voorraad onder het minimum
#   Prio 3: voorraad precies op het minimum
# De beheerder (Siddiq) kan de prio per productieorder aanpassen in het venster
# Order starten/stoppen (tabel order_prio). Een aangepaste prio wint van de automatische;
# 0 betekent "geen prio".
import datetime as dt

import pandas as pd

from utils.status import GEREED, _haal_tabel, _order_netjes

TABEL = "order_prio"
GEEN_PRIO = 0
PRIO_WAARDEN = (1, 2, 3)


def _getal(waarde):
    try:
        getal = float(waarde)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(getal) else getal


def automatische_prio(voorraad, minimum):
    """Prio 1/2/3 op basis van voorraad en minimumvoorraad, of None (geen prio)."""
    voorraad, minimum = _getal(voorraad), _getal(minimum)
    if voorraad is None or minimum is None or minimum <= 0:
        return None
    if voorraad <= 0:
        return 1
    if voorraad < minimum:
        return 2
    if voorraad == minimum:
        return 3
    return None


def voorraad_per_artikel(voorraad_rijen):
    """Voorraadlijst (gegevens 'voorraad') -> {artikelnummer: (voorraad, minimum)}."""
    uitkomst = {}
    for rij in voorraad_rijen or []:
        artikel = str(rij.get("artikelnummer") or "").strip()
        if artikel:
            uitkomst[artikel] = (rij.get("voorraad"), rij.get("minimum"))
    return uitkomst


def automatische_prio_artikel(artikel, voorraad_rijen):
    """Automatische prio van één artikel (of None)."""
    gegevens = voorraad_per_artikel(voorraad_rijen).get(str(artikel or "").strip())
    return automatische_prio(*gegevens) if gegevens else None


def handmatige_prio(regels):
    """Regels uit order_prio -> {productieordernr: prio (0 = geen prio)}."""
    uitkomst = {}
    for r in regels or []:
        nr = _order_netjes(r.get("productieordernr"))
        prio = _getal(r.get("prio"))
        if nr and prio is not None and int(prio) in (GEEN_PRIO,) + PRIO_WAARDEN:
            uitkomst[nr] = int(prio)
    return uitkomst


def laad_handmatige_prio():
    """Aangepaste prio's uit Supabase (5 minuten onthouden; leeg als de tabel er niet is)."""
    tabel = _haal_tabel(TABEL)
    if tabel.empty or not {"productieordernr", "prio"} <= set(tabel.columns):
        return {}
    return handmatige_prio(tabel.to_dict("records"))


def prio_per_order(planning, voorraad_rijen, handmatig):
    """
    planning: DataFrame met productienummer, artikel en app_status.
    Geeft {productieordernr: prio 1/2/3} voor orders met nog minstens één bewerking die niet
    gereed is. Een aangepaste prio wint; 0 (geen prio) haalt de order eruit.
    """
    if planning is None or planning.empty:
        return {}
    voorraad = voorraad_per_artikel(voorraad_rijen)
    uitkomst = {}
    open_regels = planning[planning["app_status"] != GEREED]
    for order, artikel in zip(open_regels["productienummer"], open_regels["artikel"]):
        nr = _order_netjes(order)
        if not nr or nr in uitkomst:
            continue
        if nr in handmatig:
            prio = handmatig[nr] or None
        else:
            gegevens = voorraad.get(str(artikel or "").strip())
            prio = automatische_prio(*gegevens) if gegevens else None
        if prio:
            uitkomst[nr] = prio
    return uitkomst


def prio_tekst(prio):
    return f"Prio {prio}" if prio else ""


def bewaar_prio(supabase, productieordernr, keuze):
    """
    Keuze van de beheerder bewaren. keuze: None = automatisch (aanpassing weghalen),
    0 = geen prio, 1/2/3 = die prio.
    """
    nr = _order_netjes(productieordernr)
    if keuze is None:
        supabase.table(TABEL).delete().eq("productieordernr", nr).execute()
    else:
        supabase.table(TABEL).upsert(
            {
                "productieordernr": nr,
                "prio": int(keuze),
                "aangepast_op": dt.datetime.now(dt.timezone.utc).isoformat(),
            },
            on_conflict="productieordernr",
        ).execute()
