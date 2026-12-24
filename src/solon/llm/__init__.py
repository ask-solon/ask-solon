"""The LLM layer: client, cache, ledger, mock, panel, prompts and structured output.

Importing the package registers the ``llm`` handlers that ``solon replay --source mock|cache``
needs (``registry.register_handlers``); stages call models only through ``LLMService.call``.
"""

from solon.llm.cache import DiskCache, cache_key
from solon.llm.client import OpenRouterClient
from solon.llm.ledger import Ledger, SpendMeter
from solon.llm.mock import MockLLM
from solon.llm.panel import Panel, check, load_panel
from solon.llm.prompts import PromptTemplate, load_prompt
from solon.llm.service import LLMService, register_replay_handlers
from solon.llm.snapshot import Snapshot, load_snapshot
from solon.llm.structured import StructuredError, structured_call
from solon.llm.types import (
    BudgetExceeded,
    CostGuardRefused,
    CostOverrun,
    EmptyReplyError,
    LLMError,
    LLMRequest,
    LLMResponse,
    Message,
)

__all__ = [
    "BudgetExceeded",
    "CostGuardRefused",
    "CostOverrun",
    "DiskCache",
    "EmptyReplyError",
    "LLMError",
    "LLMRequest",
    "LLMResponse",
    "LLMService",
    "Ledger",
    "Message",
    "MockLLM",
    "OpenRouterClient",
    "Panel",
    "PromptTemplate",
    "Snapshot",
    "SpendMeter",
    "StructuredError",
    "cache_key",
    "check",
    "load_panel",
    "load_prompt",
    "load_snapshot",
    "register_replay_handlers",
    "structured_call",
]

register_replay_handlers()
