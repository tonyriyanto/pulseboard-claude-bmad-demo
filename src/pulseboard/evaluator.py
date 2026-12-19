"""Business rules for evaluating dashboard health and building the view model."""

from __future__ import annotations

from datetime import datetime, timezone

from pulseboard.models import (
    BmadStory,
    BoardData,
    DashboardViewModel,
    KpiMetric,
    OverallStatus,
    StatusSummary,
)

OVERALL_STATUS_LABELS: dict[OverallStatus, str] = {
    "operational": "Opérationnel",
    "degraded": "Dégradé",
    "outage": "Incident critique",
}


def compute_overall_status(kpis: tuple[KpiMetric, ...]) -> OverallStatus:
    """Compute overall board status from individual KPI statuses."""
    statuses = {kpi.status for kpi in kpis}
    if "critical" in statuses:
        return "outage"
    if "warning" in statuses:
        return "degraded"
    return "operational"


KPI_POINTS: dict[str, int] = {"ok": 100, "warning": 50, "critical": 0}


def compute_health_score(kpis: tuple[KpiMetric, ...]) -> int:
    """Return the global health score (0-100): mean KPI points, halves rounded up."""
    if not kpis:
        return 100
    total = sum(KPI_POINTS[k.status] for k in kpis)
    return (2 * total + len(kpis)) // (2 * len(kpis))


def summarize_kpis(kpis: tuple[KpiMetric, ...]) -> StatusSummary:
    """Count KPIs per status bucket."""
    ok_count = sum(1 for k in kpis if k.status == "ok")
    warning_count = sum(1 for k in kpis if k.status == "warning")
    critical_count = sum(1 for k in kpis if k.status == "critical")
    return StatusSummary(
        total=len(kpis),
        ok=ok_count,
        warning=warning_count,
        critical=critical_count,
    )


def build_view_model(
    board: BoardData,
    delivered_stories: tuple[BmadStory, ...],
    generated_at: datetime | None = None,
) -> DashboardViewModel:
    """Assemble the complete view model consumed by the HTML renderer."""
    timestamp = generated_at or datetime.now(timezone.utc)
    overall = compute_overall_status(board.kpis)
    return DashboardViewModel(
        project_name=board.project_name,
        subtitle=board.subtitle,
        environment=board.environment,
        overall_status=overall,
        overall_label=OVERALL_STATUS_LABELS[overall],
        kpis=board.kpis,
        summary=summarize_kpis(board.kpis),
        health_score=compute_health_score(board.kpis),
        delivered_stories=delivered_stories,
        generated_at_utc=timestamp.strftime("%Y-%m-%d %H:%M UTC"),
    )
