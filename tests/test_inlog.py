"""Inlog bijhouden: verversen en het cookie-token gelijk houden (zonder echte database)."""

from utils.inlog import MARGE_SECONDEN, inlog_bijhouden, moet_verversen


class _Obj:
    def __init__(self, **k):
        self.__dict__.update(k)


class _Auth:
    def __init__(self, verloopt_op, token="token-1"):
        self.sessie = _Obj(expires_at=verloopt_op, refresh_token=token)
        self.ververst = 0

    def get_session(self):
        return self.sessie

    def refresh_session(self):
        self.ververst += 1
        self.sessie = _Obj(expires_at=9_999_999_999, refresh_token=f"token-{self.ververst + 1}")
        return _Obj(session=self.sessie)


def _client(verloopt_op, token="token-1"):
    return _Obj(auth=_Auth(verloopt_op, token))


def test_moet_verversen():
    assert moet_verversen(None, 1000)
    assert moet_verversen(1000 + MARGE_SECONDEN - 1, 1000)
    assert not moet_verversen(1000 + MARGE_SECONDEN + 1, 1000)


def test_bijna_verlopen_ververst_en_zet_nieuw_token_in_cookie():
    sb = _client(verloopt_op=0)
    state = {"onthouden": True, "cookie_token": "token-1"}
    inlog_bijhouden(sb, state)
    assert sb.auth.ververst == 1
    assert state["nieuw_token"] == "token-2"


def test_geldig_token_dat_al_in_cookie_staat_doet_niets():
    sb = _client(verloopt_op=9_999_999_999)
    state = {"onthouden": True, "cookie_token": "token-1"}
    inlog_bijhouden(sb, state)
    assert sb.auth.ververst == 0
    assert "nieuw_token" not in state


def test_zonder_ingelogd_blijven_geen_cookie():
    sb = _client(verloopt_op=0)
    state = {"onthouden": False, "cookie_token": None}
    inlog_bijhouden(sb, state)
    assert sb.auth.ververst == 1
    assert "nieuw_token" not in state


def test_fout_bij_verversen_laat_alles_staan():
    sb = _client(verloopt_op=0)

    def kapot():
        raise RuntimeError("geen netwerk")

    sb.auth.refresh_session = kapot
    state = {"onthouden": True, "cookie_token": "token-1"}
    inlog_bijhouden(sb, state)
    assert "nieuw_token" not in state
