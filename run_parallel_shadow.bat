@echo off
rem Parallel shadow v1 (PARALLEL_SHADOW_REGISTRATION_V1.md). SIMULATION ONLY: read-only MT5 snapshot, both models
rem scored once, several virtual accounts. Never sends orders, never commits or pushes. USER-started only.
rem Refuses to compute until PARALLEL_SHADOW_V1_FREEZE.json matches and PARALLEL_SHADOW_V1_APPROVAL.json exists.
rem Usage: run_parallel_shadow.bat                 the single final run, only after the window has ended (GOLD_S4_PROTOCOL_V5;
rem                                                 before that parallel_shadow_v1.py refuses; use `parallel_shadow_v1.py snapshot` for data health)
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
"%PY%" -B parallel_shadow_v1.py check
if errorlevel 1 goto end

set "RUN="
for /f "delims=" %%i in ('call "%PY%" -B training_run_history.py create --experiment parallel_shadow_v1_interim --training-script parallel_shadow_v1.py --command "python -B parallel_shadow_v1.py snapshot --out RUN_DIR\snapshot; python -B parallel_shadow_v1.py run --snapshot RUN_DIR\snapshot --out RUN_DIR" --seed none=deterministic') do set "RUN=%%i"
if not defined RUN (
  echo [FAIL] training_run_history create failed; nothing was run.
  goto end
)
"%PY%" -B parallel_shadow_v1.py snapshot --out "%RUN%\snapshot"
if errorlevel 1 goto failed
"%PY%" -B parallel_shadow_v1.py run --snapshot "%RUN%\snapshot" --out "%RUN%" > "%RUN%\stdout.log" 2>&1
if errorlevel 1 (
  type "%RUN%\stdout.log"
  goto failed
)
echo Interim report (descriptive only): %RUN%\summary.json
echo Raw snapshot stays local (not durable); its sha256 is in summary.json. Tell Claude/Codex the run directory,
echo After an independent review: "%PY%" -B parallel_shadow_v1.py record-review "%RUN%" --result PASS^|FAIL --review review.md
echo then: "%PY%" -B training_run_history.py finalize "%RUN%" --status research_only --register
set "RC=0"
goto end

:evaluate
if "%~2"=="" (
  echo Usage: run_parallel_shadow.bat evaluate training_runs\^<last interim run^>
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
echo After the review: "%PY%" -B parallel_shadow_v1.py record-review "%RUN%" --result PASS^|FAIL --review review.md
echo then: "%PY%" -B training_run_history.py finalize "%RUN%" --status research_only --register
set "RC=0"
goto end

:failed
echo [FAIL] parallel_shadow_v1.py stopped; see the message above.
if defined RUN echo Finalize the run as aborted: "%PY%" -B training_run_history.py finalize "%RUN%" --status aborted --aborted-reason "parallel_shadow_v1 stopped" --register
:end
pause
exit /b %RC%
