"""
Opslag voor de pagina Gereedschap testen (Supabase).

Tabellen : gereedschap_testen, gereedschap_parameters, leveranciers
Bucket   : gereedschap (mappen fotos/ en logos/)
Benchmark: geldt per artikelnummer + bewerking
"""

import uuid
from pathlib import Path

import streamlit as st

BUCKET = "gereedschap"


def _sb():
    return st.session_state.supabase


def huidige_email():
    """E-mailadres van de ingelogde gebruiker (of leeg)."""
    try:
        antwoord = _sb().auth.get_user()
        return antwoord.user.email if antwoord and antwoord.user else ""
    except Exception:
        return ""


def _schoon(rij):
    """Lege tekstvelden worden None, zodat Supabase ze als leeg opslaat."""
    return {k: (None if v == "" else v) for k, v in rij.items()}


# ---------------- Tests ----------------

@st.cache_data(ttl=120, show_spinner=False)
def laad_tests():
    """Alle tests, nieuwste eerst."""
    antwoord = (
        _sb().table("gereedschap_testen")
        .select("*")
        .order("aangemaakt", desc=True)
        .execute()
    )
    return antwoord.data or []


def bewaar_test(test):
    """Nieuwe test opslaan. Geeft de opgeslagen regel terug."""
    rij = _schoon(dict(test))
    rij["ingevoerd_door"] = huidige_email()
    rij.pop("id", None)
    antwoord = _sb().table("gereedschap_testen").insert(rij).execute()
    laad_tests.clear()
    return antwoord.data[0] if antwoord.data else None


def zet_benchmark(test):
    """Maak deze test de benchmark; de oude benchmark (zelfde artikel + bewerking) gaat uit."""
    tabel = _sb().table("gereedschap_testen")
    oud = tabel.update({"is_benchmark": False}).eq("bewerking", test["bewerking"])
    if test.get("artikelnummer"):
        oud = oud.eq("artikelnummer", test["artikelnummer"])
    else:
        oud = oud.is_("artikelnummer", "null")
    oud.execute()
    tabel.update({"is_benchmark": True}).eq("id", test["id"]).execute()
    laad_tests.clear()


def verwijder_test(test_id):
    _sb().table("gereedschap_testen").delete().eq("id", test_id).execute()
    laad_tests.clear()


def zoek_benchmark(tests, bewerking, artikelnummer):
    """De benchmark die bij dit artikel + deze bewerking hoort (of None)."""
    for t in tests:
        if (t.get("is_benchmark") and t.get("bewerking") == bewerking
                and (t.get("artikelnummer") or None) == (artikelnummer or None)):
            return t
    return None


def unieke_waarden(tests, veld):
    """Gesorteerde lijst van alles wat al eens is ingevuld (voor keuzelijsten)."""
    return sorted({str(t[veld]).strip() for t in tests if t.get(veld)})


# ---------------- Parameters ----------------

@st.cache_data(ttl=300, show_spinner=False)
def laad_parameters():
    antwoord = (
        _sb().table("gereedschap_parameters")
        .select("*")
        .order("volgorde")
        .order("naam")
        .execute()
    )
    return antwoord.data or []


def parameters_voor(bewerking):
    return [p for p in laad_parameters() if p["bewerking"] == bewerking]


def voeg_parameter_toe(bewerking, naam, eenheid):
    _sb().table("gereedschap_parameters").insert({
        "bewerking": bewerking,
        "naam": naam.strip(),
        "eenheid": (eenheid or "").strip() or None,
        "aangemaakt_door": huidige_email(),
    }).execute()
    laad_parameters.clear()


# ---------------- Leveranciers ----------------

@st.cache_data(ttl=300, show_spinner=False)
def laad_leveranciers():
    antwoord = (
        _sb().table("leveranciers").select("*").order("naam").execute()
    )
    return antwoord.data or []


def voeg_leverancier_toe(naam):
    naam = naam.strip()
    bestaand = [l for l in laad_leveranciers() if l["naam"].lower() == naam.lower()]
    if bestaand:
        return bestaand[0]
    antwoord = _sb().table("leveranciers").insert({
        "naam": naam,
        "aangemaakt_door": huidige_email(),
    }).execute()
    laad_leveranciers.clear()
    return antwoord.data[0] if antwoord.data else None


def zet_logo(leverancier_id, bestand):
    """Logo uploaden (alleen beheerder) en koppelen aan de leverancier."""
    pad = _upload(bestand, "logos")
    _sb().table("leveranciers").update({"logo_pad": pad}).eq("id", leverancier_id).execute()
    laad_leveranciers.clear()
    maak_link.clear()


# ---------------- Bestanden ----------------

def _upload(bestand, map_naam):
    """Een geüpload bestand (st.file_uploader / st.camera_input) in de bucket zetten."""
    extensie = Path(bestand.name).suffix.lower() or ".jpg"
    pad = f"{map_naam}/{uuid.uuid4().hex}{extensie}"
    _sb().storage.from_(BUCKET).upload(
        pad,
        bestand.getvalue(),
        {"content-type": bestand.type or "image/jpeg"},
    )
    return pad


def upload_fotos(bestanden):
    """Meerdere foto's uploaden; geeft de lijst met paden terug."""
    return [_upload(b, "fotos") for b in bestanden if b is not None]


@st.cache_data(ttl=3000, show_spinner=False)
def maak_link(pad):
    """Tijdelijke link (1 uur) om een foto of logo te tonen."""
    if not pad:
        return None
    try:
        antwoord = _sb().storage.from_(BUCKET).create_signed_url(pad, 3600)
        return antwoord.get("signedURL") or antwoord.get("signedUrl")
    except Exception:
        return None


def logo_link(leverancier_naam):
    """Link naar het logo van een leverancier (of None)."""
    for l in laad_leveranciers():
        if l["naam"] == leverancier_naam:
            return maak_link(l.get("logo_pad"))
    return None