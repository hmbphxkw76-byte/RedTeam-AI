@echo off
REM Research governance gate: run locally with no push and no arguments.
REM Usage: .workbuddy\skills\research\scripts\research\run_research_gate.bat

setlocal
set "SCRIPT_DIR=%~dp0"
for %%i in ("%SCRIPT_DIR%..\..\..\..\..") do set "REPO_ROOT=%%~fi"
cd /d "%REPO_ROOT%"

set "GATE=%SCRIPT_DIR%research_gate.py"
set "REPORT_DIR=%REPO_ROOT%\docs\research\reports"
if not exist "%REPORT_DIR%" mkdir "%REPORT_DIR%"

echo [research-gate] repo root: %REPO_ROOT%
echo [research-gate] one-click full run: portability -^> path policy -^> G1-G5...

python "%SCRIPT_DIR%..\quality\check_portability.py" --root "%REPO_ROOT%" --json "%REPORT_DIR%\portability-check.json" --quiet
if not "%ERRORLEVEL%"=="0" (
  echo [research-gate] BLOCKED: environment-bound config; report: %REPORT_DIR%\portability-check.json
  exit /b 1
)

python "%SCRIPT_DIR%..\quality\check_paths.py" --root "%REPO_ROOT%" --json "%REPORT_DIR%\path-check.json" --quiet
if not "%ERRORLEVEL%"=="0" (
  echo [research-gate] BLOCKED: external path reference; report: %REPORT_DIR%\path-check.json
  exit /b 1
)

python "%GATE%" --root docs/research --json "%REPORT_DIR%\gate-report.json" --report "%REPORT_DIR%\gate-report.md"
set "STATUS=%ERRORLEVEL%"

echo.
echo [research-gate] report: %REPORT_DIR%\gate-report.md
if "%STATUS%"=="0" (
  echo [research-gate] conclusion: PASS, findings may enter architecture design
) else (
  echo [research-gate] conclusion: BLOCKED, see "conclusion basis" and "issues" in the report
)
exit /b %STATUS%
