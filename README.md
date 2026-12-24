# Ask Solon: how the answers are made

Solon asks twelve AIs the same policy question and counts what they pick. This repository holds the
part that asks and counts, so you can check the results. The code that makes the videos is not here.

Claude, made by Anthropic, helped write this code, is one of the twelve AIs, and is one of the
readers. In all three current runs a smaller Claude model (Claude Haiku) also:

- alone chose the outcomes to study and wrote the claims that the evidence was tested against;
- together with models of other companies, judged whether the question was neutral, screened
  sources and graded the evidence;
- scored 2 answers per run.

In two of the three runs it wrote search queries and summarised cases, and in one it ran the party
check. Each record page has a table, "Who did which step".

In an asking every AI gets the same evidence and the same rule (only the order of
the options, and in round 2 the wording, differ by design), and you can check that here.

## What is here

- `records/`: one folder per question, with every answer in full, what each reader read in it, the
  counts and the ruling.
- `src/solon/`: the code for the question wording (S0), the evidence (S1), the two positions (S2),
  asking the AIs (S3), counting (S4) and the ruling (S5), with their prompts and settings.
- `docs/methodology.md`: the rules, and when they changed.
- `questions/`: questions posted before they were asked (none yet).

The current records are **examples from a first round of tests**.

## How a question is asked

Twelve AIs get the same evidence and the question twice. Round 1 uses one neutral wording. Round 2
words it two other ways: half of the AIs get one, half get the other. Two other AIs read each answer
and note which choice it picks; a third decides when they differ. A reply that was cut off at our
length limit or came back empty does not count and is asked once more; each such reply, and each
refusal by a provider, is listed in the record. There is a ruling only if one
choice is picked by more than half of the usable answers, comes first in both rounds, and also
scores highest on the criteria.

`prompt.md` in a record is the text as sent, with the paper abstracts cut and each cut marked. The
prompts are exactly as sent, so their own examples may mention topics we have not published.

The code is here to read. It does not run as a whole pipeline here, because settings for the
private parts are left out; `verify.py`, `ask.py` and the tests do run.

A question asked again keeps its first answers in the record, under `earlier_results`. A question
may also be posted in `questions/` before anyone has answered it; `verify.py` then checks that the
record matches what was posted.

## Check a result in one minute

    python verify.py records/2026-12-23-petrol-cars

No install and no key needed. It recounts both rounds and the ruling from the picks, checks that
every quote is in its answer, and checks the file hashes.

## Ask the same question yourself

    OPENROUTER_API_KEY=your-key python ask.py records/2026-12-23-petrol-cars

This calls the same models with your own key, so you pay for it. It sends the recorded temperature,
answer length, reasoning effort, seed and option order, and uses two readers from other companies
plus a third when they differ. It still differs: no abstracts, no provider price limits or routing
settings, and the models may have changed since.

## What this cannot prove

- Removing `earlier_results`, the refill note or a listed reply that did not count, and rehashing,
  passes `verify.py`.
- A posted question is matched to the run's first steps; a copy of those steps would also match, and
  we write the date ourselves.
- We choose which questions to publish. You cannot see the ones we did not publish.
- AIs answer differently each time. A new run can give other numbers or another ruling.
- The hashes show that a record is consistent. They do not prove when it was made, or that we did
  not ask more often and keep one result.
- `verify.py` cannot catch edits that are made consistently and rehashed: a pick changed together
  with its readings and the counts; an answer rewritten with its hash and quotes; an answer marked
  as failed with new counts; two AIs' answers swapped; changed dates, labels, prompts, scores or
  settings; or a record made up from nothing. Only the git history, with the times we pushed, shows
  later changes.
- You cannot replay our calls: the abstracts are left out, so the hash of the exact text we sent
  cannot be checked by you.
- The runs behind the current records did not store which private code asked. What we know from
  our git history and logs is in one line on each record's page; for the first askings it is not known.
  `public_source_sha256` in a record is the hash of the public source at export, which may be newer
  than the code that asked.

## Tests

    uv sync --frozen
    uv run pytest

## Licence

Code: MIT, see `LICENSE`. Records: CC BY 4.0, see `records/LICENSE`.
The name Solon, the characters, voices and videos are not part of the licence.
