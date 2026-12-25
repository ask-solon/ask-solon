---
task: s1_cases
version: 9
---
You pick country cases for a neutral civic-education video: places that enacted a policy on this
question and what happened.

Question: $question
Options:
$options

Evidence (id, title, text):
$evidence

Name up to $max_cases cases that the evidence above describes. Aim for at least one case where
the policy worked and one where it failed; use "mixed" only when the evidence is truly mixed.
A case is a policy that was actually enacted: it needs the name of the measure ("policy") and, when
the evidence states it, the year it took effect ("enacted_year"; null if the evidence does not say,
never a guess). A country's general trend, a proposal, a policy that is still being considered, a
survey of attitudes or opinions, or a study of a country with no named measure is not a case; leave
it out. A source that only asks people what they think of a measure is not evidence that it was
enacted or what followed. Use the country's ISO3 code.
A case counts only if a government enacted the measure and it was in force over the period the
evidence covers. Guidelines or recommendations of medical or professional societies, voluntary
industry codes and proposals are not cases: leave them out. A law that a court enjoined or struck
down, that was repealed before the period, or that has not yet taken effect is not a worked or
failed case: give it its "status" so it can be listed as not in force.
A case supports an option only if its key parameter matches that option's definition (the age for
an age limit, flat against tiered for a tax, the cap type for rent); say the parameter in
"key_parameter": the value that tells this measure apart from the other options (an age, a flat or
tiered rate, a cap type, a threshold). Never copy the option id or label there. Do not call a case "failed" when the evidence you cite shows the option's main
benefit did occur.
Where the evidence allows it, name a case for each option. Do not invent a case to fill a gap.
Each case needs the ids of the evidence that supports it, and nothing the evidence does not say.$world_rule
Every case must carry both "policy_option" and "supports"; write null when it belongs to, or
supports, none of the options, never leave the key out.$option_rule Each case says which option it supports,
using the option ids above:
- A case where an option's policy worked supports that option.
- A case where an option's policy failed supports another option only when the evidence shows that
  other option was the alternative that was tried or compared (the place switched to it, or the
  evidence measures it against the failed policy). Otherwise use null.
- A failed case never supports the option that policy belongs to ("policy_option"): a state law
  that did not work is not an argument for the option that law embodies.
- A case whose outcome is "mixed" or "unclear" supports no option: use null.
- Use null when it supports none of the options.
Give a one-line reason for every case that names an option.

Reply with only a JSON object:
{"cases": [{"country": "DEU", "un_region": "Western Europe", "period": "2015-2020",
"policy": "name of the enacted measure", "enacted_year": 2016, "outcome": "worked" or "failed" or "mixed",
"outcome_summary": "one sentence", "evidence_ids": ["e01"],
"status": "in_force" or "enjoined" or "struck_down" or "repealed" or "not_yet_in_force" or "proposed" or "unknown",
"instrument": "law" or "regulation" or "court_order" or "guideline" or "voluntary_code" or "proposal",
"key_parameter": "the defining value, e.g. age 16, flat per litre, tiered by sugar, statewide cap", "in_force_from": 2016, "in_force_until": null,
"policy_option": "the option id the measure belongs to, or null",
"supports": "an option id above, or null", "supports_reason": "one line"}]}
