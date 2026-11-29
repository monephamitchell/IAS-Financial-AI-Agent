@echo off
setlocal
cd /d "%~dp0"
echo =======================================
echo   IAS V6.6 FINAL FRESH DEMO - AGENT REPORT FIX
 echo =======================================
where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (
  set "PY=py"
) else (
  set "PY=python"
)
%PY% --version
if errorlevel 1 (
  echo Python was not found. Install Python 3.11+ and enable Add to PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating the local IAS environment...
  %PY% -m venv .venv
  if errorlevel 1 (pause & exit /b 1)
)
echo Installing/checking IAS requirements...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Could not install dependencies. Check your internet connection.
  pause
  exit /b 1
)
echo STARTING IAS V6.6 FINAL FRESH DEMO - report agent fix enabled
echo This package uses isolated, initially empty demo data.
echo Opening IAS in your browser at http://localhost:8501
".venv\Scripts\python.exe" -m streamlit run IAS/app.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
pause
