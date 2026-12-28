import re
import time
import unicodedata

import streamlit as st

from components.order_actie import (
    MACHINE_INFO,
    MACHINE_KEUZES,
    machine_label,
    _namen_uit_tabel,
    _wis_alles,
)
from data.afkeur_oorzaken import AFKEUR_OORZAKEN
from components.venster import open_venster, sluit_venster
from data.bewerkingsplaatsen import GROEP_NAMEN
from utils import auto_parkeren
from utils.alle_regels import alle_regels
from utils.opslag import laad_gegevens
from utils.status import runs_van
from utils.tijden import cyclustijd_wassen, gepland_voor, geplande_tijden, is_wassen
from utils.tijden_opslag import melding_na_registratie


def _veilige_naam(naam):
    """Bestandsnaam veilig maken voor opslag (geen spaties of vreemde tekens)."""
    naam = unicodedata.normalize("NFD", naam)
    naam = "".join(teken for teken in naam if unicodedata.category(teken) != "Mn")
    return re.sub(r"[^a-zA-Z0-9._-]", "_", naam)


def _lees_getal(tekst, minimum=0.0, maximum=None, groter_dan_nul=False):
    """Leeg = None, fout = 'fout', anders het getal. Komma mag ook."""
    tekst = str(tekst or "").strip().replace(",", ".")
    if tekst == "":
        return None
    try:
        getal = float(tekst)
    except ValueError:
        return "fout"
    if getal < minimum or (groter_dan_nul and getal <= 0):
        return "fout"
    if maximum is not None and getal > maximum:
        return "fout"
    return getal


@st.cache_data(ttl=300, show_spinner=False)
def _namen_uit_afkeur(_supabase):
    # Geen try/except hier: bij een fout onthoudt Streamlit niets
    rijen = alle_regels(
        lambda: _supabase.table("afkeur_registraties").select("operator, eerste_controle_door")
    )
    namen = set()
    for rij in rijen:
        if rij.get("operator"):
            namen.add(rij["operator"])
        if rij.get("eerste_controle_door"):
            namen.add(rij["eerste_controle_door"])
    return namen


@st.cache_data(ttl=300, show_spinner=False)
def _namen_insteller(_supabase):
    # Apart opgehaald: zolang de kolom insteller nog niet bestaat, gaat dit fout
    # en blijven de andere namen gewoon werken
    rijen = alle_regels(lambda: _supabase.table("afkeur_registraties").select("insteller"))
    return {rij["insteller"] for rij in rijen if rij.get("insteller")}


def _namen(supabase):
    """Namen van operators en controleurs; 5 minuten onthouden."""
    namen = set()
    try:
        namen |= _namen_uit_afkeur(supabase)
    except Exception:
        pass
    try:
        namen |= _namen_insteller(supabase)
    except Exception:
        pass
    try:
        namen |= _namen_uit_tabel(supabase, "order_starts")
    except Exception:
        pass
    return sorted(namen)


# Naam van het afkeurvenster (zie components/venster.py en paginas/planning.py)
AFKEUR = "afkeur"


def open_afkeur(**gegevens):
    """Afkeurvenster openen: eerst alles leegmaken, dan open zetten.
    Het venster blijft open (ook als de pagina opnieuw laadt) tot Opslaan of Annuleren."""
    for sleutel in list(st.session_state.keys()):
        if str(sleutel).startswith("ap_"):
            del st.session_state[sleutel]
    open_venster(AFKEUR, **gegevens)


def _terug_naar_planning(bewerkingsplaats):
    """Venster dicht en in de planning terug naar de machinegroep van deze order."""
    sluit_venster()
    st.session_state.planning_scroll = bewerkingsplaats


def _regel_erbij():
    st.session_state.ap_aantal_regels = st.session_state.get("ap_aantal_regels", 1) + 1


def controleer_afkeur_regels(regels, oorzaken):
    """Afkeurregels controleren.

    regels: lijst van (oorzaak, aantal); helemaal lege regels tellen niet mee.
    oorzaken: de vaste oorzaken van de machinegroep; is die lijst leeg (groep F),
    dan is de oorzaak een eigen omschrijving.
    Geeft (foutmelding of None, lijst van {"oorzaak", "aantal"}).
    """
    afkeur_regels = []
    for oorzaak, aantal in regels:
        oorzaak = str(oorzaak or "").strip()
        if not oorzaak and not aantal:
            continue
        if not oorzaak:
            if not oorzaken:
                return "Omschrijf bij elke afkeurregel wat er mis was.", []
            return "Kies bij elke afkeurregel een oorzaak.", []
        if not aantal or aantal <= 0:
            return f"Vul bij {oorzaak} een aantal afgekeurde delen in.", []
        afkeur_regels.append({"oorzaak": oorzaak, "aantal": int(aantal)})

    for oorzaak in oorzaken:
        if oorzaak["max_delen"] is not None:
            som = sum(r["aantal"] for r in afkeur_regels if r["oorzaak"] == oorzaak["naam"])
            if som > oorzaak["max_delen"]:
                return f"{oorzaak['naam']}: maximaal {oorzaak['max_delen']} delen.", []
    return None, afkeur_regels


# Niet te sluiten met het kruisje of door ernaast te tikken: zo raakt een operator
# niet per ongeluk alles kwijt (bijv. bij terugkomen uit het kiezen van een bestand).
# Sluiten gaat met Annuleren of Opslaan.
@st.dialog("Afkeur en gereedmelden", width="medium", dismissible=False)
def afkeur_popup(
    productieordernr,
    artikelnummer,
    bewerkingsplaats="",
    start_machine="",
    start_operator="",
    start_gereed=False,
):
    supabase = st.session_state.supabase
    productieordernr = str(productieordernr)

    st.caption(f"Productieorder {productieordernr}")
    st.markdown(f"### Artikel {artikelnummer}")

    namen = _namen(supabase)

    # Operator
    operator_opties = sorted(set(namen) | ({start_operator} if start_operator else set()))
    operator = st.selectbox(
        "Operator",
        operator_opties,
        index=operator_opties.index(start_operator) if start_operator in operator_opties else None,
        placeholder="Kies of typ een naam",
        accept_new_options=True,
        key="ap_operator",
    )

    # Machine
    machine = st.selectbox(
        "Machine",
        MACHINE_KEUZES,
        index=MACHINE_KEUZES.index(start_machine) if start_machine in MACHINE_KEUZES else None,
        format_func=machine_label,
        placeholder="Kies een machine",
        key="ap_machine",
    )

    # Alles hieronder staat in een formulier: tijdens het invullen laadt het
    # venster niet steeds opnieuw (dat gaf geknipper). Pas bij een knop worden
    # de ingevulde waarden verstuurd.
    doel = auto_parkeren.doel_na(productieordernr, bewerkingsplaats, artikelnummer)  # parkeerplaats van de volgende bewerking
    formulier = st.form("ap_formulier", border=False, enter_to_submit=False)
    with formulier:
        velden = _formulier_velden(machine, namen, start_gereed, doel)
    (controle_door, aantal_goed, regels, oorzaken, instel_tekst, cyclus_tekst,
     insteller, bestanden, gereed, bakken, annuleren, opslaan) = velden

    if annuleren:
        _terug_naar_planning(bewerkingsplaats)
        st.rerun()

    if not opslaan:
        return

    _opslaan(
        supabase, productieordernr, artikelnummer, bewerkingsplaats, operator, machine,
        controle_door, aantal_goed, regels, oorzaken, instel_tekst, cyclus_tekst,
        insteller, bestanden, gereed, doel, bakken,
    )


def _formulier_velden(machine, namen, start_gereed, doel=None):
    """De velden van het afkeurvenster (binnen het formulier)."""
    # 1e productcontrole
    controle_door = st.selectbox(
        "1e productcontrole gedaan door",
        namen,
        index=None,
        placeholder="Kies of typ een naam",
        accept_new_options=True,
        key="ap_controle",
    )

    aantal_goed = st.number_input(
        "Aantal goede producten", min_value=0, step=1, value=None, key="ap_goed"
    )

    # ---------- Afkeurregels ----------
    # Per regel een gewone keuzelijst (oorzaak) en een aantal, zoals de velden
    # hierboven; met een knop komt er een regel bij.
    st.markdown("##### Afkeur")
    oorzaken = []
    regels = []
    if not machine:
        st.caption("Kies eerst een machine, dan verschijnen de afkeuroorzaken.")
    else:
        # Groepen G, H en I (Wassen, Afpersen, Brootsen) hebben geen vaste oorzaken: dan een eigen omschrijving
        oorzaken = AFKEUR_OORZAKEN.get(MACHINE_INFO[machine]["groep"], [])
        limieten = [
            f"{o['naam']}: max {o['max_delen']}"
            for o in oorzaken
            if o["max_delen"] is not None
        ]
        if limieten:
            st.caption("Let op: " + ", ".join(limieten) + " delen.")
        if oorzaken:
            st.caption("Geen afkeur? Laat de regel leeg.")
        else:
            st.caption(
                "Omschrijf kort wat er mis was (bijv. kras, maat te groot). "
                "Geen afkeur? Laat de regel leeg."
            )

        if "ap_aantal_regels" not in st.session_state:
            st.session_state.ap_aantal_regels = 1
        namen_oorzaken = [o["naam"] for o in oorzaken]
        for i in range(st.session_state.ap_aantal_regels):
            oorzaak_kolom, aantal_kolom = st.columns([3, 1])
            if oorzaken:
                oorzaak = oorzaak_kolom.selectbox(
                    f"Oorzaak {i + 1}",
                    namen_oorzaken,
                    index=None,
                    placeholder="Tik hier en kies een oorzaak",
                    key=f"ap_oorzaak_{machine}_{i}",
                )
            else:
                oorzaak = oorzaak_kolom.text_input(
                    f"Wat was er mis? ({i + 1})",
                    placeholder="bijv. kras op pakkingsvlak",
                    max_chars=100,
                    key=f"ap_tekst_{machine}_{i}",
                )
            aantal = aantal_kolom.number_input(
                "Aantal",
                min_value=0,
                step=1,
                value=None,
                key=f"ap_aantal_{machine}_{i}",
            )
            regels.append((oorzaak, aantal))

        st.form_submit_button(
            "➕ Nog een oorzaak toevoegen", key="ap_regel_erbij", on_click=_regel_erbij
        )

    # Totaal pas zichtbaar nadat de waarden verstuurd zijn (formulier)
    totaal_afkeur = int(sum(aantal or 0 for _, aantal in regels))
    goed = int(aantal_goed or 0)
    if totaal_afkeur > 0:
        percentage = totaal_afkeur / (goed + totaal_afkeur) * 100
        st.caption(
            f"Totaal afkeur: {totaal_afkeur} ({percentage:.1f}%)".replace(".", ",")
        )

    # ---------- Werkelijke tijden ----------
    st.markdown("##### Werkelijke tijden")
    instel_kolom, cyclus_kolom = st.columns(2)
    instel_tekst = instel_kolom.text_input(
        "Insteltijd (minuten)", placeholder="bijv. 90", key="ap_instel"
    )
    cyclus_tekst = cyclus_kolom.text_input(
        "Cyclustijd per stuk (seconden)", placeholder="bijv. 75", key="ap_cyclus"
    )
    insteller = st.selectbox(
        "Insteller (wie heeft de machine ingesteld)",
        namen,
        index=None,
        placeholder="Kies of typ een naam",
        accept_new_options=True,
        key="ap_insteller",
    )

    # ---------- Meetrapporten ----------
    st.markdown("##### Meetrapporten")
    bestanden = st.file_uploader(
        "Kies meetrapporten (meerdere tegelijk mogelijk)",
        accept_multiple_files=True,
        key="ap_bestanden",
    )

    gereed = st.checkbox("Order gereedmelden", value=start_gereed, key="ap_gereed")
    bakken = auto_parkeren.veld_aantal(doel)

    # ---------- Knoppen ----------
    annuleer_kolom, opslaan_kolom = st.columns(2)
    annuleren = annuleer_kolom.form_submit_button("Annuleren", width="stretch")
    opslaan = opslaan_kolom.form_submit_button("Opslaan", type="primary", width="stretch")
    return (controle_door, aantal_goed, regels, oorzaken, instel_tekst, cyclus_tekst,
            insteller, bestanden, gereed, bakken, annuleren, opslaan)


def _opslaan(
    supabase, productieordernr, artikelnummer, bewerkingsplaats, operator, machine,
    controle_door, aantal_goed, regels, oorzaken, instel_tekst, cyclus_tekst,
    insteller, bestanden, gereed, doel=None, bakken=None,
):
    """Controleren en opslaan; bij een fout blijft het venster open met een melding."""
    totaal_afkeur = int(sum(aantal or 0 for _, aantal in regels))

    # ---------- Controles ----------
    instel_min = _lees_getal(instel_tekst, minimum=0)
    cyclus_sec = _lees_getal(cyclus_tekst, maximum=36000, groter_dan_nul=True)

    fout = None
    if not operator or not str(operator).strip():
        fout = "Vul de naam van de operator in."
    elif not machine:
        fout = "Kies een machine."
    elif not controle_door or not str(controle_door).strip():
        fout = "Vul in wie de 1e productcontrole heeft gedaan."
    elif aantal_goed is None:
        fout = "Vul het aantal goede producten in."
    elif not insteller or not str(insteller).strip():
        fout = "Kies wie de machine heeft ingesteld (insteller)."

    afkeur_regels = []
    if fout is None:
        fout, afkeur_regels = controleer_afkeur_regels(regels, oorzaken)

    if fout is None:
        if instel_min == "fout":
            fout = "Vul de insteltijd in als getal in minuten, bijvoorbeeld 90."
        elif cyclus_sec == "fout":
            fout = "Vul de cyclustijd in als getal in seconden per stuk, bijvoorbeeld 75."
        elif gereed and (instel_min is None or cyclus_sec is None):
            fout = "Vul bij gereedmelden de werkelijke insteltijd en cyclustijd in."

    if fout:
        st.error(fout)
        return

    # ---------- Opslaan ----------
    gelukt = False
    aantal_bestanden = len(bestanden or [])
    if aantal_bestanden:
        wacht_tekst = (
            f"Bezig met opslaan en {aantal_bestanden} meetrapport(en) uploaden. "
            "Dit kan even duren; wacht tot het venster sluit en tik niet op andere knoppen."
        )
    else:
        wacht_tekst = "Bezig met opslaan..."
    with st.spinner(wacht_tekst):
        try:
            # Eerst de meetrapporten uploaden
            map_naam = re.sub(r"[^a-zA-Z0-9_-]", "_", productieordernr)
            geupload = []
            for i, bestand in enumerate(bestanden or []):
                pad = f"{map_naam}/{int(time.time() * 1000)}_{i}_{_veilige_naam(bestand.name)}"
                try:
                    supabase.storage.from_("meetrapporten").upload(
                        pad,
                        bestand.getvalue(),
                        {"content-type": bestand.type or "application/octet-stream"},
                    )
                except Exception as upload_fout:
                    raise Exception(f"Uploaden van {bestand.name} mislukt: {upload_fout}")
                geupload.append({"naam": bestand.name, "pad": pad})

            groep = MACHINE_INFO[machine]["groep"]
            # Geplande tijden uit de weekbezetting bewaren (na een nieuwe import
            # staat de order er vaak niet meer in); voor het scherm Tijden
            weekbezetting, _ = laad_gegevens("weekbezetting")
            plan_instel, plan_cyclus = gepland_voor(
                geplande_tijden(weekbezetting), productieordernr, bewerkingsplaats or MACHINE_INFO[machine]["plaats"]
            )
            regel = {
                "productieordernr": productieordernr,
                "artikelnummer": str(artikelnummer),
                "machinegroep": GROEP_NAMEN[groep],
                "machine": machine,
                "bewerkingsplaats": bewerkingsplaats or MACHINE_INFO[machine]["plaats"],
                "operator": str(operator).strip(),
                "eerste_controle_door": str(controle_door).strip(),
                "aantal_goed": int(aantal_goed),
                "afkeur_regels": afkeur_regels,
                "totaal_afkeur": totaal_afkeur,
                "gereed": gereed,
                "meetrapporten": geupload,
                "insteltijd_min": instel_min,
                "cyclustijd_sec": cyclus_sec,
                "insteller": str(insteller).strip(),
                "geplande_insteltijd_min": plan_instel,
                "geplande_cyclustijd_sec": plan_cyclus,
            }
            try:
                supabase.table("afkeur_registraties").insert(regel).execute()
            except Exception as fout:
                # Kolommen voor geplande tijden bestaan (nog) niet: zonder opslaan
                if "geplande_" not in str(fout):
                    raise
                regel.pop("geplande_insteltijd_min")
                regel.pop("geplande_cyclustijd_sec")
                supabase.table("afkeur_registraties").insert(regel).execute()
            gelukt = True
            if instel_min is not None or cyclus_sec is not None:
                # Pushmelding 'Bemet aanpassen' (Tijdsanalyse); mag het opslaan nooit tegenhouden
                try:
                    melding_na_registratie(supabase, st.secrets, str(artikelnummer), weekbezetting)
                except Exception:
                    pass
        except Exception as opslaan_fout:
            st.error(f"Opslaan mislukt: {opslaan_fout}")

    if gelukt:
        geparkeerd = auto_parkeren.zet_neer(
            supabase, doel if gereed else None, artikelnummer, bakken, st.session_state.get("gebruiker", ""))
        _terug_naar_planning(bewerkingsplaats)
        # Onthouden statussen en namen vergeten, zodat iedereen het meteen ziet
        _wis_alles()
        _namen_uit_afkeur.clear()
        _namen_insteller.clear()
        tekst = "gereedgemeld" if gereed else "opgeslagen"
        st.session_state.melding_planning = (
            f"Afkeur voor order {productieordernr} is {tekst}.{geparkeerd}"
        )
        st.rerun()

# ---------------- Wassen ----------------
# Wassen wordt wel gestopt en gereedgemeld, maar zonder afkeur, insteltijd en 1e productcontrole:
# alleen de operator en het aantal producten. De cyclustijd rekent de app zelf uit
# (bewerkingstijd van alle starts en stops samen / aantal) en komt in de Tijdsanalyse.

def _runs_wassen(supabase, productieordernr, plaats):
    rijen = (
        supabase.table("order_starts")
        .select("productieordernr, bewerkingsplaats, gestart_op, gestopt_op")
        .eq("productieordernr", productieordernr)
        .execute()
        .data
        or []
    )
    return runs_van(rijen, productieordernr, plaats)


@st.dialog("Wassen gereedmelden", width="medium", dismissible=False)
def wassen_popup(
    productieordernr,
    artikelnummer,
    bewerkingsplaats="",
    start_machine="",
    start_operator="",
    start_gereed=True,
):
    supabase = st.session_state.supabase
    productieordernr = str(productieordernr)

    st.caption(f"Productieorder {productieordernr}")
    st.markdown(f"### Artikel {artikelnummer}")
    st.caption(
        "Wassen: geen afkeur en geen insteltijd. De cyclustijd rekent de app uit: "
        "de tijd van alle starts en stops samen gedeeld door het aantal producten."
    )

    namen = _namen(supabase)
    operator_opties = sorted(set(namen) | ({start_operator} if start_operator else set()))
    plaats = bewerkingsplaats or start_machine
    doel = auto_parkeren.doel_na(productieordernr, plaats, artikelnummer)  # parkeerplaats van de volgende bewerking
    with st.form("ap_wassen_formulier", border=False, enter_to_submit=False):
        operator = st.selectbox(
            "Operator",
            operator_opties,
            index=operator_opties.index(start_operator) if start_operator in operator_opties else None,
            placeholder="Kies of typ een naam",
            accept_new_options=True,
            key="ap_operator",
        )
        aantal = st.number_input(
            "Aantal gewassen producten", min_value=0, step=1, value=None, key="ap_goed"
        )
        gereed = st.checkbox("Order gereedmelden", value=start_gereed, key="ap_gereed")
        bakken = auto_parkeren.veld_aantal(doel)
        annuleer_kolom, opslaan_kolom = st.columns(2)
        annuleren = annuleer_kolom.form_submit_button("Annuleren", width="stretch")
        opslaan = opslaan_kolom.form_submit_button("Opslaan", type="primary", width="stretch")

    if annuleren:
        _terug_naar_planning(bewerkingsplaats)
        st.rerun()
    if not opslaan:
        return

    if not operator or not str(operator).strip():
        st.error("Vul de naam van de operator in.")
        return
    if not aantal:
        st.error("Vul het aantal gewassen producten in (meer dan 0).")
        return

    machine = start_machine if start_machine in MACHINE_INFO else plaats
    gelukt = False
    with st.spinner("Bezig met opslaan..."):
        try:
            cyclus_sec = cyclustijd_wassen(_runs_wassen(supabase, productieordernr, plaats), aantal)
            weekbezetting, _ = laad_gegevens("weekbezetting")
            plan_instel, plan_cyclus = gepland_voor(geplande_tijden(weekbezetting), productieordernr, plaats)
            groep = MACHINE_INFO[machine]["groep"] if machine in MACHINE_INFO else "F"
            regel = {
                "productieordernr": productieordernr,
                "artikelnummer": str(artikelnummer),
                "machinegroep": GROEP_NAMEN[groep],
                "machine": machine,
                "bewerkingsplaats": plaats,
                "operator": str(operator).strip(),
                "eerste_controle_door": "",
                "aantal_goed": int(aantal),
                "afkeur_regels": [],
                "totaal_afkeur": 0,
                "gereed": gereed,
                "meetrapporten": [],
                # Wassen heeft geen insteltijd: 0 (telt in de Tijdsanalyse als niet ingevuld,
                # en zo telt de bewerking wel mee in de PCE)
                "insteltijd_min": 0,
                "cyclustijd_sec": cyclus_sec,
                "insteller": "",
                "geplande_insteltijd_min": plan_instel,
                "geplande_cyclustijd_sec": plan_cyclus,
            }
            try:
                supabase.table("afkeur_registraties").insert(regel).execute()
            except Exception as fout:
                if "geplande_" not in str(fout):
                    raise
                regel.pop("geplande_insteltijd_min")
                regel.pop("geplande_cyclustijd_sec")
                supabase.table("afkeur_registraties").insert(regel).execute()
            gelukt = True
            if cyclus_sec is not None:
                try:
                    melding_na_registratie(supabase, st.secrets, str(artikelnummer), weekbezetting)
                except Exception:
                    pass
        except Exception as opslaan_fout:
            st.error(f"Opslaan mislukt: {opslaan_fout}")

    if gelukt:
        geparkeerd = auto_parkeren.zet_neer(
            supabase, doel if gereed else None, artikelnummer, bakken, st.session_state.get("gebruiker", ""))
        _terug_naar_planning(bewerkingsplaats)
        _wis_alles()
        _namen_uit_afkeur.clear()
        tekst = "gereedgemeld" if gereed else "opgeslagen"
        cyclus_tekst = f" Cyclustijd: {cyclus_sec:.0f} seconden per stuk." if cyclus_sec else ""
        st.session_state.melding_planning = f"Wassen van order {productieordernr} is {tekst}.{cyclus_tekst}{geparkeerd}"
        st.rerun()


def gereed_venster(productieordernr, artikelnummer, bewerkingsplaats="", start_machine="",
                   start_operator="", start_gereed=False):
    """Wassen krijgt het korte venster, de andere bewerkingen het afkeurvenster."""
    venster = wassen_popup if is_wassen(bewerkingsplaats or start_machine) else afkeur_popup
    venster(
        productieordernr, artikelnummer, bewerkingsplaats=bewerkingsplaats,
        start_machine=start_machine, start_operator=start_operator, start_gereed=start_gereed,
    )
