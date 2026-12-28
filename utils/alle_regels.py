"""Een hele tabel uit Supabase lezen (zonder Streamlit, zodat ook de losse scripts dit gebruiken)."""

STUK = 1000  # Supabase geeft per keer hooguit 1000 regels


def alle_regels(maak_vraag, sleutel=("id",)):
    """
    Alle regels van een vraag, in stukken van STUK. Past alles in één stuk, dan is het één vraag.
    maak_vraag: functie die de vraag opbouwt; per stuk opnieuw, want range() op dezelfde vraag
    zet er een tweede offset bij in plaats van de eerste te vervangen.
    sleutel: kolommen die een regel uniek maken. Ze komen achter de eigen volgorde van de vraag,
    anders kunnen tussen twee stukken regels dubbel komen of wegvallen.
    Een fout gaat door naar de aanroeper.
    """
    rijen = []
    while True:
        vraag = maak_vraag()
        for kolom in sleutel:
            vraag = vraag.order(kolom)
        deel = vraag.range(len(rijen), len(rijen) + STUK - 1).execute().data or []
        rijen += deel
        if len(deel) < STUK:
            return rijen
