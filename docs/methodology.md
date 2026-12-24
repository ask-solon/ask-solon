# Methodology: how an answer is made

Solon does not know the answer. It counts what twelve AIs from rival companies pick, checks the
count in two more ways, and says so when they do not line up. The code is `src/solon/panel/`; the
numbers are in `config/gates.toml`, `config/weights_v1.toml` and `config/panel.toml`.

## 1. What is asked

**Who.** One company has one seat, filled by the model that is, in our judgement on 2026-12-22, the strongest it sells. The exact model
ids are in each record and in `config/panel.toml` (profile `twelve`).

**Evidence.** Every call holds the same evidence pack and the same options. An option beyond the
two core ones that has fewer than 2 pieces of evidence is dropped before the AIs are asked, and the
record says why.

**Who prepares the evidence.** Small models of several companies search, screen, grade and summarise
it before any of the twelve AIs is asked.

For the three first records (asked before 2026-12-24) one small Claude model (Claude Haiku) alone
chose the outcomes to study and wrote every claim the evidence was tested against, and in two of the
three it also wrote the search queries and summarised the cases. Claude is one of the twelve. Those
records keep the evidence they were asked with.

From 2026-12-24 one company writes and another checks each of these three steps, and code settles
the rest:

| Step | What the checker does | The fixed rule |
|---|---|---|
| Outcomes and claims | Names what is missing or one-sided, for every option alike. | It can add, never remove or reword. At most 4 claims, at most 2 of them for one option, and at most 2 new outcomes: first a side an option lacks, then the options in turn, where a filled side counts as a turn. What the two differ on stays in, and the studies confirm or contradict it. |
| Search queries | The same. | It can add, never remove. At most 6, first a direction an option lacks, then the options in turn, on top of the normal limit. |
| Cases from other places | Reads every case itself, and may name 2 more, which the writer's company then reads. | A case counts only as both read it. One finds the summary wrong or slanted: it is left out. They read the result differently: it is "unclear" when one of them says so, else "mixed", and it supports no option. They differ on the option: it supports none. |

**Both sides, always.** After the check every option must have at least one claim for it (a benefit)
and one against it (a harm), and a query in both directions. If not, the checker is asked again, then
a third company. The question stops before any of the twelve AIs is asked if a side is still missing, if the claim
writer gives no usable reply (nobody stands in for it), or if no checker gives a usable reply on the
claims or the queries. Without a usable second reading there are no cases, for any option.

**Who does what is not our choice.** The claim writer is Claude Haiku (Anthropic) or a DeepSeek
model. The sha256 of the question id, without its date, picks one of the two and shares out the other
roles (`src/solon/evidence/prep.py` has the table). So asking again on another day changes nothing,
the company that wrote the claims does not screen sources (only as a stand-in after a refused call),
and no company has more than 4 of the 14 roles (5 of 17 when the three stand-ins for a checker
count too) and none does the first writing or reading in more than 2 of the 5 steps.

**Two companies are kept out of a step, after tests.** Upstage neither writes nor checks claims: on
2026-12-24 we let its model and DeepSeek's write claims for two questions, two tries each. DeepSeek
gave usable plans 4 of 4 times, three of them with small faults. Upstage failed 4 of 4: it put two claims of one option on the same outcome, and
did it again when told. Mistral does not write claims or grade: its replies failed our tests of
2026-11-14 and 2026-11-17. It may check claims: a checker only adds single claims, and code drops one
that compares options or measures take-up, the faults seen then.

**What this does not solve.** The two companies can share a blind spot. The checker sees the writer's
list, so it may follow it. The options and sub-questions come from the step that words the question,
where one model writes them. Each record has a table of who did which step.

**Settings.** Temperature, answer length and reasoning effort are in each record, per answer. Most
AIs answer at low reasoning effort, so this is not the most each model can do.

**Two rounds.** Round 1: every AI gets the neutral wording. Round 2, in other words: six AIs get
wording A, which leads with one side, and six get wording B, which leads with the other. 24 answers.

**Order.** The options are listed in a different order from call to call, and the order an AI saw is
stored with its answer. The claims in the evidence pack keep one order.

**News.** A question from the news may carry a dated fact sheet. Claude, made by Anthropic and one of
the twelve AIs, working in Claude Code, searches the news and writes it; a sheet's `written_by` says
who wrote it when it is given. Every fact names its sources. Code checks the form of the sheet, not
whether the facts are right. No AI of another company checks them, and we do not claim that a person
did. Every AI gets the same text, without the names of the outlets. From 2026-12-24 the sheet and its
sources are in the announcement, before any of the twelve AIs is asked. Only the two lines spoken in
the video are left out; no AI gets them. In the petrol cars and under-16s records the hash of the
sheet still includes them, so you cannot recompute it.

**Code.** From 2026-12-24 a run stores the git commit that asked, and whether it had uncommitted
changes.

## 2. What an answer picks

A reply counts only if the model ended it by itself and it has text. A reply that was cut off at
our length limit or came back empty is asked once more, with a larger limit, usually at another
provider. If that also fails, the slot counts as no answer. Every reply that did not count is in the
record, with its time, the reason and its text if it had any. Refusals by a provider are listed too.

Two AIs from two other companies read each answer. No AI reads or scores an answer from its own
company. Each reader notes the option the answer picks, or that it cannot choose, and copies the
words that show it. Code checks that those words are in the answer, character for character. When
the two differ, a third reader is asked and two of three decide. If no two agree, the answer counts
as one without a choice.

A reply that fails or comes back empty can be asked again; only that one is asked, and the answers
already given stay word for word.

A further model from another region scores each answer on five criteria, from -2 to +2.

## 3. The rule

Usable answers are all answers that came back; "cannot choose" counts as one. There is a ruling only
if all three hold for one option:

1. **Majority.** It is picked in more than half of all usable answers.
2. **Both rounds.** It alone is the most picked option in round 1 and in round 2.
3. **Criteria.** It has the highest value score.

**Floor.** Each round needs usable answers from more than half of the seats, and there must be at
least 16 in all. Below that there is no result.

**Who speaks in a video.** Code, never a model, chooses which AI speaks for a side: an AI that
picked it, from another company than the other speakers and from another country where one exists,
and in longer videos the one whose own main reason is written most plainly, with a draw from the run
id for ties. Every quote shown on the screen is taken word for word from that AI's answer, which is
in the record of the question. GPT-6.1 Terra (OpenAI) writes the short spoken versions of the
answers, and knows the result when it does. Code writes the lines with the counts and the results.
The record pages mention a call for "choosing who speaks". It belongs to an older form of the video;
it does not choose which AI is quoted.

## 4. The value score

Each company's score per criterion is the mean over its answers. The score of an option is the mean
over the companies, weighted by criterion (wellbeing .30, fairness .20, rights .20, sustainability
.15, evidence and reversibility .15) and multiplied by the quality of the evidence (high 1.0,
moderate 0.9, low 0.75, very low 0.6). The weights are a judgement, not a finding.

The code also reports numbers that do not decide anything: the margin, how often the leader holds
under other weights, what happens with one company or region left out, and rights an answer says an
option breaches.

## 5. Changes to the method

| Date | Change |
|---|---|
| 2026-11-02 | First version: the lead on the weighted criteria decided, by a margin of at least 0.5. |
| 2026-11-17 | The margin was lowered to 0.1. |
| 2026-12-21 | The rule became a count of the picks. The margin is only reported. |
| 2026-12-22 | Twelve companies with one seat each, three wordings, a floor of usable answers. |
| 2026-12-23 | Two rounds instead of three wordings. |
| 2026-12-23 | The instructions to the AIs changed, see below. |
| 2026-12-24 | Two companies prepare the evidence instead of one, see section 1. |
| 2026-12-24 | Every question is posted before the twelve AIs are asked, see section 9. |

When we chose the rule of 2026-12-21 we already knew how the AIs had picked on seven earlier test
questions, which are not in this repository. The rule for twelve AIs was fixed before any question
was asked with it.

## 6. Questions asked again

On 2026-12-23 some questions were asked, and then asked again with changed instructions. In the
first askings of the current records, 10 of 22 answers counted as "cannot choose". We then changed the
instructions. The new ones ask which option the AI would recommend today, on balance, and how sure it
is; "cannot choose" is allowed only when it sees no reason to prefer one. This treats all options
alike, but a narrower "cannot choose" makes a ruling more likely. So the first results are not
thrown away: they are in the record of the question, under `earlier_results`, with every answer.

## 7. What this does not show

- A panel that agrees can still be wrong. Nothing here checks the world.
- The AIs are not independent: they can share training data and habits.
- One answer per AI and round. A second run can give other counts.

## 8. Check a result

`python verify.py records/<name>` recounts a record from its answers. See the README.

## 9. Posted before asked

From 2026-12-24 a question is posted in `questions/` before any of the twelve AIs is asked for its
answer, with the full text they will be sent, and the record links to it. A question that is
announced and never finished stays listed, and we add a note. We only add to the history of this
repository; that is our promise, not a lock. A commit date alone proves nothing: the time GitHub
received the push is on https://github.com/ask-solon/ask-solon/activity.
