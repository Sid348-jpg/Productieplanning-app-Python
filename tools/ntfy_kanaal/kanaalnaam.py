"""
Maakt nieuwe, onraadbare kanaalnamen voor de pushmeldingen (ntfy) en laat zien wat je waar invult.

Starten (terminal in VS Code, in de projectmap):
    python tools/ntfy_kanaal/kanaalnaam.py            # alle kanalen
    python tools/ntfy_kanaal/kanaalnaam.py gereed     # alleen gereed product
    python tools/ntfy_kanaal/kanaalnaam.py tijden     # alleen tijden (Bemet aanpassen)
    python tools/ntfy_kanaal/kanaalnaam.py assemblage # alleen assemblage klaar
    python tools/ntfy_kanaal/kanaalnaam.py voormontage # alleen voormontage onder minimum

Het script verstuurt niets en slaat niets op: het drukt alleen af. Kopieer de regels zelf naar de
secrets. Deel de kanaalnamen niet (niet in de chat, niet in de code): wie de naam kent, leest mee.
Voer het maar één keer per kanaal uit; een nieuwe naam betekent dat iedereen zich opnieuw abonneert.
"""
import secrets
import sys

KANALEN = {
    "gereed": ("NTFY_KANAAL_GEREED", "degier-gereed-",
               "Streamlit Cloud (live en test) én de pc (gereed_herinnering.py)",
               "de controleurs van gereed product"),
    "tijden": ("NTFY_KANAAL_TIJDEN", "degier-tijden-",
               "Streamlit Cloud (live en test)",
               "de beheerder (meldingen 'Bemet aanpassen')"),
    "assemblage": ("NTFY_KANAAL_ASSEMBLAGE", "degier-assemblage-",
                   "de pc (assemblage_herinnering.py)",
                   "de ontvangers van 'assemblage klaar'"),
    "voormontage": ("NTFY_KANAAL_VOORMONTAGE", "degier-voormontage-",
                    "Streamlit Cloud (live en test)",
                    "de ontvangers van 'voormontage bijbouwen'"),
}


def nieuwe_naam(begin):
    """Begin + 20 willekeurige tekens (letters, cijfers, - en _), samen ruim onder de 64 tekens."""
    return begin + secrets.token_urlsafe(15)


def main(keuzes):
    onbekend = [k for k in keuzes if k not in KANALEN]
    if onbekend:
        print(f"Onbekend: {', '.join(onbekend)}. Kies uit: {', '.join(KANALEN)}.")
        return 1
    for keuze in keuzes or list(KANALEN):
        sleutel, begin, waar, wie = KANALEN[keuze]
        naam = nieuwe_naam(begin)
        print("=" * 70)
        print(f"{sleutel}")
        print("-" * 70)
        print(f"1. In de secrets ({waar}):")
        print(f'   {sleutel} = "{naam}"')
        print(f"2. In de ntfy-app van {wie}: + > Topic name:")
        print(f"   {naam}")
        print()
    print("Server in ntfy: laat 'Use another server' uit (ntfy.sh).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
