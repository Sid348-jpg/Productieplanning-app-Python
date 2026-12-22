import pandas as pd
import streamlit as st

from utils import gereedschap_catalogus as cat
from utils import houders as hd
from utils import kaart_stijl as ks
from utils.gereedschap_keuzes import STANDAARD_TYPES, machines_voor
from utils.menu import pagina_kop

ks.pagina_stijl()
pagina_kop("paginas/gereedschap_beheer.py")

MACHINES = [machine for machine, _plaats in machines_voor("Frezen")]
MAG_BEHEREN = bool(st.session_state.get("mag_gereedschap"))


def _klaar(melding):
    st.session_state.melding_houders = melding
    st.rerun()


def _kies(label, opties, huidig, sleutel):
    """Keuzelijst waarin je ook zelf iets kunt typen."""
    if huidig and huidig not in opties:
        opties = opties + [huidig]
    return st.selectbox(label, opties, index=opties.index(huidig) if huidig else None,
                        placeholder="Kies of typ...", accept_new_options=True, key=sleutel)


def _plek_invoer(sleutel, huidig=None):
    """Keuze machine (met magazijnnummer) of Kardex (la en plek)."""
    huidig = huidig or {}
    opties = MACHINES + [hd.KARDEX]
    nu = (huidig.get("machine") or hd.KARDEX) if huidig else None
    waar = st.selectbox("Waar", opties, index=opties.index(nu) if nu in opties else None,
                        placeholder="Machine of Kardex...", key=f"{sleutel}_waar")

    def getal(label, veld, naam):
        return st.number_input(label, min_value=1, step=1, value=huidig.get(veld), key=f"{sleutel}_{naam}")

    if waar == hd.KARDEX:
        links, rechts = st.columns(2)
        with links:
            la = getal("La", "kardex_la", "la")
        with rechts:
            plek = getal("Plek in de la", "kardex_plek", "plek")
        return hd.plek_velden(waar, la=la, plek=plek)
    if waar:
        return hd.plek_velden(waar, magazijnnummer=getal("Magazijnnummer", "magazijnnummer", "mag"))
    return None


def _gegevens_invoer(sleutel, huidig):
    """Velden van houder en tool."""
    nummer = st.text_input("Houdernummer", value=huidig.get("nummer") or "", key=f"{sleutel}_nummer",
                           help="Twee dezelfde houders: zet er een volgnummer achter, bijv. 4711-2.")
    links, rechts = st.columns(2)
    with links:
        opname = _kies("Opname", hd.OPNAMES, huidig.get("opname"), f"{sleutel}_opname")
        soort = _kies("Soort gereedschap", STANDAARD_TYPES, huidig.get("soort"), f"{sleutel}_soort")
    with rechts:
        span = _kies("Spansysteem", hd.SPANSYSTEMEN, huidig.get("spansysteem"), f"{sleutel}_span")
        toolcode = st.text_input("Toolcode (van de leverancier)", value=huidig.get("toolcode") or "",
                                 key=f"{sleutel}_code")

    def maat(kolom, label, veld):
        with kolom:
            waarde = huidig.get(veld)
            return st.number_input(label, min_value=0.0, step=0.5, format="%.2f",
                                   value=None if waarde is None else float(waarde), key=f"{sleutel}_{veld}")

    a, b = st.columns(2)
    diameter = maat(a, "Diameter (mm)", "diameter")
    radius = maat(b, "Hoekradius (mm)", "hoekradius")
    uitsteek = maat(a, "Uitsteeklengte (mm)", "uitsteeklengte")
    lengte = maat(b, "Totale lengte (mm)", "totale_lengte")
    tanden = st.number_input("Aantal tanden", min_value=0, step=1, value=huidig.get("aantal_tanden"),
                             key=f"{sleutel}_tanden")
    omschrijving = st.text_input("Omschrijving", value=huidig.get("omschrijving") or "",
                                 key=f"{sleutel}_oms", help="Leeg: uit de catalogus bij de toolcode.")
    return {
        "nummer": nummer.strip(), "opname": opname, "spansysteem": span, "soort": soort,
        "diameter": diameter, "hoekradius": radius, "uitsteeklengte": uitsteek,
        "totale_lengte": lengte, "aantal_tanden": None if tanden is None else int(tanden),
        "toolcode": toolcode.strip() or None, "omschrijving": omschrijving.strip() or None,
    }


def _omschrijving_uit_catalogus(velden):
    if velden["omschrijving"] or not velden["toolcode"]:
        return
    from utils.gereedschap_opslag import laad_catalogus
    regel = next((r for r in laad_catalogus()
                  if cat.code_sleutel(r.get("code")) == cat.code_sleutel(velden["toolcode"])), None)
    if regel:
        velden["omschrijving"] = regel.get("omschrijving") or None


def _controle(houders, velden, plek, eigen_id=None):
    """Foutmelding als er iets niet klopt, anders None."""
    if velden is not None:
        if not velden["nummer"]:
            return "Vul het houdernummer in."
        if hd.nummer_bestaat(houders, velden["nummer"], eigen_id):
            return f"Houdernummer {velden['nummer']} bestaat al."
    if plek is not None:
        ander = hd.bezet_door(houders, plek, eigen_id)
        if ander:
            return f"Deze plek is al bezet door houder {ander['nummer']}."
    return None


def _houder_blok(houders, houder):
    hid = houder["id"]
    st.markdown(f"**Houder {houder['nummer']}** ligt in: **{hd.plek_tekst(houder)}**")
    with st.expander("Verplaatsen", expanded=True):
        plek = _plek_invoer(f"verpl_{hid}_{hd.plek_tekst(houder)}")
        if st.button("Verplaatsen", type="primary", key=f"verpl_knop_{hid}"):
            fout = "Kies de nieuwe plek." if plek is None else _controle(houders, None, plek, hid)
            if not fout and all(houder.get(k) == v for k, v in plek.items()):
                fout = "De houder ligt daar al."
            if fout:
                st.warning(fout)
            else:
                try:
                    hd.verplaats(hid, plek)
                except Exception as e:
                    st.error(f"Verplaatsen mislukt (is de plek net bezet?): {e}")
                else:
                    _klaar(f"Houder {houder['nummer']} ligt nu in {hd.plek_tekst(plek)}.")
    if MAG_BEHEREN:
        with st.expander("Wijzigen of verwijderen"):
            velden = _gegevens_invoer(f"wijz_{hid}", houder)
            if st.button("Opslaan", key=f"wijz_knop_{hid}"):
                fout = _controle(houders, velden, None, hid)
                if fout:
                    st.warning(fout)
                else:
                    _omschrijving_uit_catalogus(velden)
                    hd.wijzig(hid, velden)
                    _klaar(f"Houder {velden['nummer']} opgeslagen.")
            zeker = st.checkbox("Ja, deze houder verwijderen", key=f"weg_zeker_{hid}")
            if st.button("Verwijderen", key=f"weg_{hid}", disabled=not zeker):
                hd.verwijder(hid)
                _klaar(f"Houder {houder['nummer']} verwijderd.")
    if st.toggle("Laatste verplaatsingen tonen", key=f"hist_{hid}"):
        regels = hd.geschiedenis(hid)
        if not regels:
            st.caption("Nog niet verplaatst.")
        for r in regels:
            tijd = pd.to_datetime(r["op"]).tz_convert("Europe/Amsterdam").strftime("%d-%m-%Y %H:%M")
            st.caption(f"{tijd} · {r['van']} → {r['naar']} · {r['door']}")


@st.fragment
def _zoeken(houders):
    if not houders:
        st.info("Er zijn nog geen houders ingevoerd.")
        return
    tekst = st.text_input("Zoek op houdernummer, toolcode of omschrijving", key="z_tekst")
    a, b = st.columns(2)
    soort = a.selectbox("Soort", sorted({h["soort"] for h in houders if h.get("soort")}),
                        index=None, placeholder="Alle", key="z_soort")
    waar = b.selectbox("Waar", MACHINES + [hd.KARDEX], index=None, placeholder="Overal", key="z_waar")
    diameter = a.number_input("Diameter (mm)", min_value=0.0, value=None, step=0.5, key="z_dia")
    uitsteek = b.number_input("Uitsteeklengte minstens (mm)", min_value=0.0, value=None, step=5.0,
                              key="z_uit")
    gevonden = hd.zoek(houders, tekst, soort, diameter, uitsteek, waar)
    st.caption(f"{len(gevonden)} van {len(houders)} houders")
    if not gevonden:
        return
    st.dataframe(pd.DataFrame([{
        "Houder": h["nummer"], "Waar": hd.plek_tekst(h), "Soort": h.get("soort"),
        "Ø": h.get("diameter"), "Uitsteek": h.get("uitsteeklengte"),
        "Omschrijving": h.get("omschrijving") or h.get("toolcode"),
    } for h in gevonden]), hide_index=True, width="stretch")
    per_id = {h["id"]: h for h in gevonden}
    gekozen = st.selectbox(
        "Kies een houder om te bekijken of verplaatsen", list(per_id), index=None,
        format_func=lambda i: f"{per_id[i]['nummer']} · {hd.plek_tekst(per_id[i])}",
        placeholder="Typ het houdernummer...", key="z_houder")
    if gekozen is not None:
        _houder_blok(houders, per_id[gekozen])


@st.fragment
def _nieuw(houders):
    # Na opslaan krijgen de velden nieuwe sleutels, zodat het formulier leeg is
    nr = st.session_state.setdefault("houder_nr", 0)
    velden = _gegevens_invoer(f"nieuw_{nr}", {})
    plek = _plek_invoer(f"nieuw_{nr}")
    if st.button("Houder opslaan", type="primary", key="nieuw_opslaan"):
        fout = _controle(houders, velden, plek) or (None if plek else "Vul in waar de houder ligt.")
        if fout:
            st.warning(fout)
            return
        _omschrijving_uit_catalogus(velden)
        try:
            hd.voeg_toe({**velden, **plek})
        except Exception as e:
            st.error(f"Opslaan mislukt: {e}")
            return
        st.session_state.houder_nr = nr + 1
        _klaar(f"Houder {velden['nummer']} opgeslagen.")


if st.session_state.get("melding_houders"):
    st.success(st.session_state.pop("melding_houders"))
try:
    alle = hd.laad_houders()
except Exception as fout:
    st.error(f"De houders zijn niet te lezen (is de SQL uitgevoerd?): {fout}")
    st.stop()

if MAG_BEHEREN:
    zoek_tab, nieuw_tab = st.tabs(["Zoeken en verplaatsen", "Nieuwe houder"])
    with zoek_tab:
        _zoeken(alle)
    with nieuw_tab:
        _nieuw(alle)
else:
    _zoeken(alle)
