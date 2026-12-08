#Requires -Version 5.1
<#
.SYNOPSIS
    Démarre Freqtrade en Docker et attend que l'API / FreqUI réponde sur http://127.0.0.1:8080.

.DESCRIPTION
    - vérifie que Docker tourne (démarre Docker Desktop au besoin) ;
    - vérifie que user_data/config.json existe ;
    - lance `docker compose up -d` ;
    - attend que /api/v1/ping réponde (HTTP 200) ;
    - affiche l'URL, le compte API et l'état du bot ; en cas d'échec, montre les logs.

.PARAMETER TimeoutSeconds
    Temps d'attente maximum (défaut 180 s) avant de considérer le démarrage comme un échec.

.PARAMETER Follow
    Reste attaché aux logs (`docker compose logs -f`) après un démarrage réussi.

.EXAMPLE
    .\go.ps1
    .\go.ps1 -Follow
#>
[CmdletBinding()]
param(
    [int]$TimeoutSeconds = 180,
    [switch]$Follow
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$ComposeFile = Join-Path $PSScriptRoot 'docker-compose.yml'
$ConfigFile = Join-Path $PSScriptRoot 'user_data\config.json'
$Url = 'http://127.0.0.1:8080'
$ContainerName = 'freqtrade'

function Write-Step { param([string]$Message) Write-Host "==> $Message" -ForegroundColor Cyan }
function Write-Ok { param([string]$Message) Write-Host "  OK   $Message" -ForegroundColor Green }
function Write-Warn { param([string]$Message) Write-Host "  ATTENTION  $Message" -ForegroundColor Yellow }
function Fail { param([string]$Message) Write-Host "  ERREUR  $Message" -ForegroundColor Red; exit 1 }

function Test-DockerDaemon {
    docker info --format '{{.ServerVersion}}' *> $null
    return ($LASTEXITCODE -eq 0)
}

function Get-ApiCredentials {
    try {
        $raw = Get-Content -LiteralPath $ConfigFile -Raw
        # freqtrade accepte les commentaires "//" : on les retire pour ConvertFrom-Json
        $json = [regex]::Replace($raw, '(?m)^\s*//.*$', '')
        $cfg = $json | ConvertFrom-Json
        $api = $cfg.PSObject.Properties['api_server']
        if (-not $api -or -not $api.Value) { return $null }
        $api = $api.Value
        $user = $api.PSObject.Properties['username']
        if (-not $user -or [string]::IsNullOrWhiteSpace([string]$user.Value)) { return $null }
        $pass = $api.PSObject.Properties['password']
        $password = if ($pass) { [string]$pass.Value } else { '' }
        return [pscustomobject]@{ Username = [string]$user.Value; Password = $password }
    }
    catch {
        return $null
    }
}

function Get-BotPing {
    param([hashtable]$Headers)
    try {
        $r = Invoke-WebRequest -Uri "$Url/api/v1/ping" -Headers $Headers -UseBasicParsing -TimeoutSec 5
        return [pscustomobject]@{ Status = [int]$r.StatusCode; Body = $r.Content }
    }
    catch {
        $ex = $_.Exception
        $response = $null
        if ($null -ne $ex -and $ex.PSObject.Properties['Response']) { $response = $ex.Response }
        if ($null -ne $response -and $response.PSObject.Properties['StatusCode']) {
            return [pscustomobject]@{ Status = [int]$response.StatusCode; Body = '' }
        }
        return [pscustomobject]@{ Status = 0; Body = '' }
    }
}

if (-not (Test-Path -LiteralPath $ComposeFile)) { Fail "docker-compose.yml introuvable : $ComposeFile" }
if (-not (Test-Path -LiteralPath $ConfigFile)) { Fail "user_data\config.json introuvable. Ce fichier est ignoré par git (user_data/*) : restaure-le ou recrée-le avant de lancer le bot." }
New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot 'user_data\logs') *> $null

Write-Step 'Vérification de Docker'
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Fail 'La commande docker est introuvable dans le PATH.' }

if (-not (Test-DockerDaemon)) {
    Write-Warn 'Le démon Docker ne répond pas, tentative de démarrage de Docker Desktop...'
    $desktop = @(
        "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe",
        "${env:ProgramFiles(x86)}\Docker\Docker\Docker Desktop.exe",
        'F:\Docker\bin\Docker Desktop.exe'
    ) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1

    if ($desktop) { Start-Process -FilePath $desktop | Out-Null }
    else { Write-Warn 'Docker Desktop introuvable : démarre-le manuellement.' }

    $limit = (Get-Date).AddSeconds(120)
    while ((Get-Date) -lt $limit -and -not (Test-DockerDaemon)) {
        Write-Host '.' -NoNewline
        Start-Sleep -Seconds 3
    }
    Write-Host ''
    if (-not (Test-DockerDaemon)) { Fail 'Docker ne répond toujours pas. Démarre Docker Desktop puis relance .\go.ps1.' }
}
Write-Ok 'Docker est disponible'

Write-Step 'Démarrage du conteneur (docker compose up -d)'
docker compose -f $ComposeFile up -d
if ($LASTEXITCODE -ne 0) { Fail 'docker compose up -d a échoué (voir les messages ci-dessus).' }

$credentials = Get-ApiCredentials
$headers = @{}
if ($credentials) {
    $token = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("$($credentials.Username):$($credentials.Password)"))
    $headers['Authorization'] = "Basic $token"
}
else {
    Write-Warn 'Aucun compte api_server trouvé dans user_data/config.json : la vérification se fera sans authentification.'
}

Write-Step "Attente de $Url (max $TimeoutSeconds s)"
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$ping = $null
while ((Get-Date) -lt $deadline) {
    $ping = Get-BotPing -Headers $headers
    if ($ping.Status -eq 200) { break }
    if ($ping.Status -eq 401) {
        Write-Host ''
        Write-Warn 'Le serveur répond mais refuse les identifiants (401) : vérifie api_server.username / api_server.password dans user_data/config.json.'
        break
    }
    Write-Host '.' -NoNewline
    Start-Sleep -Seconds 2
}
Write-Host ''

if ($null -eq $ping -or $ping.Status -ne 200) {
    Write-Warn "Le bot n'a pas répondu correctement (dernier statut HTTP : $(if ($ping) { $ping.Status } else { 'aucun' }))."
    Write-Host ''
    Write-Host '--- Etat du conteneur ---' -ForegroundColor Yellow
    docker compose -f $ComposeFile ps
    Write-Host ''
    Write-Host '--- 40 dernières lignes de log ---' -ForegroundColor Yellow
    docker compose -f $ComposeFile logs --tail 40
    exit 1
}

Write-Ok "Le bot répond : $Url"
if ($credentials) {
    Write-Host ''
    Write-Host "  FreqUI  : $Url" -ForegroundColor White
    Write-Host "  Compte  : $($credentials.Username) / $($credentials.Password)" -ForegroundColor White
    Write-Host '  (dans FreqUI : "Login", URL du bot = http://127.0.0.1:8080, puis ce compte)' -ForegroundColor DarkGray
}
Write-Host "  Logs    : docker compose logs -f" -ForegroundColor DarkGray

if ($Follow) {
    Write-Host ''
    docker compose -f $ComposeFile logs -f
}
exit 0
