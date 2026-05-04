"""List Repull reservations."""

from __future__ import annotations

from typing import Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from pydantic import BaseModel, Field

from langchain_community.tools.repull.base import RepullBaseTool


class _ListReservationsInput(BaseModel):
    """Input schema for ``RepullListReservations``."""

    limit: int = Field(
        default=50,
        description="Maximum number of reservations to return per page (1-100).",
    )
    cursor: Optional[str] = Field(
        default=None,
        description=(
            "Opaque pagination cursor from a previous response. "
            "Pass `pagination.nextCursor` verbatim to walk pages."
        ),
    )
    platform: Optional[str] = Field(
        default=None,
        description=(
            "Optional channel filter — one of 'airbnb', 'booking', 'vrbo', 'direct'."
        ),
    )
    listing_id: Optional[int] = Field(
        default=None,
        description="Optional numeric id of a single listing to scope to.",
    )
    check_in_from: Optional[str] = Field(
        default=None,
        description=("Optional inclusive lower bound on check-in date (YYYY-MM-DD)."),
    )
    check_in_to: Optional[str] = Field(
        default=None,
        description=("Optional inclusive upper bound on check-in date (YYYY-MM-DD)."),
    )


class RepullListReservations(RepullBaseTool):
    """List reservations across channels for the authenticated Repull workspace."""

    name: str = "repull_list_reservations"
    description: str = (
        "List vacation-rental reservations across all connected channels "
        "(Airbnb, Booking.com, VRBO, direct). Use this to answer 'who's "
        "checking in this week?', 'show me Airbnb bookings for listing X', "
        "or to find a reservation id. Filter by `platform`, `listing_id` or "
        "a check-in date window. Returns a JSON page with `data` and "
        "`pagination`."
    )
    args_schema: Type[BaseModel] = _ListReservationsInput

    def _run(
        self,
        limit: int = 50,
        cursor: Optional[str] = None,
        platform: Optional[str] = None,
        listing_id: Optional[int] = None,
        check_in_from: Optional[str] = None,
        check_in_to: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        return self.api_wrapper.list_reservations(
            limit=limit,
            cursor=cursor,
            platform=platform,
            listing_id=listing_id,
            check_in_from=check_in_from,
            check_in_to=check_in_to,
        )
