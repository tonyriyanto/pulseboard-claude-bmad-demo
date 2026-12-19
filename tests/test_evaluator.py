"""Tests for `pulseboard.evaluator`."""

from datetime import datetime, timezone

from pulseboard.evaluator import build_view_model, compute_overall_status, summarize_kpis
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
