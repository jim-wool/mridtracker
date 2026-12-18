# PowerShell helper to create .venv, install deps, init DB, run tests
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
if (-not (Test-Path ".env")) { Copy-Item .env.example .env }
Remove-Item .\mridtracker.db* -ErrorAction SilentlyContinue
python -m database.init_db
pytest -q
