@echo off
rem Parallel shadow v1 data-health monitor (GOLD_S4_PROTOCOL_V5 section 4, class 1). MONITORING ONLY: gate check, read-only
rem MT5 probe, weekly cumulative snapshot. Never computes a strategy result, never sends orders, never commits.
rem Run daily by Task Scheduler task "XM_parallel_shadow_monitor"; safe to run by hand at any time.
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
if not exist "forward_reports\parallel_shadow_v1_monitor" mkdir "forward_reports\parallel_shadow_v1_monitor"
"%~dp0.venv\Scripts\python.exe" -B parallel_shadow_monitor_v1.py daily >> "forward_reports\parallel_shadow_v1_monitor\monitor_stdout.log" 2>&1
exit /b %ERRORLEVEL%
