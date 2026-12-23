import talib.abstract as ta
from pandas import DataFrame
from technical import qtpylib

from freqtrade.strategy import IntParameter, IStrategy, merge_informative_pair


class Str001_1d(IStrategy):
    INTERFACE_VERSION = 3
    can_short = False

    timeframe = "1d"
    # EMA200 BTC (1d) = 200 bougies + marge pour RSI/TEMA/BB (~20) + sécurité
    startup_candle_count = 250
    process_only_new_candles = True

    minimal_roi = {}
    stoploss = -0.10
    use_custom_stoploss = False
    trailing_stop = False

    use_exit_signal = True
    exit_profit_only = False
    ignore_roi_if_entry_signal = False

    order_types = {
        "entry": "limit",
        "exit": "limit",
        "stoploss": "market",
        "stoploss_on_exchange": False,
    }
    order_time_in_force = {"entry": "GTC", "exit": "GTC"}

    buy_rsi = IntParameter(1, 60, default=20, space="buy", optimize=True)
    sell_rsi = IntParameter(50, 99, default=70, space="sell", optimize=True)

    def informative_pairs(self):
        # Déclare EXACTEMENT ce qui est utilisé dans populate_indicators
        return [("BTC/USDT", "1d")]

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["rsi"] = ta.RSI(dataframe)
        dataframe["tema"] = ta.TEMA(dataframe, timeperiod=9)
        bollinger = qtpylib.bollinger_bands(qtpylib.typical_price(dataframe), window=20, stds=2)
        dataframe["bb_middleband"] = bollinger["mid"]

        # --- Régime BTC 1d, aligné sur les bougies 1d du main pair ---
        btc = self.dp.get_pair_dataframe(pair="BTC/USDT", timeframe="1d")
        if btc is not None and len(btc) > 0:
            btc["ema200"] = btc["close"].ewm(span=200, adjust=False).mean()
            btc["btc_regime"] = (btc["close"] > btc["ema200"]).map({True: "bull", False: "bear"})
            dataframe = merge_informative_pair(dataframe, btc, self.timeframe, "1d", ffill=True)
            # → colonne créée : "btc_regime_1d"
        else:
            dataframe["btc_regime_1d"] = "unknown"

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                qtpylib.crossed_above(dataframe["rsi"], self.buy_rsi.value)
                & (dataframe["tema"] <= dataframe["bb_middleband"])
                & (dataframe["tema"] > dataframe["tema"].shift(1))
                & (dataframe["volume"] > 0)
                & (dataframe["btc_regime_1d"] == "bull")
            ),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe["rsi"] > self.sell_rsi.value)
                & (dataframe["tema"] > dataframe["bb_middleband"])
                & (dataframe["tema"] < dataframe["tema"].shift(1))
                & (dataframe["volume"] > 0)
            ),
            "exit_long",
        ] = 1
        return dataframe
