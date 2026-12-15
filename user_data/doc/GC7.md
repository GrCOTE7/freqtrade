# Configs & Str perso

## RUN

Pré-recquis : Être dans le .venv

Bot 1 : Dryrun de Str1
freqtrade trade -s Str001 -c user_data/bots/config1.json --db-url sqlite:///user_data/bots/trades1.dryrun.sqlite

Bot 2 : bt1 de Str1
freqtrade trade -s Str001 -c user_data/bots/config2.json --db-url sqlite:///user_data/bots/trades.bt1.sqlite
