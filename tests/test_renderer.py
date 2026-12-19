"""Tests for `pulseboard.renderer` and CLI build."""

from datetime import datetime, timezone
from pathlib import Path

from pulseboard.cli import main
from pulseboard.evaluator import build_view_model
from pulseboard.models import BmadStory, BoardData, KpiMetric
from pulseboard.renderer import render_dashboard_html

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = PROJECT_ROOT / "templates"


def test_render_dashboard_html_contains_kpis_and_stories() -> None:
    board = BoardData(
        project_name="PulseBoard Test",
        subtitle="Sous-titre test",
        environment="CI",
        kpis=(
            KpiMetric(
                id="uptime",
                name="Disponibilité",
                value=99.99,
                unit="%",
                status="ok",
                target=">= 99.9%",
                trend="+0.01%",
                description="RAS",
            ),
        ),
    )
    stories = (
        BmadStory(
            id="STORY-001",
            title="Socle MVP",
            status="Done",
            issue="#1",
            delivered_by="Bootstrap",
            filename="story-001-mvp.md",
        ),
    )
    vm = build_view_model(
        board,
        stories,
        generated_at=datetime(2026, 12, 19, 16, 0, tzinfo=timezone.utc),
    )

    html = render_dashboard_html(vm, TEMPLATES_DIR)
    assert "PulseBoard Test" in html
    assert "Disponibilité" in html
    assert "99.99" in html
    assert "STORY-001" in html
    assert "Socle MVP" in html
    assert "Statut global : Opérationnel" in html


def test_cli_build_creates_index_html(tmp_path: Path) -> None:
    output_dir = tmp_path / "dist"
    exit_code = main(
        [
            "build",
            "--data",
            str(PROJECT_ROOT / "data" / "metrics.yaml"),
            "--stories",
            str(PROJECT_ROOT / "docs" / "stories"),
            "--templates",
            str(TEMPLATES_DIR),
            "--output",
            str(output_dir),
        ]
    )

    assert exit_code == 0
    index_file = output_dir / "index.html"
    assert index_file.is_file()
    content = index_file.read_text(encoding="utf-8")
    assert "PulseBoard" in content
    assert "STORY-001" in content


def test_render_shows_health_score_without_cdn() -> None:
    kpis = tuple(
        KpiMetric(id=f"k{i}", name=f"K{i}", value=i, unit="u", status=st)  # type: ignore[arg-type]
        for i, st in enumerate(["ok"] * 6 + ["warning"] * 2)
    )
    board = BoardData(project_name="P", subtitle="s", environment="CI", kpis=kpis)
    vm = build_view_model(board, (), datetime(2026, 1, 1, tzinfo=timezone.utc))
    html = render_dashboard_html(vm, TEMPLATES_DIR)
    assert "88/100" in html
    assert 'data-testid="health-score"' in html
    assert "http://" not in html and "https://" not in html
