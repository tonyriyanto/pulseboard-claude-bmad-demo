"""HTML renderer using Jinja2 templates."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from pulseboard.models import DashboardViewModel


def render_dashboard_html(view_model: DashboardViewModel, templates_dir: Path) -> str:
    """Render `index.html.j2` to a standalone HTML string."""
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(enabled_extensions=("html", "j2")),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template("index.html.j2")
    return template.render(board=view_model)


def write_dashboard(
    view_model: DashboardViewModel,
    templates_dir: Path,
    output_dir: Path,
) -> Path:
    """Render and write `index.html` into `output_dir`."""
    output_dir.mkdir(parents=True, exist_ok=True)
    html = render_dashboard_html(view_model, templates_dir)
    output_file = output_dir / "index.html"
    output_file.write_text(html, encoding="utf-8")
    return output_file
