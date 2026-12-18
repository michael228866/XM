@echo off
rem Parallel shadow v1 (PARALLEL_SHADOW_REGISTRATION_V1.md). SIMULATION ONLY: read-only MT5 snapshot, both models
rem scored once, several virtual accounts. Never sends orders, never commits or pushes. USER-started only.
rem Refuses to compute until PARALLEL_SHADOW_V1_FREEZE.json matches and PARALLEL_SHADOW_V1_APPROVAL.json exists.
rem Usage: run_parallel_shadow.bat                 interim report into parallel_shadow_runs\<UTC stamp> (descriptive)
rem        run_parallel_shadow.bat evaluate <dir>  final registered test of a full-period run, in a training_runs dir
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set "PY=%~dp0.venv\Scripts\python.exe"
set "RC=1"
if not exist "%PY%" (
  echo [FAIL] Required interpreter not found: %PY%
  goto end
)
if /i "%~1"=="evaluate" goto evaluate

set "STAMP="
for /f "delims=" %%t in ('call "%PY%" -B -c "import time; print(time.strftime('%%Y%%m%%dT%%H%%M%%SZ', time.gmtime()))"') do set "STAMP=%%t"
if not defined STAMP (
  echo [FAIL] Could not create a timestamp; nothing was run.
  goto end
)
set "OUT=parallel_shadow_runs\%STAMP%"
if exist "%OUT%" (
  echo [FAIL] %OUT% already exists; refusing to reuse it.
  goto end
)
"%PY%" -B parallel_shadow_v1.py snapshot --out "%OUT%\snapshot"
if errorlevel 1 goto failed
"%PY%" -B parallel_shadow_v1.py run --snapshot "%OUT%\snapshot" --out "%OUT%"
if errorlevel 1 goto failed
echo Interim report (descriptive only): %OUT%\summary.json
set "RC=0"
goto end

:evaluate
if "%~2"=="" (
  echo Usage: run_parallel_shadow.bat evaluate parallel_shadow_runs\^<stamp^>
  goto end
)
if not exist "%~2\summary.json" (
  echo [FAIL] %~2\summary.json not found.
  goto end
)
set "RUN="
for /f "delims=" %%i in ('call "%PY%" -B training_run_history.py create --experiment parallel_shadow_v1_final --training-script parallel_shadow_v1.py --command "python -B parallel_shadow_v1.py evaluate --src %~2 --out RUN_DIR" --argument "--src=%~2" --seed bootstrap=20261221') do set "RUN=%%i"
if not defined RUN (
  echo [FAIL] training_run_history create failed.
  goto end
)
"%PY%" -B parallel_shadow_v1.py evaluate --src "%~2" --out "%RUN%" > "%RUN%\stdout.log" 2>&1
if errorlevel 1 (
  type "%RUN%\stdout.log"
  echo [FAIL] Evaluation refused or failed; finalize this run as aborted:
  echo   "%PY%" -B training_run_history.py finalize "%RUN%" --status aborted --aborted-reason "evaluate refused" --register
  goto end
)
type "%RUN%\report.md"
echo NOT finalized yet (AGENTS.md: independent review first). Tell Claude/Codex the run directory: %RUN%
set "RC=0"
goto end

:failed
echo [FAIL] parallel_shadow_v1.py stopped; see the message above.
:end
pause
exit /b %RC%
