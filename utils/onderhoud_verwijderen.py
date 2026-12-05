# Een controle van Wekelijks onderhoud verwijderen (alleen de beheerder, Siddiq), bijv. een
# test of een onterechte melding. Haalt ook weg wat erbij hoort:
#   - de foto's van de controle (opslag onderhoudsfotos);
#   - de storingsmelding die bij rood automatisch is aangemaakt, met de foto's daarvan
#     (opslag storingsfotos).
# Orders die door die storing zijn gestopt, blijven gestopt: de app noemt ze, zodat ze in de
# planning opnieuw gestart kunnen worden als dat nodig is.
# Database-rechten (Row Level Security): alleen siddiq.klein@degierdrivesystems.com mag
# controles en onderhoudsfoto's verwijderen (sql/2026-12-wekelijks-onderhoud.sql).

ONDERHOUD_BUCKET = "onderhoudsfotos"
STORING_BUCKET = "storingsfotos"


def _paden(fotos):
    return [f["pad"] for f in fotos or [] if isinstance(f, dict) and f.get("pad")]


def controle_tekst(controle, tijd_tekst=str):
    """Korte omschrijving voor de keuzelijst, bijv. '2026-W49 · Sprint 50 · rood · Siddiq 04-12-2026 23:38'."""
    return " · ".join(
        str(deel) for deel in [
            controle.get("week") or "",
            controle.get("machine") or "",
            controle.get("status") or "",
            f"{controle.get('ingevuld_door') or ''} {tijd_tekst(controle.get('ingevuld_op'))}".strip(),
        ] if str(deel).strip()
    )


def verwijder_controle(supabase, controle):
    """
    Verwijdert de controle en wat erbij hoort. Geeft (gelukt, waarschuwingen) terug.
    Lukt het verwijderen van de controle zelf niet, dan wordt er niets anders verwijderd.
    """
    waarschuwingen = []

    # 1. De controle zelf (Row Level Security: geen regel terug = geen recht)
    weg = supabase.table("onderhoud_controles").delete().eq("id", controle["id"]).execute()
    if not weg.data:
        return False, ["De controle is niet verwijderd: alleen de beheerder mag dat."]

    # 2. Foto's van de controle
    paden = _paden(controle.get("fotos"))
    if paden:
        try:
            supabase.storage.from_(ONDERHOUD_BUCKET).remove(paden)
        except Exception as fout:
            waarschuwingen.append(f"Foto's van de controle konden niet verwijderd worden: {fout}")

    # 3. De storingsmelding die bij rood is aangemaakt, met foto's
    storing_id = controle.get("storing_id")
    if storing_id:
        try:
            storing = (
                supabase.table("storingen").select("id, fotos").eq("id", storing_id).execute().data
                or []
            )
            if storing:
                weg = supabase.table("storingen").delete().eq("id", storing_id).execute()
                if not weg.data:
                    waarschuwingen.append(
                        f"Storingsmelding {storing_id} is niet verwijderd (geen recht). "
                        "Verwijder hem op de pagina Storingen."
                    )
                else:
                    paden = _paden(storing[0].get("fotos"))
                    if paden:
                        try:
                            supabase.storage.from_(STORING_BUCKET).remove(paden)
                        except Exception as fout:
                            waarschuwingen.append(
                                f"Foto's van de storingsmelding konden niet verwijderd worden: {fout}"
                            )
        except Exception as fout:
            waarschuwingen.append(
                f"Storingsmelding {storing_id} kon niet verwijderd worden: {fout}. "
                "Verwijder hem op de pagina Storingen."
            )

        # Orders die door die storing zijn gestopt: noemen (niet automatisch weer starten)
        try:
            gestopt = (
                supabase.table("order_starts").select("productieordernr, machine")
                .eq("gestopt_door_storing", str(storing_id)).execute().data
                or []
            )
        except Exception:
            gestopt = []
        if gestopt:
            orders = ", ".join(
                sorted({f"{r.get('productieordernr')} ({r.get('machine')})" for r in gestopt})
            )
            waarschuwingen.append(
                f"Deze orders zijn door de storing gestopt en staan nog op Gestopt: {orders}. "
                "Start ze opnieuw in de planning als ze door moeten lopen."
            )

    return True, waarschuwingen
