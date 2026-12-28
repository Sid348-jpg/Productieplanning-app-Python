"""Tabellen met meer dan 1000 regels: Supabase geeft er per vraag hooguit 1000 (verzonnen voorbeelddata)."""
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import utils.status as status
from tests.nep_supabase import NepSupabase
from utils.afkeur_telling import tel_alles
from utils.alle_regels import alle_regels


def _start(nummer, order, plaats, stop="2026-01-05T12:00:00+00:00"):
    return {"id": nummer, "productieordernr": order, "bewerkingsplaats": plaats, "machine": plaats,
            "gestart_op": "2026-01-05T08:00:00+00:00", "gestopt_op": stop, "operator": "Piet"}


def _starts():
    """1500 oude, gestopte starts en daarna de order die nu loopt."""
    oud = [_start(i, f"OUD{i}", "DR004") for i in range(1, 1501)]
    return oud + [{**_start(1501, "200", "FR001", stop=None), "gestart_op": "2026-12-01T07:00:00+00:00",
                   "operator": "Nieuw"}]


def _registraties(aantal=1200):
    return [{"id": i, "productieordernr": f"R{i}", "bewerkingsplaats": "DR004", "machine": "DR004",
             "artikelnummer": "VB-1", "aantal_goed": 9, "totaal_afkeur": 1, "gereed": True,
             "aangemaakt_op": f"2026-01-01T{i // 3600:02d}:{i // 60 % 60:02d}:{i % 60:02d}+00:00"}
            for i in range(1, aantal + 1)]


@pytest.mark.parametrize("aantal, vragen", [(0, 1), (999, 1), (1000, 2), (1001, 2), (2500, 3)])
def test_alles_een_keer_en_niet_meer_vragen_dan_nodig(aantal, vragen):
    db = NepSupabase({"order_starts": [{"id": i} for i in range(aantal, 0, -1)]})
    rijen = alle_regels(lambda: db.table("order_starts").select("*"))
    assert [r["id"] for r in rijen] == list(range(1, aantal + 1))
    assert len(db.vragen) == vragen


def test_eigen_volgorde_blijft_ook_bij_gelijke_tijden():
    rijen = [{"id": i, "tijd": "2026-01-02" if i % 2 else "2026-01-01"} for i in range(1, 1501)]
    db = NepSupabase({"storingen": rijen})
    uit = alle_regels(lambda: db.table("storingen").select("*").order("tijd", desc=True))
    assert [r["id"] for r in uit] == [*range(1, 1501, 2), *range(2, 1501, 2)]


def test_fout_gaat_door():
    with pytest.raises(AttributeError):
        alle_regels(lambda: None)


def test_tabel_zonder_id_wordt_op_zijn_eigen_sleutel_gelezen(monkeypatch):
    db = NepSupabase({"order_prio": [
        {"productieordernr": "2", "bewerkingsplaats": "DR004"}, {"productieordernr": "1", "bewerkingsplaats": "DR004"}]})
    volgordes = []
    echt = db.table

    def table(naam):
        vraag = echt(naam)
        volgordes.append(vraag.volgorde)
        return vraag

    db.table = table
    monkeypatch.setitem(st.session_state, "supabase", db)
    assert len(status._haal_tabel("order_prio")) == 2
    assert [k for k, _ in volgordes[0]] == ["productieordernr", "bewerkingsplaats"]


def test_lopende_order_na_1000_starts_staat_in_productie(monkeypatch):
    monkeypatch.setitem(st.session_state, "supabase", NepSupabase({"order_starts": _starts()}))
    planning = [{"productienummer": "200", "plaats": "FR001", "week": "2026-49", "uren": 5}]
    monkeypatch.setattr(status, "laad_gegevens", lambda naam: (planning, None))
    assert list(status.status_per_bewerking()["app_status"]) == [status.IN_PRODUCTIE]
    assert status.machine_toestand(["FR001"])["FR001"]["status"] == status.IN_PRODUCTIE


def _venster():
    from components.order_actie import bereid_voor, order_actie
    bereid_voor()
    order_actie("200", "VB-1", "FR001")


def test_lopende_order_na_1000_starts_heeft_stopknop():
    at = AppTest.from_function(_venster, default_timeout=30)
    at.session_state["supabase"] = NepSupabase({"order_starts": _starts(), "afkeur_registraties": []})
    at.session_state["mag_stoppen"] = True
    at.run()
    assert not at.exception, at.exception
    assert [k for k in at.button if k.key == "knop_stop_1501"]


def test_afkeur_van_1200_registraties_telt_volledig(monkeypatch):
    monkeypatch.setitem(st.session_state, "supabase", NepSupabase({"afkeur_registraties": _registraties()}))
    tabel = status._haal_tabel("afkeur_registraties")  # zo telt Kengetallen
    assert tel_alles(tabel.to_dict("records")) == (12000, 10800, 1200)


def _pagina():
    import streamlit as st
    st.session_state.supabase = st.session_state.nep_db
    exec(open("paginas/afkeur.py", encoding="utf-8").read(), {"__name__": "__main__"})


def test_pagina_non_conformiteiten_telt_alle_registraties():
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["nep_db"] = NepSupabase({
        "afkeur_registraties": _registraties(), "afkeur_historie": [], "gegevens": []})
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert ">12000<" in tekst or ">12.000<" in tekst


def test_namen_na_1000_regels_staan_in_de_keuzelijst():
    from components.order_actie import _operatornamen

    db = NepSupabase({"order_starts": _starts(), "afkeur_registraties": []})
    assert _operatornamen(db) == ["Nieuw", "Piet"]


def test_echte_vraagbouwer_krijgt_per_stuk_een_eigen_offset():
    """Dezelfde vraag hergebruiken zet er een tweede offset bij; daarom per stuk een nieuwe vraag."""
    postgrest = pytest.importorskip("postgrest")
    client = postgrest.SyncPostgrestClient("https://voorbeeld.invalid")
    adressen = []

    class Vraag:
        def __init__(self):
            self.echt = client.from_("order_starts").select("*")

        def order(self, kolom):
            self.echt = self.echt.order(kolom)
            return self

        def range(self, van, tot):
            self.echt = self.echt.range(van, tot)
            return self

        def execute(self):
            adressen.append(str(self.echt.request.params))
            return pd.Series({"data": [{}] * (1000 if len(adressen) == 1 else 5)})

    assert len(alle_regels(Vraag)) == 1005
    assert [a.count("offset=") for a in adressen] == [1, 1]
    assert "offset=0" in adressen[0] and "offset=1000" in adressen[1]
