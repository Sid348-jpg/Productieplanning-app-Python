# Afkeuroorzaken per machinegroep.
# max_delen = maximaal aantal afkeurdelen voor die oorzaak (None = geen limiet)

INSTELLEN = {"naam": "Instellen machine", "max_delen": 3}

AFKEUR_OORZAKEN = {
    "C": [
        INSTELLEN,
        {"naam": "Trilling pakkingsvlak", "max_delen": None},
        {"naam": "Trilling motoraansl.", "max_delen": None},
        {"naam": "Ger. Breuk", "max_delen": None},
        {"naam": "Persoonlijk fout", "max_delen": None},
        {"naam": "Gietgal", "max_delen": None},
        {"naam": "Grijze plekjes pakkingsvlak", "max_delen": None},
        {"naam": "Olieplug vlek", "max_delen": None},
        {"naam": "Deuk gietwerk", "max_delen": None},
        {"naam": "Punt Lekkage", "max_delen": None},
    ],
    "A": [
        INSTELLEN,
        {"naam": "Markering", "max_delen": None},
        {"naam": "Ger. Breuk", "max_delen": None},
        {"naam": "Operator fout", "max_delen": None},
        {"naam": "Afstel platenwissel", "max_delen": None},
        {"naam": "Materiaal", "max_delen": None},
        {"naam": "Prgr.Fout", "max_delen": None},
        {"naam": "Meetfout", "max_delen": None},
        {"naam": "Niet gemeten", "max_delen": None},
    ],
    "B": [
        INSTELLEN,
        {"naam": "Markering", "max_delen": None},
        {"naam": "Ger. Breuk", "max_delen": None},
        {"naam": "Operator fout", "max_delen": None},
        {"naam": "Afstel platenwissel", "max_delen": None},
        {"naam": "Materiaal", "max_delen": None},
        {"naam": "Prgr.Fout", "max_delen": None},
        {"naam": "Meetfout", "max_delen": None},
        {"naam": "Niet gemeten", "max_delen": None},
    ],
    "D": [
        INSTELLEN,
        {"naam": "Markering", "max_delen": None},
        {"naam": "Ger. Breuk", "max_delen": None},
        {"naam": "Operator fout", "max_delen": None},
        {"naam": "Afstel Freeswissel", "max_delen": None},
        {"naam": "Materiaal", "max_delen": None},
        {"naam": "Prgr.Fout", "max_delen": None},
        {"naam": "Meetfout", "max_delen": None},
        {"naam": "Niet gemeten", "max_delen": None},
    ],
}
# E - Heugel productie (Habrama, Kasto, Donau): dezelfde oorzaken als D - Vertanden
AFKEUR_OORZAKEN["E"] = AFKEUR_OORZAKEN["D"]
