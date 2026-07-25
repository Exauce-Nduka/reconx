# ReconX

Moteur universel de réconciliation de transactions et détection d'anomalies pour les écosystèmes **Banque & Telco**.

ReconX ingère des journaux de transactions hétérogènes (CSV, JSON, NDJSON), les normalise, et détecte automatiquement :
- **Écarts de statut** (timeouts réseau, incohérences d'état) — UC-01
- **Écarts de montant / devise / commission** — UC-02
- **Transactions orphelines et doublons / tentatives de rejeu** — UC-03
- **Balance de clôture et rapports d'audit** — UC-04

## Installation rapide

```bash
git clone <repo_url>
cd reconx
pip install -r requirements.txt
```

## Démarrage en une commande (mode démo)

```bash
python bin/reconx demo --output report.json --format json
```

Cela génère automatiquement un jeu de données simulé (banque + telco), exécute la réconciliation, et affiche un résumé dans le terminal.

## Utilisation avec vos propres fichiers

```bash
python bin/reconx run \
  --source bank_transactions.csv \
  --target telco_transactions.json \
  --rules config/rules.yaml \
  --output report.html \
  --format html
```

## Docker

```bash
cd docker
docker compose up --build
```

## Configuration des règles

Voir `config/rules.example.yaml` et `docs/CONFIGURATION.md`. Les tolérances de temps et de montant sont paramétrables globalement, avec possibilité de surcharge par paire de systèmes (`overrides`).

## Tests

```bash
pip install -r requirements.txt pytest
pytest tests/ -v
```

13 tests couvrent le moteur (UC-01 à UC-03), les parsers, et le CLI de bout en bout.

## Limitations connues (transparence de cadrage)

Ce dépôt est un **MVP**, pas une v1.0 finalisée. Deux points sont documentés volontairement plutôt que passés sous silence :

1. **Performance mesurée, pas supposée** : sur un test réel de ~1M lignes cumulées, le traitement prend actuellement **~68 secondes**, pas les 5 secondes visées dans le cadrage initial. Le goulot d'étranglement identifié est la **validation Pydantic ligne par ligne** pendant le parsing (le moteur de matching vectorisé Polars, lui, est rapide). La correction prévue en Phase 2 : validation en lot (bulk) via le schema Polars natif, avec construction des objets `Transaction` Pydantic uniquement à la sortie (rapports), pas pendant le traitement de masse.
2. **Taux de faux positifs non mesuré** : l'objectif "< 0,01%" du cadrage initial ne peut être vérifié sans un jeu de données réel annoté. Il est retiré des métriques garanties et reformulé en objectif de configuration (tolérances paramétrables dans `rules.yaml`).

## Licence

MIT — voir `LICENSE`.
