"""Verzonnen oude afkeurlijst (Excel), zodat de keuze 'Gegevens' op Non-conformiteiten zichtbaar is."""


def tabellen():
    rijen = []
    for i, (datum, art, plaats, goed, soort, aantal) in enumerate([
        ("2026-02-10", "F.1001.10", "DR0042", 95, "Instellen machine", 5),
        ("2026-03-17", "F.1002.10", "DR004", 140, "Meetfout", 10),
        ("2026-04-21", "F.1004.10", "FR003", 46, "Materiaal", 4),
        ("2026-05-12", "F.1004.10", "FR003", 58, "Ger. Breuk", 2),
        ("2026-06-09", "F.1003.10", "DR0043", 118, "Prgr.Fout", 7),
    ]):
        rijen.append({"id": 9500 + i, "lijst": "Voorbeeldlijst", "bron_regel": 8 + i, "datum": datum,
                      "artikelnummer": art, "machinegroep": "", "bewerkingsplaats": plaats, "machine": plaats,
                      "ingevoerd_door": "Piet Voorbeeld", "aantal_goed": goed, "totaal_afkeur": aantal,
                      "afkeur_regels": [{"oorzaak": soort, "aantal": aantal}]})
    return {"afkeur_historie": rijen}
