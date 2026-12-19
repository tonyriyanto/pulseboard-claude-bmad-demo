"""Tests for `pulseboard.evaluator`."""

from datetime import datetime, timezone

from pulseboard.evaluator import (
    build_view_model,
    compute_health_score,
    compute_overall_status,
    summarize_kpis,
)
from pulseboard.models import BmadStory, BoardData, KpiMetric


def _kpi(status: str, idx: int = 1) -> KpiMetric:
    return KpiMetric(
        id=f"kpi-{idx}",
        name=f"KPI {idx}",
        value=idx,
        unit="u",
        status=status,  # type: ignore[arg-type]
    )


def test_compute_overall_status_rules() -> None:
    assert compute_overall_status(()) == "operational"
    assert compute_overall_status((_kpi("ok", 1), _kpi("ok", 2))) == "operational"
    assert compute_overall_status((_kpi("ok", 1), _kpi("warning", 2))) == "degraded"
    assert (
        compute_overall_status((_kpi("ok", 1), _kpi("warning", 2), _kpi("critical", 3)))
        == "outage"
    )


def test_summarize_kpis_counts_accurately() -> None:
    summary = summarize_kpis(
        (_kpi("ok", 1), _kpi("ok", 2), _kpi("warning", 3), _kpi("critical", 4))
    )
    assert summary.total == 4
    assert summary.ok == 2
    assert summary.warning == 1
    assert summary.critical == 1


def test_build_view_model_formats_timestamp_and_label() -> None:
    board = BoardData(
        project_name="PulseBoard",
        subtitle="Demo",
        environment="Prod",
        kpis=(_kpi("ok", 1), _kpi("warning", 2)),
    )
    stories = (
        BmadStory(
            id="STORY-001",
            title="MVP",
            status="Done",
            issue="#1",
            delivered_by="Bootstrap",
            filename="story-001.md",
        ),
    )
    fixed_dt = datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc)

    vm = build_view_model(board, stories, generated_at=fixed_dt)
    assert vm.overall_status == "degraded"
    assert vm.overall_label == "Dégradé"
    assert vm.generated_at_utc == "2026-12-19 15:00 UTC"
    assert len(vm.delivered_stories) == 1


def _kpis(*statuses: str) -> tuple[KpiMetric, ...]:
    return tuple(_kpi(st, i) for i, st in enumerate(statuses, start=1))


def test_compute_health_score_rules() -> None:
    assert compute_health_score(()) == 100  # AC2
    assert compute_health_score(_kpis("ok", "ok")) == 100
    assert compute_health_score(_kpis("warning")) == 50
    assert compute_health_score(_kpis("critical")) == 0
    assert compute_health_score(_kpis("ok", "ok", "warning")) == 83  # 83.33 -> 83
    assert compute_health_score(_kpis("ok", "warning", "critical")) == 50
    # 300/8 = 37.5 -> 38 (demi arrondi au supérieur)
    assert compute_health_score(_kpis(*["ok"] * 3, *["critical"] * 5)) == 38


def test_view_model_exposes_health_score() -> None:
    board = BoardData("P", "s", "e", kpis=_kpis(*["ok"] * 6, *["warning"] * 2))
    vm = build_view_model(board, (), datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert vm.health_score == 88  # 700/8 = 87.5 -> 88
