"""Start a Repull Connect onboarding session."""

from __future__ import annotations

from typing import List, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from pydantic import BaseModel, Field

from langchain_community.tools.repull.base import RepullBaseTool


class _CreateConnectSessionInput(BaseModel):
    """Input schema for ``RepullCreateConnectSession``."""

    redirect_url: str = Field(
        ...,
        description=(
            "URL to send the user back to after they finish (or cancel) the "
            "Connect flow. Status query parameters are appended on return."
        ),
    )
    state: Optional[str] = Field(
        default=None,
        description=(
            "Opaque correlation token. Echoed back in the redirect for "
            "CSRF/state matching."
        ),
    )
    allowed_providers: Optional[List[str]] = Field(
        default=None,
        description=(
            "Optional whitelist of provider ids the picker should expose "
            "(e.g. ['airbnb', 'booking']). Omit to show every channel."
        ),
    )


class RepullCreateConnectSession(RepullBaseTool):
    """Start a Repull Connect session so a user can attach their channels."""

    name: str = "repull_create_connect_session"
    description: str = (
        "Create a Repull Connect onboarding session and return a URL the "
        "user can visit to attach their OTA accounts (Airbnb, Booking.com, "
        "VRBO, direct site) to the workspace. Use this when the user wants "
        "to onboard a new channel or reconnect a disconnected one. Returns "
        "a JSON object with the hosted Connect URL."
    )
    args_schema: Type[BaseModel] = _CreateConnectSessionInput

    def _run(
        self,
        redirect_url: str,
        state: Optional[str] = None,
        allowed_providers: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        return self.api_wrapper.create_connect_session(
            redirect_url=redirect_url,
            state=state,
            allowed_providers=allowed_providers,
        )
