@echo off
setlocal
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "VENV=.venv\Scripts\python.exe"
if exist "%VENV%" goto check
py -3.13 -c "import struct,sys;sys.exit(struct.calcsize('P')!=8 or hasattr(sys,'_is_gil_enabled') and not sys._is_gil_enabled())" >nul 2>&1
if errorlevel 1 goto older
py -3.13 -m venv .venv
if errorlevel 1 goto failed
goto check
:older
py -3.12 -c "import struct,sys;sys.exit(struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv .venv
if errorlevel 1 goto failed
goto check
:fallback
python -c "import sys,struct;sys.exit(sys.version_info[:2] not in ((3,12),(3,13)) or struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto failed
:check
"%VENV%" -c "import sys,struct;sys.exit(sys.version_info[:2] not in ((3,12),(3,13)) or struct.calcsize('P')!=8)"
if errorlevel 1 goto missing
if exist ".venv\gridform-0.4.ready" goto start
echo Installing Gridform dependencies from local wheels...
"%VENV%" -m pip install --disable-pip-version-check --no-index --find-links=wheels -r requirements.txt
if errorlevel 1 goto failed
"%VENV%" -m pip check
if errorlevel 1 goto failed
echo ready>".venv\gridform-0.4.ready"
:start
"%VENV%" main.py
if errorlevel 1 goto failed
exit /b 0
:missing
echo Install Python 3.13 or 3.12 x64 with pip and the Python Launcher or PATH enabled.
echo If you moved the folder, rename the old .venv folder and retry.
:failed
echo Gridform could not start. Read the message above and README.md.
pause
exit /b 1
