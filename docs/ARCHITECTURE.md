# Architecture technique — ReconX

## Décisions structurantes

### Polars plutôt que Pandas
Choisi pour le multi-threading natif (Rust, pas de GIL), le support `join_asof` pour les jointures tolérantes sur horodatage, et le mode lazy/streaming pour les très gros volumes. Pandas n'est pas une dépendance du cœur du moteur.

### Decimal en sortie, Float64 en calcul
Les montants sont typés `Decimal` dans le modèle `Transaction` (précision financière, pas d'erreur d'arrondi). Les calculs de masse dans `engine.py` utilisent des `float` pour la performance ; la reconversion en `Decimal` se fait uniquement à la construction du `ReconciliationResult` final.

### Statuts inconnus → UNKNOWN, jamais d'exception
`TransactionStatus._missing_` intercepte toute valeur non reconnue et la mappe sur `UNKNOWN`, conformément à l'objectif "zero-unhandled-exception" du cahier des charges.

### rules.yaml : global d'abord, extensible sans breaking change
`RulesConfig.overrides` existe dès le MVP mais reste vide par défaut. `resolve()` fait un lookup trivial. Le jour où le besoin multi-paires apparaît, aucune migration n'est nécessaire.

## Flux de traitement

```
Fichier source (CSV/JSON) --> Parser --> list[Transaction] --\
                                                                >--> ReconEngine.reconcile() --> list[ReconciliationResult]
Fichier cible (CSV/JSON)  --> Parser --> list[Transaction] --/                                          |
                                                                                                          v
                                                                                    ReconEngine.summarize() --> ReconciliationSummary
                                                                                                          |
                                                                                    Reporters (console / json / html)
```

## Limitation de performance connue

Voir la section "Limitations connues" du `README.md`. La validation Pydantic ligne par ligne pendant le parsing est actuellement le goulot d'étranglement principal sur de gros volumes (mesuré : ~68s pour ~1M lignes cumulées, contre un objectif de 5s). L'optimisation prévue consiste à déplacer la validation stricte vers la sortie (rapports) et à s'appuyer sur le typage natif Polars pendant l'ingestion de masse.
