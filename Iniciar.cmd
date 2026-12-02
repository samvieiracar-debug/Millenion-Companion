@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
if exist ".venv\Scripts\python.exe" goto checkdeps
%PY% -c "import sys; assert sys.version_info >= (3,10)" >nul 2>&1
if errorlevel 1 (
  echo Instale Python 3.10 ou superior: https://www.python.org/downloads/
  pause
  exit /b 1
)
%PY% -m venv .venv
if errorlevel 1 goto failed
:checkdeps
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,websockets; from PIL import Image" >nul 2>&1
if not errorlevel 1 goto start
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:start
".venv\Scripts\python.exe" backend.py %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo Falha na inicializacao. Confira os erros acima.
pause
exit /b 1
