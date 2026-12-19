# CLAUDE.md — PulseBoard (BMAD-METHOD v7.2.1)

Tableau de bord KPI statique en Python. BMAD-METHOD est installé dans `.claude/skills/`,
configuré dans `_bmad/config.toml`.

## Code et commandes
- Code : `src/pulseboard/` ; template : `templates/index.html.j2` (autonome, zéro CDN) ; données : `data/metrics.yaml`.
- Installation : `pip install -e ".[dev]"`
- Vérifications : `ruff check .`, `pytest -v`, `python -m pulseboard build` (génère `dist/index.html`).

## Règles
- Lire `docs/prd.md`, `docs/architecture.md`, `docs/sprint-status.yaml` et `docs/stories/` avant toute évolution.
- Chaque story `docs/stories/story-NNN-<slug>.md` a le frontmatter `id`, `title`, `status`, `issue`,
  `delivered_by: "Claude Code Cloud × BMAD v7.2.1"`, et 4 sections (PM, Architect, Dev, QA / Code Review)
  avec la matrice `AC → Fichiers → Tests`.
- Mettre à jour `docs/sprint-status.yaml` à chaque story.
- Ne jamais pousser sur `main` : branche `feat/issue-<num>-<slug>` et Pull Request.
- En session cloud, utiliser `gh api` (REST), pas `gh issue` ni `gh pr`.
