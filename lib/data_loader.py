"""Load CoSim release tracking data from CSV, Excel, or Databricks SQL."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_CSV = DATA_DIR / "release_tracking.csv"
DEFAULT_EXCEL = DATA_DIR / "Databricks_Input_SDV_Virtual_Asset_and_CoSim_Release_Tracking_PMO_v2.xlsx"
TOOLS_EXCEL = Path(r"W:\Tools\Databricks_Input_SDV_Virtual_Asset_and_CoSim_Release_Tracking_PMO_v2.xlsx")

# Columns that represent tech content readiness (Yes/No)
TECH_CONTENT_PREFIX = "Tech Content-"
ECU_CONTENT_PREFIX = "ECU Content"

CONTENT_TYPE_TECH = "Tech Content"
CONTENT_TYPE_ECU = "ECU Content"
CONTENT_TYPE_BOTH = "Both"

# Columns that represent virtual asset / component delivery status
COMPONENT_PREFIXES = ("L1 vECU", "L3 vECU", "Pre Release", "Final Release", "Demo")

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


def _clean_column_name(name: object) -> str:
    """Collapse newlines/extra whitespace and trim, e.g. 'EBCM\\n(Bosch)-L1 vECU'."""
    text = str(name).replace("\n", " ").replace("\r", " ")
    return " ".join(text.split()).strip()


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize column names from Excel export variants."""
    df = df.rename(columns={c: _clean_column_name(c) for c in df.columns})
    rename_map = {
        "Test Chamber": "Domain",
        "test_chamber": "Domain",
        "CoSim Version": "CoSim_Version",
        "Target Release Date": "Target_Release_Date",
        "Estimated Release Date": "Estimated_Release_Date",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
    return df


def _parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    for col in ("Target_Release_Date", "Estimated_Release_Date"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    if "Cadence" in df.columns:
        df["Cadence"] = pd.to_numeric(df["Cadence"], errors="coerce").astype("Int64")
    return df


def load_from_csv(path: Path | str | None = None) -> pd.DataFrame:
    path = Path(path or DEFAULT_CSV)
    df = pd.read_csv(path)
    return _parse_dates(_normalize_columns(df))


def load_from_excel(path: Path | str, sheet_name: str | int = 0) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl")
    return _parse_dates(_normalize_columns(df))


def load_from_databricks_sql(
    warehouse_id: str | None = None,
    table: str | None = None,
) -> pd.DataFrame:
    """Query Unity Catalog table when running as a Databricks App."""
    warehouse_id = warehouse_id or os.environ.get("DATABRICKS_WAREHOUSE_ID")
    table = table or os.environ.get(
        "COSIM_TABLE",
        "design_development_prod.gold_cosim.release_tracking",
    )
    if not warehouse_id:
        raise ValueError(
            "Set DATABRICKS_WAREHOUSE_ID env var or pass warehouse_id to query Databricks."
        )

    from databricks import sql

    with sql.connect(
        server_hostname=os.environ["DATABRICKS_HOST"].replace("https://", ""),
        http_path=f"/sql/1.0/warehouses/{warehouse_id}",
        access_token=os.environ.get("DATABRICKS_TOKEN"),
    ) as conn:
        return pd.read_sql(f"SELECT * FROM {table}", conn)


def load_data(source: str = "auto") -> pd.DataFrame:
    """
    Load release tracking data.

    source:
      - "auto": Delta if available, else Excel, else CSV, else Databricks SQL table
      - "delta", "csv", "excel", "databricks"
    """
    excel_path = os.environ.get("COSIM_EXCEL_PATH")
    use_databricks = os.environ.get("DATABRICKS_WAREHOUSE_ID")

    if source == "auto":
        for candidate in (
            excel_path,
            str(TOOLS_EXCEL) if TOOLS_EXCEL.exists() else None,
            str(DEFAULT_EXCEL) if DEFAULT_EXCEL.exists() else None,
        ):
            if candidate and Path(candidate).exists():
                return load_from_excel(candidate)
        try:
            from lib.delta_store import delta_available, load_from_delta

            if delta_available():
                return load_from_delta()
        except Exception:
            pass
        if DEFAULT_CSV.exists():
            source = "csv"
        elif use_databricks:
            source = "databricks"
        else:
            source = "csv"

    if source == "delta":
        from lib.delta_store import load_from_delta

        return load_from_delta()
    if source == "excel":
        path = (
            excel_path
            or (str(TOOLS_EXCEL) if TOOLS_EXCEL.exists() else None)
            or str(DEFAULT_EXCEL)
        )
        return load_from_excel(path)
    if source == "databricks":
        return load_from_databricks_sql()
    return load_from_csv()


def get_tech_content_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith(TECH_CONTENT_PREFIX)]


def get_ecu_content_columns(df: pd.DataFrame) -> list[str]:
    """Return ECU content columns (W–AW in the PMO Excel), supplier/milestone ordered."""
    raw = [c for c in df.columns if c.startswith(ECU_CONTENT_PREFIX)]
    return _order_supplier_milestone_columns(raw)


def get_component_columns(df: pd.DataFrame) -> list[str]:
    ecu_cols = get_ecu_content_columns(df)
    if ecu_cols:
        return ecu_cols
    return [
        c
        for c in df.columns
        if any(p in c for p in COMPONENT_PREFIXES) and not c.startswith(TECH_CONTENT_PREFIX)
    ]


def _strip_ecu_content_name(col: str) -> str:
    name = col
    if name.startswith(ECU_CONTENT_PREFIX):
        name = name[len(ECU_CONTENT_PREFIX) :].strip()
    if name.startswith("-"):
        name = name[1:].strip()
    return name


def _order_supplier_milestone_columns(cols: list[str]) -> list[str]:
    grouped: dict[str, list[tuple[str, str]]] = {}
    for col in cols:
        name = _strip_ecu_content_name(col)
        supplier, milestone = name.rsplit("-", 1) if "-" in name else (name, name)
        grouped.setdefault(supplier.strip(), []).append((milestone.strip(), col))

    ordered: list[str] = []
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
        ordered.extend(col for _, col in milestones)
        seen.add(supplier)

    for supplier, milestones in grouped.items():
        if supplier in seen:
            continue
        ordered.extend(col for _, col in sorted(milestones, key=lambda m: m[0]))
    return ordered


def get_summary_content_columns(df: pd.DataFrame, content_type: str) -> list[str]:
    if content_type == CONTENT_TYPE_ECU:
        return get_ecu_content_columns(df)
    if content_type == CONTENT_TYPE_BOTH:
        return get_tech_content_columns(df) + get_ecu_content_columns(df)
    return get_tech_content_columns(df)


def content_display_label(col: str, content_type: str) -> str:
    if content_type == CONTENT_TYPE_BOTH:
        if col.startswith(TECH_CONTENT_PREFIX):
            return content_display_label(col, CONTENT_TYPE_TECH)
        if col.startswith(ECU_CONTENT_PREFIX):
            return content_display_label(col, CONTENT_TYPE_ECU)
    if content_type == CONTENT_TYPE_TECH or col.startswith(TECH_CONTENT_PREFIX):
        return col.replace(TECH_CONTENT_PREFIX, "").strip()
    label = col.replace(ECU_CONTENT_PREFIX, "").strip()
    if label.startswith("-"):
        label = label[1:].strip()
    if "-" in label:
        supplier, milestone = label.rsplit("-", 1)
        return f"{supplier.strip()} — {milestone.strip()}"
    return label


def compute_delay_days(row: pd.Series) -> int | None:
    target = row.get("Target_Release_Date")
    estimated = row.get("Estimated_Release_Date")
    if pd.isna(target) or pd.isna(estimated):
        return None
    return (estimated - target).days


def content_gaps(
    row: pd.Series,
    content_cols: list[str],
    content_type: str = CONTENT_TYPE_TECH,
) -> list[str]:
    gaps = []
    for col in content_cols:
        val = str(row.get(col, "")).strip().lower()
        if val in ("no", "n", "false", "0"):
            gaps.append(content_display_label(col, content_type))
    return gaps


def risk_level(
    row: pd.Series,
    content_cols: list[str],
    content_type: str = CONTENT_TYPE_TECH,
) -> str:
    delay = compute_delay_days(row)
    gaps = content_gaps(row, content_cols, content_type)
    if delay is not None and delay > 7:
        return "High"
    if delay is not None and delay > 0:
        return "Medium"
    if len(gaps) >= 3:
        return "Medium"
    if gaps:
        return "Low"
    return "On Track"
