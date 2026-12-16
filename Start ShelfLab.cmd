@echo off
setlocal
pushd "%~dp0" || exit /b 1

where node.exe >nul 2>&1
if errorlevel 1 goto :missing_node
where npm.cmd >nul 2>&1
if errorlevel 1 goto :missing_node

if not exist ".venv\Scripts\python.exe" (
    echo Setting up the Python environment...
    py -3 -m venv .venv >nul 2>&1 || python -m venv .venv
    if errorlevel 1 goto :missing_python
)

".venv\Scripts\python.exe" -m reflex --version >nul 2>&1
if errorlevel 1 (
    echo Installing Reflex...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto :failed
)

set "REFLEX_USE_NPM=true"
set "REFLEX_USE_SYSTEM_NODE=true"
echo Open the address shown on the "App running at" line.
".venv\Scripts\python.exe" -m reflex run --frontend-port 3017 --backend-port 8017 --backend-host 127.0.0.1
if errorlevel 1 goto :failed
popd
exit /b 0

:missing_node
echo Install Node.js 24 with npm, then open Start ShelfLab again.
goto :failed

:missing_python
echo Install Python 3.12+ and try again.

:failed
popd
pause
exit /b 1
