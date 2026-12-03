# Een kleine nep-Supabase voor rooktests van pagina's (nooit de echte database).
import itertools


class _Antwoord:
    def __init__(self, data):
        self.data = data
        self.count = len(data or [])


class _Query:
    def __init__(self, db, naam):
        self.db, self.naam = db, naam
        self.filters, self.actie, self.waarden = [], "select", None

    def select(self, *_args, **_kw):
        return self

    def order(self, *_args, **_kw):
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

    def in_(self, kolom, waarden):
        waarden = {str(w) for w in waarden}
        self.filters.append(lambda r: str(r.get(kolom)) in waarden)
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
            if self.naam == "order_starts" and rij.get("gestopt_op") is None:
                for ander in rijen:
                    if ander.get("machine") == rij.get("machine") and ander.get("gestopt_op") is None:
                        fout = Exception("dubbel")
                        fout.code = "23505"
                        raise fout
            rijen.append(rij)
            return _Antwoord([rij])
        gevonden = [r for r in rijen if all(f(r) for f in self.filters)]
        if self.actie == "update":
            for r in gevonden:
                r.update(self.waarden)
        elif self.actie == "delete":
            self.db.tabellen[self.naam] = [r for r in rijen if r not in gevonden]
        return _Antwoord([dict(r) for r in gevonden])


class _Opslag:
    def from_(self, _bucket):
        return self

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
