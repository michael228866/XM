@echo off
rem Parallel shadow (PARALLEL_SHADOW_REGISTRATION_V1.md): one read-only MT5 snapshot, both models scored once,
rem several SIMULATED accounts. Never sends orders, never commits or pushes. Run it by hand (weekly is enough).
rem Usage: run_parallel_shadow.bat            -> snapshot + report into parallel_shadow_runs\<UTC stamp>
rem        run_parallel_shadow.bat evaluate DIR -> registered final test (only for the full 2026-12-21..2027-06-30 run)
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Required interpreter not found: %PY%
  pause
  exit /b 1
)
if /i "%~1"=="evaluate" (
  "%PY%" -B parallel_shadow_v1.py evaluate --out "%~2"
  goto end
)
for /f %%t in ('"%PY%" -c "import datetime as d;print(d.datetime.now(d.timezone.utc).strftime('%%Y%%m%%dT%%H%%M%%SZ'))"') do set STAMP=%%t
set "OUT=parallel_shadow_runs\%STAMP%"
"%PY%" -B parallel_shadow_v1.py snapshot --out "%OUT%\snapshot" || goto end
"%PY%" -B parallel_shadow_v1.py run --snapshot "%OUT%\snapshot" --out "%OUT%"
if not errorlevel 1 echo Report: %OUT%\summary.json
:end
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo parallel_shadow_v1.py failed with exit code %RC%
pause
exit /b %RC%
