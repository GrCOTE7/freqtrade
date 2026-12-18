# Vérifie si on est dans le .venv et l'active si ce n'est pas le cas
if (-Not $env:VIRTUAL_ENV) {
    Write-Output "Activation du .venv..."

    if (Test-Path ".venv/Scripts/Activate.ps1") {
        . ".venv/Scripts/Activate.ps1"
    } else {
        Write-Error ".venv manquant ou activation impossible"
        exit 1
    }
}
else {
    Write-Output ".venv est déjà activé."
}

$url = "http://localhost:8081/dashboard"
$pingUrl = "$url/api/v1/ping"

function Test-BotApi {
    try {
        $response = Invoke-WebRequest -Uri $pingUrl -UseBasicParsing -TimeoutSec 2
        return ($response.StatusCode -eq 200)
    }
    catch {
        return $false
    }
}

# Si le bot tourne déjà, on ouvre simplement un onglet vers FreqUI.
if (Test-BotApi) {
    Write-Output "Le bot tourne déjà sur $url : ouverture de FreqUI."
    Start-Process $url
    exit 0
}

# `freqtrade trade` reste au premier plan et bloque jusqu'à l'arrêt du bot :
# on ouvre donc le navigateur depuis une tâche de fond, dès que l'API répond.
$browserJob = Start-Job -ScriptBlock {
    param($Url, $PingUrl)
    $ready = $false
    $deadline = (Get-Date).AddMinutes(5)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $PingUrl -UseBasicParsing -TimeoutSec 3
            if ($response.StatusCode -eq 200) {
                $ready = $true
                break
            }
        }
        catch { }
        Start-Sleep -Seconds 2
    }
    if ($ready) {
        Start-Process $Url
    }
} -ArgumentList $url, $pingUrl

# Bot 1 : Dryrun de Str1
# freqtrade trade -s Str001 -c user_data/bots/config1.json --db-url sqlite:///user_data/bots/trades1.dryrun.sqlite
# Lance cette commande :
try {
    freqtrade trade -c user_data/bots/config_dr.json --db-url sqlite:///user_data/bots/trades1.dryrun.sqlite
}
finally {
    # La tâche d'ouverture du navigateur n'est plus utile une fois le bot arrêté.
    Remove-Job -Job $browserJob -Force -ErrorAction SilentlyContinue
}


