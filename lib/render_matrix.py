"""Render the CoSim matrix as HTML for Streamlit."""

from __future__ import annotations

import html

from lib.matrix_view import build_matrix_data


def _esc(text: object) -> str:
    return html.escape(str(text) if text is not None else "")


def render_matrix_html(
    df,
    program: str,
    cadence: int | str,
    domains: list[str],
    highlight_domain: str | None = None,
) -> str:
    rows, domain_cols = build_matrix_data(df, program, cadence, domains)
    if not rows:
        return "<p>No data for the selected filters.</p>"

    parts = ['<div class="matrix-wrap"><table class="cosim-matrix">']

    # Header row 1: test chamber (domain) names as column headers
    parts.append("<thead><tr>")
    parts.append('<th class="sticky-left" rowspan="3">Supplier / Group</th>')
    parts.append('<th class="sticky-left-2" rowspan="3">Release Stage / Content</th>')
    parts.append('<th class="sticky-target" rowspan="3">Target CoSim<br>Release Date</th>')
    if domain_cols:
        parts.append(
            f'<th colspan="{len(domain_cols)}" class="chamber-banner">Test Chamber (CoSim Domain)</th>'
        )
    parts.append("</tr>")

    # Header row 2: individual chamber columns
    parts.append("<tr>")
    for col in domain_cols:
        hl = " col-highlight" if highlight_domain and col["domain"] == highlight_domain else ""
        parts.append(f'<th class="chamber-header{hl}">{_esc(col["domain"])}</th>')
    parts.append("</tr>")

    # Header row 3: target release dates per chamber
    parts.append('<tr class="date-row">')
    for col in domain_cols:
        date_cls = "date-row"
        if col["delayed"]:
            date_cls += " date-delayed"
        elif col["target_date"]:
            date_cls += " date-ok"
        hl = " col-highlight" if highlight_domain and col["domain"] == highlight_domain else ""
        parts.append(f'<th class="{date_cls}{hl}">{_esc(col["target_date"])}</th>')
    parts.append("</tr></thead><tbody>")

    for row in rows:
        if row["kind"] == "section":
            colspan = 3 + len(domain_cols)
            parts.append(
                f'<tr class="section-row"><td colspan="{colspan}">{_esc(row["title"])}</td></tr>'
            )
            continue

        tr_class = row.get("label_css", "row-default")
        parts.append(f'<tr class="{_esc(tr_class)}">')
        parts.append(f'<td class="sticky-left">{_esc(row["group"])}</td>')
        parts.append(f'<td class="sticky-left-2">{_esc(row["label"])}</td>')
        parts.append(f'<td class="sticky-target">{_esc(row["target_date"])}</td>')

        for i, cell in enumerate(row["cells"]):
            hl = ""
            if highlight_domain and i < len(domain_cols) and domain_cols[i]["domain"] == highlight_domain:
                hl = " col-highlight"
            parts.append(
                f'<td class="{cell["css"]}{hl}">{_esc(cell["text"])}</td>'
            )
        parts.append("</tr>")

    parts.append("</tbody></table></div>")
    return "\n".join(parts)


def render_legend_html() -> str:
    return """
<div class="legend">
  <span><i style="background:#b8d4e8"></i> Planned / Included (X)</span>
  <span><i style="background:#c8cdd3"></i> Not Applicable (NA)</span>
  <span><i style="background:#fdeaa8"></i> L1 vECU milestone</span>
  <span><i style="background:#d6eaf8"></i> L3 vECU milestone</span>
  <span><i style="background:#e74c3c"></i> Required but Late / Risk</span>
  <span><i style="background:#f9e79f"></i> Hybrid / Watch</span>
  <span><i style="background:#27ae60"></i> Target date on track</span>
  <span><i style="background:#c0392b"></i> Target date slipped</span>
</div>
"""
