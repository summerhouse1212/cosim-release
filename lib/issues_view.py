"""Issue list view — schedule slips and missing content."""

from __future__ import annotations

import pandas as pd

from lib.data_loader import (
    CONTENT_TYPE_TECH,
    compute_delay_days,
    content_gaps,
    get_summary_content_columns,
)
from lib.delta_store import filter_release_plan


def _fmt_date(val: object) -> str:
    if pd.isna(val):
        return "—"
    return pd.Timestamp(val).strftime("%m/%d/%Y")


def build_issues_table(
    df: pd.DataFrame,
    program: str,
    cadence: int | list[int],
    chamber: str | None = None,
    content_type: str = CONTENT_TYPE_TECH,
) -> pd.DataFrame:
    """Return issues as a table: Chamber, Issue Type, Detail, Release Date."""
    content_cols = get_summary_content_columns(df, content_type)
    subset = filter_release_plan(df, program, cadence, chamber)
    rows: list[dict] = []

    for _, row in subset.iterrows():
        chamber_name = row["Domain"]
        release_date = _fmt_date(row.get("Target_Release_Date"))
        delay = compute_delay_days(row)
        cadence_tag = f" [{int(row['Cadence'])}]" if "Cadence" in row else ""
        chamber_label = f"{chamber_name}{cadence_tag}"
        if delay is not None and delay > 0:
            rows.append(
                {
                    "Chamber": chamber_label,
                    "Issue Type": "Schedule Slip",
                    "Detail": f"Estimated release slipped {delay} day(s) past target",
                    "Release Date": release_date,
                }
            )
        gaps = content_gaps(row, content_cols, content_type)
        for gap in gaps:
            rows.append(
                {
                    "Chamber": chamber_label,
                    "Issue Type": "Missing Content",
                    "Detail": gap,
                    "Release Date": release_date,
                }
            )

    if not rows:
        return pd.DataFrame(
            columns=["Chamber", "Issue Type", "Detail", "Release Date"]
        )
    return pd.DataFrame(rows)


def style_issues_table(issues: pd.DataFrame):
    def color_type(val: str) -> str:
        if val == "Schedule Slip":
            return "background-color: #fdecea; color: #c0392b; font-weight: 600"
        if val == "Missing Content":
            return "background-color: #fef9e7; color: #7d6608; font-weight: 600"
        return ""

    if issues.empty:
        return issues.style

    return (
        issues.style.map(color_type, subset=["Issue Type"])
        .set_properties(subset=["Chamber"], **{"font-weight": "600", "color": "#1a3a5c"})
        .set_table_styles(
            [
                {
                    "selector": "thead th",
                    "props": [
                        ("background-color", "#1a3a5c"),
                        ("color", "white"),
                        ("font-weight", "600"),
                        ("text-align", "left"),
                        ("border", "1px solid #9eb0c4"),
                        ("padding", "8px 10px"),
                    ],
                },
                {
                    "selector": "td",
                    "props": [
                        ("border", "1px solid #9eb0c4"),
                        ("padding", "6px 10px"),
                    ],
                },
            ]
        )
    )
