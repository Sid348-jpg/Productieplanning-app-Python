# Productieplanning

Python/Streamlit production planning app with Supabase authentication and
storage. The source includes planning, orders, stock, utilization, scrap,
PCE, downtime and administration pages. The [feature index](Skills/README.md)
and [rules index](Rules/README.md) describe their intended behavior; individual
features may have outstanding verification or documentation discrepancies.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Copy `.streamlit\secrets.toml.example` to `.streamlit\secrets.toml` and
configure the required values locally using an approved Supabase project and
account. Never commit the populated file or share credentials.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The app connects to Supabase and can change records. Use only an authorized
environment and account; effective database and storage permissions must be
verified separately. `auto_import.py` is a separate import process, not needed
to start the app; do not run it against production data without approval.

## Status and guidance

The checked-out `hub-integration` branch is an integration working copy.
The deployed revision, live feature status, access policies, backups and
support contact require confirmation. Central Platform's Production Planning
login and summary integration are not implemented; opening the standalone app
does not sign a hub user in.

Read [general working rules](Basic-Rules/README.md), the [feature skills](Skills/README.md)
and their paired [business rules](Rules/README.md). These feature notes are
not automatically discoverable assistant skills. Treat recorded test claims
as historical until verified on the relevant revision and environment.
Assistant entry points: [Claude](CLAUDE.md) and
[Copilot](.github/copilot-instructions.md).
