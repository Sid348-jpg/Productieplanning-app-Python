# Tests voor utils/overgeslagen.py en utils/mail.py: stappen in groep E (bijv. Wassen) die
# niet in de app zijn gestart terwijl de order wel verder is gegaan.
# Verzonnen voorbeeldorders, geen echte database.
import datetime as dt

from utils.mail import mail_instellingen, mail_tekst, nieuwe_bevindingen
from utils.overgeslagen import (
    bereken_overgeslagen,
    eerder_in_route,
    is_verplicht,
    lokale_tijd_eenvoudig,
    open_stappen_voor,
    routes_per_order,
    voeg_routes_samen,
)

# Voorbeeldorder 1: draaien -> vertanden -> wassen
WEEK = [
    {"productienummer": "900001", "plaats": "DR004", "startTheoretisch": "02-03-2026"},
    {"productienummer": "900001", "plaats": "VT002", "startTheoretisch": "04-03-2026"},
    {"productienummer": "900001", "plaats": "WAS001", "startTheoretisch": "06-03-2026"},
    # Voorbeeldorder 2: draaien -> brootsen -> wassen
    {"productienummer": "900002", "plaats": "DR004", "startTheoretisch": "02-03-2026"},
    {"productienummer": "900002", "plaats": "BR001", "startTheoretisch": "03-03-2026"},
    {"productienummer": "900002", "plaats": "WAS002", "startTheoretisch": "05-03-2026"},
    {"productienummer": "900002", "plaats": "CONT01", "startTheoretisch": "04-03-2026"},
]


def start(nr, plaats, wanneer, operator="Operator A", reden=None):
    return {"productieordernr": nr, "artikelnummer": "P.VOORBEELD", "bewerkingsplaats": plaats,
            "machine": plaats, "operator": operator, "gestart_op": wanneer,
            "gestopt_op": None, "overgeslagen_reden": reden}


def test_alleen_groep_e_is_verplicht_en_controle_niet():
    assert is_verplicht("WAS001") and is_verplicht("BR001") and is_verplicht("AFPERS")
    assert not is_verplicht("DR004") and not is_verplicht("VT002")
    assert not is_verplicht("CONT01")


def test_routes_bewaren_ook_als_bewerking_uit_weekbezetting_verdwijnt():
    routes = voeg_routes_samen([], WEEK)
    # Nieuwe weekbezetting: draaien is klaar en staat er niet meer in, wassen is verschoven
    nieuw = [{"productienummer": "900001", "plaats": "WAS001", "startTheoretisch": "09-03-2026"}]
    routes = voeg_routes_samen(routes, nieuw)
    route = routes_per_order(routes)["900001"]
    assert route == [("DR004", "2026-03-02"), ("VT002", "2026-03-04"), ("WAS001", "2026-03-09")]


def test_volgorde_op_startdatum_gelijke_datum_is_onbekend():
    route = [("DR004", "2026-03-02"), ("WAS001", "2026-03-02"), ("VT002", "2026-03-04")]
    assert eerder_in_route(route, "DR004", "VT002")
    assert not eerder_in_route(route, "DR004", "WAS001")
    assert not eerder_in_route(route, "VT002", "DR004")


def test_waarschuwing_bij_starten_na_niet_gestarte_stap():
    route = routes_per_order(voeg_routes_samen([], WEEK))["900002"]
    # Wassen starten terwijl brootsen niet gestart is
    assert open_stappen_voor(route, "WAS002", ["DR004"]) == ["BR001"]
    # Brootsen wel gestart: geen waarschuwing
    assert open_stappen_voor(route, "WAS002", ["DR004", "BR001"]) == []
    # Vertanden in order 1: er komt geen groep E vóór
    route1 = routes_per_order(voeg_routes_samen([], WEEK))["900001"]
    assert open_stappen_voor(route1, "VT002", ["DR004"]) == []


def test_overgeslagen_als_volgende_bewerking_is_gestart():
    routes = voeg_routes_samen([], WEEK)
    starts = [
        start("900002", "DR004", "2026-03-02T07:00:00+00:00"),
        start("900002", "WAS002", "2026-03-05T08:00:00+00:00", operator="Operator B",
              reden="BR001: geen tijd"),
    ]
    uit = bereken_overgeslagen(routes, starts, [], {}, lokale_tijd_eenvoudig)
    assert [(b["nr"], b["plaats"], b["operator"]) for b in uit] == [("900002", "BR001", "Operator B")]
    assert uit[0]["type"] == "overgeslagen" and uit[0]["rood"]
    assert "WAS002 is al gestart" in uit[0]["toelichting"]
    assert "geen tijd" in uit[0]["toelichting"]
    assert uit[0]["sinds"] == dt.datetime(2026, 3, 5, 9, 0)  # Nederlandse tijd


def test_overgeslagen_als_order_in_bemet_productie_gereed_is():
    routes = voeg_routes_samen([], WEEK)
    starts = [start("900001", "DR004", "2026-03-02T07:00:00+00:00"),
              start("900001", "VT002", "2026-03-04T07:00:00+00:00")]
    gereed = {"900001": dt.datetime(2026, 3, 10)}
    uit = bereken_overgeslagen(routes, starts, [], gereed, lokale_tijd_eenvoudig)
    assert [(b["plaats"], b["sinds"]) for b in uit] == [("WAS001", dt.datetime(2026, 3, 10))]
    assert "Bemet" in uit[0]["toelichting"]
    # Zonder productiemelding in Bemet: (nog) niet overgeslagen
    assert bereken_overgeslagen(routes, starts, [], {}, lokale_tijd_eenvoudig) == []


def test_niet_overgeslagen_als_stap_gestart_of_al_gereed_zonder_start():
    routes = voeg_routes_samen([], WEEK)
    starts = [start("900001", "DR004", "2026-03-02T07:00:00+00:00"),
              start("900001", "WAS001", "2026-03-06T07:00:00+00:00")]
    gereed = {"900001": dt.datetime(2026, 3, 10)}
    assert bereken_overgeslagen(routes, starts, [], gereed, lokale_tijd_eenvoudig) == []
    # Wassen gereedgemeld zonder start: staat al als "Gereed, zonder start in de app"
    starts = [start("900001", "DR004", "2026-03-02T07:00:00+00:00")]
    regs = [{"productieordernr": "900001", "bewerkingsplaats": "WAS001", "gereed": True,
             "aangemaakt_op": "2026-03-07T07:00:00+00:00"}]
    assert bereken_overgeslagen(routes, starts, regs, gereed, lokale_tijd_eenvoudig) == []


def test_orders_zonder_start_in_de_app_tellen_niet_mee():
    routes = voeg_routes_samen([], WEEK)
    gereed = {"900001": dt.datetime(2026, 3, 10)}
    assert bereken_overgeslagen(routes, [], [], gereed, lokale_tijd_eenvoudig) == []


def test_mail_alleen_nieuwe_en_eerste_keer_alleen_laatste_week():
    nu = dt.datetime(2026, 3, 20, 7, 0)
    oud = {"nr": "900001", "plaats": "WAS001", "sinds": dt.datetime(2026, 3, 1)}
    recent = {"nr": "900002", "plaats": "BR001", "sinds": dt.datetime(2026, 3, 18)}
    te_mailen, gemeld = nieuwe_bevindingen([oud, recent], [], nu, eerste_keer=True)
    assert te_mailen == [recent]
    assert gemeld == {"900001|WAS001", "900002|BR001"}
    # Volgende keer: niets nieuws
    assert nieuwe_bevindingen([oud, recent], gemeld, nu, eerste_keer=False)[0] == []


def test_mail_tekst_en_instellingen():
    b = {"nr": "900002", "artikel": "P.VOORBEELD", "plaats": "BR001", "operator": "Operator B",
         "toelichting": "Niet gestart in de app", "sinds": dt.datetime(2026, 3, 5, 9, 0)}
    onderwerp, tekst = mail_tekst([b])
    assert onderwerp == "Productieplanning: 1 overgeslagen stap"
    assert "Order 900002" in tekst and "BR001" in tekst and "Operator B" in tekst
    assert mail_instellingen({}) is None
    inst = mail_instellingen({"SMTP_GEBRUIKER": "noreply@voorbeeld.nl", "SMTP_WACHTWOORD": "x",
                              "LEIDINGGEVENDE_EMAILS": ["chef@voorbeeld.nl"]})
    assert inst["server"] == "smtp.office365.com" and inst["poort"] == 587
    assert inst["ontvangers"] == ["chef@voorbeeld.nl"]


# ---------- Venster Order starten: waarschuwing en verplichte reden ----------
def _venster():
    import streamlit as st

    from components.order_actie import bereid_voor, order_actie

    if "klaar" not in st.session_state:
        st.session_state.klaar = True
        bereid_voor()
    order_actie("200", "P.VOORBEELD", "WAS001")


def _nep_db(starts):
    from tests.nep_supabase import NepSupabase

    week = [
        {"productienummer": "200", "plaats": "DR004", "startTheoretisch": "02-03-2026"},
        {"productienummer": "200", "plaats": "BR001", "startTheoretisch": "03-03-2026"},
        {"productienummer": "200", "plaats": "WAS001", "startTheoretisch": "05-03-2026"},
    ]
    return NepSupabase({
        "gegevens": [{"naam": "weekbezetting", "data": week, "bijgewerkt": "2026-03-01T00:00:00+00:00"}],
        "order_starts": starts,
        "afkeur_registraties": [],
    })


def _open(db):
    from streamlit.testing.v1 import AppTest

    from components.order_actie import _namen_uit_tabel
    from utils.opslag import wis_cache
    from utils.status import wis_status_cache

    _namen_uit_tabel.clear()
    wis_cache()
    wis_status_cache()
    at = AppTest.from_function(_venster, default_timeout=30)
    at.session_state["supabase"] = db
    at.run()
    return at


def test_starten_na_overgeslagen_stap_vraagt_om_reden():
    db = _nep_db([{"id": 1, "productieordernr": "200", "bewerkingsplaats": "DR004", "machine": "DR004",
                   "operator": "Piet", "gestart_op": "2026-03-02T07:00:00+00:00",
                   "gestopt_op": "2026-03-02T15:00:00+00:00"}])
    at = _open(db)
    assert any("BR001" in e.value and "niet gestart" in e.value for e in at.error)

    at.selectbox(key="oa_operator").set_value("Piet").run()
    at.button[-1].click().run()  # Start order zonder reden
    assert any("reden" in e.value for e in at.error)
    assert len(db.tabellen["order_starts"]) == 1

    at.text_input(key="oa_reden_200_WAS001").set_value("Brootsen niet nodig volgens chef").run()
    at.button[-1].click().run()
    assert not at.exception
    nieuw = db.tabellen["order_starts"][-1]
    assert nieuw["bewerkingsplaats"] == "WAS001"
    assert nieuw["overgeslagen_reden"] == "BR001: Brootsen niet nodig volgens chef"


def test_geen_waarschuwing_als_alle_stappen_gestart_zijn():
    starts = [
        {"id": 1, "productieordernr": "200", "bewerkingsplaats": p, "machine": p, "operator": "Piet",
         "gestart_op": "2026-03-02T07:00:00+00:00", "gestopt_op": "2026-03-02T15:00:00+00:00"}
        for p in ["DR004", "BR001"]
    ]
    db = _nep_db(starts)
    at = _open(db)
    assert not at.error
    at.selectbox(key="oa_operator").set_value("Piet").run()
    at.button[-1].click().run()
    assert not at.exception
    assert "overgeslagen_reden" not in db.tabellen["order_starts"][-1]


# ---------- Tabblad Overgeslagen stappen op de PCE-pagina ----------
def test_tabblad_overgeslagen_stappen(monkeypatch):
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import components.overgeslagen_lijst as lijst

    nu = dt.datetime.now()
    voorbeeld = [{"nr": "900002", "artikel": "P.VOORBEELD", "plaats": "BR001", "type": "overgeslagen",
                  "machine": "WAS002", "operator": "Operator B", "sinds": nu - dt.timedelta(days=2),
                  "rood": True, "reden": "", "toelichting": "Niet gestart in de app"},
                 {"nr": "900009", "artikel": "P.OUD", "plaats": "WAS001", "type": "overgeslagen",
                  "machine": "", "operator": "Operator C", "sinds": nu - dt.timedelta(days=60),
                  "rood": True, "reden": "", "toelichting": "Oud"}]
    monkeypatch.setattr(lijst, "overgeslagen_bevindingen", lambda: voorbeeld)
    lijst.alle_overgeslagen.clear()
    pagina = str(Path(__file__).resolve().parent.parent / "paginas" / "pce.py")
    at = AppTest.from_file(pagina, default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    tekst = "\n".join(str(e.proto) for e in at.get("html"))
    assert "900002" in tekst and "BR001" in tekst
    assert "900009" not in tekst  # ouder dan 30 dagen
    assert lijst.binnen(voorbeeld, None) == voorbeeld
    lijst.alle_overgeslagen.clear()
