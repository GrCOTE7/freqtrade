# Slot bots/a — copie à l'identique de bots/swing/strategies/swing_001.py.
# Seul le nom change (Swing001 -> BotA001) : même timeframe, mêmes paramètres,
# même logique. Aucune retouche fonctionnelle : si tu corriges A, reporte la
# correction dans swing_001.py (et inversement), sinon les deux divergent.
# pragma pylint: disable=missing-docstring, invalid-name, pointless-string-statement
# flake8: noqa: F401
# isort: skip_file

"""
BotA001 — suivi de cassure avec filtre de tendance et de force (spot, long only, 1h).

Version 3 : changement de famille, pas simple retouche
------------------------------------------------------
La v2 (achat du retour au-dessus de la bande basse de Bollinger) a été mesurée
en détail : sur 20 paires majeures en 1h, 2021→2026, frais maker 0,16 %/côté,
**toutes** les variantes testées perdent de l'argent :

    BB20 + SMA20 1h + SMA20 4h (réglage livré en v2)  274 trades  −10,9 %  PF 0,49
    BB20 + SMA20 4h seul                            4 699 trades  −43,1 %  PF 0,87
    BB20 + régime BB210 + SMA20 4h                  3 600 trades  −34,7 %  PF 0,87
    BB210 + aucun filtre                            1 361 trades  −56,5 %  PF 0,83
    BB50 + SMA20 4h (la meilleure)                    399 trades   −3,6 %  PF 0,90

Diagnostic : le signal fonctionne (60 à 68 % de trades gagnants) mais les gains
sont coupés à la bande haute (+0,5 à 2 %) tandis que les pertes vont chercher le
stop (−20 %). Les frais (0,32 % aller-retour × des centaines de trades) font le
reste. Changer la longueur de bande, le filtre de tendance ou la sortie ne
renverse jamais le signe.

Ce que fait cette version
-------------------------
Trois conditions d'entrée, une seule de sortie, et un stop serré :

  - **cassure** : la clôture dépasse le plus haut des `BREAKOUT_WINDOW`
    dernières heures (100 par défaut) ; on n'achète pas un repli, on achète une
    sortie de range ;
  - **tendance de fond** : clôture au-dessus de la SMA(`TREND_SMA_4H`) en 4h
    (200 bougies 4h ≈ 33 jours) — pas de cassure contre la marée ;
  - **force de tendance** : ADX(14) en 4h > `ADX_MIN_4H` (25) — évite les
    cassures de marché sans direction, principale cause de pertes ;
  - **sortie** : clôture 1h sous l'EMA(`EXIT_EMA_1H`) (50), qui laisse courir
    les gagnants au lieu de les couper sur une bande ;
  - **stop** : −8 %, filet de sécurité seulement (9 stops sur 1 969 trades).

Profil assumé : 31 % de trades gagnants, mais +6,8 % par gagnant contre −2,8 %
par perdant (ratio 2,4). C'est du suivi de tendance : beaucoup de petites pertes,
quelques gros gains. Ce n'est **pas** une stratégie de taux de réussite.

Paramètres (séparés, un rôle chacun)
------------------------------------
    BREAKOUT_WINDOW = 100   # horizon de la cassure (heures)     paramètre "buy"
    TREND_SMA_4H    = 200   # tendance de fond (bougies 4h)       paramètre "buy"
    ADX_MIN_4H      = 25    # force minimale de tendance en 4h    paramètre "sell"
    EXIT_EMA_1H     = 50    # sortie (EMA 1h)                     paramètre "sell"
    stoploss        = -0.08 # filet de sécurité                   attribut simple

Chacun est indépendant : changer l'un ne casse pas les autres, et les noms de
colonnes ne dépendent pas des valeurs.

Les quatre premiers sont des `IntParameter` : ils apparaissent dans le panneau
« Strategy parameters » de FreqUI et s'optimisent. Le stoploss, lui, reste un
attribut simple — freqtrade le convertit en `float` au chargement
(`strategy_resolver.py`), donc il ne peut pas être un paramètre ; il s'optimise
via le space intégré `stoploss` (plage −0,35 à −0,02).

Si tu lances un hyperopt : trois de ces paramètres servent dans
`populate_indicators` (fenêtres de calcul). Il faut donc `--analyze-per-epoch`,
sinon freqtrade ne recalcule pas les indicateurs à chaque essai et optimise dans
le vide :

    freqtrade hyperopt --strategy BotA001 --spaces buy sell stoploss \
        --analyze-per-epoch --epochs 100 --timerange 20210101-20261201

Résultats mesurés (à lire avant de s'emballer)
----------------------------------------------
20 paires majeures USDT, 1h, 2021-01 → 2026-12, frais maker 0,16 %/côté,
wallet 2 500 USDT, stake 100, 10 positions simultanées max :

    1 969 trades | +33,1 % | PF 1,16 | 31,5 % gagnants | DD 17,7 %
    durée moyenne 1 jour 14 h | 0,91 trade/jour

Par année (USDT) : 2021 +749 · 2022 −149 · 2023 −23 · 2024 +209 · 2025 +14 · 2026 +29

Robustesse vérifiée (deux fenêtres séparées, mêmes conditions) :

    cassure 80   train +47,9 % | hors échantillon  +8,9 %
    cassure 100  train +43,2 % | hors échantillon +11,8 %
    cassure 120  train +38,6 % | hors échantillon +10,0 %
    stop −6 %    train +40,3 % | hors échantillon +11,2 %
    stop −10 %   train +44,8 % | hors échantillon +12,2 %
    + ADX 4h     train +21,6 % | hors échantillon +11,7 %   ← version retenue

Limites, dites franchement
--------------------------
- Long only en spot : les années baissières se payent (2022 : −149 USDT,
  2023 : −23 USDT). La stratégie ne gagne pas « tout le temps » : elle gagne
  quand le marché tend, et perd peu sinon.
- Le profit reste concentré sur les grosses tendances (2021 et 2024 portent
  l'essentiel). La moitié des paires seulement est rentable — c'est le principe :
  on ne sait pas à l'avance laquelle va tendre.
- La version sans filtre ADX gagne plus en backtest (+43 % sur le train) mais
  avec un drawdown plus élevé et une dépendance plus forte au rally de fin 2024.
  Le filtre ADX échange du rendement contre de la régularité : c'est un choix,
  pas une loi.
- Backtest sur Binance (Kraken ne fournit pas d'historique OHLCV au-delà de
  ~720 bougies). Prix et volumes diffèrent légèrement du live.

Reproduire
----------
    freqtrade backtesting --strategy BotA001 --timeframe 1h --fee 0.0016 \\
        --timerange 20210101-20261201
"""

import talib.abstract as ta
from pandas import DataFrame

from freqtrade.strategy import (
    DecimalParameter,
    IntParameter,
    IStrategy,
    merge_informative_pair,
)


class BotA001(IStrategy):
    """Cassure confirmée par la tendance 4h et l'ADX 4h, sortie sur EMA 1h."""

    INTERFACE_VERSION = 3

    # Compte spot : pas de vente à découvert.
    can_short = False

    # Swing court : détention de quelques heures à quelques jours.
    timeframe = "1h"

    # Kraken ne sert qu'un appel de 719 bougies en 1h : au-delà, freqtrade refuse
    # de démarrer. Ce plafond vient de l'API, pas de la stratégie ; la paire
    # informative 4h est chargée séparément (720 bougies 4h, ~120 jours).
    startup_candle_count = 700
    process_only_new_candles = True

    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False
    trailing_stop = False

    # Filet de sécurité : le stop ne doit presque jamais servir (9 fois sur 1 969).
    # Attribut simple : freqtrade le convertit en `float` au chargement, donc il
    # ne peut pas être un paramètre. Il s'optimise via le space intégré
    # `stoploss` (plage −0,35 à −0,02), sans aucune déclaration.
    stoploss = -0.08

    # ROI neutralisé : la sortie utile est la perte de l'EMA50, pas un objectif
    # de gain. +1 000 % n'est pas atteignable, donc le ROI ne vend jamais.
    minimal_roi = {"0": 10.0}

    order_types = {
        "entry": "limit",
        "exit": "limit",
        "stoploss": "market",
        "stoploss_on_exchange": False,
    }
    order_time_in_force = {"entry": "GTC", "exit": "GTC"}

    # --- Paramètres hyperoptables, un rôle chacun ---------------------------
    # (visibles dans FreqUI > Strategy parameters, et optimisables)
    BREAKOUT_WINDOW = IntParameter(60, 160, default=100, space="buy", optimize=True)
    TREND_SMA_4H = IntParameter(100, 300, default=200, space="buy", optimize=True)
    ADX_MIN_4H = IntParameter(15, 35, default=25, space="sell", optimize=True)
    EXIT_EMA_1H = IntParameter(20, 100, default=50, space="sell", optimize=True)

    plot_config = {
        "main_plot": {
            "high_breakout": {"color": "green"},
            "ema_exit": {"color": "orange"},
        },
        "subplots": {
            "ADX 4h": {"adx_4h": {"color": "blue"}},
        },
    }

    def informative_pairs(self):
        return [(pair, "4h") for pair in self.dp.current_whitelist()]

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Plus haut des N dernières heures : la cassure doit dépasser ce niveau.
        dataframe["high_breakout"] = dataframe["high"].rolling(self.BREAKOUT_WINDOW.value).max()
        dataframe["ema_exit"] = ta.EMA(dataframe, timeperiod=self.EXIT_EMA_1H.value)

        # Contexte 4h : tendance de fond et force de tendance.
        informative = self.dp.get_pair_dataframe(pair=metadata["pair"], timeframe="4h")
        informative["sma"] = ta.SMA(informative, timeperiod=self.TREND_SMA_4H.value)
        informative["adx"] = ta.ADX(informative, timeperiod=14)
        dataframe = merge_informative_pair(dataframe, informative, self.timeframe, "4h", ffill=True)
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            # cassure : clôture au-dessus du plus haut des N heures précédentes
            (dataframe["close"] > dataframe["high_breakout"].shift(1))
            # pas de cassure contre la tendance de fond
            & (dataframe["close"] > dataframe["sma_4h"])
            # marché qui tend vraiment, sinon les cassures se referment
            & (dataframe["adx_4h"] > self.ADX_MIN_4H.value)
            & (dataframe["volume"] > 0),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[dataframe["close"] < dataframe["ema_exit"], "exit_long"] = 1
        return dataframe
