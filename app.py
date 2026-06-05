"""CoSim Release Plan Dashboard — summary, timeline, and issues views."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.data_loader import (
    CONTENT_TYPE_BOTH,
    CONTENT_TYPE_ECU,
    CONTENT_TYPE_TECH,
    compute_delay_days,
    load_data,
)
from lib.delta_store import (
    LOCAL_DELTA_PATH,
    filter_release_plan,
    get_delta_table,
    merge_edits,
    save_to_delta,
)
from lib.access import can_edit, render_editor_access_gate
from lib.editor import (
    build_column_config,
    prepare_editor_dataframe,
    restore_typed_dataframe,
)
from lib.summary_aggrid import render_summary_aggrid
from lib.summary_editor import (
    apply_summary_edits,
    split_summary_for_edit,
)
from lib.issues_view import build_issues_table, style_issues_table
from lib.matrix_view import build_domain_columns
from lib.summary_view import (
    build_chamber_summary,
    render_summary_legend_html,
    style_summary_table,
)
from lib.timeline_view import build_timeline_figure, render_timeline_legend_html
from lib.styles import MATRIX_CSS

st.set_page_config(
    page_title="CoSim Release Plan",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

ALL_CHAMBERS = "All Chambers"
MASTER_KEY = "master_df"
PAGES = ("Summary", "Timeline", "Issue")
CONTENT_TYPES = (CONTENT_TYPE_TECH, CONTENT_TYPE_ECU, CONTENT_TYPE_BOTH)


def init_master_data() -> pd.DataFrame:
    if MASTER_KEY not in st.session_state:
        st.session_state[MASTER_KEY] = load_data()
    return st.session_state[MASTER_KEY]


def domains_for_selection(df: pd.DataFrame, program: str, cadences: list[int]) -> list[str]:
    subset = df[(df["Program"] == program) & (df["Cadence"].isin(cadences))]
    return sorted(subset["Domain"].dropna().unique().tolist())


def cadences_for_program(df: pd.DataFrame, program: str) -> list:
    return sorted(
        df.loc[df["Program"] == program, "Cadence"].dropna().unique(),
        key=lambda x: int(x),
    )


def chambers_for_view(chamber: str, available_chambers: list[str]) -> list[str]:
    if chamber == ALL_CHAMBERS:
        return available_chambers
    return [chamber] if chamber in available_chambers else []


def cadence_label(cadences: list[int]) -> str:
    return ", ".join(str(int(c)) for c in cadences)


def render_sidebar() -> str:
    st.sidebar.markdown('<div class="sidebar-brand">CoSim Dashboard</div>', unsafe_allow_html=True)
    if st.session_state.get("nav_page") not in PAGES:
        st.session_state["nav_page"] = PAGES[0]

    current = st.session_state["nav_page"]
    for page_name in PAGES:
        clicked = st.sidebar.button(
            page_name,
            key=f"nav_btn_{page_name}",
            use_container_width=True,
            type="primary" if page_name == current else "secondary",
        )
        if clicked:
            st.session_state["nav_page"] = page_name
            st.rerun()
    page = st.session_state["nav_page"]
    with st.sidebar.expander("Advanced editor", expanded=False):
        st.caption("Full row editor for all fields including estimated dates.")
        st.session_state["_show_editor"] = st.toggle(
            "Show advanced editor on Summary",
            value=st.session_state.get("_show_editor", False),
        )
    return page


def render_top_filters(df: pd.DataFrame) -> tuple[str, list[int], str, str, list[str]]:
    programs = sorted(df["Program"].dropna().unique())
    default_program = "MY29 BT1YL EV SDV" if "MY29 BT1YL EV SDV" in programs else programs[0]
    program_cadences = cadences_for_program(df, default_program)
    default_cadence = 200 if 200 in program_cadences else program_cadences[0]

    st.markdown('<div class="filter-bar">', unsafe_allow_html=True)
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        sel_program = st.selectbox(
            "Program",
            options=programs,
            index=programs.index(default_program),
            key="program",
        )
    program_cadences = cadences_for_program(df, sel_program)
    filter_key = (sel_program,)
    default_cadence_selection = [
        int(default_cadence if default_cadence in program_cadences else program_cadences[0])
    ]
    if st.session_state.get("_filter_program") != filter_key:
        st.session_state.pop("cadences", None)
        st.session_state.pop("chamber", None)
        st.session_state["_filter_program"] = filter_key

    stored_cadences = st.session_state.get("cadences", default_cadence_selection)
    if isinstance(stored_cadences, int):
        stored_cadences = [stored_cadences]
    default_selection = [c for c in stored_cadences if c in program_cadences]
    if not default_selection:
        default_selection = [int(program_cadences[0])]

    with f2:
        sel_cadences = st.multiselect(
            "Cadence",
            options=program_cadences,
            default=default_selection,
            format_func=lambda x: str(int(x)),
            key="cadences",
            help="Select one or more cadences to compare side by side in Summary.",
        )
    if not sel_cadences:
        sel_cadences = default_selection

    sel_cadences = sorted(int(c) for c in sel_cadences)
    available_chambers = domains_for_selection(df, sel_program, sel_cadences)
    cadence_key = (sel_program, tuple(sel_cadences))
    if st.session_state.get("_filter_cadence") != cadence_key:
        st.session_state.pop("chamber", None)
        st.session_state["_filter_cadence"] = cadence_key

    chamber_options = [ALL_CHAMBERS] + available_chambers
    chamber_index = 0
    if st.session_state.get("chamber") in chamber_options:
        chamber_index = chamber_options.index(st.session_state["chamber"])
    with f3:
        sel_chamber = st.selectbox(
            "Chamber",
            options=chamber_options,
            index=chamber_index,
            key="chamber",
        )
    with f4:
        sel_content_type = st.selectbox(
            "Content Type",
            options=CONTENT_TYPES,
            index=CONTENT_TYPES.index(
                st.session_state.get("content_type", CONTENT_TYPE_TECH)
            )
            if st.session_state.get("content_type") in CONTENT_TYPES
            else 0,
            key="content_type",
        )
    st.markdown("</div>", unsafe_allow_html=True)
    return sel_program, sel_cadences, sel_chamber, sel_content_type, available_chambers


def render_page_title(program: str, cadences: list[int], page: str) -> None:
    st.markdown(
        f"""
        <div style="margin: 0.5rem 0 0.75rem 0; font-size:1.1rem; font-weight:700; color:#1a3a5c;">
          {page} — CoSim {cadence_label(cadences)} — {program}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_summary_page(
    df: pd.DataFrame,
    program: str,
    cadences: list[int],
    chamber: str,
    content_type: str,
    available_chambers: list[str],
) -> None:
    display_chambers = chambers_for_view(chamber, available_chambers)
    multi_cadence = len(cadences) > 1
    cadences_key = "_".join(str(c) for c in cadences)

    with st.container(border=True):
        st.markdown('<span class="summary-marker"></span>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div style="margin: 0 0 0.75rem 0; font-size:1.1rem; font-weight:700; color:#ffffff;">
              Summary — CoSim {cadence_label(cadences)} — {program}
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not display_chambers:
            st.warning("No chambers to display for this filter.")
            return

        delayed_total = 0
        release_dates: list[str] = []
        for cadence in cadences:
            domain_meta = build_domain_columns(df, program, cadence, display_chambers)
            delayed_total += len([d for d in domain_meta if d["delayed"]])
            for meta in domain_meta:
                if meta["target_date"]:
                    release_dates.append(f"{cadence}: {meta['target_date']}")

        column_count = len(display_chambers) * len(cadences)
        c1, c2, c3 = st.columns(3)
        c1.metric("Chambers", len(display_chambers))
        c2.metric("Cadences", len(cadences))
        c3.metric("Schedule Slips", delayed_total)

        summary_df = build_chamber_summary(
            df, program, cadences, display_chambers, content_type=content_type
        )
        if summary_df.empty:
            st.warning("No summary data for this selection.")
            return

        dates_df, content_df = split_summary_for_edit(summary_df)
        compare_note = (
            "Columns grouped by chamber, cadence side by side — "
            if multi_cadence
            else "Content as rows, chambers as columns — "
        )
        st.caption(
            f"{content_type} — {compare_note}"
            f"{len(content_df)} item(s), {column_count} column(s)."
        )

        if not dates_df.empty:
            st.markdown("**Release dates**")
            st.dataframe(
                style_summary_table(dates_df, content_type),
                use_container_width=True,
                height=70,
                hide_index=True,
            )

        render_editor_access_gate()
        editor_enabled = can_edit()

        editor_key = f"summary_editor_{program}_{cadences_key}_{chamber}_{content_type}"
        editor_ctx_key = f"_summary_editor_ctx_{editor_key}"
        editor_ctx = (program, cadences_key, chamber, content_type, content_df.shape)
        if st.session_state.get(editor_ctx_key) != editor_ctx:
            st.session_state.pop(editor_key, None)
            st.session_state[editor_ctx_key] = editor_ctx

        table_height = min(650, 100 + len(content_df) * 36)

        st.markdown("**Content status**")
        if editor_enabled:
            st.caption("Click a cell to change Yes / No / NA — colors update as you edit.")
            edited_content = render_summary_aggrid(
                content_df,
                editor_key=editor_key,
                height=table_height,
            )
        else:
            edited_content = content_df
            st.dataframe(
                style_summary_table(content_df, content_type),
                use_container_width=True,
                height=table_height,
                hide_index=True,
            )
        st.markdown(render_summary_legend_html(), unsafe_allow_html=True)

        if editor_enabled:
            with st.container(border=True):
                st.markdown('<span class="save-panel-marker"></span>', unsafe_allow_html=True)
                st.markdown("**Done editing?** Save your changes to make them available to the team.")
                _, reload_col, save_col = st.columns([4, 1, 1])
                with reload_col:
                    reload_clicked = st.button(
                        "Reload data",
                        type="secondary",
                        use_container_width=True,
                        key=f"summary_reload_{program}_{cadences_key}_{chamber}_{content_type}",
                    )
                with save_col:
                    save_clicked = st.button(
                        "Save",
                        type="primary",
                        use_container_width=True,
                        key=f"summary_save_{program}_{cadences_key}_{chamber}_{content_type}",
                    )
                sink = get_delta_table()
                local_exists = LOCAL_DELTA_PATH.exists()
                st.caption(
                    f"Persists to Delta: `{sink}`"
                    + (f" | local: `{LOCAL_DELTA_PATH}`" if local_exists else "")
                )

            if reload_clicked:
                st.session_state.pop(MASTER_KEY, None)
                st.session_state.pop(editor_key, None)
                st.cache_data.clear()
                st.rerun()
            if save_clicked:
                try:
                    patch_df = apply_summary_edits(
                        df,
                        edited_content,
                        dates_df,
                        program,
                        cadences,
                        display_chambers,
                        content_type,
                    )
                    restored = restore_typed_dataframe(patch_df)
                    updated_master = merge_edits(df, restored)
                    destination = save_to_delta(updated_master)
                    st.session_state[MASTER_KEY] = updated_master
                    st.session_state.pop(editor_key, None)
                    st.cache_data.clear()
                    st.success(f"Saved {len(restored)} chamber row(s) to {destination}")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Save failed: {exc}")
        if st.session_state.get("_show_editor") and editor_enabled:
            render_editor_panel(df, program, cadences, chamber)


def render_timeline_page(
    df: pd.DataFrame,
    program: str,
    cadences: list[int],
    chamber: str,
    available_chambers: list[str],
) -> None:
    display_chambers = chambers_for_view(chamber, available_chambers)
    render_page_title(program, cadences, "Timeline")

    if not display_chambers:
        st.warning("No chambers to display for this filter.")
        return

    subset = filter_release_plan(df, program, cadences, chamber)
    delayed_count = sum(
        1
        for _, row in subset.iterrows()
        if (d := compute_delay_days(row)) is not None and d > 0
    )
    dated_rows = subset[
        subset["Target_Release_Date"].notna() | subset["Estimated_Release_Date"].notna()
    ]

    c1, c2, c3 = st.columns(3)
    c1.metric("Releases", len(dated_rows))
    c2.metric("Chambers", len(display_chambers))
    c3.metric("Schedule Slips", delayed_count)

    fig = build_timeline_figure(df, program, cadences, display_chambers)
    if fig is None:
        st.warning("No release dates available for this selection.")
        return

    st.caption(
        "Gantt view of target vs estimated release dates per chamber and CoSim version."
    )
    st.plotly_chart(fig, use_container_width=True)
    st.markdown(render_timeline_legend_html(), unsafe_allow_html=True)


def render_issue_page(
    df: pd.DataFrame,
    program: str,
    cadences: list[int],
    chamber: str,
    content_type: str,
) -> None:
    render_page_title(program, cadences, "Issue")

    issues_df = build_issues_table(
        df, program, cadences, chamber, content_type=content_type
    )
    slip_count = (
        len(issues_df[issues_df["Issue Type"] == "Schedule Slip"])
        if not issues_df.empty
        else 0
    )
    content_count = (
        len(issues_df[issues_df["Issue Type"] == "Missing Content"])
        if not issues_df.empty
        else 0
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Issues", len(issues_df))
    c2.metric("Schedule Slips", slip_count)
    c3.metric("Missing Content", content_count)

    if issues_df.empty:
        st.success("No issues found for this selection — all chambers are on track.")
        return

    st.caption(f"{len(issues_df)} issue(s) for the current filters.")
    st.dataframe(
        style_issues_table(issues_df),
        use_container_width=True,
        height=min(600, 120 + len(issues_df) * 36),
        hide_index=True,
    )


def render_editor_panel(
    df: pd.DataFrame,
    program: str,
    cadences: list[int],
    chamber: str,
) -> None:
    filtered = filter_release_plan(df, program, cadences, chamber)
    if filtered.empty:
        st.warning("No rows match the current filters.")
        return

    st.markdown("---")
    st.subheader("Edit & Save")
    st.caption(
        "Edit cells inline below. Key fields are locked. Click **Save to Delta** to persist."
    )

    editor_df = prepare_editor_dataframe(filtered)
    column_config = build_column_config(editor_df)
    cadences_key = "_".join(str(c) for c in cadences)

    edited = st.data_editor(
        editor_df,
        column_config=column_config,
        use_container_width=True,
        num_rows="fixed",
        hide_index=True,
        key=f"editor_{program}_{cadences_key}_{chamber}",
    )

    sink = get_delta_table()
    local_exists = LOCAL_DELTA_PATH.exists()
    st.info(
        f"Delta target: `{sink}`"
        + (f" | local fallback: `{LOCAL_DELTA_PATH}`" if not local_exists else " | local Delta exists")
    )

    c1, c2, _ = st.columns([1, 1, 3])
    with c1:
        save_clicked = st.button("Save to Delta", type="primary", use_container_width=True)
    with c2:
        reload_clicked = st.button("Reload data", use_container_width=True)

    if reload_clicked:
        st.session_state.pop(MASTER_KEY, None)
        st.cache_data.clear()
        st.rerun()

    if save_clicked:
        try:
            restored = restore_typed_dataframe(edited)
            updated_master = merge_edits(df, restored)
            destination = save_to_delta(updated_master)
            st.session_state[MASTER_KEY] = updated_master
            st.cache_data.clear()
            st.success(f"Saved {len(restored)} row(s) to {destination}")
        except Exception as exc:
            st.error(f"Save failed: {exc}")


def main() -> None:
    st.markdown(MATRIX_CSS, unsafe_allow_html=True)

    page = render_sidebar()

    st.markdown(
        """
        <div class="cosim-header">
          <h1>CoSim Release Plan Dashboard</h1>
          <p>Filter by program, cadence, chamber, and content type. Navigate using the left panel.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        df = init_master_data()
    except Exception as exc:
        st.error(f"Failed to load data: {exc}")
        st.stop()

    sel_program, sel_cadences, sel_chamber, sel_content_type, available_chambers = (
        render_top_filters(df)
    )
    if not available_chambers:
        st.warning("No chambers found for the selected program and cadence.")
        st.stop()

    if page == "Summary":
        render_summary_page(
            df, sel_program, sel_cadences, sel_chamber, sel_content_type, available_chambers
        )
    elif page == "Timeline":
        render_timeline_page(df, sel_program, sel_cadences, sel_chamber, available_chambers)
    elif page == "Issue":
        render_issue_page(df, sel_program, sel_cadences, sel_chamber, sel_content_type)


if __name__ == "__main__":
    main()
