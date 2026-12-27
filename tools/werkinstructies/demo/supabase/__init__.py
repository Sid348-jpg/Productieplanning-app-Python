"""Nep-Supabase in het geheugen voor de demo-app (nooit de echte database).
Gegevens: demo/kern.py plus elk bestand demo/extra_*.py met een functie tabellen()."""
import importlib
import itertools
import os
import pathlib
import types

GEBRUIKER = os.environ.get("DEMO_GEBRUIKER", "beheerder@voorbeeld.nl")
_PLAATJE = "data:image/gif;base64,R0lGODlhAQABAIAAAMLCwgAAACH5BAAAAAAALAAAAAABAAEAAAICRAEAOw=="


class _Antwoord:
    def __init__(self, data, aantal=None):
        self.data, self.count = data, len(data or []) if aantal is None else aantal


def _gelijk(a, b):
    return a is b if isinstance(b, bool) or isinstance(a, bool) else str(a) == str(b)


class _Vraag:
    def __init__(self, db, naam):
        self.db, self.naam, self.filters, self.actie, self.waarden = db, naam, [], "select", None
        self.volgorde, self.stuk, self.conflict = [], None, None

    def _f(self, test):
        self.filters.append(test)
        return self

    def select(self, *_a, **_k): return self
    def eq(self, k, w): return self._f(lambda r: _gelijk(r.get(k), w))
    def neq(self, k, w): return self._f(lambda r: not _gelijk(r.get(k), w))
    def is_(self, k, w): return self._f(lambda r: r.get(k) is None)
    def in_(self, k, ws): return self._f(lambda r: str(r.get(k)) in {str(w) for w in ws})
    def gte(self, k, w): return self._f(lambda r: str(r.get(k) or "") >= str(w))
    def gt(self, k, w): return self._f(lambda r: str(r.get(k) or "") > str(w))
    def lte(self, k, w): return self._f(lambda r: str(r.get(k) or "") <= str(w))
    def lt(self, k, w): return self._f(lambda r: str(r.get(k) or "") < str(w))
    def like(self, k, p): return self._f(lambda r: str(r.get(k) or "").startswith(p.rstrip("%")))
    ilike = like

    @property
    def not_(self):
        zelf = self
        return types.SimpleNamespace(is_=lambda k, w: zelf._f(lambda r: r.get(k) is not None))

    def or_(self, *_a): return self

    def order(self, k, desc=False, **_k):
        self.volgorde.append((k, desc))
        return self

    def range(self, van, tot):
        self.stuk = (van, tot + 1)
        return self

    def limit(self, n):
        self.stuk = (0, n)
        return self

    def _zet(self, actie, waarden, conflict=None):
        self.actie, self.waarden, self.conflict = actie, waarden, conflict
        return self

    def insert(self, w, **_k): return self._zet("insert", w)
    def update(self, w, **_k): return self._zet("update", w)
    def upsert(self, w, on_conflict=None, **_k): return self._zet("upsert", w, on_conflict)
    def delete(self, **_k): return self._zet("delete", None)

    def execute(self):
        rijen = self.db.tabellen.setdefault(self.naam, [])
        if self.actie in ("insert", "upsert"):
            uit = []
            for w in self.waarden if isinstance(self.waarden, list) else [self.waarden]:
                sleutels = [s.strip() for s in (self.conflict or "").split(",") if s.strip()]
                oud = next((r for r in rijen if sleutels and all(r.get(s) == w.get(s) for s in sleutels)), None)
                if oud:
                    oud.update(w)
                else:
                    oud = {"id": next(self.db.teller), **w}
                    rijen.append(oud)
                uit.append(dict(oud))
            return _Antwoord(uit)
        raak = [r for r in rijen if all(f(r) for f in self.filters)]
        if self.actie == "update":
            for r in raak:
                r.update(self.waarden)
        elif self.actie == "delete":
            self.db.tabellen[self.naam] = [r for r in rijen if r not in raak]
        for k, omlaag in reversed(self.volgorde):
            raak = sorted(raak, key=lambda r: (r.get(k) is not None, r.get(k) if isinstance(r.get(k), (int, float)) else 0, str(r.get(k))), reverse=omlaag)
        aantal = len(raak)
        if self.stuk:
            raak = raak[self.stuk[0]:self.stuk[1]]
        return _Antwoord([dict(r) for r in raak], aantal)


class _Opslag:
    def from_(self, _b): return self
    def upload(self, pad, *_a, **_k): return {"path": pad}
    def remove(self, _p): return []
    def download(self, _p): return b""
    def list(self, *_a, **_k): return []
    def create_signed_url(self, *_a, **_k): return {"signedURL": _PLAATJE, "signedUrl": _PLAATJE}


class _Obj(types.SimpleNamespace):
    pass


class _Auth:
    def __init__(self):
        self.admin = _Obj(create_user=lambda g: _Obj(user=_Obj(id="demo-nieuw", email=g.get("email"))),
                          update_user_by_id=lambda *_a: None, list_users=lambda *a, **k: [])

    def refresh_session(self, *_a):
        gebruiker = _Obj(email=GEBRUIKER, id="demo", user_metadata={})
        return _Obj(user=gebruiker, session=_Obj(refresh_token="demo", access_token="demo", expires_at=9e9, user=gebruiker))

    def sign_in_with_password(self, *_a): return self.refresh_session()
    def set_session(self, *_a): return self.refresh_session()
    def get_user(self, *_a): return self.refresh_session()
    def get_session(self): return self.refresh_session().session
    def update_user(self, *_a): return self.refresh_session()
    def sign_out(self, *_a, **_k): return None


_TABELLEN = None


def _laad():
    global _TABELLEN
    if _TABELLEN is None:
        map_ = pathlib.Path(__file__).resolve().parent.parent
        _TABELLEN = {}
        for naam in ["kern"] + sorted(p.stem for p in map_.glob("extra_*.py")):
            for tabel, rijen in importlib.import_module(naam).tabellen().items():
                _TABELLEN.setdefault(tabel, []).extend(rijen)
    return _TABELLEN


class Client:
    teller = itertools.count(100000)

    def __init__(self):
        self.tabellen, self.auth, self.storage = _laad(), _Auth(), _Opslag()

    def table(self, naam): return _Vraag(self, naam)
    from_ = table

    def rpc(self, _naam, _p=None): return types.SimpleNamespace(execute=lambda: _Antwoord([]))


class ClientOptions:
    def __init__(self, **_k): pass


def create_client(*_a, **_k):
    return Client()


class AuthApiError(Exception):
    pass
