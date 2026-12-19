---
id: "STORY-001"
title: "Socle MVP PulseBoard (générateur Python & dashboard statique)"
status: "Done"
issue: "Initial"
delivered_by: "Bootstrap BMAD"
---

# STORY-001 — Socle MVP PulseBoard

## User Story
En tant qu'équipe produit, je veux un générateur Python minimaliste produisant un tableau de bord statique `dist/index.html` à partir de `data/metrics.yaml` et des stories BMAD terminées, afin de disposer d'un socle déployable sur GitHub Pages.

## Critères d'Acceptation
- [x] **AC1** : `loader.py` charge et valide `data/metrics.yaml` ainsi que les stories `Done` de `docs/stories/`.
- [x] **AC2** : `evaluator.py` déduit automatiquement le statut global (`operational`, `degraded`, `outage`) selon les statuts des KPI.
- [x] **AC3** : `renderer.py` génère un fichier HTML autonome `dist/index.html` via Jinja2, contenant les cartes KPI et l'historique BMAD.
- [x] **AC4** : La commande `python -m pulseboard build` s'exécute sans erreur et génère `dist/index.html`.
- [x] **AC5** : Les tests unitaires `pytest` couvrent le chargement, l'évaluation et le rendu HTML.
