"""Vraag Claude: wat er meegaat, hoe fouten en kosten werken, en wie de knop ziet.
Er wordt nooit echt iets naar Claude gestuurd."""

import datetime as dt
from contextlib import nullcontext
from types import SimpleNamespace

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from utils.claude_vraag import VraagFout, planning_als_tekst, vraag_claude


def voorbeeld_planning():
    return pd.DataFrame([{
        "plaats": "AFPERS", "week": "2026-52", "uren": 3.0, "productienummer": "900001",
        "artikel": "F-TEST", "omschrijving": "Voorbeeldas", "app_status_tekst": "Gepland",
        "startVolgend": "01-01-2027", "operator": "Voornaam", "prijs": 123.45,
    }])


def test_alleen_planningkolommen_gaan_mee():
    tekst = planning_als_tekst(voorbeeld_planning(), "2026-52", dt.date(2026, 12, 24))
    assert "900001" in tekst and "Afpersen" in tekst and "huidige week: 2026-52" in tekst
    assert "Voornaam" not in tekst and "123.45" not in tekst


class NepClient:
    def __init__(self, stop_reason, tekst):
        antwoord = SimpleNamespace(
            stop_reason=stop_reason,
            content=[SimpleNamespace(type="text", text=tekst)],
            usage=SimpleNamespace(input_tokens=1_000_000, output_tokens=0,
                                  cache_creation_input_tokens=0, cache_read_input_tokens=None),
        )
        stroom = SimpleNamespace(get_final_message=lambda: antwoord)

        def stream(**opties):
            self.opties = opties
            return nullcontext(stroom)

        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=stream))


def test_antwoord_en_kosten():
    client = NepClient("end_turn", "Order 900001 staat in week 52.")
    antwoord, kosten = vraag_claude("x", "Waar staat 900001?", "planning", client=client)
    assert antwoord == "Order 900001 staat in week 52."
    assert kosten == pytest.approx(4.0)
    assert client.opties["messages"] == [{"role": "user", "content": "Waar staat 900001?"}]


def test_geweigerd_geeft_melding():
    with pytest.raises(VraagFout):
        vraag_claude("x", "vraag", "planning", client=NepClient("refusal", ""))


def _pagina():
    from components.claude_venster import claude_knop

    claude_knop()


@pytest.mark.parametrize("beheerder, aantal", [(True, 1), (False, 0)])
def test_knop_alleen_voor_beheerder(beheerder, aantal):
    at = AppTest.from_function(_pagina)
    at.session_state["is_beheerder"] = beheerder
    at.run()
    assert not at.exception
    assert len(at.button) == aantal


def test_venster_zonder_sleutel():
    at = AppTest.from_function(_pagina)
    at.session_state["is_beheerder"] = True
    at.secrets["ANTHROPIC_API_KEY"] = ""
    at.run()
    at.button[0].click().run()
    assert not at.exception
    assert "API-sleutel" in at.info[0].value
