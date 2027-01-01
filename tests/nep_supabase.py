# Een kleine nep-Supabase voor rooktests van pagina's (nooit de echte database).
import itertools
import re
from pathlib import Path

MAX_REGELS = 1000  # net als Supabase: nooit meer regels per vraag


# Machines waarop meerdere orders tegelijk mogen lopen: uit de SQL van de index een_order_per_machine
_INDEX_SQL = Path(__file__).parents[1] / "sql" / "2026-12-wassen-meerdere-orders.sql"
MEERDERE_ORDERS = set(re.findall(
    r"'(\w+)'", re.search(r"array\[(.*?)\]", _INDEX_SQL.read_text(encoding="utf-8"), re.S).group(1)
))


class _Antwoord:
    def __init__(self, data):
        self.data = data
        self.count = len(data or [])


def _sorteer(waarde):
    """Getallen op waarde, de rest als tekst (hoofdletters tellen niet, zoals in de database)."""
    getal = isinstance(waarde, (int, float))
    return (not getal, waarde if getal else str(waarde or "").lower())


class _RpcAntwoord:
    def __init__(self, data):
        self.data = data

    def execute(self):
        return self


class _Query:
    def __init__(self, db, naam):
        self.db, self.naam = db, naam
        self.filters, self.actie, self.waarden = [], "select", None
        self.volgorde, self.stuk = [], (0, MAX_REGELS - 1)

    def select(self, *_args, **_kw):
        return self

    def order(self, kolom, desc=False, **_kw):
        self.volgorde.append((kolom, desc))
        return self

    def range(self, van, tot):
        self.stuk = (van, tot)
        return self

    def limit(self, *_args, **_kw):
        return self

    def eq(self, kolom, waarde):
        self.filters.append(lambda r: str(r.get(kolom)) == str(waarde)
                            if not isinstance(waarde, bool) else r.get(kolom) is waarde)
        return self

    def is_(self, kolom, _null):
        self.filters.append(lambda r: r.get(kolom) is None)
        return self

    def gte(self, kolom, waarde):
        self.filters.append(lambda r: str(r.get(kolom) or "") >= str(waarde))
        return self

    def neq(self, kolom, waarde):
        self.filters.append(lambda r: str(r.get(kolom)) != str(waarde))
        return self

    def in_(self, kolom, waarden):
        waarden = {str(w) for w in waarden}
        self.filters.append(lambda r: str(r.get(kolom)) in waarden)
        return self

    def like(self, kolom, patroon):
        begin = patroon.rstrip("%")  # alleen 'begint met' (bv. 'GEREED-%') nagebootst
        self.filters.append(lambda r: str(r.get(kolom) or "").startswith(begin))
        return self

    def or_(self, _filter):
        return self  # alleen gebruikt bij de mail; in de rooktest niet nagebootst

    def upsert(self, rij, on_conflict=None, **_kw):
        self.actie, self.waarden, self.on_conflict = "upsert", rij, on_conflict
        return self

    def insert(self, rij):
        self.actie, self.waarden = "insert", rij
        return self

    def update(self, velden):
        self.actie, self.waarden = "update", velden
        return self

    def delete(self):
        self.actie = "delete"
        return self

    def execute(self):
        rijen = self.db.tabellen.setdefault(self.naam, [])
        if self.actie == "insert" and isinstance(self.waarden, list):
            nieuw = [dict(w, id=next(self.db.teller)) for w in self.waarden]
            rijen.extend(nieuw)
            return _Antwoord(nieuw)
        if self.actie == "insert":
            rij = dict(self.waarden, id=next(self.db.teller))
            if (self.naam == "order_starts" and rij.get("gestopt_op") is None
                    and rij.get("machine") not in MEERDERE_ORDERS):
                for ander in rijen:
                    if ander.get("machine") == rij.get("machine") and ander.get("gestopt_op") is None:
                        fout = Exception("dubbel")
                        fout.code = "23505"
                        raise fout
            rijen.append(rij)
            return _Antwoord([rij])
        if self.actie == "upsert" and isinstance(self.waarden, list):
            for w in self.waarden:
                nep = _Query(self.db, self.naam)
                nep.actie, nep.waarden, nep.on_conflict = "upsert", w, self.on_conflict
                nep.execute()
            return _Antwoord([dict(w) for w in self.waarden])
        if self.actie == "upsert":
            sleutels = (self.on_conflict or ("machine" if "machine" in self.waarden else "id")).split(",")
            for r in rijen:
                if all(r.get(k) == self.waarden.get(k) for k in sleutels):
                    r.update(self.waarden)
                    return _Antwoord([dict(r)])
            rijen.append(dict(self.waarden))
            return _Antwoord([dict(self.waarden)])
        gevonden = [r for r in rijen if all(f(r) for f in self.filters)]
        if self.actie == "update":
            for r in gevonden:
                r.update(self.waarden)
        elif self.actie == "delete":
            self.db.tabellen[self.naam] = [r for r in rijen if r not in gevonden]
        else:
            for kolom, desc in reversed(self.volgorde):
                gevonden.sort(key=lambda r: (r.get(kolom) is None, _sorteer(r.get(kolom))), reverse=desc)
            van, tot = self.stuk
            self.db.vragen = getattr(self.db, "vragen", []) + [self.naam]
            gevonden = gevonden[van:min(tot + 1, van + MAX_REGELS)]
        return _Antwoord([dict(r) for r in gevonden])


class _Opslag:
    def from_(self, _bucket):
        return self

    def upload(self, pad, _inhoud, _opties=None):
        return {"path": pad}

    def remove(self, _paden):
        return []

    def create_signed_url(self, _pad, _tijd):
        return {"signedURL": "https://example.invalid/bestand"}


class NepSupabase:
    def __init__(self, tabellen):
        self.tabellen = tabellen
        self.teller = itertools.count(1000)
        self.storage = _Opslag()

    def table(self, naam):
        return _Query(self, naam)

    def rpc(self, naam, parameters):
        """Nagebootste databasefuncties (zie sql/2026-12-wekelijks-onderhoud.sql)."""
        self.aanroepen = getattr(self, "aanroepen", []) + [(naam, parameters)]
        if naam == "herplaats_bak":  # sql/2026-12-bakken-en-status-herstellen.sql
            bakken = self.tabellen["verspaning_dragers"]
            bak = next((b for b in bakken if b["id"] == parameters["p_id"] and not b.get("weggehaald_op")), None)
            if bak is None:
                return _RpcAntwoord(False)
            bak["weggehaald_op"] = "2026-12-04T10:00:00+00:00"
            if parameters["p_locatie"]:
                bakken.append({**bak, "id": next(self.teller), "locatie": parameters["p_locatie"],
                               "aantal": parameters["p_aantal"], "weggehaald_op": None})
            return _RpcAntwoord(True)
        if naam == "zet_vergeten_bak":  # sql/2026-12-bak-neerzetten-vergeten.sql
            weg = "gemeld als al weg: a@b.nl" if parameters["p_al_weg"] else None
            self.tabellen["verspaning_dragers"].append({
                "id": next(self.teller), "locatie": parameters["p_locatie"], "soort": "bak",
                "artikelnummer": parameters["p_artikel"], "po_nummer": parameters["p_po_nummer"],
                "aantal": parameters["p_aantal"], "bijgewerkt": "2099-01-01T00:00:00+00:00",
                "weggehaald_op": weg and "2099-01-01T00:00:00+00:00", "weggehaald_door": weg})
            return _RpcAntwoord(True)
        if naam == "zet_bewerking_op_gepland":
            runs = [r for r in self.tabellen["order_starts"] if r["id"] in parameters["p_ids"]]
            for r in runs:
                r["buiten_status"] = True
            return _RpcAntwoord(len(runs))
        controles = self.tabellen.setdefault("onderhoud_controles", [])
        controle = next(c for c in controles if c["id"] == parameters["p_controle"])
        if naam == "onderhoud_rood_melden":
            storing = {"id": next(self.teller), "status": "Open", "machine": controle["machine"]}
            self.tabellen.setdefault("storingen", []).append(storing)
            controle["storing_id"] = storing["id"]
            return _RpcAntwoord(storing["id"])
        if naam == "onderhoud_monteur_ingezet":
            controle["monteur_ingezet_door"] = parameters["p_naam"]
            controle["monteur_ingezet_op"] = "2026-12-04T10:00:00+00:00"
            return _RpcAntwoord(None)
        raise ValueError(naam)
