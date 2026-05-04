"""Base class shared by all Repull tools."""

from __future__ import annotations

from langchain_core.tools import BaseTool
from pydantic import ConfigDict, Field

from langchain_community.utilities.repull import RepullAPIWrapper


class RepullBaseTool(BaseTool):
    """Base class for Repull tools.

    Holds a shared :class:`RepullAPIWrapper` instance so the same authenticated
    client is reused across all tool invocations on a single agent.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    api_wrapper: RepullAPIWrapper = Field(default_factory=RepullAPIWrapper)
