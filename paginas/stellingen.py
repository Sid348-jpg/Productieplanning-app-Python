# Plattegrond verspaning: machines en materiaalstellingen van bovenaf.
# Tik op een stelling voor het vooraanzicht, tik op een vak om het materiaal te zien of (beheerder) te wijzigen.
# De stellingen zijn gedeeld met de logistiek-app (tabel logistiek_bakken).
import streamlit as st

from components.klikbare_tekening import klikbare_tekening
from utils import stelling_opslag
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.stelling_indeling import REKKEN, ontleed, locaties_van, zoek_locaties
from utils.stelling_tekening import bovenaanzicht, telling, vooraanzicht

pagina_kop("paginas/stellingen.py")


def _getal(waarde):
    try:
        return float(waarde or 0)
    except (TypeError, ValueError):
        return 0.0


voorraad, _ = laad_gegevens("voorraad")
artikelen = {a["artikelnummer"]: a for a in (voorraad or []) if a.get("artikelnummer")}
bakken = stelling_opslag.bakken_per_locatie({n: a.get("omschrijving", "") for n, a in artikelen.items()})
if bakken is None:
    st.warning(
        "De stellingen konden niet worden gelezen. Is de tabel logistiek_bakken (logistiek-app) al aangemaakt "
        "in Supabase? De plattegrond wordt leeg getoond."
    )
    bakken = {}
mag_wijzigen = bool(st.session_state.get("is_beheerder"))

links, rechts = st.columns([2, 1], vertical_alignment="bottom")
zoek = links.text_input("Zoek materiaal of locatie", placeholder="artikelnummer, omschrijving of bv. VSA-02")
rechts.metric("Plekken bezet", telling(list(REKKEN), bakken).replace(" plekken bezet", ""))
treffers = zoek_locaties(bakken, zoek)
if zoek.strip():
    st.caption(f"{len(treffers)} locaties gevonden (rood omrand)." if treffers else "Niets gevonden.")

gekozen = klikbare_tekening(bovenaanzicht(bakken, treffers), key="verspaning_boven")
st.caption(
    "Machines van links naar rechts zoals in de hal, met de bewerkingsplaats eronder. "
    "Tik op een stelling (rood omrand vak) om hem van voren te zien. Gestippeld = leeg."
)
if gekozen and gekozen.startswith("rek:") and gekozen[4:] in REKKEN:
    st.session_state["vsp_stelling"] = gekozen[4:]

st.session_state.setdefault("vsp_stelling", next(iter(REKKEN)))
rek_id = st.segmented_control(
    "Stelling", list(REKKEN), key="vsp_stelling", format_func=lambda r: f"Stelling {r}"
) or next(iter(REKKEN))
st.caption(
    f"{telling([rek_id], bakken)}. Locatiecode: stelling-vak-niveau (bv. {rek_id}-02-3). "
    + ("Tik op een vak om materiaal neer te leggen, te wijzigen of weg te halen." if mag_wijzigen
       else "Tik op een vak om te zien wat er ligt.")
)


@st.dialog("Locatie")
def venster(code):
    plek = ontleed(code)
    bak = bakken.get(code)
    st.markdown(f"### {code}")
    st.caption(f"Stelling {plek['rek']} · vak {plek['vak']:02d} · niveau {plek['niveau']}")
    if bak:
        st.write(f"Nu: **{bak['artikelnummer']}** {bak['omschrijving']} · {_getal(bak['aantal']):g} stuks")
    else:
        st.write("Deze plek is leeg.")
    if not mag_wijzigen:
        return
    nummers = list(artikelen)
    huidig = nummers.index(bak["artikelnummer"]) if bak and bak["artikelnummer"] in artikelen else None
    artikel = st.selectbox(
        "Materiaal (artikel)", nummers, index=huidig, placeholder="Typ artikelnummer of omschrijving",
        format_func=lambda n: f"{n} – {artikelen[n].get('omschrijving', '')}",
    )
    aantal = st.number_input(
        "Aantal", min_value=0.0, step=1.0, format="%g", value=_getal(bak["aantal"]) if bak else None,
    )
    if artikel:
        st.caption(f"Voorraad LM_MAT: {_getal(artikelen[artikel].get('voorraad')):g}")
    knop_links, knop_rechts = st.columns(2)
    if knop_links.button("Opslaan", type="primary", width="stretch"):
        if not artikel or not aantal or aantal <= 0:
            st.error("Kies een artikel en vul een aantal in (meer dan 0).")
        else:
            stelling_opslag.bewaar_bak(code, artikel, aantal)
            st.session_state["vsp_melding"] = f"{artikel} ligt nu op {code}."
            st.rerun()
    if bak:
        zeker = st.checkbox("Ja, haal dit materiaal weg")
        if knop_rechts.button("Weghalen", width="stretch", disabled=not zeker):
            stelling_opslag.haal_bak_weg(code)
            st.session_state["vsp_melding"] = f"Materiaal weggehaald van {code}."
            st.rerun()


gekozen_vak = klikbare_tekening(vooraanzicht(rek_id, bakken, treffers), key="verspaning_voor")
if gekozen_vak and gekozen_vak.startswith("loc:") and ontleed(gekozen_vak[4:]):
    venster(gekozen_vak[4:])

if melding := st.session_state.pop("vsp_melding", None):
    st.toast(melding, icon="✅")

rijen = [
    {"Locatie": c, "Artikel": bakken[c]["artikelnummer"], "Omschrijving": bakken[c]["omschrijving"],
     "Aantal": _getal(bakken[c]["aantal"])}
    for c in locaties_van(rek_id) if c in bakken
]
if rijen:
    st.dataframe(rijen, hide_index=True, column_config={"Aantal": st.column_config.NumberColumn(format="%g")})
