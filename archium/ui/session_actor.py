"""Streamlit session actor identity (Topic 08 C1 / COLLAB-003).

Identity rules (local multi-seat without OAuth):
- Default seat is ``local-user``.
- Switching away from local requires a successful invite redeem
  (``establish_actor_from_invite``).
- Arbitrary ``st.session_state["actor_id"]`` forgery is rejected.
"""

from __future__ import annotations

from archium.domain.access import LOCAL_ACTOR_ID

_SESSION_KEY = "actor_id"
_SOURCE_KEY = "actor_auth_source"

_SOURCE_LOCAL = "local_default"
_SOURCE_INVITE = "invite_redeem"


def get_current_actor_id() -> str:
    """Return session actor_id; default ``local-user`` for single-seat mode."""
    try:
        import streamlit as st

        raw = st.session_state.get(_SESSION_KEY)
        source = st.session_state.get(_SOURCE_KEY)
        if (
            isinstance(raw, str)
            and raw.strip()
            and source in {_SOURCE_LOCAL, _SOURCE_INVITE}
        ):
            return raw.strip()[:200]
        # Untrusted / legacy session values are ignored.
        st.session_state[_SESSION_KEY] = LOCAL_ACTOR_ID
        st.session_state[_SOURCE_KEY] = _SOURCE_LOCAL
        return LOCAL_ACTOR_ID
    except Exception:
        return LOCAL_ACTOR_ID


def get_actor_auth_source() -> str:
    """Return how the current actor was established."""
    try:
        import streamlit as st

        source = st.session_state.get(_SOURCE_KEY)
        if source in {_SOURCE_LOCAL, _SOURCE_INVITE}:
            return str(source)
    except Exception:
        pass
    return _SOURCE_LOCAL


def establish_actor_from_invite(actor_id: str) -> str:
    """Bind session to a member id after a verified invite redeem."""
    normalized = (actor_id or "").strip()[:200]
    if not normalized or normalized == LOCAL_ACTOR_ID:
        raise ValueError("invite actor cannot be empty or local-user")
    try:
        import streamlit as st

        st.session_state[_SESSION_KEY] = normalized
        st.session_state[_SOURCE_KEY] = _SOURCE_INVITE
    except Exception:
        pass
    return normalized


def reset_to_local_actor() -> str:
    """Return the session to the single-seat local actor."""
    try:
        import streamlit as st

        st.session_state[_SESSION_KEY] = LOCAL_ACTOR_ID
        st.session_state[_SOURCE_KEY] = _SOURCE_LOCAL
    except Exception:
        pass
    return LOCAL_ACTOR_ID


def set_current_actor_id(actor_id: str) -> str:
    """Compatibility setter — only local reset is allowed without invite.

    Prefer :func:`establish_actor_from_invite` after redeem, or
    :func:`reset_to_local_actor`.
    """
    normalized = (actor_id or "").strip()[:200] or LOCAL_ACTOR_ID
    if normalized == LOCAL_ACTOR_ID:
        return reset_to_local_actor()
    raise PermissionError(
        "Arbitrary actor switching is disabled; redeem an invite "
        "or call reset_to_local_actor()"
    )
