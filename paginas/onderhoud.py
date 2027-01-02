import html
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from components.afkeur_popup import _veilige_naam
from components.leegmaken import leegmaak_blok
from components.machine_tekening import tekening_img
from components.storing_aantallen import vraag_aantallen
from components.venster import AFVINKLIJST, open_venster, sluit_venster, venster_van_pagina
from data.machines import machine_sleutel
from data.onderhoud import (
    GROEN,
    GROEPEN,
    ONDERHOUD_MACHINES,
    ORANJE,
    HYDRAULIEK_MAX,
    KOELVLOEISTOF_MAX,
    PUNT_MET_NIVEAU,
    PUNT_MET_WAARDE,
    ROOD,
    STATUS_KLEUR,
    STATUS_LABEL,
    STATUSSEN,
    punten_van,
)
from utils import kaart_stijl as ks, leegmaken
from utils.alle_regels import alle_regels
from utils.menu import pagina_kop
from utils.pce import lokale_tijd
from utils.onderhoud import controleer_invulling, laatste_controle, machine_kleur, week_code
from utils.onderhoud_melding import dagelijkse_herinneringen, melding_bij_controle, melding_ingesteld
from utils.onderhoud_verwijderen import controle_tekst, verwijder_controle
from utils.orders_stoppen import _stop_lopende_orders
from utils.status import machines_stil_deze_week, wis_status_cache

TZ = ZoneInfo("Europe/Amsterdam")
BUCKET = "onderhoudsfotos"
VERANTWOORDELIJKEN = "onderhoud_verantwoordelijken"
GESCHIEDENIS = "onderhoud_geschiedenis"
VERWIJDEREN = "onderhoud_verwijderen"
MELDING_SLEUTELS = ["NTFY_SERVER", "NTFY_TOKEN", "NTFY_KANAAL_ONDERHOUD", "APP_URL"]
GRIJS = "#8a8d93"

# Machinekaartjes: tekening met signaallamp, rand en knop in de kleur van de status
# (groen / oranje / rood / grijs = nog geen controle)
st.markdown(
    "<style>"
    + "".join(
        f"[class*='st-key-mc_{naam}_'] {{border:2px solid {kleur} !important; border-radius:12px !important;"
        f"background:color-mix(in srgb, {kleur} 9%, #ffffff); gap:0.4rem}}"
        f"[class*='st-key-mk_{naam}_'] button {{background:{kleur}; border-color:{kleur}; color:#fff}}"
        f"[class*='st-key-mk_{naam}_'] button:hover {{filter:brightness(1.08); color:#fff; border-color:{kleur}}}"
        f"[class*='st-key-mk_{naam}_'] button p {{color:#fff}}"
        for naam, kleur in [*STATUS_KLEUR.items(), ("geen", GRIJS)]
    )
    + "</style>",
    unsafe_allow_html=True,
)


# ---------- Hulpfuncties ----------

def _nu():
    return datetime.now(TZ)


def _tijd(tekst):
    if not tekst:
        return ""
    return pd.to_datetime(tekst, utc=True).tz_convert(TZ).strftime("%d-%m-%Y %H:%M")


def _melding_instellingen():
    return {k: st.secrets.get(k) for k in MELDING_SLEUTELS}


def _laad(supabase):
    controles = alle_regels(
        lambda: supabase.table("onderhoud_controles").select("*").order("ingevuld_op", desc=True)
    )
    verantwoordelijken = {
        r["machine"]: r["verantwoordelijke"]
        for r in supabase.table("onderhoud_verantwoordelijken").select("*").execute().data or []
    }
    ids = sorted({str(c["storing_id"]) for c in controles if c.get("storing_id")})
    storingen = {}
    if ids:
        for s in supabase.table("storingen").select("id, status").in_("id", ids).execute().data or []:
            storingen[str(s["id"])] = s
    return controles, verantwoordelijken, storingen


@st.cache_data(ttl=3000, show_spinner=False)
def _foto_url(_supabase, pad):
    antwoord = _supabase.storage.from_(BUCKET).create_signed_url(pad, 3600)
    if isinstance(antwoord, dict):
        return antwoord.get("signedURL") or antwoord.get("signedUrl")
    return None


def _toon_fotos(supabase, fotos, breedte=110):
    urls = []
    for foto in fotos or []:
        try:
            url = _foto_url(supabase, foto["pad"])
        except Exception:
            url = None
        if url:
            urls.append(url)
    if urls:
        st.image(urls, width=breedte)


def _upload(supabase, machine, week, bestanden, punt):
    geupload = []
    for i, bestand in enumerate(bestanden or []):
        pad = f"{_veilige_naam(machine)}/{week}/{int(time.time() * 1000)}_{punt}_{i}_{_veilige_naam(bestand.name)}"
        soort = bestand.type or "application/octet-stream"
        try:
            supabase.storage.from_(BUCKET).upload(pad, bestand.getvalue(), {"content-type": soort})
        except Exception as fout:
            raise Exception(f"Uploaden van {bestand.name} mislukt: {fout}")
        geupload.append({"naam": bestand.name, "pad": pad, "type": soort, "punt": punt})
    return geupload


def _wis_sleutels():
    for sleutel in list(st.session_state.keys()):
        if str(sleutel).startswith("wo_"):
            del st.session_state[sleutel]


def _machine_info(machine):
    for groep, plaats, naam, soort in ONDERHOUD_MACHINES:
        if naam == machine:
            return groep, plaats, soort
    return None


# ---------- Venster: afvinklijst van één machine ----------

@st.dialog("Wekelijks onderhoud", width="medium", dismissible=False)
def _afvinklijst(supabase, machine, verantwoordelijke, vorige):
    groep, plaats, soort = _machine_info(machine)
    week = week_code(_nu().date())
    punten = punten_van(soort, machine)

    st.markdown(f"### {html.escape(machine)}")
    st.caption(f"{groep} · {plaats} · week {week[-2:]} · verantwoordelijke: {verantwoordelijke or 'nog niet ingevuld'}")
    if vorige:
        st.caption(
            f"Vorige controle: {_tijd(vorige.get('ingevuld_op'))} door {vorige.get('ingevuld_door')}, "
            f"status {vorige.get('status')}"
        )

    st.markdown("##### Controlepunten")
    afgevinkt = set()
    waarde = None
    niveau = None
    for sleutel, titel, uitleg in punten:
        if st.checkbox(f"**{titel}**  \n{uitleg}", key=f"wo_p_{sleutel}"):
            afgevinkt.add(sleutel)
        if sleutel == PUNT_MET_WAARDE:
            waarde = st.number_input(
                f"Concentratie koelvloeistof (%, 0 - {KOELVLOEISTOF_MAX})", min_value=0.0,
                max_value=float(KOELVLOEISTOF_MAX), step=0.1, value=None, placeholder="bijv. 6,5",
                key="wo_koel",
            )
        if sleutel == PUNT_MET_NIVEAU:
            niveau = st.number_input(
                f"Niveau hydrauliekolie (%, 0 - {HYDRAULIEK_MAX})", min_value=0,
                max_value=HYDRAULIEK_MAX, step=1, value=None, placeholder="bijv. 80",
                key="wo_hydr",
            )

    st.markdown("##### Eigen invulling")
    eigen_punt = st.text_area("Eigen opmerking of extra punt", key="wo_eigen")
    risico = st.text_area(
        "Wat kan in de toekomst problemen geven?",
        placeholder="Bijv. lager maakt geluid, slang begint te lekken",
        key="wo_risico",
    )
    extra_fotos = st.file_uploader(
        "Extra foto's", accept_multiple_files=True,
        type=["jpg", "jpeg", "png", "webp", "heic"], key="wo_foto_extra",
    )

    st.markdown("##### Status van de machine")
    status = st.radio("Status", STATUSSEN, index=None, format_func=lambda s: STATUS_LABEL[s],
                      key="wo_status", label_visibility="collapsed")
    toelichting = ""
    if status in (ORANJE, ROOD):
        toelichting = st.text_area("Wat is er aan de hand? (verplicht)", key="wo_toelichting")
        if status == ROOD:
            st.warning(
                "Rood maakt een storingsmelding aan, stopt de lopende orders op deze machine "
                "en stuurt elke dag een melding tot er een monteur is ingezet."
            )
        else:
            st.info("Oranje stuurt één keer een melding naar de onderhoudsgroep.")
    # Rood = storing: aantal gemaakt invullen van de orders die gestopt worden
    doel = machine if plaats in ("DR0042", "DR0043") else plaats
    aantallen, fout_aantallen = {}, None
    if status == ROOD:
        aantallen, fout_aantallen = vraag_aantallen(supabase, plaats, doel, _nu(), None, "wo")
    door = st.text_input("Ingevuld door", value=verantwoordelijke or "", key="wo_door")

    annuleer_kolom, opslaan_kolom = st.columns(2)
    if annuleer_kolom.button("Annuleren", width="stretch"):
        sluit_venster()
        st.rerun()
    if not opslaan_kolom.button("Opslaan", type="primary", width="stretch", key="wo_opslaan"):
        return

    fout = controleer_invulling(punten, afgevinkt, waarde, niveau, status, toelichting, door) or fout_aantallen
    if fout:
        st.error(fout)
        return

    with st.spinner("Bezig met opslaan..."):
        try:
            fotos = _upload(supabase, machine, week, extra_fotos, "extra")
            antwoord = supabase.table("onderhoud_controles").insert({
                "week": week,
                "bewerkingsplaats": plaats,
                "machine": machine,
                "afgevinkt": sorted(afgevinkt),
                "koelvloeistof_procent": waarde,
                "hydrauliek_procent": niveau,
                "status": status,
                "toelichting": toelichting.strip() or None,
                "risico": risico.strip() or None,
                "eigen_punt": eigen_punt.strip() or None,
                "fotos": fotos,
                "ingevuld_door": door.strip(),
            }).execute()
            controle = (antwoord.data or [{}])[0]
        except Exception as opslaan_fout:
            st.error(f"Opslaan mislukt: {opslaan_fout}")
            return

    melding = f"Wekelijks onderhoud van {machine} is opgeslagen ({status})."
    waarschuwingen = []
    if status == ROOD:
        try:
            storing_id = supabase.rpc("onderhoud_rood_melden", {"p_controle": controle["id"]}).execute().data
            controle["storing_id"] = storing_id
            gestopt, fouten = _stop_lopende_orders(supabase, plaats, doel, _nu(), None, storing_id, aantallen)
            melding += " Er is een storingsmelding aangemaakt."
            if gestopt:
                melding += f" Gestopt: {', '.join(gestopt)}."
            waarschuwingen += fouten
            wis_status_cache()
        except Exception as fout:
            waarschuwingen.append(f"Storingsmelding aanmaken mislukt: {fout}")
    if status in (ORANJE, ROOD):
        instellingen = _melding_instellingen()
        if not melding_ingesteld(instellingen):
            waarschuwingen.append("Er is geen melding verstuurd: NTFY_KANAAL_ONDERHOUD ontbreekt nog.")
        else:
            try:
                if melding_bij_controle(supabase, instellingen, controle, {}, _nu().date()):
                    melding += " De onderhoudsgroep heeft een melding gekregen."
            except Exception as fout:
                waarschuwingen.append(f"Melding versturen mislukt: {fout}")

    st.session_state.melding_onderhoud = melding
    st.session_state.waarschuwing_onderhoud = waarschuwingen
    sluit_venster()
    st.rerun()


# ---------- Vensters bovenaan: verantwoordelijken, ingevulde controles, verwijderen ----------
# In een venster ververst alleen het venster zelf bij een invoer: de pagina verspringt niet
# en er klapt niets dicht.

def _sluit_en_ververs():
    sluit_venster()
    st.rerun()


@st.dialog("Verantwoordelijke per machine", width="large", on_dismiss=sluit_venster)
def _verantwoordelijken_venster(supabase, verantwoordelijken):
    st.caption("Eén persoon kan meerdere machines hebben. Laat leeg als er (nog) niemand is.")
    tabel = pd.DataFrame(
        [{"Groep": g, "Machine": n, "Verantwoordelijke": verantwoordelijken.get(n, "")}
         for g, _p, n, _s in ONDERHOUD_MACHINES]
    )
    nieuw = st.data_editor(
        tabel, hide_index=True, width="stretch", key="wv_tabel",
        disabled=["Groep", "Machine"],
    )
    annuleer, opslaan = st.columns(2)
    if annuleer.button("Annuleren", width="stretch", key="wv_annuleer"):
        _sluit_en_ververs()
    if opslaan.button("Opslaan", type="primary", width="stretch", key="wv_opslaan"):
        try:
            for _, rij in nieuw.iterrows():
                machine, wie = rij["Machine"], str(rij["Verantwoordelijke"] or "").strip()
                if wie == (verantwoordelijken.get(machine) or ""):
                    continue
                if wie:
                    supabase.table("onderhoud_verantwoordelijken").upsert(
                        {"machine": machine, "verantwoordelijke": wie}
                    ).execute()
                else:
                    supabase.table("onderhoud_verantwoordelijken").delete().eq("machine", machine).execute()
        except Exception as fout:
            st.error(f"Opslaan mislukt: {fout}")
            return
        st.session_state.melding_onderhoud = "Verantwoordelijken opgeslagen."
        _sluit_en_ververs()


@st.dialog("Ingevulde controles", width="large", on_dismiss=sluit_venster)
def _geschiedenis_venster(controles):
    if not controles:
        st.write("Nog geen controles ingevuld.")
        return
    st.dataframe(
        pd.DataFrame([
            {
                "Week": c.get("week"),
                "Machine": c.get("machine"),
                "Status": c.get("status"),
                "Koelvloeistof %": c.get("koelvloeistof_procent"),
                "Hydrauliek %": c.get("hydrauliek_procent"),
                "Wat is er aan de hand": c.get("toelichting") or "",
                "Toekomstig risico": c.get("risico") or "",
                "Ingevuld door": c.get("ingevuld_door"),
                "Ingevuld op": _tijd(c.get("ingevuld_op")),
            }
            for c in controles
        ]),
        hide_index=True, width="stretch",
    )


@st.dialog("Controle verwijderen", width="medium", on_dismiss=sluit_venster)
def _verwijderen_venster(supabase, controles):
    """Alleen de beheerder: een controle verwijderen (test of onterecht)."""
    st.caption(
        "Voor een test of een onterechte controle. De foto's gaan ook weg, en bij rood "
        "ook de storingsmelding die automatisch is aangemaakt (met foto's)."
    )
    if not controles:
        st.write("Nog geen controles ingevuld.")
        return
    gekozen = st.selectbox(
        "Controle",
        controles,
        index=None,
        placeholder="Kies een controle",
        format_func=lambda c: controle_tekst(c, _tijd),
        key="wd_keuze",
    )
    zeker = False
    if gekozen:
        tekst = f"Ja, verwijder {gekozen.get('machine')} ({gekozen.get('week')}, {gekozen.get('status')})"
        if gekozen.get("storing_id"):
            tekst += f" en storingsmelding {gekozen['storing_id']}"
        zeker = st.checkbox(tekst, key="wd_zeker")
    annuleer, knop = st.columns(2)
    if annuleer.button("Annuleren", width="stretch", key="wd_annuleer"):
        _sluit_en_ververs()
    if knop.button("Verwijderen", type="primary", width="stretch", disabled=not zeker, key="wd_knop"):
        try:
            gelukt, waarschuwingen = verwijder_controle(supabase, gekozen)
        except Exception as fout:
            gelukt, waarschuwingen = False, [f"Verwijderen mislukt: {fout}"]
        if not gelukt:
            for waarschuwing in waarschuwingen:
                st.error(waarschuwing)
            return
        wis_status_cache()
        st.session_state.melding_onderhoud = (
            f"Controle van {gekozen.get('machine')} ({gekozen.get('week')}) is verwijderd."
        )
        st.session_state.waarschuwing_onderhoud = waarschuwingen
        _sluit_en_ververs()


def _wis_venster_sleutels(voorvoegsel):
    for sleutel in list(st.session_state.keys()):
        if str(sleutel).startswith(voorvoegsel):
            del st.session_state[sleutel]


# ---------- Pagina ----------

ks.pagina_stijl()
pagina_kop("paginas/onderhoud.py")
supabase = st.session_state.supabase

if st.session_state.get("melding_onderhoud"):
    st.success(st.session_state.pop("melding_onderhoud"))
for waarschuwing in st.session_state.pop("waarschuwing_onderhoud", []) or []:
    st.warning(waarschuwing)

try:
    controles, verantwoordelijken, storingen = _laad(supabase)
except Exception as fout:
    st.error(
        "Het wekelijks onderhoud kan niet geladen worden. Is de SQL uit "
        f"sql/2026-12-wekelijks-onderhoud.sql al uitgevoerd in Supabase? ({fout})"
    )
    st.stop()

# ---------- Knoppen bovenaan ----------
venster = venster_van_pagina([AFVINKLIJST, VERANTWOORDELIJKEN, GESCHIEDENIS, VERWIJDEREN])
knoppen = [
    (VERANTWOORDELIJKEN, "Verantwoordelijken", ":material/group:", "wv_"),
    (GESCHIEDENIS, "Ingevulde controles", ":material/history:", "wg_"),
]
if st.session_state.get("is_beheerder"):
    knoppen.append((VERWIJDEREN, "Controle verwijderen", ":material/delete:", "wd_"))
for kolom, (naam, tekst, icoon, voorvoegsel) in zip(st.columns(len(knoppen)), knoppen):
    if kolom.button(tekst, icon=icoon, width="stretch", key=f"knop_{naam}") and not venster:
        _wis_venster_sleutels(voorvoegsel)
        open_venster(naam)
        venster = (naam, {})

if venster and venster[0] == VERANTWOORDELIJKEN:
    _verantwoordelijken_venster(supabase, verantwoordelijken)
elif venster and venster[0] == GESCHIEDENIS:
    _geschiedenis_venster(controles)
elif venster and venster[0] == VERWIJDEREN:
    if st.session_state.get("is_beheerder"):
        _verwijderen_venster(supabase, controles)
    else:
        sluit_venster()

# Dagelijkse herinnering bij rood: één poging per dag per sessie
# (daarnaast stuurt onderhoud_herinnering.py elke ochtend via de Taakplanner).
vandaag = _nu().date()
if st.session_state.get("onderhoud_herinnering_dag") != vandaag:
    st.session_state.onderhoud_herinnering_dag = vandaag
    try:
        dagelijkse_herinneringen(supabase, _melding_instellingen(), vandaag)
    except Exception:
        pass

week = week_code(vandaag)
stil = machines_stil_deze_week()  # storing of onderhoud (gepland) deze week: lamp rood, geen controle nodig
stand = {}
for _groep, _plaats, naam, _soort in ONDERHOUD_MACHINES:
    laatste = laatste_controle(controles, naam)
    is_stil = machine_sleutel(_plaats, naam) in stil
    stand[naam] = {
        "laatste": laatste,
        "controle_kleur": machine_kleur(laatste, storingen),
        "kleur": ROOD if is_stil else machine_kleur(laatste, storingen),
        "stil": is_stil,
        "gedaan": is_stil or any(c.get("machine") == naam and c.get("week") == week for c in controles),
    }

totaal = len(ONDERHOUD_MACHINES)
gedaan = sum(1 for s in stand.values() if s["gedaan"])
aantal = {k: sum(1 for s in stand.values() if s["kleur"] == k) for k in STATUSSEN}


def _tegel(titel, waarde, kleur=ks.INKT):
    return (
        f"<div class='ks-teller' style='border-color:{kleur}'>"
        f"<div class='ks-sub'>{html.escape(titel)}</div>"
        f"<div class='ks-groot' style='color:{kleur}'>{html.escape(waarde)}</div></div>"
    )


st.html(
    "<div class='ks-tegels'>"
    + _tegel(f"Gedaan week {week[-2:]}", f"{gedaan} / {totaal}")
    + _tegel("Groen", str(aantal[GROEN]), STATUS_KLEUR[GROEN])
    + _tegel("Oranje", str(aantal[ORANJE]), STATUS_KLEUR[ORANJE])
    + _tegel("Rood", str(aantal[ROOD]), STATUS_KLEUR[ROOD])
    + "</div>"
)
st.caption("Klik bij een machine op Afvinklijst. De lamp toont de status; grijs = nog nooit gecontroleerd; rood zonder knop = storing of onderhoud deze week (geen controle nodig).")

# ---------- Machines per groep ----------
for groep in GROEPEN:
    groep_kaart = st.container(key=f"ks_kaart_og_{_veilige_naam(groep)}")
    groep_kaart.subheader(groep)
    machines = [m for m in ONDERHOUD_MACHINES if m[0] == groep]
    kolommen = groep_kaart.columns(4)
    for i, (_g, plaats, naam, soort) in enumerate(machines):
        s = stand[naam]
        kleur = s["kleur"] or "geen"
        wie = verantwoordelijken.get(naam) or "nog niemand"
        if s["stil"]:
            week_tekst = "Storing/onderhoud: geen controle nodig"
        else:
            week_tekst = "Gedaan deze week" if s["gedaan"] else "Nog doen deze week"
        with kolommen[i % 4].container(border=True, key=f"mc_{kleur}_{_veilige_naam(naam)}"):
            st.html(
                tekening_img(soort, STATUS_KLEUR.get(s["kleur"], GRIJS))
                + f"<div style='font-weight:600; font-size:16px; margin-top:4px'>{html.escape(naam)}</div>"
                + f"<div style='font-size:13px; color:#444'>{html.escape(wie)}</div>"
                + f"<div style='font-size:13px; color:#666'>{week_tekst}</div>"
            )
            sleutel = f"mk_{kleur}_{_veilige_naam(naam)}"
            if st.button("Afvinklijst", key=sleutel, icon=":material/checklist:", width="stretch",
                         disabled=s["stil"]) and not venster:
                _wis_sleutels()
                open_venster(AFVINKLIJST, machine=naam)
                venster = (AFVINKLIJST, {"machine": naam})

if venster and venster[0] == AFVINKLIJST and stand.get(venster[1]["machine"], {}).get("stil"):
    # Geopend vanaf het Dashboard, maar deze machine heeft deze week storing/onderhoud: geen controle nodig
    st.info(f"{venster[1]['machine']}: storing of onderhoud deze week, de afvinklijst is niet nodig.")
    sluit_venster()
    venster = None
if venster and venster[0] == AFVINKLIJST:
    naam = venster[1]["machine"]
    _afvinklijst(supabase, naam, verantwoordelijken.get(naam, ""), stand[naam]["laatste"])

# ---------- Aandacht nodig: oranje en rood ----------
aandacht = [
    (naam, s["laatste"]) for naam, s in stand.items() if s["controle_kleur"] in (ORANJE, ROOD)
]
aandacht.sort(key=lambda x: (x[1]["status"] != ROOD, x[0]))
st.subheader(f"Aandacht nodig ({len(aandacht)})")
if not aandacht:
    st.info("Alle gecontroleerde machines staan op groen.")
for naam, c in aandacht:
    with st.container(key=f"ks_kaart_aandacht_{c['id']}"):
        kleur = STATUS_KLEUR[c["status"]]
        st.html(
            f"<b style='color:{kleur}'>{html.escape(c['status'].upper())}</b> · "
            f"<b>{html.escape(naam)}</b> · {html.escape(_tijd(c.get('ingevuld_op')))} "
            f"door {html.escape(str(c.get('ingevuld_door') or ''))}"
        )
        st.write(f"Wat is er aan de hand: {c.get('toelichting') or '-'}")
        if c.get("risico"):
            st.write(f"Kan later problemen geven: {c['risico']}")
        if c.get("eigen_punt"):
            st.write(f"Opmerking: {c['eigen_punt']}")
        _toon_fotos(supabase, c.get("fotos"))
        if c["status"] == ROOD:
            if c.get("monteur_ingezet_op"):
                st.success(
                    f"Monteur ingezet door {c.get('monteur_ingezet_door')} op {_tijd(c.get('monteur_ingezet_op'))}. "
                    "De storing zelf sluit je af op Storingen & onderhoud."
                )
            else:
                st.caption("Er gaat elke dag een melding tot iemand de monteur heeft ingezet.")
                naam_kolom, knop_kolom = st.columns([2, 1], vertical_alignment="bottom")
                wie = naam_kolom.text_input("Jouw naam", key=f"mi_naam_{c['id']}")
                if knop_kolom.button("Monteur ingezet", key=f"mi_knop_{c['id']}", type="primary"):
                    if not wie.strip():
                        st.error("Vul je naam in.")
                    else:
                        try:
                            supabase.rpc(
                                "onderhoud_monteur_ingezet", {"p_controle": c["id"], "p_naam": wie.strip()}
                            ).execute()
                            wis_status_cache()
                            st.session_state.melding_onderhoud = f"Monteur ingezet voor {naam}. De dagelijkse melding stopt."
                            st.rerun()
                        except Exception as fout:
                            st.error(f"Opslaan mislukt: {fout}")

# ---------- Leegmaken (alleen de beheerder) ----------
leegmaak_blok(
    "onderhoud",
    "Verwijdert oude ingevulde controles met hun foto's. De laatste controle van elke machine blijft "
    "staan (die bepaalt de kleur). Storingsmeldingen maak je leeg op Storingen & onderhoud.",
    lambda tot: leegmaken.kies_controles(controles, tot, lokale_tijd),
    lambda keuze: (len(keuze), f"**{len(keuze)} controle(s)** worden verwijderd."),
    lambda keuze: leegmaken.verwijder_controles(supabase, keuze),
    wis_status_cache,
)
