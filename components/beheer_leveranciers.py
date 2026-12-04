# Tabblad Leveranciers op de pagina Beheer (alleen beheerder):
# logo per leverancier, naam wijzigen, dubbele samenvoegen of verwijderen.
# De leveranciers zijn die van Gereedschap testen (tabel leveranciers).
import streamlit as st

from utils import gereedschap_opslag as op

LOGO_TYPES = ["png", "jpg", "jpeg", "webp"]


def _klaar(melding):
    st.session_state.melding_leveranciers = melding
    st.rerun()


def _nieuwe_leverancier():
    with st.form("lev_nieuw_form", clear_on_submit=True, border=False):
        kolom_naam, kolom_knop = st.columns([3, 1], vertical_alignment="bottom")
        naam = kolom_naam.text_input("Nieuwe leverancier", key="lev_nieuw")
        toevoegen = kolom_knop.form_submit_button("Toevoegen", width="stretch")
    if toevoegen:
        if not naam.strip():
            st.warning("Vul een naam in.")
        elif op._zelfde_naam(naam):
            st.warning(f"'{op._zelfde_naam(naam)['naam']}' bestaat al.")
        else:
            op.voeg_leverancier_toe(naam)
            _klaar(f"Leverancier '{naam.strip()}' toegevoegd.")


def _logo(lev):
    link = op.maak_link(lev.get("logo_pad"))
    if link:
        st.image(link, width=160)
    else:
        st.caption("Nog geen logo.")
    bestand = st.file_uploader(
        "Logo uploaden (png, jpg of webp)", type=LOGO_TYPES, key=f"lev_logo_{lev['id']}",
    )
    if st.button("Logo opslaan", key=f"lev_logo_knop_{lev['id']}", disabled=bestand is None):
        op.zet_logo(lev["id"], bestand)
        _klaar(f"Logo van {lev['naam']} opgeslagen.")


def _hernoemen(lev):
    nieuwe = st.text_input("Naam wijzigen", value=lev["naam"], key=f"lev_naam_{lev['id']}")
    if st.button("Naam opslaan", key=f"lev_naam_knop_{lev['id']}",
                 disabled=nieuwe.strip() in ("", lev["naam"])):
        try:
            op.hernoem_leverancier(lev, nieuwe)
        except ValueError as fout:
            st.warning(str(fout))
        else:
            _klaar(f"'{lev['naam']}' heet nu '{nieuwe.strip()}' (ook in de tests).")


def _samenvoegen(lev, leveranciers, aantal):
    anderen = [l for l in leveranciers if l["id"] != lev["id"]]
    if not anderen:
        return
    doel = st.selectbox(
        "Samenvoegen met (dubbele leverancier)", [None] + anderen,
        format_func=lambda l: "Kies een leverancier..." if l is None else l["naam"],
        key=f"lev_samen_{lev['id']}",
    )
    if doel is None:
        return
    st.caption(f"De {aantal} test(s) van '{lev['naam']}' gaan naar '{doel['naam']}'; "
               f"daarna wordt '{lev['naam']}' verwijderd.")
    zeker = st.checkbox("Ja, samenvoegen", key=f"lev_samen_zeker_{lev['id']}")
    if st.button("Samenvoegen", key=f"lev_samen_knop_{lev['id']}", disabled=not zeker):
        op.voeg_leveranciers_samen(lev, doel)
        _klaar(f"'{lev['naam']}' samengevoegd met '{doel['naam']}'.")


def _verwijderen(lev, tests):
    zeker = st.checkbox(f"Ja, '{lev['naam']}' verwijderen", key=f"lev_weg_zeker_{lev['id']}")
    if st.button("Verwijderen", key=f"lev_weg_knop_{lev['id']}", disabled=not zeker):
        op.verwijder_leverancier(lev, tests)
        _klaar(f"Leverancier '{lev['naam']}' verwijderd.")


def leveranciers_tab():
    """Inhoud van het tabblad Leveranciers."""
    if st.session_state.get("melding_leveranciers"):
        st.success(st.session_state.pop("melding_leveranciers"))

    st.caption("Leveranciers van Gereedschap testen. Een nieuwe naam of samenvoegen "
               "past ook de leverancier in de opgeslagen tests aan.")
    _nieuwe_leverancier()

    leveranciers = op.laad_leveranciers()
    tests = op.laad_tests()
    aantallen = op.aantal_tests_per_leverancier(tests)
    if not leveranciers:
        st.info("Nog geen leveranciers.")
        return

    for lev in leveranciers:
        aantal = aantallen.get(lev["naam"], 0)
        logo = "" if lev.get("logo_pad") else " · geen logo"
        with st.expander(f"{lev['naam']} ({aantal} test{'s' if aantal != 1 else ''}){logo}"):
            _logo(lev)
            st.divider()
            _hernoemen(lev)
            st.divider()
            _samenvoegen(lev, leveranciers, aantal)
            if aantal == 0:
                st.divider()
                _verwijderen(lev, tests)
