"""``CaseEntry``: one country case as a model writes it (``s1_cases``, ``s1_cases_check``)."""

from __future__ import annotations

import re
from typing import Any

from pydantic import ConfigDict, Field, field_validator

from solon.core.contracts.s01_evidence import CaseOutcome
from solon.core.contracts.topic import Iso3
from solon.core.ids import PackId
from solon.evidence.case_rules import in_force_year
from solon.evidence.sources.owid_countries import iso3_for
from solon.llm.judging import Reply

COUNTRY_ALIASES = {
    "uk": "GBR",
    "u.k.": "GBR",
    "britain": "GBR",
    "great britain": "GBR",
    "england": "GBR",
    "usa": "USA",
    "u.s.": "USA",
    "us": "USA",
    "united states of america": "USA",
    "america": "USA",
    "south korea": "KOR",
    "republic of korea": "KOR",
    "korea": "KOR",
    "russian federation": "RUS",
    "the netherlands": "NLD",
    "holland": "NLD",
    "czech republic": "CZE",
    "uae": "ARE",
}
"""Names a model gives for a country that ``iso3_for`` does not know."""


def normalize_country(value: object) -> object:
    """A country name to its ISO3 code; an ISO3 code or anything unknown is returned unchanged."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if len(text) == 3 and text.isalpha():
        return text.upper()
    return iso3_for(text) or COUNTRY_ALIASES.get(text.lower(), text)


def _require_option_keys(schema: dict[str, Any]) -> None:
    """D34b: the schema sent to the model requires both keys; parsing still tolerates omission."""
    required = schema.setdefault("required", [])
    required.extend(k for k in ("policy_option", "supports") if k not in required)


class CaseEntry(Reply):
    model_config = ConfigDict(frozen=True, json_schema_extra=_require_option_keys)

    country: Iso3
    un_region: str
    period: str
    policy: str = ""
    """The name of the enacted measure; a case without it is dropped."""
    enacted_year: int | None = Field(default=None, ge=1800, le=2100)
    """The year the measure took effect; unknown when null (D34b: not "not enacted")."""
    outcome: CaseOutcome
    outcome_summary: str
    evidence_ids: tuple[PackId, ...] = Field(min_length=1)
    policy_option: str | None = None
    """The option id the enacted measure belongs to, when it is one of the options."""
    supports: str | None = None
    supports_reason: str = ""
    status: str = "unknown"
    """(prompt v6): in_force, enjoined, struck_down, repealed, not_yet_in_force or unknown. An
    older reply without it is "unknown"."""
    instrument: str = "unknown"
    """law, regulation, court_order, guideline, voluntary_code, proposal or unknown."""
    key_parameter: str = ""
    """The measure's defining parameter (an age, flat or tiered, the cap type)."""
    in_force_from: int | None = None
    in_force_until: int | None = None

    @field_validator("status", "instrument", mode="before")
    @classmethod
    def _token(cls, value: object) -> str:
        if not isinstance(value, str) or not value.strip():
            return "unknown"
        return re.sub(r"[\s-]+", "_", value.strip().lower())

    @field_validator("key_parameter", mode="before")
    @classmethod
    def _text(cls, value: object) -> str:
        return value.strip() if isinstance(value, str) else ""

    @field_validator("in_force_from", "in_force_until", mode="before")
    @classmethod
    def _year(cls, value: object) -> int | None:
        return in_force_year(value)

    @field_validator("country", mode="before")
    @classmethod
    def _iso3(cls, value: object) -> object:
        return normalize_country(value)

    @property
    def enacted(self) -> bool:
        """Named measure. A missing year is unknown, not "not enacted" (D34b)."""
        return bool(self.policy.strip())
