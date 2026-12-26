# Pagina Klanten: klanten uitnodigen voor de klantenapp en gewijzigde leverdatums goedkeuren.
# Voor de beheerder en de verkoop met het vinkje "Mag klanten uitnodigen" (regels in utils/klant_toegang.py).
import html

import streamlit as st
from supabase import create_client

from components.volg_uitleg import volg_uitleg
from utils import assemblage, klant_toegang as kt
from utils import kaart_stijl as ks
from utils.klant_orders import klanten
from utils.menu import pagina_kop
from utils.opslag import laad_gegevens
from utils.volg_opslag import eigen_kanaal

if not st.session_state.get("mag_klanten"):
    st.error("Deze pagina is alleen voor de beheerder en de verkoop met het vinkje 'Mag klanten uitnodigen'.")
    st.stop()

ks.pagina_stijl()
pagina_kop("paginas/klanten.py")

ADRES, SLEUTEL = st.secrets.get("KLANT_SUPABASE_URL"), st.secrets.get("KLANT_SUPABASE_SERVICE_KEY")
if not (ADRES and SLEUTEL):
    st.info("De klantendatabase is nog niet gekoppeld: KLANT_SUPABASE_URL en KLANT_SUPABASE_SERVICE_KEY "
            "staan nog niet in de secrets.")
    st.stop()
if ADRES.rstrip("/") == str(st.secrets.get("SUPABASE_URL", "")).rstrip("/"):
    st.error("KLANT_SUPABASE_URL wijst naar de productieplanning. Klanten moeten een eigen database hebben.")
    st.stop()

WIE = st.session_state.gebruiker
ALLES = bool(st.session_state.get("is_beheerder"))


@st.cache_resource(show_spinner=False)
def _verbinding(adres, _sleutel):
    return create_client(adres, _sleutel)


# Kort onthouden: klant_doorgeven.py op de pc zet er zelf nieuwe leverdatums bij
@st.cache_data(ttl=60, show_spinner=False)
def _laad():
    db = _verbinding(ADRES, SLEUTEL)
    return kt.laad_uitnodigingen(db), kt.laad_voorstellen(db)


def _voer_uit(actie, *gegevens):
    """Voert een wijziging uit; geeft (gelukt, uitkomst) en toont anders de fout."""
    try:
        uitkomst = actie(_verbinding(ADRES, SLEUTEL), *gegevens)
    except kt.NietToegestaan as fout:
        st.warning(str(fout))
    except Exception as fout:
        st.error(f"Niet gelukt: {fout}")
    else:
        _laad.clear()
        return True, uitkomst
    _laad.clear()
    return False, None


def _klaar(melding):
    st.session_state.melding_klanten = melding
    st.rerun()


def _toon_wachtwoord():
    nieuw = st.session_state.get("klant_wachtwoord")
    if not nieuw:
        return
    with st.container(border=True):
        st.success(f"{nieuw['email']} is uitgenodigd voor {nieuw['klant']}. Geef dit tijdelijke wachtwoord "
                   "zelf door aan de klant; het wordt nergens bewaard en is later niet meer op te vragen.")
        st.code(nieuw["wachtwoord"], language=None)
        if st.button("Doorgegeven, wachtwoord verbergen", key="kl_verberg"):
            st.session_state.pop("klant_wachtwoord")
            st.rerun()


def _leverdatums(voorstellen, mijn_klanten):
    st.subheader("Leverdatums goedkeuren")
    eigen = [v for v in voorstellen if v["klant"] in mijn_klanten]
    if not eigen:
        st.caption("Er wachten geen leverdatums op goedkeuring.")
        return
    st.caption("De klant ziet de oude datum tot je de nieuwe goedkeurt. Klopt de nieuwe datum niet, "
               "pas hem dan aan in Bemet.")
    for v in eigen:
        naam = f"{v['productienummer']}_{v['artikelnummer']}"
        with st.container(border=True):
            tekst, knop = st.columns([4, 1], vertical_alignment="center")
            tekst.html(
                f"<b>{html.escape(v['klant'])}</b> · order {html.escape(v['productienummer'])} · "
                f"{html.escape(v['artikelnummer'])}<br>{html.escape(v['omschrijving'])}<br>"
                f"{kt.datum_tekst(v['oud'])} → <b>{kt.datum_tekst(v['nieuw'])}</b>")
            if knop.button("Goedkeuren", type="primary", key=f"kl_goed_{naam}_{v['nieuw']}", width="stretch"):
                if _voer_uit(kt.keur_goed, v, WIE, ALLES)[0]:
                    _klaar(f"Leverdatum van order {v['productienummer']} goedgekeurd: "
                           f"{kt.datum_tekst(v['nieuw'])}.")


def _contact():
    st.subheader("Mijn contactgegevens")
    try:
        nu = kt.laad_contact(_verbinding(ADRES, SLEUTEL), WIE) or {}
    except Exception:
        st.warning("De contactgegevens zijn niet te lezen. Is de laatste SQL van de klantenapp al uitgevoerd?")
        return
    if not nu:
        st.info("Vul je gegevens een keer in. Tot die tijd ziet je klant alleen je e-mailadres.")
    with st.form("klant_contact", border=False):
        naam = st.text_input("Naam", value=nu.get("naam", ""), max_chars=80, autocomplete="name")
        telefoon = st.text_input("Telefoonnummer", value=nu.get("telefoon", ""), max_chars=25,
                                 autocomplete="tel", placeholder="+31 ...")
        st.caption(f"De klanten die jij uitnodigt zien dit in de klantenapp, met je e-mailadres {WIE}.")
        knop = st.form_submit_button("Opslaan")
    if knop and _voer_uit(lambda db: kt.bewaar_contact(db, WIE, naam, telefoon))[0]:
        _klaar("Contactgegevens opgeslagen.")


def _uitnodigen():
    st.subheader("Klant uitnodigen")
    namen = klanten(laad_gegevens(assemblage.NAAM)[0] or [])
    if not namen:
        st.caption("Er zijn nog geen klanten: de assemblageplanning is niet geïmporteerd.")
        return
    with st.form("klant_uitnodigen", border=False):
        klant = st.selectbox("Klant (naam uit Bemet)", namen, index=None, placeholder="Kies een klant")
        email = st.text_input("E-mailadres van de klant", autocomplete="off")
        st.caption("Let op: deze persoon ziet alle orders van de gekozen klant.")
        knop = st.form_submit_button("Uitnodigen", type="primary")
    if knop:
        gelukt, wachtwoord = _voer_uit(
            kt.nodig_uit, email, klant, WIE, ALLES, st.secrets["BEHEERDER_EMAIL"], namen)
        if gelukt:
            st.session_state.klant_wachtwoord = {
                "email": kt.schoon(email), "klant": klant, "wachtwoord": wachtwoord}
            try:
                eigen_kanaal()  # zonder kanaal komt er geen melding over leverdatums
            except Exception:
                pass  # het kanaal staat ook onder "Meldingen instellen", met de fout erbij
            st.rerun()


def _uitgenodigd(uitnodigingen):
    st.subheader("Uitgenodigde klanten")
    if not uitnodigingen:
        st.caption("Nog niemand uitgenodigd.")
        return
    for r in uitnodigingen:
        with st.container(border=True):
            tekst, knop = st.columns([4, 1], vertical_alignment="center")
            door = f"<br>Uitgenodigd door {html.escape(r['uitgenodigd_door'])}" if ALLES else ""
            tekst.html(f"<b>{html.escape(r['klant'])}</b> · {html.escape(r['email'])}"
                       f"{'' if r['actief'] else ' · toegang ingetrokken'}{door}")
            if r["actief"] and knop.button("Intrekken", key=f"kl_weg_{r['user_id']}", width="stretch"):
                if _voer_uit(kt.trek_in, r["user_id"], WIE, ALLES)[0]:
                    if (st.session_state.get("klant_wachtwoord") or {}).get("email") == r["email"]:
                        st.session_state.pop("klant_wachtwoord")
                    _klaar(f"{r['email']} heeft geen toegang meer.")
    st.caption("Wachtwoord kwijt? Trek de toegang in en nodig opnieuw uit: dan komt er een nieuw wachtwoord.")


if st.session_state.get("melding_klanten"):
    st.success(st.session_state.pop("melding_klanten"))
_toon_wachtwoord()

try:
    alle_uitnodigingen, wachtend = _laad()
except Exception as laadfout:
    st.error(f"De klantendatabase is niet te lezen: {laadfout}")
    st.stop()

_leverdatums(wachtend, kt.mijn_klanten(alle_uitnodigingen, WIE, ALLES))
st.divider()
_contact()
st.divider()
_uitnodigen()
st.divider()
_uitgenodigd(kt.mijn_uitnodigingen(alle_uitnodigingen, WIE, ALLES))
volg_uitleg("Je krijgt een melding als een leverdatum van een door jou uitgenodigde klant op goedkeuring wacht.")
