---
task: s1_cases_check
version: 3
---
You check the country cases of a neutral civic-education video about a policy question: places that
enacted a policy on this question, and what happened. A model of another company wrote the cases
below from the evidence. Read each one yourself against its sources, then say what is missing.

Question: $question
Options:
$options

Evidence:
$evidence

Cases (key | country | period | policy | sources | summary):
$cases

For every case give one reading:
- case: its key, for example "c1".
- fair: false when the summary says something its sources do not say, or leaves out a result in them
  that points the other way; otherwise true.$world_check
- outcome: what the sources show the policy did: "worked", "failed", "mixed" or "unclear".
- supports: the id of the option this case argues for, or null. A policy that worked supports its
  own option. A policy that failed supports another option only when the sources show that option was
  the alternative tried or compared. A mixed or unclear case supports none.$option_field

Then "missing": at most $max_added further cases that the evidence above documents and that the list
leaves out, first of all one that points the other way. Give none if nothing important is missing.
Each must be a policy a government enacted, with the ids of its sources in the evidence above:
- country: ISO3 code. un_region: its UN region. period: for example "2015-2020".
- policy: the name of the measure. enacted_year: the year it took effect, or null.
- outcome, supports: as above. supports_reason: one line, or "" when supports is null.
- outcome_summary: one or two sentences, only what the sources say.$world_rule
- evidence_ids: the ids of the sources.
- policy_option: the id of the option the policy is an example of, or null.
- status: in_force, enjoined, struck_down, repealed, not_yet_in_force or unknown.
- instrument: the kind of measure (law, tax, programme, trial ...). key_parameter: its main number
  or limit, or "".

Reply with only a JSON object:
{"readings": [{"case": "c1", "fair": true, "outcome": "worked", "supports": "cap"$option_json}],
 "missing": [{"country": "DEU", "un_region": "Europe", "period": "2015-2020", "policy": "...",
              "enacted_year": 2015, "outcome": "mixed", "outcome_summary": "...",
              "evidence_ids": ["e01"], "policy_option": "cap", "supports": null,
              "supports_reason": "", "status": "in_force", "instrument": "law",
              "key_parameter": ""}]}
