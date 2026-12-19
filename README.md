# PulseBoard — Démo Claude Code × GitHub × BMAD (Python)

Tableau de bord KPI statique (`dist/index.html`), publié sur GitHub Pages et développé par une
**routine Claude Code** déclenchée par GitHub, selon **BMAD-METHOD**.

## Documentation
- [CLAUDE_SPEC.md](CLAUDE_SPEC.md) — spécification, prompt de la routine, configuration
- [docs/prd.md](docs/prd.md) · [docs/architecture.md](docs/architecture.md) · [docs/stories/](docs/stories/)

## Démarrage local
```bash
python -m venv .venv
source .venv/bin/activate        # PowerShell : .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
python -m pulseboard build
```

## Demander une évolution
1. Ouvrir une Issue avec le template *BMAD Story*.
2. Un mainteneur ajoute le label `claude-ready`.
3. La routine écrit la story, code, teste et ouvre une Pull Request.
4. Après merge, GitHub Actions publie la nouvelle version.
