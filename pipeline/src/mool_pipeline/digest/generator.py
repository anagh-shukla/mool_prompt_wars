"""Jinja2 + WeasyPrint bilingual weekly digest export to /out/digests (offline, no email)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, select_autoescape


@dataclass(frozen=True)
class DigestIssue:
    """Top issue entry for a department's weekly digest."""

    cluster_id: str
    title_en: str
    title_hi: str
    district: str
    complaint_count: int
    repeat_pct: float
    hypothesis_en: str
    hypothesis_hi: str
    action_en: str
    action_hi: str
    cited_ids: list[str]


_DIGEST_TEMPLATE = """<!DOCTYPE html>
<html lang="{{ lang }}">
<head>
  <meta charset="utf-8" />
  <title>MOOL Weekly Digest — {{ department }}</title>
  <style>
    body {
      font-family: "Noto Sans Devanagari", system-ui, sans-serif;
      color: #111827;
      margin: 24px;
    }
    .badge { display: inline-block; padding: 2px 8px; border: 1px solid #374151; font-size: 12px; }
    table { width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 13px; }
    th, td { border: 1px solid #d1d5db; padding: 8px; text-align: left; vertical-align: top; }
    th { background: #f3f4f6; }
  </style>
</head>
<body>
  <span class="badge">SYNTHETIC DATA</span>
  <h1>MOOL (मूल) — {{ department }}</h1>
  <p>{{ subtitle }}</p>
  <table>
    <thead>
      <tr>
        <th>{{ col_issue }}</th>
        <th>{{ col_district }}</th>
        <th>{{ col_count }}</th>
        <th>{{ col_cause }}</th>
        <th>{{ col_action }}</th>
      </tr>
    </thead>
    <tbody>
      {% for item in issues %}
      <tr>
        <td>{{ item.title_hi if lang == 'hi' else item.title_en }}<br/>
            <small>{{ item.cited_ids | join(', ') }}</small></td>
        <td>{{ item.district }}</td>
        <td>{{ item.complaint_count }} ({{ item.repeat_pct }}%)</td>
        <td>{{ item.hypothesis_hi if lang == 'hi' else item.hypothesis_en }}</td>
        <td>{{ item.action_hi if lang == 'hi' else item.action_en }}</td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</body>
</html>
"""


def render_weekly_digest(
    department: str,
    issues: list[DigestIssue],
    out_dir: Path,
    lang: str = "en",
    render_pdf: bool = True,
) -> tuple[Path, Path | None]:
    """Render top-5 department digest HTML and optional WeasyPrint PDF to out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_issues = [i for i in issues if i.complaint_count >= 5][:5]

    env = Environment(autoescape=select_autoescape(["html", "xml"]))
    tmpl = env.from_string(_DIGEST_TEMPLATE)
    ctx = {
        "lang": lang,
        "department": department,
        "issues": safe_issues,
        "subtitle": (
            "शीर्ष 5 समस्याएं, साक्ष्य और सुझाए गए कदम"
            if lang == "hi"
            else "Top 5 recurring issues, evidence, and suggested actions"
        ),
        "col_issue": "समस्या" if lang == "hi" else "Issue",
        "col_district": "जिला" if lang == "hi" else "District",
        "col_count": "शिकायतें" if lang == "hi" else "Complaints",
        "col_cause": "संभावित कारण" if lang == "hi" else "Likely cause",
        "col_action": "सुझाया गया कदम" if lang == "hi" else "Suggested action",
    }
    html_str = tmpl.render(**ctx)
    slug = department.lower().replace(" ", "_").replace("&", "and")
    html_path = out_dir / f"digest_{slug}_{lang}.html"
    html_path.write_text(html_str, encoding="utf-8")

    pdf_path: Path | None = None
    if render_pdf:
        try:
            from weasyprint import HTML

            candidate_pdf = out_dir / f"digest_{slug}_{lang}.pdf"
            HTML(string=html_str).write_pdf(str(candidate_pdf))
            pdf_path = candidate_pdf
        except OSError:
            # Windows host may lack GTK/Pango; Docker Linux container includes full WeasyPrint libs.
            pdf_path = None

    return html_path, pdf_path
