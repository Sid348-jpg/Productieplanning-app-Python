"""Meetrapporten uploaden en (ook later) bij een registratie voegen."""

import re
import time
import unicodedata

BUCKET = "meetrapporten"
SQL_BESTAND = "sql/2027-01-meetrapport-bijvoegen.sql"


def veilige_naam(naam):
    """Bestandsnaam veilig maken voor opslag (geen spaties of vreemde tekens)."""
    naam = unicodedata.normalize("NFD", naam)
    naam = "".join(teken for teken in naam if unicodedata.category(teken) != "Mn")
    return re.sub(r"[^a-zA-Z0-9._-]", "_", naam)


def upload(supabase, productieordernr, bestanden):
    """Bestanden in de opslag zetten; geeft [{"naam", "pad"}] voor de kolom meetrapporten."""
    map_naam = re.sub(r"[^a-zA-Z0-9_-]", "_", str(productieordernr))
    geupload = []
    for i, bestand in enumerate(bestanden or []):
        pad = f"{map_naam}/{int(time.time() * 1000)}_{i}_{veilige_naam(bestand.name)}"
        try:
            supabase.storage.from_(BUCKET).upload(
                pad,
                bestand.getvalue(),
                {"content-type": bestand.type or "application/octet-stream"},
            )
        except Exception as fout:
            raise Exception(f"Uploaden van {bestand.name} mislukt: {fout}")
        geupload.append({"naam": bestand.name, "pad": pad})
    return geupload


def voeg_toe(supabase, registratie_id, productieordernr, bestanden):
    """Rapporten bij een bestaande registratie voegen. Gaat via een databasefunctie, want een
    gewone gebruiker mag registraties niet wijzigen (wel een rapport toevoegen)."""
    geupload = upload(supabase, productieordernr, bestanden)
    try:
        supabase.rpc(
            "meetrapport_bijvoegen",
            {"p_registratie": int(registratie_id), "p_bestanden": geupload},
        ).execute()
    except Exception as fout:
        if getattr(fout, "code", None) == "PGRST202":
            raise Exception(f"voer eerst {SQL_BESTAND} uit in Supabase")
        raise
