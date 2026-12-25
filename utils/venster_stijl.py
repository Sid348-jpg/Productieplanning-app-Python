"""
Grote, duidelijke letters en velden in alle pop-ups (voor wie slecht leest).

Geldt voor het venster op de pc en voor het paneel op telefoon en tablet.
Tussenkopjes in een pop-up schrijf je als "##### Kopje": die krijgen een rode balk.
"""

_V = ':is([role="dialog"], .st-key-venster_paneel)'

VENSTER_STIJL = """
<style>
V :is(p, li, label p) { font-size: 22px; }
V :is(input, textarea) { font-size: 22px !important; }
V [data-testid="stWidgetLabel"] p { font-weight: 700; color: #000; }
V [data-testid="stCaptionContainer"],
V [data-testid="stCaptionContainer"] p { color: #000; opacity: 1; font-size: 20px; }
V h2[slot="title"] p { font-size: 32px; }
V h3 { font-size: 34px; color: #000; }
V h4 { font-size: 30px; }
/* Tussenkopjes als rode balk */
V h5 { background: #D0323A; color: #fff; font-size: 23px; padding: 8px 14px;
       border-radius: 6px; margin: 10px 0 14px; }
V h5 [data-testid="stHeaderActionElements"] { display: none; }
/* Invulvelden: wit met een donkere rand */
V :is([data-testid="stSelectbox"] div[role="group"], [data-testid="stMultiSelect"] div[role="group"],
      [data-testid="stNumberInputContainer"], [data-testid="stTextInputRootElement"],
      [data-testid="stTextAreaRootElement"], [data-testid="stDateInput"] div[role="group"]) {
    background: #fff; border: 3px solid #333; border-radius: 8px; min-height: 60px; }
V :is(input, textarea) { background: #fff; }
V :is(input, textarea)::placeholder { color: #555; opacity: 1; }
V [data-testid="stNumberInputContainer"] button { min-width: 60px; border-left: 3px solid #333; }
/* Grotere vinkjes en keuzerondjes */
V :is([data-testid="stCheckbox"], [data-testid="stRadio"]) label > :is(span, div):first-of-type {
    zoom: 1.6; margin-right: 6px; }
/* Hoge knoppen met grote vette tekst */
V [data-testid^="stBaseButton"]:not([data-testid="stFileUploader"] *, .st-key-venster_paneel_sluiten *,
      [data-testid="stNumberInputContainer"] *) { min-height: 64px; }
V [data-testid^="stBaseButton-secondary"]:not([data-testid="stFileUploader"] *,
      .st-key-venster_paneel_sluiten *,
      /* gekleurde knoppen krijgen geen donkere rand */
      [class*="st-key-mv_"] *, .st-key-groen_voorraad *, .st-key-oa_prio_opslaan *, .st-key-ap_regel_erbij *,
      [class*="st-key-knop_stop_"] *, [class*="st-key-stop_nee_"] *) { border: 3px solid #333; }
V button p { font-size: 22px; font-weight: 800; }
/* Kleine letters die in eigen opmaak vaststaan */
V [style*="font-size:12px"] { font-size: 17px !important; }
V [style*="font-size:13px"] { font-size: 18px !important; }
V [style*="font-size:14px"] { font-size: 19px !important; }
/* Telefoon: iets kleiner, anders past er te weinig op het scherm */
@media (max-width: 700px) {
    V :is(p, li, label p) { font-size: 20px; }
    V h2[slot="title"] p, V h3 { font-size: 27px; }
    V h4 { font-size: 24px; }
    V h5 { font-size: 21px; }
}
</style>
""".replace("V ", _V + " ")
