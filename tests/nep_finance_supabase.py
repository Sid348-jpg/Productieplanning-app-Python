# Een kleine nep-Supabase (in het geheugen) voor de tests van de finance-pagina's.
# Raakt nooit de echte database; alles is weg na het herladen van de pagina.


class _Antwoord:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, db, naam):
        self.db, self.naam = db, naam
        self.filters, self.actie, self.waarden = [], "select", None

    def select(self, *_args, **_kw):
        return self

    def order(self, *_args, **_kw):
        return self

    def range(self, *_args, **_kw):
        return self

    def eq(self, kolom, waarde):
        self.filters.append(lambda r: str(r.get(kolom)) == str(waarde))
        return self

    def upsert(self, rij, on_conflict=None):
        self.actie, self.waarden, self.sleutel = "upsert", rij, on_conflict
        return self

    def execute(self):
        if self.naam in self.db.ontbreekt:
            raise Exception(f"relation {self.naam} does not exist")
        rijen = self.db.tabellen.setdefault(self.naam, [])
        if self.actie == "upsert":
            rijen[:] = [r for r in rijen if r.get(self.sleutel) != self.waarden.get(self.sleutel)]
            rijen.append(dict(self.waarden))
            return _Antwoord([dict(self.waarden)])
        return _Antwoord([dict(r) for r in rijen if all(f(r) for f in self.filters)])


class NepSupabase:
    def __init__(self, tabellen=None, ontbreekt=()):
        self.tabellen = tabellen or {}
        self.ontbreekt = set(ontbreekt)

    def table(self, naam):
        return _Query(self, naam)
