"""Editor access control for GM team members."""

from __future__ import annotations

import os

import streamlit as st


def get_editor_allowlist() -> set[str] | None:
    """Return allowed editor emails/usernames, or None if editing is open to all."""
    raw = os.environ.get("COSIM_EDITORS", "").strip()
    if not raw:
        return None
    return {entry.strip().lower() for entry in raw.split(",") if entry.strip()}


def _identity_from_streamlit() -> str | None:
    try:
        user = st.user
        if getattr(user, "is_logged_in", False):
            for attr in ("email", "username", "name"):
                value = getattr(user, attr, None)
                if value:
                    return str(value).strip().lower()
    except Exception:
        pass
    return None


def current_editor_identity() -> str | None:
    """Best-effort identity for the current viewer."""
    return st.session_state.get("_editor_identity") or _identity_from_streamlit()


def can_edit() -> bool:
    allowlist = get_editor_allowlist()
    if allowlist is None:
        return True
    identity = current_editor_identity()
    if identity and identity in allowlist:
        return True
    if identity:
        local_part = identity.split("@", 1)[0]
        if local_part in allowlist:
            return True
    return bool(st.session_state.get("_editor_unlocked"))


def render_editor_access_gate() -> None:
    """Show unlock UI when editing is restricted."""
    allowlist = get_editor_allowlist()
    if allowlist is None:
        return

    identity = current_editor_identity()
    if identity and can_edit():
        st.caption(f"Editing as **{identity}**")
        return

    with st.expander("Unlock editing", expanded=not can_edit()):
        st.caption(
            "Summary editing is limited to the GM release team. "
            "Sign in with an approved GM account or use the team editor password."
        )
        email = st.text_input("GM email", key="editor_identity_input")
        password = os.environ.get("COSIM_EDIT_PASSWORD", "")
        if password:
            entered = st.text_input("Editor password", type="password", key="editor_password_input")
            if st.button("Unlock editor", type="primary"):
                email_ok = email.strip().lower() in allowlist if email.strip() else False
                pwd_ok = entered == password
                if email_ok and pwd_ok:
                    st.session_state["_editor_identity"] = email.strip().lower()
                    st.session_state["_editor_unlocked"] = True
                    st.rerun()
                else:
                    st.error("Email or password not recognized.")
        elif email and st.button("Continue", type="primary"):
            if email.strip().lower() in allowlist:
                st.session_state["_editor_identity"] = email.strip().lower()
                st.session_state["_editor_unlocked"] = True
                st.rerun()
            else:
                st.error("This email is not on the editor list.")
