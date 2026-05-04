"""Utility wrapper around the Repull vacation-rental API.

Repull is a vacation-rental management API that exposes a single workspace's
properties, reservations, listings, conversations and market analytics across
the major OTAs (Airbnb, Booking.com, VRBO and direct sites).

This wrapper authenticates a ``repull`` SDK client from an environment
variable and provides high-level helpers that the LangChain tools can call.
The intent is to give an LLM-driven agent a small, predictable surface for
the operations a property-management copilot actually needs (read inventory,
read bookings, look up market data, message guests, onboard new channels)
without exposing the full ~150-endpoint OpenAPI surface.

Docs: https://repull.dev/docs/sdks
"""

from __future__ import annotations

import json
from typing import Any, List, Optional

from langchain_core.utils import get_from_dict_or_env
from pydantic import BaseModel, ConfigDict

REPULL_DEFAULT_BASE_URL = "https://api.repull.dev"


def _to_jsonable(value: Any) -> Any:
    """Best-effort conversion of an SDK return value into JSON-safe data."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_to_jsonable(v) for v in value]
    # repull SDK models expose ``to_dict``; fall back to ``__dict__`` then ``str``.
    if hasattr(value, "to_dict"):
        try:
            return _to_jsonable(value.to_dict())
        except Exception:
            pass
    if hasattr(value, "__dict__"):
        try:
            return _to_jsonable(
                {k: v for k, v in vars(value).items() if not k.startswith("_")}
            )
        except Exception:
            pass
    return str(value)


def _dump(value: Any) -> str:
    """Serialize an SDK response to a compact JSON string."""
    return json.dumps(_to_jsonable(value), default=str, sort_keys=True)


class RepullAPIWrapper(BaseModel):
    """Wrapper around the ``repull`` Python SDK.

    To use, install the SDK with ``pip install repull-sdk`` and provide an
    API key either via the ``repull_api_key`` argument or by setting the
    ``REPULL_API_KEY`` environment variable.

    Example:
        .. code-block:: python

            from langchain_community.utilities.repull import RepullAPIWrapper

            wrapper = RepullAPIWrapper()  # picks up REPULL_API_KEY
            wrapper.list_properties(limit=5)
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    repull_api_key: Optional[str] = None
    base_url: str = REPULL_DEFAULT_BASE_URL
    client: Any = None

    def __init__(self, **data: Any) -> None:
        super().__init__(**data)
        self.repull_api_key = get_from_dict_or_env(
            data, "repull_api_key", "REPULL_API_KEY"
        )
        self.base_url = data.get("base_url") or REPULL_DEFAULT_BASE_URL
        if self.client is None:
            self.client = self._build_client()

    def _build_client(self) -> Any:
        try:
            from repull import AuthenticatedClient
        except ImportError as exc:
            raise ImportError(
                "Could not import the `repull` package. "
                "Install it with `pip install repull-sdk>=0.2.0`."
            ) from exc
        return AuthenticatedClient(base_url=self.base_url, token=self._api_key)

    @property
    def _api_key(self) -> str:
        if not self.repull_api_key:
            raise ValueError(
                "REPULL_API_KEY is required. Either pass it as "
                "`RepullAPIWrapper(repull_api_key=...)` or set the "
                "REPULL_API_KEY environment variable."
            )
        return self.repull_api_key

    # ------------------------------------------------------------------ #
    # Operations
    # ------------------------------------------------------------------ #
    def list_properties(
        self,
        limit: int = 50,
        cursor: Optional[str] = None,
        status: Optional[str] = None,
    ) -> str:
        """List properties in the authenticated workspace."""
        from repull.api.properties import list_properties as _op
        from repull.types import UNSET

        kwargs: dict = {"limit": limit}
        if cursor:
            kwargs["cursor"] = cursor
        if status:
            try:
                from repull.models.list_properties_status import ListPropertiesStatus

                kwargs["status"] = ListPropertiesStatus(status)
            except Exception:
                kwargs["status"] = UNSET
        return _dump(_op.sync(client=self.client, **kwargs))

    def get_property(self, property_id: int) -> str:
        """Fetch a single property by its numeric id."""
        from repull.api.properties import get_property as _op

        return _dump(_op.sync(id=int(property_id), client=self.client))

    def list_reservations(
        self,
        limit: int = 50,
        cursor: Optional[str] = None,
        platform: Optional[str] = None,
        listing_id: Optional[int] = None,
        check_in_from: Optional[str] = None,
        check_in_to: Optional[str] = None,
    ) -> str:
        """List reservations across channels for the authenticated workspace."""
        import datetime as _dt

        from repull.api.reservations import list_reservations as _op

        kwargs: dict = {"limit": limit}
        if cursor:
            kwargs["cursor"] = cursor
        if platform:
            kwargs["platform"] = platform
        if listing_id is not None:
            kwargs["listing_id"] = int(listing_id)
        if check_in_from:
            kwargs["check_in_from"] = _dt.date.fromisoformat(check_in_from)
        if check_in_to:
            kwargs["check_in_to"] = _dt.date.fromisoformat(check_in_to)
        return _dump(_op.sync(client=self.client, **kwargs))

    def list_markets(
        self,
        q: Optional[str] = None,
        country: Optional[str] = None,
        min_listings: int = 5,
        limit: int = 30,
    ) -> str:
        """Browse markets (cities) covered by the Repull market index."""
        from repull.api.markets import list_market_browse as _op

        kwargs: dict = {"limit": limit, "min_listings": min_listings}
        if q:
            kwargs["q"] = q
        if country:
            kwargs["country"] = country
        return _dump(_op.sync(client=self.client, **kwargs))

    def get_market_data(self, city: str, comps_page: int = 1) -> str:
        """Fetch the market detail (pricing, supply, comps) for a city."""
        from repull.api.markets import get_market as _op

        return _dump(
            _op.sync(city=city, client=self.client, comps_page=int(comps_page))
        )

    def send_message(
        self,
        platform: str,
        thread_id: str,
        message: str,
    ) -> str:
        """Send a message to a guest on the named platform.

        ``platform`` is one of ``"airbnb"`` or ``"booking"``. ``thread_id`` is
        the OTA-side conversation identifier (string for both providers).
        """
        platform_norm = (platform or "").strip().lower()
        if platform_norm not in {"airbnb", "booking", "booking.com"}:
            raise ValueError(
                "Unsupported platform for send_message. "
                "Use one of: 'airbnb', 'booking'."
            )
        body = {"message": message}

        # The published SDK does not yet model the message body; call the
        # underlying httpx client directly to avoid version coupling.
        if platform_norm == "airbnb":
            url = f"/v1/channels/airbnb/messaging/{thread_id}/messages"
        else:
            url = f"/v1/channels/booking/messaging/{thread_id}/messages"

        response = self.client.get_httpx_client().request(
            method="post", url=url, json=body
        )
        try:
            payload = response.json()
        except Exception:
            payload = {"status_code": response.status_code, "text": response.text}
        return _dump(payload)

    def create_connect_session(
        self,
        redirect_url: str,
        state: Optional[str] = None,
        allowed_providers: Optional[List[str]] = None,
    ) -> str:
        """Start a Repull Connect onboarding session for a new workspace."""
        from repull.api.connect import create_connect_session as _op
        from repull.models.create_connect_session_body import CreateConnectSessionBody
        from repull.types import UNSET

        body = CreateConnectSessionBody(
            redirect_url=redirect_url,
            state=state if state is not None else UNSET,
            allowed_providers=(
                allowed_providers if allowed_providers is not None else UNSET
            ),
        )
        return _dump(_op.sync(client=self.client, body=body))

    def run(self, mode: str, **kwargs: Any) -> str:
        """Dispatch to a named operation. Used by the multi-mode tool."""
        method = getattr(self, mode, None)
        if not callable(method) or mode.startswith("_"):
            raise ValueError(f"Unknown Repull operation: {mode!r}")
        return method(**kwargs)
