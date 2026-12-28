"""
Beheer > Importeren: inkoop en uitbesteding (TOTINKOOP*.txt) met de hand inlezen, hetzelfde als
auto_import.py. Elk bestand met een productienummer én een calculatienummer vult ook de koppeling
waarmee Levertijd berekenen de machines en uren per artikel vindt. Prijzen worden niet bewaard.
"""
import datetime as dt

import streamlit as st

from utils.artikel_route import KOPPELING, lees_koppeling
from utils.importeren import is_uitbesteding_lijst, lees_inkoop, lees_tekst, lees_uitbesteding, vat_inkoop_samen
from utils.opslag import bewaar_gegevens, laad_gegevens

STUK = 500


def lees_bestand(naam, inhoud):
    """-> (tabel of None, sleutelkolom, regels, koppeling). None = alleen de koppeling is bruikbaar."""
    tekst = lees_tekst(inhoud)
    koppeling = lees_koppeling(tekst)
    if "TOTINKOOP" not in naam.upper():
        if not koppeling:
            raise ValueError("geen kolommen met een productienummer en een calculatienummer gevonden")
        return None, "", [], koppeling
    if is_uitbesteding_lijst(naam):
        tabel, sleutel, regels = "uitbesteding", "sleutel", lees_uitbesteding(tekst)
    else:
        tabel, sleutel, regels = "inkoop_levertijden", "productienummer", vat_inkoop_samen(lees_inkoop(tekst))
    if not regels:
        raise ValueError("geen regels gevonden")
    return tabel, sleutel, regels, koppeling


def inkoop_importeren():
    st.subheader("Inkoop en uitbesteding importeren")
    st.markdown("**Te laden bestanden: TOTINKOOP.txt, TOTINKOOP_UB_....txt**")
    bekend = laad_gegevens(KOPPELING)[0] or {}
    st.caption(f"Nu in de app: {len(bekend)} productienummers gekoppeld aan een calculatienummer. Een ander "
               "Bemet-bestand waar beide nummers in staan mag ook; daaruit komt alleen de koppeling. "
               "Prijzen worden niet bewaard.")
    bestanden = st.file_uploader("Kies een of meer bestanden", type=["txt"], accept_multiple_files=True,
                                 key=f"upload_inkoop_{st.session_state.import_teller}")
    gelezen = []
    for bestand in bestanden or []:
        try:
            tabel, sleutel, regels, koppeling = lees_bestand(bestand.name, bestand.getvalue())
        except Exception as fout:
            st.error(f"{bestand.name}: {fout}. Dit bestand wordt overgeslagen.")
            continue
        gelezen.append((tabel, sleutel, regels, koppeling))
        st.info(f"{bestand.name}: {len(regels)} regels, {len(koppeling)} gekoppelde productienummers.")
    if not gelezen or not st.button("Importeren", type="primary", key="knop_inkoop"):
        return
    try:
        nu = dt.datetime.now(dt.timezone.utc).isoformat()
        for tabel, sleutel, regels, _ in gelezen:
            for i in range(0, len(regels), STUK):
                st.session_state.supabase.table(tabel).upsert(
                    [{**r, "bijgewerkt": nu} for r in regels[i:i + STUK]], on_conflict=sleutel).execute()
        nieuw = {pn: calc for *_, koppeling in gelezen for pn, calc in koppeling.items()}
        bewaar_gegevens(KOPPELING, {**bekend, **nieuw})  # wist ook de onthouden gegevens
    except Exception as fout:
        st.error(f"Opslaan mislukt: {fout}")
        return
    st.session_state.import_teller += 1
    st.session_state.melding_beheer = (
        f"Inkoop en uitbesteding bewaard: {sum(len(g[2]) for g in gelezen)} regels, "
        f"{len(nieuw)} gekoppelde productienummers.")
    st.rerun()
