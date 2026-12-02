# Wie het kopje Finance in het menu krijgt (app.py), met een nep-database.
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.finance_voorbeeld import voorbeeld_database


def _app(gebruiker, finance_emails=None):
    st.cache_data.clear()
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.secrets["SUPABASE_URL"] = "https://voorbeeld.invalid"
    at.secrets["SUPABASE_KEY"] = "nep"
    at.secrets["BEHEERDER_EMAIL"] = "beheerder@voorbeeld.nl"
    if finance_emails is not None:
        at.secrets["FINANCE_EMAILS"] = finance_emails
    at.session_state["supabase"] = voorbeeld_database()
    at.session_state["gebruiker"] = gebruiker
    at.session_state["cookie_geprobeerd"] = True
    return at.run()


def test_beheerder_krijgt_finance():
    at = _app("beheerder@voorbeeld.nl")
    assert at.session_state["heeft_finance_toegang"] is True


def test_extra_adres_krijgt_finance():
    at = _app("collega@voorbeeld.nl", ["collega@voorbeeld.nl"])
    assert at.session_state["heeft_finance_toegang"] is True


def test_andere_collega_geen_finance():
    at = _app("iemand@voorbeeld.nl", ["collega@voorbeeld.nl"])
    assert at.session_state["heeft_finance_toegang"] is False
