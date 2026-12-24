"""Evidence sources: scholarly papers (OpenAlex, Crossref, S2, PubMed) and statistics ()."""

from __future__ import annotations

import httpx

from solon.core.config import env
from solon.evidence.base import PaperSource
from solon.evidence.sources.campbell import CampbellSource
from solon.evidence.sources.crossref import CrossrefSource
from solon.evidence.sources.datacommons import DataCommonsSource
from solon.evidence.sources.europepmc import EuropePMCSource
from solon.evidence.sources.eurostat import EurostatSource
from solon.evidence.sources.oecd import OECDSource
from solon.evidence.sources.openalex import OpenAlexSource
from solon.evidence.sources.owid import OwidSource
from solon.evidence.sources.pubmed import PubMedSource
from solon.evidence.sources.semantic_scholar import SemanticScholarSource
from solon.evidence.sources.worldbank import WorldBankDocumentSource, WorldBankSource
from solon.evidence.stats import HttpStatSource, StatSource

PAPER_SOURCES: tuple[type[PaperSource], ...] = (
    OpenAlexSource,
    CrossrefSource,
    SemanticScholarSource,
    PubMedSource,
    EuropePMCSource,
    CampbellSource,
)

STAT_SOURCES: tuple[type[StatSource], ...] = (
    WorldBankSource,
    OwidSource,
    DataCommonsSource,
    OECDSource,
    EurostatSource,
)


def default_paper_sources(
    client: httpx.Client | None = None,
    *,
    semantic_scholar: bool = False,
    europepmc: bool = False,
    campbell: bool = False,
) -> list[PaperSource]:
    """OpenAlex, Crossref and PubMed, plus Semantic Scholar only when switched on AND keyed.

    Optional keys are read from the environment by name: ``OPENALEX_API_KEY``, ``NCBI_API_KEY``,
    ``S2_API_KEY``. No contact e-mail is sent anywhere. Semantic Scholar's API licence is
    non-commercial, so ``semantic_scholar`` comes from ``[s1_evidence]`` in gates.toml (default
    off) and a missing ``S2_API_KEY`` keeps it out. Pass one ``client`` to share a connection
    pool, or a test transport.

    ``europepmc`` and ``campbell`` (``[s1_evidence]``, default off) add Europe PMC and the Campbell
    Collaboration reviews; both answer only synthesis queries (``types`` set) and are merged with
    the others by ``dedupe_papers`` (DOI, then normalised title).
    """
    sources: list[PaperSource] = [
        OpenAlexSource(client, api_key=env("OPENALEX_API_KEY")),
        CrossrefSource(client),
    ]
    s2_key = env("S2_API_KEY") or env("S2_API_KEY_0")  # _0: legacy name, still accepted
    if semantic_scholar and s2_key:
        sources.append(SemanticScholarSource(client, api_key=s2_key))
    sources.append(PubMedSource(client, api_key=env("NCBI_API_KEY")))
    # synthesis track (``types`` set): keyless, CC licensed; off by default, so no request moves
    if europepmc:
        sources.append(EuropePMCSource(client))
    if campbell:
        sources.append(CampbellSource(client))
    return sources


def default_stat_sources(
    client: httpx.Client | None = None, *, eurostat: bool = True
) -> list[StatSource]:
    """World Bank, OWID, Data Commons, OECD and (unless ``eurostat`` is off) Eurostat.

    ``eurostat`` comes from ``[s1_evidence]`` in gates.toml (default on); its data is EU-only and
    reusable under ``CC BY 4.0 (Eurostat)``. ``DC_API_KEY`` is read by name when first needed.

    Pass one ``client`` to share a connection pool, or a test transport, for the two HTTP sources.
    OWID and Data Commons go through their libraries and are replaced in tests via their
    ``backend`` / ``client`` arguments.
    """
    sources: list[StatSource] = [
        WorldBankSource(client),
        OwidSource(),
        DataCommonsSource(),
        OECDSource(client),
    ]
    if eurostat:
        sources.append(EurostatSource(client))
    return sources


__all__ = [
    "PAPER_SOURCES",
    "STAT_SOURCES",
    "CampbellSource",
    "CrossrefSource",
    "DataCommonsSource",
    "EuropePMCSource",
    "EurostatSource",
    "HttpStatSource",
    "OECDSource",
    "OpenAlexSource",
    "OwidSource",
    "PubMedSource",
    "SemanticScholarSource",
    "WorldBankDocumentSource",
    "WorldBankSource",
    "default_paper_sources",
    "default_stat_sources",
]
