# pragma pylint: disable=missing-docstring, invalid-name, pointless-string-statement
# flake8: noqa: F401
# isort: skip_file

# cd F:/freqtrade; .venv\Scripts\activate; freqtrade trade --config user_data/config.json
# freqtrade trade -c user_data/config.json -s Gc7Strategy001
# freqtrade trade

# --- Do not remove these imports ---

# Strategy trend following SMA200 : long si close > SMA200, sortie si close < SMA200.
# BB window=200 (mid = SMA200, upper/lower = SMA200 ± 2σ).
# Timeframe 1d recommandé (SMA200 daily = ~6,6 mois, filtre de tendance long terme).
# Sur 1h, SMA200 = 200h ≈ 8 jours (filtre de tendance court terme, plus bruyant).

# charger les data pour backtesting
# docker run --rm -v "G:\devs\freqtrade\user_data:/freqtrade/user_data" freqtradeorg/freqtrade:stable download-data -c /freqtrade/user_data/config.json -c /freqtrade/user_data/config.backtest.json --timerange 20210101-20261201

# Bilan des data pour le backtesting
# docker run --rm -v "G:\devs\freqtrade\user_data:/freqtrade/user_data" freqtradeorg/freqtrade:stable list-data --show-timerange -c /freqtrade/user_data/config.json -c /freqtrade/user_data/config.backtest.json

#  lancer le backtesting
# docker run --rm -v "G:\devs\freqtrade\user_data:/freqtrade/user_data" `
#   freqtradeorg/freqtrade:stable backtesting `
#   -c /freqtrade/user_data/config.json `
#   -c /freqtrade/user_data/config.backtest.json `
#   -s Str002 --timerange 20210101-20261201

from datetime import datetime
from pandas import DataFrame
from technical import qtpylib

from freqtrade.strategy import IStrategy, IntParameter, Trade


class Str002(IStrategy):
    """
    Trend following SMA200 (Bollinger Bands window=200, bande médiane = SMA200).

    Entrée long  : close croise AU-DESSUS de la bande médiane (SMA200).
    Sortie long  : close croise EN DESSOUS de la bande médiane (SMA200).
    Pas de ROI, pas de trailing, pas de custom_exit (reco MoneroMiner :
    sorties évaluées sur clôture uniquement, pas d'activité intra-bougie).
    """

    INTERFACE_VERSION = 3

    # Long only
    can_short: bool = False

    # Pas de ROI (sortie uniquement sur signal / stoploss)
    minimal_roi = {}

    # Stoploss de protection (catastrophe)
    stoploss = -0.15

    # Pas de trailing, pas de custom_stoploss
    use_custom_stoploss = False
    trailing_stop = False

    # Timeframe 1d : SMA200 = ~6,6 mois. Sur 1h, SMA200 = ~8 jours.
    # Change en "1h" si tu veux tester la version court terme (plus bruyant).
    timeframe = "1d"

    process_only_new_candles = True

    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

    # Période SMA200 hyperoptimisable (150-250, default 200).
    # Mettre optimize=False pour la figer à 200.
    sma_period = IntParameter(low=150, high=250, default=200, space="buy", optimize=True, load=True)

    # 250 (période max) + marge
    startup_candle_count: int = 300

    order_types = {
        "entry": "limit",
        "exit": "limit",
        "stoploss": "market",
        "stoploss_on_exchange": False,
    }

    order_time_in_force = {"entry": "GTC", "exit": "GTC"}

    plot_config = {
        "main_plot": {
            "bb_middleband": {"color": "blue"},
            "bb_upperband": {"color": "gray"},
            "bb_lowerband": {"color": "gray"},
        },
    }

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Bollinger Bands sur close, window = sma_period (200 par défaut).
        # bb_middleband = SMA200 (le trend filter ET la bande médiane BB).
        window = self.sma_period.value
        bollinger = qtpylib.bollinger_bands(dataframe["close"], window=window, stds=2)
        dataframe["bb_lowerband"] = bollinger["lower"]
        dataframe["bb_middleband"] = bollinger["mid"]
        dataframe["bb_upperband"] = bollinger["upper"]

        # Alias lisible pour le trend filter (même série que bb_middleband)
        dataframe["sma200"] = dataframe["bb_middleband"]

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                # Trend following : close croise au-dessus de la SMA200
                qtpylib.crossed_above(dataframe["close"], dataframe["bb_middleband"])
                & (dataframe["volume"] > 0)
            ),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                # Trend following : close croise sous la SMA200
                qtpylib.crossed_below(dataframe["close"], dataframe["bb_middleband"])
                & (dataframe["volume"] > 0)
            ),
            "exit_long",
        ] = 1
        return dataframe

    # ------------------- Logging en base (adapté : RSI → close + SMA200)

    def adjust_entry_price(
        self,
        trade: Trade,
        order,
        pair: str,
        current_time,
        proposed_rate: float,
        current_order_rate: float,
        entry_tag: str | None,
        side: str,
        **kwargs,
    ) -> float:
        # Log le close et la SMA200 au moment de l'entrée (une seule fois)
        if trade.get_custom_data(key="close_entry") is None:
            dataframe, _ = self.dp.get_analyzed_dataframe(pair=pair, timeframe=self.timeframe)
            last_row = dataframe.iloc[-1].squeeze()
            trade.set_custom_data(key="close_entry", value=float(last_row["close"]))
            trade.set_custom_data(key="sma_entry", value=float(last_row["bb_middleband"]))
        return proposed_rate

    def confirm_trade_exit(
        self,
        pair: str,
        trade: Trade,
        order_type: str,
        amount: float,
        rate: float,
        time_in_force: str,
        exit_reason: str,
        current_time,
        **kwargs,
    ) -> bool:
        # Log le close, la SMA200 et le profit réel au moment de la clôture
        dataframe, _ = self.dp.get_analyzed_dataframe(pair=pair, timeframe=self.timeframe)
        last_row = dataframe.iloc[-1].squeeze()
        trade.set_custom_data(key="close_exit", value=float(last_row["close"]))
        trade.set_custom_data(key="sma_exit", value=float(last_row["bb_middleband"]))
        trade.set_custom_data(key="profit_at_exit", value=trade.calc_profit_ratio(rate))
        return True  # autoriser la sortie
