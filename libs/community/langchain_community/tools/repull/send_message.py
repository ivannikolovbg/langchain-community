"""Send a guest message via a connected channel."""

from __future__ import annotations

from typing import Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from pydantic import BaseModel, Field

from langchain_community.tools.repull.base import RepullBaseTool


class _SendMessageInput(BaseModel):
    """Input schema for ``RepullSendMessage``."""

    platform: str = Field(
        ...,
        description=(
            "Channel to send through. One of 'airbnb' or 'booking'. Each "
            "channel enforces its own content rules (Airbnb forbids off-"
            "platform contact info and external URLs)."
        ),
    )
    thread_id: str = Field(
        ...,
        description="The OTA-side conversation/thread id to post into.",
    )
    message: str = Field(
        ...,
        description="The plain-text message body to send to the guest.",
    )


class RepullSendMessage(RepullBaseTool):
    """Send a host-side message to a guest on a connected channel."""

    name: str = "repull_send_message"
    description: str = (
        "Send a host-side message to a guest on a connected channel "
        "(Airbnb or Booking.com). Use this only after you have a valid "
        "`thread_id` from `repull_list_reservations` or a conversation "
        "lookup. Channel content rules apply: Airbnb rejects off-platform "
        "contact info and external URLs. Returns the API response as JSON."
    )
    args_schema: Type[BaseModel] = _SendMessageInput

    def _run(
        self,
        platform: str,
        thread_id: str,
        message: str,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        return self.api_wrapper.send_message(
            platform=platform, thread_id=thread_id, message=message
        )
