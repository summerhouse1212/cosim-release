"""Build the CoSim release plan matrix (rows=items, columns=domains)."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

from lib.data_loader import get_component_columns, get_tech_content_columns

STATUS_YES = {"yes", "y", "true", "1", "x"}
STATUS_NO = {"no", "n", "false", "0"}
STATUS_NA = {"na", "n/a", "-"}

# Supplier groups in Excel display order (image layout)
SUPPLIER_ORDER = [
    "CHM (KPIT)",
    "TBPM (Nidec)",
    "IPE OBCM + APM (LG Magna)",
    "PDBM (Cosimex)",
    "ARS (ZF)",
    "EBCM (Bosch)",
    "EPS (Nexteer)",
    "SADM MR (BWI)",
    "SHCA Aumovio (Conti)",
]

MILESTONE_ORDER = [
    "Demo(185 ARXML)",
    "L1 vECU",
    "L3 vECU Pre Release",
    "L3 vECU Final Release",
]


@dataclass
class MatrixRow:
    group: str
    label: str
    column: str
    row_kind: str  # supplier | tech | section


def _supplier_and_milestone(col: str) -> tuple[str, str]:
    if "-" not in col:
        return col, col
    supplier, milestone = col.rsplit("-", 1)
    return supplier.strip(), milestone.strip()


def _ordered_component_columns(cols: list[str]) -> list[MatrixRow]:
    grouped: dict[str, list[str]] = {}
    for col in cols:
        supplier, milestone = _supplier_and_milestone(col)
        grouped.setdefault(supplier, []).append((milestone, col))

    rows: list[MatrixRow] = []
    seen = set()
    for supplier in SUPPLIER_ORDER:
        if supplier not in grouped:
            continue
        milestones = grouped[supplier]
        ordered = sorted(
            milestones,
            key=lambda m: (
                MILESTONE_ORDER.index(m[0]) if m[0] in MILESTONE_ORDER else 99,
                m[0],
            ),
        )
        for milestone, col in ordered:
            rows.append(
                MatrixRow(
                    group=supplier,
                    label=milestone,
                    column=col,
                    row_kind="supplier",
                )
            )
        seen.add(supplier)

    for supplier, milestones in grouped.items():
        if supplier in seen:
            continue
        for milestone, col in sorted(milestones, key=lambda m: m[0]):
            rows.append(
                MatrixRow(
                    group=supplier,
                    label=milestone,
                    column=col,
                    row_kind="supplier",
                )
            )
    return rows


def get_matrix_rows(df: pd.DataFrame) -> list[MatrixRow]:
    comp_cols = get_component_columns(df)
    tech_cols = get_tech_content_columns(df)
    rows = _ordered_component_columns(comp_cols)
    if tech_cols:
        rows.append(MatrixRow(group="CoSim Tech Content", label="", column="", row_kind="section"))
        for col in tech_cols:
            label = col.replace("Tech Content-", "").strip()
            rows.append(
                MatrixRow(group="CoSim Tech Content", label=label, column=col, row_kind="tech")
            )
    return rows


def _pick_domain_row(
    df: pd.DataFrame,
    program: str,
    cadence: int | str,
    domain: str,
) -> pd.Series | None:
    subset = df[
        (df["Program"] == program)
        & (df["Cadence"].astype(str) == str(cadence))
        & (df["Domain"] == domain)
    ]
    if subset.empty:
        return None
    if "CoSim_Version" in subset.columns:
        subset = subset.sort_values("CoSim_Version", ascending=False)
    return subset.iloc[0]


def format_cell_value(raw: object) -> tuple[str, str]:
    """Return (display text, css class)."""
    text = str(raw).strip() if pd.notna(raw) else ""
    lower = text.lower()
    if lower in STATUS_YES:
        return "X", "cell-yes"
    if lower in STATUS_NA or text == "":
        return "NA", "cell-na"
    if lower in STATUS_NO:
        return "", "cell-gap"
    if "late" in lower or "not possible" in lower:
        return text, "cell-risk"
    if lower in ("hybrid", "*"):
        return text or "*", "cell-warn"
    return text or "", "cell-neutral"


def row_label_class(label: str) -> str:
    if "L1 vECU" in label:
        return "row-l1"
    if "L3 vECU" in label or "Pre Release" in label or "Final Release" in label:
        return "row-l3"
    if "Demo" in label:
        return "row-demo"
    return "row-default"


def build_domain_columns(
    df: pd.DataFrame,
    program: str,
    cadence: int | str,
    domains: list[str],
) -> list[dict]:
    cols = []
    for domain in domains:
        row = _pick_domain_row(df, program, cadence, domain)
        target = ""
        estimated = ""
        delayed = False
        if row is not None:
            t = row.get("Target_Release_Date")
            e = row.get("Estimated_Release_Date")
            target = _fmt_date(t)
            estimated = _fmt_date(e)
            if pd.notna(t) and pd.notna(e) and e > t:
                delayed = True
        cols.append(
            {
                "domain": domain,
                "target_date": target,
                "estimated_date": estimated,
                "delayed": delayed,
            }
        )
    return cols


def _fmt_date(ts: object) -> str:
    if pd.isna(ts):
        return ""
    try:
        return pd.Timestamp(ts).strftime("%m/%d")
    except (ValueError, TypeError):
        return str(ts)[:10]


def build_matrix_data(
    df: pd.DataFrame,
    program: str,
    cadence: int | str,
    domains: list[str],
) -> tuple[list[dict], list[dict]]:
    """
    Returns (row_data, domain_columns).
    row_data: list of dicts with group, label, target_date, cells[{text, css}]
    """
    matrix_rows = get_matrix_rows(df)
    domain_cols = build_domain_columns(df, program, cadence, domains)
    domain_rows = {
        d: _pick_domain_row(df, program, cadence, d) for d in domains
    }

    output = []
    current_group = None
    for mrow in matrix_rows:
        if mrow.row_kind == "section":
            output.append({"kind": "section", "title": mrow.group})
            current_group = mrow.group
            continue

        cells = []
        target_dates: list[str] = []
        for d in domains:
            drow = domain_rows.get(d)
            if drow is None or not mrow.column:
                cells.append({"text": "NA", "css": "cell-na"})
                continue
            raw = drow.get(mrow.column, "")
            text, css = format_cell_value(raw)
            cells.append({"text": text, "css": css})
            if text == "X" and pd.notna(drow.get("Target_Release_Date")):
                target_dates.append(_fmt_date(drow["Target_Release_Date"]))

        show_group = mrow.group if mrow.group != current_group else ""
        current_group = mrow.group

        row_target = target_dates[0] if target_dates else ""
        output.append(
            {
                "kind": "data",
                "group": show_group,
                "full_group": mrow.group,
                "label": mrow.label,
                "label_css": row_label_class(mrow.label),
                "target_date": row_target,
                "cells": cells,
                "row_kind": mrow.row_kind,
            }
        )
    return output, domain_cols
