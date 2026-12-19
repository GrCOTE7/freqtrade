# Configs & Str perso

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
