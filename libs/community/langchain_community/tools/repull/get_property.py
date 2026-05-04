"""Fetch a single Repull property by id."""

from __future__ import annotations

from typing import Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from pydantic import BaseModel, Field

from langchain_community.tools.repull.base import RepullBaseTool


class _GetPropertyInput(BaseModel):
    """Input schema for ``RepullGetProperty``."""

    property_id: int = Field(
        ...,
        description="Numeric id of the property to fetch (e.g. 4118).",
    )


class RepullGetProperty(RepullBaseTool):
    """Fetch the full record for a single Repull property by id."""

    name: str = "repull_get_property"
    description: str = (
        "Fetch the full record for a single vacation-rental property by id. "
        "Use this after `repull_list_properties` to drill into one listing's "
        "address, bed/bath count, amenities, photos, and channel mapping. "
        "Returns a JSON object."
    )
    args_schema: Type[BaseModel] = _GetPropertyInput

    def _run(
        self,
        property_id: int,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        return self.api_wrapper.get_property(property_id=property_id)
