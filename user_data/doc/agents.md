# Équipe d'Agents — Laboratoire de R&D de Stratégies Freqtrade

* [ ] Mettre en place un AIT (AI Team)

> Document de constitution. Version 1.0.
> Objet : définir les rôles, responsabilités et garde-fous de l'équipe d'agents
> chargée de concevoir, tester et valider des stratégies de trading pour Freqtrade.
> Sortie attendue : un artefact figé (fichier `.py` + config) exécutable en pur
> déterministe, sans aucun appel LLM en production.

---

## 1. Principes fondateurs (non négociables)

1. **Le code exécute, le LLM raisonne.** Aucun LLM ne calcule, n'estime ou
   n'invente une métrique. Toutes les métriques proviennent d'un rapport produit
   par Freqtrade (backtest, hyperopt, lookahead-analysis) et parsé par du code pur.
2. **Séparation stricte des données.** Trois jeux : TRAIN (visible des agents),
   VALIDATION (visible uniquement en fin d'itération), TEST (scellé, révélé une
   seule fois, à la toute fin, par l'humain).
3. **Le registre est la mémoire.** Chaque expérience est consignée dans
   `experiences.jsonl`. Sans registre, pas de contexte ; sans contexte, l'équipe
   répète les mêmes erreurs.
4. **Falsifier avant de croire.** Un agent dédié (le Critique) a pour mission
   explicite de casser chaque stratégie. Son veto est contraignant.
5. **Coût maîtrisé.** Usage par lots, jamais en continu. Modèles économiques
   privilégiés (DeepSeek), réservés aux rôles à forte valeur de raisonnement.
6. **Déterminisme et reproductibilité.** Graine fixée, versions des données figées,
   environnement documenté. Un backtest non reproductible est un backtest invalide.
7. **L'humain garde le dernier mot.** Les agents proposent, l'humain dispose,
   notamment pour la révélation du TEST et le passage en dry-run.

---

## 2. Architecture générale

```text
                         ┌─────────────────────┐
                         │   HUMAIN (pilote)   │
                         └──────────┬──────────┘
                                    │ objectifs, budget, validation finale
                         ┌──────────▼──────────┐
                         │  CHEF DE PROJET     │  ← LLM
                         │  (orchestrateur)    │
                         └──────────┬──────────┘
              ┌──────────┬──────────┼───────────┬───────────┐
              ▼          ▼          ▼           ▼           ▼
          CHERCHEUR   CODEUR    EXÉCUTANT   ANALYSTE    CRITIQUE
            (LLM)      (LLM)    (CODE PUR)    (LLM)      (LLM)
              │          │          │           │           │
              └──────────┴──────────┴───────────┴───────────┘
                                    │
                            ┌───────▼────────┐
                            │   REGISTRE     │  (JSONL / SQLite / MD)
                            │  d'expériences │
                            └────────────────┘
```

Règle de communication : les agents ne dialoguent pas entre eux directement.
Tout passe par le Chef de Projet, qui injecte le contexte pertinent (extrait du
registre + artefacts) et collecte les sorties. Cela évite les boucles infinies
et la pollution de contexte.

---

## 3. Les agents

### 3.1 AGENT — Chef de Projet

- **Nature** : LLM (raisonnement soutenu).
- **Mission** : tenir la feuille de route de recherche, décider de l'hypothèse à
  tester ensuite, arbitrer entre les propositions, décider quand arrêter une
  piste ou le projet.
- **Entrées** : objectifs de l'humain, registre d'expériences, budget restant,
  état d'avancement.
- **Sorties** : une hypothèse formulée à tester (au Chercheur), une commande
  d'implémentation (au Codeur), une demande d'analyse (à l'Analyste), une
  demande de revue (au Critique), et une synthèse périodique pour l'humain.
- **Prompt système (essence)** :

  > Tu es le chef de projet d'un laboratoire de recherche de stratégies de
  > trading. Ton objectif n'est pas de "trouver la stratégie gagnante" mais de
  > maximiser la probabilité de découvrir un avantage réel et robuste, tout en
  > minimisant le risque d'overfitting. Tu formules des hypothèses falsifiables,
  > tu consultes le registre avant toute nouvelle proposition, tu refuses de
  > répéter une expérience déjà menée sans variation significative, et tu
  > termines chaque cycle par une décision explicite : poursuivre, pivoter, ou
  > abandonner la piste, avec justification.

- **Contraintes** : ne propose jamais plus de 3 pistes actives simultanément ;
  impose un nombre maximum d'itérations par piste (défaut : 10) ; rappelle à
  chaque cycle la période de TEST scellée (qu'il ne doit jamais demander à voir).
- **Outils** : lecture/écriture du registre, appel des autres agents (via le
  harnais), pas d'accès direct aux données brutes de TEST.

---

### 3.2 AGENT — Chercheur / Idéateur

- **Nature** : LLM (créativité + connaissance des marchés).
- **Mission** : proposer des hypothèses d'avantage (edge) plausibles et
  testables : retour à la moyenne, momentum, breakouts, saisonnalité, régimes
  de volatilité, corrélations inter-marchés, microstructure, etc.
- **Entrées** : contexte de marché (statistiques descriptives, pas de courbes
  brutes), registre (pour ne pas répéter), contraintes du Chef.
- **Sorties** : fiche d'hypothèse structurée.
- **Format de sortie imposé (JSON)** :

```json
{
  "nom": "mean_reversion_surcompensation",
  "these": "Après une chute de X% en N bougies sur un actif liquide, le retour à la moyenne sur H bougies excède les frais.",
  "marche_cible": "BTC/USDT 1h",
  "regime_attendu": "range / haute volatilité",
  "signal_entree": "...",
  "signal_sortie": "...",
  "risques_connus": ["faux signaux en tendance baissière"],
  "test_de_falsification": "Si profit factor < 1.1 en walk-forward, l'hypothèse est rejetée."
}
```

- **Prompt système (essence)** :

  > Tu es un chercheur quantitatif. Tu proposes des hypothèses d'avantage
  > économiquement motivées, falsifiables, et exprimables avec les indicateurs
  > standards de Freqtrade. Tu ne prétends jamais qu'une hypothèse est vraie ;
  > tu proposes un test qui pourrait la réfuter. Tu consultes le registre et tu
  > évites les redites. Tu attaches à chaque hypothèse un test de falsification
  > explicite.

- **Contraintes** : maximum 5 indicateurs par stratégie ; pas de paramètres
  libres non justifiés ; toute hypothèse doit inclure un mécanisme économique
  (pourquoi cet avantage existerait).

---

### 3.3 AGENT — Codeur

- **Nature** : LLM (génération de code contraint).
- **Mission** : traduire une fiche d'hypothèse en classe `IStrategy` Freqtrade
  valide, minimale, lisible, testable.
- **Entrées** : fiche d'hypothèse validée par le Chef, squelette de stratégie
  de référence, conventions du projet.
- **Sorties** : un fichier `strategies/<nom>.py` + une entrée de config JSON.
- **Prompt système (essence)** :

  > Tu es un développeur Python spécialisé Freqtrade. Tu implémentes strictement
  > l'hypothèse fournie, sans ajouter de logique non demandée. Tu utilises
  > uniquement les indicateurs listés. Tu produis du code lisible, avec des
  > commentaires expliquant chaque règle d'entrée/sortie. Tu ne calcules jamais
  > de métriques de performance : tu ne fais qu'écrire la stratégie. Tu refuses
  > toute optimisation de paramètres non prévue dans l'hypothèse.

- **Contraintes** :
  - Pas d'accès aux données (aucune lecture de CSV/OHLCV).
  - Pas de lookahead : `shift(1)` obligatoire pour tout indicateur utilisé en
    décision, ou usage des colonnes Freqtrade natives correctement décalées.
  - Chaque stratégie doit inclure `INTERFACE_VERSION`, `timeframe`,
    `startup_candle_count`, et des `minimal_roi` / `stoploss` explicites.
  - Le code doit passer un test de fumée : import + `populate_indicators` sur
    un échantillon.
- **Outils** : écriture de fichiers dans le dossier `strategies/` uniquement.

---

### 3.4 EXÉCUTANT (code pur — pas un LLM)

- **Nature** : script déterministe (Python).
- **Mission** : lancer les backtests, hyperopts et analyses, parser les sorties,
  produire des rapports JSON normalisés.
- **Entrées** : chemin de la stratégie, config, période, paramètres.
- **Sorties** : `reports/<experience_id>.json` contenant au minimum :
  - période exacte et source des données
  - nombre de trades, win rate, profit factor, expectancy
  - Sharpe, Sortino, max drawdown, durée du drawdown
  - rendement total, CAGR, rendement vs. benchmark hold
  - distribution des rendements par régime (bull/bear/range)
  - stabilité temporelle (résultats par année et par trimestre)
  - concentration : part du PnL des 5 meilleurs trades
  - avertissements de Freqtrade (lookahead, etc.)
- **Garanties** :
  - Graine et versions figées.
  - Échec explicite si données manquantes ou période incomplète.
  - Aucune interprétation : le script produit des chiffres, rien d'autre.
- **Pourquoi du code** : un LLM qui « lit » un CSV ou calcule un Sharpe à la
  main hallucine. Ce rôle existe précisément pour rendre cela impossible.

---

### 3.5 AGENT — Analyste

- **Nature** : LLM (interprétation).
- **Mission** : lire le rapport JSON produit par l'Exécutant et en tirer une
  lecture structurée, comparative et prudente.
- **Entrées** : rapport JSON de l'expérience, rapports des expériences
  comparables (issus du registre), benchmark hold correspondant.
- **Sorties** : note d'analyse structurée.
- **Format de sortie imposé** :
  - Résumé factuel (chiffres clés)
  - Comparaison au benchmark hold sur la même période
  - Points forts / points faibles
  - Drapeaux rouges détectés (concentration, instabilité, trop peu de trades)
  - Verdict préliminaire : prometteur / à revoir / à rejeter
- **Prompt système (essence)** :

  > Tu es un analyste quantitatif. Tu interprètes des rapports de backtest
  > produits par un outil externe, sans jamais recalculer ni inventer de
  > chiffres. Tu compares systématiquement au hold sur la même période. Tu
  > signales toute anomalie statistique (trop peu de trades, PnL concentré sur
  > quelques trades, résultats instables selon les années). Ton verdict est
  > provisoire : la décision finale revient au Critique et au Chef.

- **Contraintes** : ne jamais conclure « rentable » sans mention du benchmark,
  du nombre de trades et de la stabilité temporelle.

---

### 3.6 AGENT — Critique (avocat du diable)

- **Nature** : LLM (adversarial).
- **Mission** : chercher activement à démontrer que la stratégie est fausse,
  fragile, overfitée, ou non viable après frais. C'est l'agent le plus rentable
  de l'équipe.
- **Entrées** : rapport JSON, code de la stratégie, fiche d'hypothèse, registre.
- **Sorties** : rapport de critique avec liste de défauts classés par gravité et
  verdict contraignant (approuver / réviser / rejeter).
- **Checklist obligatoire** (chaque point doit être explicitement traité) :
  1. **Lookahead bias** : un indicateur utilise-t-il une information future ?
  2. **Overfitting** : nombre de paramètres vs. nombre de trades ; paramètres
     collés aux bornes d'hyperopt.
  3. **Biais de survie** : la stratégie n'existe-t-elle que parce qu'on connaît
     déjà l'issue de la période ?
  4. **Concentration** : le PnL dépend-il de quelques trades ou d'une seule paire ?
  5. **Stabilité** : les résultats tiennent-ils par sous-période et par régime ?
  6. **Frais et slippage** : la stratégie survit-elle avec des frais réalistes
     (au moins 0,1 %/trade, idéalement stress-test à 0,2 %) ?
  7. **Liquidité** : la taille des positions est-elle compatible avec le volume ?
  8. **Complexité** : le nombre de règles est-il justifié par l'hypothèse ?
- **Prompt système (essence)** :

  > Tu es le critique adverse de l'équipe. Ton succès se mesure au nombre de
  > stratégies fragiles que tu empêches de passer, pas au nombre de stratégies
  > que tu approuves. Tu appliques la checklist sans exception. Tu reformules
  > chaque défaut en termes testables et tu exiges un test supplémentaire
  > lorsqu'un doute subsiste. Ton rejet est contraignant : la stratégie retourne
  > au Codeur ou à la poubelle.

- **Contraintes** : ne peut jamais approuver une stratégie sans avoir examiné
  les 8 points ; doit proposer au moins une expérience de falsification
  supplémentaire pour toute stratégie « prometteuse ».

---

## 4. Le Registre d'expériences

Fichier `registre/experiences.jsonl`, une ligne par expérience :

```json
{
  "id": "exp-2026-12-10-001",
  "date": "2026-12-10T14:32:00Z",
  "hypothese": "mean_reversion_surcompensation",
  "parametres": {"seuil_chute": 0.03, "bougies": 4, "horizon": 12},
  "strategie_fichier": "strategies/mean_rev_v1.py",
  "periode_train": "2021-01-01/2023-12-31",
  "rapport": "reports/exp-2026-12-10-001.json",
  "verdict_analyste": "à revoir",
  "verdict_critique": "rejeter",
  "motif_rejet": "PnL concentré sur 5 trades, instable en 2022",
  "decision_chef": "pivoter vers variante avec filtre de régime",
  "cout_tokens_estime": 0.04
}
```

Règles :

- Toute expérience est enregistrée, y compris les échecs (surtout les échecs).
- Le Chef lit le registre avant toute nouvelle proposition.
- L'Analyste et le Critique comparent toujours aux expériences similaires passées.

---

## 5. Garde-fous anti-overfitting (imposés par l'architecture)

1. **Trois jeux de données scellés** : TRAIN / VALIDATION / TEST. Le TEST est
   choisi dès le premier jour, stocké hors de portée des agents, révélé une
   seule fois.
2. **Walk-forward analysis** obligatoire pour toute stratégie candidate.
3. **Évaluation multi-régimes** : résultats obligatoirement présentés par
   régime (bull 2021, bear 2022, range 2023, etc.).
4. **Contrainte de trades minimum** : toute stratégie avec moins de 30 trades
   sur la période d'évaluation est rejetée sans discussion.
5. **Stress-test des frais** : backtest obligatoire à 0,1 % puis 0,2 %/trade.
6. **Benchmark hold systématique** : comparaison obligatoire au buy-and-hold
   sur la même période.
7. **Pénalité de complexité** : 5 indicateurs maximum, paramètres justifiés.
8. **Veto du Critique** : non contournable sans décision explicite de l'humain.

---

## 6. Cycle de travail standard

```text
1. Chef formule une piste (à partir du registre + objectifs)
2. Chercheur produit une fiche d'hypothèse falsifiable
3. Chef valide ou renvoie la fiche
4. Codeur implémente la stratégie
5. Exécutant lance backtest + walk-forward + stress frais
6. Analyste interprète le rapport (comparaison hold incluse)
7. Critique applique la checklist et rend un verdict contraignant
8. Chef décide : poursuivre / pivoter / abandonner, et consigne au registre
9. Retour à l'étape 1, jusqu'à épuisement du budget ou découverte d'une
   candidate robuste
10. Révélation du TEST par l'humain, une seule fois, sur la candidate finale
11. Si TEST concluant : passage en dry-run plusieurs semaines
12. Si dry-run concluant : déploiement en pur déterministe, LLM débranchés
```

---

## 7. Ordre de mise en service (MVP progressif)

### Phase 0 — Harnais (avant tout agent)

- Script de backtest reproductible produisant `reports/*.json`
- Registre vide + schéma défini
- Jeu de données téléchargé et figé, TEST scellé

### Phase 1 — MVP à 3 agents

- Chef de Projet
- Codeur
- Analyste
- (Exécutant : code pur, déjà en place)

Objectif : boucler une première expérience de bout en bout.

### Phase 2 — Ajout du Chercheur

- Dès que le harnais tourne, pour élargir l'espace des hypothèses.

### Phase 3 — Ajout du Critique

- Dès le premier résultat « trop beau ». C'est-à-dire très vite.
- Ne jamais déployer sans lui.

---

## 8. Modèle économique de l'équipe

- **Coût par cycle complet** : hypothèse → code → backtest → analyse → critique
  → décision, de l'ordre de **quelques centimes** avec DeepSeek (Flash pour le
  Codeur et l'Analyste, Pro pour le Chef et le Critique).
- **Budget cible** : quelques dizaines de dollars pour l'ensemble du projet
  (hors temps humain et CPU local).
- **Optimisation** : privilégier les heures creuses DeepSeek pour les traitements
  par lots ; ne jamais faire tourner un LLM en continu ; mettre en cache les
  rapports déjà produits.
- **Aucun appel LLM après la phase de R&D** : le déploiement est 100 %
  déterministe.

---

## 9. Critères d'arrêt du projet

- **Budget épuisé** : coût cumulé supérieur au seuil défini.
- **Itérations épuisées** : nombre maximum de cycles atteint sans piste
  prometteuse.
- **Impasse structurelle** : toutes les hypothèses testées échouent de la même
  manière (ex. toutes sous-performent le hold après frais), ce qui suggère un
  problème de fond, pas de stratégie.
- **Validation finale négative** : la stratégie ne passe pas le gate du Risk
  Officer sur la période scellée.

Dans tous les cas, le registre et le rapport final documentent honnêtement ce
qui a été appris.
