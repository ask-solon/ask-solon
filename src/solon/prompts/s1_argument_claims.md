---
task: s1_argument_claims
version: 2
---
You prepare the evidence search for a neutral civic-education video about a policy question. Below are
arguments that people really make. For each one, say what a study would have to measure to confirm it
or contradict it, and how to search for such studies. Do not judge or reword the arguments.

Question: $question
Options:
$options
Sub-questions:
$sub_questions

Arguments (id | speaks for | text):
$arguments

For every argument give:
- argument: its id.
- outcome: what a study would measure, as a statistician would name the series, 2 to 5 words. An effect
  on people or the world, never the take-up of a policy. Never a policy, person, party or country.
  No two arguments share an outcome: name for each what it says changes.$outcome_rule
- unit_hint: the unit it is usually measured in ("percent", "per 100,000", "index").
- search_terms: 1 to 3 short variants of the outcome, each a noun or a 2-word phrase.
- query: 3 to 10 words for a literature search that name the policy the argument is about and the
  outcome. Search for the effect, not for the side: a study that contradicts the argument must be
  found as easily as one that confirms it.
- sub_question_id: the sub-question whose answer such a study would help most; null only when none fits.
- criterion: one of $criteria, or null.

status_quo: the id of the option that keeps the current situation (no change, "do not", existing
arrangements stay), or null only when every option changes something.

Reply with only a JSON object:
{"status_quo": null, "claims": [{"argument": "k01", "outcome": "...", "unit_hint": "percent",
"search_terms": ["..."], "query": "...", "sub_question_id": "q1", "criterion": null}]}
