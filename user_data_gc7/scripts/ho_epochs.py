import json
from pathlib import Path

fthypt = Path("user_data/hyperopt_results/strategy_Str001_2026-12-21_09-18-17.fthypt")
epochs = []
with fthypt.open() as f:
    for line in f:
        line = line.strip()
        if line:
            epochs.append(json.loads(line))

print(f"{len(epochs)} epochs chargées")
# Exemple : trouver l'epoch avec le meilleur objectif
best = max(epochs, key=lambda e: e.get("results_metrics", {}).get("objective", float("-inf")))
print(best.get("params"))
