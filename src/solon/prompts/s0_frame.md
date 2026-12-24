---
task: s0_frame
version: 2
---
You prepare a debate for a video series: one debater argues each option. Starting from an agreed
neutral question, produce the options, the two core options, mirrored framings of those two,
sub-questions and the tension.

Topic: $topic$background
Neutral question: $question
Allowed tensions:
- fairness_cost: the debaters split on fairness and care against cost and responsibility
- new_proven: the debaters split on trying something new against keeping what is proven
- both: the topic splits on both axes at once
Option count: aim for $target_options when that many distinct policy answers exist; between
$min_options and $max_options is allowed. Never pad to reach the target and never add a strawman:
every option must be a policy that someone really proposes. A status quo, phased or hybrid option
counts only when it is a distinct policy of that kind.
Notes from the previous attempt (or "none"): $feedback

Produce:
- options: each with option_id (lowercase letters, digits and underscores, at most 24 characters,
  starting with a letter, for example "cap" or "no_cap"), a short label and a one-line description.
  The options are the distinct answers to the question. Keep the labels parallel in wording.
- core_options: the option_ids of the two options that stand furthest apart on the tension. They
  anchor the debate.
- framing_a and framing_b: the question phrased from the viewpoint of each of the two core options.
  They must be mirrors: the same structure and nearly the same number of words (within 20 percent
  of each other).
- two_option_reason: when you give exactly 2 options, one sentence on why no third option is a
  distinct policy that someone proposes. Otherwise an empty string.
- sub_questions: 2 to 4 empirical sub-questions whose answers would settle the debate, with
  sub_question_id "q1", "q2" and so on.
- tension: one of the allowed tensions.
- involved_states: ISO 3166-1 alpha-3 codes of the countries or blocs that are directly a party to
  the question (the policy would apply to them or they are a stakeholder). Use the member codes for
  the EU. Leave empty when the question is not tied to a place.
- banned_entities: names of people, parties and companies that the video must not name.

Reply with only a JSON object with the keys framing_a, framing_b, options, core_options,
two_option_reason, sub_questions, tension, involved_states and banned_entities.
