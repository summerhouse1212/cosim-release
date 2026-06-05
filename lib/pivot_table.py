"""Pivot release plan data with Test Chamber (Domain) as column headers."""

from __future__ import annotations

import pandas as pd

from lib.data_loader import get_component_columns, get_tech_content_columns
from lib.matrix_view import (
    MILESTONE_ORDER,
    SUPPLIER_ORDER,
    _pick_domain_row,
    format_cell_value,
)

TIMING_ROWS = [
    ("Release Timing", "Target Release Date", "Target_Release_Date"),
    ("Release Timing", "Estimated Release Date", "Estimated_Release_Date"),
    ("Release Timing", "CoSim Version", "CoSim_Version"),
]


def _fmt_date(val: object) -> str:
    if pd.isna(val):
        return ""
    try:
        return pd.Timestamp(val).strftime("%m/%d/%Y")
    except (ValueError, TypeError):
        return str(val)


def _ordered_item_rows(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """Return (group, label, source_column) rows for the pivot index."""
    rows: list[tuple[str, str, str]] = list(TIMING_ROWS)

    comp_cols = get_component_columns(df)
    grouped: dict[str, list[tuple[str, str]]] = {}
    for col in comp_cols:
        supplier, milestone = col.rsplit("-", 1) if "-" in col else (col, col)
        grouped.setdefault(supplier.strip(), []).append((milestone.strip(), col))

    seen: set[str] = set()
    for supplier in SUPPLIER_ORDER:
        if supplier not in grouped:
            continue
        milestones = sorted(
            grouped[supplier],
            key=lambda m: (
                MILESTONE_ORDER.index(m[0]) if m[0] in MILESTONE_ORDER else 99,
                m[0],
            ),
        )
        for milestone, col in milestones:
            rows.append((supplier, milestone, col))
        seen.add(supplier)

    for supplier, milestones in grouped.items():
        if supplier in seen:
            continue
        for milestone, col in sorted(milestones, key=lambda m: m[0]):
            rows.append((supplier, milestone, col))

    rows.append(("CoSim Tech Content", "—", ""))
    for col in get_tech_content_columns(df):
        label = col.replace("Tech Content-", "").strip()
        rows.append(("CoSim Tech Content", label, col))

    return rows


def pivot_on_test_chamber(
    df: pd.DataFrame,
    program: str,
    cadence: int | str,
    domains: list[str],
) -> pd.DataFrame:
    """
    Pivot long-format release data so each Test Chamber (Domain) is a column.

    Returns DataFrame indexed by (Group, Item) with one column per test chamber.
    """
    if not domains:
        return pd.DataFrame()

    item_rows = _ordered_item_rows(df)
    data_rows = [
        (g, l, c)
        for g, l, c in item_rows
        if not (g == "CoSim Tech Content" and l == "—")
    ]
    chamber_data: dict[str, list[str]] = {}

    for domain in domains:
        drow = _pick_domain_row(df, program, cadence, domain)
        values: list[str] = []
        for _group, label, col in data_rows:
            if drow is None:
                values.append("NA")
                continue
            if col in ("Target_Release_Date", "Estimated_Release_Date"):
                values.append(_fmt_date(drow.get(col)))
            elif col == "CoSim_Version":
                values.append(str(drow.get(col, "") or ""))
            elif not col:
                values.append("")
            else:
                text, _css = format_cell_value(drow.get(col, ""))
                values.append(text)
        chamber_data[domain] = values

    index = pd.MultiIndex.from_tuples(
        [(g, l) for g, l, _ in data_rows],
        names=["Group", "Item"],
    )
    pivot = pd.DataFrame(chamber_data, index=index)
    pivot.columns.name = "Test Chamber"
    return pivot


def style_pivot_table(pivot: pd.DataFrame):
    """Apply Excel-like colors to pivoted release table."""

    def color_cell(val: str) -> str:
        text = str(val).strip()
        lower = text.lower()
        if text == "X":
            return "background-color: #b8d4e8; color: #1a3a5c; font-weight: 700; text-align: center"
        if text == "NA":
            return "background-color: #c8cdd3; color: #5a6270; text-align: center"
        if lower in ("no", "") and text == "":
            return "background-color: #ffffff; text-align: center"
        if "late" in lower or "not possible" in lower:
            return "background-color: #e74c3c; color: white; font-weight: 600; text-align: center"
        if lower in ("hybrid", "*"):
            return "background-color: #f9e79f; color: #7d6608; text-align: center"
        if "/" in text and len(text) >= 8:
            return "background-color: #eafaf1; text-align: center"
        return "text-align: center"

    body_cols = pivot.columns.tolist()
    return pivot.style.map(color_cell).set_table_styles(
        [
            {
                "selector": "thead th",
                "props": [
                    ("background-color", "#1a3a5c"),
                    ("color", "white"),
                    ("font-weight", "600"),
                    ("text-align", "center"),
                    ("border", "1px solid #9eb0c4"),
                    ("padding", "6px"),
                ],
            },
            {
                "selector": "tbody th",
                "props": [
                    ("background-color", "#e8eef4"),
                    ("color", "#1a3a5c"),
                    ("font-weight", "600"),
                    ("text-align", "left"),
                    ("border", "1px solid #9eb0c4"),
                    ("padding", "4px 8px"),
                ],
            },
            {
                "selector": "td",
                "props": [
                    ("border", "1px solid #9eb0c4"),
                    ("padding", "4px 6px"),
                    ("min-width", "90px"),
                ],
            },
        ]
    )
