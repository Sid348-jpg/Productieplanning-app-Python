# Overgeslagen stappen: een bewerking in groep G, H of I (Wassen, Afpersen, Brootsen; vroeger F Overige)
# of op de Donau (BN001/BN002, groep E)
# die nooit in de app is gestart, terwijl de order wel verder is gegaan.
#
# Route van een order = alle bewerkingen met hetzelfde productieordernummer, op volgorde van
# de theoretische startdatum uit de Bemet-weekbezetting. Omdat een bewerking uit de
# weekbezetting verdwijnt als ze klaar is, bewaart de app de routes apart (gegevens 'routes')
# en vult die bij elke import van de weekbezetting aan.
#
# Een stap telt als overgeslagen als hij niet in de app is gestart, maar wel:
#   1. een latere bewerking van dezelfde order in de app is gestart of gereedgemeld, of
#   2. de order in Bemet productie gereed is gemeld (DO_ORDER, 'Productie gereed').
# Alleen orders waarvan minstens één bewerking in de app is gestart tellen mee,
# zodat oude orders van vóór de app er niet in komen.
import datetime as dt

from data.bewerkingsplaatsen import groep_van, juiste_plaats

# Machinegroepen waarvan elke bewerking in de app gestart en gestopt moet worden
VERPLICHTE_GROEPEN = {"F", "G", "H", "I"}
# Losse bewerkingsplaatsen buiten die groepen die ook verplicht zijn (Donau, groep E)
OOK_VERPLICHT = {"BN001", "BN002"}
# Bewerkingsplaatsen die nooit meetellen (Controle doen we niets mee)
NIET_CONTROLEREN = {"CONT01"}


def is_verplicht(plaats):
    plaats = juiste_plaats(plaats or "")
    return plaats not in NIET_CONTROLEREN and (
        groep_van(plaats) in VERPLICHTE_GROEPEN or plaats in OOK_VERPLICHT
    )


def _nr(waarde):
    return str(waarde or "").strip()


def _basis(nr):
    return _nr(nr).split("/")[0].strip()


def _datum(waarde):
    """'19-06-2026' of '2026-06-19' -> '2026-06-19', anders ''."""
    tekst = str(waarde or "").strip()[:10]
    for vorm in ["%d-%m-%Y", "%Y-%m-%d"]:
        try:
            return dt.datetime.strptime(tekst, vorm).date().isoformat()
        except ValueError:
            continue
    return ""


# ---------------- Routes bewaren ----------------
def routes_uit_weekbezetting(weekbezetting):
    """Weekbezetting -> {productieorder: {plaats: startdatum (jjjj-mm-dd)}}."""
    routes = {}
    for rij in weekbezetting or []:
        nr = _nr(rij.get("productienummer"))
        plaats = juiste_plaats(rij.get("plaats") or "")
        if not nr or not plaats:
            continue
        start = _datum(rij.get("startTheoretisch"))
        ops = routes.setdefault(nr, {})
        # Staat dezelfde bewerking er meer keer in (verdeeld over weken): vroegste start
        if plaats not in ops or (start and (not ops[plaats] or start < ops[plaats])):
            ops[plaats] = start
    return routes


def voeg_routes_samen(oud, weekbezetting):
    """
    Bewaarde routes (lijst uit gegevens 'routes') aanvullen met de nieuwe weekbezetting.
    Bewerkingen die uit de weekbezetting verdwenen zijn, blijven bewaard.
    Een bewerking die er nog in staat krijgt de nieuwste startdatum.
    Geeft weer een lijst: [{"po": ..., "ops": [{"plaats": ..., "start": ...}]}].
    """
    samen = {}
    for r in oud or []:
        nr = _nr(r.get("po"))
        if nr:
            samen[nr] = {o["plaats"]: o.get("start") or "" for o in r.get("ops") or [] if o.get("plaats")}
    for nr, ops in routes_uit_weekbezetting(weekbezetting).items():
        bestaand = samen.setdefault(nr, {})
        for plaats, start in ops.items():
            if start or plaats not in bestaand:
                bestaand[plaats] = start
    return [
        {"po": nr, "ops": [{"plaats": p, "start": s} for p, s in ops.items()]}
        for nr, ops in sorted(samen.items())
    ]


def routes_per_order(routes_lijst):
    """Lijst uit gegevens 'routes' -> {productieorder: [(plaats, start), ...] op volgorde}."""
    uitkomst = {}
    for r in routes_lijst or []:
        nr = _nr(r.get("po"))
        ops = [(juiste_plaats(o.get("plaats") or ""), o.get("start") or "") for o in r.get("ops") or []]
        ops = [o for o in ops if o[0]]
        if nr and ops:
            # Zonder startdatum achteraan
            uitkomst[nr] = sorted(ops, key=lambda o: (o[1] == "", o[1]))
    return uitkomst


def eerder_in_route(route, plaats_a, plaats_b):
    """True als bewerking a vóór bewerking b komt (op een eerdere startdatum).
    Zelfde startdatum of geen datum: volgorde onbekend, dus False."""
    starts = dict(route)
    a, b = starts.get(juiste_plaats(plaats_a)), starts.get(juiste_plaats(plaats_b))
    return bool(a and b and a < b)


# ---------------- Bij het starten ----------------
def open_stappen_voor(route, plaats, gestarte_plaatsen):
    """
    Verplichte stappen (groep F) die in de route vóór 'plaats' komen en nog niet in de app
    zijn gestart. 'gestarte_plaatsen' = bewerkingsplaatsen van deze order met een start.
    """
    gestart = {juiste_plaats(p) for p in gestarte_plaatsen}
    plaats = juiste_plaats(plaats)
    return [
        p for p, _ in route
        if p != plaats and is_verplicht(p) and p not in gestart and eerder_in_route(route, p, plaats)
    ]


# ---------------- Controle ----------------
def _lokaal(waarde, lokale_tijd):
    return lokale_tijd(waarde) if waarde else None


def bereken_overgeslagen(routes_lijst, starts, registraties, gereed_datums, lokale_tijd):
    """
    Lijst met overgeslagen stappen (bevindingen in dezelfde vorm als utils/controle.py).
    starts: regels uit order_starts; registraties: regels uit afkeur_registraties;
    gereed_datums: {productienummer of basisnummer: datetime 'Productie gereed' uit Bemet};
    lokale_tijd: functie die een Supabase-tijd omzet naar Nederlandse tijd.
    """
    routes = routes_per_order(routes_lijst)

    starts_per_order = {}
    for s in starts or []:
        starts_per_order.setdefault(_nr(s.get("productieordernr")), []).append(s)
    gereed_per_order = {}
    for r in registraties or []:
        if r.get("gereed"):
            gereed_per_order.setdefault(_nr(r.get("productieordernr")), []).append(r)

    def plaats_van(regel):
        return juiste_plaats(regel.get("bewerkingsplaats") or regel.get("machine") or "")

    bevindingen = []
    for nr, eigen_starts in starts_per_order.items():
        route = routes.get(nr)
        if not route:
            continue
        gestart = {plaats_van(s) for s in eigen_starts}
        gereed = gereed_per_order.get(nr, [])
        gereed_plaatsen = {plaats_van(r) for r in gereed}
        artikel = _nr(eigen_starts[0].get("artikelnummer"))

        for plaats, _ in route:
            if not is_verplicht(plaats) or plaats in gestart:
                continue
            if plaats in gereed_plaatsen:
                continue  # staat al in de controle als "Gereed, zonder start in de app"

            # 1. Een latere bewerking is gestart (vroegste start telt)
            later = [s for s in eigen_starts if eerder_in_route(route, plaats, plaats_van(s))]
            later_gereed = [r for r in gereed if eerder_in_route(route, plaats, plaats_van(r))]
            if later:
                eerste = min(later, key=lambda s: str(s.get("gestart_op") or ""))
                toelichting = (
                    f"Niet gestart in de app, maar de volgende bewerking "
                    f"{plaats_van(eerste)} is al gestart"
                )
                reden = str(eerste.get("overgeslagen_reden") or "").strip()
                if reden:
                    toelichting += f". Reden operator: {reden}"
                bevindingen.append({
                    "nr": nr, "artikel": artikel, "plaats": plaats,
                    "type": "overgeslagen",
                    "machine": eerste.get("machine") or "",
                    "operator": eerste.get("operator") or "",
                    "sinds": _lokaal(eerste.get("gestart_op"), lokale_tijd),
                    "rood": True, "toelichting": toelichting, "reden": reden,
                })
                continue
            # ... of gereedgemeld
            if later_gereed:
                eerste = min(later_gereed, key=lambda r: str(r.get("aangemaakt_op") or ""))
                bevindingen.append({
                    "nr": nr, "artikel": artikel, "plaats": plaats,
                    "type": "overgeslagen",
                    "machine": eerste.get("machine") or "",
                    "operator": eerste.get("operator") or "",
                    "sinds": _lokaal(eerste.get("aangemaakt_op"), lokale_tijd),
                    "rood": True, "reden": "",
                    "toelichting": f"Niet gestart in de app, maar de volgende bewerking "
                                   f"{plaats_van(eerste)} is al gereedgemeld",
                })
                continue

            # 2. Productiemelding in Bemet: order productie gereed
            datum = gereed_datums.get(nr) or gereed_datums.get(_basis(nr))
            if datum:
                laatste = max(eigen_starts, key=lambda s: str(s.get("gestart_op") or ""))
                bevindingen.append({
                    "nr": nr, "artikel": artikel, "plaats": plaats,
                    "type": "overgeslagen",
                    "machine": "",
                    "operator": laatste.get("operator") or "",
                    "sinds": datum,
                    "rood": True, "reden": "",
                    "toelichting": "Niet gestart in de app, maar de order is in Bemet "
                                   "productie gereed gemeld",
                })

    bevindingen = [b for b in bevindingen if b["sinds"]]
    bevindingen.sort(key=lambda b: b["sinds"])
    return bevindingen


def sleutel(bevinding):
    """Vaste sleutel van een bevinding (om bij te houden wat al gemaild is)."""
    return f"{bevinding['nr']}|{bevinding['plaats']}"


def lokale_tijd_eenvoudig(waarde):
    """Supabase-tijd (UTC, ISO-tekst) -> Nederlandse tijd zonder tijdzone (zonder pandas,
    voor auto_import.py)."""
    from zoneinfo import ZoneInfo

    if not waarde:
        return None
    try:
        tijd = dt.datetime.fromisoformat(str(waarde).replace("Z", "+00:00"))
    except ValueError:
        return None
    if tijd.tzinfo is None:
        tijd = tijd.replace(tzinfo=dt.timezone.utc)
    return tijd.astimezone(ZoneInfo("Europe/Amsterdam")).replace(tzinfo=None)


def overgeslagen_per_order(bevindingen):
    """Overgeslagen stappen per productieorder (zonder /001): {order: [plaatsen]}.
    Voor de rode pil in de planning (op elke bewerking van die order)."""
    uitkomst = {}
    for b in bevindingen or []:
        nr = _basis(b.get("nr"))
        plaats = b.get("plaats") or ""
        if nr and plaats and plaats not in uitkomst.setdefault(nr, []):
            uitkomst[nr].append(plaats)
    return uitkomst
