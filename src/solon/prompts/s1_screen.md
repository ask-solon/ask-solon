---
task: s1_screen
version: 11
---
You screen candidate sources for a neutral civic-education video about a policy question.

Question: $question
Options:
$options
Sub-questions:
$sub_questions

Claims (id: option, role: statement):
$claims

Candidates (ref, kind, year, title, text):
$candidates

For every candidate give:
- relevance, from 0 (not at all) to 1 (directly answers one sub-question). Relevance is about
  topic and evidence quality of fit, never about whether the finding favours an option you like.
  Give 0.7 or more only when the text reports a finding about what an option (or the mechanism
  it relies on, such as age checks or parental controls) does to an outcome of a sub-question,
  or a finding on one of the listed claims.
  Give 0.4 or less to: a study of mechanisms or psychology that tests no option; a viewpoint or
  commentary that reports no data; a paper on the general topic (privacy, use of the platform) but
  not on any option's effect; a paper on another population or product than the question's;
  an engineering or method paper (a new classifier, a new tool) with no real-world result.
  Give 0.2 or less to a paper about the effects of use itself that evaluates no option.
- sub_question_ids: the sub-questions it speaks to (empty when none).
- option_stances: for each option, which way the paper's FINDINGS point on that option's effect
  on the question's outcomes: "supports" (the findings favour the option), "opposes" (they count
  against it), "mixed" (the findings point both ways, or depend on conditions) or "none" (the
  paper reports no finding on this option). Tag the findings only. Never tag the paper's
  motivation, its framing, the problem it opens with or the authors' recommendation. A paper with
  no finding on an option gets "none" for it. Include an entry for every option id, and no other
  key.
  Each option is defined by the text in brackets after its label. Tag a finding against the
  option whose definition matches the policy the paper studies: a cap or tax limited to
  designated areas, zones or markets is the option defined that way (a targeted or selective
  one), not the broad one, even when the paper calls it a cap without a qualifier.
  A "no X" or status-quo option (no_cap, no_tax, no_minimum, keep the current rule) is supported by
  evidence that X does harm, and by evidence that removing or relaxing X brings gains; it is
  opposed by evidence that X works. The same finding counts the other way for X itself.
- claims: when claims are listed, the claims whose statement the paper's FINDINGS bear on, as
  {"claim": "k02", "finding": "confirms"}. Judge each statement as written ("does the finding
  confirm this statement?"): finding is "confirms", "contradicts" or "mixed" (both ways, or
  conditional). A null or no-effect result contradicts a statement that claims an effect. A finding
  with effects in both directions, or that differ by subgroup, setting or unit type, is "mixed",
  never "contradicts" (example: rents fall 4.8 percent in controlled units and rise 8.4 percent in
  uncontrolled ones, so a claim that the cap lowers rents gets "mixed"). "contradicts" is only for
  a main finding that opposes the claim. Judge the outcome a claim names, not the mechanism it
  gives ("by retaining tenants"): a paper that confirms the mechanism but finds the outcome moved
  the other way contradicts the claim. Leave out every claim the paper does not measure. Tag at
  most 3 claims per paper, the ones its main findings measure most directly, most important
  first; only the first 3 are read. Every finding is "confirms",
  "contradicts" or "mixed", never "supports" or "opposes" (those are for option_stances). Use
  only the listed claim ids, and an empty list when none applies.

Two contrasts (paraphrased, with made-up option ids):
Contrast 1. A method paper says "age limits need enforcement, so we build a face-based age
estimator that reaches 95 percent accuracy." Wrong: minimum_age "supports" (that is the
motivation). Right: every option "none", relevance 0.3 (no finding on any option's effect).
Contrast 2. A survey finds that many children under the limit still hold accounts, because their
friends do. Wrong: minimum_age "supports", or minimum_age "opposes" with no_minimum "none". Right:
minimum_age "opposes" (the rule does not keep them off) and no_minimum "supports" (the status quo
is not worse than a rule that fails). A study of how children bypass age checks is a finding on
the rule, so it is not "none". A review that evaluates age checks and parental controls and finds
partial, conditional effects is "mixed" for both, not "none". A study that finds a feared harm of
the rule did not occur (no job losses) "supports" the rule.
Contrast 3 (a status-quo option). A study of a country that deregulated its housing market finds
rents and supply improved afterwards. Wrong: no_cap "opposes" (the paper is about a cap-free
market, so it was read as about the cap). Right: cap "opposes" and no_cap "supports", because
gains from removing the control favour the option of having none. A paper that finds a tax
raised no revenue it was meant to raise is "opposes" for the tax and "supports" for no_tax.
Contrast 4 (a harm finding). A study finds that a tax places a regressive burden on low-income
households. Right: tax "opposes" (or "mixed" when the health gains are also reported) and no_tax
"supports". A harm of an option is a finding against it, even when the paper's topic is the
option's design.
Contrast 5 (claims). The same regressivity study confirms the tax's harm claim ("burdens
low-income households") and the benefit claim of no_tax ("avoids that burden"); it says nothing
on the tax's benefit claim, so that claim is left out of the list.

Reply with only a JSON object, with one entry per candidate ref:
{"scores": [{"ref": "c001", "relevance": 0.0, "sub_question_ids": ["q1"],
             "option_stances": {"cap": "supports", "no_cap": "opposes"},
             "claims": [{"claim": "k01", "finding": "confirms"}]}]}
