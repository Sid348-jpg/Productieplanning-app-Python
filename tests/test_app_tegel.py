"""De tegel van de app op Android en Windows: manifest en plaatjes kloppen."""
import json
from pathlib import Path

MAP = Path(__file__).parent.parent


def test_tegel_bestanden_kloppen():
    static = MAP / "static"
    manifest = json.loads((static / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "Productieplanning De Gier"
    assert {i["purpose"] for i in manifest["icons"]} == {"any", "maskable"}
    for icoon in manifest["icons"]:
        inhoud = (static / icoon["src"]).read_bytes()
        breedte, hoogte = (int.from_bytes(inhoud[p:p + 4], "big") for p in (16, 20))
        assert f"{breedte}x{hoogte}" == icoon["sizes"]
    assert "app/static/manifest.json" in (MAP / "app.py").read_text(encoding="utf-8")
