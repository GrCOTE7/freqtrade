"""Lanceur local de backtest pour freqtrade.

Ajoute un nettoyage des ressources exchange/CCXT à la fin du backtest
sans modifier le code de freqtrade lui-même.
"""

import sys

from freqtrade.main import main
from freqtrade.optimize.backtesting import Backtesting


_original_start = Backtesting.start


def _start_with_cleanup(self):
    try:
        return _original_start(self)
    finally:
        # Ferme les exchanges informatifs puis l'exchange principal
        # (sessions CCXT async, event loop).
        try:
            self.dataprovider.close()
        finally:
            self.exchange.close()


Backtesting.start = _start_with_cleanup


if __name__ == "__main__":
    main(sys.argv[1:])
