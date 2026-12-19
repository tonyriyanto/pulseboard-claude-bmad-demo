---
id: "STORY-002"
title: "Score de santé global (0-100)"
status: "Done"
issue: "#1"
delivered_by: "Claude Code Cloud × BMAD v7.2.1"
---

# STORY-002 — Score de santé global (0-100)

## 1. Spécification Produit (PM / PO)

**User Story** : En tant qu'utilisateur de PulseBoard, je veux voir un score de santé global sur 100
afin de juger l'état de la plateforme d'un coup d'œil.

**Critères d'acceptation**
- **AC1** : Score entier = moyenne des points des KPI (ok = 100, warning = 50, critical = 0), arrondie
  à l'entier le plus proche, les demis arrondis au supérieur.
- **AC2** : Sans aucun KPI, le score vaut 100.
- **AC3** : Le score est affiché près du statut global au format « 88/100 ».
- **AC4** : Le template reste autonome (aucun CDN / URL externe).
- **AC5** : Tests `pytest` ajoutés et passants.

**Hors périmètre** : historisation du score, pondération des KPI, seuils/couleurs propres au score.

## 2. Conception Technique (Architect)

- **Fichiers impactés** : `src/pulseboard/evaluator.py` (`compute_health_score`, `KPI_POINTS`),
  `src/pulseboard/models.py` (`DashboardViewModel.health_score`), `templates/index.html.j2`,
  `docs/architecture.md`.
- **Décisions** : arithmétique entière `(2·total + n) // (2·n)` pour un arrondi demi-supérieur exact,
  sans les flottants ni l'arrondi bancaire de `round()`. Score affiché dans le badge de statut global.
- **Cas limites** : liste vide → 100 ; un seul KPI ; demis (300/8 = 37,5 → 38).
- **Risques** : champ requis ajouté à `DashboardViewModel` (seul `build_view_model` le construit) ;
  statut KPI inconnu → `KeyError`, mais le loader valide déjà les statuts.

## 3. Journal d'Implémentation (Dev)

| AC | Fichiers | Tests |
| :--- | :--- | :--- |
| AC1 | `evaluator.py` | `test_evaluator.py::test_compute_health_score_rules`, `test_view_model_exposes_health_score` |
| AC2 | `evaluator.py` | `test_evaluator.py::test_compute_health_score_rules` |
| AC3 | `models.py`, `evaluator.py`, `index.html.j2` | `test_renderer.py::test_render_shows_health_score_without_cdn` |
| AC4 | `index.html.j2` | `test_renderer.py::test_render_shows_health_score_without_cdn` |
| AC5 | `tests/` | `pytest -v` : 12 tests passants |

## 4. Revue Adversariale & QA Gate (Code Review / QA)

Revue adversariale du diff (menée dans le contexte de l'orchestrateur, sans sous-agent) :
- Arrondi : vérifié à la main (83,33→83 ; 87,5→88 ; 37,5→38) — OK.
- Division par zéro : évitée par le retour anticipé sur liste vide — OK.
- Autres constructeurs de `DashboardViewModel` : aucun — OK.
- Aucun CDN introduit (test sur `http://`/`https://`) — OK.

Vérifications : `ruff check .` ✅ · `pytest -v` 12 passed ✅ · `python -m pulseboard build` ✅ (affiche « 88/100 »).

**QA GATE: PASS**
