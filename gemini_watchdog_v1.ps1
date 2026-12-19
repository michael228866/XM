# Demo-only watchdog for gemini.py: restarts it when it exits, when the MT5 terminal restarted under it
# (its MT5 IPC session is then dead and gemini.py never re-initializes), or when it is stuck in an error loop.
# Never changes strategy code, risk settings or the account; start_gemini_background.ps1 does the starting,
# and gemini.py itself refuses non-demo accounts (require_demo_account).
param(
    [string]$XmTerminalPath = "D:\XM2\terminal64.exe",
    [int]$IntervalSeconds = 60,
    [int]$MinRestartGapMinutes = 10,
    [int]$StuckErrorLines = 36,
    [switch]$Once
)

$ErrorActionPreference = "Stop"
$BaseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Launcher = Join-Path $BaseDir "start_gemini_background.ps1"
$Gemini = Join-Path $BaseDir "gemini.py"
$LogDir = Join-Path $BaseDir "runtime_logs"
$Log = Join-Path $LogDir "gemini_watchdog.log"
$Stdout = Join-Path $LogDir "gemini_stdout.log"
$Stderr = Join-Path $LogDir "gemini_stderr.log"
$script:lastRestart = [datetime]::MinValue
$script:restarts = @()   # restart times; 3 within 60 minutes pause restarts (no restart loop)

function Write-Log([string]$m) {
    Add-Content -LiteralPath $Log -Value ("[{0:yyyy-MM-dd HH:mm:ss}] {1}" -f (Get-Date), $m) -Encoding UTF8
}

function Get-State {
    $ps = @(Get-CimInstance Win32_Process)
    [pscustomobject]@{
        Terminal = $ps | Where-Object { $_.ExecutablePath -and $_.ExecutablePath -ieq $XmTerminalPath } | Select-Object -First 1
        Gemini   = $ps | Where-Object { $_.Name -like "python*" -and $_.CommandLine -and
                                        $_.CommandLine.IndexOf($Gemini, [StringComparison]::OrdinalIgnoreCase) -ge 0 } |
                         Select-Object -First 1
    }
}

function Test-Stuck {
    if (-not (Test-Path -LiteralPath $Stdout)) { return $false }
    $f = Get-Item -LiteralPath $Stdout
    if (((Get-Date) - $f.LastWriteTime).TotalMinutes -gt 3) { return $false }
    $tail = @(Get-Content -LiteralPath $Stdout -Tail $StuckErrorLines)
    return $tail.Count -ge $StuckErrorLines -and -not ($tail | Where-Object { $_ -notlike "Error:*" })
}

function Get-Reason($s) {
    if (-not $s.Terminal) { return "terminal not running" }
    if (-not $s.Gemini) { return "gemini.py not running" }
    if ($s.Terminal.CreationDate -gt $s.Gemini.CreationDate) { return "terminal restarted after gemini.py started" }
    if (Test-Stuck) { return "last $StuckErrorLines stdout lines are all Error:" }
    return $null
}

function Invoke-Check {
    $s = Get-State
    $reason = Get-Reason $s
    if (-not $reason) { return }
    if (((Get-Date) - $script:lastRestart).TotalMinutes -lt $MinRestartGapMinutes) {
        Write-Log "skip restart (gap < $MinRestartGapMinutes min): $reason"
        return
    }
    $script:restarts = @($script:restarts | Where-Object { ((Get-Date) - $_).TotalMinutes -lt 60 })
    if ($script:restarts.Count -ge 3) {
        Write-Log "restart loop suspected (3 restarts within 60 min), not restarting: $reason"
        return
    }
    $script:restarts += Get-Date
    Write-Log "restart: $reason"
    if ($s.Gemini) {
        Stop-Process -Id $s.Gemini.ProcessId -Force -Confirm:$false
        Start-Sleep -Seconds 3
    }
    # The launcher's redirect overwrites these, so keep the previous run's output.
    $stamp = Get-Date -Format "yyyyMMddHHmmss"
    foreach ($f in @($Stdout, $Stderr)) {
        if ((Test-Path -LiteralPath $f) -and (Get-Item -LiteralPath $f).Length -gt 0) {
            # A just-killed process can hold the file for a few seconds; a failed rotation must not block the restart.
            for ($i = 0; $i -lt 10; $i++) {
                try {
                    Rename-Item -LiteralPath $f -NewName ("{0}_{1}.log" -f [IO.Path]::GetFileNameWithoutExtension($f), $stamp)
                    break
                }
                catch { if ($i -eq 9) { Write-Log "log rotation failed, output will be overwritten: $f ($_)" } else { Start-Sleep -Seconds 1 } }
            }
        }
    }
    $script:lastRestart = Get-Date
    try {
        & $Launcher -XmTerminalPath $XmTerminalPath
        $n = Get-State
        Write-Log ("after restart: terminal={0} gemini={1}" -f $n.Terminal.ProcessId, $n.Gemini.ProcessId)
    }
    catch { Write-Log "launcher failed: $_" }
}

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
Write-Log "watchdog start pid=$PID interval=${IntervalSeconds}s"
do {
    try { Invoke-Check } catch { Write-Log "check failed: $_" }
    if (-not $Once) { Start-Sleep -Seconds $IntervalSeconds }
} while (-not $Once)
