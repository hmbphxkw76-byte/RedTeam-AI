@echo off
chcp 65001 >nul
setlocal
for %%i in ("%~dp0..\..\..") do set "ROOT=%%~fi"
cd /d "%ROOT%"
set STATUS=0

echo == branch naming audit ==
python scripts\branching\branch_guard.py --root . audit
if errorlevel 1 set STATUS=1

git show-ref --verify --quiet refs/remotes/origin/main
if not errorlevel 1 (
  echo == commit format ==
  python scripts\branching\commit_guard.py --root . range --base origin/main --head HEAD
  if errorlevel 1 set STATUS=1
  echo == merge conflict ==
  python scripts\branching\merge_guard.py --root . check --ours HEAD --theirs origin/main --name main
  if errorlevel 1 set STATUS=1
) else (
  echo == origin/main not found, skip range checks ==
)

echo == version integrity ==
python scripts\branching\rollback.py --root . verify
if errorlevel 1 set STATUS=1

if "%STATUS%"=="0" (echo == RESULT: PASS ==) else (echo == RESULT: BLOCK ==)
exit /b %STATUS%
