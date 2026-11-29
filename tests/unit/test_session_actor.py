"""Session actor identity — no free-form forgery."""

from __future__ import annotations

import pytest

from archium.domain.access import LOCAL_ACTOR_ID
from archium.ui import session_actor as actor_mod


class _FakeSessionState(dict):
    """Minimal stand-in for ``st.session_state``."""


class _FakeStreamlit:
    def __init__(self) -> None:
        self.session_state = _FakeSessionState()


def test_default_actor_is_local(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _FakeStreamlit()
    monkeypatch.setattr(actor_mod, "st", fake, raising=False)
    # Import path uses ``import streamlit as st`` inside functions — patch module dict.
    import sys
    from types import ModuleType

    stub = ModuleType("streamlit")
    stub.session_state = fake.session_state  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "streamlit", stub)

    assert actor_mod.get_current_actor_id() == LOCAL_ACTOR_ID
    assert actor_mod.get_actor_auth_source() == "local_default"


def test_rejects_forged_session_actor_without_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sys
    from types import ModuleType

    state = _FakeSessionState()
    state["actor_id"] = "owner-impersonator"
    # Missing actor_auth_source → treated as untrusted
    stub = ModuleType("streamlit")
    stub.session_state = state  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "streamlit", stub)

    assert actor_mod.get_current_actor_id() == LOCAL_ACTOR_ID
    assert state["actor_id"] == LOCAL_ACTOR_ID
    assert state["actor_auth_source"] == "local_default"


def test_invite_establish_and_block_arbitrary_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sys
    from types import ModuleType

    state = _FakeSessionState()
    stub = ModuleType("streamlit")
    stub.session_state = state  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "streamlit", stub)

    assert actor_mod.establish_actor_from_invite("guest-abcd") == "guest-abcd"
    assert actor_mod.get_current_actor_id() == "guest-abcd"
    assert actor_mod.get_actor_auth_source() == "invite_redeem"

    with pytest.raises(PermissionError, match="disabled"):
        actor_mod.set_current_actor_id("someone-else")

    with pytest.raises(ValueError, match="local-user"):
        actor_mod.establish_actor_from_invite(LOCAL_ACTOR_ID)

    assert actor_mod.reset_to_local_actor() == LOCAL_ACTOR_ID
    assert actor_mod.set_current_actor_id(LOCAL_ACTOR_ID) == LOCAL_ACTOR_ID
