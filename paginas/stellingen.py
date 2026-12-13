# Plattegrond verspaning: machines en materiaalstellingen van bovenaf.
# Tik op een stelling voor het vooraanzicht, tik op een vak om de bundels te zien of (beheerder) een bundel
# neer te leggen of weg te halen: soort, diameter, lengte, aantal staven, PO-nummer en artikel.
# Per plek kunnen meerdere bundels liggen (tabel verspaning_bundels).
# Vak "Ruw gietwerk": tik op een pallet om een artikel (E.R...) neer te zetten of weg te halen
# (beheerder en gebruikers met het vinkje mag_gietwerk); zij stellen ook het aantal naast elkaar in.
import streamlit as st

from components.klikbare_tekening import klikbare_tekening
from utils import gietwerk_opslag, stelling_opslag
from utils import ruw_gietwerk as rg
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
mag_gietwerk = bool(st.session_state.get("mag_gietwerk") or mag_wijzigen)
gietwerk, breed = gietwerk_opslag.pallets_en_breed()
if gietwerk is None:
    st.warning(
        "Het ruwe gietwerk kon niet worden gelezen. Is sql/2026-12-ruw-gietwerk.sql al uitgevoerd in Supabase? "
        "De pallets worden leeg getoond."
    )
    gietwerk = {}
omschrijvingen = {n: a.get("omschrijving", "") for n, a in artikelen.items()}

links, rechts = st.columns([2, 1], vertical_alignment="bottom")
zoek = links.text_input(
    "Zoek materiaal of locatie", placeholder="soort, diameter (bv. Ø60), PO, artikel, E.R... of bv. VSA-02"
)
rechts.metric("Plekken bezet", telling(list(REKKEN), bakken).replace(" plekken bezet", ""))
treffers = zoek_locaties(bakken, zoek) | rg.zoek_pallets(gietwerk, zoek, omschrijvingen)
if zoek.strip():
    st.caption(f"{len(treffers)} locaties gevonden (rood omrand)." if treffers else "Niets gevonden.")


@st.dialog("Pallet ruw gietwerk")
def gietwerk_venster(code):
    plek = rg.ontleed(code, breed)
    pallet = gietwerk.get(code)
    st.markdown(f"### {code}")
    st.caption(f"Ruw gietwerk · {plek['kolom']}e van links · rij {plek['rij']} (1 = onder)")
    if pallet:
        artikel = pallet["artikelnummer"]
        st.markdown(f"**{artikel}**" + (f" – {omschrijvingen[artikel]}" if omschrijvingen.get(artikel) else ""))
    else:
        st.write("Deze plek is leeg.")
    if not mag_gietwerk:
        return
    nummers = rg.gietwerk_artikelen(artikelen)
    keuze = st.selectbox(
        "Artikelnummer (begint met E.R)", nummers, index=None, placeholder="Typ artikelnummer",
        format_func=lambda n: f"{n} – {omschrijvingen.get(n, '')}" if omschrijvingen.get(n) else n,
        accept_new_options=True,
    )
    if st.button("Pallet opslaan" if not pallet else "Pallet vervangen", type="primary", width="stretch"):
        if fout := rg.controleer_artikel(keuze):
            st.error(fout)
        else:
            gietwerk_opslag.zet_pallet(code, str(keuze).strip())
            st.session_state["vsp_melding"] = f"Pallet {str(keuze).strip()} staat nu op {code}."
            st.rerun()
    if pallet:
        zeker = st.checkbox("Ja, haal deze pallet weg")
        if st.button("Pallet weghalen", width="stretch", disabled=not zeker):
            gietwerk_opslag.haal_pallet_weg(code)
            st.session_state["vsp_melding"] = f"Pallet weggehaald van {code}."
            st.rerun()


gekozen = klikbare_tekening(bovenaanzicht(bakken, treffers, gietwerk, breed), key="verspaning_boven")
st.caption(
    "Plattegrond van de hal, machines met de bewerkingsplaats eronder (op de telefoon opzij schuiven). "
    "De robots die bewegen (oranje KUKA, blauw-grijze UR10) zijn aan het werk. "
    "Tik op een pallet ruw gietwerk om te zien welk artikel erop staat. "
    f"Tik op een stelling ({LENGTE_STELLING_M} m) om hem van voren te zien. Blauw = er ligt materiaal, gestippeld = leeg."
)
if gekozen and gekozen.startswith("rek:") and gekozen[4:] in REKKEN:
    st.session_state["vsp_stelling"] = gekozen[4:]
if gekozen and gekozen.startswith("rg:") and rg.ontleed(gekozen[3:], breed):
    gietwerk_venster(gekozen[3:])

if mag_gietwerk:
    with st.expander("Ruw gietwerk: aantal pallets naast elkaar"):
        nieuw = st.number_input(
            "Pallets naast elkaar (3 hoog)", min_value=1, max_value=rg.BREED_MAX, value=breed, step=1,
        )
        if st.button("Opslaan", key="rg_breed_opslaan", disabled=nieuw == breed):
            if weg := rg.bezet_buiten(gietwerk, nieuw):
                st.error("Haal eerst deze pallets weg, ze vallen anders buiten het vak: " + ", ".join(weg))
            else:
                gietwerk_opslag.zet_breed(nieuw)
                st.session_state["vsp_melding"] = f"Ruw gietwerk: nu {nieuw} pallets naast elkaar."
                st.rerun()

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
