"""
Ophalen en opslaan voor de Tijdsanalyse en het signaal 'Bemet aanpassen'.
De berekening zelf staat in utils/tijden.py (zonder database).

Tabel bemet_aanpassingen (sql/2026-12-bemet-aanpassingen.sql): wanneer de beheerder
'Aangepast in Bemet' aanvinkte, per artikelnummer en soort (instel / cyclus).
Alleen de beheerder mag die tabel lezen en vullen (Row Level Security).
"""
import streamlit as st

from utils.ntfy import ntfy_instellingen, verstuur_melding
from utils.opslag import ONTHOUDEN, data_versie, laad_gegevens, nieuwe_versie
from utils.tijden import geplande_tijden, melding_tekst, nieuw_naar_oud, signalen_per_artikel, tijden_regels

NTFY_KANAAL = "NTFY_KANAAL_TIJDEN"
KOLOMMEN = (
    "productieordernr, artikelnummer, machine, bewerkingsplaats, operator, insteller, "
    "insteltijd_min, cyclustijd_sec, geplande_insteltijd_min, geplande_cyclustijd_sec, aangemaakt_op"
)
STUK = 1000  # Supabase geeft per keer hooguit 1000 regels


def _alle_regels(vraag):
    """Alle regels van een vraag, in stukken van STUK (anders stopt Supabase bij 1000)."""
    uitkomst, begin = [], 0
    while True:
        stuk = vraag.range(begin, begin + STUK - 1).execute().data or []
        uitkomst += stuk
        if len(stuk) < STUK:
            return uitkomst
        begin += STUK


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _registraties(_supabase, _versie):
    # Alleen regels met een ingevulde tijd; zonder try/except: bij een fout onthoudt Streamlit niets
    vraag = (
        _supabase.table("afkeur_registraties").select(KOLOMMEN)
        .or_("insteltijd_min.not.is.null,cyclustijd_sec.not.is.null")
        .order("aangemaakt_op", desc=True)
    )
    return _alle_regels(vraag)


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _aanpassingen(_supabase, _gebruiker, _versie):
    # _gebruiker in de sleutel: wat je mag lezen hangt af van wie je bent (Row Level Security)
    return _supabase.table("bemet_aanpassingen").select("artikelnummer, soort, aangepast_op").execute().data or []


def laad_registraties(supabase):
    return _registraties(supabase, data_versie())


def laad_aanpassingen(supabase, gebruiker):
    """Lijst met aanpassingen; leeg als de tabel (nog) niet bestaat of niet leesbaar is."""
    try:
        return _aanpassingen(supabase, gebruiker, data_versie())
    except Exception:
        return []


def tijden_regels_en_signalen(supabase, gebruiker):
    """(regels, signalen per artikel) voor de pagina en de teller op het Dashboard."""
    weekbezetting, _ = laad_gegevens("weekbezetting")
    regels = tijden_regels(laad_registraties(supabase), geplande_tijden(weekbezetting))
    return regels, signalen_per_artikel(regels, laad_aanpassingen(supabase, gebruiker))


def aantal_bemet_aanpassen(supabase, gebruiker):
    """Aantal artikelen met een open signaal 'Bemet aanpassen' (0 als het niet lukt)."""
    try:
        return len(tijden_regels_en_signalen(supabase, gebruiker)[1])
    except Exception:
        return 0


def bewaar_aangepast(supabase, artikelnummer, soort, oude_tijd, advies):
    """'Aangepast in Bemet' vastleggen; daarna telt het signaal pas weer bij nieuwe registraties."""
    supabase.table("bemet_aanpassingen").insert(
        {"artikelnummer": artikelnummer, "soort": soort, "oude_tijd": oude_tijd, "advies_tijd": advies}
    ).execute()
    nieuwe_versie()


def melding_na_registratie(supabase, geheim, artikelnummer, weekbezetting):
    """
    Na het opslaan van een afkeur met insteltijd/cyclustijd: pushmelding 'Bemet aanpassen'
    als dit artikel nu een signaal heeft. Het signaal kijkt naar de nieuwste registraties,
    dus de melding komt alleen als de registratie die net is opgeslagen meetelt.
    Geeft True als er een melding ging; een fout komt door.
    """
    push = ntfy_instellingen(geheim, NTFY_KANAAL)
    if not push or not artikelnummer:
        return False
    rijen = (
        supabase.table("afkeur_registraties").select(KOLOMMEN)
        .eq("artikelnummer", artikelnummer)
        .order("aangemaakt_op", desc=True).limit(20)
        .execute().data or []
    )
    regels = tijden_regels(rijen, geplande_tijden(weekbezetting))
    try:  # alleen de beheerder kan dit lezen; voor anderen telt het zonder
        aanpassingen = (
            supabase.table("bemet_aanpassingen").select("artikelnummer, soort, aangepast_op")
            .eq("artikelnummer", artikelnummer).execute().data or []
        )
    except Exception:
        aanpassingen = []
    signalen = signalen_per_artikel(regels, aanpassingen).get(str(artikelnummer).strip()) or {}
    # Alleen soorten waarvoor de net opgeslagen registratie zelf meetelt (geen herhaling)
    nieuwste = nieuw_naar_oud(regels)[0] if regels else None
    signalen = {
        soort: s for soort, s in signalen.items()
        if nieuwste and nieuwste[soort] is not None and nieuwste[f"plan_{soort}"] is not None
    }
    if not signalen:
        return False
    verstuur_melding(push, *melding_tekst(artikelnummer, signalen), labels=("stopwatch",))
    return True
