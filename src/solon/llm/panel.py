"""The panel: blocs, profiles, seats, utility models, rotations and ``check``.

Two kinds of profile. ``slim`` and ``full`` list models per bloc (decision ). ``twelve`` lists
seats: one company, one flagship, one public name, and its own pool of readers.

``Panel`` is read from ``config/panel.toml``. Nothing here calls a model; stages use it to
choose who answers, who extracts and who judges, and ``check`` is what ``solon models check``
runs against the pricing snapshot."""

from __future__ import annotations

import hashlib
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from solon.core.config import config_dir
from solon.core.contracts.common import Bloc
from solon.core.ids import question_number
from solon.llm.snapshot import Snapshot

PANEL_FILE = "panel.toml"
REQUIRED_BLOCS: tuple[str, ...] = tuple(b.value for b in Bloc)
MIN_VENDORS_PER_BLOC = 2
READERS_PER_ANSWER = 2
SEATS = 12
SEAT_FRAMINGS = ("neutral", "a", "b")


class PanelError(ValueError):
    """``panel.toml`` is missing, unreadable or structurally wrong."""


def vendor_of(model_id: str) -> str:
    return model_id.split("/", 1)[0]


@dataclass(frozen=True)
class BlocSpec:
    name: str
    vendors: tuple[str, ...]
    single_vendor_ok: bool = False
    concentration_note: str = ""


@dataclass(frozen=True)
class SeatSpec:
    """One company at the table: its public name (``Claude``) and the exact model that answers."""

    name: str
    company: str
    model: str


@dataclass(frozen=True)
class ProfileSpec:
    name: str
    framings: tuple[str, ...]
    samples: int
    models: tuple[str, ...]
    min_models: Mapping[str, int]
    seats: tuple[SeatSpec, ...] = ()
    readers: tuple[str, ...] = ()
    """The pool the two readers of an answer come from (seat profiles only)."""
    halves: bool = False

    @property
    def calls_per_model(self) -> int:
        """``halves``: a model gets one of the two leaning wordings, not both."""
        return (len(self.framings) - self.halves) * self.samples

    @property
    def answer_count(self) -> int:
        return len(self.models) * self.calls_per_model


@dataclass(frozen=True)
class Panel:
    version: int
    snapshot_file: str
    blocs: Mapping[str, BlocSpec]
    profiles: Mapping[str, ProfileSpec]
    utility: Mapping[str, str]
    extractor_cycle: tuple[str, ...]
    writers: tuple[str, ...]
    pick_readers: tuple[str, ...] = ()
    """The two models that note which option each answer picks (S3)."""

    # --- lookups -----------------------------------------------------------------------------

    @property
    def weights(self) -> dict[str, float]:
        """Equal weight per bloc (): 1/4 each."""
        return {name: 1 / len(self.blocs) for name in self.blocs}

    def bloc_of(self, model_id: str) -> str:
        vendor = vendor_of(model_id)
        for name, spec in self.blocs.items():
            if vendor in spec.vendors:
                return name
        raise KeyError(f"model {model_id!r} belongs to no bloc (vendor {vendor!r})")

    def profile(self, name: str) -> ProfileSpec:
        try:
            return self.profiles[name]
        except KeyError:
            raise KeyError(
                f"unknown profile {name!r}; expected one of {sorted(self.profiles)}"
            ) from None

    def models_by_bloc(self, profile: str) -> dict[str, tuple[str, ...]]:
        grouped: dict[str, list[str]] = {name: [] for name in self.blocs}
        for model_id in self.profile(profile).models:
            grouped[self.bloc_of(model_id)].append(model_id)
        return {name: tuple(models) for name, models in grouped.items()}

    # --- readers -----------------------------------------------------------------------------

    def readers_for(self, profile: str, model_id: str) -> tuple[str, ...]:
        """The two models that read an answer of ``model_id``. In a seat profile: the first two of
        its pool that are not from the company that gave the answer."""
        spec = self.profile(profile)
        if not spec.seats:
            return self.pick_readers
        others = [r for r in spec.readers if vendor_of(r) != vendor_of(model_id)]
        if len(others) < READERS_PER_ANSWER:
            raise PanelError(f"no two readers from another company for {model_id!r}")
        return tuple(others[:READERS_PER_ANSWER])

    def third_reader(self, profile: str, model_id: str) -> str | None:
        """The reader asked when the two of ``readers_for`` do not agree (seat profiles only)."""
        spec = self.profile(profile)
        others = [r for r in spec.readers if vendor_of(r) != vendor_of(model_id)]
        more = others[READERS_PER_ANSWER:]
        return more[0] if spec.seats and more else None

    # --- rotations ---------------------------------------------------------------------------

    def extractor_bloc(self, answer_bloc: str) -> str:
        """The bloc whose utility model reads an answer from ``answer_bloc``."""
        cycle = self.extractor_cycle
        return cycle[(cycle.index(answer_bloc) + 1) % len(cycle)]

    def extractor_model(self, answer_bloc: str) -> str:
        return self.utility[self.extractor_bloc(answer_bloc)]

    def judge_models(self, answer_bloc: str, count: int = 2) -> tuple[str, ...]:
        """Utility models of ``count`` other blocs, in cycle order after ``answer_bloc``."""
        cycle = self.extractor_cycle
        start = cycle.index(answer_bloc)
        others = [cycle[(start + step) % len(cycle)] for step in range(1, len(cycle))]
        return tuple(self.utility[b] for b in others[:count])

    def writer_for(self, topic_id: str) -> str:
        """The S2 writer for a topic: stable, spread evenly over the rotation by topic hash."""
        index = int(hashlib.sha256(topic_id.encode()).hexdigest()[:8], 16) % len(self.writers)
        return self.writers[index]


    # --- construction ------------------------------------------------------------------------

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> Panel:
        try:
            blocs = {
                name: BlocSpec(
                    name=name,
                    vendors=tuple(spec["vendors"]),
                    single_vendor_ok=bool(spec.get("single_vendor_ok", False)),
                    concentration_note=str(spec.get("concentration_note", "")),
                )
                for name, spec in data["blocs"].items()
            }
            profiles = {name: _profile(name, spec) for name, spec in data["profiles"].items()}
            return cls(
                version=int(data["panel"]["version"]),
                snapshot_file=str(data["panel"].get("snapshot", "models_snapshot.json")),
                blocs=blocs,
                profiles=profiles,
                utility=dict(data["utility"]),
                extractor_cycle=tuple(data["rotation"]["extractor_cycle"]),
                writers=tuple(data["rotation"]["writers"]),
                pick_readers=tuple(data.get("pick_readers", {}).get("models", ())),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise PanelError(f"malformed panel config: {type(exc).__name__}: {exc}") from exc


CHECK_EXCLUDED_VENDORS: frozenset[str] = frozenset({"mistralai"})
"""Vendors that do not check options. On 2026-12-24 the four small models judged four recorded sets
whose third option was a part of one side: claude-haiku, deepseek-v4-flash and solar-pro4 refused it
4 of 4 times, mistral-small accepted all four and doubted plain labels."""


def checkers(panel: Panel, question_id: str, writer: str) -> list[str]:
    """The utility models of the other companies. The question id says which one is asked; the next
    ones only stand in when it gives no usable reply."""
    others = [
        m
        for m in (panel.utility[b] for b in panel.extractor_cycle)
        if vendor_of(m) not in {vendor_of(writer), *CHECK_EXCLUDED_VENDORS}
    ]
    turn = question_number(question_id) % len(others)
    return [*others[turn:], *others[:turn]]


def _profile(name: str, spec: Mapping[str, Any]) -> ProfileSpec:
    seats = tuple(
        SeatSpec(name=str(s["name"]), company=str(s["company"]), model=str(s["model"]))
        for s in spec.get("seats", ())
    )
    return ProfileSpec(
        name=name,
        framings=tuple(spec["framings"]),
        halves=bool(spec.get("halves", False)),
        samples=int(spec["samples"]),
        models=tuple(s.model for s in seats) if seats else tuple(spec["models"]),
        min_models=dict(spec.get("min_models", {})),
        seats=seats,
        readers=tuple(spec.get("readers", ())),
    )


def panel_path(directory: Path | None = None) -> Path:
    return (directory or config_dir()) / PANEL_FILE


def read_panel_data(directory: Path | None = None) -> dict[str, Any]:
    path = panel_path(directory)
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError as exc:
        raise PanelError(f"missing panel config: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise PanelError(f"invalid TOML in {path}: {exc}") from exc


def load_panel(directory: Path | None = None) -> Panel:
    return Panel.from_mapping(read_panel_data(directory))


# --- check -----------------------------------------------------------------------------------


def check(panel: Panel, snapshot: Snapshot) -> list[str]:
    """Problems that make the panel unusable; an empty list means it is sound."""
    problems: list[str] = []
    problems += _check_blocs(panel)
    problems += _check_snapshot(panel, snapshot)
    for profile in panel.profiles.values():
        check_one = check_seats if profile.seats else _check_profile
        problems += check_one(panel, profile)
    problems += _check_rotations(panel)
    problems += _check_readers(panel)
    return problems


def _check_readers(panel: Panel) -> list[str]:
    """Two different readers from two vendors, neither of them a panel member."""
    readers = panel.pick_readers
    problems: list[str] = []
    if len(readers) != 2 or len({vendor_of(m) for m in readers}) != 2:
        problems.append(f"pick_readers needs two models of two vendors, got {list(readers)}")
    for name, profile in panel.profiles.items():
        both = [] if profile.seats else sorted(set(readers) & set(profile.models))
        problems += [f"pick reader {m!r} also answers in profile {name!r}" for m in both]
    return problems


def _check_blocs(panel: Panel) -> list[str]:
    problems = [
        f"bloc {b!r} is missing (need all of {list(REQUIRED_BLOCS)})"
        for b in REQUIRED_BLOCS
        if b not in panel.blocs
    ]
    problems += [f"unknown bloc {b!r}" for b in panel.blocs if b not in REQUIRED_BLOCS]
    for spec in panel.blocs.values():
        if len(set(spec.vendors)) < MIN_VENDORS_PER_BLOC and not spec.single_vendor_ok:
            problems.append(
                f"bloc {spec.name!r} has {len(set(spec.vendors))} vendor(s); need "
                f"{MIN_VENDORS_PER_BLOC} unless single_vendor_ok"
            )
    return problems


def _check_snapshot(panel: Panel, snapshot: Snapshot) -> list[str]:
    referenced = {m for p in panel.profiles.values() for m in p.models}
    referenced |= {m for p in panel.profiles.values() for m in p.readers}
    referenced |= set(panel.utility.values()) | set(panel.writers) | set(panel.pick_readers)
    return [
        f"model {m!r} is not in the snapshot" for m in sorted(referenced) if not snapshot.has(m)
    ]


def check_seats(panel: Panel, profile: ProfileSpec) -> list[str]:
    """One company, one seat; every wording once; and nobody reads or scores its own company."""
    label = f"profile {profile.name!r}"
    problems: list[str] = []
    if len(profile.seats) != SEATS:
        problems.append(f"{label}: the rule needs {SEATS} seats, not {len(profile.seats)}")
    for what, values in (
        ("company", [s.company for s in profile.seats]),
        ("name", [s.name for s in profile.seats]),
        ("vendor", [vendor_of(m) for m in profile.models]),
    ):
        twice = sorted({v for v in values if values.count(v) > 1})
        problems += [f"{label}: {what} {v!r} has more than one seat" for v in twice]
    if profile.framings != SEAT_FRAMINGS or profile.samples != 1:
        problems.append(f"{label}: seats answer {list(SEAT_FRAMINGS)} once each")
    makers = {vendor_of(r) for r in profile.readers}
    if len(makers) <= READERS_PER_ANSWER or len(makers) != len(profile.readers):
        problems.append(f"{label}: readers must be three or more models of different companies")
    for model_id in profile.models:
        try:
            scorer = panel.extractor_model(panel.bloc_of(model_id))
            readers = panel.readers_for(profile.name, model_id)
        except (KeyError, ValueError) as exc:  # a broken rotation is reported on its own too
            problems.append(f"{label}: {exc.args[0]}")
            continue
        if vendor_of(model_id) in {vendor_of(m) for m in (scorer, *readers)}:
            problems.append(f"{label}: {model_id!r} would be read by its own company")
    return problems


def _check_profile(panel: Panel, profile: ProfileSpec) -> list[str]:
    problems: list[str] = []
    label = f"profile {profile.name!r}"
    by_bloc: dict[str, list[str]] = {name: [] for name in panel.blocs}
    for model_id in profile.models:
        try:
            by_bloc[panel.bloc_of(model_id)].append(model_id)
        except KeyError:
            problems.append(f"{label}: {model_id!r} belongs to no bloc")
    for name, models in by_bloc.items():
        spec = panel.blocs[name]
        vendors = [vendor_of(m) for m in models]
        if len(set(vendors)) < MIN_VENDORS_PER_BLOC and not spec.single_vendor_ok:
            problems.append(
                f"{label}: bloc {name!r} has {len(set(vendors))} vendor(s) among its models"
            )
        if not spec.single_vendor_ok and len(vendors) != len(set(vendors)):
            problems.append(f"{label}: bloc {name!r} has more than one model per vendor")
        minimum = profile.min_models.get(name, 1)
        if len(models) < minimum:
            problems.append(f"{label}: bloc {name!r} has {len(models)} model(s), min {minimum}")
    return problems


def _check_rotations(panel: Panel) -> list[str]:
    problems: list[str] = []
    required = set(REQUIRED_BLOCS)
    if sorted(panel.extractor_cycle) != sorted(required):
        problems.append(
            f"extractor_cycle must list each bloc once, got {list(panel.extractor_cycle)}"
        )
    missing = required - set(panel.utility)
    problems += [f"utility model missing for bloc {b!r}" for b in sorted(missing)]
    for name, model_id in panel.utility.items():
        spec = panel.blocs.get(name)
        if spec is not None and vendor_of(model_id) not in spec.vendors:
            problems.append(f"utility model {model_id!r} is not a vendor of bloc {name!r}")
    writer_blocs = set()
    for model_id in panel.writers:
        try:
            writer_blocs.add(panel.bloc_of(model_id))
        except KeyError:
            problems.append(f"writer {model_id!r} belongs to no bloc")
    problems += [
        f"writer rotation does not cover bloc {b!r}" for b in sorted(required - writer_blocs)
    ]
    return problems
