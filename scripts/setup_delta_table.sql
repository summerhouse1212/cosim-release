-- Optional: create the Unity Catalog Delta table used by the dashboard.
-- Run in a Databricks SQL warehouse or notebook before first app deploy.

CREATE TABLE IF NOT EXISTS main.default.cosim_release_tracking (
  Program STRING,
  Domain STRING,
  Cadence INT,
  CoSim_Version STRING,
  Target_Release_Date DATE,
  Estimated_Release_Date DATE
  -- Additional Tech Content and component columns are added on first overwrite
);

-- Seed from CSV (run once from a notebook):
-- spark.read.option("header", true).csv("path/to/release_tracking.csv").write.format("delta").mode("overwrite").saveAsTable("main.default.cosim_release_tracking")
