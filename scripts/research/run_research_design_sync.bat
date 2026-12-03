@echo off
REM Local replay of research change -> design auto sync (Windows).
REM Usage: scripts\research\run_research_design_sync.bat HEAD^ [--approved-by "name"] [--dry-run]
setlocal
set "SCRIPT_DIR=%~dp0"
for %%i in ("%SCRIPT_DIR%..\..") do set "ROOT=%%~fi"
cd /d "%ROOT%"

set "SINCE=%~1"
if "%SINCE%"=="" set "SINCE=HEAD^"
if not "%~1"=="" shift

set "CLS=docs\design\alignment\reports\change-classification.json"
python "%ROOT%\.workbuddy\skills\research\scripts\classify_research_change.py" --since "%SINCE%" --json "%CLS%" --markdown docs\design\alignment\reports\change-classification.md
if errorlevel 1 exit /b %ERRORLEVEL%
python "%ROOT%\.workbuddy\skills\research\scripts\apply_design_sync.py" --classification "%CLS%" --commit HEAD %*
exit /b %ERRORLEVEL%
