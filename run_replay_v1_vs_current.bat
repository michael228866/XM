@echo off
rem Replay gemini's first live config (git 152b05a) and today's gemini.py rules on MT5 history. Reads bars only, never trades.
rem Results: forward_reports\<stamp>_replay_v1_config\summary.json and forward_reports\<stamp>_replay_current_sep_dec\summary.json
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PY=%~dp0.venv\Scripts\python.exe

for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set STAMP=%%i

echo [1/2] v1 config, 2026-05-18 to 2026-12-12
"%PY%" -B replay_gemini_v1_config.py --start 2026-05-18 --end 2026-12-12 --output "forward_reports\%STAMP%_replay_v1_config"
if errorlevel 1 echo FAILED: v1 replay

echo [2/2] current gemini.py rules, 2026-09-01 to 2026-12-12 (model was trained 2026-08-25)
"%PY%" -B shadow_replay_v1.py --start 2026-09-01 --end 2026-12-12 --output "forward_reports\%STAMP%_replay_current_sep_dec"
if errorlevel 1 echo FAILED: current replay

echo.
echo Done. Results under forward_reports\%STAMP%_*
pause
