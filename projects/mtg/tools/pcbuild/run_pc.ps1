param([int]$TimeoutSec = 90)
# Reusable native headless TestSuite runner. Reads bin/Res/test/_tests.txt (+ autorun.flag),
# runs Wagic.exe, polls bin/User/test/results.html until all tests reported or timeout, prints results.
# $bin is resolved relative to this script (projects/mtg/tools/pcbuild -> ../../bin), so it works from any checkout.
$ErrorActionPreference = "SilentlyContinue"
$bin = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\..\bin"))
$res = "$bin\Res\test"
$out = "$bin\User\test\results.html"
$expected = (Get-Content "$res\_tests.txt" | Where-Object { $_ -and ($_ -notmatch '^\s*#') }).Count
Remove-Item $out -ErrorAction SilentlyContinue
$sw = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath "$bin\Wagic.exe" -WorkingDirectory $bin -PassThru -WindowStyle Minimized -RedirectStandardOutput "$bin\stdout.txt" -RedirectStandardError "$bin\stderr.txt"
$done = $false
while ($sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
  Start-Sleep -Milliseconds 400
  if (Test-Path $out) {
    $c = ([regex]::Matches((Get-Content $out -Raw), "==Test ")).Count
    if ($c -ge $expected) { Start-Sleep -Milliseconds 300; $done = $true; break }
  }
}
if (!$p.HasExited) { $p.Kill() }
$sw.Stop()
Write-Output ("=== elapsed={0:N1}s  done={1}  expected_tests={2} ===" -f $sw.Elapsed.TotalSeconds, $done, $expected)
if (Test-Path $out) { (Get-Content $out -Raw) -replace '<[^>]+>','' -split "`n" | Where-Object { $_ -match '\S' } }
