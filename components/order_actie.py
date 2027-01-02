import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from components.boekingen_beheer import bereid_boekingen, toon_boekingen
from components.meetrapporten import lijst_rapporten, rapport_bijvoegen, toon_melding
from components.venster import open_venster, sluit_venster
from components.volg_venster import volg_vinkje
from data.bewerkingsplaatsen import BEWERKINGSPLAATSEN, GROEP_NAMEN, juiste_plaats, omschrijving_van
from data.machines import machines_van
from utils.alle_regels import alle_regels
from utils.opslag import laad_gegevens
from utils.overgeslagen import open_stappen_voor, routes_per_order, voeg_routes_samen
from utils.prio import (
    GEEN_PRIO,
    PRIO_WAARDEN,
    bewaar_prio,
    laad_handmatige_prio,
    prio_per_bewerking,
    prio_tekst,
    rijen_per_machine,
    urgentie_artikel,
)
from utils.tijden import is_wassen
from utils.volg_melding import VERSPANING
from utils.status import (
    AANTAL_SOORTEN,
    _haal_tabel,
    _sleutel,
    aantal_deze_keer,
    gemaakt_per_bewerking,
    gereed_regels_van,
    runs_van,
    status_per_bewerking,
    wis_status_cache,
)

AMS = ZoneInfo("Europe/Amsterdam")

# Machines van alle machinegroepen (A t/m I). Groepen G, H en I (Wassen, Afpersen, Brootsen) hebben geen vaste
# afkeuroorzaken; daar beschrijft de operator de afkeur zelf.
MACHINES = [b for b in BEWERKINGSPLAATSEN if b["groep"] in GROEP_NAMEN]
MACHINE_CODES = [m["plaats"] for m in MACHINES]
MACHINE_INFO = {m["plaats"]: m for m in MACHINES}

# Keuzelijst "machine" bij starten en afkeur: een bewerkingsplaats met meerdere
# machines (DR0042, DR0043) staat er per machine in (bijv. "Sprint 65-2"),
# zodat op elke machine een eigen order kan lopen.
MACHINE_KEUZES = []
for _m in MACHINES:
    _losse = machines_van(_m["plaats"])
    if len(_losse) > 1:
        for _naam in _losse:
            MACHINE_INFO[_naam] = dict(_m, omschrijving=_naam)
            MACHINE_KEUZES.append(_naam)
    else:
        MACHINE_KEUZES.append(_m["plaats"])


def machine_label(machine):
    """Bijv. 'DR004 - Sprint 65-1' of 'DR0042 - Sprint 65-2'."""
    info = MACHINE_INFO.get(machine)
    if not info:
        return str(machine)
    return f"{info['plaats']} - {info['omschrijving']}"


def standaard_machine(plaats):
    """Voorgestelde machine bij starten: de geplande bewerkingsplaats,
    behalve als daar meerdere machines staan; dan moet de operator kiezen (None)."""
    return plaats if plaats in MACHINE_KEUZES else None


def _nu():
    return dt.datetime.now(AMS).replace(second=0, microsecond=0)


def _zet_starttijd(waarde):
    st.session_state.oa_datum = waarde.date()
    st.session_state.oa_tijd = waarde.time()


def _huidige_start():
    """Ingevulde starttijd, of None als datum of tijd leeg is."""
    return starttijd_van(
        st.session_state.get("oa_datum"), st.session_state.get("oa_tijd")
    )


def starttijd_van(datum, tijd):
    """Datum en tijd samen als tijdstip in Amsterdam; None als een van beide leeg is
    (bijv. als het veld op de tablet is leeggemaakt)."""
    if not isinstance(datum, dt.date) or not isinstance(tijd, dt.time):
        return None
    if isinstance(datum, dt.datetime):
        datum = datum.date()
    return dt.datetime.combine(datum, tijd.replace(tzinfo=None), tzinfo=AMS)


def _verschuif(minuten):
    # Lege datum of tijd: verschuiven vanaf nu
    basis = _huidige_start() or _nu()
    nieuw = basis + dt.timedelta(minutes=minuten)
    if nieuw > _nu():
        nieuw = _nu()
    _zet_starttijd(nieuw)


def _zet_nu():
    _zet_starttijd(_nu())


ORDER_ACTIE = "order_actie"


def open_order_actie(**gegevens):
    """Venster Order starten / stoppen openen (met beginwaarden). Het blijft open,
    ook als de pagina opnieuw laadt, tot een actie gelukt is of het kruisje."""
    bereid_voor()
    open_venster(ORDER_ACTIE, **gegevens)


def _klaar(plaats):
    """Venster dicht en in de planning terug naar de machinegroep van deze order."""
    sluit_venster()
    st.session_state.planning_scroll = plaats


def bereid_voor():
    """Aanroepen vlak voordat het venster opent: alles terug naar beginwaarden."""
    _zet_starttijd(_nu())
    for sleutel in list(st.session_state.keys()):
        if str(sleutel).startswith(("oa_stop_", "oa_onb_", "oa_machine_", "oa_nee_", "oa_soort_", "oa_aantal_")):
            del st.session_state[sleutel]
    st.session_state.pop("oa_operator", None)
    st.session_state.pop("oa_gereed_weg", None)
    st.session_state.pop("oa_gereed_keuze", None)
    st.session_state.pop("oa_prio", None)
    bereid_boekingen()


def _tijd_tekst(waarde):
    return pd.to_datetime(waarde).tz_convert(AMS).strftime("%d-%m %H:%M")


@st.cache_data(ttl=300, show_spinner=False)
def _namen_uit_tabel(_supabase, tabel):
    # Geen try/except hier: bij een fout onthoudt Streamlit niets
    rijen = alle_regels(lambda: _supabase.table(tabel).select("operator"))
    return {rij["operator"] for rij in rijen if rij.get("operator")}


def _operatornamen(supabase):
    """Namen van operators; 5 minuten onthouden."""
    namen = set()
    for tabel in ["order_starts", "afkeur_registraties"]:
        try:
            namen |= _namen_uit_tabel(supabase, tabel)
        except Exception:
            pass
    return sorted(namen)


def _wis_alles():
    """Na starten of stoppen: onthouden statussen, overgeslagen stappen en operatornamen
    vergeten."""
    from components.overgeslagen_lijst import alle_overgeslagen

    wis_status_cache()
    # Zonder eigen cache (versie-teller) ververst de lijst al via wis_status_cache
    wis_overgeslagen = getattr(alle_overgeslagen, "clear", None)
    if wis_overgeslagen:
        wis_overgeslagen()
    _namen_uit_tabel.clear()


AUTOMATISCH = "Automatisch"
PRIO_KEUZES = [AUTOMATISCH] + [prio_tekst(p) for p in PRIO_WAARDEN] + ["Geen prio"]


def prio_keuze_naar_waarde(keuze):
    """Keuze in het venster -> waarde voor bewaar_prio (None = automatisch, 0 = geen prio)."""
    if keuze == AUTOMATISCH:
        return None
    if keuze == "Geen prio":
        return GEEN_PRIO
    return int(str(keuze).split()[-1])


URGENTIE_TEKST = {
    1: "voorraad 0 of minder",
    2: "voorraad onder het minimum",
    3: "voorraad op het minimum",
}


def _prio_aanpassen(supabase, productieordernr, artikelnummer, plaats):
    """Alleen voor de beheerder: de plek van deze bewerking in de prio-rij van de machine."""
    voorraad, _ = laad_gegevens("voorraad")
    planning = status_per_bewerking()
    if not planning.empty:
        planning["plaats"] = planning["plaats"].map(juiste_plaats)
    handmatig = laad_handmatige_prio()
    rijen = rijen_per_machine(planning, voorraad, handmatig)
    sleutel = _sleutel(productieordernr, plaats)
    rij = rijen.get(sleutel[1], [])
    nu = prio_per_bewerking(rijen).get(sleutel)
    vast = handmatig.get(sleutel)
    if vast is None:
        huidig = AUTOMATISCH
    elif vast == GEEN_PRIO:
        huidig = "Geen prio"
    else:
        huidig = prio_tekst(nu) or AUTOMATISCH

    u = urgentie_artikel(artikelnummer, voorraad)
    st.markdown("##### Prio op deze machine")
    st.caption(
        f"Nu: {prio_tekst(nu) or 'geen prio'}. "
        + (f"Artikel: {URGENTIE_TEKST[u]}. " if u else "Voorraad boven het minimum. ")
        + "Per machine zijn er drie plekken; kies je een plek, dan schuiven de andere op."
    )
    keuze = st.pills(
        "Prio", PRIO_KEUZES, default=huidig, key="oa_prio", label_visibility="collapsed"
    )
    if keuze and keuze != huidig:
        if st.button("Prio opslaan", key="oa_prio_opslaan", width="stretch"):
            try:
                bewaar_prio(
                    supabase, productieordernr, plaats,
                    prio_keuze_naar_waarde(keuze), rij, handmatig,
                )
            except Exception as fout:
                st.error(f"Prio opslaan mislukt: {fout}")
                return
            wis_status_cache()
            st.session_state.melding_planning = (
                f"Prio van order {productieordernr} op {plaats} is nu: {keuze.lower()}."
            )
            _klaar(plaats)
            st.rerun()


def stop_gegevens(nu, onbemand, onbemand_uren, aantal_gemaakt):
    """De velden die bij het stoppen in order_starts worden opgeslagen.

    Het aantal gemaakte stuks gaat alleen mee bij Nee (niet gereed); leeg wordt het
    niet meegestuurd.
    """
    gegevens = {
        "gestopt_op": nu,
        "onbemand": onbemand,
        "onbemand_uren": onbemand_uren if onbemand else None,
    }
    if aantal_gemaakt is not None:
        gegevens["aantal_gemaakt"] = int(aantal_gemaakt)
    return gegevens


def _is_leeg(waarde):
    """True als er geen stoptijd is (None, NaN of lege tekst)."""
    if waarde is None:
        return True
    if isinstance(waarde, str):
        return waarde.strip() == ""
    return pd.isna(waarde)


def _lopende_runs(supabase, productieordernr, plaats):
    """
    Runs van deze order op deze bewerkingsplaats die nog niet gestopt zijn.
    Eerst uit de onthouden tabel order_starts (die wordt gewist bij elke start/stop,
    dus is altijd actueel). Lukt dat niet, dan direct aan Supabase vragen.
    """
    starts = _haal_tabel("order_starts")
    nodig = {"id", "productieordernr", "bewerkingsplaats", "gestart_op"}

    if starts.empty or not nodig <= set(starts.columns):
        # Terugval: direct ophalen zoals vroeger
        return (
            supabase.table("order_starts")
            .select("*")
            .eq("productieordernr", productieordernr)
            .eq("bewerkingsplaats", plaats)
            .is_("gestopt_op", "null")
            .execute()
            .data
            or []
        )

    filter_ = (
        (starts["productieordernr"].astype(str).str.strip() == productieordernr)
        & (starts["bewerkingsplaats"].astype(str).str.strip() == plaats)
    )
    if "gestopt_op" in starts.columns:
        filter_ = filter_ & starts["gestopt_op"].apply(_is_leeg)

    runs = []
    for rij in starts[filter_].to_dict("records"):
        runs.append(
            {
                "id": int(rij["id"]),
                "machine": str(rij.get("machine") or ""),
                "operator": str(rij.get("operator") or ""),
                "gestart_op": rij["gestart_op"],
            }
        )
    return runs


def _eerder_gemaakt(productieordernr, plaats):
    """Stuks die bij eerdere stops van deze bewerking al gemeld zijn (0 als onbekend)."""
    starts = _haal_tabel("order_starts")
    if starts.empty or "aantal_gemaakt" not in starts.columns:
        return 0
    if "buiten_status" in starts.columns:
        starts = starts[starts["buiten_status"] != True]
    regels = starts[["productieordernr", "bewerkingsplaats", "aantal_gemaakt"]].to_dict("records")
    return gemaakt_per_bewerking(regels).get(_sleutel(productieordernr, plaats), 0)


def overgeslagen_stappen(productieordernr, plaats):
    """
    Verplichte stappen (groep F, bijv. Wassen) die in de route van deze order vóór deze
    bewerking komen en nog niet in de app zijn gestart. Lukt het ophalen niet: lege lijst
    (de operator kan dan gewoon starten).
    """
    try:
        routes, _ = laad_gegevens("routes")
        weekbezetting, _ = laad_gegevens("weekbezetting")
        eigen_routes = [r for r in routes or [] if str(r.get("po") or "").strip() == productieordernr]
        eigen_week = [
            r for r in weekbezetting or []
            if str(r.get("productienummer") or "").strip() == productieordernr
        ]
        route = routes_per_order(voeg_routes_samen(eigen_routes, eigen_week)).get(productieordernr)
        if not route:
            return []
        starts = _haal_tabel("order_starts")
        gestart = []
        if not starts.empty and {"productieordernr", "bewerkingsplaats"} <= set(starts.columns):
            eigen = starts[starts["productieordernr"].astype(str).str.strip() == productieordernr]
            gestart = [juiste_plaats(p) for p in eigen["bewerkingsplaats"].astype(str)]
        return open_stappen_voor(route, plaats, gestart)
    except Exception:
        return []


def stap_tekst(plaats):
    """Bijv. 'WAS001 (Was-groen)'."""
    omschrijving = omschrijving_van(plaats)
    return f"{plaats} ({omschrijving})" if omschrijving else plaats


NA_VERWIJDEREN_GEPLAND = "Terug naar 🟣 Gepland"
NA_VERWIJDEREN_PRODUCTIE = "Weer 🟢 In productie (laatste run gaat weer open)"


def _runs_van_bewerking(supabase, productieordernr, plaats):
    rijen = (
        supabase.table("order_starts")
        .select("id, productieordernr, bewerkingsplaats, machine, gestart_op, gestopt_op")
        .eq("productieordernr", productieordernr)
        .execute()
        .data
        or []
    )
    return runs_van(rijen, productieordernr, plaats)


def _zet_status_terug(supabase, keuze, runs):
    """Voor het verwijderen van de gereedmelding: de runs aanpassen.
    Geeft een foutmelding terug, of None als het gelukt is."""
    if not runs:
        return None
    try:
        if keuze == NA_VERWIJDEREN_PRODUCTIE:
            laatste = runs[-1]
            resultaat = (
                supabase.table("order_starts")
                .update({"gestopt_op": None})
                .eq("id", laatste["id"])
                .execute()
            )
        else:
            resultaat = (
                supabase.table("order_starts")
                .update({"buiten_status": True})
                .in_("id", [r["id"] for r in runs])
                .execute()
            )
    except Exception as fout:
        if getattr(fout, "code", None) == "23505":
            machine = runs[-1].get("machine") or runs[-1].get("bewerkingsplaats")
            return f"op {machine} loopt al een andere order; stop die eerst"
        if "buiten_status" in str(fout):
            return "de kolom buiten_status ontbreekt nog in order_starts (zie de SQL in de skill)"
        return str(fout)
    if not resultaat.data:
        return "er is niets gewijzigd (geen rechten?)"
    return None


def _meetrapporten(supabase, productieordernr, plaats):
    """Meetrapporten van een gereedgemelde bewerking openen of alsnog bijvoegen (iedereen)."""
    registraties = _haal_tabel("afkeur_registraties")
    if registraties.empty:
        return
    regels = gereed_regels_van(registraties.to_dict("records"), productieordernr, plaats)
    # Lege kolom komt uit de tabel als NaN
    regels = [
        {**r, "meetrapporten": r["meetrapporten"] if isinstance(r.get("meetrapporten"), list) else []}
        for r in regels
    ]
    st.markdown("##### Meetrapporten")
    toon_melding()
    bestanden = [b for r in regels for b in r["meetrapporten"]]
    if bestanden:
        lijst_rapporten(supabase, bestanden)
    else:
        st.caption("Nog geen meetrapport bijgevoegd.")
    if rapport_bijvoegen(supabase, regels, "planning"):
        st.rerun()


def _gereedmelding_verwijderen(supabase, productieordernr, plaats):
    """Alleen voor de beheerder: de gereedmelding(en) van deze bewerking helemaal
    verwijderen (ook aantallen en meetrapporten). Daarna kiest de beheerder:
    terug naar Gepland (oude runs tellen niet meer mee voor de status) of
    weer In productie (de laatste run gaat weer open)."""
    if not st.session_state.get("oa_gereed_weg"):
        if st.button("Gereedmelding verwijderen", width="stretch"):
            st.session_state.oa_gereed_weg = True
            st.rerun(scope="fragment")
        return

    st.warning(
        "De gereedmelding wordt helemaal verwijderd, ook de aantallen goed en afkeur "
        "en de meetrapporten. Dit kan niet ongedaan worden gemaakt."
    )
    try:
        runs = _runs_van_bewerking(supabase, productieordernr, plaats)
    except Exception as fout:
        st.error(f"Runs van deze order konden niet gelezen worden: {fout}")
        return

    keuze = NA_VERWIJDEREN_GEPLAND
    if runs:
        keuze = st.radio(
            "Wat moet de status daarna zijn?",
            [NA_VERWIJDEREN_GEPLAND, NA_VERWIJDEREN_PRODUCTIE],
            key="oa_gereed_keuze",
        )
        if keuze == NA_VERWIJDEREN_PRODUCTIE:
            laatste = runs[-1]
            st.caption(
                f"Run op {laatste.get('machine') or laatste.get('bewerkingsplaats')}, "
                f"gestart {_tijd_tekst(laatste['gestart_op'])}, loopt dan weer door."
            )

    ja_kolom, nee_kolom = st.columns(2)
    if nee_kolom.button("Annuleren", key="oa_gereed_annuleer", width="stretch"):
        st.session_state.oa_gereed_weg = False
        st.rerun(scope="fragment")
    if not ja_kolom.button("Ja, verwijderen", type="primary", width="stretch"):
        return

    # Eerst de runs aanpassen: lukt dat niet, dan blijft de gereedmelding staan
    fout = _zet_status_terug(supabase, keuze, runs)
    if fout:
        st.error(f"Niet gelukt: {fout}. De gereedmelding is niet verwijderd.")
        return

    try:
        rijen = alle_regels(
            lambda: supabase.table("afkeur_registraties")
            .select("id, productieordernr, bewerkingsplaats, gereed, meetrapporten")
            .eq("gereed", True)
        )
        weg = gereed_regels_van(rijen, productieordernr, plaats)
        if not weg:
            st.error("Geen gereedmelding gevonden voor deze bewerking.")
            return
        resultaat = (
            supabase.table("afkeur_registraties")
            .delete()
            .in_("id", [r["id"] for r in weg])
            .execute()
        )
        if not resultaat.data:
            st.error("Verwijderen is niet gelukt: er is niets verwijderd (geen rechten?).")
            return
    except Exception as fout:
        st.error(f"Verwijderen is niet gelukt: {fout}")
        return

    paden = [b["pad"] for r in weg for b in (r.get("meetrapporten") or []) if b.get("pad")]
    if paden:
        try:
            supabase.storage.from_("meetrapporten").remove(paden)
        except Exception:
            pass  # regel is weg; een achtergebleven bestand is niet erg

    _wis_alles()
    status = "In productie" if keuze == NA_VERWIJDEREN_PRODUCTIE and runs else "Gepland"
    st.session_state.melding_planning = (
        f"Gereedmelding van order {productieordernr} op {plaats} is verwijderd; "
        f"de status is weer {status}."
    )
    _klaar(plaats)
    st.rerun()


# Kruisje of ernaast tikken sluit het venster (en het blijft dan ook dicht)
@st.dialog("Order starten / stoppen", width="medium", on_dismiss=sluit_venster)
def order_actie(productieordernr, artikelnummer, plaats, gereed=False):
    supabase = st.session_state.supabase
    productieordernr = str(productieordernr).strip()
    plaats = str(plaats).strip()

    st.caption(f"Productieorder {productieordernr}")
    st.markdown(f"### Artikel {artikelnummer}")
    st.caption(f"Gepland op: {plaats}")
    volg_vinkje(VERSPANING, productieordernr, artikelnummer)

    # ---------- Prio (alleen de beheerder) ----------
    if st.session_state.get("is_beheerder"):
        _prio_aanpassen(supabase, productieordernr, artikelnummer, plaats)
        st.divider()

    # ---------- Gereed gemeld ----------
    if gereed:
        st.success("✅ Deze bewerking is gereedgemeld.")
        if not is_wassen(plaats):  # wassen heeft geen meetrapport
            _meetrapporten(supabase, productieordernr, plaats)
        if st.session_state.get("is_beheerder"):
            _gereedmelding_verwijderen(supabase, productieordernr, plaats)
        st.divider()

    # ---------- Lopende runs ----------
    lopend = _lopende_runs(supabase, productieordernr, plaats)

    if lopend:
        st.markdown("##### Loopt nu")
        for run in lopend:
            run_id = run["id"]
            stop_sleutel = f"oa_stop_{run_id}"
            with st.container(border=True):
                st.write(f"{run['machine']} · {run['operator']}")
                st.caption(f"Gestart op {_tijd_tekst(run['gestart_op'])}")

                if not st.session_state.get("mag_stoppen", False):
                    st.caption("Je mag geen orders stoppen. Dat doe je op de tablet.")
                    continue

                if not st.session_state.get(stop_sleutel):
                    if st.button(
                        "Stop order",
                        key=f"knop_stop_{run_id}",
                        type="primary",
                        width="stretch",
                    ):
                        st.session_state[stop_sleutel] = True
                        st.rerun(scope="fragment")
                    continue

                onbemand = st.checkbox("Onbemand gelopen", key=f"oa_onb_{run_id}")
                onbemand_uren = None
                if onbemand:
                    onbemand_uren = st.number_input(
                        "Aantal uren onbemand gelopen",
                        min_value=0.0,
                        max_value=168.0,
                        step=0.5,
                        key=f"oa_onb_uren_{run_id}",
                    )

                nee_sleutel = f"oa_nee_{run_id}"
                gereed = None
                aantal = None
                fout_aantal = None
                if not st.session_state.get(nee_sleutel):
                    st.markdown("##### Is de order gereed?")
                    ja_kolom, nee_kolom, annuleer_kolom = st.columns(3)
                    if ja_kolom.button("Ja", key=f"ja_{run_id}", type="primary", width="stretch"):
                        gereed = True
                    if nee_kolom.button("Nee", key=f"nee_{run_id}", width="stretch"):
                        st.session_state[nee_sleutel] = True
                        st.rerun(scope="fragment")
                    if annuleer_kolom.button("Annuleren", key=f"annuleer_{run_id}", width="stretch"):
                        st.session_state[stop_sleutel] = False
                        st.rerun(scope="fragment")
                else:
                    # Niet gereed: hoeveel producten zijn er op deze bewerking gemaakt?
                    st.markdown("##### Order niet gereed: hoeveel producten zijn er gemaakt?")
                    eerder = _eerder_gemaakt(productieordernr, plaats)
                    if eerder:
                        st.caption(f"Bij eerdere stops van deze bewerking al gemeld: {eerder} stuks.")
                    soort = st.radio(
                        "Wat vul je in?",
                        AANTAL_SOORTEN,
                        index=None,
                        key=f"oa_soort_{run_id}",
                    )
                    ingevuld = st.number_input(
                        "Aantal stuks (0 mag ook)",
                        min_value=0,
                        step=1,
                        value=None,
                        placeholder="Bijv. 120",
                        key=f"oa_aantal_{run_id}",
                    )
                    stop_kolom, terug_kolom = st.columns(2)
                    if stop_kolom.button(
                        "Stop order (niet gereed)",
                        key=f"stop_nee_{run_id}",
                        type="primary",
                        width="stretch",
                    ):
                        if soort is None:
                            fout_aantal = "Kies wat je invult: het totaal of alleen deze keer."
                        else:
                            aantal, fout_aantal = aantal_deze_keer(soort, ingevuld, eerder)
                        if fout_aantal:
                            st.error(fout_aantal)
                        else:
                            gereed = False
                    if terug_kolom.button("Terug", key=f"terug_{run_id}", width="stretch"):
                        st.session_state[nee_sleutel] = False
                        st.rerun(scope="fragment")

                if gereed is not None:
                    if onbemand and not (onbemand_uren and onbemand_uren > 0):
                        st.error(
                            "Vul het aantal uren in dat de machine onbemand is gelopen, "
                            "bijvoorbeeld 6 of 6,5."
                        )
                    else:
                        gelukt = False
                        try:
                            resultaat = (
                                supabase.table("order_starts")
                                .update(
                                    stop_gegevens(
                                        dt.datetime.now(dt.timezone.utc).isoformat(),
                                        onbemand,
                                        onbemand_uren,
                                        # Alleen bij Nee (niet gereed): stuks gemaakt deze keer
                                        aantal if gereed is False else None,
                                    )
                                )
                                .eq("id", run_id)
                                .execute()
                            )
                            if resultaat.data:
                                gelukt = True
                            else:
                                st.error("Stoppen is niet gelukt: geen regel gewijzigd.")
                        except Exception as fout:
                            st.error(f"Stoppen is niet gelukt: {fout}")

                        if gelukt:
                            _wis_alles()
                            if gereed:
                                st.session_state.open_afkeur = {
                                    "productieordernr": productieordernr,
                                    "artikelnummer": str(artikelnummer),
                                    "bewerkingsplaats": plaats,
                                    "machine": run["machine"],
                                    "operator": run["operator"],
                                }
                            else:
                                st.session_state.melding_planning = (
                                    f"Order {productieordernr} op {run['machine']} is gestopt "
                                    f"({eerder + aantal} stuks gemaakt op deze bewerking)."
                                )
                                _klaar(plaats)
                            st.rerun()

        st.divider()

    # ---------- Order starten ----------
    st.markdown("##### Order starten")

    operator = st.selectbox(
        "Operator",
        _operatornamen(supabase),
        index=None,
        placeholder="Kies of typ een naam",
        accept_new_options=True,
        key="oa_operator",
    )

    voorstel = standaard_machine(plaats)
    machine = st.selectbox(
        "Machine waarop je draait (wissel je van machine? kies de andere)",
        MACHINE_KEUZES,
        index=MACHINE_KEUZES.index(voorstel) if voorstel else None,
        format_func=machine_label,
        placeholder="Kies een machine",
        key=f"oa_machine_{productieordernr}_{plaats}",
    )

    st.write("Starttijd (vergeten te starten? vul de tijd zelf in of schuif hem op)")
    datum_kolom, tijd_kolom = st.columns(2)
    datum_kolom.date_input(
        "Datum", key="oa_datum", max_value=_nu().date(), format="DD-MM-YYYY"
    )
    tijd_kolom.time_input("Tijd", key="oa_tijd", step=300)

    k1, k2, k3, k4 = st.columns(4)
    k1.button("−1 uur", on_click=_verschuif, args=(-60,), width="stretch")
    k2.button("−5 min", on_click=_verschuif, args=(-5,), width="stretch")
    k3.button("+5 min", on_click=_verschuif, args=(5,), width="stretch")
    k4.button("Nu", on_click=_zet_nu, width="stretch")

    # Stap overgeslagen? Bijv. Wassen is niet gestart, maar de volgende bewerking wel.
    overgeslagen = overgeslagen_stappen(productieordernr, plaats)
    reden = ""
    if overgeslagen:
        stappen = ", ".join(stap_tekst(p) for p in overgeslagen)
        st.error(
            f"**Let op:** {stappen} van deze order is niet gestart in de app. "
            "Die stap komt vóór deze bewerking. Start en stop die stap eerst, "
            "of vul hieronder in waarom hij is overgeslagen."
        )
        reden = st.text_input(
            "Reden overgeslagen stap (verplicht om toch te starten)",
            key=f"oa_reden_{productieordernr}_{plaats}",
        ).strip()

    if st.button("Start order", type="primary", width="stretch"):
        starttijd = _huidige_start()
        if not operator or not str(operator).strip():
            st.error("Vul de naam van de operator in.")
        elif overgeslagen and not reden:
            st.error("Vul de reden in waarom de stap is overgeslagen.")
        elif not machine:
            st.error("Kies een machine.")
        elif starttijd is None:
            st.error("Vul de datum en de tijd van de start in (of druk op Nu).")
        elif starttijd > _nu() + dt.timedelta(minutes=1):
            st.error("De starttijd mag niet in de toekomst liggen.")
        else:
            gelukt = False
            try:
                groep = MACHINE_INFO[machine]["groep"]
                nieuwe_start = {
                    "productieordernr": productieordernr,
                    "artikelnummer": str(artikelnummer),
                    "bewerkingsplaats": plaats,
                    "machine": machine,
                    "machinegroep": GROEP_NAMEN[groep],
                    "operator": str(operator).strip(),
                    "gestart_op": starttijd.astimezone(dt.timezone.utc).isoformat(),
                }
                if overgeslagen:
                    nieuwe_start["overgeslagen_reden"] = (
                        f"{', '.join(overgeslagen)}: {reden}"
                    )
                supabase.table("order_starts").insert(nieuwe_start).execute()
                gelukt = True
            except Exception as fout:
                if getattr(fout, "code", None) == "23505":
                    st.error(f"Op machine {machine} loopt al een order. Stop die eerst.")
                else:
                    st.error(f"Starten mislukt: {fout}")

            if gelukt:
                _wis_alles()
                st.session_state.melding_planning = (
                    f"Order {productieordernr} is gestart op {machine}."
                )
                _klaar(plaats)
                st.rerun()

    # ---------- Alleen beheerder: boekingen wijzigen of verwijderen ----------
    if st.session_state.get("is_beheerder"):
        st.divider()
        # Schakelaar i.p.v. uitklapblok: blijft aan na wijzigen of verwijderen
        if st.toggle("🛠️ Boekingen wijzigen of verwijderen (beheerder)", key="bb_toon"):
            toon_boekingen(
                supabase,
                productieordernr,
                plaats,
                MACHINE_CODES,
                MACHINE_INFO,
                _operatornamen(supabase),
            )
