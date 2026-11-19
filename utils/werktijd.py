import datetime as dt

from data.werktijden import DAGDIENST, ROOSTER

# In de laatste weken van het jaar (alleen dagdienst) wordt gerekend vanaf dit tijdstip.
DAGDIENST_START = "06:00"


def _naar_minuten(uu_mm):
    uren, minuten = uu_mm.split(":")
    return int(uren) * 60 + int(minuten)


def _als_datum(waarde):
    return waarde.date() if isinstance(waarde, dt.datetime) else waarde


def weken_in_jaar(iso_jaar):
    """Aantal ISO-weken in een jaar (52 of 53)."""
    return dt.date(iso_jaar, 12, 28).isocalendar()[1]


def is_dagdienst_week(datum):
    """Valt deze datum in de laatste weken van het jaar (alleen dagdienst)?"""
    jaar, week, _ = _als_datum(datum).isocalendar()
    return week > weken_in_jaar(jaar) - DAGDIENST["laatste_weken"]


def dag_venster(datum, vrije_dagen=()):
    """
    Het werkvenster van één dag, in minuten sinds middernacht.
    factor = aandeel van het venster dat echt gewerkt wordt (pauze eraf).
    netto = gewerkte minuten op die dag. Weekend of vrije dag = None.
    """
    datum = _als_datum(datum)
    dag_nr = datum.isoweekday()  # 1 = maandag ... 7 = zondag
    if dag_nr >= 6:
        return None
    if datum in vrije_dagen:
        return None

    if is_dagdienst_week(datum):
        netto = round(DAGDIENST["uren_per_week"] / DAGDIENST["werkdagen_per_week"] * 60)
        start = _naar_minuten(DAGDIENST_START)
        return {"start": start, "eind": start + netto, "factor": 1.0, "netto": netto}

    r = ROOSTER.get(dag_nr)
    if not r:
        return None
    start = _naar_minuten(r["start"])
    eind = _naar_minuten(r["eind"])
    bruto = eind - start
    netto = bruto - r["pauze_minuten"]
    return {"start": start, "eind": eind, "factor": netto / bruto, "netto": netto}


def rooster_minuten(van, tot, vrije_dagen=()):
    """
    Aantal gewerkte minuten tussen twee momenten, alleen binnen het rooster.
    Nacht, weekend en vrije dagen tellen als nul.
    De pauze wordt gelijkmatig over de dag verdeeld.
    """
    if van is None or tot is None or not tot > van:
        return 0.0
    totaal = 0.0
    dag = van.date()
    while dag <= tot.date():
        venster = dag_venster(dag, vrije_dagen)
        if venster:
            middernacht = dt.datetime.combine(dag, dt.time(0, 0))
            dag_start = middernacht + dt.timedelta(minutes=venster["start"])
            dag_eind = middernacht + dt.timedelta(minutes=venster["eind"])
            begin = max(van, dag_start)
            einde = min(tot, dag_eind)
            if einde > begin:
                totaal += (einde - begin).total_seconds() / 60 * venster["factor"]
        dag += dt.timedelta(days=1)
    return totaal


def werkdagen_in_minuten(voor_datum, aantal_werkdagen, vrije_dagen=()):
    """
    Minuten van de laatste N werkdagen vóór een moment
    (voor de standaardtijden, zoals 1 en 5 werkdagen).
    Er wordt teruggeteld over echte werkdagen, met de netto minuten van elke dag.
    """
    over = aantal_werkdagen
    totaal = 0
    dag = _als_datum(voor_datum)
    veiligheid = 0
    while over > 0 and veiligheid < 400:
        dag -= dt.timedelta(days=1)
        veiligheid += 1
        venster = dag_venster(dag, vrije_dagen)
        if not venster:
            continue
        totaal += venster["netto"]
        over -= 1
    return totaal