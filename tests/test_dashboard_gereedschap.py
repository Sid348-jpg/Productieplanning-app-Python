# Rooktest: tegel Gereedschap testen op het dashboard (paginas/dashboard.py).
# Nep-database, nooit de echte Supabase.
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "dashboard.py")


def test_tegel_gereedschap():
    from utils import gereedschap_opslag as op
    op.laad_tests.clear()
    db = NepSupabase({"gegevens": [], "gereedschap_testen": [
        {"id": 1, "bewerking": "Draaien", "leverancier": "Sandvik", "datum": "2026-01-05",
         "standtijd": 100, "prijs": 10, "is_benchmark": True},
        {"id": 2, "bewerking": "Draaien", "leverancier": "Iscar", "datum": "2026-01-06",
         "standtijd": 125, "prijs": 10, "benchmark_id": 1},
    ]})
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = False
    at.run()
    assert not at.exception
    tegels = " ".join(h.proto.body for h in at.get("html"))
    assert "Gereedschap testen" in tegels
    assert "Beste: Iscar -20% kosten/stuk" in tegels
    assert "2 totaal" in tegels
