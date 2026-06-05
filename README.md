# CoSim Release Dashboard (Databricks App)

Streamlit dashboard for CoSim release **timing**, **tech content readiness**, and **domain issues**.  
Filter by **Program**, **Cadence**, and **Domain (Test Chamber)**.

## Project layout

```
cosim-dashboard/
├── app.py              # Streamlit entry point
├── app.yaml            # Databricks Apps runtime config
├── requirements.txt
├── databricks.yml      # Optional: Asset Bundle deploy
├── data/
│   └── release_tracking.csv   # Sample data (replace with your Excel export)
├── lib/
│   └── data_loader.py  # CSV / Excel / Unity Catalog loading
└── scripts/
    └── excel_to_csv.py # Convert your PMO Excel to CSV
```

---

## Part 1 — Local development in VS Code

### 1. Prerequisites

| Tool | Purpose |
|------|---------|
| Python 3.10+ | Run Streamlit locally |
| VS Code + Python extension | Edit and debug |
| Databricks CLI v0.200+ | Sync and deploy to workspace |

Install the Databricks CLI:

```powershell
pip install databricks-cli
# or
winget install Databricks.DatabricksCLI
```

Authenticate to your GM workspace:

```powershell
databricks auth login --host https://YOUR-WORKSPACE.cloud.databricks.com
```

> **Note:** Your workspace must have **Databricks Apps** enabled (Compute → Apps in the left nav). This is separate from Power BI / SQL warehouse connections.

### 2. Create a virtual environment

```powershell
cd W:\Tools\VibeCode\Gantt2\cosim-dashboard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Add your Excel data

Copy your Excel file into `data/` (or anywhere on disk), then convert:

```powershell
python scripts/excel_to_csv.py "data\Databricks_Input_SDV_Virtual_Asset_and_CoSim_Release_Tracking_PMO_v2.xlsx"
```

Or set an environment variable to read Excel directly:

```powershell
$env:COSIM_EXCEL_PATH = "W:\path\to\your\workbook.xlsx"
```

**Expected columns** (from your PMO v2 sheet):

- `Program`, `Test Chamber` (shown as Domain), `Cadence`, `CoSim Version`
- `Target Release Date`, `Estimated Release Date`
- `Tech Content-*` columns (Yes/No)
- Component columns (L1 vECU, L3 vECU Pre-Release, etc.)

### 4. Run locally

```powershell
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

Optional — run with Databricks-compatible environment (closer to production):

```powershell
databricks apps run-local --prepare-environment
```

This uses `app.yaml` and serves on **http://localhost:8000**.

### 5. Develop in VS Code

1. Open the `cosim-dashboard` folder in VS Code.
2. Select the `.venv` Python interpreter (`Ctrl+Shift+P` → *Python: Select Interpreter*).
3. Run/debug: create `.vscode/launch.json` with:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Streamlit: app.py",
      "type": "debugpy",
      "request": "launch",
      "module": "streamlit",
      "args": ["run", "app.py"],
      "console": "integratedTerminal"
    }
  ]
}
```

---

## Part 2 — Deploy to Databricks Apps

### Option A — UI workflow (recommended for first deploy)

1. **Create the app in Databricks**
   - Log in to your GM Databricks workspace.
   - App switcher → **Databricks Apps** → **+ Create app**.
   - Choose **Custom** (or **Streamlit** template if available).
   - Name it e.g. `cosim-release-dashboard`.

2. **Export & sync from workspace to local** (if you started from a template)
   - On the app page, copy the **Edit in your IDE** commands:
   ```powershell
   databricks workspace export-dir /Workspace/Users/you@gm.com/databricks_apps/.../cosim-dashboard-app .
   databricks sync --watch . /Workspace/Users/you@gm.com/databricks_apps/.../cosim-dashboard-app
   ```
   - Replace the exported files with this project's `app.py`, `app.yaml`, `requirements.txt`, `data/`, and `lib/`.

3. **Sync your local project to the workspace**
   ```powershell
   cd W:\Tools\VibeCode\Gantt2\cosim-dashboard
   databricks sync --watch . /Workspace/Users/YOU@gm.com/databricks_apps/cosim-release-dashboard/cosim-dashboard-app
   ```

4. **Deploy to compute**
   - On the app **Overview** page, copy **Deploy to Databricks Apps** command, e.g.:
   ```powershell
   databricks apps deploy cosim-release-dashboard --source-code-path /Workspace/Users/you@gm.com/databricks_apps/.../cosim-dashboard-app
   ```

5. **Open the app URL** shown on the Overview page. Share with domain stakeholders.

### Option B — Asset Bundle (CI/CD friendly)

1. Edit `databricks.yml` — set your workspace host URL.
2. Deploy the bundle (creates the app resource):
   ```powershell
   databricks bundle validate
   databricks bundle deploy -t dev
   ```
3. Deploy app code to compute:
   ```powershell
   databricks apps deploy cosim-release-dashboard --source-code-path .
   ```

---

## Part 3 — Connect to live Databricks data (production)

For production, load from Unity Catalog instead of CSV:

1. Create a gold table from your Excel/PMO pipeline, e.g.:
   ```sql
   CREATE TABLE design_development_prod.gold_cosim.release_tracking AS
   SELECT * FROM ...
   ```

2. In the Databricks app UI → **Environment** → add variables:

   | Variable | Example |
   |----------|---------|
   | `DATABRICKS_WAREHOUSE_ID` | `abc123def456` |
   | `COSIM_TABLE` | `catalog.schema.release_tracking` |

3. The app uses the built-in Databricks identity — no personal token needed when running as an App.

Alternatively, keep using CSV/Excel synced to the workspace `data/` folder for simpler updates.

---

## Dashboard features

| Tab | What it shows |
|-----|---------------|
| **Release Timing** | Target vs estimated dates, Gantt-style timeline, slip days |
| **Tech Content** | Heatmap of Yes/No tech content items per domain/cadence |
| **Virtual Assets** | L1/L3 vECU and component delivery status |
| **Issues & Risks** | Schedule slips, missing content, color-coded risk |
| **Raw Data** | Full filtered dataset |

**Sidebar filters:** Program, Cadence, Domain (Test Chamber)

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| App won't start | Check **Logs** on the app Overview page; verify `app.yaml` command |
| Missing packages | Ensure all deps are in `requirements.txt` |
| Empty dashboard | Confirm CSV/Excel path; check column names match expected schema |
| SQL connection fails | Verify `DATABRICKS_WAREHOUSE_ID` and table permissions |
| Local port conflict | Streamlit default is 8501; Databricks run-local uses 8000 |

---

## Next steps

1. Replace `data/release_tracking.csv` with your real Excel export.
2. Deploy to GM Databricks and grant **CAN USE** to domain teams.
3. Optionally wire to Unity Catalog for automated refresh from your PMO pipeline.
