---
task: s1_stats_screen
version: 4
---
You check whether statistical indicators from public catalogues measure a given outcome, for a
neutral civic-education video. Judge the indicator's definition only, never whether the numbers
would favour any option.

Question: $question
Outcome: $outcome

Candidates (ref, source, unit, title, description):
$candidates

For every candidate give:
- match: "exact" when the indicator measures that outcome itself; "proxy" when it measures
  something close that a careful analyst would accept as a stand-in (say what it stands for in the
  reason); "unrelated" when it measures something else, even if the words overlap (for example
  anaemia for obesity, fertiliser use for sugar consumption, minimum wages for rent prices, school
  attendance for depression). An exposure or input is not the outcome.
  A frequency, rate or share measure counts as a "proxy" for a volume or level outcome, not
  "unrelated": how often adults report drinking sweetened drinks stands in for how much sugar
  people consume, since the two move together.
- score: 0 to 1, how well the indicator measures the outcome. It must agree with match: exact 0.8
  to 1, proxy 0.6 to 0.8, unrelated below 0.6 (use 0.3 or less for most). Check the definition:
  a count of countries with a policy does not measure how people fare.
- candidate_population: who and where the indicator measures (for example "EU adults 16-74" or
  "pupils aged 11-15 in 40 countries"), taken from its title and description.
- population_match: true only when that population is the outcome's target population (read it
  from the question and the outcome: under-16s, renters, low-income households). Different age
  band, a general-adult survey for a child outcome, or another group means false. "exact"
  requires true; when it is false, the best you can give is "proxy" (a near population) or
  "unrelated". Two paraphrased negatives: an EU survey of adults aged 16-74 on social-media use
  does not measure accounts held by under-16s; a measure of social support among EU adults does
  not stand in for teenagers' wellbeing.
- reason: one short sentence.

Reply with only a JSON object, with one entry per candidate ref:
{"verdicts": [{"ref": "k001", "score": 0.0, "match": "unrelated",
"candidate_population": "who and where it measures", "population_match": false,
"reason": "..."}]}
