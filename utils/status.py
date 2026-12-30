import datetime as dt
import re
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from data.machines import machines_van
from utils.alle_regels import alle_regels
from utils.opslag import ONTHOUDEN, laad_gegevens, nieuwe_versie
from utils.plek_orders import plek_status_per_order, volgende_bewerking
from utils.werktijd import rooster_minuten

AMS = ZoneInfo("Europe/Amsterdam")

IN_PRODUCTIE = "🟢 In productie"
GESTOPT = "🟠 Gestopt"
STORING = "🔴 Storing"
ONDERHOUD = "🔧 Onderhoud"
GEPLAND = "🟣 Gepland"
GEREED = "✅ Order Gereed"

# Belangrijkste status eerst
STATUS_VOLGORDE = [IN_PRODUCTIE, GESTOPT, STORING, ONDERHOUD, GEPLAND, GEREED]

# Bewerkingsplaatsen die zijn samengevoegd (oud -> nieuw)
PLAATS_OMZETTEN = {
    "DR0041": "DR0042",
    "FR006": "FR001",
    "FR007": "FR002",
    "FR008": "FR003",
    "VT001": "VT005",
    "VS001": "VS002",
}


# Tabellen zonder kolom id: de kolommen die een regel uniek maken
SLEUTELS = {"order_prio": ("productieordernr", "bewerkingsplaats")}


def _order_netjes(order):
    """Ordernummer altijd op dezelfde manier: zonder spaties, zonder .0 en zonder /001."""
    if order is None or (not isinstance(order, str) and pd.isna(order)):
        return ""
    tekst = str(order).strip()
    if tekst.endswith(".0"):
        tekst = tekst[:-2]
    if "/" in tekst:
        tekst = tekst.split("/")[0].strip()
    return tekst


def _plaats_netjes(plaats):
    """Bewerkingsplaats altijd op dezelfde manier, met samengevoegde plaatsen omgezet (zie PLAATS_OMZETTEN)."""
    if plaats is None or (not isinstance(plaats, str) and pd.isna(plaats)):
        return ""
    tekst = str(plaats).strip().upper()
    return PLAATS_OMZETTEN.get(tekst, tekst)


def _sleutel(order, plaats):
    return (_order_netjes(order), _plaats_netjes(plaats))


def _is_leeg(waarde):
    """True als er geen stoptijd is (None, NaN of lege tekst)."""
    if waarde is None:
        return True
    if isinstance(waarde, str):
        return waarde.strip() == ""
    return pd.isna(waarde)


@st.cache_data(ttl=ONTHOUDEN, show_spinner=False)
def _haal_tabel_uit_supabase(naam):
    # Geen try/except hier: bij een fout onthoudt Streamlit niets
    supabase = st.session_state.supabase
    return pd.DataFrame(alle_regels(lambda: supabase.table(naam).select("*"), SLEUTELS.get(naam, ("id",))))


def _haal_tabel(naam):
    """Tabel ophalen; 15 minuten onthouden zodat de app niet bij elke klik Supabase vraagt."""
    try:
        return _haal_tabel_uit_supabase(naam)
    except Exception:
        return pd.DataFrame()


def wis_status_cache():
    """Onthouden starts, gereedmeldingen, storingen en verplaatsingen vergeten
    (na Order starten/stoppen, gereedmelden, een storing melden of hervatten)."""
    _haal_tabel_uit_supabase.clear()
    nieuwe_versie()


def _plaatsingen():
    """Wat er nu op de plekken van de plattegrond ligt (bundels, bakken, pallets); leeg bij een fout."""
    from utils import stelling_opslag
    from utils.opslag import data_versie

    rijen = []
    for haal in (stelling_opslag._bundels, stelling_opslag._dragers):
        try:
            rijen += haal(data_versie())
        except Exception:
            pass
    return rijen


# ---------------- Verplaatste orders ----------------

def verplaatsing_kaart(regels):
    """
    Verplaatsingen (productieordernr, van_plaats, naar_plaats), oudste eerst,
    als woordenboek (order, van_plaats) -> naar_plaats.
    Een latere verplaatsing van dezelfde order en plaats wint.
    """
    kaart = {}
    for order, van, naar in regels:
        sleutel = _sleutel(order, van)
        naar = _plaats_netjes(naar)
        if sleutel[0] and sleutel[1] and naar and naar != sleutel[1]:
            kaart[sleutel] = naar
    return kaart


def verplaatste_plaats(order, plaats, kaart):
    """
    De plaats waar een bewerking nu onder hoort te hangen.
    Volgt ook een keten (DR0021 -> DR0022 -> DR0023).
    Niet verplaatst: de plaats ongewijzigd terug.
    """
    sleutel = _sleutel(order, plaats)
    gezien = set()
    while sleutel in kaart and sleutel not in gezien:
        gezien.add(sleutel)
        sleutel = (sleutel[0], kaart[sleutel])
    return sleutel[1] if gezien else plaats


def _verplaatsingen():
    """Alle verplaatsingen uit de tabel order_verplaatsingen (leeg als die er niet is)."""
    tabel = _haal_tabel("order_verplaatsingen")
    nodig = {"productieordernr", "van_plaats", "naar_plaats"}
    if tabel.empty or not nodig <= set(tabel.columns):
        return {}
    if "id" in tabel.columns:
        tabel = tabel.sort_values("id")
    return verplaatsing_kaart(
        zip(tabel["productieordernr"], tabel["van_plaats"], tabel["naar_plaats"])
    )


def gereed_regels_van(regels, order, plaats):
    """De gereedmeldingen (regels uit afkeur_registraties met gereed = True)
    van één bewerking (productieordernr + bewerkingsplaats)."""
    sleutel = _sleutel(order, plaats)
    return [
        r
        for r in regels
        if r.get("gereed") is True
        and _sleutel(r.get("productieordernr"), r.get("bewerkingsplaats")) == sleutel
    ]


def runs_van(runs, order, plaats):
    """De runs (regels uit order_starts) van één bewerking, oudste start eerst."""
    sleutel = _sleutel(order, plaats)
    gevonden = [
        r for r in runs if _sleutel(r.get("productieordernr"), r.get("bewerkingsplaats")) == sleutel
    ]
    return sorted(gevonden, key=lambda r: str(r.get("gestart_op") or ""))


# ---------------- Stilstand (storing en onderhoud) ----------------

def _nu():
    """Nu, in Nederlandse tijd zonder tijdzone (zoals de werktijd-functies rekenen)."""
    return dt.datetime.now(AMS).replace(tzinfo=None)


def _lokale_tijd(waarde):
    """Tijd uit Supabase -> Nederlandse tijd zonder tijdzone (of None)."""
    if _is_leeg(waarde):
        return None
    try:
        return pd.to_datetime(waarde, utc=True).tz_convert(AMS).to_pydatetime().replace(tzinfo=None)
    except Exception:
        return None


def _week_grenzen(week_code):
    """'2026-48' -> (maandag 00:00, volgende maandag 00:00). Onbekend: None."""
    gevonden = re.match(r"\s*(\d{4})\D*(\d{1,2})", str(week_code))
    if not gevonden:
        return None
    try:
        maandag = dt.date.fromisocalendar(int(gevonden.group(1)), int(gevonden.group(2)), 1)
    except ValueError:
        return None
    begin = dt.datetime.combine(maandag, dt.time(0, 0))
    return begin, begin + dt.timedelta(days=7)


def _huidige_week_code():
    jaar, week, _ = dt.date.today().isocalendar()
    return f"{jaar}-{week:02d}"


def _eind_huidige_week():
    vandaag = _nu().date()
    maandag = vandaag - dt.timedelta(days=vandaag.weekday())
    return dt.datetime.combine(maandag + dt.timedelta(days=7), dt.time(0, 0))


def _stilstanden():
    """
    Alle storingen en onderhoud als lijst met:
    plaats, machines (welke machines van de plaats stilstaan), hele_plaats,
    soort, status, start, eind.
    Zonder eindtijd: tot het eind van de huidige week (verder is onbekend).
    """
    tabel = _haal_tabel("storingen")
    if tabel.empty or not {"bewerkingsplaats", "soort", "start_tijd"} <= set(tabel.columns):
        return []

    eind_week = _eind_huidige_week()
    uitkomst = []
    for rij in tabel.to_dict("records"):
        plaats = _plaats_netjes(rij.get("bewerkingsplaats"))
        start = _lokale_tijd(rij.get("start_tijd"))
        if not plaats or start is None:
            continue
        eind = _lokale_tijd(rij.get("eind_tijd"))
        if eind is None:
            eind = max(eind_week, start + dt.timedelta(minutes=1))
        if eind <= start:
            continue

        alle = machines_van(plaats)
        machine = str(rij.get("machine") or "").strip()
        if machine and machine != "Beide" and machine != plaats and machine in alle:
            machines = [machine]
        else:
            machines = list(alle)

        uitkomst.append(
            {
                "plaats": plaats,
                "machines": machines,
                "hele_plaats": len(machines) == len(alle),
                "soort": str(rij.get("soort") or ""),
                "status": str(rij.get("status") or ""),
                "start": start,
                "eind": eind,
            }
        )
    return uitkomst


def laad_stilstanden():
    """Alle storingen en onderhoud (voor beschikbaar_deel, zodat je ze één keer ophaalt)."""
    return _stilstanden()


def stilstand_nu():
    """
    Voor de regels boven de planning: wat staat er volgens de app nu stil?
    Geeft {"Storing": (plaatsen, losse machines), "Onderhoud": (...), "Melding": (...)}
    en een foutmelding of None. Melding = er is iets, maar de machine draait door.
    """
    leeg = {"Storing": (set(), set()), "Onderhoud": (set(), set()), "Melding": (set(), set())}
    try:
        tabel = _haal_tabel_uit_supabase("storingen")
    except Exception as fout:
        return leeg, f"Storingen konden niet gelezen worden: {fout}"
    if tabel.empty:
        return leeg, None
    stilstanden = _stilstanden()
    return {
        "Storing": _nu_in_storing(stilstanden, "Storing"),
        "Onderhoud": _nu_in_storing(stilstanden, "Onderhoud"),
        "Melding": _nu_in_storing(stilstanden, "Melding"),
    }, None


def _nu_in_storing(stilstanden, soort="Storing"):
    """
    Wat staat er nu stil door een storing (of onderhoud), niet Opgelost?
    Geeft (plaatsen die helemaal stilstaan, losse machines die stilstaan).
    DR0042/DR0043: staat er maar één machine stil, dan staat de plaats niet stil.
    """
    nu = _nu()
    stil_per_plaats = {}
    for s in stilstanden:
        if s["soort"] != soort or s["status"] == "Opgelost":
            continue
        if not (s["start"] <= nu < s["eind"]):
            continue
        stil_per_plaats.setdefault(s["plaats"], set()).update(s["machines"])

    hele_plaatsen = set()
    losse_machines = set()
    for plaats, machines in stil_per_plaats.items():
        losse_machines |= machines
        if set(machines_van(plaats)) <= machines:
            hele_plaatsen.add(plaats)
    return hele_plaatsen, losse_machines


def _onderhoud_in_week(stilstanden, plaats, week_code):
    """Valt er nog (niet afgerond) onderhoud van de hele plaats in deze week?
    Opgelost of al voorbij onderhoud telt niet mee."""
    grenzen = _week_grenzen(week_code)
    if grenzen is None:
        return False
    begin, einde = grenzen
    begin = max(begin, _nu())
    for s in stilstanden:
        if s["soort"] != "Onderhoud" or s["plaats"] != plaats or not s["hele_plaats"]:
            continue
        if s["status"] == "Opgelost":
            continue
        if s["start"] < einde and s["eind"] > begin:
            return True
    return False


def stil_deze_week(stilstanden, nu=None):
    """
    Welke machines hebben een storing of onderhoud (niet Opgelost) dat nu loopt?
    Pas vanaf het starttijdstip (gepland later telt nog niet).
    Geeft een set met machine_sleutel (machinenaam bij DR0042/DR0043, anders de plaats).
    Voorbij onderhoud telt niet meer mee.
    """
    nu = nu or _nu()
    stil = set()
    for s in stilstanden:
        if s["status"] == "Opgelost" or s["soort"] not in ("Storing", "Onderhoud"):
            continue
        if s["start"] <= nu < s["eind"]:
            stil.update(s["machines"])
    return stil


def machines_stil_deze_week():
    """Voor de pagina's: set met machine_sleutel van machines met storing/onderhoud deze week."""
    return stil_deze_week(_stilstanden())


def _samenvoegen(perioden):
    """Overlappende perioden samenvoegen, zodat niets dubbel telt."""
    uitkomst = []
    for start, eind in sorted(perioden):
        if uitkomst and start <= uitkomst[-1][1]:
            uitkomst[-1][1] = max(uitkomst[-1][1], eind)
        else:
            uitkomst.append([start, eind])
    return uitkomst


def beschikbaar_deel(plaats, week_code, stilstanden=None):
    """
    Welk deel van de weekcapaciteit van een bewerkingsplaats overblijft
    na storing en onderhoud (1.0 = alles, 0.0 = machine stil).
    Gerekend per dag binnen de werktijd (ma-do 06:00-22:45, vr 06:00-22:00).
    Bij DR0042/DR0043 telt elke machine voor de helft.
    """
    grenzen = _week_grenzen(week_code)
    if grenzen is None:
        return 1.0
    begin, einde = grenzen
    if stilstanden is None:
        stilstanden = _stilstanden()
    plaats = _plaats_netjes(plaats)
    # Een melding (machine draait door) kost geen capaciteit
    stilstanden = [s for s in stilstanden if s["plaats"] == plaats and s["soort"] in ("Storing", "Onderhoud")]
    if not stilstanden:
        return 1.0

    totaal = rooster_minuten(begin, einde)
    if totaal <= 0:
        return 1.0

    machines = machines_van(plaats)
    stil_minuten = 0.0
    for machine in machines:
        perioden = [
            (max(s["start"], begin), min(s["eind"], einde))
            for s in stilstanden
            if s["plaats"] == plaats
            and machine in s["machines"]
            and s["start"] < einde
            and s["eind"] > begin
        ]
        for start, eind in _samenvoegen(perioden):
            stil_minuten += rooster_minuten(start, eind)

    deel = 1 - stil_minuten / (totaal * len(machines))
    return min(1.0, max(0.0, deel))


# ---------------- Aantal gemaakt bij een gestopte bewerking ----------------

TOTAAL_TOT_NU = "Totaal gemaakt op deze bewerking (alle keren samen)"
ALLEEN_DEZE_KEER = "Alleen deze keer gemaakt (sinds de laatste start)"
AANTAL_SOORTEN = [TOTAAL_TOT_NU, ALLEEN_DEZE_KEER]


def _heel_getal(waarde):
    """Getal uit de database als int; leeg of onleesbaar: None."""
    if waarde is None or (not isinstance(waarde, str) and pd.isna(waarde)):
        return None
    try:
        return int(float(waarde))
    except (TypeError, ValueError):
        return None


def aantal_deze_keer(soort, ingevuld, eerder):
    """
    Hoeveel stuks er bij deze stop bij komen (dat wordt bij de run opgeslagen).
    soort: TOTAAL_TOT_NU of ALLEEN_DEZE_KEER; eerder: al gemeld bij eerdere stops.
    Geeft (aantal, foutmelding); bij een fout is aantal None.
    """
    if ingevuld is None:
        return None, "Vul in hoeveel producten er gemaakt zijn (0 mag ook)."
    ingevuld = int(ingevuld)
    if ingevuld < 0:
        return None, "Het aantal kan niet negatief zijn."
    if soort == TOTAAL_TOT_NU:
        if ingevuld < eerder:
            return None, (
                f"Het totaal ({ingevuld}) is lager dan wat er eerder al gemeld is ({eerder}). "
                "Kies 'Alleen deze keer' of pas het getal aan."
            )
        return ingevuld - eerder, None
    return ingevuld, None


def gemaakt_per_bewerking(runs):
    """
    Totaal gemaakt per bewerking: {(order, plaats): stuks}, de som van aantal_gemaakt
    van de runs. Runs zonder aantal tellen niet mee; zonder enig aantal: geen sleutel.
    """
    uitkomst = {}
    for run in runs:
        aantal = _heel_getal(run.get("aantal_gemaakt"))
        if aantal is None:
            continue
        sleutel = _sleutel(run.get("productieordernr"), run.get("bewerkingsplaats"))
        uitkomst[sleutel] = uitkomst.get(sleutel, 0) + aantal
    return uitkomst


def gestopt_tekst(gemaakt, serie=None):
    """Status met aantal, bijv. '🟠 Gestopt 120/500' (zonder seriegrootte: '🟠 Gestopt 120')."""
    if gemaakt is None:
        return GESTOPT
    serie = _heel_getal(serie)
    if serie and serie > 0:
        return f"{GESTOPT} {gemaakt}/{serie}"
    return f"{GESTOPT} {gemaakt}"


def status_per_bewerking():
    """Geeft de planning terug met een extra kolom 'app_status'."""
    data, bijgewerkt = laad_gegevens("weekbezetting")
    if not data:
        return pd.DataFrame()

    planning = pd.DataFrame(data)

    # Na een storing elders hervat: de bewerking hangt onder de nieuwe machine
    kaart = _verplaatsingen()
    if kaart:
        planning["plaats"] = [
            verplaatste_plaats(order, plaats, kaart)
            for order, plaats in zip(planning["productienummer"], planning["plaats"])
        ]

    starts = _haal_tabel("order_starts")
    stilstanden = _stilstanden()
    storing_plaatsen, storing_machines = _nu_in_storing(stilstanden, "Storing")
    onderhoud_plaatsen, onderhoud_machines = _nu_in_storing(stilstanden, "Onderhoud")
    huidige_week = _huidige_week_code()
    afkeur = _haal_tabel("afkeur_registraties")

    # Welke bewerkingen zijn gereedgemeld?
    gereed = set()
    if not afkeur.empty and {"productieordernr", "bewerkingsplaats"} <= set(
        afkeur.columns
    ):
        if "gereed" in afkeur.columns:
            afkeur = afkeur[afkeur["gereed"] == True]
        gereed = {
            _sleutel(order, plaats)
            for order, plaats in zip(
                afkeur["productieordernr"], afkeur["bewerkingsplaats"]
            )
        }

    # Laatste start per bewerking: sleutel -> (gestopt_op, machine)
    # gestopt_op leeg = nog bezig; machine leeg = de bewerkingsplaats zelf
    laatste_stop = {}
    gemaakt = {}
    if not starts.empty and {
        "productieordernr",
        "bewerkingsplaats",
        "gestart_op",
    } <= set(starts.columns):
        # Runs van vóór een verwijderde gereedmelding met keuze "terug naar Gepland"
        # tellen niet mee voor de status (wel voor PCE en benutting)
        if "buiten_status" in starts.columns:
            starts = starts[starts["buiten_status"] != True]
        starts = starts.sort_values("gestart_op")
        if "aantal_gemaakt" in starts.columns:
            gemaakt = gemaakt_per_bewerking(
                starts[["productieordernr", "bewerkingsplaats", "aantal_gemaakt"]].to_dict("records")
            )
        if "gestopt_op" in starts.columns:
            gestopt = list(starts["gestopt_op"])
        else:
            gestopt = [None] * len(starts)
        if "machine" in starts.columns:
            machines = list(starts["machine"])
        else:
            machines = [None] * len(starts)
        # Omdat gesorteerd is op gestart_op, blijft de laatste start over
        for order, plaats, stop, machine in zip(
            starts["productieordernr"], starts["bewerkingsplaats"], gestopt, machines
        ):
            if _is_leeg(machine):
                machine = _plaats_netjes(plaats)
            else:
                machine = str(machine).strip()
            laatste_stop[_sleutel(order, plaats)] = (stop, machine)

    def machine_in_storing(machine):
        # Een bewerkingsplaats (bijv. FR002) of één machine (bijv. Sprint 65-2)
        return _plaats_netjes(machine) in storing_plaatsen or machine in storing_machines

    def machine_in_onderhoud(machine):
        return _plaats_netjes(machine) in onderhoud_plaatsen or machine in onderhoud_machines

    def bepaal(order, plaats, eerste_week):
        sleutel = _sleutel(order, plaats)
        plaats = _plaats_netjes(plaats)
        if sleutel in gereed:
            return GEREED
        if sleutel in laatste_stop:
            stop, machine = laatste_stop[sleutel]
            if _is_leeg(stop):
                # Draait: storing/onderhoud als de machine waarop hij draait nu stilstaat
                if machine_in_storing(machine):
                    return STORING
                if machine_in_onderhoud(machine):
                    return ONDERHOUD
                return IN_PRODUCTIE
            if plaats in storing_plaatsen:
                return STORING
            if plaats in onderhoud_plaatsen:
                return ONDERHOUD
            return GESTOPT
        if plaats in storing_plaatsen:
            return STORING
        if plaats in onderhoud_plaatsen:
            return ONDERHOUD
        week = max(str(eerste_week), huidige_week)  # achterstand = huidige week
        if _onderhoud_in_week(stilstanden, plaats, week):
            return ONDERHOUD
        return GEPLAND

    # Een bewerking houdt één status, op basis van de eerste geplande week
    if "week" in planning.columns:
        week_tekst = planning["week"].astype(str)
    else:
        week_tekst = pd.Series([huidige_week] * len(planning), index=planning.index)
    sleutels = [
        _sleutel(order, plaats)
        for order, plaats in zip(planning["productienummer"], planning["plaats"])
    ]
    eerste_week = {}
    for sleutel, week in zip(sleutels, week_tekst):
        if sleutel not in eerste_week or week < eerste_week[sleutel]:
            eerste_week[sleutel] = week

    status_van = {}
    for sleutel, order, plaats in zip(sleutels, planning["productienummer"], planning["plaats"]):
        if sleutel not in status_van:
            status_van[sleutel] = bepaal(order, plaats, eerste_week[sleutel])

    planning["app_status"] = [status_van[sleutel] for sleutel in sleutels]

    # Plekstatus (plattegrond): op de eerstvolgende niet gestarte bewerking van de order.
    # Alleen zichtbaar als die bewerking verder Gepland is; app_status zelf blijft Gepland.
    plek_van = {_order_netjes(o): plekstatus for o, plekstatus in plek_status_per_order(_plaatsingen()).items()}
    plek_status = {}
    if plek_van:
        start_volgend = planning["startVolgend"] if "startVolgend" in planning.columns else [""] * len(planning)
        open_bewerkingen = [
            (sleutel[0], sleutel, start, eerste_week[sleutel])
            for sleutel, start in zip(sleutels, start_volgend)
            if sleutel[0] in plek_van and sleutel not in laatste_stop and sleutel not in gereed
        ]
        for order, sleutel in volgende_bewerking(open_bewerkingen).items():
            if status_van[sleutel] == GEPLAND:
                plek_status[sleutel] = plek_van[order]
    planning["app_plek_status"] = [plek_status.get(sleutel, "") for sleutel in sleutels]

    # Gestopt: met het aantal gemaakt erbij (bijv. 'Gestopt 120/500'); app_status blijft
    # gewoon GESTOPT, zodat tellen en filteren hetzelfde blijft.
    serie_van = {}
    if "seriegrootte" in planning.columns:
        for sleutel, serie in zip(sleutels, planning["seriegrootte"]):
            serie = _heel_getal(serie)
            if serie and serie > serie_van.get(sleutel, 0):
                serie_van[sleutel] = serie
    planning["app_status_tekst"] = [
        gestopt_tekst(gemaakt.get(sleutel), serie_van.get(sleutel))
        if status_van[sleutel] == GESTOPT
        else plek_status.get(sleutel) or status_van[sleutel]
        for sleutel in sleutels
    ]
    return planning


def _belangrijkste_status(planning, kolom):
    """Geeft per waarde in 'kolom' de belangrijkste status terug."""
    uitkomst = {}
    for waarde, groep in planning.groupby(kolom):
        statussen = set(groep["app_status"])
        for status in STATUS_VOLGORDE:
            if status in statussen:
                uitkomst[str(waarde).strip()] = status
                break
    return uitkomst


def status_tekst_per_artikel(planning):
    """
    Per artikelnummer de belangrijkste status als tekst. Is dat Gestopt, dan met het
    aantal gemaakt van een gestopte bewerking (bijv. 'Gestopt 120/500'); zijn er meer
    gestopte bewerkingen, dan erachter '+1', '+2', ...
    """
    uitkomst = _belangrijkste_status(planning, "artikel")
    if "app_status_tekst" not in planning.columns:
        return uitkomst
    gestopt = planning[planning["app_status"] == GESTOPT]
    for artikel, groep in gestopt.groupby("artikel"):
        artikel = str(artikel).strip()
        if uitkomst.get(artikel) != GESTOPT:
            continue
        per_bewerking = groep.drop_duplicates(["productienummer", "plaats"])
        teksten = list(per_bewerking["app_status_tekst"])
        met_aantal = [t for t in teksten if t != GESTOPT]
        tekst = met_aantal[0] if met_aantal else GESTOPT
        if len(teksten) > 1:
            tekst += f" +{len(teksten) - 1}"
        uitkomst[artikel] = tekst
    return uitkomst


def status_per_artikel():
    """Geeft per artikelnummer de belangrijkste status terug (Gestopt met het aantal gemaakt)."""
    planning = status_per_bewerking()
    if planning.empty:
        return {}
    return status_tekst_per_artikel(planning)


def status_per_order():
    """Geeft per productieordernummer de belangrijkste status terug."""
    planning = status_per_bewerking()
    if planning.empty:
        return {}
    return _belangrijkste_status(planning, "productienummer")

# ---------------- Overgeslagen stappen in de planning ----------------

def _regels(naam):
    """Tabel als lijst met woordenboeken; lege vakjes (NaN) worden None."""
    tabel = _haal_tabel(naam)
    if tabel.empty:
        return []
    return tabel.astype(object).where(tabel.notna(), None).to_dict("records")


def overgeslagen_in_planning(planning):
    """
    Overgeslagen stappen per productieorder in de planning: {order: [plaatsen]}.
    Snel: gebruikt dezelfde (onthouden) tabellen als de status en alleen de orders in de
    planning. De regel 'productie gereed in Bemet' telt hier niet mee: zo'n order staat
    (bijna) nooit meer in de planning, en de orderhistorie ophalen kost veel tijd.
    """
    from utils.overgeslagen import _basis, bereken_overgeslagen, overgeslagen_per_order, voeg_routes_samen

    if planning is None or planning.empty:
        return {}
    orders = {_basis(nr) for nr in planning["productienummer"]}
    starts = [s for s in _regels("order_starts") if _basis(s.get("productieordernr")) in orders]
    if not starts:
        return {}
    registraties = [
        r for r in _regels("afkeur_registraties")
        if r.get("gereed") is True and _basis(r.get("productieordernr")) in orders
    ]
    routes, _ = laad_gegevens("routes")
    weekbezetting, _ = laad_gegevens("weekbezetting")
    routes = voeg_routes_samen(
        [r for r in routes or [] if _basis(r.get("po")) in orders], weekbezetting
    )
    bevindingen = bereken_overgeslagen(routes, starts, registraties, {}, _lokale_tijd)
    return overgeslagen_per_order(bevindingen)


# ---------------- Status per machine (plattegrond op het Dashboard) ----------------

def _gereed_sleutels(afkeur):
    """Sleutels (order, plaats) van de gereedgemelde bewerkingen uit afkeur_registraties."""
    if afkeur.empty or not {"productieordernr", "bewerkingsplaats"} <= set(afkeur.columns):
        return set()
    if "gereed" in afkeur.columns:
        afkeur = afkeur[afkeur["gereed"] == True]
    return {_sleutel(o, p) for o, p in zip(afkeur["productieordernr"], afkeur["bewerkingsplaats"])}


def _machine_van_start(rij):
    """Machine van een start: de machinenaam bij DR0042/DR0043, anders de bewerkingsplaats."""
    machine = rij.get("machine")
    return _plaats_netjes(rij.get("bewerkingsplaats")) if _is_leeg(machine) else str(machine).strip()


def toestand_per_machine(sleutels, starts, gereed, storing, onderhoud):
    """
    Status van machines voor de plattegrond (zelfde volgorde als de lamp in de planning):
    storing > onderhoud > in productie > gestopt > niets.
    sleutels: machine_sleutel per machine (machinenaam bij DR0042/DR0043, anders de plaats);
    starts: regels uit order_starts; gereed: set (order, plaats); storing/onderhoud: (plaatsen, machines)
    zoals _nu_in_storing ze geeft.
    Geeft sleutel -> {"status": STORING/ONDERHOUD/IN_PRODUCTIE/GESTOPT/"", "orders": [start-regels]};
    orders = de lopende orders, of bij Gestopt de laatst gestopte order.
    """
    starts = [r for r in starts if r.get("buiten_status") is not True and not _is_leeg(r.get("gestart_op"))]
    starts.sort(key=lambda r: str(r.get("gestart_op")))
    laatste_per_bewerking = {}
    for r in starts:
        laatste_per_bewerking[_sleutel(r.get("productieordernr"), r.get("bewerkingsplaats"))] = r
    laatste = {}
    for r in laatste_per_bewerking.values():
        laatste.setdefault(_machine_van_start(r), []).append(r)

    uitkomst = {}
    for sleutel in sleutels:
        regels = [r for r in laatste.get(sleutel, [])
                  if _sleutel(r.get("productieordernr"), r.get("bewerkingsplaats")) not in gereed]
        lopend = [r for r in regels if _is_leeg(r.get("gestopt_op"))]
        gestopt = sorted((r for r in regels if not _is_leeg(r.get("gestopt_op"))),
                         key=lambda r: str(r.get("gestopt_op")))
        plaats = _plaats_netjes(sleutel)
        if plaats in storing[0] or sleutel in storing[1]:
            status = STORING
        elif plaats in onderhoud[0] or sleutel in onderhoud[1]:
            status = ONDERHOUD
        elif lopend:
            status = IN_PRODUCTIE
        elif gestopt:
            status = GESTOPT
        else:
            status = ""
        uitkomst[sleutel] = {"status": status, "orders": lopend or gestopt[-1:]}
    return uitkomst


def uit_planning(starts, planning, kaart=None):
    """
    Bewerkingen die in de app nog open staan (gestart of gestopt, niet gereedgemeld), maar niet
    meer in de planning (weekbezetting uit Bemet) staan: die horen niet meer onder de machine.
    - gestopt: de bewerking (order + plaats) staat niet meer in de planning;
    - nooit gestopt: pas als de hele order uit de planning is (hij zou nog echt kunnen lopen).
    planning: regels met productienummer en plaats (leeg = niets bekend, dan geen enkele);
    kaart: verplaatsingen, zie verplaatsing_kaart. Geeft een set (order, plaats).
    """
    gepland = set()
    for r in planning or []:
        order, plaats = r.get("productienummer"), r.get("plaats")
        gepland |= {_sleutel(order, plaats), _sleutel(order, verplaatste_plaats(order, plaats, kaart or {}))}
    if not gepland:
        return set()
    orders = {order for order, _plaats in gepland}
    laatste = {}
    for r in sorted(starts, key=lambda r: str(r.get("gestart_op") or "")):
        if r.get("buiten_status") is not True:
            laatste[_sleutel(r.get("productieordernr"), r.get("bewerkingsplaats"))] = r
    return {
        sleutel for sleutel, r in laatste.items()
        if (sleutel[0] not in orders if _is_leeg(r.get("gestopt_op")) else sleutel not in gepland)
    }


def nooit_gestopt(starts, planning):
    """Runs zonder stoptijd waarvan de hele order niet meer in de planning staat, oudste eerst
    (planning leeg = niets bekend: geen enkele)."""
    orders = {_order_netjes(r.get("productienummer")) for r in planning or []}
    if not orders:
        return []
    open_runs = [
        r for r in starts
        if _is_leeg(r.get("gestopt_op")) and not _is_leeg(r.get("gestart_op"))
        and _order_netjes(r.get("productieordernr")) not in orders
    ]
    return sorted(open_runs, key=lambda r: str(r.get("gestart_op")))


def open_runs_uit_planning():
    """nooit_gestopt met de (onthouden) gegevens uit Supabase, voor het lijstje van de beheerder."""
    starts = _haal_tabel("order_starts")
    planning, _ = laad_gegevens("weekbezetting")
    return nooit_gestopt(starts.to_dict("records") if not starts.empty else [], planning)


def machine_toestand(sleutels):
    """toestand_per_machine met de gegevens uit Supabase (onthouden, zie _haal_tabel)."""
    starts = _haal_tabel("order_starts")
    starts = starts.to_dict("records") if not starts.empty else []
    planning, _ = laad_gegevens("weekbezetting")
    stilstanden = _stilstanden()
    return toestand_per_machine(
        sleutels,
        starts,
        _gereed_sleutels(_haal_tabel("afkeur_registraties")) | uit_planning(starts, planning, _verplaatsingen()),
        _nu_in_storing(stilstanden, "Storing"),
        _nu_in_storing(stilstanden, "Onderhoud"),
    )
