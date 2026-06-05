"""Chamber-centric summary table (one row per test chamber)."""

from __future__ import annotations

import pandas as pd

from lib.data_loader import (
    CONTENT_TYPE_BOTH,
    CONTENT_TYPE_ECU,
    CONTENT_TYPE_TECH,
    content_display_label,
    get_summary_content_columns,
)

TECH_ROW_BG = "#4a7ab8"
ECU_ROW_BG = "#2e5a7a"
RELEASE_ROW_BG = "#1a3a5c"
COLOR_YES = "background-color: #c8e6d0; color: #2d6a4f; font-weight: 500; text-align: center; border: 1px solid #a3d4b1"
COLOR_NO = "background-color: #f8d7da; color: #a94442; font-weight: 500; text-align: center; border: 1px solid #f1b0b7"
COLOR_NA = "background-color: #e2e5e8; color: #6c757d; font-weight: 500; text-align: center; border: 1px solid #cfd4d9"
COLOR_EMPTY = "color: #cccccc; text-align: center; background-color: #2c5282"
COLOR_DATE = "text-align: center; color: #ffffff; background-color: #2c5282; font-weight: 500"
COLOR_NEUTRAL = "text-align: center; color: #ffffff; background-color: #2c5282"
from lib.matrix_view import _pick_domain_row


def summary_column_key(chamber: str, cadence: int, multi_cadence: bool) -> str:
    if multi_cadence:
        return f"{chamber} ({int(cadence)})"
    return chamber


def parse_summary_column_key(col: str, default_cadence: int) -> tuple[str, int]:
    if col.endswith(")") and " (" in col:
        chamber, cadence_str = col.rsplit(" (", 1)
        return chamber, int(cadence_str.rstrip(")"))
    return col, default_cadence


def _fmt_date(val: object) -> str:
    if pd.isna(val):
        return "—"
    try:
        return pd.Timestamp(val).strftime("%m/%d/%Y")
    except (ValueError, TypeError):
        return str(val)


def _normalize_status(raw: object) -> str:
    text = str(raw).strip() if pd.notna(raw) else ""
    lower = text.lower()
    if lower in ("yes", "y", "true", "1", "x"):
        return "Yes"
    if lower in ("no", "n", "false", "0"):
        return "No"
    if lower in ("na", "n/a", "-", ""):
        return "NA"
    return text or "NA"


def build_chamber_summary(
    df: pd.DataFrame,
    program: str,
    cadences: list[int],
    chambers: list[str],
    content_type: str = CONTENT_TYPE_TECH,
) -> pd.DataFrame:
    """Build a transposed summary table: content rows, chamber (+ cadence) columns."""
    content_cols = get_summary_content_columns(df, content_type)
    content_labels = ["Release Date"] + [
        content_display_label(col, content_type) for col in content_cols
    ]
    multi_cadence = len(cadences) > 1

    column_values: dict[str, dict[str, str]] = {}
    for chamber in chambers:
        for cadence in cadences:
            col_key = summary_column_key(chamber, cadence, multi_cadence)
            row = _pick_domain_row(df, program, cadence, chamber)
            if row is None:
                column_values[col_key] = {}
                continue
            column_values[col_key] = {
                "Release Date": _fmt_date(row.get("Target_Release_Date")),
                **{
                    content_display_label(col, content_type): _normalize_status(row.get(col, ""))
                    for col in content_cols
                },
            }

    if not column_values:
        return pd.DataFrame()

    column_order = [
        summary_column_key(chamber, cadence, multi_cadence)
        for chamber in chambers
        for cadence in cadences
    ]

    rows: list[dict] = []
    for label in content_labels:
        entry: dict = {"Content": label}
        for col_key in column_order:
            values = column_values.get(col_key)
            if values:
                entry[col_key] = values.get(label, "NA")
            else:
                entry[col_key] = "—"
        rows.append(entry)

    return pd.DataFrame(rows)


def _row_kind(label: str, content_type: str) -> str:
    if label == "Release Date":
        return "release"
    if content_type == CONTENT_TYPE_ECU:
        return "ecu"
    if content_type == CONTENT_TYPE_TECH:
        return "tech"
    return "ecu" if " — " in label else "tech"


def _content_header_style(label: str, content_type: str) -> str:
    kind = _row_kind(label, content_type)
    bg = {
        "release": RELEASE_ROW_BG,
        "tech": TECH_ROW_BG,
        "ecu": ECU_ROW_BG,
    }[kind]
    return (
        f"font-weight: 600; color: #ffffff; background-color: {bg}; "
        "text-align: left; border: 1px solid #9eb0c4; padding: 6px 10px"
    )


def style_summary_table(
    summary: pd.DataFrame,
    content_type: str = CONTENT_TYPE_TECH,
):
    """Apply Yes/No box styling with distinct Tech vs ECU row headers."""

    def color_cell(val: str) -> str:
        text = str(val).strip()
        if text == "Yes":
            return COLOR_YES
        if text == "No":
            return COLOR_NO
        if text == "NA":
            return COLOR_NA
        if text == "—":
            return COLOR_EMPTY
        if "/" in text and len(text) >= 8:
            return COLOR_DATE
        return COLOR_NEUTRAL

    def style_content_column(series: pd.Series) -> list[str]:
        return [_content_header_style(label, content_type) for label in series]

    chamber_cols = [c for c in summary.columns if c != "Content"]

    styler = summary.style.apply(style_content_column, subset=["Content"])
    for col in chamber_cols:
        styler = styler.map(color_cell, subset=[col])
    return styler.set_table_styles(
        [
            {
                "selector": "thead th",
                "props": [
                    ("background-color", "#1a3a5c"),
                    ("color", "white"),
                    ("font-weight", "600"),
                    ("text-align", "center"),
                    ("border", "1px solid #9eb0c4"),
                    ("padding", "8px 10px"),
                    ("white-space", "nowrap"),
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


def render_summary_legend_html() -> str:
    return """
<div class="legend">
  <span><i style="background:#c8e6d0; border:1px solid #a3d4b1"></i> Yes</span>
  <span><i style="background:#f8d7da; border:1px solid #f1b0b7"></i> No</span>
  <span><i style="background:#e2e5e8; border:1px solid #cfd4d9"></i> NA</span>
  <span><i style="background:#4a7ab8"></i> Tech Content row</span>
  <span><i style="background:#2e5a7a"></i> ECU Content row</span>
</div>
"""
