"""Tests for `pulseboard.loader`."""

from pathlib import Path

import pytest

from pulseboard.loader import load_board_data, load_delivered_stories


def test_load_board_data_valid(tmp_path: Path) -> None:
    metrics_file = tmp_path / "metrics.yaml"
    metrics_file.write_text(
        """
project_name: "DemoBoard"
subtitle: "Test subtitle"
environment: "Staging"
kpis:
  - id: uptime
    name: "Uptime"
    value: 99.9
    unit: "%"
    status: "ok"
    target: ">= 99.5%"
    trend: "+0.1%"
    description: "Availability"
""",
        encoding="utf-8",
    )

    board = load_board_data(metrics_file)
    assert board.project_name == "DemoBoard"
    assert board.environment == "Staging"
    assert len(board.kpis) == 1
    assert board.kpis[0].id == "uptime"
    assert board.kpis[0].value == 99.9
    assert board.kpis[0].status == "ok"


def test_load_board_data_rejects_invalid_status(tmp_path: Path) -> None:
    metrics_file = tmp_path / "metrics.yaml"
    metrics_file.write_text(
        """
project_name: "DemoBoard"
kpis:
  - id: bad
    name: "Bad KPI"
    value: 10
    status: "unknown"
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid KPI status"):
        load_board_data(metrics_file)


def test_load_board_data_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_board_data(tmp_path / "missing.yaml")


def test_load_delivered_stories_filters_done_and_sorts_desc(tmp_path: Path) -> None:
    (tmp_path / "story-001.md").write_text(
        """---
id: "STORY-001"
title: "First story"
status: "Done"
issue: "#1"
delivered_by: "Bootstrap"
---
# First
""",
        encoding="utf-8",
    )
    (tmp_path / "story-002.md").write_text(
        """---
id: "STORY-002"
title: "Draft story"
status: "In Progress"
issue: "#2"
delivered_by: "Claude"
---
# Draft
""",
        encoding="utf-8",
    )
    (tmp_path / "story-003.md").write_text(
        """---
id: "STORY-003"
title: "Latest story"
status: "done"
issue: "#3"
delivered_by: "Claude Code Cloud"
---
# Latest
""",
        encoding="utf-8",
    )

    stories = load_delivered_stories(tmp_path)
    assert [s.id for s in stories] == ["STORY-003", "STORY-001"]
    assert stories[0].title == "Latest story"
