"""Load and save the release plan to a Delta table."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from lib.data_loader import _normalize_columns, _parse_dates

KEY_COLUMNS = ["Program", "Domain", "Cadence", "CoSim_Version"]

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOCAL_DELTA_PATH = DATA_DIR / "delta" / "cosim_release_tracking"


def get_delta_table() -> str:
    return os.environ.get(
        "COSIM_DELTA_TABLE",
        "main.default.cosim_release_tracking",
    )


def is_databricks_runtime() -> bool:
    return bool(os.environ.get("DATABRICKS_RUNTIME_VERSION"))


def delta_available() -> bool:
    if LOCAL_DELTA_PATH.exists():
        return True
    if is_databricks_runtime() and os.environ.get("COSIM_DELTA_TABLE"):
        return True
    if os.environ.get("USE_DELTA", "").lower() in {"1", "true", "yes"}:
        return True
    return False


def _spark_session():
    try:
        from pyspark.sql import SparkSession

        spark = SparkSession.getActiveSession()
        if spark is None and is_databricks_runtime():
            spark = SparkSession.builder.getOrCreate()
        return spark
    except Exception:
        return None


def _sql_connection():
    warehouse_id = os.environ.get("DATABRICKS_WAREHOUSE_ID")
    host = os.environ.get("DATABRICKS_HOST", "")
    if not warehouse_id or not host:
        return None

    from databricks import sql

    return sql.connect(
        server_hostname=host.replace("https://", "").replace("http://", ""),
        http_path=f"/sql/1.0/warehouses/{warehouse_id}",
        access_token=os.environ.get("DATABRICKS_TOKEN"),
    )


def load_from_delta(table: str | None = None) -> pd.DataFrame:
    """Read the release plan Delta table."""
    table = table or get_delta_table()

    spark = _spark_session()
    if spark is not None:
        try:
            df = spark.table(table).toPandas()
            return _parse_dates(_normalize_columns(df))
        except Exception:
            if not LOCAL_DELTA_PATH.exists():
                raise

    if LOCAL_DELTA_PATH.exists():
        from deltalake import DeltaTable

        df = DeltaTable(str(LOCAL_DELTA_PATH)).to_pandas()
        return _parse_dates(_normalize_columns(df))

    conn = _sql_connection()
    if conn is not None:
        with conn as connection:
            df = pd.read_sql(f"SELECT * FROM {table}", connection)
        return _parse_dates(_normalize_columns(df))

    raise FileNotFoundError(
        f"Delta table '{table}' not found. Save once locally or configure Databricks access."
    )


def save_to_delta(df: pd.DataFrame, table: str | None = None) -> str:
    """Overwrite the Delta table with the full release plan."""
    table = table or get_delta_table()
    payload = _parse_dates(_normalize_columns(df.copy()))

    spark = _spark_session()
    if spark is not None:
        (
            spark.createDataFrame(payload)
            .write.format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .saveAsTable(table)
        )
        return f"Spark Delta table: {table}"

    LOCAL_DELTA_PATH.parent.mkdir(parents=True, exist_ok=True)
    from deltalake import write_deltalake

    write_deltalake(str(LOCAL_DELTA_PATH), payload, mode="overwrite")
    return f"Local Delta path: {LOCAL_DELTA_PATH}"


def merge_edits(master: pd.DataFrame, edited: pd.DataFrame) -> pd.DataFrame:
    """Replace rows in master that match edited keys."""
    if edited.empty:
        return master

    master = master.copy()
    edited = edited.copy()

    missing = [c for c in KEY_COLUMNS if c not in edited.columns]
    if missing:
        raise ValueError(f"Edited data missing key columns: {missing}")

    master_keys = master[KEY_COLUMNS].astype(str).agg("|".join, axis=1)
    edited_keys = edited[KEY_COLUMNS].astype(str).agg("|".join, axis=1)

    unchanged = master.loc[~master_keys.isin(edited_keys)].copy()
    return pd.concat([unchanged, edited], ignore_index=True)


def filter_release_plan(
    df: pd.DataFrame,
    program: str | None = None,
    cadence: str | int | list[int] | None = None,
    domain: str | None = None,
) -> pd.DataFrame:
    """Filter the release plan by program, cadence(s), and domain."""
    result = df.copy()
    if program:
        result = result[result["Program"] == program]
    if cadence is not None:
        if isinstance(cadence, (list, tuple, set)):
            cadence_vals = [int(c) for c in cadence]
            result = result[result["Cadence"].isin(cadence_vals)]
        else:
            result = result[result["Cadence"].astype(str) == str(cadence)]
    if domain and domain not in ("All Domains", "All Chambers"):
        result = result[result["Domain"] == domain]
    return result.reset_index(drop=True)
