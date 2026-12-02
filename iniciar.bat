@echo off
rem Crea el entorno la primera vez y abre la aplicacion.
cd /d "%~dp0"
if not exist .venv (
  echo Creando el entorno virtual, solo la primera vez...
  py -3 -m venv .venv 2>nul || python -m venv .venv
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\python -m streamlit run app.py
pause
