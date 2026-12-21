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
# Paramètres du hyperopt
# -----------------------------------------------------------
$strategy      = "Str001"
$config        = "user_data/bots/config_bt.json"
$datadir       = "user_data/bots/_shared/data/binance"

# Période d'OPTIMISATION (in-sample) — à choisir volontairement
# pour laisser une période "out-of-sample" intacte pour la validation.
$start_date    = "20220323"
$end_date      = "20250323"

# Espaces à optimiser : "buy", "sell", "roi", "stoploss", "trailing",
# "protection" ou "all". Plus tu en mets, plus c'est long et plus
# tu risques le surapprentissage.

# $spaces        = @("buy", "sell", "roi", "stoploss")
$spaces        = @("buy", "sell", "stoploss", "trailing")

# Fonction de perte (ce que l'optimiseur cherche à maximiser/minimiser).
# Options courantes : OnlyProfitHyperOptLoss, SharpeHyperOptLoss,
# SortinoHyperOptLoss, CalmarHyperOptLoss, MaxDrawDownHyperOptLoss,
# ProfitDrawDownHyperOptLoss, MultiMetricHyperOptLoss
$hyperopt_loss = "OnlyProfitHyperOptLoss"

$epochs        = 200          # nombre d'itérations
$min_trades    = 100          # filtre les paramètres qui font trop peu de trades
$job_workers   = -1           # -1 = tous les cœurs disponibles

# -----------------------------------------------------------
# Commande freqtrade hyperopt
# -----------------------------------------------------------
Write-Output ""
Write-Output "=================================================="
Write-Output " Hyperopt — $strategy"
Write-Output " Config    : $config"
Write-Output " DataDir   : $datadir"
Write-Output " Timerange : $start_date → $end_date (in-sample)"
Write-Output " Spaces    : $($spaces -join ', ')"
Write-Output " Loss      : $hyperopt_loss"
Write-Output " Epochs    : $epochs"
Write-Output " MinTrades : $min_trades"
Write-Output "=================================================="
Write-Output ""

python user_data/backtest_runner.py hyperopt `
-s $strategy `
-c $config `
--datadir $datadir `
--timerange "${start_date}-${end_date}" `
--spaces @spaces `
--hyperopt-loss $hyperopt_loss `
--epochs $epochs `
--min-trades $min_trades `
--job-workers $job_workers

exit $LASTEXITCODE
