param([switch]$MemoryOnly)
$ErrorActionPreference = 'Stop'
function Read-BridgeSetting($file, $name) {
    $entry = Get-Content -LiteralPath $file | Where-Object { $_ -match "^$name=" } | Select-Object -First 1
    if (!$entry) { throw "Missing $name" }
    return $entry.Substring($name.Length + 1).Trim().Trim('"').Trim("'")
}
# Keep secrets confined to the child launch. Restore the invoking shell on failure too.
$settings = 'BRIDGE_GATEWAY_TOKEN','GEMINI_API_KEY','GEMINI_MODEL','BRIDGE_RUNTIME_DB_URL','BRIDGE_DB_CA_FILE'
$previous = @{}
foreach ($name in $settings) {
    $previous[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
}
Push-Location "$PSScriptRoot/.."
try {
    $env:BRIDGE_GATEWAY_TOKEN = Read-BridgeSetting 'apps/web/.env.local' 'BRIDGE_GATEWAY_TOKEN'
    $env:GEMINI_API_KEY = Read-BridgeSetting '.env' 'GEMINI_API_KEY'
    if (!$env:BRIDGE_GATEWAY_TOKEN -or !$env:GEMINI_API_KEY) { throw 'Missing server configuration' }
    $env:GEMINI_MODEL = 'gemini-3.1-flash-lite'
    if ($MemoryOnly) {
        Remove-Item Env:BRIDGE_RUNTIME_DB_URL -ErrorAction SilentlyContinue
        Write-Host 'Storage: volatile memory'
    } else {
        foreach ($name in 'BRIDGE_RUNTIME_DB_URL', 'BRIDGE_DB_CA_FILE') {
            if (![Environment]::GetEnvironmentVariable($name)) {
                [Environment]::SetEnvironmentVariable($name, (Read-BridgeSetting '.env' $name), 'Process')
            }
        }
        Write-Host 'Storage: restricted PostgreSQL'
    }
    Set-Location apps/api
    ../../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --no-access-log
} finally {
    Pop-Location
    foreach ($name in $settings) {
        [Environment]::SetEnvironmentVariable($name, $previous[$name], 'Process')
    }
}
