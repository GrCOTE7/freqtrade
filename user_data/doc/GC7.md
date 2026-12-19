# Configs & Str perso

## Install ini

```bash
cd F:\freqtrade

py -3.14 -m venv .venv

.venv\Scripts\activate
OU Linux
.venv\Scripts\Activate.ps1

py -m pip install -e .[hyperopt]

pip show filelock
```

## Avoir la base de develop

```bash
# 1. Activer le driver de merge "ours"
git config merge.ours.driver true

# 2. Dans .gitattributes (à la racine du dépôt), ajouter :
.gitignore merge=ours

# 3. Committer ce .gitattributes sur main (et idéalement sur les autres branches)
git add .gitattributes
git commit -m "Forcer le merge à conserver le .gitignore de la branche courante"
```

## RUN

Pré-recquis : Être dans le .venv

Bot 1 : Dryrun de Str1

```pwsh
freqtrade trade -c user_data/bots/config1.json --db-url sqlite:///user_data/bots/trades1.dryrun.sqlite
```

Bot 2 : bt1 de Str1

```pwsh
freqtrade backtesting -s Str001 -c user_data/bots/config_bt.json --datadir F:\freqtrade\user_data\bots\_shared\data\binance --timerange 20210323-20270101
```

---

Charger data (dossier partagé lu par `bt.ps1`) :

```pwsh
freqtrade download-data --config F:\freqtrade\user_data\bots\config_bt.json --datadir F:\freqtrade\user_data\bots\_shared\data\binance --timeframe 1h --timerange 20210323-20270101
```

→ Ajouter -- erase pour forcer le cmplet retéléchargement ou effacer les data

Voir data présentes :

freqtrade list-data --config F:\freqtrade\user_data\bots\config_bt.json --datadir F:\freqtrade\user_data\bots\_shared\data\binance --show-timerange

> `user_data/data/binance` est une jonction NTFS vers `user_data/bots/_shared/data/binance` :
> les deux chemins désignent le même dossier. Sans `--datadir`, la commande fonctionne donc
> aussi (à condition de la lancer depuis `F:\freqtrade`).
>
> Si la jonction disparaît (nettoyage/git), la recréer depuis `F:\freqtrade` :
>
> `New-Item -ItemType Junction -Path user_data\data\binance -Target user_data\bots\_shared\data\binance`
>
> Pour vérifier si en place :
>
> `Get-Item "F:\freqtrade\user_data\data\binance" |
  Select-Object FullName, LinkType, Target`

---

## Hyperopt

> in-sample: Train (Mini 5000 candles - et max 10 000 - // sur-apprentissage)
>
> out-of-sample: Test

### ⚙️ Points clés à comprendre

1. Prérequis dans la stratégie
Hyperopt ne fait rien d'utile si Str001 n'a pas de paramètres « hyperoptimisables ». Il faut que ton code utilise IntParameter, DecimalParameter, CategoricalParameter ou BooleanParameter pour les seuils que tu veux optimiser. Les paramètres codés en dur (ex. rsi_value = 30) ne sont pas touchés.

2. Le fichier de résultats
Par défaut, Hyperopt écrit les meilleurs paramètres dans user_data/strategies/Str001.json (à côté du fichier .py). Lorsque tu relances ensuite bt.ps1, Freqtrade charge automatiquement ce fichier — donc ton backtest utilisera les paramètres optimisés. Pour tester la stratégie « brute » sans ces paramètres, renomme ou déplace le .json.

3. ⚠️ Ne surtout pas optimiser sur toute la période
C'est le piège que décrivait MoneroMiner dans ton extrait Discord. Si tu optimises sur 20230323-20270101 et que tu backtestes ensuite sur la même plage, tu mesures ton surapprentissage, pas la performance réelle. La bonne méthode :

    In-sample (dans ho.ps1) : 20230323-20250101 → Hyperopt optimise.

    Out-of-sample (dans bt.ps1, avec un --timerange différent) : 20250101-20270101 → tu vérifies que les paramètres trouvés tiennent sur des données jamais vues.

Idéalement, tu fais plusieurs folds (walk-forward) plutôt qu'un seul couple train/test.

4. Le choix de --hyperopt-loss
Chaque fonction de perte optimise une chose différente : OnlyProfitHyperOptLoss maximise le profit brut, MaxDrawDownHyperOptLoss minimise le drawdown, SharpeHyperOptLoss le ratio de Sharpe, etc. Choisis en fonction de ce que tu veux vraiment — pas juste « le plus de profit ».

5. Coût en temps
Hyperopt lance des centaines de backtests complets. Sur du 5m sur ~2 ans avec 300 epochs, compte plusieurs heures, voire plus. --job-workers -1 parallélise sur tous les cœurs.

6. Compatibilité avec ton backtest_runner.py
Je suppose que ton wrapper accepte la sous-commande hyperopt comme il accepte backtesting (puisque tu l'appelles avec python user_data/backtest_runner.py backtesting). Si ce n'est pas le cas, remplace la ligne par freqtrade hyperopt ... directement — Hyperopt ouvre aussi des sessions CCXT en boucle, donc si ton wrapper sert à les nettoyer, vérifie qu'il gère bien cette sous-commande.

### 🔁 Enchaînement recommandé

ho.ps1 sur la période in-sample → produit Str001.json.

bt.ps1 avec un --timerange out-of-sample (ex. 20250101-20270101) → valide les paramètres sur des données non vues.

Si ça tient, tu peux envisager le live/dry-run. Si ça s'effondre, c'est que Hyperopt a surappris — réduis les --spaces, change la loss, ou raccourcis la période d'optimisation.

---

## Plan de tests Freqtrade — Hyperopt & Backtest

### Vue d'ensemble

| Phase                                  | Timeframe | Période (timerange)                                  | Epochs               | Paires              | Objectif                                                                  |
| -------------------------------------- | --------- | ---------------------------------------------------- | -------------------- | ------------------- | ------------------------------------------------------------------------- |
| **1. Mise au point technique**         | 1h        | In-sample 3 mois                                     | 50–100               | 2–3 (BTC, ETH, BNB) | Vérifier que `ho.ps1` / `bt.ps1` fonctionnent, itérer vite sur la logique |
| **2. Exploration / tri de stratégies** | 1h        | In-sample 3 mois                                     | 100–200              | 5–10 liquides       | Identifier les stratégies et plages de paramètres qui tiennent            |
| **3. Validation out-of-sample**        | 1h        | 2–3 mois sur la période suivante, en plusieurs folds | — (paramètres figés) | 10–20               | Se protéger du surapprentissage, vérifier sur données jamais vues         |
| **4. Validation finale**               | 5m        | 2 ans, folds multiples                               | — (paramètres figés) | 15–30               | Confirmer sur timeframe court et historique long avant live/dry-run       |

### Détail des phases

| Phase | In-sample | Out-of-sample            | Remarques                                                         |
| ----- | --------- | ------------------------ | ----------------------------------------------------------------- |
| 1     | 3 mois    | —                        | Smoke test : on ne juge pas la performance, on valide l'outillage |
| 2     | 3 mois    | —                        | On compare plusieurs stratégies / espaces d'optimisation          |
| 3     | 3 mois    | 2–3 mois (fold suivant)  | Paramètres **inchangés** entre train et test                      |
| 4     | 6 mois    | 2 mois × plusieurs folds | Walk-forward : recoudre les courbes d'equity OOS                  |

### Règles à respecter

| Règle                                                               | Pourquoi                                                       |
| ------------------------------------------------------------------- | -------------------------------------------------------------- |
| Ne jamais optimiser et valider sur la même période                  | C'est la définition du surapprentissage                        |
| Paramètres figés entre in-sample et out-of-sample                   | Sinon la validation ne vaut rien                               |
| Commencer par `buy` + `sell` seuls, puis affiner `roi` + `stoploss` | Moins d'espaces = moins de temps et moins de surapprentissage  |
| Ne pas dépasser ~500–1000 epochs                                    | Au-delà, les résultats ne s'améliorent plus guère              |
| `--timeframe-detail 5m` seulement en phase finale (live/dry-run)    | Augmente RAM et temps d'exécution                              |
| Élargir la pairlist progressivement (3 → 20+)                       | Évite le biais de sélection sur quelques paires « chanceuses » |

### Rappel des commandes

| Script   | Rôle                                 | Commande type                                                                                                                           |
| -------- | ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| `ho.ps1` | Hyperopt (optimisation, « apprend ») | `python user_data/backtest_runner.py hyperopt -s Str001 -c config_bt.json --timerange 20230323-20230623 --spaces buy sell --epochs 100` |
| `bt.ps1` | Backtest (évaluation, n'apprend pas) | `python user_data/backtest_runner.py backtesting -s Str001 -c config_bt.json --timerange 20230623-20230923`                             |

> ⚠️ Hyperopt écrit les meilleurs paramètres dans `user_data/strategies/Str001.json`. Le backtest les recharge automatiquement — pense à déplacer/renommer ce fichier pour tester la stratégie « brute ».
