"""
Klantenapp: welke orders gaan naar de aparte klantendatabase, en met welke status. Zonder Streamlit,
zodat het te testen is. klant_doorgeven.py (Windows Taakplanner) roept geef_door aan.

- Alleen orders uit Overzicht GW en Overzicht THG, van klanten met een actieve uitnodiging. Speciale lak
  (P.LAK) is geen eigen order: de kleur komt achter de omschrijving van de GW in hetzelfde project.
  Een order die daar eenmaal in stond, blijft gevolgd tot en met Verzonden.
- De andere artikelen uit hetzelfde project (zelfde klant en projectnummer) gaan mee, zodat de klant ziet
  dat er meer komt dan de motor. Geen arbeid (SP. ARBEID): dat is geen product.
- Een gewijzigde leverdatum wacht op goedkeuring van de verkoop (tabel leverdatum_voorstellen).
- Bij twijfel (order weg, klantnaam gewijzigd) wordt de order verborgen, nooit verwijderd.
"""
import datetime as dt
import re

from utils import assemblage

ORDERS, KLANTEN, VOORSTELLEN = "klant_orders", "klant_gebruikers", "leverdatum_voorstellen"
GEPLAND, IN_PRODUCTIE, GEREED, VERZONDEN = "Gepland", "In productie", "Gereed", "Verzonden"
BEMET_VERZONDEN = {"D", "E"}  # verzonden, gefactureerd
DAGEN_NA_VERZENDEN = 30  # zo lang blijft een verzonden order zichtbaar
STANDAARD_RAL = "5009"  # GW zonder speciale lak
KLEUR = " · RAL "  # achter de omschrijving; klantenapp/klant_scherm.py maakt er "Kleur: RAL ..." van
BLOK = 1000  # Supabase geeft hooguit 1000 regels per keer


def sleutel(rij):
    return str(rij["productienummer"]).strip(), str(rij["artikelnummer"]).strip()


def is_eigen_bedrijf(klant):
    return bool(re.search(r"\bde gier\b", klant, re.IGNORECASE))


def volgbaar(order):
    """Staat de order nu in Overzicht GW of Overzicht THG, voor een echte klant?"""
    klant = str(order.get("klant") or "").strip()
    if assemblage.is_lak(order["artikelnummer"]):
        return False
    return bool(klant) and not is_eigen_bedrijf(klant) and order["nog"] != 0 and assemblage.in_overzicht(
        order["artikelnummer"], order["omschrijving"])


def is_arbeid(artikel):
    return bool(re.match(r"S?P\.\s*ARBEID", artikel, re.IGNORECASE))


def potmeter_en_tws(tekst):
    """'TWS.10,08 | 10 kΩ' -> ('10 kΩ', '10,08'); wat er niet bij zit is ''."""
    delen = [d.strip() for d in str(tekst or "").split("|") if d.strip()]
    potmeter = next((d for d in delen if d in assemblage.PM_KOLOMMEN), "")
    tws = next((d for d in delen if d not in assemblage.PM_KOLOMMEN), "")
    return potmeter, re.sub(r"^TWS[ .]*", "", tws)


def klanten(orders):
    """De klantnamen waarvoor uitgenodigd mag worden."""
    return sorted({o["klant"].strip() for o in orders if volgbaar(o)}, key=str.lower)


def _heeft_kleur(regel):
    artikel = regel["artikelnummer"]
    return assemblage.is_gw(artikel, regel.get("omschrijving") or "") and assemblage.wordt_gespoten(artikel)


def _groep(regel):
    return str(regel.get("klant") or "").strip(), str(regel.get("project") or "").strip()


def bepaal_kleuren(orders, afgehandeld):
    """
    Geeft een functie kleur(order, oude omschrijving) -> RAL-nummer, of None: geen kleur tonen.
    De lakregel hoort bij de gespoten GW's van dezelfde klant in hetzelfde project. Klopt het aantal niet
    of zijn er meer kleuren, dan is niet zeker welke motor welke kleur krijgt: None.
    """
    regels = {}
    for r in [*afgehandeld, *orders]:  # een regel kan in allebei staan
        aantal = r["nog"] + r["gemaakt"] if "nog" in r else r.get("aantal", 0)
        regels[sleutel(r)] = {**regels.get(sleutel(r), {}), **r, "aantal": aantal}
    lak, motoren, onbekend = {}, {}, set()
    for r in regels.values():
        if assemblage.is_lak(r["artikelnummer"]):
            if "project" not in r:  # import van voor deze versie: hoort bij een onbekend project
                onbekend.add(_groep(r)[0])
            else:
                lak.setdefault(_groep(r), []).append(r)
        elif _heeft_kleur(r) and r.get("status") != "X":
            motoren[_groep(r)] = motoren.get(_groep(r), 0) + r["aantal"]

    def kleur(order, oud=""):
        if not _heeft_kleur(order):
            return None
        groep = _groep(order)
        if groep not in lak:
            eerder = re.search(re.escape(KLEUR) + r"(\d{4})$", oud or "")
            if eerder and eerder[1] != STANDAARD_RAL:
                return eerder[1]  # de lak is klaar en uit de export verdwenen
            return None if groep[0] in onbekend else STANDAARD_RAL
        geldig = [r for r in lak[groep] if r.get("status") != "X"]  # X = productie afgesloten
        if not geldig:
            return STANDAARD_RAL
        kleuren = {(re.search(r"RAL\s?(\d{4})", r["artikelnummer"]) or [None, None])[1] for r in geldig}
        zeker = len(kleuren) == 1 and sum(r["aantal"] for r in geldig) == motoren.get(groep)
        return kleuren.pop() if zeker else None

    return kleur


def _status(order, klaar, vinkje):
    """order: open regel of None; klaar: afgehandelde regel of None. None = nergens te vinden."""
    if klaar and klaar["status"] in BEMET_VERZONDEN:
        return VERZONDEN
    if klaar or (order and (order["nog"] == 0 or vinkje == "klaar")):
        return GEREED
    if order:
        return IN_PRODUCTIE if vinkje else GEPLAND
    return None


def _uit_project(open_, klaar, hoofd, bekend, uitgenodigd):
    """De regels die bij een gevolgd project horen, ook als ze al gereed zijn. Wat al verzonden was voordat
    het project gevolgd werd niet: de verzenddatum is dan onbekend."""
    regels = {**klaar, **open_}
    gevolgd = hoofd | {s for s, r in bekend.items() if s in regels and r["zichtbaar"] and r["status"] != VERZONDEN}
    projecten = {_groep(regels[s]) for s in gevolgd}
    projecten = {g for g in projecten if g[0] in uitgenodigd and g[1]}
    return {s for s, r in regels.items()
            if _groep(r) in projecten and not assemblage.is_lak(s[1]) and not is_arbeid(s[1])
            and (s not in klaar or klaar[s]["status"] not in assemblage.AFGEHANDELD)}


def bepaal(orders, afgehandeld, vinkjes, bekend, uitgenodigd, voorstellen, vandaag):
    """
    orders/afgehandeld: uit de laatste import; vinkjes: {sleutel: status}; bekend: {sleutel: rij in
    klant_orders}; uitgenodigd: klantnamen met een actieve uitnodiging; voorstellen: {sleutel: datum}.
    Geeft (rijen om te bewaren, nieuwe voorstellen, sleutels van vervallen voorstellen).
    """
    open_, klaar = {sleutel(o): o for o in orders}, {sleutel(a): a for a in afgehandeld}
    nieuw = {s for s, o in open_.items() if volgbaar(o) and o["klant"].strip() in uitgenodigd}
    nieuw |= _uit_project(open_, klaar, nieuw, bekend, uitgenodigd)
    kleur = bepaal_kleuren(orders, afgehandeld)
    rijen, voorstel, vervallen = [], [], []
    for s in sorted(nieuw | set(bekend)):
        oud, order = bekend.get(s), open_.get(s)
        bron = order or klaar.get(s)
        status = _status(order, klaar.get(s), vinkjes.get(s))
        klant = str((bron or {}).get("klant") or "").strip()
        if status is None or assemblage.is_lak(s[1]) or (oud and klant != oud["klant"] and s not in nieuw):
            if oud["zichtbaar"]:
                rijen.append({**oud, "zichtbaar": False})
            if s in voorstellen:
                vervallen.append(s)
            continue
        # Andere klant dan eerst: niets van de vorige klant overnemen
        zelfde = oud if oud and oud["klant"] == klant else None
        rij = {**(zelfde or {}), "productienummer": s[0], "artikelnummer": s[1], "klant": klant,
               "status": status}
        if order:
            ral = kleur(order, (zelfde or {}).get("omschrijving"))
            rij.update(project=order["project"],
                       omschrijving=order["omschrijving"] + (KLEUR + ral if ral else ""),
                       aantal=order["nog"] + order["gemaakt"])
        elif oud is None:  # al gereed op het moment dat het project gevolgd wordt
            ral = kleur(bron)
            rij.update(project=bron["project"], omschrijving=bron["omschrijving"] + (KLEUR + ral if ral else ""),
                       aantal=bron["aantal"])
        elif zelfde is None:
            rij.update({k: oud[k] for k in ("project", "omschrijving", "aantal")})
        if "pm_tws" in bron or not zelfde:  # een import van voor deze versie kent het bij gereed niet
            rij["potmeter"], rij["tandwielset"] = potmeter_en_tws(bron.get("pm_tws"))
        rij["hoofdproduct"] = assemblage.in_overzicht(s[1], bron.get("omschrijving") or rij["omschrijving"])
        rij["verzonden_op"] = (((zelfde or {}).get("verzonden_op") or vandaag.isoformat())
                               if status == VERZONDEN else None)
        rij["zichtbaar"] = status != VERZONDEN or (
            vandaag - dt.date.fromisoformat(rij["verzonden_op"])).days <= DAGEN_NA_VERZENDEN

        datum = (order or (bron if oud is None else {})).get("leverdatum") or None
        gezien = (zelfde or {}).get("leverdatum")
        rij["leverdatum"] = gezien or datum
        if order and gezien and datum and datum != gezien and status != VERZONDEN:
            if voorstellen.get(s) != datum:
                voorstel.append({"productienummer": s[0], "artikelnummer": s[1], "leverdatum": datum})
        elif s in voorstellen and (order or status == VERZONDEN):
            vervallen.append(s)
        if rij != oud:
            rijen.append(rij)
    return rijen, voorstel, vervallen


def _alles(supabase, tabel, velden, volgorde):
    rijen = []
    while True:
        vraag = supabase.table(tabel).select(velden)
        for veld in volgorde:
            vraag = vraag.order(veld)
        deel = vraag.range(len(rijen), len(rijen) + BLOK - 1).execute().data or []
        rijen += deel
        if len(deel) < BLOK:
            return rijen


def _gegevens(supabase, naam):
    antwoord = supabase.table("gegevens").select("data").eq("naam", naam).execute().data or []
    return antwoord[0].get("data") if antwoord else None


def geef_door(planning, klantendb, vandaag=None):
    """Leest de productieplanning (wijzigt daar niets) en werkt de klantendatabase bij. Geeft het aantal
    gewijzigde orders. Een ontbrekende of lege import doet niets: orders verdwijnen dan niet."""
    vandaag = vandaag or dt.date.today()
    orders = _gegevens(planning, assemblage.NAAM)
    afgehandeld = _gegevens(planning, assemblage.NAAM_AFGEHANDELD)
    if not orders or afgehandeld is None:
        raise RuntimeError("Assemblageplanning nog niet (opnieuw) geimporteerd; niets doorgegeven.")
    nummers = ("productienummer", "artikelnummer")
    vinkjes = {sleutel(r): r["status"] for r in
               _alles(planning, "assemblage_status", "productienummer, artikelnummer, status", nummers)}
    uitgenodigd = {r["klant"] for r in _alles(klantendb, KLANTEN, "user_id, klant, actief", ("user_id",))
                   if r["actief"]}
    velden = ("productienummer, artikelnummer, klant, project, omschrijving, aantal, leverdatum, "
              "status, verzonden_op, zichtbaar, potmeter, tandwielset, hoofdproduct")
    bekend = {sleutel(r): r for r in _alles(klantendb, ORDERS, velden, nummers)}
    voorstellen = {sleutel(r): r["leverdatum"] for r in
                   _alles(klantendb, VOORSTELLEN, "productienummer, artikelnummer, leverdatum", nummers)}

    rijen, voorstel, vervallen = bepaal(orders, afgehandeld, vinkjes, bekend, uitgenodigd,
                                        voorstellen, vandaag)
    nu = dt.datetime.now(dt.timezone.utc).isoformat()
    if rijen:
        klantendb.table(ORDERS).upsert([{**r, "bijgewerkt": nu} for r in rijen],
                                       on_conflict="productienummer,artikelnummer").execute()
    if voorstel:
        klantendb.table(VOORSTELLEN).upsert([{**v, "aangemaakt": nu, "gemeld": False} for v in voorstel],
                                            on_conflict="productienummer,artikelnummer").execute()
    for nummer, artikel in vervallen:
        (klantendb.table(VOORSTELLEN).delete().eq("productienummer", nummer)
         .eq("artikelnummer", artikel).execute())
    return len(rijen)
