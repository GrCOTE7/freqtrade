# Repartir des fondamentaux — Ressources & méthode

## 1. Le tutoriel principal : `henrylin99/freqtrade-tutorials`

* [ ] Dépôt GitHub : https://github.com/henrylin99/freqtrade-tutorials

- **30 leçons complètes**, de l'introduction à l'environnement jusqu'aux stratégies avancées.
- **Parcours débutant (0-3 mois)** : leçons 1 à 10, backtester les stratégies fournies, puis 1–2 semaines de dry-run.
- **Parcours avancé (3-6 mois)** : approfondir, optimiser, puis seulement envisager le live.
- Contient aussi une collection de stratégies d'exemple pour observer des structures simples.

* [ ] [Walk-forward < Mariano Latorre](https://github.com/GrCOTE7/FT-QFLRSIPNR-HOPT)

## 2. Les fondamentaux officiels Freqtrade

- **Freqtrade Basics** : vocabulaire de base (paire, ordre, trade, long/short).
- **Freqtrade Strategies 101** : structure minimale d'une stratégie (`populate_indicators`, `populate_entry_trend`, `populate_exit_trend`, logique dataframe → indicateurs → signaux → trades).
- **Freqtrade FAQ** : section *Beginner Tips & Tricks* — patience, éditeur de code, 12 trades ne suffisent pas à juger une stratégie.

## 3. La règle méthodologique

Le guide sur les erreurs des stratégies algorithmiques, avec le test de robustesse :

> *« Si changer un réglage d'une petite quantité fait passer le résultat de profit à perte, la stratégie est peut-être trop sensible. Une bonne stratégie ne devrait pas dépendre d'un seul réglage parfait. »*

C'est exactement le symptôme vécu avec `max_open_trades`, `stoploss` et la fonction de loss d'Hyperopt.

## 4. La communauté

La **communauté Freqtrade sur Discord et Slack**, mentionnée dans la FAQ officielle, pour poser des questions précises quand un paramètre semble avoir un effet disproportionné.

## 5. Le plan concret

1. Mettre `Str001` de côté quelques jours, laisser les hyperopts en pause.
2. Parcourir les leçons 1 à 10 du tutoriel `henrylin99`.
3. Backtester une stratégie fournie par le tutoriel (ex. `Strategy001`, EMA + RSI) **sans rien modifier**, observer, puis changer **un seul** paramètre et regarder l'effet.
4. Réintroduire les filtres (regime, breadth) **un par un** sur une base simple.

Objectif : reconstruire une compréhension linéaire — data → indicateur → signal → trade → métrique — avant de revenir à des stratégies plus complexes.
