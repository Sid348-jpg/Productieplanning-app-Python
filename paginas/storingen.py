import html
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from components.afkeur_popup import _veilige_naam
from components.leegmaken import leegmaak_blok
from components.venster import STILSTAND_MELDEN, open_venster, sluit_venster, venster_van_pagina
from components.order_actie import MACHINE_CODES as PLANNING_CODES, MACHINE_INFO as PLANNING_INFO, MACHINE_KEUZES, machine_label
from data.bewerkingsplaatsen import GROEP_NAMEN, volgorde_van
from data.machines import machines_van
from components import robot_tekening
from components.storing_aantallen import vraag_aantallen
from utils.stelling_indeling import ROBOT_INFO, ROBOTS
from utils.alle_regels import alle_regels
from utils.hervatten import (
    HERVAT_KEUZES,
    NIET,
    VERPLAATST,
    ZELFDE,
    hervat_starttijd,
    run_machine,
    te_hervatten,
)
from utils.orders_stoppen import _stop_lopende_orders
from utils.status import _plaats_netjes, wis_status_cache
from utils import kaart_stijl as ks, leegmaken
from utils.menu import pagina_kop
from utils.pce import lokale_tijd
from utils.startscherm import soort_van

TZ = ZoneInfo("Europe/Amsterdam")
ROOD = "#D0323A"
MELDERS = ["Thijs de Jong", "Wouter van Meijgaarden", "Siddiq Klein"]
STATUSSEN = ["Open", "In behandeling", "Opgelost"]

# In de database heet het soort "Storing", "Onderhoud" of "Melding";
# in de app tonen we het als ongeplande of geplande stilstand, of als melding.
# SOORTEN = de soorten waarbij de machine stilstaat (orders stoppen, capaciteit).
# Een melding: er is iets met de machine, maar hij draait door (telt nergens mee).
SOORTEN = ["Storing", "Onderhoud"]
MELDING = "Melding"
KEUZE_SOORTEN = SOORTEN + [MELDING]
SOORT_LABEL = {
    "Storing": "Ongeplande stilstand",
    "Onderhoud": "Geplande stilstand",
    MELDING: "Melding (draait door)",
}
SOORT_BADGE = {
    "Storing": ":red-badge[Ongepland]",
    "Onderhoud": ":blue-badge[Gepland]",
    MELDING: ":orange-badge[Melding]",
}
STATUS_BADGE = {
    "Open": ":orange-badge[Open]",
    "In behandeling": ":violet-badge[In behandeling]",
    "Opgelost": ":green-badge[Opgelost]",
}

# Oorzaken per soort (hier kun je de lijsten aanpassen)
OORZAKEN = {
    "Storing": [
        "Machinestoring",
        "Crash",
        "Elektrische storing",
        "Hydrauliek / pneumatiek",
        "Besturing / software",
        "Koelvloeistof / spaanafvoer",
        "Overig",
    ],
    "Onderhoud": [
        "Preventief onderhoud",
        "Geplande reparatie",
        "Revisie / ombouw",
        "Schoonmaak",
        "Overig",
    ],
}

PERIODES = ["Dit jaar", "Deze maand", "Deze week", "Alles"]
KAARTEN_PER_RIJ = 3
ONDERHOUD_BLAUW = "#185fa5"
AFBEELDING_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")

# Opmaak van de kaartjes (nieuwe stijl: wit, ronde hoeken, rand in de kleur van de soort)
# en het stilstand-vak
st.markdown(
    f"""
    <style>
    [class*="st-key-kaart_"] {{
        background: #ffffff;
        border: 2px solid {ks.RAND} !important;
        border-radius: 16px !important;
        padding: 14px 16px;
    }}
    [class*="st-key-kaart_Storing_"] {{ border-color: {ks.ROOD} !important; }}
    [class*="st-key-kaart_Onderhoud_"] {{ border-color: {ONDERHOUD_BLAUW} !important; }}
    [class*="st-key-kaart_Melding_"] {{ border-color: {ks.ORANJE} !important; }}
    [class*="st-key-kaart_Opgelost_"] {{ border-color: {ks.RAND} !important; }}
    .stilstand-vak {{
        background: #f4f5f7;
        border-radius: 10px;
        padding: 8px 12px;
        display: flex;
        justify-content: space-between;
        align-items: baseline;
    }}
    .stilstand-vak span {{
        color: #666666;
        font-size: 12px;
    }}
    .stilstand-vak b {{
        font-size: 20px;
        font-weight: 600;
        color: #222222;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Hulpfuncties ----------

def _nu():
    return datetime.now(TZ)


def _afgerond(moment):
    """Afronden naar beneden op 5 minuten."""
    return moment.replace(minute=moment.minute - moment.minute % 5, second=0, microsecond=0)


def _naar_tijd(tekst):
    if not tekst:
        return None
    return pd.to_datetime(tekst, utc=True).tz_convert(TZ)


def _tekst(moment):
    return moment.strftime("%d-%m-%Y %H:%M") if moment is not None else "nog open"


def _dagen_tekst(dagen):
    tekst = f"{dagen:.1f}".replace(".", ",")
    return f"{tekst} dag" if tekst == "1,0" else f"{tekst} dagen"


def _dagen(start, eind):
    """Duur van een melding in dagen (open melding: tot nu)."""
    eind = eind if eind is not None else _nu()
    return max(0.0, (eind - start).total_seconds() / 86400)


def _dagen_in_periode(melding, van):
    """Stilstand in dagen binnen de gekozen periode, tot uiterlijk nu."""
    nu = _nu()
    start = _naar_tijd(melding["start_tijd"])
    eind = _naar_tijd(melding.get("eind_tijd"))
    eind = nu if eind is None else min(eind, nu)
    if van is not None:
        start = max(start, van)
    return max(0.0, (eind - start).total_seconds() / 86400)


def _periode_start(periode):
    nu = _nu()
    begin_dag = nu.replace(hour=0, minute=0, second=0, microsecond=0)
    if periode == "Deze week":
        return begin_dag - timedelta(days=nu.weekday())
    if periode == "Deze maand":
        return begin_dag.replace(day=1)
    if periode == "Dit jaar":
        return begin_dag.replace(month=1, day=1)
    return None


# Robots (KUKA, UR10) staan alleen hier, voor storing en onderhoud; niet in de planning (zie ROBOT_INFO)
MACHINE_CODES = PLANNING_CODES + list(ROBOT_INFO)
MACHINE_INFO = {**PLANNING_INFO, **ROBOT_INFO}


ROBOT_SOORT = {code: soort for code, soort, _bouw in ROBOTS.values()}


def _plaatje(plaats, lamp):
    """Tekening bij een melding: een robot (KUKA/UR10) of de machine van de bewerkingsplaats."""
    if plaats in ROBOT_SOORT:
        return robot_tekening.plaatje_img(ROBOT_SOORT[plaats], lamp)
    return ks.machine_plaatje(soort_van(plaats), lamp)


def _groep_van(plaats):
    return MACHINE_INFO.get(plaats, {}).get("groep")


def _groep_label(groep):
    return GROEP_NAMEN.get(groep, groep) if groep else "Zonder groep"


def _plaats_label(plaats):
    info = MACHINE_INFO.get(plaats, {})
    return f"{plaats} - {info.get('omschrijving', '')}"


def _machine_tekst(melding):
    plaats = melding.get("bewerkingsplaats", "")
    machine = melding.get("machine") or plaats
    if machine and machine != plaats:
        return f"{_plaats_label(plaats)} · {machine}"
    return _plaats_label(plaats)


def _mag_melden(supabase):
    """Alleen de e-mailadressen in STORING_MELDERS (secrets.toml) mogen melden.
    Staat die lijst er (nog) niet in, dan ziet iedereen de knoppen;
    Supabase laat dan alsnog alleen de juiste mensen opslaan."""
    if "storing_mag_melden" in st.session_state:
        return st.session_state.storing_mag_melden
    melders = [str(e).lower() for e in st.secrets.get("STORING_MELDERS", [])]
    if not melders:
        mag = True
    else:
        email = str(st.session_state.get("gebruiker") or "").lower()
        mag = email in melders
    st.session_state.storing_mag_melden = mag
    return mag


def _laad(supabase):
    return alle_regels(lambda: supabase.table("storingen").select("*").order("start_tijd", desc=True))


# ---------- Lopende orders automatisch stoppen: utils/orders_stoppen.py ----------

def _stop_bij_storing(supabase, soort, status, plaats, machine, start, eind, storing_id=None, aantallen=None):
    """Na melden/bijwerken: bij open storing of onderhoud dat al begonnen is
    de lopende orders stoppen. Geeft een extra zin voor de melding terug (of lege tekst)."""
    if soort not in SOORTEN or status == "Opgelost":
        return ""
    try:
        gestopt, fouten = _stop_lopende_orders(
            supabase, plaats, machine, start, eind, storing_id, aantallen
        )
    except Exception as fout:
        st.session_state.waarschuwing_storingen = (
            f"Lopende orders konden niet automatisch gestopt worden: {fout}"
        )
        return ""
    if fouten:
        st.session_state.waarschuwing_storingen = (
            "Niet alle lopende orders konden gestopt worden: " + "; ".join(fouten)
        )
    if not gestopt:
        return ""
    if len(gestopt) == 1:
        return f" Order {gestopt[0]} is automatisch gestopt."
    return f" Orders {', '.join(gestopt)} zijn automatisch gestopt."


# ---------- Tegels (zelfde stijl als de PCE-pagina) ----------

def tegel(titel, waarde, onder="", kleur=ks.INKT):
    """Teller in de nieuwe stijl (wit, rand in de kleur van het getal)."""
    return (
        f"<div class='ks-teller' style='border-color:{kleur}'>"
        f"<div class='ks-sub'>{html.escape(titel)}</div>"
        f"<div class='ks-groot' style='color:{kleur}'>{html.escape(waarde)}</div>"
        f"<div class='ks-sub'>{html.escape(onder)}</div></div>"
    )


# ---------- Foto's en bestanden ----------

@st.cache_data(ttl=3000, show_spinner=False)
def _bestand_url(_supabase, pad):
    antwoord = _supabase.storage.from_("storingsfotos").create_signed_url(pad, 3600)
    if isinstance(antwoord, dict):
        return antwoord.get("signedURL") or antwoord.get("signedUrl")
    return None


def _is_afbeelding(bijlage):
    naam = str(bijlage.get("naam", "")).lower()
    return naam.endswith(AFBEELDING_EXT)


def _toon_bijlagen(supabase, bijlagen, breedte=100):
    """Foto's als plaatje, andere bestanden (bijv. monteursrapport) als link."""
    fotos = []
    bestanden = []
    for bijlage in bijlagen or []:
        try:
            url = _bestand_url(supabase, bijlage["pad"])
        except Exception:
            url = None
        if not url:
            continue
        naam = str(bijlage.get("naam", "bestand")).replace("[", "(").replace("]", ")")
        if _is_afbeelding(bijlage):
            fotos.append(url)
        else:
            bestanden.append((naam, url))
    if fotos:
        st.image(fotos, width=breedte)
    for naam, url in bestanden:
        st.markdown(f"📄 [{naam}]({url})")


def _upload_bijlagen(supabase, plaats, bestanden):
    geupload = []
    for i, bestand in enumerate(bestanden or []):
        pad = f"{_veilige_naam(plaats)}/{int(time.time() * 1000)}_{i}_{_veilige_naam(bestand.name)}"
        soort = bestand.type or "application/octet-stream"
        try:
            supabase.storage.from_("storingsfotos").upload(
                pad,
                bestand.getvalue(),
                {"content-type": soort},
            )
        except Exception as fout:
            raise Exception(f"Uploaden van {bestand.name} mislukt: {fout}")
        geupload.append({"naam": bestand.name, "pad": pad, "type": soort})
    return geupload


# ---------- Kleine onderdelen ----------

def _wis_sleutels():
    for sleutel in list(st.session_state.keys()):
        if str(sleutel).startswith(("sm_", "sb_", "hv_")):
            del st.session_state[sleutel]


def _datum_tijd(label, standaard, sleutel):
    """Datum + tijd (stappen van 5 minuten) naast elkaar."""
    st.markdown(f"**{label}**")
    datum_kolom, tijd_kolom = st.columns(2)
    datum = datum_kolom.date_input(
        "Datum", value=standaard.date(), format="DD-MM-YYYY", key=f"{sleutel}_datum"
    )
    tijd = tijd_kolom.time_input(
        "Tijd", value=standaard.time(), step=300, key=f"{sleutel}_tijd"
    )
    return datetime.combine(datum, tijd, tzinfo=TZ)


def _oorzaak_kiezen(soort, sleutel, oud=None):
    """Oorzaak: bij stilstand uit de lijst, bij een melding zelf typen."""
    if soort == MELDING:
        return st.text_input(
            "Oorzaak",
            value=oud or "",
            placeholder="Bijv. vreemd geluid, lekkage, foutmelding",
            key=f"{sleutel}_{soort}",
        ).strip()
    lijst = OORZAKEN[soort]
    return st.selectbox(
        "Oorzaak",
        lijst,
        index=lijst.index(oud) if oud in lijst else None,
        placeholder="Kies een oorzaak",
        key=f"{sleutel}_{soort}",
    )


def _ruimte(hoogte="1rem"):
    st.markdown(f"<div style='height:{hoogte}'></div>", unsafe_allow_html=True)


# ---------- Venster: nieuwe melding ----------

# Vensters blijven open, ook als de pagina opnieuw laadt (bijv. na het kiezen van
# een foto op de telefoon); zie components/venster.py
MELDING_BIJWERKEN = "melding_bijwerken"
HERVATTEN = "hervatten"


# Met foto's/bestanden: alleen sluiten met Annuleren of Melden (niet per ongeluk)
@st.dialog("Stilstand of melding", width="medium", dismissible=False)
def _nieuwe_melding(supabase):
    plaats = st.selectbox(
        "Bewerkingsplaats",
        MACHINE_CODES,
        index=None,
        format_func=_plaats_label,
        placeholder="Kies een bewerkingsplaats",
        key="sm_plaats",
    )

    machine = None
    if plaats:
        machines = machines_van(plaats)
        if len(machines) > 1:
            machine = st.selectbox(
                "Machine",
                machines + ["Beide"],
                index=None,
                placeholder="Welke machine?",
                key="sm_machine",
            )
        else:
            machine = plaats

    soort = st.radio(
        "Soort",
        KEUZE_SOORTEN,
        format_func=lambda s: SOORT_LABEL[s],
        horizontal=True,
        key="sm_soort",
    )
    is_melding = soort == MELDING
    if is_melding:
        st.caption("Er is iets met de machine, maar hij draait door. Lopende orders blijven lopen.")
    oorzaak = _oorzaak_kiezen(soort, "sm_oorzaak")
    omschrijving = st.text_area(
        "Omschrijving", placeholder="Wat is er aan de hand?", key="sm_omschrijving"
    )

    start = _datum_tijd(
        "Start (gezien vanaf)" if is_melding else "Start (machine staat stil vanaf)",
        _afgerond(_nu()),
        "sm_start",
    )

    # De status staat lager in het venster; eigen key bij Opgelost, zie _bijwerken
    eind = None
    opgelost = st.session_state.get("sm_status") == "Opgelost"
    eind_bekend = st.checkbox(
        "Al opgelost (eindtijd invullen)" if is_melding else "Eindtijd al bekend (bijv. gepland onderhoud)",
        value=opgelost,
        key="sm_eind_bekend_opgelost" if opgelost else "sm_eind_bekend",
    )
    if eind_bekend:
        eind = _datum_tijd(
            "Eind (opgelost vanaf)" if is_melding else "Eind (machine draait weer vanaf)",
            _afgerond(_nu()),
            "sm_eind",
        )

    gemeld_door = st.selectbox(
        "Gemeld door", MELDERS, index=None, placeholder="Kies een naam", key="sm_door"
    )
    status = st.selectbox("Status", STATUSSEN, index=0, key="sm_status")

    # De machine gaat stil: aantal gemaakt invullen van de orders die gestopt worden
    aantallen, fout_aantallen = {}, None
    if machine and soort in SOORTEN and status != "Opgelost":
        aantallen, fout_aantallen = vraag_aantallen(supabase, plaats, machine, start, eind, "sm")

    bestanden = st.file_uploader(
        "Foto's en bestanden (bijv. monteursrapport)",
        accept_multiple_files=True,
        key="sm_bestanden",
    )

    annuleer_kolom, opslaan_kolom = st.columns(2)
    if annuleer_kolom.button("Annuleren", width="stretch"):
        sluit_venster()
        st.rerun()
    if not opslaan_kolom.button("Melden", type="primary", width="stretch"):
        return

    fout = None
    if not plaats:
        fout = "Kies een bewerkingsplaats."
    elif not machine:
        fout = "Kies welke machine."
    elif not oorzaak:
        fout = "Typ de oorzaak." if is_melding else "Kies een oorzaak."
    elif not omschrijving.strip():
        fout = "Vul een omschrijving in."
    elif not gemeld_door:
        fout = "Kies wie de melding doet."
    elif eind is not None and eind <= start:
        fout = "De eindtijd moet na de starttijd liggen."
    elif status == "Opgelost" and eind is None:
        fout = "Vul bij Opgelost ook de eindtijd in."
    fout = fout or fout_aantallen
    if fout:
        st.error(fout)
        return

    gelukt = False
    with st.spinner("Bezig met opslaan..."):
        try:
            geupload = _upload_bijlagen(supabase, plaats, bestanden)
            antwoord = supabase.table("storingen").insert(
                {
                    "bewerkingsplaats": plaats,
                    "machine": machine,
                    "soort": soort,
                    "oorzaak": oorzaak,
                    "omschrijving": omschrijving.strip(),
                    "start_tijd": start.isoformat(),
                    "eind_tijd": eind.isoformat() if eind else None,
                    "gemeld_door": gemeld_door,
                    "status": status,
                    "fotos": geupload,
                }
            ).execute()
            storing_id = (antwoord.data or [{}])[0].get("id")
            gelukt = True
        except Exception as opslaan_fout:
            st.error(f"Opslaan mislukt: {opslaan_fout}")

    if gelukt:
        extra = _stop_bij_storing(
            supabase, soort, status, plaats, machine, start, eind, storing_id, aantallen
        )
        wis_status_cache()
        st.session_state.melding_storingen = (
            f"{SOORT_LABEL[soort]} op {machine} is gemeld.{extra}"
        )
        sluit_venster()
        st.rerun()


# ---------- Venster: melding bijwerken ----------

@st.dialog("Melding bijwerken", width="medium", dismissible=False)
def _bijwerken(supabase, melding):
    start = _naar_tijd(melding["start_tijd"])
    eind_oud = _naar_tijd(melding.get("eind_tijd"))

    st.caption(_machine_tekst(melding))
    huidige_soort = melding.get("soort", "Storing")
    st.markdown(f"### {'Gemeld' if huidige_soort == MELDING else 'Stil'} sinds {_tekst(start)}")

    soort = st.radio(
        "Soort",
        KEUZE_SOORTEN,
        index=KEUZE_SOORTEN.index(huidige_soort) if huidige_soort in KEUZE_SOORTEN else 0,
        format_func=lambda s: SOORT_LABEL[s],
        horizontal=True,
        key="sb_soort",
    )
    is_melding = soort == MELDING
    oorzaak = _oorzaak_kiezen(soort, "sb_oorzaak", melding.get("oorzaak"))
    omschrijving = st.text_area(
        "Omschrijving", value=melding.get("omschrijving") or "", key="sb_omschrijving"
    )
    huidige = melding.get("status", "Open")
    status = st.selectbox(
        "Status",
        STATUSSEN,
        index=STATUSSEN.index(huidige) if huidige in STATUSSEN else 0,
        key="sb_status",
    )

    # Eigen key bij Opgelost: Streamlit negeert een nieuwe value als de key al bestaat,
    # dan ging het vinkje niet vanzelf aan
    eind = None
    opgelost = status == "Opgelost"
    heeft_eind = st.checkbox(
        "Opgelost (eindtijd invullen)" if is_melding else "Machine draait weer (eindtijd invullen)",
        value=eind_oud is not None or opgelost,
        key="sb_heeft_eind_opgelost" if opgelost else "sb_heeft_eind",
    )
    if heeft_eind:
        standaard = eind_oud.to_pydatetime() if eind_oud is not None else _afgerond(_nu())
        eind = _datum_tijd(
            "Eind (opgelost vanaf)" if is_melding else "Eind (machine draait weer vanaf)",
            standaard,
            "sb_eind",
        )

    _toon_bijlagen(supabase, melding.get("fotos"), breedte=120)
    nieuwe_bestanden = st.file_uploader(
        "Foto's en bestanden toevoegen (bijv. monteursrapport)",
        accept_multiple_files=True,
        key="sb_bestanden",
    )

    verwijderen = st.checkbox("Deze melding verwijderen", key="sb_verwijderen")

    # Staat de machine (nog) stil en loopt er een order: aantal gemaakt invullen
    aantallen, fout_aantallen = {}, None
    if not verwijderen and soort in SOORTEN and status != "Opgelost":
        aantallen, fout_aantallen = vraag_aantallen(
            supabase, melding["bewerkingsplaats"], melding.get("machine"), start, eind, "sb"
        )

    annuleer_kolom, opslaan_kolom = st.columns(2)
    if annuleer_kolom.button("Annuleren", width="stretch"):
        sluit_venster()
        st.rerun()
    knop = "Verwijderen" if verwijderen else "Opslaan"
    if not opslaan_kolom.button(knop, type="primary", width="stretch"):
        return

    gelukt = False
    if verwijderen:
        with st.spinner("Bezig met verwijderen..."):
            try:
                paden = [f["pad"] for f in melding.get("fotos") or []]
                if paden:
                    try:
                        supabase.storage.from_("storingsfotos").remove(paden)
                    except Exception:
                        pass
                supabase.table("storingen").delete().eq("id", melding["id"]).execute()
                gelukt = True
            except Exception as fout:
                st.error(f"Verwijderen mislukt: {fout}")
        if gelukt:
            wis_status_cache()
            st.session_state.melding_storingen = "Melding is verwijderd."
            _vraag_hervatten(supabase, melding, eind_oud, "verwijderd")
            sluit_venster()
            st.rerun()
        return

    fout = None
    if not oorzaak:
        fout = "Typ de oorzaak." if is_melding else "Kies een oorzaak."
    elif not omschrijving.strip():
        fout = "Vul een omschrijving in."
    elif status == "Opgelost" and eind is None:
        fout = "Vul bij Opgelost de eindtijd in."
    elif eind is not None and eind <= start:
        fout = "De eindtijd moet na de starttijd liggen."
    fout = fout or fout_aantallen
    if fout:
        st.error(fout)
        return

    with st.spinner("Bezig met opslaan..."):
        try:
            geupload = _upload_bijlagen(supabase, melding["bewerkingsplaats"], nieuwe_bestanden)
            supabase.table("storingen").update(
                {
                    "soort": soort,
                    "oorzaak": oorzaak,
                    "omschrijving": omschrijving.strip(),
                    "status": status,
                    "eind_tijd": eind.isoformat() if eind else None,
                    "fotos": (melding.get("fotos") or []) + geupload,
                }
            ).eq("id", melding["id"]).execute()
            gelukt = True
        except Exception as opslaan_fout:
            st.error(f"Opslaan mislukt: {opslaan_fout}")

    if gelukt:
        extra = _stop_bij_storing(
            supabase,
            soort,
            status,
            melding["bewerkingsplaats"],
            melding.get("machine"),
            start,
            eind,
            melding["id"],
            aantallen,
        )
        wis_status_cache()
        st.session_state.melding_storingen = f"Melding is bijgewerkt.{extra}"
        if status == "Opgelost" and huidige != "Opgelost":
            _vraag_hervatten(supabase, melding, eind, "opgelost")
        sluit_venster()
        st.rerun()


# ---------- Hervatten na storing of onderhoud ----------

def _te_hervatten_runs(supabase, storing_id):
    """De runs die door deze storing gestopt zijn en nog hervat kunnen worden."""
    gestopt = (
        supabase.table("order_starts")
        .select("*")
        .eq("gestopt_door_storing", str(storing_id))
        .execute()
        .data
        or []
    )
    if not gestopt:
        return []
    orders = sorted({str(r.get("productieordernr") or "").strip() for r in gestopt} - {""})
    alle = (
        supabase.table("order_starts")
        .select("id, productieordernr, bewerkingsplaats, gestart_op, gestopt_op")
        .in_("productieordernr", orders)
        .execute()
        .data
        or []
    )
    gereed = (
        supabase.table("afkeur_registraties")
        .select("productieordernr, bewerkingsplaats")
        .eq("gereed", True)
        .in_("productieordernr", orders)
        .execute()
        .data
        or []
    )
    return te_hervatten(gestopt, alle, gereed)


def _vraag_hervatten(supabase, melding, eind, reden):
    """Na Opgelost of Verwijderen: onthouden dat de hervat-vraag moet openen."""
    try:
        runs = _te_hervatten_runs(supabase, melding["id"])
    except Exception as fout:
        if "gestopt_door_storing" in str(fout):
            return  # kolom bestaat nog niet: niets te vragen
        st.session_state.waarschuwing_storingen = (
            f"Kon niet nagaan welke orders hervat moeten worden: {fout}"
        )
        return
    if not runs:
        return
    for sleutel in [k for k in st.session_state.keys() if str(k).startswith("hv_")]:
        del st.session_state[sleutel]
    st.session_state.hervat_vraag = {
        "soort": melding.get("soort", "Storing"),
        "machine_tekst": _machine_tekst(melding),
        "reden": reden,
        "eind": eind.isoformat() if eind is not None else None,
        "runs": runs,
    }


def _machinegroep_van(plaats, standaard=""):
    groep = MACHINE_INFO.get(plaats, {}).get("groep")
    return GROEP_NAMEN.get(groep, standaard) if groep else standaard


def _start_run(supabase, run, plaats, machine, starttijd):
    """Nieuwe run in order_starts. Geeft een foutmelding terug, of None als het gelukt is."""
    try:
        supabase.table("order_starts").insert(
            {
                "productieordernr": str(run.get("productieordernr") or "").strip(),
                "artikelnummer": str(run.get("artikelnummer") or ""),
                "bewerkingsplaats": plaats,
                "machine": machine,
                "machinegroep": _machinegroep_van(machine, run.get("machinegroep") or ""),
                "operator": str(run.get("operator") or "").strip(),
                "gestart_op": starttijd.astimezone(timezone.utc).isoformat(),
            }
        ).execute()
    except Exception as fout:
        if getattr(fout, "code", None) == "23505":
            return f"op {machine} loopt al een order; stop die eerst"
        return f"starten mislukt: {fout}"
    return None


def _hervat_label(keuze, run):
    if keuze == ZELFDE:
        return f"Hervatten op {run_machine(run)}"
    if keuze == VERPLAATST:
        return "Al verplaatst naar een andere machine"
    return "Niet hervatten (blijft Gestopt)"


@st.dialog("Gestopte orders hervatten?", width="medium", on_dismiss=sluit_venster)
def _hervat_venster(supabase, vraag):
    st.caption(
        f"{SOORT_LABEL.get(vraag['soort'], vraag['soort'])} op {vraag['machine_tekst']} "
        f"is {vraag['reden']}."
    )
    st.write(
        "Deze orders zijn door de stilstand automatisch gestopt. "
        "Wat wil je met elke order doen?"
    )

    keuzes = {}
    for run in vraag["runs"]:
        run_id = run["id"]
        with st.container(border=True):
            st.markdown(
                f"**Order {str(run.get('productieordernr') or '').strip()}** · "
                f"artikel {run.get('artikelnummer') or ''}"
            )
            st.caption(
                f"{run_machine(run)} · {run.get('operator') or ''} · "
                f"gestopt op {_tekst(_naar_tijd(run.get('gestopt_op')))}"
            )
            keuze = st.radio(
                "Wat wil je doen?",
                HERVAT_KEUZES,
                format_func=lambda k, r=run: _hervat_label(k, r),
                key=f"hv_keuze_{run_id}",
                label_visibility="collapsed",
            )
            naar = None
            if keuze == VERPLAATST:
                eigen = run_machine(run)
                naar = st.selectbox(
                    "Naar welke machine?",
                    [c for c in MACHINE_KEUZES if c != eigen],
                    index=None,
                    format_func=machine_label,
                    placeholder="Kies de machine waar de order nu draait",
                    key=f"hv_naar_{run_id}",
                )
            keuzes[run_id] = (keuze, naar)

    starttijd = None
    if any(keuze != NIET for keuze, _ in keuzes.values()):
        eind = _naar_tijd(vraag.get("eind"))
        standaard = hervat_starttijd(
            eind.to_pydatetime() if eind is not None else None, _afgerond(_nu())
        )
        starttijd = _datum_tijd("Starttijd hervatten", standaard, "hv_start")

    later_kolom, opslaan_kolom = st.columns(2)
    if later_kolom.button("Niets doen", width="stretch"):
        sluit_venster()
        st.rerun()
    if not opslaan_kolom.button("Opslaan", type="primary", width="stretch", key="hv_opslaan"):
        return

    for run in vraag["runs"]:
        keuze, naar = keuzes[run["id"]]
        if keuze == VERPLAATST and not naar:
            st.error(f"Kies bij order {run.get('productieordernr')} naar welke machine hij gaat.")
            return
    if starttijd is not None and starttijd > _nu() + timedelta(minutes=1):
        st.error("De starttijd mag niet in de toekomst liggen.")
        return

    gelukt = []
    fouten = []
    with st.spinner("Bezig met hervatten..."):
        for run in vraag["runs"]:
            keuze, naar = keuzes[run["id"]]
            order = str(run.get("productieordernr") or "").strip()
            if keuze == NIET:
                continue
            if keuze == ZELFDE:
                machine = run_machine(run)
                fout = _start_run(
                    supabase, run, str(run.get("bewerkingsplaats") or "").strip(), machine, starttijd
                )
                if fout:
                    fouten.append(f"Order {order}: {fout}")
                else:
                    gelukt.append(f"{order} hervat op {machine}")
                continue

            # Verplaatst: eerst starten op de nieuwe machine (lukt dat niet, dan ook niet verplaatsen)
            # Bij DR0042/DR0043 is 'naar' een losse machine (bijv. Sprint 65-3)
            naar_plaats = MACHINE_INFO[naar]["plaats"]
            fout = _start_run(supabase, run, naar_plaats, naar, starttijd)
            if fout:
                fouten.append(f"Order {order}: {fout}")
                continue
            try:
                supabase.table("order_verplaatsingen").insert(
                    {
                        "productieordernr": order,
                        "van_plaats": _plaats_netjes(run.get("bewerkingsplaats")),
                        "naar_plaats": naar_plaats,
                        "storing_id": run.get("gestopt_door_storing"),
                    }
                ).execute()
                gelukt.append(f"{order} verplaatst naar en gestart op {naar}")
            except Exception as fout_verplaatsen:
                fouten.append(
                    f"Order {order} is gestart op {naar}, maar kon in de planning niet "
                    f"verplaatst worden: {fout_verplaatsen}"
                )

    wis_status_cache()
    if gelukt:
        st.session_state.melding_storingen = "Order " + "; order ".join(gelukt) + "."
    if fouten:
        st.session_state.waarschuwing_storingen = "Niet alles is gelukt: " + "; ".join(fouten)
    sluit_venster()
    st.rerun()


# ---------- Kaartjes ----------

def _monteur_geregeld(supabase, melding):
    """Vinkje 'Monteursinzet geregeld': status van Open naar In behandeling."""
    try:
        supabase.table("storingen").update({"status": "In behandeling"}).eq(
            "id", melding["id"]
        ).execute()
    except Exception as fout:
        st.session_state.waarschuwing_storingen = f"Status wijzigen mislukt: {fout}"
    else:
        wis_status_cache()
        st.session_state.melding_storingen = (
            f"Monteursinzet geregeld: {_machine_tekst(melding)} staat nu op In behandeling."
        )
    st.session_state.pop(f"monteur_{melding['id']}", None)
    st.rerun()


def _kaart(supabase, melding, mag_melden):
    start = _naar_tijd(melding["start_tijd"])
    eind = _naar_tijd(melding.get("eind_tijd"))
    opgelost = melding.get("status") == "Opgelost"
    soort = "Opgelost" if opgelost else melding.get("soort")
    with st.container(key=f"kaart_{soort}_{melding['id']}"):
        # Machinetekening met de lamp: rood = storing, blauw = onderhoud,
        # oranje = melding (draait door), grijs = opgelost
        lamp = ks.GRIJS if opgelost else {
            "Onderhoud": ONDERHOUD_BLAUW, MELDING: ks.ORANJE
        }.get(melding.get("soort"), ks.ROOD)
        st.html(ks.kaartkop(
            _machine_tekst(melding),
            f"<i>{html.escape(melding['oorzaak'])}</i>" if melding.get("oorzaak") else "",
            _plaatje(melding.get("bewerkingsplaats") or "", lamp),
            klein=True,
        ))
        st.markdown(
            f"{SOORT_BADGE.get(melding['soort'], melding['soort'])} "
            f"{STATUS_BADGE.get(melding['status'], melding['status'])}"
        )
        if melding.get("omschrijving"):
            st.write(melding["omschrijving"])
        st.markdown(
            f"<div class='stilstand-vak'><span>{'Duur' if melding.get('soort') == MELDING else 'Stilstand'}</span>"
            f"<b>{_dagen_tekst(_dagen(start, eind))}</b></div>",
            unsafe_allow_html=True,
        )
        st.caption(
            f"Van {_tekst(start)} · tot {_tekst(eind)}  \n"
            f"Gemeld door {melding.get('gemeld_door', '')}"
        )
        _toon_bijlagen(supabase, melding.get("fotos"))
        if mag_melden and melding.get("status") == "Open":
            # Snelknop: monteur geregeld -> status In behandeling (niet terug te zetten)
            if st.checkbox("Monteursinzet geregeld", key=f"monteur_{melding['id']}"):
                _monteur_geregeld(supabase, melding)
        if mag_melden:
            if st.button("Bijwerken", key=f"bijwerken_{melding['id']}", width="stretch"):
                if not venster:
                    _wis_sleutels()
                    open_venster(MELDING_BIJWERKEN, melding=melding)
                    _bijwerken(supabase, melding)


def _kaarten(supabase, lijst, mag_melden):
    """Kaartjes in rijen van 3 (op de telefoon onder elkaar, in de juiste volgorde)."""
    for begin in range(0, len(lijst), KAARTEN_PER_RIJ):
        kolommen = st.columns(KAARTEN_PER_RIJ)
        for kolom, melding in zip(kolommen, lijst[begin : begin + KAARTEN_PER_RIJ]):
            with kolom:
                _kaart(supabase, melding, mag_melden)


# ---------- Pagina ----------

ks.pagina_stijl()
supabase = st.session_state.supabase
mag_melden = _mag_melden(supabase)

pagina_kop("paginas/storingen.py")

# Plek voor de tegels, direct onder de rode streep (wordt verderop gevuld)
tegels = st.container()

if st.session_state.get("melding_storingen"):
    st.success(st.session_state.pop("melding_storingen"))
if st.session_state.get("waarschuwing_storingen"):
    st.warning(st.session_state.pop("waarschuwing_storingen"))

# Na Opgelost of Verwijderen: vragen of gestopte orders hervat moeten worden
if st.session_state.get("hervat_vraag"):
    open_venster(HERVATTEN, vraag=st.session_state.pop("hervat_vraag"))

# Open venster bij elke keer laden opnieuw tekenen (blijft zo open)
venster = venster_van_pagina({STILSTAND_MELDEN, MELDING_BIJWERKEN, HERVATTEN})
if venster:
    naam, gegevens = venster
    if naam == STILSTAND_MELDEN:
        _nieuwe_melding(supabase)
    elif naam == MELDING_BIJWERKEN:
        _bijwerken(supabase, gegevens["melding"])
    else:
        _hervat_venster(supabase, gegevens["vraag"])

try:
    meldingen = _laad(supabase)
except Exception as fout:
    st.error(f"Meldingen laden mislukt: {fout}")
    st.stop()

# ---------- Filters (zelfde volgorde als de PCE-pagina) ----------
groepen = sorted({_groep_van(p) for p in MACHINE_CODES if _groep_van(p)})
periode_kolom, groep_kolom, plaats_kolom = st.container(key="ks_kaart_st_filters").columns(3)
periode = periode_kolom.selectbox("Periode", PERIODES, key="filter_periode")
gekozen_groep = groep_kolom.selectbox(
    "Machinegroep",
    ["Alle"] + groepen,
    format_func=lambda g: "Alle groepen" if g == "Alle" else _groep_label(g),
    key="filter_groep",
)
plaatsen = sorted(
    [p for p in MACHINE_CODES if gekozen_groep == "Alle" or _groep_van(p) == gekozen_groep],
    key=volgorde_van,
)
gekozen_plaats = plaats_kolom.selectbox(
    "Bewerkingsplaats",
    ["Alle"] + plaatsen,
    format_func=lambda p: "Alle machines" if p == "Alle" else _plaats_label(p),
    key="filter_plaats",
)
van = _periode_start(periode)


def _past_in_filter(melding):
    plaats = melding.get("bewerkingsplaats")
    if gekozen_plaats != "Alle":
        return plaats == gekozen_plaats
    if gekozen_groep != "Alle":
        return _groep_van(plaats) == gekozen_groep
    return True


gefilterd = [m for m in meldingen if _past_in_filter(m)]

# ---------- Tegels bovenaan ----------
ongepland = sum(_dagen_in_periode(m, van) for m in gefilterd if m.get("soort") == "Storing")
gepland = sum(_dagen_in_periode(m, van) for m in gefilterd if m.get("soort") == "Onderhoud")
open_meldingen = [m for m in gefilterd if m.get("status") != "Opgelost"]

with tegels:
    st.html(
        "<div class='ks-tegels drie'>"
        + tegel("Ongeplande stilstand", _dagen_tekst(ongepland), periode.lower(), ks.ROOD)
        + tegel("Geplande stilstand", _dagen_tekst(gepland), periode.lower(), ONDERHOUD_BLAUW)
        + tegel("Open meldingen", str(len(open_meldingen)), "stilstand en meldingen")
        + "</div>"
    )

# ---------- Knop melden ----------
_ruimte("0.75rem")
if mag_melden:
    if st.button("+ Stilstand of melding", type="primary") and not venster:
        _wis_sleutels()
        open_venster(STILSTAND_MELDEN)
        _nieuwe_melding(supabase)
    _ruimte("0.5rem")

# ---------- Open meldingen ----------
st.subheader(f"Open meldingen ({len(open_meldingen)})")
if open_meldingen:
    _kaarten(supabase, open_meldingen, mag_melden)
else:
    st.info("Er staan geen machines stil en er zijn geen open meldingen.")

# ---------- Afgesloten meldingen ----------
afgesloten = [
    m
    for m in gefilterd
    if m.get("status") == "Opgelost"
    and (van is None or (_naar_tijd(m.get("eind_tijd")) or _nu()) >= van)
]
st.subheader(f"Afgesloten meldingen ({len(afgesloten)})")
if afgesloten:
    _kaarten(supabase, afgesloten, mag_melden)
else:
    st.caption("Geen afgesloten meldingen in deze periode.")

# ---------- Leegmaken (alleen de beheerder) ----------


def _gekoppelde_storingen():
    """Meldingen die bij een wekelijkse controle horen: nodig voor de kleur van de machine."""
    rijen = alle_regels(lambda: supabase.table("onderhoud_controles").select("storing_id"))
    return [r["storing_id"] for r in rijen if r.get("storing_id")]


leegmaak_blok(
    "storingen",
    "Verwijdert afgesloten meldingen (alle machines) met hun foto's. Ze tellen daarna niet meer mee "
    "in de stilstand en de stilstandkosten. Open meldingen, en meldingen die bij een ingevulde "
    "wekelijkse controle horen, blijven staan.",
    lambda tot: leegmaken.kies_storingen(meldingen, tot, lokale_tijd, _gekoppelde_storingen()),
    lambda keuze: (len(keuze), f"**{len(keuze)} afgesloten melding(en)** worden verwijderd."),
    lambda keuze: leegmaken.verwijder_storingen(supabase, keuze),
    wis_status_cache,
)
