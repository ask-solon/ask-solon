---
task: s1_arguments
version: 2
---
You help to prepare a neutral civic-education video about a policy question. Name the arguments that
the people who hold each answer really make.

Question: $question
Options:
$options

For each option, think of the people who want it and argue for it in public. Name the arguments they
lead with and make most often, at most $max_named for each option, strongest first. The strongest is
the one that moves them most, not the one that is easiest to measure.
- An argument for one option may say what is wrong with another option.
- text: what they would say aloud, in their own words. One plain sentence with one point, at most 20
  words. Be concrete: who gains or loses what, and why. The sentence must be clear without the
  question next to it, so name what you mean instead of "it" or "this policy". No hedging, no
  figures, no answer to the other side.$plain_rule
- kind: if a study could show it true or false, it is a "fact" ("fewer people
  die"); if it says what is right, fair or whose choice it is, it is a "value".
  Word a value argument as that principle, and let it claim nothing about effects.
- Name each argument once. Fewer than $max_named is fine: never split one argument in two, and never
  add a weak one to fill the list.
- Give every option the same care. Name no party, politician, company or country.

Reply with only a JSON object:
{"arguments": [{"option_id": "...", "kind": "fact", "text": "..."}]}
