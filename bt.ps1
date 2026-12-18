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

# -----------------------------------------------------------
# Paramètres du backtesting
# -----------------------------------------------------------
$strategy   = "Str001"
$config     = "user_data/bots/config_bt.json"
# --datadir pointe directement sur le dossier de l'exchange :
# freqtrade n'ajoute PAS le nom de l'exchange quand --datadir est fourni.
$datadir    = "user_data/bots/_shared/data/binance"
$start_date = "20240101"
$end_date   = "20261231"

# -----------------------------------------------------------
# Commande freqtrade backtesting
# -----------------------------------------------------------
Write-Output ""
Write-Output "=================================================="
Write-Output " Backtesting — $strategy"
Write-Output " Config    : $config"
Write-Output " DataDir   : $datadir"
Write-Output " Timerange : $start_date → $end_date"
Write-Output "=================================================="
Write-Output ""

# Lanceur local dans user_data/ : nettoyage des sessions CCXT en fin de backtest.
# (Aucune modification du code freqtrade.)
python user_data/backtest_runner.py backtesting `
    -s $strategy `
    -c $config `
    --datadir $datadir `
    --timeframe "5m" `
    --timerange "${start_date}-${end_date}"

exit $LASTEXITCODE
