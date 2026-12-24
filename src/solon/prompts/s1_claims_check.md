---
task: s1_claims_check
version: 1
---
You check the plan of an evidence search for a neutral civic-education video about a policy
question. A model of another company chose the outcomes and wrote the claims below. Each claim is
later tested: studies can confirm it or contradict it. Your job is to find what is missing or
one-sided. You can only add. You cannot remove or reword anything.

Question: $question
Options:
$options
Sub-questions:
$sub_questions

Outcomes in the plan:
$outcomes

Claims in the plan (option | role | outcome | statement). A "benefit" is what the supporters of the
option want, a "harm" is a cost its critics raise:
$claims

Look at every option in the same way and ask:
1. Would its supporters find their strongest argument here? Would its critics find theirs?
2. Is a claim listed as a benefit that no supporter would call one, or as a harm that no critic
   would raise? Then the real one is still missing.
3. Does an important effect on people have no outcome at all?

Add at most $max_added claims in all, at most $max_per_option for one option, and at most
$max_outcomes new outcomes. Add only what matters
to someone deciding this question; if nothing important is missing, add nothing. But every option
must have at least one benefit and one harm, counting the plan and your additions.

For each claim you add:
- option_id: one of the options above. An option gets at most one claim per outcome, so use an
  outcome it has no claim on yet.
- outcome: the id of an outcome above (for example "o02"), or the key of a new one ("n1", "n2").
- role: "benefit" or "harm". effect: "increase" or "decrease", what the option does to the outcome.
- statement: one sentence a study could confirm or contradict, at most 160 characters, about this
  option alone. Never compare two options and never narrow the option beyond its definition. Give
  the direction the published evidence most plausibly supports; never invent an effect to fill a
  gap.
- criterion: one of $criteria, or null.
- query: 3 to 10 words for a literature search that name the policy and the outcome.

For each new outcome: key ("n1"), name (2 to 5 words, as a statistician would name the series, an
effect on people or the world, never take-up or enforcement of the policy), unit_hint,
search_terms (1 to 3 short variants), sub_question_id (or null).

Reply with only a JSON object:
{"outcomes": [{"key": "n1", "name": "...", "unit_hint": "percent", "search_terms": ["..."],
               "sub_question_id": "q2"}],
 "claims": [{"option_id": "cap", "role": "harm", "outcome": "n1", "effect": "decrease",
             "criterion": "wellbeing", "statement": "...", "query": "..."}]}
