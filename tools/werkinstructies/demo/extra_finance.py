"""Verzonnen Finance-gegevens voor de werkinstructies (bedragen zijn nooit echt)."""
import copy

from tests.finance_voorbeeld import TARIEVEN


def tabellen():
    data = copy.deepcopy(TARIEVEN)
    # Extra verzonnen machines, zodat de stilstandkosten meer plaatsen met een tarief hebben
    extra = {"DR0042": ("DR004", 0.5), "DR005": ("DR004", 0.5), "FR002": ("FR003", 1)}
    for plaats, (bron, bezetting) in extra.items():
        data["machines"][plaats] = {**data["machines"][bron], "operator_bezetting": bezetting}
        data["machines"][plaats].pop("productieve_uren_per_jaar", None)
    return {"finance_gegevens": [
        {"naam": "machine_tarieven", "data": data, "bijgewerkt": "2026-12-01T09:00:00+00:00"}]}
