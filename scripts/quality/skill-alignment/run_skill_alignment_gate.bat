@echo off
REM One-click skill architecture alignment gate (Windows).
REM Usage: scripts\quality\skill-alignment\run_skill_alignment_gate.bat [--quiet]
setlocal
for %%i in ("%~dp0..\..\..") do set "ROOT=%%~fi"
python "%ROOT%\scripts\quality\skill-alignment\skill_alignment_gate.py" --root "%ROOT%" %*
if errorlevel 1 (
  echo [skill-alignment] BLOCK - see docs/agents/reports/skill-alignment-report.md
  endlocal & exit /b 1
)
echo [skill-alignment] PASS
endlocal & exit /b 0
