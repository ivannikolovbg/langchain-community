"""Fetch detailed market analytics for a single city."""

from __future__ import annotations

from typing import Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from pydantic import BaseModel, Field

from langchain_community.tools.repull.base import RepullBaseTool


class _GetMarketDataInput(BaseModel):
    """Input schema for ``RepullGetMarketData``."""

    city: str = Field(
        ...,
        description=(
            "City slug or name as returned by `repull_list_markets` "
            "(e.g. 'austin-tx', 'lisbon')."
        ),
    )
    comps_page: int = Field(
        default=1,
        description="Page number for paginated comparable-listings (default 1).",
    )


class RepullGetMarketData(RepullBaseTool):
    """Fetch detailed pricing, supply, and comp data for a Repull market."""

    name: str = "repull_get_market_data"
    description: str = (
        "Fetch detailed market analytics for a single short-term-rental "
        "market: occupancy, ADR, RevPAR, supply trends and comparable "
        "listings. Use this to answer 'what's the average daily rate in "
        "Lisbon?' or 'how is supply trending in Austin?'. Pair with "
        "`repull_list_markets` to find the right city slug first. Returns a "
        "JSON object."
    )
    args_schema: Type[BaseModel] = _GetMarketDataInput

    def _run(
        self,
        city: str,
        comps_page: int = 1,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        return self.api_wrapper.get_market_data(city=city, comps_page=comps_page)
