@echo off
rem gold_long_train_v2: research retrain with the T-007/T-008 fixes (T-013). USER only; Claude/Codex never start it.
rem Reads MT5 bars, trains two XGBoost models, writes ONLY into a new training_runs\<run_id> directory.
rem Does not touch gemini.py, gold_long_recent_candidate_xgb.json or any running service. Result is research_only.
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%~dp0..\數據\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [FAIL] Repository Python is missing.
  goto done
)

echo [1/4] Git state (AGENTS.md: commit and push before a formal run)
git status --short
git log --oneline -1

echo [2/4] Offline self-tests
"%PY%" -B -m unittest test_gold_long_train_v2
if errorlevel 1 (
  echo [FAIL] Self-tests failed; nothing trained.
  goto done
)

echo [3/4] Create run directory
for /f "delims=" %%i in ('"%PY%" -B training_run_history.py create --experiment gold_long_train_v2 --training-script gold_long_train_v2.py --command "python -B gold_long_train_v2.py --config gold_long_train_v2_config.json --run-dir <run_dir>" --argument "--config=gold_long_train_v2_config.json" --seed parity_sampling=20261217 --seed xgboost_random_state=42') do set "RUN=%%i"
if not defined RUN (
  echo [FAIL] training_run_history create failed.
  goto done
)
echo Run directory: %RUN%

echo [4/4] Train and evaluate (about 20-40 minutes)
"%PY%" -B gold_long_train_v2.py --config gold_long_train_v2_config.json --run-dir "%RUN%" > "%RUN%\stdout.log" 2>&1
if errorlevel 1 (
  echo [FAIL] Training aborted; see %RUN%\stdout.log
  "%PY%" -B training_run_history.py finalize "%RUN%" --status aborted --aborted-reason "gold_long_train_v2 exited with an error" --register
  if errorlevel 1 echo [FAIL] Could not finalize the aborted run; tell Claude/Codex: %RUN%
  goto done
)
type "%RUN%\report.md"

echo.
echo Training finished. NOT finalized yet (AGENTS.md: independent review first).
echo Tell Claude/Codex the run directory: %RUN%
echo After the review, record it and finalize:
echo   "%PY%" -B gold_long_train_v2.py --record-review "%RUN%" --result PASS^|FAIL --review review.md
echo   "%PY%" -B training_run_history.py finalize "%RUN%" --status research_only --model "%RUN%\model.json" --register
echo   "%PY%" -B training_run_history.py validate "%RUN%"
:done
echo Press any key to close.
pause >nul
endlocal
