[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('empty', '1sit', '1sit_far', '1walk', '2walk')]
    [string]$Scene,
    [string]$OutputDirectory = 'recordings'
)

# Poll a connected Windows WiFi interface using the original collection method.
$ErrorActionPreference = 'Stop'
$directory = New-Item -ItemType Directory -Path $OutputDirectory -Force
$file = Join-Path $directory.FullName "rssi_$Scene.txt"
# Use CreateNew so an existing recording cannot be overwritten or appended to.
$stream = [System.IO.File]::Open($file, [System.IO.FileMode]::CreateNew)
$writer = [System.IO.StreamWriter]::new($stream)
$clock = [System.Diagnostics.Stopwatch]::StartNew()
$count = 0
try {
    while ($clock.Elapsed.TotalSeconds -lt 300) {
        $response = netsh.exe wlan show interfaces
        if ($LASTEXITCODE -ne 0) { throw 'netsh could not query WiFi interfaces.' }
        $reading = $response | Select-String -Pattern '^\s*RSSI\s*:\s*(-?\d+)\s*$' | Select-Object -First 1
        if (!$reading) { throw 'No numeric RSSI field found. Check the WiFi connection and adapter output.' }
        $timestamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
        $writer.WriteLine("$timestamp  $($reading.Matches[0].Groups[1].Value)")
        $writer.Flush()
        $count++
        Start-Sleep -Milliseconds 500
    }
} finally {
    $writer.Dispose()
}
Write-Output "Saved $count readings to $file."
