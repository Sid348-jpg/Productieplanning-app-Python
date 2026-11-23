# Gezamenlijke opmaak voor alle AgGrid-tabellen in de app.
# Zo hebben Voorraad en Productieplanning hetzelfde lettertype
# als de rest van de app en de Orders-tabel (Segoe UI).

LETTERTYPE = "'Segoe UI', 'Segoe UI Web', Roboto, 'Helvetica Neue', Arial, sans-serif"
LETTERGROOTTE = "14px"

TABEL_CSS = {
    ".ag-root-wrapper, .ag-theme-streamlit": {
        "--ag-font-family": LETTERTYPE,
        "--ag-font-size": LETTERGROOTTE,
        "font-family": f"{LETTERTYPE} !important",
    },
    ".ag-header-cell-text, .ag-header-cell-label, .ag-cell, .ag-cell-value": {
        "font-family": f"{LETTERTYPE} !important",
        "font-size": f"{LETTERGROOTTE} !important",
    },
}