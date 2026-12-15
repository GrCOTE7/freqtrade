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
freqtrade trade -s Str001 -c user_data/bots/config1.json --db-url sqlite:///user_data/bots/trades1.dryrun.sqlite

Bot 2 : bt1 de Str1
freqtrade trade -s Str001 -c user_data/bots/config2.json --db-url sqlite:///user_data/bots/trades.bt1.sqlite

