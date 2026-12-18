# mridtracker (Version complète — Phases 1 à 8)

Application Streamlit de suivi post-hospitalisation (démonstration académique, données fictives uniquement).

## Démarrage rapide

### Windows PowerShell
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
Remove-Item .\mridtracker.db* -ErrorAction SilentlyContinue
python -m database.init_db
pytest -q
streamlit run app.py
```

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
rm -f mridtracker.db*
python -m database.init_db
pytest -q
streamlit run app.py
```

## Comptes de démonstration (fictifs)
- Médecin : `dr.alami@mridtracker.demo` / `DemoDoc!2026`
- Patient : `mohammed.demo@mridtracker.demo` / `DemoPatient!2026`
