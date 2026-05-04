"""List Repull properties."""

from __future__ import annotations

from typing import Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from pydantic import BaseModel, Field

from langchain_community.tools.repull.base import RepullBaseTool


class _ListPropertiesInput(BaseModel):
    """Input schema for ``RepullListProperties``."""

    limit: int = Field(
        default=50,
        description="Maximum number of properties to return per page (1-100).",
    )
    cursor: Optional[str] = Field(
        default=None,
        description=(
            "Opaque pagination cursor from a previous response. "
            "Pass `pagination.nextCursor` verbatim to walk pages."
        ),
    )
    status: Optional[str] = Field(
        default=None,
        description=(
            "Optional status filter. Valid values include 'active', 'draft' "
            "and 'archived'. Omit to list all properties."
        ),
    )


class RepullListProperties(RepullBaseTool):
    """List properties (rentals) in the authenticated Repull workspace."""

    name: str = "repull_list_properties"
    description: str = (
        "List vacation-rental properties owned by the current Repull workspace. "
        "Use this when the user asks about their portfolio, a property catalog, "
        "or wants to find a property id before calling another tool. Returns a "
        "JSON page with `data` (an array of properties) and `pagination` "
        "metadata. Pass `cursor` to walk subsequent pages."
    )
    args_schema: Type[BaseModel] = _ListPropertiesInput

    def _run(
        self,
        limit: int = 50,
        cursor: Optional[str] = None,
        status: Optional[str] = None,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        return self.api_wrapper.list_properties(
            limit=limit, cursor=cursor, status=status
        )
