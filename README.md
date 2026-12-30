# Ask Solon: how the answers are made

Solon asks twelve AIs the same policy question and counts what they pick. This repository holds the
part that asks and counts, so you can check the results. The code that makes the videos is not here.

Claude, made by Anthropic, helped write this code, is one of the twelve AIs, and is one of the
readers. In all three runs of 2026-12-23 a smaller Claude model (Claude Haiku) also:

- alone chose the outcomes to study and wrote the claims that the evidence was tested against;
- together with models of other companies, judged whether the question was neutral, screened
  sources and graded the evidence;
- scored 2 answers per run.

In two of the three runs it wrote search queries and summarised cases, and in one it ran the party
check. Each record page has a table, "Who did which step".

For the two questions from the news of 2026-12-23 (petrol cars, under-16s), Claude, working in Claude
Code, also searched the news and wrote the facts that every AI got. No AI of another company
checked them, and we cannot show that a person did. The table does not show this step; a dated note
in each of the two records does, with the sources.

For questions asked from 2026-12-24, models of OpenAI and DeepSeek name the arguments of each side
and a Claude model says which are the same. If one of them gives no usable reply, a small model of
another company stands in, and the record says who. Claude Haiku or a DeepSeek model, picked by the
question id, writes what to search for each argument; no second model checks that. The further
search queries are written by one company and checked by another. Claude Haiku always
has at least 2 of the 11 roles shared out in preparing the evidence, and at most 4. For a question
from the news, Claude still searches the news and writes the facts, unless the sheet names another
writer. From 2026-12-24 AIs of other companies can check those facts against the source pages before
the question is posted (`scripts/news_check.py`); the announcement says whether that was done, and
names them. A sheet without a check is announced as unchecked. A check cannot tell whether a source
is right. `docs/methodology.md`, section 1, has the roles, the limits and when a question stops.

In an asking every AI gets the same evidence and the same rule (by design, only the order of the
options, with it the order of the sides in the evidence, and in round 2 the wording differ), and you
can check that here.

## The method changed after these records

**2026-12-24.** The three records of 2026-12-23 were asked with the older method. They stay as
they were asked: we only add dated notes beside them. Questions asked from now on use the newer
method. Its evidence starts from the arguments that AIs say the supporters of each side make.
Reasons of principle are shown as such, not as something studies tested. The sides take turns in
being read first. A study counts for an argument only when the AIs reading it say it measured that
argument or something close, which counts for less. A search that failed is not shown as "no study
was found". New questions have no list of country cases (since 2026-12-25). A case for a side that
sounds surer than its studies is written again; one that still does after two tries goes on and is
marked in the record. Since 2026-12-25 the AIs that read the studies compare them with the
argument's own words, and we measure how often they are right. A text for a side that still leaves
out one of its arguments or adds a fact stops the question. These are rules that AIs apply, with
some checks by code: they can still be wrong. `docs/methodology.md` has the details.

## What is here

- `records/`: one folder per question, with every answer in full, what each reader read in it, the
  counts and the ruling.
- `src/solon/`: the code for the question wording (S0), the evidence (S1), the two positions (S2),
  asking the AIs (S3), counting (S4) and the ruling (S5), with their prompts and settings.
- `docs/methodology.md`: the rules, and when they changed.
- `questions/`: questions posted before they were asked.

The records of 2026-12-23 are **examples from a first round of tests**. Those of 2026-12-25 and
2026-12-29 are the first questions of the newer method, all posted on 2026-12-25.
Those of 2026-12-30 were announced in `questions/` and asked on that same day.

| Question | Ruling | Asked |
|---|---|---|
| [Should every adult get a basic income from the state?](records/2026-12-23-basic-income/README.md) | no ruling | 2026-12-23 |
| [Should the EU end sales of new petrol cars in 2035 or allow some?](records/2026-12-23-petrol-cars/README.md) | End new petrol car sales | 2026-12-23 |
| [Should social media accounts be banned for children under 16?](records/2026-12-23-under-16s/README.md) | no ruling | 2026-12-23 |
| [Should companies pay a tax when AI replaces workers?](records/2026-12-25-ai-tax/README.md) | no ruling | 2026-12-25 |
| [Should every country offer its people a digital ID on their phone?](records/2026-12-25-digital-id/README.md) | Do not offer it | 2026-12-25 |
| [Should police use live face recognition in public?](records/2026-12-25-face-recognition/README.md) | Do not use it | 2026-12-25 |
| [Should the retirement age go up?](records/2026-12-25-retirement-age/README.md) | Keep it | 2026-12-25 |
| [Should shops be banned from ever selling tobacco to anyone born after 2008?](records/2026-12-25-tobacco-born-after-2008/README.md) | Ban sales | 2026-12-25 |
| [Should governments give parents extra money for having more children?](records/2026-12-29-baby-money/README.md) | Give extra money | 2026-12-29 |
| [Should very rich people pay a yearly tax on their wealth?](records/2026-12-29-wealth-tax/README.md) | Pay the tax | 2026-12-29 |
| [Should AI companies pay artists when they use their work to train AI?](records/2026-12-30-ai-artists/README.md) | Pay artists | 2026-12-30 |
| [Should AI friends be banned for children?](records/2026-12-30-ai-friends-ban/README.md) | Do not ban them | 2026-12-30 |
| [Should young people have to serve their country for a year?](records/2026-12-30-national-service/README.md) | Do not require service | 2026-12-30 |
| [Should countries build more nuclear power plants?](records/2026-12-30-nuclear-plants/README.md) | Do not build more | 2026-12-30 |
| [Should everyone be an organ donor unless they say no?](records/2026-12-30-organ-donor/README.md) | Do not presume consent | 2026-12-30 |
| [Should a four-day working week become law?](records/2026-12-30-short-week/README.md) | Do not make it law | 2026-12-30 |

"Ruling" is what the rule in `docs/methodology.md` gives: "no ruling" means the twelve AIs did not
meet it, for example because the two rounds did not pick the same choice. It is an answer of AIs,
not of Solon or of us. A question that is posted and has no record
here is in `questions/`: `python verify.py` names it as announced, not yet finished.
The evidence of the questions posted on 2026-12-25 was prepared more than once before they were posted:
`docs/methodology.md`, section 5, says how often.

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

A question asked again keeps its first answers in the record, under `earlier_results`.

Each question is posted in `questions/` before any of the twelve AIs is asked for its answer
(other AIs prepare the question first): the full text each wording is sent as, the choices, the
evidence, the news and the rule. `verify.py` compares that text with the text in the record; only
the order of the choices may differ (and with it the order of the sides in the evidence), and paper abstracts are left out of both. The three first
examples were asked before we began this.

**When was it posted?** A commit date alone proves nothing, because our own computer sets it. The
time GitHub received the push is shown on the public activity page,
https://github.com/ask-solon/ask-solon/activity. A question's folder may also get an `archive.txt`
with the address of a copy at web.archive.org; `verify.py` checks only the form of that address. We
will save each posted question there and put the address in that file.

A question we announce and do not finish stays listed, and we add a note with the reason.
`python verify.py` without a folder lists the announced questions that are not finished. We do not
change published records or announcements, and correct them only by a new dated note.

Since 2026-12-24 a GitHub ruleset locks `main`: it cannot be rewritten or deleted, and nobody can
bypass it (https://github.com/ask-solon/ask-solon/rules). It does not stop everything: the owner of
the organisation could switch the rule off, or delete the repository. It also does not stop a new
commit that changes a file. The copy at web.archive.org is kept by the Internet Archive, not by us.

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

From outside, nobody can check the following.

- Whether we asked the AIs in private before we announced a question.
- Whether we asked an announced question more often and kept one asking.
- Whether we left a question out by not announcing it at all.

What we do about it: our export stops when our call log holds an answer that the record does not
show, or when an asking is older than our check that the announcement was on GitHub. We run these
checks ourselves and could get around them, for example by cutting lines from our own log. So they
do not prove the three points above.

`verify.py` also cannot catch what we changed before we published a record:

- earlier results, a note about an answer that was asked again, or a reply that did not count,
  left out;
- a pick changed together with its readings and the counts, an answer rewritten with its hash and
  quotes, an answer marked as failed with new counts, or two AIs' answers swapped;
- changed dates, labels, scores or settings, or a record made up from nothing.

For an announced question it does catch another question, choice, rule or sent text. A change after
publishing fails `verify.py` in a full clone. While the lock on `main` is on, the history cannot be
rewritten; if we switched it off and did so, the activity page would show a force push.

Also good to know:

- AIs answer differently each time. A new run can give other numbers or another ruling.
- The abstracts are left out, so you cannot check the hash of the exact text we sent.
- The runs behind the three first records did not store which private code asked. What we know from
  our git history and logs is in one line on each record's page; for the first askings it is not
  known. `public_source_sha256` in a record is the hash of the public source at export, which may be
  newer than the code that asked.

## Tests

    uv sync --frozen
    uv run pytest

## Licence

Code: MIT, see `LICENSE`. Records: CC BY 4.0, see `records/LICENSE`.
The name Solon, the characters, voices and videos are not part of the licence.
