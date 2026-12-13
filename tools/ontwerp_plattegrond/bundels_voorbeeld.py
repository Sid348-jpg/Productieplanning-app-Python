"""Drie voorbeelden van bundels (A rond, B piramide, C blok). Gekozen: A. Maakt bundels_voorbeeld.svg."""
import math
KLEUR, RAND = "#8a96a3", "#5d6873"

def cirkel(x, y, r):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - 0.3:.1f}" fill="{KLEUR}" stroke="{RAND}" stroke-width="0.8"/>'

def rond(n):
    """Honingraat: zo rond en compact mogelijk."""
    pts = []
    for q in range(-8, 9):
        for s in range(-8, 9):
            pts.append((q * 2 + (s % 2), s * math.sqrt(3)))
    pts.sort(key=lambda p: (round(p[0] ** 2 + (p[1] - 0.6) ** 2 + 0.35 * p[1], 6), p[1], abs(p[0])))
    return pts[:n]

def piramide(n):
    """Plat op de ligger: onderste rij het breedst, steeds een minder."""
    k = 1
    while k * (k + 1) // 2 < n:
        k += 1
    pts, rij = [], 0
    while n > 0:
        m = min(k - rij, n)
        for i in range(m):
            pts.append((i * 2 - (m - 1), rij * math.sqrt(3)))
        n -= m; rij += 1
    return pts

def blok(n):
    """Gebonden bundel: rechthoekig blok met band eromheen."""
    k = math.ceil(math.sqrt(n)); pts = []
    for i in range(n):
        pts.append((2 * (i % k) - (k - 1), 2 * (i // k)))
    return pts

def teken(pts, cx, bodem, maxb, maxh, band=False):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    b = (max(xs) - min(xs) + 2); h = (max(ys) - min(ys) + 2)
    r = min(maxb / b, maxh / h, 9)
    mx = (max(xs) + min(xs)) / 2
    o = [cirkel(cx + (x - mx) * r, bodem - r - (y - min(ys)) * r, r) for x, y in pts]
    if band:
        o.insert(0, f'<rect x="{cx - b*r/2 - 3:.1f}" y="{bodem - h*r - 3:.1f}" width="{b*r + 6:.1f}" height="{h*r + 6:.1f}" rx="4" fill="none" stroke="#D0323A" stroke-width="2"/>')
    return "".join(o)

stijlen = [("A  Rond (honingraat)", rond, False), ("B  Plat op de ligger (piramide)", piramide, False),
           ("C  Gebonden blok (met band)", blok, True)]
voorbeelden = [("5 × Ø20", 5), ("12 × Ø40", 12), ("30 × Ø25", 30)]
W, H = 760, 560
o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Segoe UI,Roboto,sans-serif">',
     f'<rect width="{W}" height="{H}" fill="#fff"/>']
for j, (naam, _) in enumerate(voorbeelden):
    o.append(f'<text x="{230 + j*175 + 80}" y="28" text-anchor="middle" font-size="15" font-weight="700" fill="#444">{naam}</text>')
for i, (titel, f, band) in enumerate(stijlen):
    y0 = 50 + i * 170
    o.append(f'<text x="16" y="{y0 + 80}" font-size="16" font-weight="700" fill="#212121">{titel.split("  ")[0]}</text>')
    o.append(f'<text x="16" y="{y0 + 102}" font-size="12.5" fill="#444">{titel.split("  ")[1]}</text>')
    for j, (_, n) in enumerate(voorbeelden):
        x0 = 230 + j * 175
        # vak met ligger
        o.append(f'<rect x="{x0}" y="{y0}" width="160" height="140" rx="4" fill="#fff" stroke="#9aa2ab" stroke-width="1.5"/>')
        o.append(f'<rect x="{x0 - 4}" y="{y0 + 140}" width="168" height="12" fill="#D0323A" stroke="#212121"/>')
        o.append(teken(f(n), x0 + 80, y0 + 136, 140, 112, band))
o.append("</svg>")
open(__file__.replace(".py", ".svg"), "w").write("".join(o))
