@echo off
cd /d "%~dp0.."
if not exist logs mkdir logs
set PYTHONUTF8=1
echo ===== %DATE% %TIME% ===== >> logs\run.log
".venv\Scripts\python.exe" -m auction >> logs\run.log 2>&1
set CODE=%ERRORLEVEL%
echo Exit code: %CODE% >> logs\run.log
exit /b %CODE%
