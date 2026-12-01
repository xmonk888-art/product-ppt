[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('project', 'qa', 'doctor')]
    [string]$Tool,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ToolArgs
)

$ErrorActionPreference = 'Stop'
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$scriptMap = @{
    project = 'project_control.py'
    qa      = 'qa_all.py'
    doctor  = 'doctor.py'
}

function Test-PythonRuntime([string]$CandidatePath) {
    if (-not $CandidatePath -or -not (Test-Path -LiteralPath $CandidatePath -PathType Leaf)) { return $false }
    # Windows execution aliases are files, but can exit 9009 or open the Store.
    if ($CandidatePath -match '[\\/]AppData[\\/]Local[\\/]Microsoft[\\/]WindowsApps[\\/]python(?:3)?\.exe$') { return $false }
    $probe = New-Object System.Diagnostics.Process
    $probe.StartInfo = New-Object System.Diagnostics.ProcessStartInfo
    $probe.StartInfo.FileName = $CandidatePath
    $probe.StartInfo.Arguments = '-c "import sys; print(''CODEX_PYTHON_OK:%d.%d'' % sys.version_info[:2])"'
    $probe.StartInfo.UseShellExecute = $false
    $probe.StartInfo.CreateNoWindow = $true
    $probe.StartInfo.RedirectStandardOutput = $true
    $probe.StartInfo.RedirectStandardError = $true
    try {
        if (-not $probe.Start()) { return $false }
        if (-not $probe.WaitForExit(5000)) { $probe.Kill(); return $false }
        $output = $probe.StandardOutput.ReadToEnd().Trim()
        if ($probe.ExitCode -ne 0 -or $output -notmatch '^CODEX_PYTHON_OK:(\d+)\.(\d+)$') { return $false }
        return ([version]($Matches[1] + '.' + $Matches[2])) -ge [version]'3.10'
    } catch { return $false }
    finally { $probe.Dispose() }
}

$candidates = @()
if ($env:PRODUCT_PPT_PYTHON) {
    if (-not (Test-PythonRuntime $env:PRODUCT_PPT_PYTHON)) {
        throw 'PRODUCT_PPT_PYTHON must point to a working Python 3.10+ interpreter; the explicit override was not replaced.'
    }
    $candidates += $env:PRODUCT_PPT_PYTHON
} else {
    foreach ($commandName in @('python', 'python3')) {
        foreach ($command in @(Get-Command $commandName -CommandType Application -All -ErrorAction SilentlyContinue)) {
            $candidates += $command.Source
        }
    }
    $candidates += (Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
}
$python = $candidates | Select-Object -Unique | Where-Object { Test-PythonRuntime $_ } | Select-Object -First 1
if (-not $python) {
    throw 'Python runtime not found. Set PRODUCT_PPT_PYTHON or load the Codex workspace dependencies.'
}

$target = Join-Path $scriptDir $scriptMap[$Tool]
& $python -B -X utf8 $target @ToolArgs
exit $LASTEXITCODE
