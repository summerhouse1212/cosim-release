"""Gantt-style timeline for CoSim release schedule."""

from __future__ import annotations

from datetime import timedelta

import pandas as pd
import plotly.graph_objects as go

from lib.data_loader import compute_delay_days
from lib.delta_store import filter_release_plan

COLOR_ON_TRACK = "#27ae60"
COLOR_DELAYED = "#c0392b"
COLOR_TARGET = "#1a3a5c"
MIN_BAR_DAYS = 5


def _to_ms(ts: pd.Timestamp) -> int:
    return int(pd.Timestamp(ts).timestamp() * 1000)


def _fmt_date(ts: object) -> str:
    if pd.isna(ts):
        return "—"
    return pd.Timestamp(ts).strftime("%m/%d/%Y")


def _release_rows(
    df: pd.DataFrame,
    program: str,
    cadences: list[int],
    domains: list[str],
) -> list[dict]:
    subset = filter_release_plan(df, program, cadences, None)
    multi_cadence = len(cadences) > 1
    rows: list[dict] = []
    for domain in domains:
        domain_rows = subset[subset["Domain"] == domain].sort_values(["Cadence", "CoSim_Version"])
        for _, row in domain_rows.iterrows():
            target = row.get("Target_Release_Date")
            estimated = row.get("Estimated_Release_Date")
            if pd.isna(target) and pd.isna(estimated):
                continue
            cadence_tag = f" [{int(row['Cadence'])}]" if multi_cadence else ""
            label = f"{row['Domain']}{cadence_tag}  {row['CoSim_Version']}"
            rows.append(
                {
                    "label": label,
                    "domain": row["Domain"],
                    "version": row["CoSim_Version"],
                    "target": target,
                    "estimated": estimated,
                    "delay_days": compute_delay_days(row),
                }
            )
    return rows


def build_timeline_figure(
    df: pd.DataFrame,
    program: str,
    cadences: list[int],
    domains: list[str],
) -> go.Figure | None:
    """Build a horizontal Gantt chart of target vs estimated release dates."""
    releases = _release_rows(df, program, cadences, domains)
    if not releases:
        return None

    labels: list[str] = []
    bar_widths: list[int] = []
    bar_bases: list[int] = []
    bar_colors: list[str] = []
    hover_data: list[tuple[str, str, str]] = []
    target_x: list[int] = []
    target_y: list[str] = []

    for rel in releases:
        target = rel["target"]
        estimated = rel["estimated"]
        if pd.isna(target):
            target = estimated
        if pd.isna(estimated):
            estimated = target

        delayed = rel["delay_days"] is not None and rel["delay_days"] > 0
        start = min(target, estimated)
        end = max(target, estimated)

        duration_ms = _to_ms(end) - _to_ms(start)
        min_ms = MIN_BAR_DAYS * 86400 * 1000
        if duration_ms < min_ms:
            half = timedelta(days=MIN_BAR_DAYS / 2)
            start = pd.Timestamp(target) - half
            end = pd.Timestamp(target) + half
            duration_ms = _to_ms(end) - _to_ms(start)

        labels.append(rel["label"])
        bar_bases.append(_to_ms(start))
        bar_widths.append(duration_ms)
        bar_colors.append(COLOR_DELAYED if delayed else COLOR_ON_TRACK)
        delay_text = (
            f"{rel['delay_days']} day(s)" if rel["delay_days"] and rel["delay_days"] > 0 else "On track"
        )
        hover_data.append((_fmt_date(target), _fmt_date(estimated), delay_text))

        if pd.notna(rel["target"]):
            target_x.append(_to_ms(rel["target"]))
            target_y.append(rel["label"])

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            name="Release window",
            y=labels,
            x=bar_widths,
            base=bar_bases,
            orientation="h",
            marker=dict(color=bar_colors, line=dict(color="#ffffff", width=1)),
            customdata=hover_data,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Target: %{customdata[0]}<br>"
                "Estimated: %{customdata[1]}<br>"
                "Status: %{customdata[2]}<extra></extra>"
            ),
        )
    )

    if target_x:
        fig.add_trace(
            go.Scatter(
                name="Target date",
                x=target_x,
                y=target_y,
                mode="markers",
                marker=dict(
                    symbol="diamond",
                    size=9,
                    color=COLOR_TARGET,
                    line=dict(width=1, color="#ffffff"),
                ),
                hovertemplate="<b>%{y}</b><br>Target: %{x|%b %d, %Y}<extra></extra>",
            )
        )

    cadence_label = ", ".join(str(int(c)) for c in cadences)
    title = f"CoSim {cadence_label} Release Timeline — {program}"
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#1a3a5c")),
        barmode="overlay",
        height=max(320, 80 + len(labels) * 36),
        margin=dict(l=10, r=20, t=50, b=40),
        xaxis=dict(
            type="date",
            title="Release Date",
            gridcolor="#e8ecf0",
            tickformat="%b %d, %Y",
        ),
        yaxis=dict(
            title="",
            autorange="reversed",
            gridcolor="#f0f2f5",
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        plot_bgcolor="#fafbfc",
        paper_bgcolor="#ffffff",
        hovermode="closest",
    )

    return fig


def render_timeline_legend_html() -> str:
    return """
<div class="legend">
  <span><i style="background:#27ae60"></i> On track (estimated ≤ target)</span>
  <span><i style="background:#c0392b"></i> Schedule slip (estimated &gt; target)</span>
  <span><i style="background:#1a3a5c"></i> Target release date</span>
</div>
"""
