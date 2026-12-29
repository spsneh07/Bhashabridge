<#
.SYNOPSIS
Starts BhashaBridge release API and web app locally in isolated in-memory mode.

.DESCRIPTION
Default mode is strictly provider-free (strips Gemini keys and model settings).
Pass -Production to build and start optimized Next.js locally with the same in-memory API.
Pass -Live to enable live Gemini evaluation on the API child only.
In -Live mode, discovers existing .env files in the release repo and sibling
original repo, loading ONLY GEMINI_API_KEY, GOOGLE_API_KEY and GEMINI_MODEL
(never database, CA or Supabase keys).
Precedence:
  Model: -GeminiModel arg > process env GEMINI_MODEL > .env GEMINI_MODEL > API default
  Key:   process env > .env > secure masked prompt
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
  [switch]$EnableCandidateSubjects,
  [switch]$SelfTest,
  [switch]$Production
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$parentDir = Split-Path $repoRoot -Parent
$apiDir = Join-Path $repoRoot "apps\api"
$webDir = Join-Path $repoRoot "apps\web"

if (-not (Test-Path $apiDir) -or -not (Test-Path $webDir)) {
  throw "Expected apps\api and apps\web under $repoRoot"
}

function Find-Python {
  $candidates = @(
    (Join-Path $repoRoot ".venv\Scripts\python.exe"),
    (Join-Path $apiDir ".venv\Scripts\python.exe"),
    (Join-Path $parentDir "BhashaBridge\.venv\Scripts\python.exe")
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

function Read-AllowedDotEnv {
  # Only reads GEMINI_API_KEY, GOOGLE_API_KEY and GEMINI_MODEL.
  # Never loads database, DSN, CA or any other key.
  $allowed = @("GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL")
  $candidates = @(
    (Join-Path $apiDir ".env"),
    (Join-Path $repoRoot ".env"),
    (Join-Path $parentDir "BhashaBridge\apps\api\.env"),
    (Join-Path $parentDir "BhashaBridge\.env")
  )
  $values = @{}
  $sources = @{}
  foreach ($file in $candidates) {
    if (-not (Test-Path $file)) { continue }
    $lines = Get-Content -Path $file -ErrorAction SilentlyContinue
    foreach ($rawLine in $lines) {
      $line = $rawLine.Trim()
      if (-not $line -or $line.StartsWith("#")) { continue }
      if ($line -match '^export\s+') { $line = ($line -replace '^export\s+', '').Trim() }
      $eqIdx = $line.IndexOf("=")
      if ($eqIdx -lt 1) { continue }
      $key = $line.Substring(0, $eqIdx).Trim()
      if ($allowed -notcontains $key) { continue }
      if ($values.ContainsKey($key)) { continue }
      $val = $line.Substring($eqIdx + 1).Trim()
      if (
        ($val.Length -ge 2 -and $val.StartsWith('"') -and $val.EndsWith('"')) -or
        ($val.Length -ge 2 -and $val.StartsWith("'") -and $val.EndsWith("'"))
      ) {
        $val = $val.Substring(1, $val.Length - 2).Trim()
      }
      if ($val) {
        $values[$key] = $val
        $sources[$key] = $file
      }
    }
  }
  return @{ Values = $values; Sources = $sources }
}

function Get-SafeModelName {
  param([string]$Model)
  if (-not $Model) { return "(API default: gemini-3.1-flash-lite)" }
  if ($Model -match '^[A-Za-z0-9._:/-]{1,80}$') { return $Model }
  return "(custom)"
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
  "BRIDGE_ENABLE_OHMS_LAW",
  "BRIDGE_ENABLE_LIMITING_REACTANT",
  "NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW",
  "NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT",
  "API_BASE_URL",
  "BRIDGE_ENV",
  "BRIDGE_LOCAL_PROVIDER_FREE",
  "BB_SMOKE_BASE",
  "BB_SMOKE_CANDIDATES"
)

# Save caller environment so nothing leaks after exit.
$savedEnv = @{}
foreach ($name in $stripVars) {
  $item = Get-Item -Path "Env:$name" -ErrorAction SilentlyContinue
  $savedEnv[$name] = if ($null -ne $item) { $item.Value } else { $null }
}

# Resolve live Gemini settings ONLY when -Live is passed.
# Precedence:
#   Model: -GeminiModel arg > process env > .env > API default
#   Key:   process env > .env > secure masked prompt
$liveKey = $null
$liveKeySource = "none"
$liveKeyEnvName = "GEMINI_API_KEY"
$liveModel = $null
$liveModelSource = "default"

if ($Live) {
  $dotEnv = Read-AllowedDotEnv

  if ($savedEnv["GEMINI_API_KEY"] -and $savedEnv["GEMINI_API_KEY"].Trim()) {
    $liveKey = $savedEnv["GEMINI_API_KEY"].Trim()
    $liveKeyEnvName = "GEMINI_API_KEY"
    $liveKeySource = "process env"
  } elseif ($savedEnv["GOOGLE_API_KEY"] -and $savedEnv["GOOGLE_API_KEY"].Trim()) {
    $liveKey = $savedEnv["GOOGLE_API_KEY"].Trim()
    $liveKeyEnvName = "GOOGLE_API_KEY"
    $liveKeySource = "process env"
  } elseif ($dotEnv.Values.ContainsKey("GEMINI_API_KEY")) {
    $liveKey = $dotEnv.Values["GEMINI_API_KEY"]
    $liveKeyEnvName = "GEMINI_API_KEY"
    $liveKeySource = $dotEnv.Sources["GEMINI_API_KEY"]
  } elseif ($dotEnv.Values.ContainsKey("GOOGLE_API_KEY")) {
    $liveKey = $dotEnv.Values["GOOGLE_API_KEY"]
    $liveKeyEnvName = "GOOGLE_API_KEY"
    $liveKeySource = $dotEnv.Sources["GOOGLE_API_KEY"]
  } else {
    $liveKey = Read-SecretPlaintext -Prompt "Enter GEMINI_API_KEY for local live API testing (input hidden)"
    $liveKeyEnvName = "GEMINI_API_KEY"
    $liveKeySource = "prompt"
  }

  if (-not $liveKey -or -not $liveKey.Trim()) {
    throw "Live mode requires a non-empty GEMINI_API_KEY (or GOOGLE_API_KEY)."
  }
  $liveKey = $liveKey.Trim()

  if ($GeminiModel -and $GeminiModel.Trim()) {
    $liveModel = $GeminiModel.Trim()
    $liveModelSource = "-GeminiModel arg"
  } elseif ($savedEnv["GEMINI_MODEL"] -and $savedEnv["GEMINI_MODEL"].Trim()) {
    $liveModel = $savedEnv["GEMINI_MODEL"].Trim()
    $liveModelSource = "process env"
  } elseif ($dotEnv.Values.ContainsKey("GEMINI_MODEL")) {
    $candidateModel = $dotEnv.Values["GEMINI_MODEL"]
    if ($candidateModel -match '^(?i)(your_selected_model|your[_-].*model|<.*>)$') {
      Write-Warning "Ignoring placeholder GEMINI_MODEL in $($dotEnv.Sources["GEMINI_MODEL"]); using API default (gemini-3.1-flash-lite)."
    } else {
      $liveModel = $candidateModel
      $liveModelSource = $dotEnv.Sources["GEMINI_MODEL"]
    }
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
    $modelDisplay = Get-SafeModelName -Model $liveModel
    Write-Host "  Key:    $liveKeyEnvName (source: $liveKeySource, len: $($liveKey.Length))"
    Write-Host "  Model:  $modelDisplay (source: $liveModelSource)"
  }

  # Inject Gemini credentials ONLY for the API child process.
  if ($Live) {
    Set-Item -Path "Env:$liveKeyEnvName" -Value $liveKey
    if ($liveModel) {
      $env:GEMINI_MODEL = $liveModel
    }
  }

  # Inject backend candidate subject flags ONLY for the API child process when explicitly opted in.
  if ($EnableCandidateSubjects) {
    $env:BRIDGE_ENABLE_OHMS_LAW = "1"
    $env:BRIDGE_ENABLE_LIMITING_REACTANT = "1"
  }

  # Sanitized child-env check using the exact Python runtime and API environment (never prints secret values).
  $diagJson = @'
import json, os
key_name = "GEMINI_API_KEY" if os.getenv("GEMINI_API_KEY") else ("GOOGLE_API_KEY" if os.getenv("GOOGLE_API_KEY") else None)
key_val = os.getenv(key_name) if key_name else ""
phys = os.getenv("BRIDGE_ENABLE_OHMS_LAW") == "1"
chem = os.getenv("BRIDGE_ENABLE_LIMITING_REACTANT") == "1"
web_leak = any(bool(os.getenv(k)) for k in ("NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW", "NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT"))
print(json.dumps({
    "bridge_env": os.getenv("BRIDGE_ENV"),
    "gateway_token_present": bool(os.getenv("BRIDGE_GATEWAY_TOKEN")),
    "api_key_present": bool(key_val),
    "api_key_var": key_name,
    "api_key_len": len(key_val),
    "gemini_model": os.getenv("GEMINI_MODEL") or "(default)",
    "hosted_db_present": any(bool(os.getenv(k)) for k in ("SUPABASE_DB_URL", "DATABASE_URL", "BRIDGE_RUNTIME_DB_URL", "BRIDGE_MIGRATION_DB_URL")),
    "candidates_enabled": phys and chem,
    "candidates_partial": phys != chem,
    "web_candidate_leak": web_leak,
}))
'@ | & $pythonExe -
  if ($LASTEXITCODE -ne 0) {
    throw "API child environment diagnostic failed."
  }
  $diag = $diagJson | ConvertFrom-Json
  if ($diag.hosted_db_present) {
    throw "Refusing to start: hosted database credential leaked into API child environment."
  }
  if (-not $diag.gateway_token_present) {
    throw "Refusing to start: BRIDGE_GATEWAY_TOKEN missing in API child environment."
  }
  if ($Live -and -not $diag.api_key_present) {
    throw "Refusing to start: Gemini API key missing in API child environment."
  }
  if (-not $Live -and $diag.api_key_present) {
    throw "Refusing to start: Gemini API key leaked into provider-free API child environment."
  }
  if ($diag.candidates_partial -or $diag.web_candidate_leak -or ($diag.candidates_enabled -ne [bool]$EnableCandidateSubjects)) {
    throw "Refusing to start: candidate subject flag mismatch in API child environment."
  }
  $diagKeyVar = if ($diag.api_key_var) { $diag.api_key_var } else { "none" }
  Write-Host ("API child env OK: bridge_env={0} gateway={1} key_present={2} key_var={3} key_len={4} model={5} hosted_db={6} candidates_enabled={7}" -f `
    $diag.bridge_env, $diag.gateway_token_present, $diag.api_key_present, `
    $diagKeyVar, $diag.api_key_len, $diag.gemini_model, $diag.hosted_db_present, $diag.candidates_enabled)

  $apiProc = Start-Process -FilePath $pythonExe `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$ApiPort" `
    -WorkingDirectory $apiDir `
    -PassThru `
    -NoNewWindow

  # Strip Gemini credentials and backend candidate flags immediately so the web child never inherits them.
  Remove-Item Env:GEMINI_API_KEY, Env:GOOGLE_API_KEY, Env:GEMINI_MODEL, Env:GOOGLE_GENAI_USE_VERTEXAI, Env:BRIDGE_ENABLE_OHMS_LAW, Env:BRIDGE_ENABLE_LIMITING_REACTANT -ErrorAction SilentlyContinue
  $liveKey = $null
  if ($Live) {
    Remove-Item Env:BRIDGE_LOCAL_PROVIDER_FREE -ErrorAction SilentlyContinue
  } else {
    $env:BRIDGE_LOCAL_PROVIDER_FREE = "1"
  }
  if ($EnableCandidateSubjects) {
    $env:NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW = "1"
    $env:NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT = "1"
  } else {
    Remove-Item Env:NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW, Env:NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT -ErrorAction SilentlyContinue
  }

  # Verify web child env has zero Gemini, hosted DB, or backend candidate credentials.
  $webEnvLeaks = @("GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL", "SUPABASE_DB_URL", "DATABASE_URL", "BRIDGE_RUNTIME_DB_URL", "BRIDGE_ENABLE_OHMS_LAW", "BRIDGE_ENABLE_LIMITING_REACTANT") |
    Where-Object { [bool](Get-Item -Path "Env:$_" -ErrorAction SilentlyContinue) }
  if ($webEnvLeaks) {
    throw "Refusing to start web child: leaked env vars $($webEnvLeaks -join ', ')"
  }
  $webPhys = (Get-Item -Path "Env:NEXT_PUBLIC_BRIDGE_ENABLE_OHMS_LAW" -ErrorAction SilentlyContinue).Value -eq "1"
  $webChem = (Get-Item -Path "Env:NEXT_PUBLIC_BRIDGE_ENABLE_LIMITING_REACTANT" -ErrorAction SilentlyContinue).Value -eq "1"
  $webCandidatesEnabled = $webPhys -and $webChem
  if (($webPhys -ne $webChem) -or ($webCandidatesEnabled -ne [bool]$EnableCandidateSubjects)) {
    throw "Refusing to start web child: candidate subject flag mismatch."
  }
  Write-Host ("Web child env OK: gemini_present=False hosted_db=False gateway=True candidates_enabled={0}" -f $webCandidatesEnabled)

  if ($Production) {
    # Next loads web dotenv files independently of the sanitized process environment.
    foreach ($file in ".env", ".env.local", ".env.production", ".env.production.local") {
      if (Test-Path -LiteralPath (Join-Path $webDir $file)) {
        throw "Isolated -Production requires apps/web without $file."
      }
    }
    # NEXT_PUBLIC candidate flags are compiled into the build.
    Push-Location -LiteralPath $webDir
    try {
      & npm.cmd run build
      if ($LASTEXITCODE -ne 0) { throw "Next.js production build failed." }
    } finally {
      Pop-Location
    }
  }

  $webArgs = if ($Production -or $SelfTest) {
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
const candidatesEnabled = process.env.BB_SMOKE_CANDIDATES === "1";
async function checkSubject(label, kind) {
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
async function run() {
  for (const [label, kind] of [["Biology", "biology"], ["Mathematics", "math"]]) {
    await checkSubject(label, kind);
  }
  if (candidatesEnabled) {
    for (const [label, kind] of [["Physics", "physics"], ["Chemistry", "chemistry"]]) {
      await checkSubject(label, kind);
    }
  } else {
    for (const [label, kind] of [["Physics", "physics"], ["Chemistry", "chemistry"]]) {
      const form = new FormData();
      form.set("kind", kind);
      form.set("language", "en");
      const post = await fetch(`${base}/api/material`, {
        method: "POST",
        headers: { Origin: base },
        body: form,
      });
      if (post.status !== 422) {
        throw new Error(`Expected ${label} POST /api/material to return 422 when disabled, got ${post.status}`);
      }
      console.log(`CHECK OK: ${label} disabled by default (422)`);
    }
  }
}
run().catch(err => {
  console.error(err.message || err);
  process.exit(1);
});
'@
  $env:BB_SMOKE_BASE = "http://127.0.0.1:$WebPort"
  $env:BB_SMOKE_CANDIDATES = if ($EnableCandidateSubjects) { "1" } else { "0" }
  $smokeScript | node --input-type=module
  if ($LASTEXITCODE -ne 0) {
    throw "Authenticated frontend connectivity check failed."
  }
  Remove-Item Env:BB_SMOKE_BASE, Env:BB_SMOKE_CANDIDATES -ErrorAction SilentlyContinue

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
  Remove-Item Env:BB_SMOKE_BASE, Env:BB_SMOKE_CANDIDATES -ErrorAction SilentlyContinue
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
