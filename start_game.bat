@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if %errorlevel%==0 (
    py main.py
    goto :end
)

where python >nul 2>&1
if %errorlevel%==0 (
    python main.py
    goto :end
)

echo Python wurde nicht gefunden.
echo Installiere Python 3 und stelle sicher, dass es im PATH ist.
pause

:end
endlocal
