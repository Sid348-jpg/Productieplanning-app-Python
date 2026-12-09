"""
Gegevens van een gereedschapdoosje uit een foto lezen (Claude, via de Anthropic API).

De API-sleutel staat in de secrets (ANTHROPIC_API_KEY). Het antwoord wordt omgezet naar
een vaste vorm; de rest van de app vult daarmee het formulier voor (de gebruiker
controleert het altijd). Zonder Streamlit, zodat de verwerking te testen is.
"""

import base64
import json
import re

import requests

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-haiku-5-5"  # snel en goedkoop; genoeg om een doosje te lezen

VRAAG = (
    "Dit is een foto van het doosje van een stuk gereedschap (wisselplaat, frees, boor, tap, "
    "...). Lees de tekst op het doosje en antwoord ALLEEN met JSON met deze velden "
    "(null als het er niet op staat, niets verzinnen): "
    '{"code": bestelnummer of typeaanduiding zoals op het doosje (bijv. "CNMG 120408-PM"), '
    '"omschrijving": korte omschrijving, "leverancier": merk of fabrikant, '
    '"soort": een van %s of null, '
    '"afmeting": afmetingen/radius/diameter als tekst, "kwaliteit": kwaliteit of coating, '
    '"is_wisselplaat": true of false, '
    '"snijkanten_per_plaat": aantal snijkanten per wisselplaat of null}.'
)


def maak_vraag(soorten):
    return VRAAG % json.dumps(list(soorten), ensure_ascii=False)


def kies_uit(opties, waarde):
    """De optie die gelijk is aan de waarde (hoofdletters en spaties maken niet uit), anders None."""
    schoon = re.sub(r"\s+", "", str(waarde or "")).lower()
    if not schoon:
        return None
    for optie in opties:
        if re.sub(r"\s+", "", str(optie)).lower() == schoon:
            return optie
    return None


def _tekst(waarde):
    tekst = str(waarde).strip() if waarde is not None else ""
    return "" if tekst.lower() in ("null", "none") else tekst


def _getal(waarde):
    try:
        getal = int(float(waarde))
    except (TypeError, ValueError):
        return None
    return getal if getal > 0 else None


def verwerk_antwoord(tekst):
    """Het antwoord van Claude (JSON, evt. in ```-blokken) -> dict met vaste velden."""
    gevonden = re.search(r"\{.*\}", tekst or "", re.DOTALL)
    try:
        ruw = json.loads(gevonden.group(0)) if gevonden else {}
    except ValueError:
        ruw = {}
    if not isinstance(ruw, dict):
        ruw = {}
    plaat = ruw.get("is_wisselplaat")
    kanten = _getal(ruw.get("snijkanten_per_plaat"))
    return {
        "code": _tekst(ruw.get("code")),
        "omschrijving": _tekst(ruw.get("omschrijving")),
        "leverancier": _tekst(ruw.get("leverancier")),
        "soort": _tekst(ruw.get("soort")),
        "afmeting": _tekst(ruw.get("afmeting")),
        "kwaliteit": _tekst(ruw.get("kwaliteit")),
        "is_wisselplaat": plaat is True or str(plaat).lower() == "true",
        "snijkanten_per_plaat": kanten,
    }


def lees_doosje(foto, media_type, api_key, soorten):
    """Foto (bytes) lezen; geeft de dict van verwerk_antwoord(). Fout bij een mislukte aanvraag."""
    antwoord = requests.post(
        API_URL,
        headers={"x-api-key": api_key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json={
            "model": MODEL,
            "max_tokens": 500,
            "messages": [{"role": "user", "content": [
                {"type": "image", "source": {
                    "type": "base64", "media_type": media_type or "image/jpeg",
                    "data": base64.b64encode(foto).decode()}},
                {"type": "text", "text": maak_vraag(soorten)},
            ]}],
        },
        timeout=60,
    )
    antwoord.raise_for_status()
    delen = antwoord.json().get("content") or []
    return verwerk_antwoord("".join(d.get("text", "") for d in delen if d.get("type") == "text"))
