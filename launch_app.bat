@echo off
setlocal

cd /d "%~dp0"
set "ZGC_DEV_MODE=0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" run_app.py
    set "EXIT_CODE=%ERRORLEVEL%"
    goto finish
)

where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py run_app.py
    set "EXIT_CODE=%ERRORLEVEL%"
    goto finish
)

where python >nul 2>nul
if %ERRORLEVEL%==0 (
    python run_app.py
    set "EXIT_CODE=%ERRORLEVEL%"
    goto finish
)

echo [ERROR] No Python runtime was found.
echo Install Python or create a .venv environment in this project, then try again.
set "EXIT_CODE=1"

:finish
if not "%EXIT_CODE%"=="0" (
    echo.
    echo Launch failed. Press any key to close this window.
    pause >nul
)

exit /b %EXIT_CODE%
