@echo off
REM One-command research -> design alignment sync and verification (Windows).
REM Usage: scripts\alignment\run_design_alignment.bat [--strict]
setlocal
set "SCRIPT_DIR=%~dp0"
for %%i in ("%SCRIPT_DIR%..\..") do set "ROOT=%%~fi"

python "%ROOT%\.workbuddy\skills\research\scripts\design_alignment.py" run --root "%ROOT%" %*
exit /b %ERRORLEVEL%
