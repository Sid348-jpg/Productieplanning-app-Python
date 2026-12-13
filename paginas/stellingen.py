# Plattegrond verspaning: machines en materiaalstellingen van bovenaf.
# Tik op een stelling voor het vooraanzicht, tik op een vak om de bundels te zien of (beheerder) een bundel
# neer te leggen of weg te halen: soort, diameter, lengte, aantal staven, PO-nummer en artikel.
# Per plek kunnen meerdere bundels liggen (tabel verspaning_bundels).
import streamlit as st

from components.klikbare_tekening import klikbare_tekening
from utils import stelling_opslag
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.stelling_indeling import (
    LENGTE_STELLING_M, REKKEN, bundel_kenmerk, bundel_regels, controleer_bundel, getal, locaties_van, maat, ontleed,
    zoek_locaties,
)
from utils.plattegrond_tekening import bovenaanzicht
from utils.stelling_tekening import telling, vooraanzicht

pagina_kop("paginas/stellingen.py")


voorraad, _ = laad_gegevens("voorraad")
artikelen = {a["artikelnummer"]: a for a in (voorraad or []) if a.get("artikelnummer")}
bakken = stelling_opslag.bundels_per_locatie({n: a.get("omschrijving", "") for n, a in artikelen.items()})
if bakken is None:
    st.warning(
        "De stellingen konden niet worden gelezen. Is sql/2026-12-verspaning-bundels.sql al uitgevoerd "
        "in Supabase? De plattegrond wordt leeg getoond."
    )
    bakken = {}
mag_wijzigen = bool(st.session_state.get("is_beheerder"))

links, rechts = st.columns([2, 1], vertical_alignment="bottom")
zoek = links.text_input("Zoek materiaal of locatie", placeholder="soort, diameter (bv. Ø60), PO, artikel of bv. VSA-02")
rechts.metric("Plekken bezet", telling(list(REKKEN), bakken).replace(" plekken bezet", ""))
treffers = zoek_locaties(bakken, zoek)
if zoek.strip():
    st.caption(f"{len(treffers)} locaties gevonden (rood omrand)." if treffers else "Niets gevonden.")

gekozen = klikbare_tekening(bovenaanzicht(bakken, treffers), key="verspaning_boven")
st.caption(
    "Plattegrond van de hal, machines met de bewerkingsplaats eronder (op de telefoon opzij schuiven). "
    "De oranje KUKA-robots die bewegen zijn aan het werk. "
    f"Tik op een stelling ({LENGTE_STELLING_M} m) om hem van voren te zien. Blauw = er ligt materiaal, gestippeld = leeg."
)
if gekozen and gekozen.startswith("rek:") and gekozen[4:] in REKKEN:
    st.session_state["vsp_stelling"] = gekozen[4:]

st.session_state.setdefault("vsp_stelling", next(iter(REKKEN)))
rek_id = st.segmented_control(
    "Stelling", list(REKKEN), key="vsp_stelling", format_func=lambda r: f"Stelling {r}"
) or next(iter(REKKEN))
st.caption(
    f"{telling([rek_id], bakken)}. Locatiecode: stelling-vak-niveau (bv. {rek_id}-02-3). "
    + ("Tik op een vak om een bundel neer te leggen of weg te halen." if mag_wijzigen
       else "Tik op een vak om te zien wat er ligt.")
)


def _bundel_tekst(bak):
    regel1, regel2 = bundel_regels(bak)
    kenmerk = bundel_kenmerk(bak)
    tekst = f"**{regel1}** · {regel2}" + (f" · {kenmerk}" if kenmerk else "")
    return tekst + (f" ({bak['omschrijving']})" if bak.get("omschrijving") else "")


@st.dialog("Locatie")
def venster(code):
    plek = ontleed(code)
    bundels = bakken.get(code) or []
    st.markdown(f"### {code}")
    st.caption(f"Stelling {plek['rek']} · vak {plek['vak']:02d} · niveau {plek['niveau']}")
    if bundels:
        st.markdown("\n".join(f"{i}. {_bundel_tekst(b)}" for i, b in enumerate(bundels, 1)))
    else:
        st.write("Deze plek is leeg.")
    if not mag_wijzigen:
        return

    st.markdown("**Bundel erbij leggen**")
    soort = st.text_input("Soort materiaal", placeholder="bv. C45, 42CrMo4, RVS 304")
    kol1, kol2, kol3 = st.columns(3)
    diameter = kol1.number_input("Diameter (mm)", min_value=0.0, step=1.0, format="%g", value=None)
    lengte = kol2.number_input(
        "Lengte (mm)", min_value=0.0, max_value=LENGTE_STELLING_M * 1000.0, step=100.0, format="%g", value=6000.0,
    )
    aantal = kol3.number_input("Aantal lengtes", min_value=0.0, step=1.0, format="%g", value=None)
    kol4, kol5 = st.columns(2)
    po_nummer = kol4.text_input("PO-nummer", placeholder="bv. 4500123456")
    nummers = list(artikelen)
    artikel = kol5.selectbox(
        "Artikel (LM_MAT)", nummers, index=None, placeholder="Typ artikelnummer",
        format_func=lambda n: f"{n} – {artikelen[n].get('omschrijving', '')}",
    )
    if st.button("Bundel opslaan", type="primary", width="stretch"):
        if fouten := controleer_bundel(soort, diameter, lengte, aantal):
            st.error(" ".join(fouten))
        else:
            stelling_opslag.voeg_bundel_toe(code, soort, diameter, lengte, aantal, po_nummer, artikel or "")
            st.session_state["vsp_melding"] = f"Bundel Ø{diameter:g} {soort.strip()} ligt nu op {code}."
            st.rerun()

    if bundels:
        st.markdown("**Bundel weghalen**")
        weg = st.selectbox(
            "Welke bundel", range(len(bundels)), index=None, placeholder="Kies de bundel",
            format_func=lambda i: f"{i + 1}. " + _bundel_tekst(bundels[i]).replace("**", ""),
        )
        zeker = st.checkbox("Ja, haal deze bundel weg", disabled=weg is None)
        if st.button("Weghalen", width="stretch", disabled=weg is None or not zeker):
            stelling_opslag.haal_bundel_weg(bundels[weg]["id"])
            st.session_state["vsp_melding"] = f"Bundel weggehaald van {code}."
            st.rerun()


gekozen_vak = klikbare_tekening(vooraanzicht(rek_id, bakken, treffers), key="verspaning_voor")
if gekozen_vak and gekozen_vak.startswith("loc:") and ontleed(gekozen_vak[4:]):
    venster(gekozen_vak[4:])

if melding := st.session_state.pop("vsp_melding", None):
    st.toast(melding, icon="✅")

rijen = [
    {"Locatie": c, "Soort": b.get("materiaalsoort") or "", "Diameter (mm)": getal(b.get("diameter")),
     "Lengte": maat(b.get("lengte")), "Aantal": getal(b.get("aantal")), "PO-nummer": b.get("po_nummer") or "",
     "Artikel": b.get("artikelnummer") or ""}
    for c in locaties_van(rek_id) for b in bakken.get(c, [])
]
if rijen:
    getal_kolom = st.column_config.NumberColumn(format="%g")
    st.dataframe(rijen, hide_index=True, column_config={"Diameter (mm)": getal_kolom, "Aantal": getal_kolom})
