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

`utils/hub_summary.py` defines the versioned, read-only summary contract used
by the local hub. The hub fetches only through the signed-in user's Supabase
token and does not use this app's shared Streamlit data cache.
The standalone status page and hub summary share its pure status calculation,
keeping current machine, downtime and completion rules aligned.
The stock summary projects article numbers, descriptions, quantities and
availability; it does not include prices or other article fields.
Contract version 3 adds `production.priorities`: backlog hours and Prio 1-3
per machine, grouped by machine group. It reads `order_prio` and uses the
same priority rules as the planning page (`utils/prio_regels.py`).

## Status and guidance

The checked-out `hub-integration` branch is an integration working copy.
The deployed revision, live feature status, access policies, backups and
support contact require confirmation. Central Platform provides separate
per-user sign-in and read-only summaries; opening the standalone app does not
sign a hub user in.

The cross-app direction and next steps are in the
[Central Platform roadmap](https://github.com/Deon-gcode/DeGier_Central_Platform/blob/main/docs/platform-roadmap.md).
The roadmap does not change this app's rules or authorize a branch merge,
production access, or deployment.

Read [general working rules](Basic-Rules/README.md), the [feature skills](Skills/README.md)
and their paired [business rules](Rules/README.md). These feature notes are
not automatically discoverable assistant skills. Treat recorded test claims
as historical until verified on the relevant revision and environment.
Run the summary contract tests with `python -m unittest discover -s tests -v`.
Assistant entry points: [Claude](CLAUDE.md) and
[Copilot](.github/copilot-instructions.md).
