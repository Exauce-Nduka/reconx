# Contribuer à ReconX

Merci de votre intérêt pour ReconX ! Ce guide résume comment contribuer efficacement.

## Mise en place de l'environnement

```bash
git clone <repo_url>
cd reconx
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e ".[dev]"
```

## Avant de soumettre une Pull Request

```bash
ruff check reconx/
black reconx/ --check
pytest tests/ -v --cov=reconx
```

Toute PR doit :
- Passer le linting (`ruff`) et le formatage (`black`)
- Inclure des tests pour tout nouveau comportement (voir `tests/`)
- Ne pas dégrader la couverture de tests existante

## Ajouter un nouveau parser

Hériter de `reconx.parsers.base.BaseParser` et implémenter `parse(self, path)`. Voir `csv_parser.py` et `json_parser.py` comme référence. Ajouter les tests correspondants dans `tests/test_parsers.py`.

## Ajouter un nouveau reporter

Suivre le pattern de `reporters/json_reporter.py` : une fonction `write_*_report(results, summary, output_path)`.

## Code de conduite

Voir `CODE_OF_CONDUCT.md`.
