# Prio in de planning: per machine (bewerkingsplaats) maar drie plekken, Prio 1, 2 en 3.
#
# In de rij van een machine komen de bewerkingen (nog niet gereed) van artikelen waarvan de
# voorraad op of onder de minimumvoorraad zit (alleen artikelen met een minimum > 0).
# Te late bewerkingen (rood in de planning: een geplande week voor de huidige week) staan altijd
# vóór de rest, ook zonder voorraadprobleem; onderling de vroegste startdatum eerst.
# Daarna de rest, meest urgent eerst:
#   1. voorraad 0 of minder, 2. voorraad onder het minimum, 3. voorraad precies op het minimum;
#   bij gelijke urgentie de vroegste startdatum (Start volgend) eerst.
# De eerste drie van de rij krijgen Prio 1, 2 en 3. Is Prio 1 gereed gemeld, dan valt hij uit
# de rij: Prio 2 wordt 1, Prio 3 wordt 2 en de eerstvolgende in de rij wordt Prio 3.
#
# De beheerder (Siddiq) kan een bewerking op een plek zetten (tabel order_prio):
#   - Prio 1/2/3: de bewerking krijgt die plek, de andere schuiven op. De app bewaart dan de
#     nieuwe top 3 van die machine (rang 1, 2, 3); die staan vóór de automatische rij en
#     schuiven ook op als er één gereed is.
#   - Geen prio (rang 0): de bewerking gaat uit de rij.
#   - Automatisch: de aanpassing van die bewerking wordt weggehaald.
import datetime as dt

import pandas as pd

from utils.status import GEREED, _haal_tabel, _huidige_week_code, _sleutel

TABEL = "order_prio"
GEEN_PRIO = 0
PRIO_WAARDEN = (1, 2, 3)
PLEKKEN = len(PRIO_WAARDEN)


def _getal(waarde):
    try:
        getal = float(waarde)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(getal) else getal


def urgentie(voorraad, minimum):
    """1 (voorraad 0 of minder), 2 (onder minimum), 3 (op minimum) of None (niet urgent)."""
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


def urgentie_artikel(artikel, voorraad_rijen):
    gegevens = voorraad_per_artikel(voorraad_rijen).get(str(artikel or "").strip())
    return urgentie(*gegevens) if gegevens else None


def handmatige_prio(regels):
    """Regels uit order_prio -> {(productieordernr, bewerkingsplaats): rang (0 = geen prio)}."""
    uitkomst = {}
    for r in regels or []:
        sleutel = _sleutel(r.get("productieordernr"), r.get("bewerkingsplaats"))
        rang = _getal(r.get("prio"))
        if sleutel[0] and sleutel[1] and rang is not None and int(rang) in (GEEN_PRIO,) + PRIO_WAARDEN:
            uitkomst[sleutel] = int(rang)
    return uitkomst


def laad_handmatige_prio():
    """Aanpassingen uit Supabase (onthouden; leeg als de tabel er niet is)."""
    tabel = _haal_tabel(TABEL)
    if tabel.empty or not {"productieordernr", "bewerkingsplaats", "prio"} <= set(tabel.columns):
        return {}
    return handmatige_prio(tabel.to_dict("records"))


def _start(waarde):
    datum = pd.to_datetime(waarde, format="%d-%m-%Y", errors="coerce")
    return pd.Timestamp.max if pd.isna(datum) else datum


def rijen_per_machine(planning, voorraad_rijen, handmatig, huidige_week=None):
    """
    planning: DataFrame met productienummer, plaats (zoals in de planning getoond), artikel,
    app_status en startVolgend. Geeft {plaats: [sleutel, ...]}: de rij per machine, de
    belangrijkste eerst. Sleutel = (productieordernr, bewerkingsplaats).
    Een bewerking is te laat als een regel met uren een week vóór huidige_week heeft (kolom week).
    """
    if planning is None or planning.empty:
        return {}
    voorraad = voorraad_per_artikel(voorraad_rijen)
    huidige_week = huidige_week or _huidige_week_code()
    bewerkingen = {}  # sleutel -> (artikel, vroegste start)
    te_laat = set()
    open_regels = planning[planning["app_status"] != GEREED]
    weken = open_regels["week"].astype(str) if "week" in open_regels else [""] * len(open_regels)
    uren = (
        pd.to_numeric(open_regels["uren"], errors="coerce").fillna(0)
        if "uren" in open_regels else [1] * len(open_regels)
    )
    for order, plaats, artikel, start, week, uur in zip(
        open_regels["productienummer"], open_regels["plaats"],
        open_regels["artikel"], open_regels["startVolgend"], weken, uren,
    ):
        sleutel = _sleutel(order, plaats)
        if not sleutel[0] or not sleutel[1]:
            continue
        if week and week < huidige_week and uur > 0:
            te_laat.add(sleutel)
        start = _start(start)
        if sleutel not in bewerkingen or start < bewerkingen[sleutel][1]:
            bewerkingen[sleutel] = (str(artikel or "").strip(), start)

    vast, automatisch = {}, {}
    for sleutel, (artikel, start) in bewerkingen.items():
        rang = handmatig.get(sleutel)
        if rang == GEEN_PRIO:
            continue
        if rang:
            vast.setdefault(sleutel[1], []).append((rang, start, sleutel))
            continue
        gegevens = voorraad.get(artikel)
        u = 0 if sleutel in te_laat else (urgentie(*gegevens) if gegevens else None)
        if u is not None:
            automatisch.setdefault(sleutel[1], []).append((u, start, sleutel))

    rijen = {}
    for plaats in set(vast) | set(automatisch):
        rijen[plaats] = [s for *_, s in sorted(vast.get(plaats, []))] + [
            s for *_, s in sorted(automatisch.get(plaats, []))
        ]
    return rijen


def klaar_volgorde(regels, voorraad_rijen):
    """
    Volgorde van de lijst 'Klaar om te vertanden' (materiaal ligt op de parkeerplaats). regels: lijst met
    woordenboeken met artikel, achterstand (uren) en start (Timestamp of NaT). Zelfde regels als Prio:
    achterstand eerst (vroegste start eerst), daarna voorraad 0 of minder, onder minimum, op minimum,
    de rest; gelijk: vroegste start.
    """
    voorraad = voorraad_per_artikel(voorraad_rijen)

    def sleutel(regel):
        te_laat = (regel.get("achterstand") or 0) > 0
        gegevens = voorraad.get(str(regel.get("artikel") or "").strip())
        u = urgentie(*gegevens) if gegevens else None
        start = regel.get("start")
        return (0 if te_laat else 1, 0 if te_laat else (u or 4), pd.Timestamp.max if pd.isna(start) else start)

    return sorted(regels, key=sleutel)


def prio_per_bewerking(rijen):
    """{plaats: rij} -> {sleutel: 1/2/3} voor de eerste drie van elke rij."""
    return {
        sleutel: plek
        for rij in rijen.values()
        for plek, sleutel in enumerate(rij[:PLEKKEN], start=1)
    }


def prio_tekst(prio):
    return f"Prio {prio}" if prio else ""


def nieuwe_top(rij, sleutel, plek):
    """De top 3 van een machine nadat 'sleutel' op 'plek' (1-3) is gezet."""
    zonder = [s for s in rij if s != sleutel]
    zonder.insert(plek - 1, sleutel)
    return zonder[:PLEKKEN]


def _bewaar(supabase, sleutel, rang):
    nr, plaats = sleutel
    supabase.table(TABEL).upsert(
        {
            "productieordernr": nr,
            "bewerkingsplaats": plaats,
            "prio": int(rang),
            "aangepast_op": dt.datetime.now(dt.timezone.utc).isoformat(),
        },
        on_conflict="productieordernr,bewerkingsplaats",
    ).execute()


def _weg(supabase, sleutel):
    nr, plaats = sleutel
    supabase.table(TABEL).delete().eq("productieordernr", nr).eq("bewerkingsplaats", plaats).execute()


def bewaar_prio(supabase, productieordernr, plaats, keuze, rij, handmatig):
    """
    Keuze van de beheerder bewaren voor één bewerking.
    keuze: None = automatisch, 0 = geen prio, 1/2/3 = die plek op de machine.
    rij: de huidige rij van die machine (rijen_per_machine); handmatig: huidige aanpassingen.
    """
    sleutel = _sleutel(productieordernr, plaats)
    if keuze is None:
        _weg(supabase, sleutel)
        return
    if keuze == GEEN_PRIO:
        _bewaar(supabase, sleutel, GEEN_PRIO)
        return
    top = nieuwe_top(rij, sleutel, int(keuze))
    for rang, s in enumerate(top, start=1):
        _bewaar(supabase, s, rang)
    # Vastgezette bewerkingen van deze machine die uit de top 3 zijn geschoven: weer automatisch
    for s, rang in handmatig.items():
        if s[1] == sleutel[1] and rang and s not in top:
            _weg(supabase, s)
