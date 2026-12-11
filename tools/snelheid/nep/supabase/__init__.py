# Nep-Supabase voor de snelheidstest: geen echte database, wel een vertraging per vraag
# zoals over internet. Elke vraag wordt gelogd, zodat je kunt tellen hoeveel vragen een
# pagina stelt. De orderhistorie heeft (net als de echte) ongeveer 8.600 regels, zodat het
# ophalen in stukken van 1000 meetelt. Alleen verzonnen voorbeeldgegevens.
import os
import time

VERTRAGING = float(os.environ.get("NEP_VERTRAGING", "0.1"))
LOG = os.environ.get("NEP_LOG", "vragen.log")
ORDERHISTORIE_REGELS = 8600


class _Antwoord:
    def __init__(self, data):
        self.data = data
        self.count = len(data)


class _Vraag:
    def __init__(self, tabel):
        self.tabel = tabel
        self.van = 0

    def __getattr__(self, naam):
        return lambda *a, **k: self

    def range(self, van, tot):
        self.van = van
        return self

    def execute(self):
        time.sleep(VERTRAGING)
        with open(LOG, "a") as f:
            f.write(f"{time.time():.3f} {self.tabel}\n")
        if self.tabel == "orderhistorie":
            aantal = max(0, min(1000, ORDERHISTORIE_REGELS - self.van))
            return _Antwoord([
                {"productienummer": f"VB{self.van + i}", "inproductiedatum": None,
                 "productie_gereed": None}
                for i in range(aantal)
            ])
        if self.tabel == "gegevens":
            return _Antwoord([{"data": [], "bijgewerkt": "2026-01-01T00:00:00+00:00"}])
        return _Antwoord([])


class _Obj:
    def __init__(self, **k):
        self.__dict__.update(k)


class _Auth:
    def refresh_session(self, _token):
        gebruiker = _Obj(email=os.environ.get("NEP_GEBRUIKER", "beheerder@voorbeeld.nl"))
        return _Obj(user=gebruiker, session=_Obj(refresh_token="nep-token", user=gebruiker))

    def sign_in_with_password(self, _gegevens):
        return self.refresh_session(None)

    def sign_out(self, *a, **k):
        pass

    def get_session(self):
        return None


class _Storage:
    def from_(self, *a):
        return _Vraag("storage")


class Client:
    def __init__(self):
        self.auth = _Auth()
        self.storage = _Storage()

    def table(self, naam):
        return _Vraag(naam)

    def from_(self, naam):
        return _Vraag(naam)

    def rpc(self, *a, **k):
        return _Vraag("rpc")


class ClientOptions:
    def __init__(self, **k):
        pass


def create_client(_url, _key, options=None):
    return Client()
