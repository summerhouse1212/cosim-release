"""Editable summary grid with Yes/No/NA conditional formatting."""

from __future__ import annotations

import pandas as pd
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode, JsCode

STATUS_OPTIONS = ["Yes", "No", "NA"]

_CONTENT_CELL_STYLE = JsCode(
    """
function(params) {
    if (params.colDef.field !== 'Content') {
        return null;
    }
    var label = String(params.value || '');
    var bg = '#4a7ab8';
    if (label.indexOf(' — ') >= 0) {
        bg = '#2e5a7a';
    }
    return {
        backgroundColor: bg,
        color: '#ffffff',
        fontWeight: '600',
        textAlign: 'left',
        border: '1px solid #9eb0c4',
        paddingLeft: '10px',
    };
}
"""
)

_STATUS_CELL_STYLE = JsCode(
    """
function(params) {
    if (params.colDef.field === 'Content') {
        return null;
    }
    var v = String(params.value || '').trim();
    if (v === 'Yes') {
        return {
            backgroundColor: '#c8e6d0',
            color: '#2d6a4f',
            fontWeight: '500',
            textAlign: 'center',
            border: '1px solid #a3d4b1',
        };
    }
    if (v === 'No') {
        return {
            backgroundColor: '#f8d7da',
            color: '#a94442',
            fontWeight: '500',
            textAlign: 'center',
            border: '1px solid #f1b0b7',
        };
    }
    if (v === 'NA') {
        return {
            backgroundColor: '#e2e5e8',
            color: '#6c757d',
            fontWeight: '500',
            textAlign: 'center',
            border: '1px solid #cfd4d9',
        };
    }
    return {textAlign: 'center'};
}
"""
)


def build_summary_grid_options(content_df: pd.DataFrame) -> dict:
    chamber_cols = [c for c in content_df.columns if c != "Content"]

    gb = GridOptionsBuilder.from_dataframe(content_df)
    gb.configure_default_column(
        editable=False,
        resizable=True,
        sortable=False,
        filterable=False,
        suppressMenu=True,
    )
    gb.configure_column(
        "Content",
        editable=False,
        pinned="left",
        width=280,
        cellStyle=_CONTENT_CELL_STYLE,
    )
    for col in chamber_cols:
        gb.configure_column(
            col,
            editable=True,
            cellEditor="agSelectCellEditor",
            cellEditorParams={"values": STATUS_OPTIONS},
            cellStyle=_STATUS_CELL_STYLE,
            width=160,
        )

    gb.configure_grid_options(
        domLayout="normal",
        headerHeight=40,
        rowHeight=36,
        suppressMovableColumns=True,
        singleClickEdit=True,
    )
    return gb.build()


def render_summary_aggrid(
    content_df: pd.DataFrame,
    *,
    editor_key: str,
    height: int,
) -> pd.DataFrame:
    response = AgGrid(
        content_df,
        gridOptions=build_summary_grid_options(content_df),
        update_mode=GridUpdateMode.VALUE_CHANGED,
        allow_unsafe_jscode=True,
        fit_columns_on_grid_load=True,
        use_container_width=True,
        height=height,
        theme="streamlit",
        key=editor_key,
        reload_data=False,
    )
    data = response.get("data")
    if isinstance(data, pd.DataFrame):
        return data
    return content_df
