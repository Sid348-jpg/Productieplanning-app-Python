"""
Opslag voor de pagina Gereedschap testen (Supabase).

Tabellen : gereedschap_testen, gereedschap_parameters, leveranciers
Bucket   : gereedschap (mappen fotos/ en logos/)
Benchmark: vrij te kiezen. Iedere test kan benchmark zijn (is_benchmark) en
           elke test verwijst zelf naar de benchmark waarmee hij vergeleken
           wordt (benchmark_id). Wijzigen gaat via de databasefunctie
           gereedschap_benchmark_instellen, zodat iedereen dit mag
           (sql/2026-12-gereedschap-benchmark.sql).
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
    from utils.gereedschap_catalogus import nieuwste_prijs
    return nieuwste_prijs(antwoord.data or [], laad_catalogus())


def bewaar_test(test):
    """Nieuwe test opslaan. Geeft de opgeslagen regel terug."""
    rij = _schoon(dict(test))
    rij["ingevoerd_door"] = huidige_email()
    rij.pop("id", None)
    antwoord = _sb().table("gereedschap_testen").insert(rij).execute()
    laad_tests.clear()
    return antwoord.data[0] if antwoord.data else None


def zet_benchmark(test_id, aan):
    """Test wel of niet als benchmark markeren (mag iedereen)."""
    _sb().rpc("gereedschap_benchmark_instellen", {
        "p_test_id": str(test_id), "p_is_benchmark": bool(aan),
    }).execute()
    laad_tests.clear()


def maak_enige_benchmark(test, tests):
    """Per artikel + soort bewerking maar één benchmark: de andere benchmarks met hetzelfde
    artikel, dezelfde bewerking en soort zijn het niet meer. Geeft die tests terug."""
    from utils.gereedschap_kosten import andere_benchmarks

    andere = andere_benchmarks(tests, test)
    for t in andere:
        zet_benchmark(t["id"], False)
    return andere


def melding_vervangen(andere):
    """Tekst voor de gebruiker als een oude benchmark is vervangen (of '')."""
    if not andere:
        return ""
    return (" De vorige benchmark voor dit artikel en deze soort bewerking ("
            + "; ".join(benchmark_label(t) for t in andere) + ") is geen benchmark meer.")


def zet_vergelijk_met(test_id, benchmark_id):
    """Kies met welke benchmark deze test vergeleken wordt (None = geen)."""
    _sb().rpc("gereedschap_benchmark_instellen", {
        "p_test_id": str(test_id),
        "p_benchmark_id": None if benchmark_id is None else str(benchmark_id),
        "p_benchmark_wissen": benchmark_id is None,
    }).execute()
    laad_tests.clear()


def wijzig_test(test_id, velden):
    """Gegevens van een bestaande test wijzigen (mag iedere ingelogde gebruiker,
    zie sql/2026-12-gereedschap-iedereen-wijzigen.sql)."""
    rij = _schoon(dict(velden))
    for veld in ("id", "is_benchmark", "benchmark_id", "ingevoerd_door", "aangemaakt"):
        rij.pop(veld, None)
    _sb().table("gereedschap_testen").update(rij).eq("id", test_id).execute()
    laad_tests.clear()


def verwijder_fotos(paden):
    """Foto's uit de opslag halen; een fout (bijv. geen rechten) stopt niets."""
    if not paden:
        return
    try:
        _sb().storage.from_(BUCKET).remove(list(paden))
    except Exception:
        pass


def verwijder_test(test):
    """Test verwijderen, met zijn foto's. Tests die ermee vergeleken werden
    verliezen die vergelijking (database: on delete set null)."""
    _sb().table("gereedschap_testen").delete().eq("id", test["id"]).execute()
    verwijder_fotos(test.get("fotos") or [])
    laad_tests.clear()


def benchmarks(tests, bewerking=None, behalve=None, soort=None):
    """Alle tests die benchmark zijn (eventueel alleen voor een bewerking en
    soort bewerking). Een benchmark zonder soort (oude test) past bij elke soort."""
    return [t for t in tests if t.get("is_benchmark")
            and (bewerking is None or t.get("bewerking") == bewerking)
            and (not soort or not t.get("soort_bewerking") or t.get("soort_bewerking") == soort)
            and (behalve is None or str(t.get("id")) != str(behalve))]


def benchmark_van(tests, test):
    """De benchmark waarmee deze test vergeleken wordt (of None)."""
    bm_id = test.get("benchmark_id")
    if bm_id is None:
        return None
    for t in tests:
        if str(t.get("id")) == str(bm_id):
            return t
    return None


def benchmark_label(test):
    """Korte omschrijving van een test voor in een keuzelijst."""
    delen = [
        test.get("leverancier") or "-",
        test.get("gereedschap") or test.get("gereedschap_type") or "-",
    ]
    extra = ", ".join(str(x) for x in (test.get("artikelnummer"), test.get("datum")) if x)
    tekst = " - ".join(delen)
    return f"{tekst} ({extra})" if extra else tekst


def unieke_waarden(tests, veld):
    """Gesorteerde lijst van alles wat al eens is ingevuld (voor keuzelijsten)."""
    return sorted({str(t[veld]).strip() for t in tests if t.get(veld)})


# ---------------- Catalogus (prijslijsten) ----------------

@st.cache_data(ttl=300, show_spinner=False)
def laad_catalogus():
    """Alle catalogusregels (iedereen mag lezen). Bestaat de tabel nog niet: lege lijst."""
    try:
        lijst, begin = [], 0
        while True:
            deel = (_sb().table("gereedschap_catalogus")
                    .select("id,leverancier,code,omschrijving,prijs,ean,bijgewerkt")
                    .order("code").order("id").range(begin, begin + 999).execute().data or [])
            lijst += deel
            if len(deel) < 1000:
                return lijst
            begin += 1000
    except Exception:
        return []


def importeer_catalogus(rijen):
    """Prijslijst opslaan (alleen beheerder): bestaande code van dezelfde leverancier wordt
    bijgewerkt (nieuwe prijs), nieuwe codes worden toegevoegd. Er wordt niets verwijderd."""
    import datetime as dt
    nu = dt.datetime.now(dt.timezone.utc).isoformat()
    for begin in range(0, len(rijen), 500):
        deel = [{**r, "bijgewerkt": nu} for r in rijen[begin:begin + 500]]
        _sb().table("gereedschap_catalogus").upsert(deel, on_conflict="leverancier,code").execute()
    laad_catalogus.clear()
    laad_tests.clear()


def tel_wijzigingen(rijen, catalogus):
    """(nieuw, prijs_gewijzigd, ongewijzigd) bij het importeren van deze rijen."""
    bestaand = {(c["leverancier"], c["code"].lower()): c for c in catalogus}
    nieuw = gewijzigd = gelijk = 0
    for r in rijen:
        oud = bestaand.get((r["leverancier"], r["code"].lower()))
        if oud is None:
            nieuw += 1
        elif (oud.get("prijs") is None) != (r["prijs"] is None) or (
                r["prijs"] is not None and abs(float(oud["prijs"]) - r["prijs"]) > 1e-9):
            gewijzigd += 1
        else:
            gelijk += 1
    return nieuw, gewijzigd, gelijk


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


def wijzig_parameter(parameter, naam, eenheid, volgorde, tests):
    """Naam, eenheid en volgorde van een extra parameter wijzigen (Beheer).
    Een nieuwe naam wordt ook in de opgeslagen tests van die bewerking doorgevoerd.
    Bestaat de naam al bij dezelfde bewerking: ValueError."""
    naam = (naam or "").strip()
    if not naam:
        raise ValueError("Vul een naam in.")
    for p in parameters_voor(parameter["bewerking"]):
        if p["id"] != parameter["id"] and p["naam"].lower() == naam.lower():
            raise ValueError(f"'{p['naam']}' bestaat al bij {parameter['bewerking']}.")
    _sb().table("gereedschap_parameters").update({
        "naam": naam,
        "eenheid": (eenheid or "").strip() or None,
        "volgorde": int(volgorde or 0),
    }).eq("id", parameter["id"]).execute()
    oud = parameter["naam"]
    if naam != oud:
        for t in tests:
            waarden = t.get("parameters") or {}
            if t.get("bewerking") == parameter["bewerking"] and oud in waarden:
                nieuw = {(naam if k == oud else k): v for k, v in waarden.items()}
                _sb().table("gereedschap_testen").update({"parameters": nieuw}) \
                    .eq("id", t["id"]).execute()
        laad_tests.clear()
    laad_parameters.clear()


def aantal_tests_met_parameter(parameter, tests):
    """In hoeveel tests (van dezelfde bewerking) deze parameter is ingevuld."""
    return sum(1 for t in tests if t.get("bewerking") == parameter["bewerking"]
               and parameter["naam"] in (t.get("parameters") or {}))


def verwijder_parameter(parameter):
    """Parameter uit de lijst halen. Ingevulde waarden in oude tests blijven bewaard."""
    _sb().table("gereedschap_parameters").delete().eq("id", parameter["id"]).execute()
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


def aantal_tests_per_leverancier(tests):
    """Hoeveel tests er per leveranciersnaam zijn."""
    aantallen = {}
    for t in tests:
        naam = t.get("leverancier")
        if naam:
            aantallen[naam] = aantallen.get(naam, 0) + 1
    return aantallen


def _zelfde_naam(naam, behalve_id=None):
    """Bestaande leverancier met dezelfde naam (hoofdletters tellen niet mee)."""
    for l in laad_leveranciers():
        if l["naam"].strip().lower() == naam.strip().lower() and str(l["id"]) != str(behalve_id):
            return l
    return None


def _tests_overzetten(oude_naam, nieuwe_naam):
    """De leverancier in alle tests met de oude naam vervangen (alleen beheerder)."""
    _sb().table("gereedschap_testen").update({"leverancier": nieuwe_naam}) \
        .eq("leverancier", oude_naam).execute()


def _caches_legen():
    laad_leveranciers.clear()
    laad_tests.clear()


def hernoem_leverancier(leverancier, nieuwe_naam):
    """Naam wijzigen (alleen beheerder); de tests krijgen de nieuwe naam ook.
    Bestaat de nieuwe naam al bij een andere leverancier: ValueError (dan samenvoegen)."""
    nieuwe_naam = (nieuwe_naam or "").strip()
    if not nieuwe_naam:
        raise ValueError("Vul een naam in.")
    ander = _zelfde_naam(nieuwe_naam, behalve_id=leverancier["id"])
    if ander:
        raise ValueError(f"'{ander['naam']}' bestaat al. Gebruik Samenvoegen.")
    _sb().table("leveranciers").update({"naam": nieuwe_naam}) \
        .eq("id", leverancier["id"]).execute()
    _tests_overzetten(leverancier["naam"], nieuwe_naam)
    _caches_legen()


def voeg_leveranciers_samen(weg, blijft):
    """Dubbele leverancier 'weg' samenvoegen met 'blijft' (alleen beheerder):
    de tests gaan over naar 'blijft'; heeft 'blijft' geen logo, dan krijgt hij
    het logo van 'weg'. Daarna wordt 'weg' verwijderd."""
    if str(weg["id"]) == str(blijft["id"]):
        raise ValueError("Kies een andere leverancier.")
    _tests_overzetten(weg["naam"], blijft["naam"])
    if not blijft.get("logo_pad") and weg.get("logo_pad"):
        _sb().table("leveranciers").update({"logo_pad": weg["logo_pad"]}) \
            .eq("id", blijft["id"]).execute()
    _sb().table("leveranciers").delete().eq("id", weg["id"]).execute()
    _caches_legen()


def verwijder_leverancier(leverancier, tests):
    """Leverancier verwijderen (alleen beheerder). Kan alleen als er geen
    tests met deze leverancier zijn; anders eerst samenvoegen."""
    if aantal_tests_per_leverancier(tests).get(leverancier["naam"]):
        raise ValueError("Er zijn nog tests met deze leverancier. Gebruik Samenvoegen.")
    _sb().table("leveranciers").delete().eq("id", leverancier["id"]).execute()
    _caches_legen()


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


def logo_links():
    """{leveranciersnaam: tijdelijke link naar het logo} voor alle leveranciers met een logo."""
    links = {}
    for l in laad_leveranciers():
        link = maak_link(l.get("logo_pad"))
        if link:
            links[l["naam"]] = link
    return links


def logo_link(leverancier_naam):
    """Link naar het logo van een leverancier (of None)."""
    for l in laad_leveranciers():
        if l["naam"] == leverancier_naam:
            return maak_link(l.get("logo_pad"))
    return None