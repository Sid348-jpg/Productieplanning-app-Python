"""
Pushmelding (ntfy, zie utils/ntfy.py) bij het wekelijks onderhoud: oranje 1 keer,
rood dagelijks tot iemand 'Monteur ingezet' meldt.

Instellingen in de secrets (.streamlit/secrets.toml en de secrets van Streamlit Cloud):
    NTFY_KANAAL_ONDERHOUD = "..."     # lange, onraadbare kanaalnaam
    APP_URL = "https://..."           # optioneel: tikken op de melding opent de app

Gebruikt door de pagina Wekelijks onderhoud en door onderhoud_herinnering.py
(dagelijks via Taakplanner).
"""
from utils.alle_regels import alle_regels
from utils.ntfy import ntfy_instellingen, verstuur_melding
from utils.onderhoud import laatste_controle, melding_tekst, oranje_melding_nodig, rood_herinnering_nodig

NTFY_KANAAL = "NTFY_KANAAL_ONDERHOUD"


def melding_ingesteld(instellingen):
    return ntfy_instellingen(instellingen, NTFY_KANAAL) is not None


def _claim(supabase, controle, vandaag):
    """Datum van de laatste melding alvast zetten (kolom laatste_mail_op). Alleen als dat
    lukt (niemand anders was ons voor), gaat de melding: zo komt er nooit dubbel een melding."""
    antwoord = (
        supabase.table("onderhoud_controles")
        .update({"laatste_mail_op": vandaag.isoformat()})
        .eq("id", controle["id"])
        .or_(f"laatste_mail_op.is.null,laatste_mail_op.lt.{vandaag.isoformat()}")
        .execute()
    )
    return bool(antwoord.data)


def _terugzetten(supabase, controle):
    supabase.table("onderhoud_controles").update(
        {"laatste_mail_op": controle.get("laatste_mail_op")}
    ).eq("id", controle["id"]).execute()


def melding_bij_controle(supabase, instellingen, controle, storingen_per_id, vandaag):
    """Pushmelding sturen als deze controle daar om vraagt. Geeft True als er een melding ging.
    Lukt het versturen niet, dan wordt de datum teruggezet (volgende keer opnieuw) en komt
    de fout door."""
    push = ntfy_instellingen(instellingen, NTFY_KANAAL)
    if not push:
        return False
    if not (oranje_melding_nodig(controle) or rood_herinnering_nodig(controle, storingen_per_id, vandaag)):
        return False
    if not _claim(supabase, controle, vandaag):
        return False
    try:
        verstuur_melding(push, *melding_tekst(controle))
    except Exception:
        _terugzetten(supabase, controle)  # morgen (of bij de volgende keer) opnieuw proberen
        raise
    return True


def dagelijkse_herinneringen(supabase, instellingen, vandaag):
    """Alle rode controles langs die nog geen monteur hebben: vandaag een melding.
    Geeft (aantal verstuurd, foutmeldingen)."""
    if not melding_ingesteld(instellingen):
        return 0, []
    alle = alle_regels(lambda: supabase.table("onderhoud_controles").select("*"))
    # Alleen de laatste controle per machine telt (een nieuwere controle vervangt de oude)
    laatste = [laatste_controle(alle, m) for m in {c.get("machine") for c in alle}]
    rood = [c for c in laatste if c and c.get("status") == "rood" and not c.get("monteur_ingezet_op")]
    ids = [str(c["storing_id"]) for c in rood if c.get("storing_id")]
    storingen = {}
    if ids:
        for s in supabase.table("storingen").select("id, status").in_("id", ids).execute().data or []:
            storingen[str(s["id"])] = s
    verstuurd, fouten = 0, []
    for controle in rood:
        try:
            if melding_bij_controle(supabase, instellingen, controle, storingen, vandaag):
                verstuurd += 1
        except Exception as fout:
            fouten.append(f"{controle.get('machine')}: {fout}")
    return verstuurd, fouten
