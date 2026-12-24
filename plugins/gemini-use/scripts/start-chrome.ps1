param(
    [int]$Port = 9222,
    [string]$ProfileDir = "$env:USERPROFILE\.gemini-use\chrome-profile",
    [string]$StartUrl = "https://gemini.google.com/app"
)

$Candidates = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)
$ChromeBin = $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not $ChromeBin) {
    Write-Error "Google Chrome not found."
    exit 1
}

New-Item -ItemType Directory -Force -Path $ProfileDir | Out-Null
Write-Host "Launching Chrome with CDP on port $Port (profile: $ProfileDir)..."
Start-Process -FilePath $ChromeBin -ArgumentList @(
    "--remote-debugging-port=$Port",
    "--user-data-dir=`"$ProfileDir`"",
    "--no-first-run",
    $StartUrl
)
