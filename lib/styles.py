"""CSS for CoSim release plan matrix."""

MATRIX_CSS = """
<style>
  .block-container { padding-top: 1rem; max-width: 100%; }
  [data-testid="stSidebar"] {
    background: #f0f4f8;
    border-right: 1px solid #d0dae4;
  }
  [data-testid="stSidebar"] .stButton {
    margin-bottom: 0.35rem;
  }
  [data-testid="stSidebar"] .stButton button {
    font-weight: 600;
    border-radius: 6px;
  }
  [data-testid="stSidebar"] .stButton button {
    background-color: #ffffff !important;
    border: 1px solid #c5d0dc !important;
    color: #1a3a5c !important;
  }
  [data-testid="stSidebar"] .stButton button p,
  [data-testid="stSidebar"] .stButton button span,
  [data-testid="stSidebar"] .stButton button div {
    color: #1a3a5c !important;
  }
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button {
    background-color: #ffffff !important;
    border: 1px solid #c5d0dc !important;
    color: #1a3a5c !important;
  }
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button p,
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button span,
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button div {
    color: #1a3a5c !important;
  }
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button[data-testid="stBaseButton-primary"],
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button[data-testid="stBaseButton-primary"] p,
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button[data-testid="stBaseButton-primary"] span,
  [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button[data-testid="stBaseButton-primary"] div {
    background-color: #1a3a5c !important;
    border-color: #1a3a5c !important;
    color: #ffffff !important;
  }
  .sidebar-brand {
    font-size: 1.1rem;
    font-weight: 700;
    color: #1a3a5c;
    margin-bottom: 1rem;
    padding-bottom: 0.75rem;
    border-bottom: 2px solid #d0dae4;
  }
  .cosim-header {
    background: linear-gradient(90deg, #1a3a5c 0%, #2c5282 100%);
    color: white;
    padding: 1rem 1.25rem;
    border-radius: 8px 8px 0 0;
    margin-bottom: 0;
  }
  .cosim-header h1 {
    margin: 0;
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: 0.02em;
  }
  .cosim-header p {
    margin: 0.25rem 0 0 0;
    opacity: 0.9;
    font-size: 0.9rem;
  }
  .filter-bar {
    background: #f0f4f8;
    border: 1px solid #d0dae4;
    border-top: none;
    padding: 0.75rem 1rem 0.5rem 1rem;
    border-radius: 0 0 8px 8px;
    margin-bottom: 1rem;
  }
  .filter-title {
    font-size: 0.8rem;
    font-weight: 700;
    color: #1a3a5c;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 0.35rem;
  }
  .matrix-wrap {
    overflow-x: auto;
    border: 1px solid #b8c5d6;
    border-radius: 6px;
    box-shadow: 0 2px 8px rgba(26,58,92,0.08);
  }
  table.cosim-matrix {
    border-collapse: collapse;
    width: 100%;
    font-size: 0.78rem;
    font-family: "Segoe UI", Calibri, Arial, sans-serif;
    min-width: 900px;
  }
  table.cosim-matrix th,
  table.cosim-matrix td {
    border: 1px solid #9eb0c4;
    padding: 4px 6px;
    text-align: center;
    vertical-align: middle;
  }
  table.cosim-matrix thead th {
    background: #1a3a5c;
    color: white;
    font-weight: 600;
    font-size: 0.72rem;
    line-height: 1.2;
    white-space: nowrap;
  }
  table.cosim-matrix thead th.chamber-banner {
    background: #0f2a44;
    font-size: 0.75rem;
    letter-spacing: 0.03em;
    text-transform: uppercase;
  }
  table.cosim-matrix thead th.chamber-header {
    background: #1a3a5c;
    font-size: 0.7rem;
    max-width: 110px;
    white-space: normal;
  }
  table.cosim-matrix thead th.date-row {
    background: #2c5282;
    font-weight: 500;
    font-size: 0.7rem;
  }
  table.cosim-matrix thead th.date-delayed {
    background: #c0392b !important;
    color: white;
  }
  table.cosim-matrix thead th.date-ok {
    background: #27ae60 !important;
    color: white;
  }
  table.cosim-matrix thead th.col-highlight {
    outline: 3px solid #f39c12;
    outline-offset: -3px;
  }
  table.cosim-matrix .sticky-left {
    position: sticky;
    left: 0;
    z-index: 2;
    background: #e8eef4;
    text-align: left;
    min-width: 140px;
    max-width: 180px;
    font-weight: 600;
    color: #1a3a5c;
  }
  table.cosim-matrix .sticky-left-2 {
    position: sticky;
    left: 140px;
    z-index: 2;
    background: #f5f8fb;
    text-align: left;
    min-width: 160px;
    max-width: 220px;
  }
  table.cosim-matrix .sticky-target {
    position: sticky;
    left: 300px;
    z-index: 2;
    background: #fafbfc;
    min-width: 72px;
    font-weight: 500;
  }
  table.cosim-matrix td.cell-yes {
    background: #b8d4e8;
    color: #1a3a5c;
    font-weight: 700;
  }
  table.cosim-matrix td.cell-na {
    background: #c8cdd3;
    color: #5a6270;
  }
  table.cosim-matrix td.cell-gap {
    background: #ffffff;
  }
  table.cosim-matrix td.cell-risk {
    background: #e74c3c;
    color: white;
    font-weight: 600;
    font-size: 0.68rem;
  }
  table.cosim-matrix td.cell-warn {
    background: #f9e79f;
    color: #7d6608;
    font-weight: 600;
  }
  table.cosim-matrix td.cell-neutral {
    background: #ffffff;
  }
  table.cosim-matrix td.col-highlight {
    outline: 2px solid #f39c12;
    outline-offset: -2px;
  }
  table.cosim-matrix tr.section-row td {
    background: #1a3a5c;
    color: white;
    font-weight: 700;
    text-align: left;
    padding: 6px 10px;
    font-size: 0.82rem;
  }
  table.cosim-matrix tr.row-l1 .sticky-left-2 {
    background: #fdeaa8;
  }
  table.cosim-matrix tr.row-l3 .sticky-left-2 {
    background: #d6eaf8;
  }
  table.cosim-matrix tr.row-demo .sticky-left-2 {
    background: #ebf5fb;
  }
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: 1rem;
    margin-top: 0.75rem;
    font-size: 0.78rem;
    color: #444;
  }
  .legend span {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
  }
  .legend i {
    display: inline-block;
    width: 14px;
    height: 14px;
    border: 1px solid #999;
    border-radius: 2px;
  }
  .issues-panel {
    margin-top: 1rem;
    padding: 0.75rem 1rem;
    background: #fff5f5;
    border: 1px solid #f5b7b1;
    border-radius: 6px;
    font-size: 0.82rem;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) {
    background-color: #1a3a5c !important;
    border-color: #4a6fa5 !important;
    padding: 1.25rem 1.5rem !important;
    border-radius: 8px !important;
    color: #ffffff !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) p,
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) label,
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) strong,
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) [data-testid="stMarkdownContainer"] {
    color: #ffffff !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) [data-testid="stCaptionContainer"] {
    color: #d6e4f0 !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) [data-testid="stMetricLabel"] {
    color: #b8d4e8 !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) [data-testid="stMetricValue"] {
    color: #ffffff !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) .legend {
    color: #ffffff !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.save-panel-marker) {
    background-color: #1a3a5c !important;
    border-color: #4a6fa5 !important;
    padding: 1rem 1.25rem !important;
    border-radius: 8px !important;
    color: #ffffff !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.save-panel-marker) p,
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.save-panel-marker) strong,
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.save-panel-marker) [data-testid="stMarkdownContainer"],
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.save-panel-marker) [data-testid="stCaptionContainer"] {
    color: #ffffff !important;
  }
  div[class*="st-key-summary_save_"] button {
    background-color: #1a3a5c !important;
    border: 2px solid #ffffff !important;
    color: #ffffff !important;
  }
  div[class*="st-key-summary_save_"] button p,
  div[class*="st-key-summary_save_"] button span,
  div[class*="st-key-summary_save_"] button div {
    color: #ffffff !important;
  }
  div[class*="st-key-summary_reload_"] button {
    background-color: #2c5282 !important;
    border: 1px solid #b8d4e8 !important;
    color: #ffffff !important;
  }
  div[class*="st-key-summary_reload_"] button p,
  div[class*="st-key-summary_reload_"] button span,
  div[class*="st-key-summary_reload_"] button div {
    color: #ffffff !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) .ag-header {
    background-color: #1a3a5c !important;
    border-color: #9eb0c4 !important;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) .ag-header-cell-text {
    color: #ffffff !important;
    font-weight: 600;
  }
  div[data-testid="stVerticalBlockBorderWrapper"]:has(.summary-marker) .ag-root-wrapper {
    border: 1px solid #9eb0c4;
    border-radius: 6px;
    overflow: hidden;
  }
</style>
"""
