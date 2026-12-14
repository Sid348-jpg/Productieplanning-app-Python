"""Inlog bijhouden: verversen, het cookie-token gelijk houden en meerdere tabbladen
(zonder echte database)."""

from utils.inlog import (
    BEWAAR_SECONDEN,
    MARGE_SECONDEN,
    TokenKetting,
    geldige_sessie,
    inlog_bijhouden,
    moet_verversen,
)

LANG_GELDIG = 9_999_999_999


class _Obj:
    def __init__(self, **k):
        self.__dict__.update(k)


class _Supabase:
    """Nep-Supabase: elk verversingstoken werkt maar één keer, zoals bij de echte."""

    def __init__(self):
        self.teller = 1
        self.gebruikt = set()

    def ververs(self, token):
        if token in self.gebruikt:
            raise RuntimeError("Invalid Refresh Token: Already Used")
        self.gebruikt.add(token)
        self.teller += 1
        return _Obj(
            refresh_token=f"token-{self.teller}",
            access_token=f"toegang-{self.teller}",
            expires_at=LANG_GELDIG,
        )


class _Auth:
    def __init__(self, server, verloopt_op, token="token-1"):
        self.server = server
        self.sessie = _Obj(expires_at=verloopt_op, refresh_token=token, access_token="toegang-1")
        self.ververst = 0
        self.overgenomen = 0

    def get_session(self):
        return self.sessie

    def refresh_session(self, token=None):
        self.ververst += 1
        self.sessie = self.server.ververs(token or self.sessie.refresh_token)
        return _Obj(session=self.sessie)

    def set_session(self, toegang, token):
        self.overgenomen += 1
        self.sessie = _Obj(expires_at=LANG_GELDIG, refresh_token=token, access_token=toegang)


def _client(verloopt_op, token="token-1", server=None):
    return _Obj(auth=_Auth(server or _Supabase(), verloopt_op, token))


def test_moet_verversen():
    assert moet_verversen(None, 1000)
    assert moet_verversen(1000 + MARGE_SECONDEN - 1, 1000)
    assert not moet_verversen(1000 + MARGE_SECONDEN + 1, 1000)


def test_bijna_verlopen_ververst_en_zet_nieuw_token_in_cookie():
    sb = _client(verloopt_op=0)
    state = {"onthouden": True, "cookie_token": "token-1"}
    inlog_bijhouden(sb, state, TokenKetting())
    assert sb.auth.ververst == 1
    assert state["nieuw_token"] == "token-2"


def test_geldig_token_dat_al_in_cookie_staat_doet_niets():
    sb = _client(verloopt_op=LANG_GELDIG)
    state = {"onthouden": True, "cookie_token": "token-1"}
    inlog_bijhouden(sb, state, TokenKetting())
    assert sb.auth.ververst == 0
    assert "nieuw_token" not in state


def test_zonder_ingelogd_blijven_geen_cookie():
    sb = _client(verloopt_op=0)
    state = {"onthouden": False, "cookie_token": None}
    inlog_bijhouden(sb, state, TokenKetting())
    assert sb.auth.ververst == 1
    assert "nieuw_token" not in state


def test_fout_bij_verversen_laat_alles_staan():
    sb = _client(verloopt_op=0)

    def kapot(token=None):
        raise RuntimeError("geen netwerk")

    sb.auth.refresh_session = kapot
    state = {"onthouden": True, "cookie_token": "token-1"}
    inlog_bijhouden(sb, state, TokenKetting())
    assert "nieuw_token" not in state


def test_twee_tabbladen_met_hetzelfde_token_blijven_ingelogd():
    # Beide tabbladen hebben token-1; het eerste ververst, het tweede neemt dat over
    server, ketting = _Supabase(), TokenKetting()
    tab_a = _client(verloopt_op=0, server=server)
    tab_b = _client(verloopt_op=0, server=server)
    state_a = {"onthouden": True, "cookie_token": "token-1"}
    state_b = {"onthouden": True, "cookie_token": "token-1"}
    inlog_bijhouden(tab_a, state_a, ketting)
    inlog_bijhouden(tab_b, state_b, ketting)
    assert tab_b.auth.ververst == 0 and tab_b.auth.overgenomen == 1
    assert state_a["nieuw_token"] == state_b["nieuw_token"] == "token-2"


def test_nieuwe_sessie_met_oud_cookie_neemt_nieuwste_sessie_over():
    # Het cookie kreeg het nieuwe token niet (onderdeel niet geladen): het oude werkt toch
    server, ketting = _Supabase(), TokenKetting()
    eerste = _client(verloopt_op=0, server=server)
    geldige_sessie(eerste, "token-1", ketting, nu=1000)
    nieuw = _client(verloopt_op=0, server=server)
    sessie = geldige_sessie(nieuw, "token-1", ketting, nu=1000)
    assert sessie.refresh_token == "token-2"
    assert nieuw.auth.ververst == 0


def test_overgenomen_sessie_bijna_verlopen_ververst_met_nieuwste_token():
    server, ketting = _Supabase(), TokenKetting()
    ketting.onthoud("token-1", _Obj(refresh_token="token-2", access_token="x", expires_at=0), 1000)
    sb = _client(verloopt_op=0, server=server)
    geldige_sessie(sb, "token-1", ketting, nu=1000)
    assert "token-2" in server.gebruikt and "token-1" not in server.gebruikt


def test_ketting_vergeet_oude_tokens():
    ketting = TokenKetting()
    sessie = _Obj(refresh_token="token-2", access_token="x", expires_at=LANG_GELDIG)
    ketting.onthoud("token-1", sessie, 1000)
    assert ketting.nieuwste("token-1", 1000) is sessie
    assert ketting.nieuwste("token-1", 1000 + BEWAAR_SECONDEN + 1) is None
    assert ketting.nieuwste("onbekend", 1000) is None
