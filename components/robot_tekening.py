"""
Robotarm voor de plattegrond verspaning, in de stijl van components/machine_tekening.py
(zwarte lijnen). svg() = werkende robot die beweegt (SVG/SMIL, geen JavaScript):
pakt een product links en legt het rechts neer, 6 s rond. stil() = robot die nog niet werkt.
Twee soorten: KUKA (oranje arm) en UR10 (lichtgrijze arm met blauwe gewrichten), zie SOORTEN.
"""
import math
from components.machine_tekening import INKT, METAAL, METAAL_DONKER

O = "#f28c28"
S = (60.0, 50.0); L1, L2, GRIJPER = 26.0, 28.0, 9.0
DUUR = 6.0
UR_ARM, UR_BLAUW = "#dfe3e8", "#4a9fd8"
# soort -> (kleur arm, kleur voet, kleur gewrichten)
SOORTEN = {"KUKA": (O, O, METAAL), "UR10": (UR_ARM, UR_BLAUW, UR_BLAUW)}

def ik(wx, wy):
    """Hoeken (graden, met de klok mee vanaf verticaal) zodat de pols op (wx, wy) komt; elleboog naar boven."""
    dx, dy = wx - S[0], S[1] - wy
    d = min(math.hypot(dx, dy), L1 + L2 - 0.01)
    c2 = (d*d - L1*L1 - L2*L2) / (2*L1*L2)
    a2 = math.acos(max(-1, min(1, c2))) * (1 if dx > 0 else -1)  # elleboog altijd omhoog
    phi = math.atan2(dx, dy)
    a1 = phi - math.atan2(L2*math.sin(a2), L1 + L2*math.cos(a2))
    return math.degrees(a1), math.degrees(a2)

def pols(a1, a2):
    r1, r12 = math.radians(a1), math.radians(a1 + a2)
    return S[0] + L1*math.sin(r1) + L2*math.sin(r12), S[1] - L1*math.cos(r1) - L2*math.cos(r12)

PAK, LEG = (20.0, 43.0), (100.0, 43.0)   # polsplek bij pakken/neerleggen (product ligt op y 52..60)
# (tijd 0..1, polsplek, grijper dicht?)
SLEUTELS = [(0.00, (60, 14), 0), (0.14, (22, 26), 0), (0.24, PAK, 0), (0.30, PAK, 1), (0.40, (24, 24), 1),
            (0.55, (60, 12), 1), (0.68, (98, 24), 1), (0.76, LEG, 1), (0.82, LEG, 0), (0.90, (96, 24), 0), (1.00, (60, 14), 0)]

def frames(n=60):
    hoeken = [ik(*p) for _, p, _ in SLEUTELS]
    uit = []
    for i in range(n + 1):
        t = i / n
        k = max(j for j in range(len(SLEUTELS)) if SLEUTELS[j][0] <= t + 1e-9)
        k = min(k, len(SLEUTELS) - 2)
        t0, t1 = SLEUTELS[k][0], SLEUTELS[k + 1][0]
        f = (t - t0) / (t1 - t0) if t1 > t0 else 0
        f = f*f*(3 - 2*f)  # zacht versnellen en afremmen
        a1 = hoeken[k][0] + (hoeken[k + 1][0] - hoeken[k][0]) * f
        a2 = hoeken[k][1] + (hoeken[k + 1][1] - hoeken[k][1]) * f
        uit.append((t, a1, a2))
    return uit

def svg(x=0, y=0, w=120, h=86, soort="KUKA"):
    """Bewegende robot als SVG-stuk op plek x, y met maat w x h (eigen maat 120 x 86)."""
    arm, voet, gewricht = SOORTEN[soort]
    fr = frames()
    kt = ";".join(f"{t:.4f}" for t, _, _ in fr)
    e0 = (S[0], S[1] - L1); w0 = (S[0], S[1] - L1 - L2)
    v1 = ";".join(f"{a1:.2f} {S[0]} {S[1]}" for _, a1, _ in fr)
    v2 = ";".join(f"{a2:.2f} {e0[0]} {e0[1]}" for _, _, a2 in fr)
    v3 = ";".join(f"{-(a1 + a2):.2f} {w0[0]} {w0[1]}" for _, a1, a2 in fr)
    # product: ligt links tot het gepakt wordt, gaat mee met de grijper, ligt dan rechts; aan het eind weer links
    pos = []
    for t, a1, a2 in fr:
        if t < 0.30:
            px, py = 20, 52
        elif t < 0.82:
            wx, wy = pols(a1, a2); px, py = wx, wy + GRIJPER
        else:
            px, py = 100, 52
        pos.append(f"{px - 6:.1f} {py:.1f}")
    vp = ";".join(pos)
    dicht = ";".join("1" if 0.30 <= t < 0.82 else "0" for t, _, _ in fr)
    vinger = ";".join(f"{(3.5 if 0.30 <= t < 0.82 else 6):.1f}" for t, _, _ in fr)
    anim = f'dur="{DUUR}s" repeatCount="indefinite" keyTimes="{kt}"'
    return (
        f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 -6 120 86">'
        f'<rect x="0" y="66" width="120" height="5" rx="2" fill="#e2e2e4"/>'
        # tafels links (pakken) en rechts (neerleggen)
        f'<rect x="6" y="60" width="28" height="6" fill="{METAAL}" stroke="{INKT}" stroke-width="1.5"/>'
        f'<rect x="86" y="60" width="28" height="6" fill="{METAAL}" stroke="{INKT}" stroke-width="1.5"/>'
        # voet
        f'<rect x="44" y="56" width="32" height="10" rx="2" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="2"/>'
        f'<rect x="52" y="50" width="16" height="6" rx="2" fill="{voet}" stroke="{INKT}" stroke-width="2"/>'
        # product
        f'<rect width="12" height="8" rx="1.5" fill="#2f6db5" stroke="{INKT}" stroke-width="1.3">'
        f'<animateTransform attributeName="transform" type="translate" calcMode="linear" values="{vp}" {anim}/></rect>'
        # arm
        f'<g><animateTransform attributeName="transform" type="rotate" values="{v1}" {anim}/>'
        f'<rect x="{S[0] - 4.5}" y="{e0[1]}" width="9" height="{L1}" rx="4.5" fill="{arm}" stroke="{INKT}" stroke-width="2"/>'
        f'<g><animateTransform attributeName="transform" type="rotate" values="{v2}" {anim}/>'
        f'<rect x="{S[0] - 3.5}" y="{w0[1]}" width="7" height="{L2}" rx="3.5" fill="{arm}" stroke="{INKT}" stroke-width="2"/>'
        f'<g><animateTransform attributeName="transform" type="rotate" values="{v3}" {anim}/>'
        f'<rect x="{w0[0] - 5}" y="{w0[1]}" width="10" height="4" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.3"/>'
        f'<rect y="{w0[1] + 4}" width="2" height="5" fill="{INKT}" x="{w0[0] - 6}">'
        f'<animate attributeName="x" values="{";".join(f"{w0[0] - float(v):.1f}" for v in vinger.split(";"))}" {anim}/></rect>'
        f'<rect y="{w0[1] + 4}" width="2" height="5" fill="{INKT}" x="{w0[0] + 4}">'
        f'<animate attributeName="x" values="{";".join(f"{w0[0] + float(v) - 2:.1f}" for v in vinger.split(";"))}" {anim}/></rect>'
        f'</g>'
        f'<circle cx="{e0[0]}" cy="{e0[1]}" r="5" fill="{gewricht}" stroke="{INKT}" stroke-width="1.6"/>'
        f'</g>'
        f'<circle cx="{S[0]}" cy="{S[1]}" r="5.5" fill="{gewricht}" stroke="{INKT}" stroke-width="1.6"/>'
        f'</g></svg>'
    )

def stil(x=0, y=0, w=120, h=86):
    """Robot die (nog) niet werkt: zelfde stijl, staat stil."""
    return (
        f'<svg x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="0 -6 120 86">'
        f'<rect x="0" y="66" width="120" height="5" rx="2" fill="#e2e2e4"/>'
        f'<rect x="38" y="56" width="44" height="10" rx="2" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="2"/>'
        f'<rect x="48" y="46" width="24" height="10" rx="2" fill="{O}" stroke="{INKT}" stroke-width="2"/>'
        f'<path d="M56 48 L40 18 L48 14 L66 44z" fill="{O}" stroke="{INKT}" stroke-width="2" stroke-linejoin="round"/>'
        f'<path d="M42 12 L86 4 L88 12 L46 20z" fill="{O}" stroke="{INKT}" stroke-width="2" stroke-linejoin="round"/>'
        f'<circle cx="60" cy="47" r="5" fill="{METAAL}" stroke="{INKT}" stroke-width="1.6"/>'
        f'<circle cx="44" cy="16" r="6" fill="{METAAL}" stroke="{INKT}" stroke-width="1.6"/>'
        f'<rect x="86" y="4" width="8" height="12" fill="{METAAL_DONKER}" stroke="{INKT}" stroke-width="1.5"/>'
        f'<path d="M88 16v12M92 16v12" stroke="{INKT}" stroke-width="2.5"/>'
        "</svg>"
    )


def plaatje_img(soort, lamp):
    """Robot (KUKA of UR10, beweegt) met statuslampje als <img> (data-URI), voor de kaarten van Storingen."""
    import base64
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 86" width="120" height="86">'
        + svg_stuk(soort)
        + f'<circle cx="110" cy="10" r="7" fill="{lamp}" stroke="{INKT}" stroke-width="1.6"/></svg>'
    )
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        f'<img src="data:image/svg+xml;base64,{data}" alt="" '
        'style="display:block; width:100%; max-height:96px; object-fit:contain">'
    )


def svg_stuk(soort):
    return svg(0, 0, 120, 86, soort)
