import re
import time
import unicodedata

import pandas as pd
import streamlit as st

from components.order_actie import (
    MACHINE_INFO,
    MACHINE_KEUZES,
    machine_label,
    _namen_uit_tabel,
    _wis_alles,
)
from data.afkeur_oorzaken import AFKEUR_OORZAKEN
from data.bewerkingsplaatsen import GROEP_NAMEN
from utils.opslag import laad_gegevens
from utils.tijden import gepland_voor, geplande_tijden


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
    rijen = (
        _supabase.table("afkeur_registraties")
        .select("operator, eerste_controle_door")
        .execute()
        .data
        or []
    )
    namen = set()
    for rij in rijen:
        if rij.get("operator"):
            namen.add(rij["operator"])
        if rij.get("eerste_controle_door"):
            namen.add(rij["eerste_controle_door"])
    return namen


def _namen(supabase):
    """Namen van operators en controleurs; 5 minuten onthouden."""
    namen = set()
    try:
        namen |= _namen_uit_afkeur(supabase)
    except Exception:
        pass
    try:
        namen |= _namen_uit_tabel(supabase, "order_starts")
    except Exception:
        pass
    return sorted(namen)


def bereid_afkeur():
    """Aanroepen vlak voordat het venster opent: alles leegmaken."""
    for sleutel in list(st.session_state.keys()):
        if str(sleutel).startswith("ap_"):
            del st.session_state[sleutel]


@st.dialog("Afkeur en gereedmelden", width="medium")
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
    st.markdown("**Afkeur**")
    oorzaken = []
    if not machine:
        st.caption("Kies eerst een machine, dan verschijnen de afkeuroorzaken.")
        regels = pd.DataFrame(columns=["oorzaak", "aantal"])
    else:
        oorzaken = AFKEUR_OORZAKEN.get(MACHINE_INFO[machine]["groep"], [])
        limieten = [
            f"{o['naam']}: max {o['max_delen']}"
            for o in oorzaken
            if o["max_delen"] is not None
        ]
        if limieten:
            st.caption("Let op: " + ", ".join(limieten) + " delen.")
        begin = pd.DataFrame(
            {
                "oorzaak": pd.Series([None], dtype="object"),
                "aantal": pd.Series([None], dtype="float"),
            }
        )
        regels = st.data_editor(
            begin,
            num_rows="dynamic",
            width="stretch",
            hide_index=True,
            key=f"ap_regels_{machine}",
            column_config={
                "oorzaak": st.column_config.SelectboxColumn(
                    "Oorzaak", options=[o["naam"] for o in oorzaken], width="large"
                ),
                "aantal": st.column_config.NumberColumn(
                    "Aantal", min_value=0, step=1, format="%d"
                ),
            },
        )

    ingevuld = regels[regels["oorzaak"].notna() | regels["aantal"].notna()]
    totaal_afkeur = int(pd.to_numeric(ingevuld["aantal"], errors="coerce").fillna(0).sum())
    goed = int(aantal_goed or 0)
    if goed + totaal_afkeur > 0:
        percentage = totaal_afkeur / (goed + totaal_afkeur) * 100
    else:
        percentage = 0.0
    st.caption(
        f"Totaal afkeur: {totaal_afkeur} ({percentage:.1f}%)".replace(".", ",")
    )

    # ---------- Werkelijke tijden ----------
    st.markdown("**Werkelijke tijden**")
    instel_kolom, cyclus_kolom = st.columns(2)
    instel_tekst = instel_kolom.text_input(
        "Insteltijd (minuten)", placeholder="bijv. 90", key="ap_instel"
    )
    cyclus_tekst = cyclus_kolom.text_input(
        "Cyclustijd per stuk (seconden)", placeholder="bijv. 75", key="ap_cyclus"
    )

    # ---------- Meetrapporten ----------
    st.markdown("**Meetrapporten**")
    bestanden = st.file_uploader(
        "Kies meetrapporten (meerdere tegelijk mogelijk)",
        accept_multiple_files=True,
        key="ap_bestanden",
    )

    gereed = st.checkbox("Order gereedmelden", value=start_gereed, key="ap_gereed")

    # ---------- Knoppen ----------
    annuleer_kolom, opslaan_kolom = st.columns(2)
    if annuleer_kolom.button("Annuleren", width="stretch"):
        st.rerun()

    if not opslaan_kolom.button("Opslaan", type="primary", width="stretch"):
        return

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

    afkeur_regels = []
    if fout is None:
        for _, rij in ingevuld.iterrows():
            if pd.isna(rij["oorzaak"]) or not rij["oorzaak"]:
                fout = "Kies bij elke afkeurregel een oorzaak."
                break
            if pd.isna(rij["aantal"]) or not rij["aantal"] > 0:
                fout = "Vul bij elke afkeurregel een aantal in."
                break
            afkeur_regels.append({"oorzaak": rij["oorzaak"], "aantal": int(rij["aantal"])})

    if fout is None:
        for oorzaak in oorzaken:
            if oorzaak["max_delen"] is not None:
                som = sum(r["aantal"] for r in afkeur_regels if r["oorzaak"] == oorzaak["naam"])
                if som > oorzaak["max_delen"]:
                    fout = f"{oorzaak['naam']}: maximaal {oorzaak['max_delen']} delen."
                    break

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
    with st.spinner("Bezig met opslaan..."):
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
                geplande_tijden(weekbezetting),
                productieordernr,
                bewerkingsplaats or MACHINE_INFO[machine]["plaats"],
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
        except Exception as opslaan_fout:
            st.error(f"Opslaan mislukt: {opslaan_fout}")

    if gelukt:
        # Onthouden statussen en namen vergeten, zodat iedereen het meteen ziet
        _wis_alles()
        _namen_uit_afkeur.clear()
        tekst = "gereedgemeld" if gereed else "opgeslagen"
        st.session_state.melding_planning = (
            f"Afkeur voor order {productieordernr} is {tekst}."
        )
        st.rerun()