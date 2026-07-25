# Changelog

## [0.1.0] — MVP initial (non publié)

### Ajouté
- Modèles Pydantic du domaine (`Transaction`, `ReconciliationResult`, `RulesConfig`)
- Parsers CSV/TSV et JSON/NDJSON
- Moteur de réconciliation (`ReconEngine`) couvrant UC-01 (écarts de statut), UC-02 (écarts de montant), UC-03 (orphelins et doublons/rejeu)
- Reporters console (Rich), JSON (SIEM-ready), HTML autonome (Jinja2)
- CLI (`reconx run`, `reconx demo`)
- Générateur de jeux de données de démonstration avec anomalies injectées
- Suite de tests (13 tests, moteur + parsers + CLI)
- Dockerfile multi-stage + docker-compose
- CI GitHub Actions (lint, tests multi-versions Python)

### Connu / à corriger (Phase 2)
- Performance mesurée à ~68s sur ~1M lignes cumulées (objectif initial : 5s). Cause identifiée : validation Pydantic non vectorisée pendant le parsing. Voir `docs/ARCHITECTURE.md`.
- `time_tolerance_seconds` est calculé mais pas encore utilisé comme critère de classification.
- Pas encore de webhooks Slack/Teams/PagerDuty (prévu Phase 3 du cadrage original).
- Taux de faux positifs non mesurable sans jeu de données réel annoté — retiré des métriques garanties.
