"""Meetrapporten van registraties openen en (ook later) bijvoegen."""

import streamlit as st

from utils.meetrapporten import BUCKET, voeg_toe
from utils.status import wis_status_cache


def lijst_rapporten(supabase, bestanden):
    for bestand in bestanden or []:
        naam_kolom, knop_kolom = st.columns([4, 1])
        naam_kolom.write(bestand.get("naam", bestand.get("pad", "")))
        try:
            antwoord = supabase.storage.from_(BUCKET).create_signed_url(bestand["pad"], 300)
            link = antwoord.get("signedURL") or antwoord.get("signedUrl")
            if link:
                knop_kolom.link_button("Openen", link, width="stretch")
            else:
                knop_kolom.write("Niet gevonden")
        except Exception as fout:
            knop_kolom.write(f"Fout: {fout}")


def _registratie_tekst(r):
    delen = [r.get("bewerkingsplaats") or r.get("machine") or "-"]
    if r.get("machine") and r["machine"] != delen[0]:
        delen.append(r["machine"])
    if r.get("operator"):
        delen.append(r["operator"])
    delen.append(f"{len(r.get('meetrapporten') or [])} rapport(en)")
    return " · ".join(delen)


def rapport_bijvoegen(supabase, registraties, sleutel):
    """Veld om rapporten bij één van deze registraties te voegen. Geeft True als het gelukt is
    (de aanroeper laadt dan opnieuw). Alleen nodig: id, productieordernr en de machine."""
    if not registraties:
        return False
    teller = st.session_state.get("mr_teller", 0)  # na opslaan een leeg uploadveld
    registratie = registraties[0]
    if len(registraties) > 1:
        # Begin bij de eerste bewerking die nog geen rapport heeft
        begin = next((i for i, r in enumerate(registraties) if not r.get("meetrapporten")), 0)
        keuze = st.selectbox(
            "Bij welke bewerking hoort het rapport?",
            range(len(registraties)),
            index=begin,
            format_func=lambda i: _registratie_tekst(registraties[i]),
            key=f"mr_keuze_{sleutel}_{teller}",
        )
        registratie = registraties[keuze]
    bestanden = st.file_uploader(
        "Meetrapport bijvoegen (meerdere tegelijk mogelijk)",
        accept_multiple_files=True,
        key=f"mr_bestanden_{sleutel}_{registratie['id']}_{teller}",
    )
    if not st.button(
        "Meetrapport opslaan", type="primary", width="stretch",
        disabled=not bestanden, key=f"mr_opslaan_{sleutel}",
    ):
        return False
    with st.spinner("Bezig met uploaden..."):
        try:
            voeg_toe(supabase, registratie["id"], registratie["productieordernr"], bestanden)
        except Exception as fout:
            st.error(f"Meetrapport bijvoegen mislukt: {fout}")
            return False
    st.session_state.mr_teller = teller + 1
    st.session_state.mr_melding = (
        f"{len(bestanden)} meetrapport(en) bijgevoegd bij order {registratie['productieordernr']}."
    )
    wis_status_cache()
    return True


def toon_melding():
    if st.session_state.get("mr_melding"):
        st.success(st.session_state.pop("mr_melding"))
