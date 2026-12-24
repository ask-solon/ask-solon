---
task: s1_outcomes
version: 9
---
You prepare the evidence search for a neutral civic-education video about a policy question.
Official statistics measure outcomes (a price, a rate, a count), not policies, so first list what
the policy options aim to change, then anchor each option's claims on that list.

Question: $question
Options:
$options
Sub-questions:
$sub_questions

$context

Step 1, outcomes. List the measurable outcomes the options aim to change or are accused of
changing, in priority order, at most 8. The FIRST outcome is the primary outcome: the main thing
the reform options aim to change, taken from the sub-question that asks about it. Then one
outcome of each further sub-question (supply, displacement, burden by income group, health
effects), then a second outcome of a sub-question that names two (housing costs AND
displacement; consumption AND health), then the distinguishing outcomes of Step 3. An outcome
may belong to no sub-question (null) only for a distinguishing outcome or a further harm the
sub-questions do not cover (jobs, cross-border purchases). If the sub-questions or the studies above name
a specific outcome (for example depression, construction, consumption), name it rather than a
vaguer umbrella. An exposure or an input (account registrations, hours of use) is not an outcome:
measure what happens to people. Take-up, compliance or enforcement of a policy itself (permission
uptake rate, share of firms complying) is never an outcome either. For each:
- key: its id, "o01", "o02", ... in priority order.
- name: the outcome as a statistician would name the series, 2 to 5 words, for example "average
  rent level", "adolescent depression prevalence". Never a policy, a person, a party or a country.
- unit_hint: the unit it is usually measured in ("percent", "per 100,000", "index", "USD").
- search_terms: 1 to 3 short keyword variants a statistics catalogue would index, each a single
  noun or a 2-word phrase. Never repeat the long name.
- sub_question_id: the sub-question it belongs to, or null (never null for the primary outcome).

Step 2, status quo. status_quo: the id of the option that keeps the current situation (no change,
"no X"), or null when every option is a reform.

Step 3, claims. A claim is (option, outcome, role, effect against the status quo). Each option
gets at most one claim per outcome and at most $claims_per_option claims, plus one distinguishing
claim for a reform option:
- outcome: the key of one outcome from Step 1. Never describe an outcome that is not listed.
- Every reform option gets one claim per sub-question outcome, in the Step 1 order, up to
  $claims_per_option: first the primary outcome (o01, role "benefit"), then one outcome of each
  further sub-question, then the second outcome of a sub-question. Do not drop a sub-question's
  outcome to save claims: a health effect, displacement or a burden by income group is a claim.
- role: "benefit" when the option's effect on the outcome is what its supporters want, "harm"
  when it is a cost its critics raise. Every reform option has at least one harm claim on an
  outcome of a sub-question that asks about costs or harms.
- direction: the direction the option's definition and the published evidence most plausibly
  support, even when that makes the claim a harm. An outcome you must cover is not a slot to
  fill with a benefit: never invent a benefit, or a "by ..." mechanism that would turn a known
  cost into one. Right: "Broad rent caps reduce rental supply in high-pressure markets" (harm).
  Wrong: "Broad rent caps increase rental supply by retaining tenants" (an invented benefit).
- Distinguishing claims: when two reform options would claim the same outcomes (a flat and a
  tiered tax both cut consumption and both burden the poor), give EACH of them one more claim on
  something its own definition changes, on a NEW outcome the other option has no claim on and
  does not reuse an outcome the other reform already claims. A distinguishing claim names a
  measurable outcome the option is meant to change, a benefit or a harm, never a mechanism, and
  an effect on the people or the world the policy targets, never take-up, compliance or
  enforcement of the policy itself ("parental permission uptake rate" is not allowed).
  "Raises prices via pass-through" is a mechanism; "lowers SSB purchases more among high-sugar
  products" and "cuts sugar content per litre" are outcomes, as is "shifts rental demand to
  undesignated markets". It may belong to no sub-question.
- The status quo mirrors the reforms: one claim on each reform sub-question outcome, in the same
  order, up to $claims_per_option, with the opposite role. Its harm on the primary outcome
  forgoes the reforms' main benefit; its benefit on a reform's harm outcome avoids that harm.
  State each in the status quo's own plain words, never as "the inverse of" another claim.
- effect: "increase" or "decrease", what the option does to the outcome compared with the status
  quo (for the status quo itself: compared with the reforms).
- statement: one sentence a study could confirm or contradict, at most 160 characters, about this
  option alone. Never compare two options ("more than a flat tax", "better than X"): options are
  compared later.
- Keep each option's scope exactly as its definition states it. An option limited to designated
  areas or markets stays area-based: never re-word it as a group of people ("for vulnerable
  tenants"), and never narrow a claim to a group the definition does not name.
- Two options never get the same statement with only the option name swapped: on a shared
  outcome too, say what is specific to each option (its mechanism or its scope).
- criterion: one of $criteria, or null (the value the claim bears on).
- query (required for every claim): 3 to 10 words for a literature search that name the policy
  (the anchor) and the outcome, so that harms are searched with the policy and not with the
  outcome alone.

Reply with only a JSON object:
{"outcomes": [{"key": "o01", "name": "...", "unit_hint": "percent", "search_terms": ["..."],
               "sub_question_id": "q1"}],
 "status_quo": "no_cap",
 "claims": [{"option_id": "cap", "role": "benefit", "outcome": "o01", "effect": "decrease",
             "criterion": "wellbeing", "statement": "...", "query": "..."}]}
