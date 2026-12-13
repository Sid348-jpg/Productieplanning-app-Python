# Plattegrond verspaning: machines en materiaalstellingen van bovenaf.
# Tik op een stelling voor het vooraanzicht, tik op een vak om de bundel te zien of (beheerder) neer te leggen:
# soort materiaal, diameter, lengte en aantal staven.
# De stellingen zijn gedeeld met de logistiek-app (tabel logistiek_bakken).
import streamlit as st

from components.klikbare_tekening import klikbare_tekening
from utils import stelling_opslag
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.stelling_indeling import (
    LENGTE_STELLING_M, REKKEN, bundel_regels, controleer_bundel, getal, maat, ontleed, locaties_van, zoek_locaties,
)
from utils.stelling_tekening import bovenaanzicht, telling, vooraanzicht

pagina_kop("paginas/stellingen.py")


voorraad, _ = laad_gegevens("voorraad")
artikelen = {a["artikelnummer"]: a for a in (voorraad or []) if a.get("artikelnummer")}
bakken = stelling_opslag.bakken_per_locatie({n: a.get("omschrijving", "") for n, a in artikelen.items()})
if bakken is None:
    st.warning(
        "De stellingen konden niet worden gelezen. Zijn de SQL van de logistiek-app (tabel logistiek_bakken) "
        "en sql/2026-12-stellingen-bundels.sql al uitgevoerd in Supabase? De plattegrond wordt leeg getoond."
    )
    bakken = {}
mag_wijzigen = bool(st.session_state.get("is_beheerder"))

links, rechts = st.columns([2, 1], vertical_alignment="bottom")
zoek = links.text_input("Zoek materiaal of locatie", placeholder="soort, diameter (bv. Ø60), artikel of bv. VSA-02")
rechts.metric("Plekken bezet", telling(list(REKKEN), bakken).replace(" plekken bezet", ""))
treffers = zoek_locaties(bakken, zoek)
if zoek.strip():
    st.caption(f"{len(treffers)} locaties gevonden (rood omrand)." if treffers else "Niets gevonden.")

gekozen = klikbare_tekening(bovenaanzicht(bakken, treffers), key="verspaning_boven")
st.caption(
    "Plattegrond van de hal, machines met de bewerkingsplaats eronder (op de telefoon opzij schuiven). "
    f"Tik op een stelling ({LENGTE_STELLING_M} m) om hem van voren te zien. Blauw = bundel, gestippeld = leeg."
)
if gekozen and gekozen.startswith("rek:") and gekozen[4:] in REKKEN:
    st.session_state["vsp_stelling"] = gekozen[4:]

st.session_state.setdefault("vsp_stelling", next(iter(REKKEN)))
rek_id = st.segmented_control(
    "Stelling", list(REKKEN), key="vsp_stelling", format_func=lambda r: f"Stelling {r}"
) or next(iter(REKKEN))
st.caption(
    f"{telling([rek_id], bakken)}. Locatiecode: stelling-vak-niveau (bv. {rek_id}-02-3). "
    + ("Tik op een vak om een bundel neer te leggen, te wijzigen of weg te halen." if mag_wijzigen
       else "Tik op een vak om te zien wat er ligt.")
)


@st.dialog("Locatie")
def venster(code):
    plek = ontleed(code)
    bak = bakken.get(code)
    st.markdown(f"### {code}")
    st.caption(f"Stelling {plek['rek']} · vak {plek['vak']:02d} · niveau {plek['niveau']}")
    if bak:
        regel1, regel2 = bundel_regels(bak)
        st.write(f"Nu: **{regel1}** · {regel2}")
        if bak.get("artikelnummer"):
            st.caption(f"Artikel {bak['artikelnummer']} {bak['omschrijving']}")
    else:
        st.write("Deze plek is leeg.")
    if not mag_wijzigen:
        return
    soort = st.text_input(
        "Soort materiaal", value=(bak or {}).get("materiaalsoort") or "", placeholder="bv. C45, 42CrMo4, RVS 304"
    )
    kol1, kol2, kol3 = st.columns(3)
    diameter = kol1.number_input(
        "Diameter (mm)", min_value=0.0, step=1.0, format="%g", value=getal(bak.get("diameter")) or None if bak else None,
    )
    lengte = kol2.number_input(
        "Lengte (mm)", min_value=0.0, max_value=LENGTE_STELLING_M * 1000.0, step=100.0, format="%g",
        value=getal(bak.get("lengte")) or 6000.0 if bak else 6000.0,
    )
    aantal = kol3.number_input(
        "Aantal staven", min_value=0.0, step=1.0, format="%g", value=getal(bak["aantal"]) or None if bak else None,
    )
    nummers = list(artikelen)
    huidig = nummers.index(bak["artikelnummer"]) if bak and bak.get("artikelnummer") in artikelen else None
    artikel = st.selectbox(
        "Artikel (LM_MAT, niet verplicht)", nummers, index=huidig, placeholder="Typ artikelnummer of omschrijving",
        format_func=lambda n: f"{n} – {artikelen[n].get('omschrijving', '')}",
    )
    knop_links, knop_rechts = st.columns(2)
    if knop_links.button("Opslaan", type="primary", width="stretch"):
        if fouten := controleer_bundel(soort, diameter, lengte, aantal):
            st.error(" ".join(fouten))
        else:
            stelling_opslag.bewaar_bak(code, soort, diameter, lengte, aantal, artikel or "")
            st.session_state["vsp_melding"] = f"Bundel Ø{diameter:g} {soort.strip()} ligt nu op {code}."
            st.rerun()
    if bak:
        zeker = st.checkbox("Ja, haal deze bundel weg")
        if knop_rechts.button("Weghalen", width="stretch", disabled=not zeker):
            stelling_opslag.haal_bak_weg(code)
            st.session_state["vsp_melding"] = f"Bundel weggehaald van {code}."
            st.rerun()


gekozen_vak = klikbare_tekening(vooraanzicht(rek_id, bakken, treffers), key="verspaning_voor")
if gekozen_vak and gekozen_vak.startswith("loc:") and ontleed(gekozen_vak[4:]):
    venster(gekozen_vak[4:])

if melding := st.session_state.pop("vsp_melding", None):
    st.toast(melding, icon="✅")

rijen = [
    {"Locatie": c, "Soort": bakken[c].get("materiaalsoort") or "", "Diameter (mm)": getal(bakken[c].get("diameter")),
     "Lengte": maat(bakken[c].get("lengte")), "Staven": getal(bakken[c]["aantal"]),
     "Artikel": bakken[c].get("artikelnummer") or ""}
    for c in locaties_van(rek_id) if c in bakken
]
if rijen:
    getal_kolom = st.column_config.NumberColumn(format="%g")
    st.dataframe(rijen, hide_index=True, column_config={"Diameter (mm)": getal_kolom, "Staven": getal_kolom})
