"""
Oude gegevens echt verwijderen (alleen de beheerder). Per pagina een functie die kiest wat weg
mag, en één die het verwijdert. Wat de app nog nodig heeft, blijft altijd staan:
- Controle: orders die nog openstaan in Bemet, of waarvan nog een bewerking loopt;
- Storingen: open meldingen, en meldingen die bij een bewaarde wekelijkse controle horen;
- Wekelijks onderhoud: de laatste controle van elke machine (die bepaalt de kleur).
"""

from utils.meetrapporten import BUCKET as MEETRAPPORTEN

ONDERHOUDSFOTOS = "onderhoudsfotos"
STORINGSFOTOS = "storingsfotos"
STUK = 100  # zoveel regels per keer verwijderen


def order_nr(waarde):
    """Ordernummer zonder /001, zodat Bemet en de app altijd op elkaar passen."""
    return str(waarde or "").strip().split("/")[0].strip()


def _paden(rijen, kolom):
    return [b["pad"] for r in rijen for b in r.get(kolom) or [] if isinstance(b, dict) and b.get("pad")]


def kies_orders(nrs, starts, registraties, open_orders, tot, lokale_tijd):
    """
    Van de orders in de Controle-lijst (nrs) de boekingen die weg mogen: alles van de order,
    als de laatste boeking op of vóór de datum 'tot' is. Hele orders, want een halve order
    geeft verkeerde statussen en nieuwe meldingen.
    Geeft {"orders", "starts", "registraties", "overgeslagen"}.
    """
    open_orders = {order_nr(o) for o in open_orders}
    per_order = {order_nr(n): ([], []) for n in nrs if order_nr(n)}
    for i, rijen in enumerate((starts, registraties)):
        for r in rijen:
            nr = order_nr(r.get("productieordernr"))
            if nr in per_order:
                per_order[nr][i].append(r)

    uit = {"orders": [], "starts": [], "registraties": [], "overgeslagen": 0}
    for nr, (eigen_starts, eigen_regs) in per_order.items():
        tijden = [r.get("gestopt_op") or r.get("gestart_op") for r in eigen_starts]
        tijden = [lokale_tijd(t) for t in tijden + [r.get("aangemaakt_op") for r in eigen_regs]]
        if (
            nr in open_orders
            or any(not r.get("gestopt_op") for r in eigen_starts)
            or not tijden
            or any(t is None or t.date() > tot for t in tijden)
        ):
            uit["overgeslagen"] += 1
            continue
        uit["orders"].append(nr)
        uit["starts"] += eigen_starts
        uit["registraties"] += eigen_regs
    return uit


def kies_storingen(meldingen, tot, lokale_tijd, gekoppeld=()):
    """Afgesloten meldingen met een einddatum op of vóór 'tot'."""
    gekoppeld = {str(i) for i in gekoppeld}
    weg = []
    for m in meldingen:
        eind = lokale_tijd(m.get("eind_tijd")) if m.get("eind_tijd") else None
        if m.get("status") == "Opgelost" and eind and eind.date() <= tot and str(m["id"]) not in gekoppeld:
            weg.append(m)
    return weg


def kies_controles(controles, tot, lokale_tijd):
    """Wekelijkse controles op of vóór 'tot', behalve de laatste van elke machine."""
    laatste = {}
    for c in controles:
        oud = laatste.get(c.get("machine"))
        if oud is None or str(c.get("ingevuld_op") or "") > str(oud.get("ingevuld_op") or ""):
            laatste[c.get("machine")] = c
    blijft = {c["id"] for c in laatste.values()}
    weg = []
    for c in controles:
        moment = lokale_tijd(c.get("ingevuld_op")) if c.get("ingevuld_op") else None
        if c["id"] not in blijft and moment and moment.date() <= tot:
            weg.append(c)
    return weg


def _verwijder_rijen(supabase, tabel, rijen):
    """Verwijdert de rijen en geeft terug welke echt weg zijn (Row Level Security: geen regel
    terug = geen recht)."""
    weg = []
    for begin in range(0, len(rijen), STUK):
        deel = rijen[begin:begin + STUK]
        antwoord = supabase.table(tabel).delete().in_("id", [r["id"] for r in deel]).execute()
        ids = {str(r["id"]) for r in antwoord.data or []}
        weg += [r for r in deel if str(r["id"]) in ids]
        if len(ids) < len(deel):
            raise Exception(f"niet alles kon uit {tabel} verwijderd worden (geen recht?)")
    return weg


def _verwijder_bestanden(supabase, bucket, paden):
    """Pas na de regels; een achtergebleven bestand is niet erg, dan alleen een waarschuwing."""
    try:
        for begin in range(0, len(paden), STUK):
            supabase.storage.from_(bucket).remove(paden[begin:begin + STUK])
    except Exception as fout:
        return f"De gegevens zijn weg, maar niet alle bestanden konden verwijderd worden: {fout}"
    return None


def verwijder_orders(supabase, keuze):
    """Eerst de registraties, dan de starts. Mislukt het tweede, dan staat de order nog in de
    Controle en kan het opnieuw. Geeft een waarschuwing of None."""
    _verwijder_rijen(supabase, "afkeur_registraties", keuze["registraties"])
    waarschuwing = _verwijder_bestanden(
        supabase, MEETRAPPORTEN, _paden(keuze["registraties"], "meetrapporten"))
    _verwijder_rijen(supabase, "order_starts", keuze["starts"])
    return waarschuwing


def verwijder_storingen(supabase, meldingen):
    _verwijder_rijen(supabase, "storingen", meldingen)
    return _verwijder_bestanden(supabase, STORINGSFOTOS, _paden(meldingen, "fotos"))


def verwijder_controles(supabase, controles):
    _verwijder_rijen(supabase, "onderhoud_controles", controles)
    return _verwijder_bestanden(supabase, ONDERHOUDSFOTOS, _paden(controles, "fotos"))
