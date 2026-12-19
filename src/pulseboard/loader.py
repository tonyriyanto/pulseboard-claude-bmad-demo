"""Load metrics YAML and BMAD story metadata from disk."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from pulseboard.models import VALID_KPI_STATUSES, BmadStory, BoardData, KpiMetric, KpiStatus

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", re.DOTALL)
_HEADING_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)


def load_board_data(metrics_path: Path) -> BoardData:
    """Read and validate `data/metrics.yaml` into a `BoardData` object."""
    if not metrics_path.is_file():
        raise FileNotFoundError(f"Metrics file not found: {metrics_path}")

    raw: Any = yaml.safe_load(metrics_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("metrics.yaml must contain a YAML mapping at the root.")

    project_name = str(raw.get("project_name", "")).strip()
    if not project_name:
        raise ValueError("metrics.yaml must define a non-empty 'project_name'.")

    subtitle = str(raw.get("subtitle", "")).strip()
    environment = str(raw.get("environment", "Production")).strip()

    raw_kpis = raw.get("kpis", [])
    if not isinstance(raw_kpis, list):
        raise ValueError("'kpis' in metrics.yaml must be a list.")

    kpis: list[KpiMetric] = []
    for index, item in enumerate(raw_kpis):
        if not isinstance(item, dict):
            raise ValueError(f"KPI entry at index {index} must be a mapping.")

        status_raw = str(item.get("status", "ok")).strip().lower()
        if status_raw not in VALID_KPI_STATUSES:
            raise ValueError(
                f"Invalid KPI status '{status_raw}' for KPI '{item.get('id', index)}'. "
                f"Expected one of: {sorted(VALID_KPI_STATUSES)}."
            )

        kpi_id = str(item.get("id", f"kpi-{index + 1}")).strip()
        name = str(item.get("name", "")).strip()
        if not name:
            raise ValueError(f"KPI '{kpi_id}' must define a non-empty 'name'.")
        if "value" not in item:
            raise ValueError(f"KPI '{kpi_id}' must define a 'value'.")

        status: KpiStatus = status_raw  # type: ignore[assignment]
        kpis.append(
            KpiMetric(
                id=kpi_id,
                name=name,
                value=item["value"],
                unit=str(item.get("unit", "")).strip(),
                status=status,
                target=str(item.get("target", "")).strip(),
                trend=str(item.get("trend", "")).strip(),
                description=str(item.get("description", "")).strip(),
            )
        )

    return BoardData(
        project_name=project_name,
        subtitle=subtitle,
        environment=environment,
        kpis=tuple(kpis),
    )


def _parse_story_file(story_path: Path) -> BmadStory | None:
    """Parse YAML frontmatter (with Markdown fallback) from a BMAD story file."""
    content = story_path.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}

    match = _FRONTMATTER_RE.match(content)
    if match:
        parsed = yaml.safe_load(match.group(1))
        if isinstance(parsed, dict):
            meta = parsed

    if not meta:
        heading_match = _HEADING_RE.search(content)
        title = heading_match.group(1).strip() if heading_match else story_path.stem
        status_match = re.search(
            r"(?i)\*\*statut\*\*\s*:\s*([^\n]+)|\*\*status\*\*\s*:\s*([^\n]+)", content
        )
        status_val = "Draft"
        if status_match:
            status_val = (status_match.group(1) or status_match.group(2) or "Draft").strip()
        meta = {
            "id": story_path.stem.upper(),
            "title": title,
            "status": status_val,
            "issue": "-",
            "delivered_by": "Claude × BMAD",
        }

    return BmadStory(
        id=str(meta.get("id", story_path.stem.upper())).strip(),
        title=str(meta.get("title", story_path.stem)).strip(),
        status=str(meta.get("status", "Draft")).strip(),
        issue=str(meta.get("issue", "-")).strip(),
        delivered_by=str(meta.get("delivered_by", "Claude × BMAD")).strip(),
        filename=story_path.name,
    )


def load_delivered_stories(stories_dir: Path) -> tuple[BmadStory, ...]:
    """Load BMAD stories with status `Done`, sorted newest (`id` descending) first."""
    if not stories_dir.is_dir():
        return ()

    delivered: list[BmadStory] = []
    for path in sorted(stories_dir.glob("*.md")):
        story = _parse_story_file(path)
        if story and story.status.lower() == "done":
            delivered.append(story)

    delivered.sort(key=lambda s: s.id, reverse=True)
    return tuple(delivered)
