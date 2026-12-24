"""Places for a statistics lookup, in the form each source expects.

S0 names countries by ISO 3166-1 alpha-3 (``USA``) and may use ``EUU`` for the European Union.
World Bank takes those codes as they are; Data Commons wants DCIDs (``country/USA``); OWID wants
entity names (through ``owid_countries``); Eurostat maps ISO3 to its own ``geo`` codes and always
adds the EU27 aggregate last, so ``EUU`` is dropped for it; OECD matches the codes client-side.
A place a source has no form for is dropped for that source.
"""

from __future__ import annotations

from collections.abc import Sequence

from solon.evidence.sources.owid_countries import owid_name

EU = "EUU"
OWID_EU = "European Union (27)"


def geography_for(source: str, states: Sequence[str]) -> list[str]:
    """``states`` (ISO3 codes, duplicates and blanks ignored) as ``source`` expects them."""
    codes = list(dict.fromkeys(s.strip().upper() for s in states if s.strip()))
    if source == "datacommons":
        return [f"country/{c}" for c in codes if c != EU]
    if source == "owid":
        return [OWID_EU if c == EU else owid_name(c) for c in codes]
    if source == "eurostat":
        return [c for c in codes if c != EU]
    return codes
