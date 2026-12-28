"""
De klantenapp: een uitgenodigde klant volgt hier de eigen orders. Aparte Streamlit-app met een eigen
webadres; gebruikt alleen de klantendatabase, met de publishable key. Uitleg: Skills/customer-orders.md.

Secrets: KLANT_SUPABASE_URL en KLANT_SUPABASE_PUBLISHABLE_KEY. Nooit de servicesleutel.
Starten (vanuit de projectmap):  streamlit run klantenapp/app.py
"""
import time
from pathlib import Path

import streamlit as st
from supabase import AuthApiError, ClientOptions, create_client

import klant_scherm as ks
from klant_teksten import TALEN, TEKSTEN, kies_taal

LOGO = Path(__file__).resolve().parent.parent / "assets" / "logo.png"
STATIC = Path(__file__).resolve().parent / "static"
VERS_SECONDEN = 10  # zo kort onthouden, zodat zoeken snel is en intrekken vrijwel meteen werkt

st.set_page_config(page_title="De Gier", page_icon=str(STATIC / "tegel-klein-96.png"), layout="centered")
st.html(ks.CSS)

ADRES = st.secrets.get("KLANT_SUPABASE_URL")
SLEUTEL = st.secrets.get("KLANT_SUPABASE_PUBLISHABLE_KEY")
if not (ADRES and SLEUTEL):
    st.error("KLANT_SUPABASE_URL en KLANT_SUPABASE_PUBLISHABLE_KEY staan nog niet in de secrets.")
    st.stop()
if ks.is_geheime_sleutel(SLEUTEL):
    st.error("KLANT_SUPABASE_PUBLISHABLE_KEY is geen publishable key. Haal deze sleutel uit de secrets.")
    st.stop()

staat = st.session_state
# Een verbinding per bezoeker: hierin zit de inlog. Nooit delen (dus geen st.cache_resource).
if "db" not in staat:
    staat.db = create_client(ADRES, SLEUTEL, options=ClientOptions(auto_refresh_token=False))
if "taal" not in staat:
    staat.taal = kies_taal(st.query_params.get("taal"), st.context.locale)


def _log(fout):
    """Alleen in het logboek van de app; de klant ziet een gewone tekst."""
    print(f"klantenapp: {type(fout).__name__} {getattr(fout, 'code', '')}")


def uitloggen(melding=None):
    try:
        staat.db.auth.sign_out({"scope": "local"})
    except Exception as fout:
        _log(fout)
    for naam in list(staat):
        if naam != "taal":
            del staat[naam]
    if melding:
        staat.melding = melding
    st.rerun()


def _taal_gekozen():
    st.query_params["taal"] = staat.taal


def kop(ingelogd):
    """Logo, taalkeuze en uitloggen. De taal wisselt voor de rest van het scherm wordt opgebouwd."""
    with st.container(key="kop", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.image(str(LOGO), width=95)
        with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center",
                          width="content"):
            # Keuzelijst: vijf knoppen passen niet op een telefoon. Zonder zoeken, dus geen toetsenbord.
            st.selectbox(TEKSTEN[staat.taal]["taal"], list(TALEN), key="taal", format_func=str.upper,
                         on_change=_taal_gekozen, label_visibility="collapsed", filter_mode=None, width=80)
            if ingelogd and st.button(TEKSTEN[staat.taal]["uitloggen"], key="uitloggen"):
                uitloggen()


def inlogscherm(t):
    with st.container(key="smal"):
        with st.form("inloggen"):
            st.title(t["titel"], anchor=False)
            st.caption(t["inlog_uitleg"])
            email = st.text_input(t["email"], key="in_email", autocomplete="username")
            wachtwoord = st.text_input(t["wachtwoord"], key="in_wachtwoord", type="password",
                                       autocomplete="current-password")
            knop = st.form_submit_button(t["inloggen"], type="primary", width="stretch")
        if staat.get("melding"):
            st.warning(t[staat.pop("melding")])
        if not knop:
            return
        try:
            gebruiker = staat.db.auth.sign_in_with_password(
                {"email": email.strip().lower(), "password": wachtwoord}).user
        except AuthApiError as fout:
            _log(fout)
            st.error(t["inlog_druk"] if fout.status == 429 else
                     t["inlog_fout"] if fout.status < 500 else t["storing"])
            return
        except Exception as fout:
            # Leeg veld of geen verbinding
            _log(fout)
            st.error(t["storing"] if email and wachtwoord else t["inlog_fout"])
            return
        staat.user_id = gebruiker.id
        if (gebruiker.user_metadata or {}).get(ks.TIJDELIJK):
            staat.tijdelijk = wachtwoord  # alleen tot het eigen wachtwoord is gekozen
        st.rerun()


def eigen_wachtwoord(t):
    with st.container(key="smal"):
        with st.form("eigen_wachtwoord"):
            st.title(t["kies_titel"], anchor=False)
            st.caption(t["kies_uitleg"].format(min=ks.MIN_WACHTWOORD))
            nieuw = st.text_input(t["nieuw"], key="ww_nieuw", type="password", autocomplete="new-password")
            herhaal = st.text_input(t["herhaal"], key="ww_herhaal", type="password", autocomplete="new-password")
            knop = st.form_submit_button(t["opslaan"], type="primary", width="stretch")
        if not knop:
            return
        fout_naam = ks.wachtwoord_fout(nieuw, herhaal, staat.tijdelijk)
        if not fout_naam:
            try:
                staat.db.auth.update_user({"password": nieuw, "current_password": staat.tijdelijk,
                                           "data": {ks.TIJDELIJK: False}})
            except Exception as fout:
                _log(fout)
                fout_naam = {"same_password": "zelfde", "weak_password": "te_zwak"}.get(
                    getattr(fout, "code", None), "storing")
        if fout_naam:
            st.error(t[fout_naam].format(min=ks.MIN_WACHTWOORD))
            return
        del staat["tijdelijk"]
        st.rerun()


def laad():
    """(klantnaam, orders, contact), kort onthouden in deze sessie. Ingetrokken: uitloggen."""
    bewaard = staat.get("gegevens")
    if bewaard and time.monotonic() - bewaard[0] < VERS_SECONDEN:
        return bewaard[1]
    koppeling = ks.haal_koppeling(staat.db, staat.user_id)
    if koppeling is None:
        uitloggen("geen_toegang")
    orders = ks.haal_orders(staat.db)
    try:
        contact = ks.haal_contact(staat.db, staat.user_id)
    except Exception as fout:
        _log(fout)  # zonder contactgegevens kan de klant de orders gewoon bekijken
        contact = None
    staat.gegevens = (time.monotonic(), (koppeling["klant"], orders, contact))
    return staat.gegevens[1]


def mijn_orders(t):
    try:
        klant, orders, contact = laad()
    except Exception as fout:
        _log(fout)
        st.error(t["storing"])
        return
    st.title(t["titel"], anchor=False)
    moment = ks.laatste_wijziging(orders)
    st.text(f"{klant} · {t['gewijzigd']} {moment}" if moment else klant)
    if orders:
        zoek = st.text_input(t["zoeken"], key="zoek", type="search", live=True, placeholder="")
        status = st.pills(t["status"], [ks.ALLE, *ks.STATUSSEN], key="status", default=ks.ALLE, required=True,
                          format_func=lambda s: t[s], label_visibility="collapsed")
        gekozen = ks.kies_orders(orders, zoek, status)
        if gekozen:
            st.html(ks.kaarten(gekozen, orders, t))
        else:
            st.info(t["niets"])
    else:
        st.info(t["leeg"])
    st.html(ks.contact_html(contact, t))


def sessie_geldig():
    """Ververst de inlog als dat nodig is (Supabase geeft een inlog van een uur)."""
    try:
        return staat.db.auth.get_session() is not None
    except AuthApiError as fout:
        _log(fout)
        return fout.status not in (400, 401, 403)
    except Exception as fout:
        _log(fout)  # even geen verbinding: niet uitloggen
        return True


if "user_id" in staat and not sessie_geldig():
    uitloggen("verlopen")
kop("user_id" in staat)
teksten = TEKSTEN[staat.taal]
if "user_id" not in staat:
    inlogscherm(teksten)
elif "tijdelijk" in staat:
    eigen_wachtwoord(teksten)
else:
    mijn_orders(teksten)
# Onderaan, zodat dit onzichtbare deel boven in het scherm geen ruimte inneemt
st.html(ks.tegel_html((STATIC / "tegel-apple-180.png").read_bytes()), unsafe_allow_javascript=True)
