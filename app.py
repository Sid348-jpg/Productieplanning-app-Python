import streamlit as st
from supabase import create_client
from streamlit_cookies_controller import CookieController

st.set_page_config(page_title="Productieplanning De Gier", layout="wide")

COOKIE_NAAM = "pp_inlog"
DAGEN_ONTHOUDEN = 30

cookies = CookieController(key="cookies")

if "supabase" not in st.session_state:
    st.session_state.supabase = create_client(
        st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"]
    )
supabase = st.session_state.supabase

if "gebruiker" not in st.session_state:
    st.session_state.gebruiker = None
if "uitgelogd" not in st.session_state:
    st.session_state.uitgelogd = False
if "nieuw_token" not in st.session_state:
    st.session_state.nieuw_token = None
if "cookie_geprobeerd" not in st.session_state:
    st.session_state.cookie_geprobeerd = False

# Automatisch inloggen met een onthouden inlog
if (
    st.session_state.gebruiker is None
    and not st.session_state.uitgelogd
    and not st.session_state.cookie_geprobeerd
):
    st.session_state.cookie_geprobeerd = True
    token = st.context.cookies.get(COOKIE_NAAM)
    if token:
        try:
            resultaat = supabase.auth.refresh_session(token)
            st.session_state.gebruiker = resultaat.user.email
            st.session_state.nieuw_token = resultaat.session.refresh_token
        except Exception:
            pass


def inlogscherm():
    links, midden, rechts = st.columns([1, 1, 1])
    with midden:
        st.title("Productieplanning De Gier")
        with st.form("inloggen"):
            email = st.text_input("E-mail", autocomplete="username")
            wachtwoord = st.text_input(
                "Wachtwoord", type="password", autocomplete="current-password"
            )
            onthouden = st.checkbox("Ingelogd blijven", value=True)
            knop = st.form_submit_button("Inloggen")
        if knop:
            gelukt = False
            try:
                resultaat = supabase.auth.sign_in_with_password(
                    {"email": email, "password": wachtwoord}
                )
                st.session_state.gebruiker = resultaat.user.email
                st.session_state.uitgelogd = False
                if onthouden:
                    st.session_state.nieuw_token = resultaat.session.refresh_token
                gelukt = True
            except Exception:
                st.error("Inloggen mislukt. Controleer je e-mail en wachtwoord.")
            if gelukt:
                st.rerun()


if st.session_state.gebruiker is None:
    if st.session_state.uitgelogd:
        try:
            cookies.remove(COOKIE_NAAM)
        except Exception:
            pass
    inlogscherm()
    st.stop()

# Inlog onthouden in de browser
if st.session_state.nieuw_token:
    cookies.set(
        COOKIE_NAAM,
        st.session_state.nieuw_token,
        max_age=DAGEN_ONTHOUDEN * 24 * 60 * 60,
    )
    st.session_state.nieuw_token = None

# Is deze gebruiker de beheerder?
st.session_state.is_beheerder = (
    st.session_state.gebruiker.lower() == st.secrets["BEHEERDER_EMAIL"].lower()
)

# Menu
paginas = [
    st.Page("paginas/dashboard.py", title="Dashboard", icon="📊", default=True),
    st.Page("paginas/orders.py", title="Orders", icon="📋"),
    st.Page("paginas/voorraad.py", title="Voorraad", icon="📦"),
    st.Page("paginas/planning.py", title="Productieplanning", icon="🗓️"),
    st.Page("paginas/benutting.py", title="Benutting", icon="⚙️"),
    st.Page("paginas/afkeur.py", title="Afkeur", icon="❌"),
    st.Page("paginas/pce.py", title="PCE", icon="⏱️"),
]
if st.session_state.is_beheerder:
    paginas.append(
        st.Page("paginas/beheer.py", title="Beheer (importeren)", icon="🔧")
    )

menu = st.navigation(paginas)

with st.sidebar:
    st.divider()
    st.write(f"Ingelogd als {st.session_state.gebruiker}")
    if st.button("Uitloggen"):
        try:
            supabase.auth.sign_out({"scope": "local"})
        except Exception:
            pass
        st.session_state.gebruiker = None
        st.session_state.uitgelogd = True
        st.rerun()

menu.run()