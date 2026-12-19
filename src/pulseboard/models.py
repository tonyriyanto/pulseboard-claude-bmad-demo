"""Domain models for PulseBoard."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

KpiStatus = Literal["ok", "warning", "critical"]
OverallStatus = Literal["operational", "degraded", "outage"]

VALID_KPI_STATUSES: frozenset[str] = frozenset({"ok", "warning", "critical"})


@dataclass(frozen=True)
class KpiMetric:
    """Single KPI card displayed on the dashboard."""

    id: str
    name: str
    value: int | float | str
    unit: str
    status: KpiStatus
    target: str = ""
    trend: str = ""
    description: str = ""


@dataclass(frozen=True)
class BoardData:
    """Raw configuration and metrics loaded from `data/metrics.yaml`."""

    project_name: str
    subtitle: str
    environment: str
    kpis: tuple[KpiMetric, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class BmadStory:
    """Metadata extracted from a BMAD story file in `docs/stories/`."""

    id: str
    title: str
    status: str
    issue: str
    delivered_by: str
    filename: str


@dataclass(frozen=True)
class StatusSummary:
    """Counts of KPIs by health status."""

    total: int
    ok: int
    warning: int
    critical: int


@dataclass(frozen=True)
class DashboardViewModel:
    """Complete view model passed to the Jinja2 template."""

    project_name: str
    subtitle: str
    environment: str
    overall_status: OverallStatus
    overall_label: str
    kpis: tuple[KpiMetric, ...]
    summary: StatusSummary
    health_score: int
    delivered_stories: tuple[BmadStory, ...]
    generated_at_utc: str
