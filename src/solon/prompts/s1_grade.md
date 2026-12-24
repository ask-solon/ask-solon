---
task: s1_grade
version: 10
---
You grade the certainty of evidence with the GRADE approach, for a neutral civic-education video.

Question: $question

Policy options the question compares:
$options

Reform options to judge each source against: $reform

Claims the sources are tagged on (id: option | outcome (unit) | statement):
$claims

Sources ([ref | kind | year | venue | citations | publication type from the database] title: abstract;
a "tags:" line under a source names the claims it is tagged on):
$candidates

For every source give:
- grade: "high", "moderate", "low" or "very_low" (the certainty that its main finding is true;
  randomised and strong quasi-experimental studies rate higher than case studies, opinion and
  small samples; an official statistic describes a situation and is graded on how well it
  measures it)
- design: one of rct, systematic_review, meta_analysis, quasi_experimental, cohort,
  cross_sectional, modelling, review, case_study, statistic, other, unclear.
  Use systematic_review and meta_analysis only for a study that searched and pooled or
  synthesised primary studies; keep "review" for a narrative or overview piece.
  quasi_experimental covers difference-in-differences, regression discontinuity, instrumental
  variables, synthetic control and natural experiments with a comparison group.
  When the bracketed publication type names the design (for example "Randomized Controlled
  Trial" or "Meta-Analysis"), prefer it. Never guess: if the abstract does not say, use "unclear".
- design_quote: the sentence of the abstract that states the design, copied verbatim; "" only
  for a statistic or an "unclear" design. A design without a quote that appears in the abstract
  is discarded.
- sms: the Maryland Scientific Methods Scale, 1 to 5, or 0 when no such design applies:
  5 = randomised controlled trial (or a systematic review of them); 4 = quasi-experimental with
  a credible comparison group (DiD, RDD, IV, synthetic control); 3 = before-and-after with a
  comparison group; 2 = before-and-after without one; 1 = cross-section correlation only.
- effect, ci ([low, high]), n: the headline effect size, its confidence interval and the sample
  size when the text states them. effect is the number as a string ("0.82"); when the text
  gives none: effect "", ci [], n -1
- jurisdiction: the country or city studied (ISO3 code when it is one country), else ""
- funder_coi: a funding or conflict-of-interest note when the text mentions one, else ""
- indirectness: how far the study is from the question and the options above. "none" when it
  studies the question's population and the option's policy or a close analogue; "population"
  when it studies another age group or population; "intervention" when it tests the exposure or
  a mechanism, or an association, not the option's policy; "both" when both apply. A different
  country alone is "none". "unknown" when the text is too thin to say.
- coi: "yes" only when the text states industry or advocacy funding or a conflict of interest
  that bears on the finding, else "no"; "unknown" when the text has no funding information
- Every field is always present: a field with no value takes the empty value named above
  (never null)
- finding_summary: one plain sentence stating the finding, using only facts in the text
- evaluates: a list with one {"option_id": ..., "class": ...} per reform option, saying what the
  source studies. The only valid class words are "direct", "variant", "exposure", "behaviour" and
  "none"; never any other word.
  "direct": the option itself, already in place somewhere and evaluated. A study of something the
  option builds or deploys, where it was already built elsewhere (its cost, schedule, output or
  effects), is direct. Option "a city builds tram lines": a study of cost overruns on tram lines
  built in other cities is direct.
  "variant": the same lever in another form: a pilot, trial, voluntary adoption, policy model, or
  a design with another size, target or parameter. Option "a childcare subsidy for low-paid
  parents": a two-year childcare subsidy pilot in one region is a variant.
  A model, simulation, projection or ex-ante appraisal of the option itself, or of the same lever
  in another place, is "variant", never "none". Option "a congestion charge": a traffic model
  projecting a city's congestion charge is a variant.
  A scheme already enacted in designated areas (zones, districts, pilot regions) is "direct" for
  an option that targets designated areas. Option "a lower speed limit in school zones": a speed
  limit enacted in selected school zones is direct.
  "exposure": only an association between an exposure and an outcome, where nobody adopted the
  option's lever (commuters who live near any rail line and their car use).
  "behaviour": individual behaviour change, not a policy (commuters switching mode after a
  travel-plan workshop).
  "none": anything else, such as another policy (a congestion charge, for the tram option).
  A statistic gets [].
- measures: a list with one {"claim_id": ..., "measured": true or false, "reason": ...} per claim
  on the source's tags line. "measured" judges the outcome only, never the study design. true when
  the source's own outcome is the claim's outcome, a component of it, or a proxy for it. A proxy
  counts only when it measures the same quantity in the same population with a different
  instrument (ticket sales for public-transport ridership; hospital admissions for injury rates);
  name the indirectness in the reason. An outcome that is caused by, or correlated with, the
  claim's outcome is a different outcome, so false (school test scores are not a proxy for school
  funding; life expectancy is not a proxy for health spending). A model measures what it outputs; a
  review or meta-analysis measures what its included studies measure. A design (model, review,
  survey) never makes it false: the design is graded under "grade". false only when the source's outcome is a different
  outcome, a mechanism, another sector or another group. The reason names, in at most 15 words,
  the outcome the source does measure. Before you set true, read your reason: if it names an
  outcome other than the claim's outcome, set false. No tags line: [].

GRADE starting level by design: rct, and a systematic_review or meta_analysis of rcts, start
at "high"; quasi_experimental, cohort and other observational designs start at "low". Move down
for risk of bias, inconsistency, indirectness, imprecision or a tiny sample; move an observational
study up for a large effect or a dose-response gradient. Narrative reviews, case studies and
modelling rate "low" or "very_low" here; that is a grade, and it does not change "measured".

Reply with only a JSON object, with one entry per ref. Each entry starts with its "ref" (the
first key, copied exactly from the source line) and carries it, whatever else it holds:
{"grades": [{"ref": "c001", "grade": "low", "design": "cohort", "design_quote": "We follow 40 tram projects over six years.", "sms": 3, "effect": "",
"ci": [], "n": -1, "jurisdiction": "", "funder_coi": "", "indirectness": "none", "coi": "no", "finding_summary": "...",
"evaluates": [{"option_id": "build_trams", "class": "direct"}],
"measures": [{"claim_id": "k01", "measured": true, "reason": "construction cost overrun per km of line"}]}]}
