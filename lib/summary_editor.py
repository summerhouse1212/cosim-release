"""Apply edits from the transposed Summary table back to the master dataset."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from lib.data_loader import content_display_label, get_summary_content_columns
from lib.matrix_view import _pick_domain_row
from lib.summary_view import parse_summary_column_key

STATUS_OPTIONS = ["Yes", "No", "NA"]
RELEASE_DATE_LABEL = "Release Date"


def split_summary_for_edit(summary: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split summary into a read-only release-date row and editable content rows."""
    if summary.empty:
        return summary, summary
    dates = summary[summary["Content"] == RELEASE_DATE_LABEL]
    content = summary[summary["Content"] != RELEASE_DATE_LABEL].reset_index(drop=True)
    return dates.reset_index(drop=True), content


def build_summary_column_config(content_df: pd.DataFrame) -> dict:
    config = {
        "Content": st.column_config.TextColumn("Content", disabled=True, width="large"),
    }
    chamber_cols = [c for c in content_df.columns if c != "Content"]
    for col in chamber_cols:
        config[col] = st.column_config.SelectboxColumn(
            col,
            options=STATUS_OPTIONS,
            required=False,
            width="medium",
        )
    return config


def denormalize_status(val: object) -> str:
    text = str(val).strip() if pd.notna(val) else ""
    if text in STATUS_OPTIONS:
        return text
    lower = text.lower()
    if lower in ("yes", "y", "true", "1", "x"):
        return "Yes"
    if lower in ("no", "n", "false", "0"):
        return "No"
    return "NA"


def apply_summary_edits(
    master_df: pd.DataFrame,
    edited_content: pd.DataFrame,
    edited_dates: pd.DataFrame,
    program: str,
    cadences: list[int],
    chambers: list[str],
    content_type: str,
) -> pd.DataFrame:
    """Map transposed summary edits onto the underlying release-plan rows."""
    content_cols = get_summary_content_columns(master_df, content_type)
    label_to_col: dict[str, str] = {}
    for col in content_cols:
        label = content_display_label(col, content_type)
        label_to_col[label] = col

    default_cadence = cadences[0]
    data_columns = [c for c in edited_content.columns if c != "Content"]
    updated_by_key: dict[tuple[str, int], dict] = {}

    for col_key in data_columns:
        chamber, cadence = parse_summary_column_key(col_key, default_cadence)
        source = _pick_domain_row(master_df, program, cadence, chamber)
        if source is None:
            continue
        row_dict = source.to_dict()
        updated_by_key[(chamber, cadence)] = row_dict

        if not edited_dates.empty:
            date_row = edited_dates.iloc[0]
            new_date = date_row.get(col_key)
            if pd.notna(new_date) and str(new_date).strip() not in ("", "—"):
                row_dict["Target_Release_Date"] = pd.to_datetime(new_date, errors="coerce")

        for _, summary_row in edited_content.iterrows():
            label = summary_row["Content"]
            source_col = label_to_col.get(label)
            if not source_col:
                continue
            new_val = summary_row.get(col_key)
            if pd.isna(new_val) or str(new_val).strip() in ("", "—"):
                continue
            row_dict[source_col] = denormalize_status(new_val)

    if not updated_by_key:
        return master_df
    return pd.DataFrame(list(updated_by_key.values()))
