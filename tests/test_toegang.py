from utils.toegang import email_lijst, heeft_toegang

BEHEERDER = "beheerder@voorbeeld.nl"


def test_beheerder_heeft_toegang_ook_met_hoofdletters():
    assert heeft_toegang("Beheerder@Voorbeeld.nl", BEHEERDER)


def test_extra_adressen_als_lijst_of_tekst():
    assert heeft_toegang("collega@voorbeeld.nl", BEHEERDER, ["collega@voorbeeld.nl"])
    assert heeft_toegang("collega@voorbeeld.nl", BEHEERDER, "a@x.nl, Collega@voorbeeld.nl")


def test_anderen_geen_toegang():
    assert not heeft_toegang("iemand@voorbeeld.nl", BEHEERDER, ["collega@voorbeeld.nl"])
    assert not heeft_toegang("", BEHEERDER)
    assert not heeft_toegang(None, BEHEERDER)


def test_email_lijst():
    assert email_lijst(" A@x.nl ,b@x.nl,") == {"a@x.nl", "b@x.nl"}
    assert email_lijst(None) == set()
