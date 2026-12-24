
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

Handler = Callable[[Mapping[str, Any]], Any]


class AdapterError(RuntimeError):
    """An adapter could not do what was asked (bad input, missing key, vendor error)."""
