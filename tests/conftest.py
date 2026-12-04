# Zorgt dat de tests de mappen van de app (utils, data, ...) kunnen vinden.
import sys
from pathlib import Path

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
