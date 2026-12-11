"""
Boekingen wijzigen of verwijderen (alleen voor de beheerder).

Wordt getoond onderin het venster "Order starten / stoppen" en laat alle
boekingen van één bewerking (productieorder + bewerkingsplaats) zien:
- start/stop-boekingen (tabel order_starts)
- gereedmeldingen met afkeur, insteltijd en cyclustijd (tabel afkeur_registraties)
"""

import datetime as dt
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from data.afkeur_oorzaken import AFKEUR_OORZAKEN
from data.bewerkingsplaatsen import GROEP_NAMEN
from utils.status import _order_netjes, _plaats_netjes

AMS = ZoneInfo("Europe/Amsterdam")

GEEN_WIJZIGING = (
    "Er is niets gewijzigd. Mogelijk staat in Supabase (Row Level Security) "
    "niet toe dat de beheerder deze tabel wijzigt of verwijdert."
)


# ---------------------------------------------------------------------
# Hulpjes
# ---------------------------------------------------------------------

def bereid_boekingen(alles=True):
    """
    Invoer vergeten. alles=True: vlak voordat het venster opent (ook de schakelaar uit).
    alles=False: na een wijziging (de schakelaar blijft aan).
    """
    for sleutel in list(st.session_state.keys()):
        if not str(sleutel).startswith("bb_"):
            continue
        if not alles and sleutel in ("bb_toon", "bb_melding"):
            continue
        del st.session_state[sleutel]


def _naar_ams(waarde):
    """Tekst/tijd uit Supabase -> datetime in Amsterdamse tijd (of None)."""
    if waarde is None or (isinstance(waarde, str) and not waarde.strip()):
        return None
    try:
        tijd = pd.to_datetime(waarde)
    except (TypeError, ValueError):
        return None
    if pd.isna(tijd):
        return None
    if tijd.tzinfo is None:
        tijd = tijd.tz_localize("UTC")
    return tijd.tz_convert(AMS).to_pydatetime().replace(second=0, microsecond=0)


def _tekst(tijd):
    return tijd.strftime("%d-%m-%Y %H:%M") if tijd else "-"


def _naar_utc_tekst(datum, tijd):
    return (
        dt.datetime.combine(datum, tijd, tzinfo=AMS)
        .astimezone(dt.timezone.utc)
        .isoformat()
    )


def _getal(waarde):
    """Getal of None (ook bij lege of foute waarde)."""
    try:
        getal = float(waarde)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(getal) else getal


def _nl(getal):
    """Getal netjes tonen: 90 i.p.v. 90.0 en een komma i.p.v. een punt."""
    if getal is None:
        return "-"
    if float(getal).is_integer():
        return str(int(getal))
    return f"{getal:g}".replace(".", ",")


def _wis_caches():
    """Na een wijziging: onthouden starts, gereedmeldingen en namen vergeten."""
    from components.afkeur_popup import _namen_uit_afkeur
    from components.order_actie import _wis_alles

    _wis_alles()
    _namen_uit_afkeur.clear()


def _klaar(melding):
    """Wijziging gelukt: caches wissen, melding tonen en het venster verversen."""
    _wis_caches()
    bereid_boekingen(alles=False)
    st.session_state.bb_melding = melding
    st.rerun(scope="fragment")


def _hoort_bij(rij, plaats):
    """Hoort deze rij bij de bewerkingsplaats? (DR0041 telt als DR0042, enz.)"""
    rij_plaats = rij.get("bewerkingsplaats") or rij.get("machine") or ""
    return _plaats_netjes(rij_plaats) == _plaats_netjes(plaats)


def _haal_rijen(supabase, tabel, productieordernr, plaats, volgorde):
    """Altijd vers uit Supabase, zodat de beheerder de echte stand ziet."""
    rijen = (
        supabase.table(tabel)
        .select("*")
        .eq("productieordernr", productieordernr)
        .execute()
        .data
        or []
    )
    rijen = [
        r
        for r in rijen
        if _order_netjes(r.get("productieordernr")) == _order_netjes(productieordernr)
        and _hoort_bij(r, plaats)
    ]
    return sorted(rijen, key=lambda r: str(r.get(volgorde) or ""))


def _knoppen(soort, rij_id):
    """Knoppen Wijzigen / Verwijderen; geeft terug wat er open staat."""
    open_sleutel = f"bb_open_{soort}_{rij_id}"
    wijzig_kolom, weg_kolom = st.columns(2)
    if wijzig_kolom.button("✏️ Wijzigen", key=f"bb_knop_w_{soort}_{rij_id}", width="stretch"):
        st.session_state[open_sleutel] = "wijzigen"
    if weg_kolom.button("🗑️ Verwijderen", key=f"bb_knop_v_{soort}_{rij_id}", width="stretch"):
        st.session_state[open_sleutel] = "verwijderen"
    return open_sleutel, st.session_state.get(open_sleutel)


def _bevestig_verwijderen(open_sleutel, vraag):
    """Ja/Nee bij verwijderen; True als de beheerder op 'Ja' klikt."""
    st.warning(vraag)
    ja_kolom, nee_kolom = st.columns(2)
    ja = ja_kolom.button(
        "Ja, verwijderen", key=f"{open_sleutel}_ja", type="primary", width="stretch"
    )
    if nee_kolom.button("Nee", key=f"{open_sleutel}_nee", width="stretch"):
        st.session_state[open_sleutel] = None
        st.rerun(scope="fragment")
    return ja


def _datum_tijd_invoer(label, sleutel, waarde):
    """Datum + tijd naast elkaar; geeft (datum, tijd) terug."""
    datum_kolom, tijd_kolom = st.columns(2)
    datum = datum_kolom.date_input(
        f"{label} datum", value=waarde.date(), format="DD-MM-YYYY", key=f"{sleutel}_d"
    )
    tijd = tijd_kolom.time_input(
        f"{label} tijd", value=waarde.time(), step=60, key=f"{sleutel}_t"
    )
    return datum, tijd


# ---------------------------------------------------------------------
# Start/stop-boekingen (order_starts)
# ---------------------------------------------------------------------

def _start_stop_boeking(supabase, rij, machine_codes, machine_info, namen):
    rij_id = rij["id"]
    start = _naar_ams(rij.get("gestart_op"))
    stop = _naar_ams(rij.get("gestopt_op"))

    with st.container(border=True):
        regel = f"**{rij.get('machine') or '-'}** · {rij.get('operator') or '-'}"
        st.markdown(regel)
        tekst = f"Start {_tekst(start)} · Stop {_tekst(stop) if stop else 'loopt nog'}"
        if rij.get("onbemand"):
            tekst += f" · onbemand {_nl(_getal(rij.get('onbemand_uren')))} uur"
        if rij.get("aantal_gemaakt") is not None:
            tekst += f" · {rij.get('aantal_gemaakt')} stuks gemaakt"
        st.caption(tekst)

        open_sleutel, open_staat = _knoppen("start", rij_id)

        if open_staat == "verwijderen":
            if _bevestig_verwijderen(
                open_sleutel, "Deze start/stop-boeking echt verwijderen?"
            ):
                try:
                    antwoord = (
                        supabase.table("order_starts").delete().eq("id", rij_id).execute()
                    )
                except Exception as fout:
                    st.error(f"Verwijderen mislukt: {fout}")
                    return
                if not antwoord.data:
                    st.error(GEEN_WIJZIGING)
                    return
                _klaar("Start/stop-boeking is verwijderd.")

        elif open_staat == "wijzigen":
            s = f"bb_s_{rij_id}"
            huidige_machine = rij.get("machine") or ""
            machine_opties = list(machine_codes)
            if huidige_machine and huidige_machine not in machine_opties:
                machine_opties.insert(0, huidige_machine)
            machine = st.selectbox(
                "Machine",
                machine_opties,
                index=machine_opties.index(huidige_machine)
                if huidige_machine in machine_opties
                else None,
                format_func=lambda p: f"{p} - {machine_info[p]['omschrijving']}"
                if p in machine_info
                else p,
                key=f"{s}_machine",
            )
            operator_opties = sorted(set(namen) | {rij.get("operator") or ""} - {""})
            operator = st.selectbox(
                "Operator",
                operator_opties,
                index=operator_opties.index(rij["operator"])
                if rij.get("operator") in operator_opties
                else None,
                accept_new_options=True,
                key=f"{s}_operator",
            )

            start_datum, start_tijd = _datum_tijd_invoer(
                "Start", f"{s}_start", start or dt.datetime.now(AMS)
            )
            gestopt = st.checkbox(
                "Is gestopt", value=stop is not None, key=f"{s}_gestopt"
            )
            stop_datum = stop_tijd = None
            if gestopt:
                stop_datum, stop_tijd = _datum_tijd_invoer(
                    "Stop", f"{s}_stop", stop or dt.datetime.now(AMS).replace(second=0, microsecond=0)
                )
            onbemand = st.checkbox(
                "Onbemand gelopen", value=bool(rij.get("onbemand")), key=f"{s}_onb"
            )
            onbemand_uren = None
            if onbemand:
                onbemand_uren = st.number_input(
                    "Aantal uren onbemand gelopen",
                    min_value=0.0,
                    max_value=168.0,
                    step=0.5,
                    value=_getal(rij.get("onbemand_uren")) or 0.0,
                    key=f"{s}_onb_uren",
                )

            annuleer_kolom, opslaan_kolom = st.columns(2)
            if annuleer_kolom.button("Annuleren", key=f"{s}_annuleer", width="stretch"):
                st.session_state[open_sleutel] = None
                st.rerun(scope="fragment")
            if not opslaan_kolom.button(
                "Opslaan", key=f"{s}_opslaan", type="primary", width="stretch"
            ):
                return

            nieuw_start = dt.datetime.combine(start_datum, start_tijd, tzinfo=AMS)
            fout = None
            if not operator or not str(operator).strip():
                fout = "Vul de naam van de operator in."
            elif not machine:
                fout = "Kies een machine."
            elif gestopt and dt.datetime.combine(stop_datum, stop_tijd, tzinfo=AMS) <= nieuw_start:
                fout = "De stoptijd moet na de starttijd liggen."
            elif onbemand and not (onbemand_uren and onbemand_uren > 0):
                fout = "Vul het aantal uren in dat de machine onbemand is gelopen."
            if fout:
                st.error(fout)
                return

            wijziging = {
                "machine": machine,
                "operator": str(operator).strip(),
                "gestart_op": _naar_utc_tekst(start_datum, start_tijd),
                "gestopt_op": _naar_utc_tekst(stop_datum, stop_tijd) if gestopt else None,
                "onbemand": onbemand,
                "onbemand_uren": onbemand_uren if onbemand else None,
            }
            if machine in machine_info:
                wijziging["machinegroep"] = GROEP_NAMEN[machine_info[machine]["groep"]]
            try:
                antwoord = (
                    supabase.table("order_starts")
                    .update(wijziging)
                    .eq("id", rij_id)
                    .execute()
                )
            except Exception as fout_db:
                st.error(f"Opslaan mislukt: {fout_db}")
                return
            if not antwoord.data:
                st.error(GEEN_WIJZIGING)
                return
            _klaar("Start/stop-boeking is gewijzigd.")


# ---------------------------------------------------------------------
# Gereedmeldingen / afkeur (afkeur_registraties)
# ---------------------------------------------------------------------

def _verwijder_meetrapporten(supabase, bestanden):
    """Bestanden uit de bucket halen; geeft een foutmelding terug of None."""
    paden = [b.get("pad") for b in bestanden or [] if b.get("pad")]
    if not paden:
        return None
    try:
        supabase.storage.from_("meetrapporten").remove(paden)
    except Exception as fout:
        return str(fout)
    return None


def _gereedmelding(supabase, rij, machine_codes, machine_info, namen):
    rij_id = rij["id"]
    regels = rij.get("afkeur_regels") or []
    bestanden = rij.get("meetrapporten") or []

    with st.container(border=True):
        kop = "🔵 Gereedmelding" if rij.get("gereed") else "Afkeurregistratie"
        st.markdown(f"**{kop}** · {rij.get('machine') or '-'} · {rij.get('operator') or '-'}")
        st.caption(
            f"Geregistreerd {_tekst(_naar_ams(rij.get('aangemaakt_op')))} · "
            f"goed {rij.get('aantal_goed') or 0} · afkeur {rij.get('totaal_afkeur') or 0} · "
            f"insteltijd {_nl(_getal(rij.get('insteltijd_min')))} min · "
            f"cyclustijd {_nl(_getal(rij.get('cyclustijd_sec')))} sec · "
            f"{len(bestanden)} meetrapport(en)"
        )

        open_sleutel, open_staat = _knoppen("afkeur", rij_id)

        if open_staat == "verwijderen":
            vraag = "Deze registratie echt verwijderen?"
            if rij.get("gereed"):
                vraag += " De bewerking staat daarna niet meer op 'Order Gereed'."
            if bestanden:
                vraag += f" De {len(bestanden)} meetrapport(en) worden ook verwijderd."
            if _bevestig_verwijderen(open_sleutel, vraag):
                try:
                    antwoord = (
                        supabase.table("afkeur_registraties")
                        .delete()
                        .eq("id", rij_id)
                        .execute()
                    )
                except Exception as fout:
                    st.error(f"Verwijderen mislukt: {fout}")
                    return
                if not antwoord.data:
                    st.error(GEEN_WIJZIGING)
                    return
                melding = "Registratie is verwijderd."
                fout_bestanden = _verwijder_meetrapporten(supabase, bestanden)
                if fout_bestanden:
                    melding += f" Let op: meetrapporten konden niet worden verwijderd ({fout_bestanden})."
                _klaar(melding)

        elif open_staat == "wijzigen":
            s = f"bb_a_{rij_id}"
            huidige_machine = rij.get("machine") or ""
            machine_opties = list(machine_codes)
            if huidige_machine and huidige_machine not in machine_opties:
                machine_opties.insert(0, huidige_machine)
            machine = st.selectbox(
                "Machine",
                machine_opties,
                index=machine_opties.index(huidige_machine)
                if huidige_machine in machine_opties
                else None,
                format_func=lambda p: f"{p} - {machine_info[p]['omschrijving']}"
                if p in machine_info
                else p,
                key=f"{s}_machine",
            )
            naam_opties = sorted(
                set(namen)
                | {rij.get("operator") or "", rij.get("eerste_controle_door") or ""}
                - {""}
            )
            operator = st.selectbox(
                "Operator",
                naam_opties,
                index=naam_opties.index(rij["operator"])
                if rij.get("operator") in naam_opties
                else None,
                accept_new_options=True,
                key=f"{s}_operator",
            )
            controle_door = st.selectbox(
                "1e productcontrole gedaan door",
                naam_opties,
                index=naam_opties.index(rij["eerste_controle_door"])
                if rij.get("eerste_controle_door") in naam_opties
                else None,
                accept_new_options=True,
                key=f"{s}_controle",
            )
            aantal_goed = st.number_input(
                "Aantal goede producten",
                min_value=0,
                step=1,
                value=int(rij.get("aantal_goed") or 0),
                key=f"{s}_goed",
            )

            st.markdown("**Afkeur**")
            groep = machine_info[machine]["groep"] if machine in machine_info else None
            oorzaak_namen = [o["naam"] for o in AFKEUR_OORZAKEN.get(groep, [])]
            # Oude oorzaken die niet meer in de lijst staan toch kunnen tonen
            for r in regels:
                if r.get("oorzaak") and r["oorzaak"] not in oorzaak_namen:
                    oorzaak_namen.append(r["oorzaak"])
            begin = pd.DataFrame(
                {
                    "oorzaak": pd.Series([r.get("oorzaak") for r in regels], dtype="object"),
                    "aantal": pd.Series([_getal(r.get("aantal")) for r in regels], dtype="float"),
                }
            )
            nieuwe_regels = st.data_editor(
                begin,
                num_rows="dynamic",
                width="stretch",
                hide_index=True,
                key=f"{s}_regels",
                column_config={
                    "oorzaak": st.column_config.SelectboxColumn(
                        "Oorzaak", options=oorzaak_namen, width="large"
                    ),
                    "aantal": st.column_config.NumberColumn(
                        "Aantal", min_value=0, step=1, format="%d"
                    ),
                },
            )

            st.markdown("**Werkelijke tijden**")
            instel_kolom, cyclus_kolom = st.columns(2)
            instel = instel_kolom.number_input(
                "Insteltijd (minuten)",
                min_value=0.0,
                step=5.0,
                value=_getal(rij.get("insteltijd_min")),
                key=f"{s}_instel",
            )
            cyclus = cyclus_kolom.number_input(
                "Cyclustijd per stuk (seconden)",
                min_value=0.0,
                max_value=36000.0,
                step=1.0,
                value=_getal(rij.get("cyclustijd_sec")),
                key=f"{s}_cyclus",
            )

            houden = bestanden
            if bestanden:
                houden = st.multiselect(
                    "Meetrapporten (haal een rapport weg om het te verwijderen)",
                    options=list(range(len(bestanden))),
                    default=list(range(len(bestanden))),
                    format_func=lambda i: bestanden[i].get("naam") or bestanden[i].get("pad"),
                    key=f"{s}_bestanden",
                )
                houden = [bestanden[i] for i in houden]

            gereed = st.checkbox(
                "Order gereedgemeld", value=bool(rij.get("gereed")), key=f"{s}_gereed"
            )

            annuleer_kolom, opslaan_kolom = st.columns(2)
            if annuleer_kolom.button("Annuleren", key=f"{s}_annuleer", width="stretch"):
                st.session_state[open_sleutel] = None
                st.rerun(scope="fragment")
            if not opslaan_kolom.button(
                "Opslaan", key=f"{s}_opslaan", type="primary", width="stretch"
            ):
                return

            # Controles (zelfde regels als bij het afkeurscherm)
            fout = None
            afkeur_regels = []
            ingevuld = nieuwe_regels[
                nieuwe_regels["oorzaak"].notna() | nieuwe_regels["aantal"].notna()
            ]
            if not operator or not str(operator).strip():
                fout = "Vul de naam van de operator in."
            elif not machine:
                fout = "Kies een machine."
            elif not controle_door or not str(controle_door).strip():
                fout = "Vul in wie de 1e productcontrole heeft gedaan."
            else:
                for _, r in ingevuld.iterrows():
                    if pd.isna(r["oorzaak"]) or not r["oorzaak"]:
                        fout = "Kies bij elke afkeurregel een oorzaak."
                        break
                    if pd.isna(r["aantal"]) or not r["aantal"] > 0:
                        fout = "Vul bij elke afkeurregel een aantal in."
                        break
                    afkeur_regels.append({"oorzaak": r["oorzaak"], "aantal": int(r["aantal"])})
            if fout is None:
                for oorzaak in AFKEUR_OORZAKEN.get(groep, []):
                    if oorzaak["max_delen"] is not None:
                        som = sum(
                            r["aantal"] for r in afkeur_regels if r["oorzaak"] == oorzaak["naam"]
                        )
                        if som > oorzaak["max_delen"]:
                            fout = f"{oorzaak['naam']}: maximaal {oorzaak['max_delen']} delen."
                            break
            if fout is None and cyclus is not None and cyclus <= 0:
                fout = "De cyclustijd moet groter zijn dan 0 seconden."
            if fout is None and gereed and (instel is None or cyclus is None):
                fout = "Vul bij een gereedmelding de insteltijd en cyclustijd in."
            if fout:
                st.error(fout)
                return

            wijziging = {
                "machine": machine,
                "operator": str(operator).strip(),
                "eerste_controle_door": str(controle_door).strip(),
                "aantal_goed": int(aantal_goed),
                "afkeur_regels": afkeur_regels,
                "totaal_afkeur": sum(r["aantal"] for r in afkeur_regels),
                "insteltijd_min": instel,
                "cyclustijd_sec": cyclus,
                "gereed": gereed,
                "meetrapporten": houden,
            }
            if machine in machine_info:
                wijziging["machinegroep"] = GROEP_NAMEN[machine_info[machine]["groep"]]
            try:
                antwoord = (
                    supabase.table("afkeur_registraties")
                    .update(wijziging)
                    .eq("id", rij_id)
                    .execute()
                )
            except Exception as fout_db:
                st.error(f"Opslaan mislukt: {fout_db}")
                return
            if not antwoord.data:
                st.error(GEEN_WIJZIGING)
                return

            melding = "Registratie is gewijzigd."
            weg = [b for b in bestanden if b not in houden]
            fout_bestanden = _verwijder_meetrapporten(supabase, weg)
            if fout_bestanden:
                melding += f" Let op: meetrapporten konden niet worden verwijderd ({fout_bestanden})."
            _klaar(melding)


# ---------------------------------------------------------------------
# Het blok in het venster
# ---------------------------------------------------------------------

def toon_boekingen(supabase, productieordernr, plaats, machine_codes, machine_info, namen):
    """Lijst met alle boekingen van deze bewerking, met Wijzigen en Verwijderen."""
    if st.session_state.get("bb_melding"):
        st.success(st.session_state.pop("bb_melding"))

    try:
        starts = _haal_rijen(supabase, "order_starts", productieordernr, plaats, "gestart_op")
        afkeur = _haal_rijen(
            supabase, "afkeur_registraties", productieordernr, plaats, "aangemaakt_op"
        )
    except Exception as fout:
        st.error(f"Boekingen ophalen mislukt: {fout}")
        return

    st.markdown("**Start/stop-boekingen**")
    if not starts:
        st.caption("Geen start/stop-boekingen.")
    for rij in starts:
        _start_stop_boeking(supabase, rij, machine_codes, machine_info, namen)

    st.markdown("**Gereedmeldingen en afkeur**")
    if not afkeur:
        st.caption("Geen gereedmeldingen of afkeurregistraties.")
    for rij in afkeur:
        _gereedmelding(supabase, rij, machine_codes, machine_info, namen)
