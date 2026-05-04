"""Browse the Repull market index."""

from __future__ import annotations

from typing import Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from pydantic import BaseModel, Field

from langchain_community.tools.repull.base import RepullBaseTool


class _ListMarketsInput(BaseModel):
    """Input schema for ``RepullListMarkets``."""

    q: Optional[str] = Field(
        default=None,
        description="Optional case-insensitive substring match on city name.",
    )
    country: Optional[str] = Field(
        default=None,
        description="Optional ISO-3166 country code (e.g. 'US', 'CA').",
    )
    min_listings: int = Field(
        default=5,
        description="Minimum tracked listings per market (default 5).",
    )
    limit: int = Field(
        default=30,
        description="Maximum number of markets to return per page.",
    )


class RepullListMarkets(RepullBaseTool):
    """Browse the Repull market index (cities) with active listings."""

    name: str = "repull_list_markets"
    description: str = (
        "Browse short-term-rental markets (cities) covered by Repull's market "
        "intelligence index. Use this to discover which markets are tracked "
        "before calling `repull_get_market_data`. Filter by city substring "
        "(`q`) or country code (`country`). Returns a JSON page with `data` "
        "(market summaries) and `pagination`."
    )
    args_schema: Type[BaseModel] = _ListMarketsInput

    def _run(
        self,
        q: Optional[str] = None,
        country: Optional[str] = None,
        min_listings: int = 5,
        limit: int = 30,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        return self.api_wrapper.list_markets(
            q=q, country=country, min_listings=min_listings, limit=limit
        )
