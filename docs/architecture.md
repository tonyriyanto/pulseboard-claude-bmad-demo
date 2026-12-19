# Architecture Technique — PulseBoard

## 1. Principes d'architecture
- **Architecture modulaire minimaliste** : séparation claire entre le chargement des données (`loader.py`), la logique métier (`evaluator.py`), le rendu HTML (`renderer.py`) et l'interface en ligne de commande (`cli.py`).
- **Typage explicite** : utilisation de `dataclasses` et d'annotations de type Python 3.11+ pour rendre le code immédiatement lisible et sûr.
- **Déterminisme** : un même état de `data/metrics.yaml` et `docs/stories/` produit un HTML prévisible et testable.
- **Zéro dépendance front-end externe** : le CSS (et éventuellement le JS léger) est intégré proprement dans `templates/index.html.j2` afin de garantir un chargement instantané sur GitHub Pages.

## 2. Modules Python (`src/pulseboard/`)

| Module | Responsabilité |
| :--- | :--- |
| `models.py` | Dataclasses immuables (`KpiMetric`, `BoardData`, `BmadStory`, `DashboardViewModel`). |
| `loader.py` | Lecture et validation de `data/metrics.yaml` + extraction des stories BMAD (`docs/stories/*.md`) avec parsing du frontmatter YAML. |
| `evaluator.py` | Calcul des indicateurs dérivés : statut global (`operational` / `degraded` / `outage`), comptage par statut, score de santé global (`compute_health_score` : ok=100, warning=50, critical=0, moyenne arrondie au supérieur pour les demis, 100 sans KPI), et assemblage du `DashboardViewModel`. |
| `renderer.py` | Rendu du template Jinja2 `templates/index.html.j2` vers `dist/index.html`. |
| `cli.py` & `__main__.py` | Commande CLI `python -m pulseboard build` acceptant `--data`, `--stories`, `--templates`, `--output`. |

## 3. Format des données

### `data/metrics.yaml`
```yaml
project_name: "PulseBoard"
subtitle: "Tableau de bord KPI & Santé — Piloté par Claude Code × BMAD"
environment: "Production (GitHub Pages)"
kpis:
  - id: uptime
    name: "Disponibilité plateforme"
    value: 99.95
    unit: "%"
    target: "≥ 99.9%"
    trend: "+0.03%"
    status: "ok"           # ok | warning | critical
    description: "Disponibilité mesurée sur les 30 derniers jours."
```

### Format standard des stories BMAD (`docs/stories/story-NNN-slug.md`)
Chaque story commence par un frontmatter YAML afin d'être lue automatiquement par `loader.py` :
```markdown
---
id: "STORY-001"
title: "Socle MVP PulseBoard"
status: "Done"
issue: "#0"
delivered_by: "Initial Setup"
---
```
Seules les stories dont `status` vaut `Done` (insensible à la casse) sont affichées dans la section **« Livré par Claude × BMAD »** du tableau de bord, triées par `id` décroissant (les plus récentes en premier).

## 4. Conventions de développement & tests
- **Tests** : placés dans `tests/` (`test_loader.py`, `test_evaluator.py`, `test_renderer.py`), exécutés via `pytest`.
- **Lint** : `ruff check .` (longueur de ligne max 100 caractères).
- **CI/CD** :
  - `.github/workflows/ci.yml` : lancé sur toute PR et tout push sur `main` (`ruff` + `pytest` + `python -m pulseboard build`).
  - `.github/workflows/pages.yml` : lancé au push sur `main`, génère `dist/index.html` et déploie vers GitHub Pages.
