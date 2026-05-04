"""Unit tests for the Repull community tool bundle."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

# These imports do not require ``repull`` at import time — the SDK is only
# touched when a tool is actually run.
from langchain_community.tools.repull import (  # noqa: E402
    RepullCreateConnectSession,
    RepullGetMarketData,
    RepullGetProperty,
    RepullListMarkets,
    RepullListProperties,
    RepullListReservations,
    RepullSendMessage,
)
from langchain_community.utilities.repull import RepullAPIWrapper  # noqa: E402


def _build_wrapper(monkeypatch: pytest.MonkeyPatch) -> RepullAPIWrapper:
    """Build a wrapper with a mocked SDK client."""
    monkeypatch.setenv("REPULL_API_KEY", "test-key")
    fake_client = MagicMock(name="AuthenticatedClient")
    with patch.object(RepullAPIWrapper, "_build_client", return_value=fake_client):
        return RepullAPIWrapper()


def test_wrapper_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("REPULL_API_KEY", raising=False)
    with pytest.raises(ValueError):
        RepullAPIWrapper()


def test_tools_have_descriptions_and_schemas(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every tool must expose a non-empty description and an args schema.

    The description is what an LLM sees when picking a tool, so a missing or
    empty description is a real bug — keep this guarded.
    """
    wrapper = _build_wrapper(monkeypatch)
    tools = [
        RepullListProperties(api_wrapper=wrapper),
        RepullGetProperty(api_wrapper=wrapper),
        RepullListReservations(api_wrapper=wrapper),
        RepullListMarkets(api_wrapper=wrapper),
        RepullGetMarketData(api_wrapper=wrapper),
        RepullSendMessage(api_wrapper=wrapper),
        RepullCreateConnectSession(api_wrapper=wrapper),
    ]
    seen_names = set()
    for tool in tools:
        assert tool.name and tool.name.startswith("repull_")
        assert tool.name not in seen_names, f"duplicate tool name {tool.name}"
        seen_names.add(tool.name)
        assert tool.description and len(tool.description) > 30
        assert tool.args_schema is not None


def test_list_properties_invokes_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    wrapper = _build_wrapper(monkeypatch)
    fake_module = MagicMock()
    fake_module.sync.return_value = {"data": [], "pagination": {"hasMore": False}}
    with patch.dict(
        "sys.modules",
        {"repull.api.properties.list_properties": fake_module},
    ):
        with patch(
            "repull.api.properties.list_properties",
            fake_module,
            create=True,
        ):
            result = wrapper.list_properties(limit=10)
    assert "data" in result
    assert "pagination" in result
    fake_module.sync.assert_called_once()
    kwargs = fake_module.sync.call_args.kwargs
    assert kwargs["limit"] == 10
    assert kwargs["client"] is wrapper.client


def test_get_property_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    wrapper = _build_wrapper(monkeypatch)
    fake_module = MagicMock()
    fake_module.sync.return_value = {"id": 4118, "name": "R-Sable 1302"}
    with patch("repull.api.properties.get_property", fake_module, create=True):
        result = wrapper.get_property(property_id=4118)
    assert "4118" in result
    fake_module.sync.assert_called_once()
    assert fake_module.sync.call_args.kwargs["id"] == 4118


def test_list_reservations_passes_filters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import datetime as _dt

    wrapper = _build_wrapper(monkeypatch)
    fake_module = MagicMock()
    fake_module.sync.return_value = {"data": []}
    with patch("repull.api.reservations.list_reservations", fake_module, create=True):
        wrapper.list_reservations(
            limit=20,
            platform="airbnb",
            listing_id=4118,
            check_in_from="2026-05-01",
            check_in_to="2026-05-30",
        )
    kwargs = fake_module.sync.call_args.kwargs
    assert kwargs["limit"] == 20
    assert kwargs["platform"] == "airbnb"
    assert kwargs["listing_id"] == 4118
    assert kwargs["check_in_from"] == _dt.date(2026, 5, 1)
    assert kwargs["check_in_to"] == _dt.date(2026, 5, 30)


def test_send_message_rejects_unknown_platform(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wrapper = _build_wrapper(monkeypatch)
    with pytest.raises(ValueError):
        wrapper.send_message(platform="whatsapp", thread_id="t-1", message="hi")


def test_send_message_uses_correct_url(monkeypatch: pytest.MonkeyPatch) -> None:
    wrapper = _build_wrapper(monkeypatch)
    httpx_client: Any = MagicMock()
    fake_response = MagicMock()
    fake_response.json.return_value = {"id": "msg-1"}
    httpx_client.request.return_value = fake_response
    wrapper.client.get_httpx_client.return_value = httpx_client

    wrapper.send_message(platform="airbnb", thread_id="thr-9", message="Hello!")
    call = httpx_client.request.call_args
    assert call.kwargs["method"] == "post"
    assert call.kwargs["url"] == "/v1/channels/airbnb/messaging/thr-9/messages"
    assert call.kwargs["json"] == {"message": "Hello!"}

    wrapper.send_message(platform="booking", thread_id="thr-9", message="Hello!")
    call = httpx_client.request.call_args
    assert call.kwargs["url"] == "/v1/channels/booking/messaging/thr-9/messages"


def test_tool_run_routes_to_wrapper(monkeypatch: pytest.MonkeyPatch) -> None:
    """A tool's ``_run`` should delegate to the wrapper method."""
    wrapper = _build_wrapper(monkeypatch)
    tool = RepullListProperties(api_wrapper=wrapper)
    captured: dict = {}

    def fake_list_properties(**kwargs: Any) -> str:
        captured.update(kwargs)
        return '{"data": []}'

    # ``RepullAPIWrapper`` is a pydantic model, so attributes have to be
    # rebound at the instance level rather than via ``patch.object``.
    object.__setattr__(wrapper, "list_properties", fake_list_properties)
    out = tool.run({"limit": 5})
    assert captured == {"limit": 5, "cursor": None, "status": None}
    assert out == '{"data": []}'


def test_create_connect_session_builds_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The Connect tool should hand a typed body object to the SDK."""
    pytest.importorskip("repull")  # only runs if SDK is installed locally

    wrapper = _build_wrapper(monkeypatch)
    fake_module = MagicMock()
    fake_module.sync.return_value = {"connectUrl": "https://connect.repull.dev/abc"}
    with patch("repull.api.connect.create_connect_session", fake_module, create=True):
        out = wrapper.create_connect_session(
            redirect_url="https://example.com/return",
            state="csrf-1",
            allowed_providers=["airbnb"],
        )
    assert "connectUrl" in out
    fake_module.sync.assert_called_once()
    sent_body = fake_module.sync.call_args.kwargs["body"]
    assert sent_body.redirect_url == "https://example.com/return"
    assert sent_body.state == "csrf-1"
    assert sent_body.allowed_providers == ["airbnb"]


def test_module_lookup_registers_repull_tools() -> None:
    """The package-level lookup should expose the new tool names."""
    from langchain_community.tools import __all__, _module_lookup

    expected = {
        "RepullCreateConnectSession",
        "RepullGetMarketData",
        "RepullGetProperty",
        "RepullListMarkets",
        "RepullListProperties",
        "RepullListReservations",
        "RepullSendMessage",
    }
    assert expected.issubset(set(__all__))
    for name in expected:
        assert _module_lookup[name] == "langchain_community.tools.repull"
