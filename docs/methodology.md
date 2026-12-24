# Methodology: how an answer is made

Solon does not know the answer. It counts what twelve AIs from rival companies pick, checks the
count in two more ways, and says so when they do not line up. The code is `src/solon/panel/`; the
numbers are in `config/gates.toml`, `config/weights_v1.toml` and `config/panel.toml`.

## 1. What is asked

**Who.** One company has one seat, filled by the model that is, in our judgement on 2026-12-22, the strongest it sells. The exact model
ids are in each record and in `config/panel.toml` (profile `twelve`).

**Evidence.** Every call holds the same evidence pack and the same options.

**Settings.** Temperature, answer length and reasoning effort are in each record, per answer. Most
AIs answer at low reasoning effort, so this is not the most each model can do.

**Two rounds.** Round 1: every AI gets the neutral wording. Round 2, in other words: six AIs get
wording A, which leads with one side, and six get wording B, which leads with the other. 24 answers.

**Order.** The options are listed in a different order from call to call, and the order an AI saw is
stored with its answer. The claims in the evidence pack keep one order.

**News.** A question from the news may carry a dated fact sheet. Every AI gets the same text.

**Code.** From now on a run stores the git commit that asked, and whether it had uncommitted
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
in the record of the question.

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
