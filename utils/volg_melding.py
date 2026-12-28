"""
Orders volgen: welke meldingen (ntfy) moeten naar wie. Zonder Streamlit, zodat het te testen is.
order_volgen.py (Windows Taakplanner) roept stuur_volg_meldingen elke 10 minuten aan.

Meldingen per gevolgde order: gestart (de eerste keer), leverdatum gewijzigd en gereed.
Alleen wie (nog) orders mag volgen (vinkje in Gebruikers, of de beheerder) krijgt meldingen.
Na "gereed" stopt het volgen. Iedereen heeft een eigen kanaal (tabel volg_kanalen).

Gereed:
- verspaning: de order staat niet meer open in Bemet (OI_INPRO);
- assemblage: vinkje Gereed, of volgens de assemblage-export is er niets meer te maken.
"""
import datetime as dt

from utils import assemblage
from utils.alle_regels import alle_regels
from utils.importeren import basis_productienummer
from utils.ntfy import NORMAAL, ntfy_instellingen, verstuur_melding

VERSPANING, ASSEMBLAGE = "verspaning", "assemblage"
TABEL, KANALEN = "order_volgers", "volg_kanalen"
# Vinkjes van de assemblage die betekenen dat er aan de order gewerkt wordt
ASSEMBLAGE_GESTART = {"bouwen", "spuiten", "afbouwen"}


def regel_sleutel(rij, nummerveld="productienummer"):
    return (str(rij.get(nummerveld) or "").strip(), str(rij.get("artikelnummer") or "").strip())


def per_order(regels, nummerveld):
    """{(nummer, artikel): regel}; bij dubbele regels telt de vroegste leverdatum en de rest opgeteld."""
    uit = {}
    for r in regels or []:
        sleutel = regel_sleutel(r, nummerveld)
        if nummerveld == "ordernummer":
            sleutel = (basis_productienummer(sleutel[0]), sleutel[1])
        datum = str(r.get("leverdatum") or "")[:10]
        oud = uit.get(sleutel)
        if oud is None:
            uit[sleutel] = {**r, "leverdatum": datum, "open": r.get("nog", 1) != 0}
        else:
            oud["leverdatum"] = min(d for d in (oud["leverdatum"], datum) if d) if oud["leverdatum"] or datum else ""
            oud["open"] = oud["open"] or r.get("nog", 1) != 0
    return uit


def _datum_tekst(iso):
    try:
        return dt.date.fromisoformat(iso).strftime("%d-%m-%Y")
    except ValueError:
        return "onbekend"


def gebeurtenissen(laatste, order, gestart):
    """
    laatste: wat al gemeld is (None = net aangevinkt: alleen onthouden, niet melden).
    order: de regel uit de laatste import, of None als die er niet (meer) is.
    Geeft (teksten, nieuwe stand); stand None = order gereed, volgen stoppen.
    """
    if order is None or not order["open"]:
        return ["gereed"], None
    gestart_eerder = bool(laatste and laatste.get("gestart"))
    stand = {"gestart": gestart or gestart_eerder, "leverdatum": order["leverdatum"]}
    if laatste is None:
        return [], stand
    teksten = []
    if gestart and not gestart_eerder:
        teksten.append("gestart")
    if order["leverdatum"] != laatste.get("leverdatum", ""):
        teksten.append(f"leverdatum {_datum_tekst(laatste.get('leverdatum', ''))} -> "
                       f"{_datum_tekst(order['leverdatum'])}")
    return teksten, stand


def regel_tekst(volg, order, teksten):
    delen = [f"Order {volg['productienummer']}", volg["artikelnummer"],
             (order or {}).get("klant") or (order or {}).get("omschrijving") or ""]
    plek = "Assemblage" if volg["bron"] == ASSEMBLAGE else "Verspaning"
    return f"{' · '.join(d for d in delen if d)}\n{plek}: {', '.join(teksten)}"


def _gegevens(supabase, naam):
    antwoord = supabase.table("gegevens").select("data").eq("naam", naam).execute().data or []
    return antwoord[0].get("data") if antwoord else None


def _verspaning_gestart(supabase, nummer):
    rijen = (supabase.table("order_starts").select("productieordernr")
             .like("productieordernr", f"{nummer}%").execute().data or [])
    return any(basis_productienummer(r["productieordernr"]) == basis_productienummer(nummer) for r in rijen)


def _filter(vraag, volg):
    for veld in ("email", "bron", "productienummer", "artikelnummer"):
        vraag = vraag.eq(veld, volg[veld])
    return vraag


def _bewaar(supabase, volg, stand):
    if stand is None:
        _filter(supabase.table(TABEL).delete(), volg).execute()
    elif stand != volg.get("laatste"):
        _filter(supabase.table(TABEL).update({"laatste": stand}), volg).execute()


def _mag_volgen(supabase, geheim):
    """E-mailadressen die meldingen mogen krijgen."""
    rijen = supabase.table("gebruikers_toegang").select("email, mag_volgen").execute().data or []
    mag = {str(r["email"]).strip().lower() for r in rijen if r.get("mag_volgen")}
    return mag | {str(geheim.get("BEHEERDER_EMAIL") or "").strip().lower()}


def stuur_volg_meldingen(supabase, geheim):
    """
    Geeft (aantal verstuurde meldingen, foutteksten). Per persoon hooguit één melding met alle
    wijzigingen; lukt versturen niet, dan blijft de stand staan en gaat het de volgende keer mee.
    """
    volgers = supabase.table(TABEL).select("*").execute().data or []
    if volgers:
        mag = _mag_volgen(supabase, geheim)
        volgers = [v for v in volgers if v["email"] in mag]
    if not volgers:
        return 0, []
    kanalen = {r["email"]: r["kanaal"] for r in supabase.table(KANALEN).select("*").execute().data or []}
    orders = {
        VERSPANING: per_order(_gegevens(supabase, "orders"), "ordernummer"),
        ASSEMBLAGE: per_order(_gegevens(supabase, assemblage.NAAM), "productienummer"),
    }
    vinkjes = {}
    if any(v["bron"] == ASSEMBLAGE for v in volgers):
        vinkjes = {regel_sleutel(r): r["status"] for r in
                   alle_regels(lambda: supabase.table("assemblage_status")
                               .select("productienummer, artikelnummer, status"),
                               ("productienummer", "artikelnummer"))}

    per_persoon = {}
    for volg in volgers:
        instellingen = ntfy_instellingen({**geheim, "VOLG": kanalen.get(volg["email"])}, "VOLG")
        # Geen kanaal, of de lijst is leeg/niet gelezen: niets doen (niet ten onrechte "gereed")
        if instellingen is None or not orders[volg["bron"]]:
            continue
        sleutel = regel_sleutel(volg)
        order = orders[volg["bron"]].get(sleutel)
        if volg["bron"] == ASSEMBLAGE:
            status = vinkjes.get(sleutel)
            if status == "klaar" and order:
                order = {**order, "open": False}
            gestart = status in ASSEMBLAGE_GESTART
        else:
            gestart = order is not None and _verspaning_gestart(supabase, volg["productienummer"])
        teksten, stand = gebeurtenissen(volg.get("laatste"), order, gestart)
        if teksten:
            per_persoon.setdefault(volg["email"], (instellingen, []))[1].append(
                (volg, stand, regel_tekst(volg, order, teksten)))
        else:
            _bewaar(supabase, volg, stand)

    verstuurd, fouten = 0, []
    for email, (instellingen, regels) in per_persoon.items():
        titel = (f"Gevolgde order {regels[0][0]['productienummer']}" if len(regels) == 1
                 else f"{len(regels)} wijzigingen in gevolgde orders")
        try:
            verstuur_melding(instellingen, titel, "\n\n".join(r[2] for r in regels), NORMAAL, ("bell",))
        except RuntimeError as fout:
            fouten.append(str(fout))
            continue
        verstuurd += 1
        for volg, stand, _ in regels:
            _bewaar(supabase, volg, stand)
    return verstuurd, fouten
