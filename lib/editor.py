"""Streamlit data editor helpers."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from lib.data_loader import get_component_columns, get_ecu_content_columns, get_tech_content_columns

KEY_COLUMNS = ["Program", "Domain", "Cadence", "CoSim_Version"]
DATE_COLUMNS = ["Target_Release_Date", "Estimated_Release_Date"]
STATUS_OPTIONS = ["Yes", "No", "NA", ""]


def prepare_editor_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Format dates and status values for editing."""
    editable = df.copy()
    for col in DATE_COLUMNS:
        if col in editable.columns:
            editable[col] = pd.to_datetime(editable[col], errors="coerce").dt.date
    return editable


def build_column_config(df: pd.DataFrame) -> dict:
    """Configure st.data_editor columns."""
    tech_cols = set(get_tech_content_columns(df))
    component_cols = set(get_component_columns(df))
    ecu_cols = set(get_ecu_content_columns(df))
    status_cols = tech_cols | component_cols | ecu_cols

    config = {}
    for col in df.columns:
        if col in KEY_COLUMNS:
            config[col] = st.column_config.TextColumn(col, disabled=True)
        elif col in DATE_COLUMNS:
            config[col] = st.column_config.DateColumn(col, format="MM/DD/YYYY")
        elif col in status_cols:
            short = col.replace("Tech Content-", "")
            config[col] = st.column_config.SelectboxColumn(
                short if len(short) < 40 else col,
                options=STATUS_OPTIONS,
                required=False,
            )
        else:
            config[col] = st.column_config.TextColumn(col)

    return config


def restore_typed_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Convert editor output back to persisted types."""
    restored = df.copy()
    for col in DATE_COLUMNS:
        if col in restored.columns:
            restored[col] = pd.to_datetime(restored[col], errors="coerce")
    if "Cadence" in restored.columns:
        restored["Cadence"] = pd.to_numeric(restored["Cadence"], errors="coerce").astype("Int64")
    return restored
