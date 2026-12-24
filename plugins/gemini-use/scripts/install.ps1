param([string]$VenvDir = "")

$ErrorActionPreference = "Stop"

$PluginRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $PluginRoot
if (-not $VenvDir) { $VenvDir = Join-Path $PluginRoot ".venv" }

python -c "import sys; sys.exit(sys.version_info < (3, 11))"
if ($LASTEXITCODE -ne 0) { Write-Error "Python 3.11 or newer is required."; exit 1 }

Write-Host "[1/3] Creating Python virtual environment in $VenvDir ..."
python -m venv $VenvDir

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
Write-Host "[2/3] Installing dependencies (playwright) ..."
& $VenvPython -m pip install --upgrade pip | Out-Null
& $VenvPython -m pip install -r requirements.txt

$McpJsonPath = Join-Path $PluginRoot ".mcp.json"
$McpData = Get-Content $McpJsonPath -Raw | ConvertFrom-Json
$McpData.mcpServers.'gemini-use'.command = $VenvPython
$McpData | ConvertTo-Json -Depth 10 | Set-Content $McpJsonPath -Encoding UTF8

Write-Host "[3/3] Running plugin self-test suite ..."
& $VenvPython -m unittest discover -s tests -v

Write-Host ""
Write-Host "Setup complete!"
Write-Host "Next steps:"
Write-Host "  1) Start Chrome with the gemini_start_chrome tool, or .\scripts\start-chrome.ps1"
Write-Host "  2) Sign in to https://gemini.google.com/app once in that Chrome window"
Write-Host "  3) Restart Claude Code"
