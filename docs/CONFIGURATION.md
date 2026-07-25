# Guide de configuration — rules.yaml

## Structure

```yaml
defaults:
  time_tolerance_seconds: 30
  amount_tolerance_absolute: 0.50
  amount_tolerance_relative: 0.001
  currency_strict: true

overrides:
  - source: CORE_BANKING
    target: TELCO_MOBILE_MONEY
    time_tolerance_seconds: 45
```

## Champs

| Champ | Type | Description |
|---|---|---|
| `time_tolerance_seconds` | float | Fenêtre de tolérance sur l'horodatage (actuellement informatif — voir note ci-dessous) |
| `amount_tolerance_absolute` | float | Écart de montant maximal accepté, en unité de devise |
| `amount_tolerance_relative` | float | Écart de montant maximal accepté, en proportion du montant source (0.001 = 0.1%) |
| `currency_strict` | bool | Si `true`, une devise différente entre source et cible est toujours une anomalie |

Une transaction est acceptée si l'écart de montant est **sous le seuil absolu OU sous le seuil relatif** (le plus permissif des deux s'applique).

## Surcharges par paire (`overrides`)

Chaque entrée d'`overrides` cible une paire `(source, target)` précise et ne redéfinit que les champs qu'elle spécifie ; les champs omis retombent sur `defaults`. Utile quand plusieurs paires de systèmes ont des besoins différents (ex. plusieurs Telcos avec des SLA réseau différents).

## Note sur `time_tolerance_seconds`

Dans la version actuelle du moteur (`engine.py`), le delta de temps est **calculé et exposé** dans chaque `ReconciliationResult` (`time_delta_seconds`), mais n'est pas encore utilisé comme critère de classification (seuls le statut et le montant le sont). L'ajout d'une classification basée sur ce delta est une évolution prévue et documentée dans `CHANGELOG.md`.
