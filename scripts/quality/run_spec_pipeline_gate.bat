@echo off
REM One-click spec-implementation-pipeline alignment gate (Windows).
REM Usage: scripts\quality\run_spec_pipeline_gate.bat [--quiet]
setlocal
for %%i in ("%~dp0..\..") do set "ROOT=%%~fi"
python "%ROOT%\scripts\quality\spec_pipeline_gate.py" --root "%ROOT%" --with-repo-gates %*
if errorlevel 1 (
  echo [spec-pipeline] BLOCK - see docs/agents/reports/spec-pipeline-report.md
  endlocal & exit /b 1
)
echo [spec-pipeline] PASS
endlocal & exit /b 0
