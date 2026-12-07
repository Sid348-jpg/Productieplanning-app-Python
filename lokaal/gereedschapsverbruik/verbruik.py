"""
Gereedschapsverbruik: de weekexport van de Gühring TM-kast inlezen, lokaal
bewaren (SQLite) en optellen.

Los van Streamlit, zodat het met gewone tests te controleren is.
"""

import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

# Kolommen in de export van de kast (exact zoals in de export)
KOL_LOCATIE = "Location"
KOL_ARTIKEL = "Artikel"
KOL_OMSCHRIJVING = "Omschrijving"
KOL_LEV_ARTIKEL = "Artikel leverancier"
KOL_PRIJS = "Prijs1 [€]"
KOL_STATUS = "Artikel status"
KOL_AANTAL = "Total Quantity"
KOL_KOSTEN = "Totale kosten [€]"

VERPLICHT = [KOL_ARTIKEL, KOL_OMSCHRIJVING, KOL_PRIJS, KOL_AANTAL]

# Afwijking die nog als "gelijk" telt bij de controle van het totaal (afronden)
MARGE_TOTAAL = 0.05

STANDAARD_DB = Path(__file__).resolve().parent / "gegevens" / "verbruik.db"


# ---------------------------------------------------------------- inlezen

class ExportFout(ValueError):
    """De export heeft niet de verwachte vorm."""


def _tekst(waarde):
    """Tekst zonder '.0' achter nummers en zonder regeleinden."""
    if waarde is None or (isinstance(waarde, float) and pd.isna(waarde)):
        return ""
    if isinstance(waarde, float) and waarde.is_integer():
        waarde = int(waarde)
    return " ".join(str(waarde).split())


def _getal(waarde):
    if waarde is None or (isinstance(waarde, str) and not waarde.strip()):
        return None
    if isinstance(waarde, str):
        waarde = waarde.strip().replace("€", "").replace(" ", "")
        if "," in waarde:  # Nederlandse notatie: 1.234,56
            waarde = waarde.replace(".", "").replace(",", ".")
    try:
        getal = float(waarde)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(getal) else getal


def _kopregel(ruw):
    """Nummer van de regel met de kolomnamen (de eerste regels doorzoeken)."""
    for i in range(min(len(ruw), 15)):
        namen = {_tekst(v) for v in ruw.iloc[i].tolist()}
        if KOL_ARTIKEL in namen and KOL_AANTAL in namen:
            return i
    raise ExportFout(
        f"Geen regel met de kolommen '{KOL_ARTIKEL}' en '{KOL_AANTAL}' gevonden. "
        "Is dit de weekexport van de TM-kast?")


def lees_export(bestand):
    """Leest de weekexport (xlsx). Geeft (regels, totaal_export):
    - regels: DataFrame met één regel per gereedschap (en status);
    - totaal_export: het totaal dat de export zelf noemt (regel zonder
      artikel), of None als dat er niet in staat.
    """
    ruw = pd.read_excel(bestand, header=None, dtype=object)
    kop = _kopregel(ruw)
    namen = [_tekst(v) for v in ruw.iloc[kop].tolist()]
    ontbreekt = [k for k in VERPLICHT if k not in namen]
    if ontbreekt:
        raise ExportFout("Kolommen ontbreken in de export: " + ", ".join(ontbreekt))
    data = ruw.iloc[kop + 1:].copy()
    data.columns = namen

    def kolom(rij, naam):
        return rij[naam] if naam in data.columns else None

    regels, totaal_export = [], None
    for _, rij in data.iterrows():
        artikel = _tekst(kolom(rij, KOL_ARTIKEL))
        if not artikel:
            # Regel zonder artikel: het totaal van de export (of een lege regel)
            totaal = _getal(kolom(rij, KOL_KOSTEN))
            if totaal is not None and totaal_export is None:
                totaal_export = totaal
            continue
        prijs = _getal(kolom(rij, KOL_PRIJS)) or 0.0
        aantal = _getal(kolom(rij, KOL_AANTAL)) or 0.0
        kosten = _getal(kolom(rij, KOL_KOSTEN))
        if kosten is None:
            kosten = prijs * aantal
        regels.append({
            "locatie": _tekst(kolom(rij, KOL_LOCATIE)),
            "artikel": artikel,
            "omschrijving": _tekst(kolom(rij, KOL_OMSCHRIJVING)),
            "artikel_leverancier": _tekst(kolom(rij, KOL_LEV_ARTIKEL)),
            "prijs": prijs,
            "status": _tekst(kolom(rij, KOL_STATUS)),
            "aantal": aantal,
            "kosten": kosten,
        })
    if not regels:
        raise ExportFout("De export bevat geen gereedschappen.")
    return pd.DataFrame(regels), totaal_export


def controle_totaal(regels, totaal_export):
    """None als het totaal klopt of er geen totaal in de export staat,
    anders (som van de regels, totaal van de export)."""
    if totaal_export is None:
        return None
    som = round(float(regels["kosten"].sum()), 2)
    if abs(som - totaal_export) <= MARGE_TOTAAL:
        return None
    return som, totaal_export


def datum_uit_bestandsnaam(naam):
    """De datum dd-mm-jjjj in de bestandsnaam (bijv. '30-11-2026.xlsx'), of None."""
    gevonden = re.search(r"(\d{1,2})-(\d{1,2})-(\d{4})", naam or "")
    if not gevonden:
        return None
    dag, maand, jaar = (int(g) for g in gevonden.groups())
    try:
        return date(jaar, maand, dag)
    except ValueError:
        return None


def week_voor_export(naam, vandaag=None):
    """Voorstel (jaar, week) voor een export: de ISO-week van de dag vóór de
    datum in de bestandsnaam (export van maandag 30-11-2026 = week 48).
    Zonder datum in de naam: de week vóór vandaag."""
    datum = datum_uit_bestandsnaam(naam) or (vandaag or date.today())
    jaar, week, _ = (datum - timedelta(days=1)).isocalendar()
    return jaar, week


def week_label(jaar, week):
    return f"{int(jaar)}-{int(week):02d}"


# ---------------------------------------------------------------- opslaan

def verbinding(pad=None):
    """Verbinding met het gegevensbestand; maakt map en tabellen als nodig."""
    pad = Path(pad or STANDAARD_DB)
    pad.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(pad)
    maak_tabellen(conn)
    return conn


def maak_tabellen(conn):
    conn.executescript("""
        create table if not exists weken (
            jaar integer not null,
            week integer not null,
            bestandsnaam text,
            ingelezen_op text,
            totaal_export real,
            primary key (jaar, week)
        );
        create table if not exists verbruik (
            jaar integer not null,
            week integer not null,
            locatie text,
            artikel text not null,
            omschrijving text,
            artikel_leverancier text,
            prijs real,
            status text,
            aantal real,
            kosten real
        );
        create index if not exists verbruik_week on verbruik (jaar, week);
    """)
    conn.commit()


def week_bestaat(conn, jaar, week):
    rij = conn.execute("select 1 from weken where jaar = ? and week = ?",
                       (int(jaar), int(week))).fetchone()
    return rij is not None


def sla_week_op(conn, jaar, week, regels, bestandsnaam="", totaal_export=None):
    """Bewaart één week. Een week die al bestond wordt vervangen (alleen die
    week); andere weken blijven staan. Alles of niets."""
    jaar, week = int(jaar), int(week)
    with conn:
        conn.execute("delete from verbruik where jaar = ? and week = ?", (jaar, week))
        conn.execute("delete from weken where jaar = ? and week = ?", (jaar, week))
        conn.execute(
            "insert into weken (jaar, week, bestandsnaam, ingelezen_op, totaal_export) "
            "values (?, ?, ?, ?, ?)",
            (jaar, week, bestandsnaam, datetime.now().strftime("%Y-%m-%d %H:%M"),
             totaal_export))
        conn.executemany(
            "insert into verbruik (jaar, week, locatie, artikel, omschrijving, "
            "artikel_leverancier, prijs, status, aantal, kosten) "
            "values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(jaar, week, r["locatie"], r["artikel"], r["omschrijving"],
              r["artikel_leverancier"], float(r["prijs"]), r["status"],
              float(r["aantal"]), float(r["kosten"]))
             for r in regels.to_dict("records")])


def dubbele_weken(exports):
    """Weken (labels) die in één keer inlezen meer dan eens voorkomen."""
    gezien, dubbel = set(), []
    for e in exports:
        label = week_label(e["jaar"], e["week"])
        if label in gezien and label not in dubbel:
            dubbel.append(label)
        gezien.add(label)
    return dubbel


def sla_exports_op(conn, exports, vervangen=False):
    """Bewaart meerdere exports in één keer. exports: lijst van dicts met
    jaar, week, regels, bestandsnaam en totaal_export.
    Nieuwe weken komen erbij; een week die al bestond wordt alleen vervangen
    als vervangen=True, anders overgeslagen. Twee exports voor dezelfde week
    mag niet (ValueError). Geeft {"nieuw": [...], "vervangen": [...],
    "overgeslagen": [...]} met weeklabels."""
    dubbel = dubbele_weken(exports)
    if dubbel:
        raise ValueError("Meer dan één export voor week " + ", ".join(dubbel))
    uitslag = {"nieuw": [], "vervangen": [], "overgeslagen": []}
    for e in sorted(exports, key=lambda e: (int(e["jaar"]), int(e["week"]))):
        label = week_label(e["jaar"], e["week"])
        if week_bestaat(conn, e["jaar"], e["week"]):
            if not vervangen:
                uitslag["overgeslagen"].append(label)
                continue
            uitslag["vervangen"].append(label)
        else:
            uitslag["nieuw"].append(label)
        sla_week_op(conn, e["jaar"], e["week"], e["regels"],
                    e.get("bestandsnaam", ""), e.get("totaal_export"))
    return uitslag


def verwijder_week(conn, jaar, week):
    with conn:
        conn.execute("delete from verbruik where jaar = ? and week = ?", (int(jaar), int(week)))
        conn.execute("delete from weken where jaar = ? and week = ?", (int(jaar), int(week)))


def weken(conn):
    """Alle ingelezen weken met aantal regels en kosten, oudste eerst."""
    return pd.read_sql_query("""
        select w.jaar, w.week, w.bestandsnaam, w.ingelezen_op, w.totaal_export,
               count(v.artikel) as regels, coalesce(sum(v.kosten), 0) as kosten
        from weken w left join verbruik v on v.jaar = w.jaar and v.week = w.week
        group by w.jaar, w.week order by w.jaar, w.week
    """, conn)


def verbruik(conn, van=None, tot=None):
    """Alle verbruiksregels, eventueel van week `van` t/m `tot` ((jaar, week))."""
    sql, args = "select * from verbruik", []
    voorwaarden = []
    if van:
        voorwaarden.append("(jaar * 100 + week) >= ?")
        args.append(int(van[0]) * 100 + int(van[1]))
    if tot:
        voorwaarden.append("(jaar * 100 + week) <= ?")
        args.append(int(tot[0]) * 100 + int(tot[1]))
    if voorwaarden:
        sql += " where " + " and ".join(voorwaarden)
    return pd.read_sql_query(sql + " order by jaar, week, artikel", conn, params=args)


# ---------------------------------------------------------------- optellen

def _met_uit_en_retour(regels):
    df = regels.copy()
    df["uitgenomen"] = df["aantal"].clip(lower=0)
    df["retour"] = (-df["aantal"]).clip(lower=0)
    df["week_label"] = [week_label(j, w) for j, w in zip(df["jaar"], df["week"])]
    return df


def kerncijfers(regels):
    """Totalen over de gekozen periode."""
    if regels.empty:
        return {"kosten": 0.0, "uitgenomen": 0.0, "retour": 0.0,
                "gereedschappen": 0, "weken": 0, "kosten_per_week": 0.0}
    df = _met_uit_en_retour(regels)
    aantal_weken = df[["jaar", "week"]].drop_duplicates().shape[0]
    kosten = float(df["kosten"].sum())
    return {
        "kosten": kosten,
        "uitgenomen": float(df["uitgenomen"].sum()),
        "retour": float(df["retour"].sum()),
        "gereedschappen": int(df["artikel"].nunique()),
        "weken": aantal_weken,
        "kosten_per_week": kosten / aantal_weken,
    }


def per_week(regels):
    """Kosten en stuks per week (ook voor weken waarin niets is verbruikt
    alleen als ze in de regels voorkomen)."""
    kolommen = ["week_label", "jaar", "week", "kosten", "uitgenomen", "retour"]
    if regels.empty:
        return pd.DataFrame(columns=kolommen)
    df = _met_uit_en_retour(regels)
    uit = (df.groupby(["jaar", "week", "week_label"], as_index=False)
             [["kosten", "uitgenomen", "retour"]].sum()
             .sort_values(["jaar", "week"]))
    return uit[kolommen].reset_index(drop=True)


def per_gereedschap(regels):
    """Eén regel per gereedschap (kastnummer), duurste eerst.
    Omschrijving en prijs komen uit de laatste week waarin het voorkomt."""
    kolommen = ["artikel", "omschrijving", "artikel_leverancier", "status",
                "uitgenomen", "retour", "netto", "laatste_prijs", "kosten",
                "aandeel", "weken"]
    if regels.empty:
        return pd.DataFrame(columns=kolommen)
    df = _met_uit_en_retour(regels).sort_values(["jaar", "week"])
    som = df.groupby("artikel").agg(
        uitgenomen=("uitgenomen", "sum"),
        retour=("retour", "sum"),
        netto=("aantal", "sum"),
        kosten=("kosten", "sum"),
        weken=("week_label", "nunique"),
    )
    laatste = df.groupby("artikel").agg(
        omschrijving=("omschrijving", "last"),
        artikel_leverancier=("artikel_leverancier", "last"),
        laatste_prijs=("prijs", "last"),
        status=("status", lambda s: ", ".join(sorted({x for x in s if x}))),
    )
    uit = som.join(laatste).reset_index()
    totaal = float(uit["kosten"].sum())
    uit["aandeel"] = uit["kosten"] / totaal * 100 if totaal else 0.0
    uit = uit.sort_values(["kosten", "artikel"], ascending=[False, True])
    return uit[kolommen].reset_index(drop=True)


def geschiedenis(regels, artikel):
    """Verloop van één gereedschap per week: stuks, prijs en kosten."""
    df = regels[regels["artikel"] == str(artikel)]
    kolommen = ["week_label", "aantal", "prijs", "kosten", "status"]
    if df.empty:
        return pd.DataFrame(columns=kolommen)
    df = _met_uit_en_retour(df)
    uit = (df.groupby(["jaar", "week", "week_label"], as_index=False)
             .agg(aantal=("aantal", "sum"), prijs=("prijs", "last"),
                  kosten=("kosten", "sum"),
                  status=("status", lambda s: ", ".join(sorted({x for x in s if x}))))
             .sort_values(["jaar", "week"]))
    return uit[kolommen].reset_index(drop=True)


def prijswijzigingen(regels):
    """Gereedschappen waarvan de prijs in de periode veranderde:
    artikel, omschrijving, eerste en laatste prijs, verschil in %."""
    kolommen = ["artikel", "omschrijving", "eerste_prijs", "laatste_prijs", "verschil_pct"]
    if regels.empty:
        return pd.DataFrame(columns=kolommen)
    df = regels[regels["prijs"] > 0].sort_values(["jaar", "week"])
    g = df.groupby("artikel").agg(omschrijving=("omschrijving", "last"),
                                  eerste_prijs=("prijs", "first"),
                                  laatste_prijs=("prijs", "last")).reset_index()
    g = g[(g["eerste_prijs"] - g["laatste_prijs"]).abs() > 0.005].copy()
    g["verschil_pct"] = (g["laatste_prijs"] - g["eerste_prijs"]) / g["eerste_prijs"] * 100
    return g.sort_values("verschil_pct", ascending=False)[kolommen].reset_index(drop=True)


def euro(waarde, decimalen=2):
    """€ 1.234,56 (Nederlandse notatie)."""
    tekst = f"{waarde:,.{decimalen}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"€ {tekst}"


def excel(tabellen):
    """Excel-bestand (bytes) met één tabblad per (naam, DataFrame)."""
    import io
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="xlsxwriter") as schrijver:
        for naam, df in tabellen:
            df.to_excel(schrijver, sheet_name=naam[:31], index=False)
            blad = schrijver.sheets[naam[:31]]
            for i, kolom in enumerate(df.columns):
                breedte = max([len(str(kolom))] + [len(str(v)) for v in df[kolom].head(200)])
                blad.set_column(i, i, min(breedte + 2, 50))
    return buffer.getvalue()


def met_verbinding(pad, functie, *args, **kwargs):
    """Voert functie(conn, ...) uit en sluit de verbinding daarna."""
    with closing(verbinding(pad)) as conn:
        return functie(conn, *args, **kwargs)
