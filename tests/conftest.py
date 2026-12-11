# Zorgt dat de tests de mappen van de app (utils, data, ...) kunnen vinden.
import os
import sys
from pathlib import Path

# Tests sturen nooit echte pushmeldingen (ntfy), ook niet als een pagina de echte
# .streamlit/secrets.toml inleest (zie utils/ntfy.py).
os.environ["NTFY_UIT"] = "1"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


import pytest
import streamlit as st


@pytest.fixture(autouse=True)
def leeg_geheugen():
    """Elke test begint zonder onthouden gegevens (st.cache_data), zodat tests met
    verschillende voorbeeldgegevens elkaar niet beïnvloeden."""
    st.cache_data.clear()
    yield
    st.cache_data.clear()


@pytest.fixture
def ntfy_aan(monkeypatch):
    """Voor tests van de pushmelding zelf: NTFY_UIT even uit, maar het echte versturen blijft
    geblokkeerd (de test vervangt urlopen of verstuur_melding zelf door een nep-versie)."""
    import urllib.request

    def geblokkeerd(*_a, **_k):
        raise AssertionError("Een test probeerde een echte pushmelding te versturen.")

    monkeypatch.delenv("NTFY_UIT", raising=False)
    monkeypatch.setattr(urllib.request, "urlopen", geblokkeerd)
