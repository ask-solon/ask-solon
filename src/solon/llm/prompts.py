"""Prompt templates: ``src/solon/prompts/<stage>_<task>.md`` with a small front matter.

```
---
task: s0_draft
version: 2
---
Body, a ``string.Template`` using ``$name`` or ``${name}``.
```

Rendering is strict: a placeholder with no value is an error. Each render yields the
``PromptRef`` the manifest records (template and rendered hashes), so a stage's exact prompt is
auditable without storing it twice.
"""

from __future__ import annotations

import string
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from solon.core.contracts.manifest import PromptRef
from solon.core.hashing import bytes_sha256
from solon.llm.fence import FENCED_VARS, NOTICE, fence

PROMPT_DIR = Path(__file__).resolve().parents[1] / "prompts"
FENCE = "---"


class PromptError(ValueError):
    """A prompt file is missing or malformed, or a placeholder has no value."""


@dataclass(frozen=True)
class RenderedPrompt:
    text: str
    task: str
    ref: PromptRef


@dataclass(frozen=True)
class PromptTemplate:
    prompt_id: str
    task: str
    version: str
    body: str

    @property
    def template_sha256(self) -> str:
        return bytes_sha256(self.body.encode("utf-8"))

    def placeholders(self) -> frozenset[str]:
        found = string.Template(self.body).get_identifiers()
        return frozenset(found)

    def render(self, values: Mapping[str, object] | None = None) -> RenderedPrompt:
        data = {k: str(v) for k, v in (values or {}).items()}
        wanted = self.placeholders() & FENCED_VARS  # F4: outside text is quoted, not obeyed
        data = {k: fence(k, v) if k in wanted else v for k, v in data.items()}
        try:
            text = string.Template(self.body).substitute(data)
            if wanted:
                text = f"{NOTICE}\n\n{text}"
        except KeyError as exc:
            raise PromptError(f"{self.prompt_id}: no value for placeholder {exc}") from exc
        except ValueError as exc:
            raise PromptError(f"{self.prompt_id}: bad placeholder syntax: {exc}") from exc
        ref = PromptRef(
            prompt_id=self.prompt_id,
            version=self.version,
            template_sha256=self.template_sha256,
            rendered_sha256=bytes_sha256(text.encode("utf-8")),
        )
        return RenderedPrompt(text=text, task=self.task, ref=ref)


PLAIN_RULE = """ Use plain words without
  exaggeration, the same for every side: say that something helps or harms, never that it does so
  beyond measure."""
"""For the texts that speak for a side: its arguments (S1) and its case (S2)."""


def parse_prompt(prompt_id: str, raw: str) -> PromptTemplate:
    lines = raw.splitlines()
    if not lines or lines[0].strip() != FENCE:
        raise PromptError(f"{prompt_id}: missing front matter (--- ... ---)")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == FENCE)
    except StopIteration:
        raise PromptError(f"{prompt_id}: front matter is not closed") from None
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise PromptError(f"{prompt_id}: bad front matter line {line!r}")
        meta[key.strip()] = value.strip()
    for required in ("task", "version"):
        if not meta.get(required):
            raise PromptError(f"{prompt_id}: front matter lacks {required!r}")
    body = "\n".join(lines[end + 1 :]).strip("\n") + "\n"
    return PromptTemplate(prompt_id, meta["task"], meta["version"], body)


def load_prompt(prompt_id: str, directory: Path | None = None) -> PromptTemplate:
    """Load ``<directory>/<prompt_id>.md`` (default: the packaged prompts)."""
    path = (directory or PROMPT_DIR) / f"{prompt_id}.md"
    if Path(prompt_id).name != prompt_id:
        raise PromptError(f"bad prompt id {prompt_id!r}")
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise PromptError(f"missing prompt file: {path}") from exc
    return parse_prompt(prompt_id, raw)
