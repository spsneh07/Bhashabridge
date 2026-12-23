<#
.SYNOPSIS
Starts BhashaBridge release API and web app locally in isolated in-memory mode.

.DESCRIPTION
Default mode is strictly provider-free (strips Gemini keys and model settings).
Pass -Live to enable live Gemini evaluation on the API child only using an
existing GEMINI_API_KEY / GOOGLE_API_KEY or a secure masked prompt.
Both modes force BRIDGE_ENV=development (in-memory storage), strip hosted DB,
runtime DSN, CA and Supabase credentials from child processes, share one
ephemeral cryptographically random BRIDGE_GATEWAY_TOKEN via process environment
only, guard occupied ports without killing unrelated processes, verify health
and authenticated frontend connectivity, and shut down only owned processes.
#>
[CmdletBinding()]
param(
  [int]$ApiPort = 8001,
  [int]$WebPort = 3000,
  [switch]$Live,
  [string]$GeminiModel = "",
  [switch]$SelfTest
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$apiDir = Join-Path $repoRoot "apps\api"
$webDir = Join-Path $repoRoot "apps\web"

if (-not (Test-Path $apiDir) -or -not (Test-Path $webDir)) {
  throw "Expected apps\api and apps\web under $repoRoot"
}

function Find-Python {
  $candidates = @(
    (Join-Path $repoRoot ".venv\Scripts\python.exe"),
    (Join-Path $apiDir ".venv\Scripts\python.exe"),
    (Join-Path (Split-Path $repoRoot -Parent) "BhashaBridge\.venv\Scripts\python.exe")
  )
  foreach ($path in $candidates) {
    if (Test-Path $path) {
      return (Resolve-Path $path).Path
    }
  }
  throw "Python virtualenv not found. Create .venv with Python 3.12+ and install apps\api\requirements.txt."
}

function Assert-PortFree {
  param([int]$Port, [string]$Label)
  $existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
  if ($existing) {
    $pids = ($existing | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
    throw "Port $Port ($Label) is already in use by PID(s): $pids. Stop that process manually or pass a different port; this script will not kill unrelated processes."
  }
}

function Read-SecretPlaintext {
  param([string]$Prompt)
  $secure = Read-Host -Prompt $Prompt -AsSecureString
  $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
  try {
    return [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
  } finally {
    if ($bstr -ne [IntPtr]::Zero) {
      [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
    $secure.Dispose()
  }
}

$pythonExe = Find-Python
Assert-PortFree -Port $ApiPort -Label "API"
Assert-PortFree -Port $WebPort -Label "Web"

# Variables stripped so child processes stay strictly local and in-memory.
$stripVars = @(
  "SUPABASE_DB_URL",
  "DATABASE_URL",
  "BRIDGE_RUNTIME_DB_URL",
  "BRIDGE_MIGRATION_DB_URL",
  "BRIDGE_DB_CA_PATH",
  "BRIDGE_DB_CA_CERT",
  "BRIDGE_GATEWAY_TOKEN",
  "PGSSLROOTCERT",
  "PGSSLMODE",
  "PGHOST",
  "PGPORT",
  "PGUSER",
  "PGPASSWORD",
  "PGDATABASE",
  "POSTGRES_URL",
  "POSTGRES_URL_NON_POOLING",
  "SUPABASE_SERVICE_ROLE_KEY",
  "NEXT_PUBLIC_SUPABASE_URL",
  "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
  "ENABLE_SUPABASE_EXAMPLE",
  "GEMINI_API_KEY",
  "GOOGLE_API_KEY",
  "GEMINI_MODEL",
  "GOOGLE_GENAI_USE_VERTEXAI",
  "API_BASE_URL",
  "BRIDGE_ENV"
)

# Save caller environment so nothing leaks after exit.
$savedEnv = @{}
foreach ($name in $stripVars) {
  $item = Get-Item -Path "Env:$name" -ErrorAction SilentlyContinue
  $savedEnv[$name] = if ($null -ne $item) { $item.Value } else { $null }
}

# Capture live Gemini inputs BEFORE stripping caller environment (only when -Live).
$liveKey = $null
$liveModel = $null
if ($Live) {
  if ($savedEnv["GEMINI_API_KEY"]) {
    $liveKey = $savedEnv["GEMINI_API_KEY"]
  } elseif ($savedEnv["GOOGLE_API_KEY"]) {
    $liveKey = $savedEnv["GOOGLE_API_KEY"]
  } else {
    $liveKey = Read-SecretPlaintext -Prompt "Enter GEMINI_API_KEY for local live API testing (input hidden)"
  }
  if (-not $liveKey -or -not $liveKey.Trim()) {
    throw "Live mode requires a non-empty GEMINI_API_KEY (or GOOGLE_API_KEY)."
  }
  $liveKey = $liveKey.Trim()
  if ($GeminiModel -and $GeminiModel.Trim()) {
    $liveModel = $GeminiModel.Trim()
  } elseif ($savedEnv["GEMINI_MODEL"] -and $savedEnv["GEMINI_MODEL"].Trim()) {
    $liveModel = $savedEnv["GEMINI_MODEL"].Trim()
  }
}

$apiProc = $null
$webProc = $null

try {
  foreach ($name in $stripVars) {
    Remove-Item -Path "Env:$name" -ErrorAction SilentlyContinue
  }

  # Cryptographically random ephemeral token — never printed or written to disk.
  $tokenBytes = New-Object byte[] 32
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  try {
    $rng.GetBytes($tokenBytes)
  } finally {
    $rng.Dispose()
  }
  $gatewayToken = ([System.BitConverter]::ToString($tokenBytes) -replace "-", "").ToLowerInvariant()

  $env:BRIDGE_ENV = "development"
  $env:BRIDGE_GATEWAY_TOKEN = $gatewayToken
  $env:API_BASE_URL = "http://127.0.0.1:$ApiPort"

  $modeLabel = if ($Live) { "LOCAL IN-MEMORY · LIVE GEMINI (API only)" } else { "LOCAL IN-MEMORY · PROVIDER-FREE" }
  Write-Host "Starting BhashaBridge [$modeLabel]..."
  Write-Host "  Repo:   $repoRoot"
  Write-Host "  Python: $pythonExe"
  Write-Host "  API:    http://127.0.0.1:$ApiPort"
  Write-Host "  Web:    http://127.0.0.1:$WebPort"
  if ($Live) {
    $modelDisplay = if ($liveModel) { $liveModel } else { "(API default: gemini-3.1-flash-lite)" }
    Write-Host "  Model:  $modelDisplay"
  }

  # Inject Gemini credentials ONLY for the API child process.
  if ($Live) {
    $env:GEMINI_API_KEY = $liveKey
    if ($liveModel) {
      $env:GEMINI_MODEL = $liveModel
    }
  }
  $apiProc = Start-Process -FilePath $pythonExe `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$ApiPort" `
    -WorkingDirectory $apiDir `
    -PassThru `
    -NoNewWindow

  # Strip Gemini credentials immediately so the web child never inherits them.
  Remove-Item Env:GEMINI_API_KEY, Env:GOOGLE_API_KEY, Env:GEMINI_MODEL, Env:GOOGLE_GENAI_USE_VERTEXAI -ErrorAction SilentlyContinue
  $liveKey = $null

  $webArgs = if ($SelfTest) {
    @("run", "start", "--", "--hostname", "127.0.0.1", "--port", "$WebPort")
  } else {
    @("run", "dev", "--", "--hostname", "127.0.0.1", "--port", "$WebPort")
  }
  $webProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList $webArgs `
    -WorkingDirectory $webDir `
    -PassThru `
    -NoNewWindow

  # Wait for FastAPI /health
  $apiHealth = $null
  for ($i = 0; $i -lt 50; $i++) {
    if ($apiProc.HasExited) { throw "API process exited early with code $($apiProc.ExitCode)." }
    try {
      $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$ApiPort/health" -UseBasicParsing -TimeoutSec 2
      if ($resp.StatusCode -eq 200) {
        $apiHealth = $resp.Content
        break
      }
    } catch {}
    Start-Sleep -Milliseconds 400
  }
  if (-not $apiHealth) { throw "API did not become healthy on http://127.0.0.1:$ApiPort/health" }
  Write-Host "API health OK: $apiHealth"

  # Wait for Next.js /
  $webOk = $false
  for ($i = 0; $i -lt 60; $i++) {
    if ($webProc.HasExited) { throw "Web process exited early with code $($webProc.ExitCode)." }
    try {
      $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$WebPort/" -UseBasicParsing -TimeoutSec 2
      if ($resp.StatusCode -eq 200) {
        $webOk = $true
        break
      }
    } catch {}
    Start-Sleep -Milliseconds 400
  }
  if (-not $webOk) { throw "Web server did not become ready on http://127.0.0.1:$WebPort/" }

  # Verify authenticated frontend -> API connectivity without calling Gemini or printing tokens.
  $smokeScript = @'
const base = process.env.BB_SMOKE_BASE;
async function run() {
  for (const [label, kind] of [["Biology", "biology"], ["Mathematics", "math"]]) {
    const form = new FormData();
    form.set("kind", kind);
    form.set("language", "en");
    const post = await fetch(`${base}/api/material`, {
      method: "POST",
      headers: { Origin: base },
      body: form,
    });
    if (!post.ok) {
      throw new Error(`${label} POST /api/material failed: ${post.status}`);
    }
    const setupId = post.headers.get("x-setup-id") || "";
    const cookies = post.headers.getSetCookie().map(c => c.split(";")[0]).join("; ");
    if (!cookies.includes("bb_material=")) {
      throw new Error(`${label} missing bb_material cookie`);
    }
    const get = await fetch(`${base}/api/material`, { headers: { Cookie: cookies } });
    if (!get.ok) {
      throw new Error(`${label} recovery GET /api/material failed: ${get.status}`);
    }
    const del = await fetch(`${base}/api/material`, {
      method: "DELETE",
      headers: { Origin: base, Cookie: cookies, "X-Setup-Id": setupId },
    });
    if (!del.ok) {
      throw new Error(`${label} cleanup DELETE /api/material failed: ${del.status}`);
    }
    console.log(`CHECK OK: ${label} setup (200), recovery (200), cleanup (200)`);
  }
}
run().catch(err => {
  console.error(err.message || err);
  process.exit(1);
});
'@
  $env:BB_SMOKE_BASE = "http://127.0.0.1:$WebPort"
  $smokeScript | node --input-type=module
  if ($LASTEXITCODE -ne 0) {
    throw "Authenticated frontend connectivity check failed."
  }
  Remove-Item Env:BB_SMOKE_BASE -ErrorAction SilentlyContinue

  # Confirm direct unauthenticated API access remains blocked (403 Private API)
  $directStatus = $null
  try {
    $directResp = Invoke-WebRequest -Uri "http://127.0.0.1:$ApiPort/openapi.json" -UseBasicParsing -TimeoutSec 2
    $directStatus = $directResp.StatusCode
  } catch {
    $directStatus = $_.Exception.Response.StatusCode.value__
  }
  if ($directStatus -ne 403) {
    throw "Expected direct unauthenticated /openapi.json to return 403, got $directStatus"
  }
  Write-Host "AUTH OK: direct unauthenticated API access returned 403 (Private API)."

  if ($SelfTest) {
    Write-Host "Self-test completed cleanly [$modeLabel]."
    exit 0
  }

  Write-Host ""
  Write-Host "BhashaBridge is ready [$modeLabel]:"
  Write-Host "  Home:         http://127.0.0.1:$WebPort/"
  Write-Host "  Offline demo: http://127.0.0.1:$WebPort/offline-demo  (no Gemini calls)"
  if ($Live) {
    Write-Host "  Live flow:    http://127.0.0.1:$WebPort/learn         (live Gemini evaluation enabled)"
  } else {
    Write-Host "  Setup page:   http://127.0.0.1:$WebPort/learn         (evaluation requires -Live)"
  }
  Write-Host "Press Ctrl+C to stop both processes cleanly."

  while (-not $apiProc.HasExited -and -not $webProc.HasExited) {
    Start-Sleep -Seconds 1
  }
  if ($apiProc.HasExited) { throw "API process stopped unexpectedly (code $($apiProc.ExitCode))." }
  if ($webProc.HasExited) { throw "Web process stopped unexpectedly (code $($webProc.ExitCode))." }
} finally {
  $liveKey = $null
  Remove-Item Env:BB_SMOKE_BASE -ErrorAction SilentlyContinue
  if ($webProc -and -not $webProc.HasExited) {
    taskkill /PID $webProc.Id /T /F | Out-Null
    Write-Host "Stopped owned web process (PID $($webProc.Id))."
  }
  if ($apiProc -and -not $apiProc.HasExited) {
    taskkill /PID $apiProc.Id /T /F | Out-Null
    Write-Host "Stopped owned API process (PID $($apiProc.Id))."
  }
  foreach ($name in $stripVars) {
    $orig = $savedEnv[$name]
    if ($null -eq $orig) {
      Remove-Item -Path "Env:$name" -ErrorAction SilentlyContinue
    } else {
      Set-Item -Path "Env:$name" -Value $orig
    }
  }
}
