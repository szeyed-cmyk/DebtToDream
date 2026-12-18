@echo off
REM DebtToDream Planner - one-click start for Windows
REM Developer: Syed Abue Tayeb Al-Zeyed
REM   start.bat          normal mode  (http://127.0.0.1:8000, first launch creates the admin)
REM   start.bat --demo   demo mode    (sample data + one-click demo logins)
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher "py" not found. Install Python 3.12 from https://www.python.org/downloads/
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment ...
  py -3.12 -m venv .venv 2>nul || py -3 -m venv .venv
  if errorlevel 1 (
    echo Could not create the virtual environment.
    pause
    exit /b 1
  )
)
if not exist ".venv\.deps-1.1.0" (
  echo Installing dependencies, this takes a minute ...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Dependency installation failed. See the messages above.
    pause
    exit /b 1
  )
  echo ok> ".venv\.deps-1.1.0"
)
if not exist ".env" (
  if /I "%~1"=="--demo" (
    ".venv\Scripts\python.exe" tools\make_env.py --demo
  ) else (
    ".venv\Scripts\python.exe" tools\make_env.py
  )
)
".venv\Scripts\python.exe" tools\run_server.py --open
endlocal
