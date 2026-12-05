"""
Toegang via het netwerk (telefoon) voor Gereedschapsverbruik.

Op de computer zelf (localhost) is geen wachtwoord nodig. Vanaf een ander
apparaat (telefoon, andere pc) wel; zonder ingesteld wachtwoord is toegang
via het netwerk dicht. Het wachtwoord staat alleen als hash (met zout) in
instellingen.json naast het gegevensbestand.

Los van Streamlit, zodat het met gewone tests te controleren is.
"""

import hashlib
import hmac
import ipaddress
import json
import os
import socket
from pathlib import Path

RONDES = 200_000
MIN_LENGTE = 6


def instellingen_pad(db_pad):
    return Path(db_pad).parent / "instellingen.json"


def is_lokaal(ip):
    """Waar als de bezoeker op deze computer zelf zit. Streamlit geeft geen
    IP-adres (None) bij localhost."""
    if not ip:
        return True
    try:
        return ipaddress.ip_address(str(ip).split("%")[0]).is_loopback
    except ValueError:
        return False


def _hash(wachtwoord, zout):
    return hashlib.pbkdf2_hmac("sha256", wachtwoord.encode("utf-8"), zout, RONDES).hex()


def lees_instellingen(pad):
    try:
        return json.loads(Path(pad).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def wachtwoord_ingesteld(pad):
    inst = lees_instellingen(pad)
    return bool(inst.get("wachtwoord_hash") and inst.get("zout"))


def stel_wachtwoord_in(pad, wachtwoord):
    """Slaat een nieuw wachtwoord op. Geeft een foutmelding (tekst) of None."""
    if len(wachtwoord or "") < MIN_LENGTE:
        return f"Het wachtwoord moet minstens {MIN_LENGTE} tekens hebben."
    zout = os.urandom(16)
    inst = lees_instellingen(pad)
    inst.update({"zout": zout.hex(), "wachtwoord_hash": _hash(wachtwoord, zout)})
    Path(pad).parent.mkdir(parents=True, exist_ok=True)
    Path(pad).write_text(json.dumps(inst, indent=2), encoding="utf-8")
    return None


def wis_wachtwoord(pad):
    """Haalt het wachtwoord weg: toegang via het netwerk is daarna dicht."""
    inst = lees_instellingen(pad)
    inst.pop("zout", None)
    inst.pop("wachtwoord_hash", None)
    Path(pad).write_text(json.dumps(inst, indent=2), encoding="utf-8")


def controleer(pad, wachtwoord):
    inst = lees_instellingen(pad)
    if not (inst.get("wachtwoord_hash") and inst.get("zout")):
        return False
    poging = _hash(wachtwoord or "", bytes.fromhex(inst["zout"]))
    return hmac.compare_digest(poging, inst["wachtwoord_hash"])


def netwerkadres():
    """Het IP-adres van deze computer in het eigen netwerk (bijv. 192.168.1.20),
    of None. Er wordt niets verstuurd: de UDP-'verbinding' kiest alleen de
    netwerkkaart."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            adres = s.getsockname()[0]
        except OSError:
            return None
    return None if adres.startswith("127.") else adres


TAILSCALE_WINDOWS = r"C:\Program Files\Tailscale\tailscale.exe"
TAILSCALE_MAC = "/Applications/Tailscale.app/Contents/MacOS/Tailscale"


def lees_tailscale_status(tekst):
    """Naam en IP-adres van deze computer uit `tailscale status --json`.
    Geeft {"naam": ..., "ip": ...} of None (niet ingelogd / geen Tailscale)."""
    try:
        status = json.loads(tekst)
    except (TypeError, ValueError):
        return None
    if status.get("BackendState") not in (None, "Running"):
        return None
    zelf = status.get("Self") or {}
    naam = (zelf.get("DNSName") or "").rstrip(".") or None
    ip = next((a for a in zelf.get("TailscaleIPs") or [] if "." in a), None)
    if not (naam or ip):
        return None
    return {"naam": naam, "ip": ip}


def tailscale_adres():
    """Tailscale-naam en -IP van deze computer, of None als Tailscale niet
    is geïnstalleerd of niet aan staat."""
    import shutil
    import subprocess
    programma = shutil.which("tailscale") or next(
        (p for p in (TAILSCALE_WINDOWS, TAILSCALE_MAC) if Path(p).exists()), None)
    if not programma:
        return None
    try:
        uit = subprocess.run([programma, "status", "--json"], capture_output=True,
                             text=True, timeout=5, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return lees_tailscale_status(uit.stdout)


def qr_png(tekst):
    """QR-code (png-bytes) voor de link op de telefoon, of None zonder segno."""
    try:
        import io
        import segno
    except ImportError:
        return None
    buffer = io.BytesIO()
    segno.make(tekst, error="m").save(buffer, kind="png", scale=8, border=2)
    return buffer.getvalue()
